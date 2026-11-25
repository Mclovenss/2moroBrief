"""Bounded scheduling and durable capture recovery; acceptance stays centralized."""
import hashlib
import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path
from urllib.parse import urldefrag, urlparse

from PIL import Image
from tools.capture_quality import CaptureFailure, UA, failure_details


def atomic_json(path, data):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(data, indent=2), encoding='utf-8')
    temporary.replace(path)


def capture_rules_key():
    root = Path(__file__).resolve().parent.parent
    digest = hashlib.sha256()
    for name in ('tools/swarm_screenshot_harvester.py', 'tools/capture_quality.py',
                 'tools/swarm_runtime.py', 'visual_producer.py'):
        digest.update((root / name).read_bytes())
    return digest.hexdigest()


def target_key(target):
    return hashlib.sha256((capture_rules_key() + json.dumps(asdict(target), sort_keys=True)).encode()).hexdigest()


@contextmanager
def run_lock(folder):
    with (folder / '.harvest.lock').open('a+b') as handle:
        if os.name == 'nt':
            import msvcrt
            if handle.tell() == 0:
                handle.write(b'0'); handle.flush()
            handle.seek(0)
            acquire = lambda: msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            release = lambda: msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            acquire = lambda: fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            release = lambda: fcntl.flock(handle, fcntl.LOCK_UN)
        try:
            acquire()
        except OSError as exc:
            raise ValueError('Another screenshot harvest owns this run directory.') from exc
        try:
            yield
        finally:
            handle.seek(0)
            release()


def route_targets(targets, agents, registry):
    """Explicit, deterministic assignment before any navigation; no quota spillover."""
    names = {a.name: a for a in agents}
    rows, domain_owners = [], dict(registry.claimed_domains)
    ids, urls = set(), set()
    for target in targets:
        domain = registry.extract_domain(target.url)
        key = urldefrag(target.url)[0]
        matching = [(len(d), a.name) for a in agents for d in a.priority_domains
                    if domain == d or domain.endswith('.' + d)]
        owner = (target.agent or domain_owners.get(domain) or
                 (max(matching, key=lambda pair: pair[0])[1] if matching else
                  'CivicHarvester' if domain.endswith('.gov') and 'CivicHarvester' in names else agents[0].name))
        reason = 'explicit' if target.agent else 'domain_owner' if domain in domain_owners else 'domain_match' if matching else 'government_domain' if domain.endswith('.gov') else 'unclassified_domain'
        error = None
        parsed = urlparse(target.url)
        if parsed.scheme not in {'http', 'https'} or not parsed.hostname or parsed.username:
            error = 'An HTTP(S) source URL without embedded credentials is required.'
        elif not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,119}', target.target_id):
            error = 'Target ID must be a safe filename stem.'
        elif owner not in names:
            error = f'Unknown assigned agent {owner!r}.'
        elif domain in domain_owners and domain_owners[domain] != owner:
            error = f'Domain {domain} is already assigned to {domain_owners[domain]}.'
        elif target.target_id.casefold() in ids or key in urls:
            error = 'Repeated target filename (case-insensitive) or URL in the capture plan.'
        else:
            domain_owners[domain] = owner
        ids.add(target.target_id.casefold()); urls.add(key)
        rows.append({'target_id': target.target_id, 'url': target.url, 'domain': domain,
                     'agent': owner, 'routing': reason, 'error': error})
    return rows


def valid_saved_capture(row, target, folder):
    from tools.swarm_screenshot_harvester import compute_sha256, validate_viewport_bbox
    from visual_producer import MeasuredCapture
    try:
        if row.get('status') != 'approved' or row.get('key') != target_key(target):
            return None
        data = dict(row['capture'])
        file = folder / 'captures' / f'{target.target_id}.png'
        if data['url'] != target.url or data['id'] != target.target_id or not data.get('found'):
            return None
        if data['image_sha256'] != compute_sha256(file):
            return None
        if target.target_text and (not data.get('highlights') or not (data.get('text_coverage') or {}).get('complete')):
            return None
        with Image.open(file) as image:
            image.load()
            if image.size != (data['png_w'], data['png_h']) or image.size != (1080, 1920):
                return None
        x, y, w, h = data['bbox']
        if validate_viewport_bbox(dict(x=x, y=y, width=w, height=h), 1080, 1920) != data['bbox']:
            return None
        data['png_path'] = str(file.resolve())
        return MeasuredCapture(**data)
    except (KeyError, TypeError, ValueError, OSError):
        return None


def install_navigation_guard(page, target, agent, registry, save=lambda *args: None):
    """Chromium pauses EVERY document redirect before sending it to the server.

    Playwright page.route only sees the first request of an HTTP redirect chain.
    Fetch request-stage interception preserves normal browser URL/asset resolution.
    """
    session = page.context.new_cdp_session(page)
    main_frame = session.send('Page.getFrameTree')['frameTree']['frame']['id']
    errors = []
    def paused(event):
        url = event['request']['url']
        key = urldefrag(url)[0]
        if event.get('frameId') == main_frame and key != urldefrag(target.url)[0]:
            if key in getattr(registry, 'planned_urls', set()) or not registry.reserve_redirect(agent, url):
                errors.append('Redirect collides with a reserved source URL or domain.')
                try:
                    session.send('Fetch.failRequest', {'requestId': event['requestId'], 'errorReason': 'BlockedByClient'})
                except Exception:
                    pass
                return
            save(target.target_id, url)
        try:
            session.send('Fetch.continueRequest', {'requestId': event['requestId']})
        except Exception:
            pass
    session.on('Fetch.requestPaused', paused)
    session.send('Fetch.enable', {'patterns': [{'urlPattern': '*', 'resourceType': 'Document', 'requestStage': 'Request'}]})
    return session, errors


def browser_capture(target, folder, agent, registry, save):
    """Sync Playwright objects stay on their creating thread; two sessions maximum."""
    from playwright.sync_api import sync_playwright
    from tools.swarm_screenshot_harvester import capture_target
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            # 360x640 CSS mobile viewport at 3x Retina DPR yields an exact 1080x1920 PNG
            # with authentic phone-column newspaper wrapping and 3x crisp typography.
            context = browser.new_context(
                viewport={'width': 360, 'height': 640},
                device_scale_factor=3,
                user_agent=UA,
            )
            page = context.new_page()
            session, redirected_errors = install_navigation_guard(page, target, agent, registry, save)
            try:
                return capture_target(page, target, folder / 'captures')
            except Exception:
                if redirected_errors:
                    raise CaptureFailure('duplicate', redirected_errors[-1])
                raise
            finally:
                session.detach()
        finally:
            browser.close()


def run_harvest(coordinator, targets, concurrency=2, capture_fn=browser_capture):
    from tools.swarm_screenshot_harvester import compute_dhash, SharedSwarmRegistry
    from visual_producer import build_contact_sheet
    if concurrency not in (1, 2):
        raise ValueError('Screenshot concurrency must be one or two.')
    # Reusing a coordinator object must not double-count its in-memory history.
    old = coordinator.registry
    registry = SharedSwarmRegistry(old.max_per_agent, old.perceptual_threshold)
    coordinator.registry = registry
    root = coordinator.run_dir
    started = time.monotonic()
    with run_lock(root):
        checkpoint = root / 'harvest_checkpoint.json'
        state = json.loads(checkpoint.read_text(encoding='utf-8')) if checkpoint.exists() else {'version': 1, 'attempts': []}
        if state.get('version') != 1:
            raise ValueError('Unsupported capture checkpoint version; preserve it for inspection.')
        history = state['attempts']
        registry.claimed_domains.update(state.get('claimed_domains', {}))
        registry.visited_urls.update(state.get('visited_urls', []))
        for record in history:
            registry.attempt_counts[record['agent']] = registry.attempt_counts.get(record['agent'], 0) + 1
        routes = route_targets(targets, coordinator.agents, registry)
        registry.planned_urls = {urldefrag(t.url)[0] for t in targets}
        atomic_json(root / 'harvest_plan.json', routes)
        # Reserve every planned domain before workers can follow redirects.
        for route in routes:
            if not route['error']:
                registry.claim_domain(route['agent'], route['domain'])
        outcomes, reused = [], 0

        def save(target_id=None, redirect_url=None):
            with registry.lock:
                if redirect_url:
                    record = next(r for r in reversed(history) if r['target_id'] == target_id)
                    record.setdefault('redirect_urls', []).append(urldefrag(redirect_url)[0])
                state['claimed_domains'] = dict(registry.claimed_domains)
                state['visited_urls'] = sorted(registry.visited_urls)
                atomic_json(checkpoint, state)
                atomic_json(root / 'assets.json', [asdict(c) for c in registry.approved_captures])

        def reject(target, agent, exc, elapsed=0):
            details = failure_details(exc)
            outcome = {'agent': agent, 'target_id': target.target_id, 'url': target.url,
                       'status': 'REJECTED', 'elapsed_seconds': round(elapsed, 3), **details}
            outcomes.append(outcome)
            return details

        pending = []
        for target, route in zip(targets, routes):
            agent = route['agent']
            if route['error']:
                reject(target, agent, CaptureFailure('routing', route['error']))
                continue
            prior = [r for r in history if r['target_id'] == target.target_id and r['url'] == target.url]
            previous = prior[-1] if prior else None
            capture = valid_saved_capture(previous or {}, target, root)
            if capture:
                with Image.open(capture.png_path) as image:
                    duplicate, reason = registry.check_duplicate_image(image, capture.image_sha256)
                    if duplicate:
                        reject(target, agent, CaptureFailure('duplicate', reason)); continue
                    registry.register_approved_capture(agent, target, capture, image)
                outcomes.append({'target_id': target.target_id, 'agent': agent, 'url': target.url, 'status': 'REUSED', 'elapsed_seconds': 0})
                reused += 1
                continue
            if previous and previous.get('key') == target_key(target) and previous.get('status') == 'failed' and not previous.get('retryable'):
                reject(target, agent, CaptureFailure(previous.get('failure_code', 'invalid'), previous.get('reason', 'Previous capture failed; fix this target.')))
                continue
            if len(prior) >= 2:
                reject(target, agent, CaptureFailure('quota', 'This target already used both capture attempts.'))
                continue
            pending.append((target, agent, previous))
        save()

        with ThreadPoolExecutor(max_workers=concurrency) as pool:
            while pending:
                batch, domains = [], set()
                for item in list(pending):
                    target, agent, previous = item
                    domain = registry.extract_domain(target.url)
                    if domain in domains:
                        break  # Preserve plan order while serializing a domain.
                    pending.remove(item)
                    max_attempts = next(a.max_screenshots for a in coordinator.agents if a.name == agent)
                    if registry.attempt_counts.get(agent, 0) >= min(max_attempts, registry.max_per_agent):
                        reject(target, agent, CaptureFailure('quota', 'Worker attempt quota exhausted, including previous runs.'))
                        continue
                    # The same ID+URL may resume once; changed IDs cannot evade URL ownership.
                    if previous:
                        registry.visited_urls.discard(urldefrag(target.url)[0])
                        for url in previous.get('redirect_urls', []):
                            if url not in registry.planned_urls:
                                registry.visited_urls.discard(url)
                    status, reason = registry.reserve_target(agent, target)
                    if status:
                        reject(target, agent, CaptureFailure('duplicate' if status == 'rejected_duplicate' else 'invalid', reason))
                        continue
                    record = {'target_id': target.target_id, 'url': target.url, 'agent': agent,
                              'key': target_key(target), 'status': 'started', 'started_at': time.time()}
                    with registry.lock:
                        history.append(record)
                        save()  # durable reservation BEFORE navigation
                    batch.append((target, agent, record))
                    domains.add(domain)
                    if len(batch) == concurrency:
                        break
                # Reserve the entire batch before either browser can navigate.
                futures = [(target, agent, record, time.monotonic(),
                            pool.submit(capture_fn, target, root, agent, registry, save))
                           for target, agent, record in batch]
                # Commit in plan order, so duplicate winners do not depend on network speed.
                for target, agent, record, began, future in futures:
                    try:
                        capture = future.result()
                        with Image.open(capture.png_path) as image:
                            duplicate, reason = registry.check_duplicate_image(image, capture.image_sha256)
                            if duplicate:
                                raise CaptureFailure('duplicate', reason)
                            with registry.lock:
                                registry.register_approved_capture(agent, target, capture, image)
                                record.update(status='approved', capture=asdict(capture), dhash=compute_dhash(image))
                        outcomes.append({'target_id': target.target_id, 'agent': agent, 'url': target.url,
                                         'status': 'APPROVED', 'elapsed_seconds': round(time.monotonic() - began, 3)})
                    except Exception as exc:
                        details = reject(target, agent, exc, time.monotonic() - began)
                        with registry.lock:
                            record.update(status='failed', **details)
                        (root / 'captures' / f'{target.target_id}.png').unlink(missing_ok=True)
                    save()

        if registry.approved_captures:
            build_contact_sheet(registry.approved_captures, root / 'contact_sheet.png')
        summary = {'total_approved': len(registry.approved_captures), 'total_reused': reused,
                   'total_rejected': sum(r['status'] == 'REJECTED' for r in outcomes),
                   'concurrency': concurrency, 'elapsed_seconds': round(time.monotonic() - started, 3),
                   'agents': {a.name: {'role': a.role, 'captured': registry.agent_counts.get(a.name, 0),
                                      'attempted': registry.attempt_counts.get(a.name, 0),
                                      'claimed_domains': [d for d, owner in registry.claimed_domains.items() if owner == a.name]}
                              for a in coordinator.agents}, 'routing': routes, 'audit_log': outcomes}
        atomic_json(root / 'swarm_harvest_summary.json', summary)
        save()
        return registry.approved_captures
