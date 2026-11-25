"""
2moroBrief Agent Swarm Screenshot Harvester (LLM-Agnostic)

Deploys a coordinated swarm of specialized visual harvesting agents to discover,
navigate, and screenshot live primary sources across the web.

Key Architecture & Invariants:
1. LLM-Agnostic Execution:
   Callable via CLI (`python tools/swarm_screenshot_harvester.py ...`) or Python API.
   Works identically whether invoked by Antigravity, Claude Code, ChatGPT / Operator,
   or an automated shell pipeline.
2. Swarm Division of Labor:
   Coordinates specialized harvester agents (Journalism, Technical Platform,
   Official Disclosures, Telemetry/Security).
3. Max Screenshots Limit:
   Enforces a strict configurable cap (maximum 5 screenshots per agent, default 3-5).
4. Hard Deduplication & Exclusivity Invariants:
   - Domain Exclusivity: No two agents can use or harvest from the same domain.
   - URL Exclusivity: No duplicate URLs visited or captured across the swarm.
   - Cryptographic & Perceptual Hash Deduplication: Rejects bit-for-bit (SHA-256)
     and visual perceptual duplicates (dHash hamming distance <= 5).
   - Minimum Safe Dimensions: Strictly enforces bounding boxes w >= 40, h >= 30.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
import time
import threading
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse, urldefrag

from PIL import Image

# Ensure project root is on sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from tools.capture_quality import CaptureFailure, UA, failure_details, prepare_target, measure_target

from visual_producer import (
    CANVAS_H,
    CANVAS_W,
    MeasuredCapture,
    _dismiss_overlays,
    build_contact_sheet,
)

def prepare_page_for_broadcast(page) -> None:
    """Dismiss consent overlays while preserving authentic publisher styling."""
    _dismiss_overlays(page)
    page.evaluate("() => Promise.race([document.fonts.ready, new Promise(r => setTimeout(r, 3000))])")

    try:
        page.evaluate('''() => {
            return Promise.race([new Promise(resolve => setTimeout(resolve, 3000)), Promise.all(
                Array.from(document.images)
                    .filter(img => !img.complete)
                    .map(img => new Promise(res => { img.onload = img.onerror = res; }))
            )]);
        }''')
    except Exception:
        pass



# ---------------------------------------------------------------------------
# Perceptual & Cryptographic Image Hashing
# ---------------------------------------------------------------------------

def _page_dpr(page) -> float:
    """Return Chromium devicePixelRatio (2.0 in Retina column capture, 1.0 in mocks/tests)."""
    try:
        val = page.evaluate("() => window.devicePixelRatio || 1")
        dpr = float(val)
        return dpr if math.isfinite(dpr) and dpr > 0 else 1.0
    except Exception:
        return 1.0


def _css_viewport(page, dpr: float) -> tuple[float, float]:
    vp = getattr(page, "viewport_size", None)
    if isinstance(vp, dict) and vp.get("width") and vp.get("height"):
        return float(vp["width"]), float(vp["height"])
    return float(CANVAS_W) / dpr, float(CANVAS_H) / dpr


def stable_target_bbox(page, locator) -> list[float]:
    """Center without restyling; reject moving, clipped or covered evidence."""
    dpr = _page_dpr(page)
    vp_w, vp_h = _css_viewport(page, dpr)
    # Some sites (e.g. Truthout) run scroll handlers that shift layout after the
    # first jump; settle, then re-centre so repeated measurements agree.
    for _settle in range(3):
        locator.evaluate("el => el.scrollIntoView({block: 'center', inline: 'nearest', behavior: 'instant'})")
        page.wait_for_timeout(700)
    previous = None
    for _ in range(8):
        box = locator.bounding_box(timeout=15000)
        if box and previous and all(abs(box[k] - previous[k]) <= 1 for k in ('x', 'y', 'width', 'height')):
            if box['x'] < -1 or box['y'] < -1 or box['x'] + box['width'] > vp_w + 1 or box['y'] + box['height'] > vp_h + 1:
                raise ValueError('Target does not fit viewport; choose a smaller evidence element')
            _dismiss_overlays(page)
            clear = locator.evaluate("""el => {
                const b = el.getBoundingClientRect();
                // Hit-testing ignores visible pointer-events:none text. Enable
                // interaction only during this check; preserve screenshot styling.
                const value = el.style.getPropertyValue('pointer-events');
                const priority = el.style.getPropertyPriority('pointer-events');
                try {
                    el.style.setProperty('pointer-events', 'auto', 'important');
                    return [[.15,.25],[.5,.5],[.85,.75]].every(([x,y]) => {
                        const top = document.elementFromPoint(b.x+b.width*x,b.y+b.height*y);
                        return top && (el === top || el.contains(top) || top.contains(el));
                    });
                } finally {
                    if (value) el.style.setProperty('pointer-events', value, priority);
                    else el.style.removeProperty('pointer-events');
                }
            }""")
            if clear is False:
                raise ValueError('Target is covered by an overlay; capture rejected')
            scaled = {k: float(box[k]) * dpr for k in ('x', 'y', 'width', 'height')}
            return validate_viewport_bbox(scaled, CANVAS_W, CANVAS_H)
        previous = box
        page.wait_for_timeout(150)
    raise ValueError('Target layout did not stabilize within the bounded capture wait')


TEXT_RECTS_JS = """(el, needle) => {
    // Backslash-free on purpose: this source travels through Python and Playwright string layers.
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    const nodes = []; let full = '';
    for (let n; (n = walker.nextNode());) { nodes.push({n, start: full.length}); full += n.data; }
    const map = []; let norm = ''; let prevSpace = true;
    for (let i = 0; i < full.length; i++) {
        const c = full[i]; const sp = c.trim() === '';
        if (sp) { if (!prevSpace) { norm += ' '; map.push(i); } prevSpace = true; }
        else { norm += c.toLowerCase(); map.push(i); prevSpace = false; }
    }
    const want = needle.toLowerCase().split(' ').filter(Boolean).join(' ');
    const at = norm.indexOf(want);
    if (at < 0 || !want) return null;
    const startOff = map[at], endOff = map[at + want.length - 1] + 1;
    const locate = off => { for (let i = nodes.length - 1; i >= 0; i--) if (nodes[i].start <= off) return [nodes[i].n, off - nodes[i].start]; return null; };
    const s = locate(startOff), e = locate(endOff);
    if (!s || !e) return null;
    const r = document.createRange(); r.setStart(s[0], s[1]); r.setEnd(e[0], e[1]);
    return Array.from(r.getClientRects()).filter(b => b.width > 2 && b.height > 2).map(b => [b.x, b.y, b.width, b.height]);
}"""


def measure_text_highlights(page, locator, needle: str, clip: list[float] | None = None) -> list[list[float]] | None:
    """Line boxes of the exact target text inside the measured element (viewport px).

    Lets the renderer mark the proving sentence instead of the whole paragraph.
    Returns None when the text cannot be located; the renderer then falls back to bbox.
    `clip` (the element's measured bbox) drops range rects that fall in hidden overflow, e.g.
    the ellipsis-truncated tail of a single-line list row.
    """
    try:
        rects = locator.evaluate(TEXT_RECTS_JS, needle)
    except Exception:
        return None
    if not isinstance(rects, list) or not rects:
        return None
    dpr = _page_dpr(page)
    lines: list[list[float]] = []
    scaled_rects = [[r[0] * dpr, r[1] * dpr, r[2] * dpr, r[3] * dpr] for r in rects]
    for x, y, w, h in sorted(scaled_rects, key=lambda r: (r[1], r[0])):
        if lines and abs(lines[-1][1] - y) <= 2.0 * dpr:  # same line: extend
            left, right = min(lines[-1][0], x), max(lines[-1][0] + lines[-1][2], x + w)
            lines[-1] = [left, lines[-1][1], right - left, max(lines[-1][3], h)]
        else:
            lines.append([x, y, w, h])
    cx0, cy0, cx1, cy1 = (0.0, 0.0, float(CANVAS_W), float(CANVAS_H))
    if clip:
        cx0, cy0, cx1, cy1 = max(0.0, clip[0]), max(0.0, clip[1]), min(float(CANVAS_W), clip[0] + clip[2]), min(float(CANVAS_H), clip[1] + clip[3])
    out = []
    for x, y, w, h in lines:
        left, top = max(cx0, x), max(cy0, y)
        right, bottom = min(cx1, x + w), min(cy1, y + h)
        if right - left > 2 and bottom - top > 2:
            out.append([left, top, right - left, bottom - top])
    return out or None


def highlight_theme(img: Image.Image, boxes: list[list[float]] | None) -> str | None:
    """'dark' when the page pixels under the marked lines are mostly dark, else 'light'.

    A multiply-blended yellow marker disappears on dark themes; the renderer switches to a
    screen-blended marker for 'dark'."""
    if not boxes:
        return None
    gray = img.convert("L")
    total, count = 0, 0
    for x, y, w, h in boxes:
        region = gray.crop((int(x), int(y), int(x + w), int(y + h)))
        if region.width and region.height:
            hist = region.histogram()
            total += sum(i * n for i, n in enumerate(hist)); count += sum(hist)
    if not count:
        return None
    return "dark" if total / count < 110 else "light"


def compute_sha256(image_path: Path) -> str:
    """Computes SHA-256 hash of image file."""
    h = hashlib.sha256()
    with open(image_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def compute_dhash(image: Image.Image, hash_size: int = 8) -> int:
    """
    Computes 64-bit difference hash (dHash) for perceptual visual similarity.
    Resizes image to (hash_size + 1, hash_size) grayscale and compares adjacent pixels.
    """
    resized = image.convert("L").resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS)
    if hasattr(resized, "get_flattened_data"):
        pixels = list(resized.get_flattened_data())
    else:
        pixels = list(resized.getdata())
    diff = []
    for row in range(hash_size):
        for col in range(hash_size):
            pixel_left = pixels[row * (hash_size + 1) + col]
            pixel_right = pixels[row * (hash_size + 1) + col + 1]
            diff.append(pixel_left > pixel_right)
    decimal_val = 0
    for idx, val in enumerate(diff):
        if val:
            decimal_val += 1 << idx
    return decimal_val


def hamming_distance(hash1: int, hash2: int) -> int:
    """Computes bitwise Hamming distance between two 64-bit perceptual hashes."""
    return bin(hash1 ^ hash2).count("1")


# ---------------------------------------------------------------------------
# Swarm Target Spec & Shared Swarm Registry
# ---------------------------------------------------------------------------

@dataclass
class HarvestTarget:
    target_id: str
    url: str
    target_text: str | None = None
    selector: str | None = None
    role: str | None = None
    exact: bool = False
    source_label: str = "WEB"
    notes: str = ""
    agent: str | None = None


@dataclass
class HarvestResult:
    agent_name: str
    target: HarvestTarget
    capture: MeasuredCapture | None = None
    status: str = "pending"  # "approved", "rejected_domain", "rejected_duplicate", "rejected_invalid"
    rejection_reason: str = ""
    failure_code: str | None = None
    elapsed_seconds: float = 0


class SharedSwarmRegistry:
    """
    Run registry (coordinator reserves and accepts; redirect reservations are locked) that prevents domain collisions, duplicate URLs,
    and visually redundant screenshots across all agents in the swarm.
    """

    def __init__(self, max_per_agent: int = 5, perceptual_threshold: int = 5):
        self.lock = threading.RLock()
        if not 1 <= max_per_agent <= 5:
            raise ValueError("max_per_agent must be between 1 and 5")
        if not 5 <= perceptual_threshold <= 64:
            raise ValueError("perceptual_threshold must be between 5 and 64")
        self.attempt_counts: dict[str, int] = {}
        self.target_ids: set[str] = set()
        self.max_per_agent = max_per_agent
        self.perceptual_threshold = perceptual_threshold
        # domain -> agent_name that claimed it
        self.claimed_domains: dict[str, str] = {}
        self.visited_urls: set[str] = set()
        # list of (dhash_int, sha256_str, target_id)
        self.stored_hashes: list[tuple[int, str, str]] = []
        # agent_name -> count of approved captures
        self.agent_counts: dict[str, int] = {}
        self.approved_captures: list[MeasuredCapture] = []
        self.audit_log: list[dict[str, Any]] = []

    def extract_domain(self, url: str) -> str:
        """Extracts a normalized hostname (not a public-suffix calculation)."""
        if url.startswith("local:"):
            return "local"
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower().rstrip(".")
        if host.startswith("www."):
            host = host[4:]
        return host

    def can_agent_claim_domain(self, agent_name: str, domain: str) -> tuple[bool, str]:
        """Verifies if an agent can claim a domain exclusively."""
        if domain in self.claimed_domains:
            owner = self.claimed_domains[domain]
            if owner != agent_name:
                return False, f"Domain '{domain}' already claimed by agent '{owner}'"
        return True, ""

    def claim_domain(self, agent_name: str, domain: str) -> None:
        allowed, reason = self.can_agent_claim_domain(agent_name, domain)
        if not allowed:
            raise ValueError(reason)
        self.claimed_domains[domain] = agent_name

    def can_agent_capture_more(self, agent_name: str) -> bool:
        return max(self.agent_counts.get(agent_name, 0), self.attempt_counts.get(agent_name, 0)) < self.max_per_agent

    def reserve_target(self, agent_name: str, target: HarvestTarget) -> tuple[str, str]:
        """Reserve before navigation, including failures; never retry implicitly."""
        parsed = urlparse(target.url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username:
            return "rejected_invalid", "An HTTP(S) source URL is required"
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,119}", target.target_id):
            return "rejected_invalid", "target_id must be a safe, unique filename stem"
        domain = self.extract_domain(target.url)
        allowed, reason = self.can_agent_claim_domain(agent_name, domain)
        if not allowed:
            return "rejected_domain", reason
        url_key = urldefrag(target.url)[0]
        if url_key in self.visited_urls or target.target_id.casefold() in self.target_ids:
            return "rejected_duplicate", "URL or target_id already attempted in this run"
        if not self.can_agent_capture_more(agent_name):
            return "rejected_quota", "Agent attempt quota exhausted"
        self.claim_domain(agent_name, domain)
        self.visited_urls.add(url_key)
        self.target_ids.add(target.target_id.casefold())
        self.attempt_counts[agent_name] = self.attempt_counts.get(agent_name, 0) + 1
        return "", ""

    def reserve_redirect(self, agent_name: str, url: str) -> bool:
        """Check redirect destinations before requesting another agent's source."""
        with self.lock:
            parsed = urlparse(url)
            if parsed.scheme not in {'http', 'https'} or not parsed.hostname or parsed.username:
                return False
            domain = self.extract_domain(url)
            allowed, _ = self.can_agent_claim_domain(agent_name, domain)
            key = urldefrag(url)[0]
            if not allowed or key in self.visited_urls:
                return False
            self.claim_domain(agent_name, domain)
            self.visited_urls.add(key)
            return True

    def check_duplicate_image(self, img: Image.Image, img_sha: str) -> tuple[bool, str]:
        """
        Checks if the image is a duplicate of any existing capture via
        SHA-256 (exact) or dHash (perceptual similarity).
        """
        dhash = compute_dhash(img)
        for existing_dhash, existing_sha, existing_id in self.stored_hashes:
            if existing_sha == img_sha:
                return True, f"Identical SHA-256 match with capture '{existing_id}'"
            dist = hamming_distance(dhash, existing_dhash)
            if dist <= self.perceptual_threshold:
                return True, (
                    f"Perceptual visual duplicate of '{existing_id}' "
                    f"(dHash hamming distance: {dist} <= {self.perceptual_threshold})"
                )
        return False, ""

    def register_approved_capture(
        self,
        agent_name: str,
        target: HarvestTarget,
        capture: MeasuredCapture,
        img: Image.Image,
    ) -> None:
        domain = self.extract_domain(target.url)
        self.claim_domain(agent_name, domain)
        self.visited_urls.add(target.url)
        dhash = compute_dhash(img)
        self.stored_hashes.append((dhash, capture.image_sha256, capture.id))
        self.approved_captures.append(capture)
        self.agent_counts[agent_name] = self.agent_counts.get(agent_name, 0) + 1
        self.audit_log.append({
            "agent": agent_name,
            "target_id": target.target_id,
            "url": target.url,
            "domain": domain,
            "bbox": capture.bbox,
            "sha256": capture.image_sha256,
            "status": "APPROVED",
        })


def validate_viewport_bbox(box: dict[str, float], width: int, height: int) -> list[float]:
    """Clip measured geometry to the screenshot; never invent or enlarge it."""
    x, y, w, h = (float(box[key]) for key in ("x", "y", "width", "height"))
    if not all(math.isfinite(value) for value in (x, y, w, h)):
        raise ValueError("Non-finite target bounding box")
    left, top = max(0.0, x), max(0.0, y)
    right, bottom = min(float(width), x + w), min(float(height), y + h)
    if right - left < 40 or bottom - top < 30:
        raise ValueError("Visible target must measure at least 40x30 pixels")
    return [left, top, right - left, bottom - top]


def capture_target(page, target, out_dir):
    """Capture once through the same preparation path as pretest; no registration."""
    cap = asdict(target)
    png_file = Path(out_dir) / f'{target.target_id}.png'
    try:
        # Late-loading ads/images can shift layout once. Re-measure and re-shoot
        # (bounded); a frame is accepted only if before == after geometry.
        for stable_try in range(3):
            prepared = prepare_target(page, cap)
            page.screenshot(path=str(png_file), animations='disabled')
            # Animations, image loads or sticky headers must not move the proof
            # between measurement and the captured pixels.
            after = measure_target(page, prepared['locator'], cap)
            before_boxes = [prepared['bbox']] + (prepared['highlights'] or [])
            after_boxes = [after['bbox']] + (after['highlights'] or [])
            if len(before_boxes) == len(after_boxes) and not any(abs(a - b) > 4
                    for old, new in zip(before_boxes, after_boxes) for a, b in zip(old, new)):
                break
            page.wait_for_timeout(2500)
        else:
            raise CaptureFailure('unstable', 'Evidence moved during screenshot capture; no image accepted.')
        with Image.open(png_file) as img:
            size, theme = img.size, highlight_theme(img, prepared['highlights'])
        return MeasuredCapture(
            id=target.target_id, url=target.url, capture_type='viewport', png_path=str(png_file.resolve()),
            png_w=size[0], png_h=size[1], viewport_w=CANVAS_W, viewport_h=CANVAS_H,
            scroll_y=float(page.evaluate('window.scrollY')), target_text=target.target_text or target.selector or '',
            bbox=prepared['bbox'], coordinate_space='viewport_png', capture_timestamp=time.time(),
            image_sha256=compute_sha256(png_file), found=True, match_strategy=prepared['match_strategy'],
            highlights=prepared['highlights'], highlight_theme=theme,
            text_coverage=prepared['text_coverage'], final_url=prepared['final_url'])
    except Exception:
        png_file.unlink(missing_ok=True)
        raise


# ---------------------------------------------------------------------------
# Harvester Agent Base Class
# ---------------------------------------------------------------------------

class SwarmHarvesterAgent:
    """
    Specialized Harvester Agent operating under a clear editorial mandate.
    """

    def __init__(
        self,
        name: str,
        role: str,
        priority_domains: list[str],
        max_screenshots: int = 5,
    ):
        self.name = name
        self.role = role
        self.priority_domains = [d.lower() for d in priority_domains]
        if not 1 <= max_screenshots <= 5:
            raise ValueError("max_screenshots must be between 1 and 5")
        self.max_screenshots = max_screenshots

    def filter_targets(
        self, targets: list[HarvestTarget], registry: SharedSwarmRegistry
    ) -> list[HarvestTarget]:
        """Selects targets matching this agent's priority domain space."""
        matched = []
        for t in targets:
            domain = registry.extract_domain(t.url)
            if any(domain == p or domain.endswith("." + p) for p in self.priority_domains):
                matched.append(t)
        return matched

    def execute_harvest(
        self,
        page,
        targets: list[HarvestTarget],
        registry: SharedSwarmRegistry,
        out_dir: Path,
    ) -> list[HarvestResult]:
        results = []
        print(f"\n[Agent: {self.name}] Initiating harvest ({self.role})...")

        for target in targets:
            if not registry.can_agent_capture_more(self.name):
                print(f"  [{self.name}] Reached max screenshot limit ({self.max_screenshots}). Halting.")
                break

            if registry.attempt_counts.get(self.name, 0) >= self.max_screenshots:
                break
            status, reason = registry.reserve_target(self.name, target)
            if status:
                results.append(HarvestResult(self.name, target, status=status, rejection_reason=reason))
                continue

            # 3. Capture with Playwright
            print(f"  [{self.name}] Navigating to {target.url}...")
            png_file = out_dir / f"{target.target_id}.png"
            from tools.swarm_runtime import install_navigation_guard
            session, redirect_errors = install_navigation_guard(page, target, self.name, registry)
            try:
                measured = capture_target(page, target, out_dir)
                with Image.open(png_file) as opened:
                    img = opened.copy()
                is_dup, dup_reason = registry.check_duplicate_image(img, measured.image_sha256)
                if is_dup:
                    raise CaptureFailure('duplicate', dup_reason)
                # Register approved capture
                registry.register_approved_capture(self.name, target, measured, img)
                print(f"  [{self.name}] SUCCESS: Captured '{target.target_id}' (bbox={measured.bbox})")
                results.append(HarvestResult(self.name, target, capture=measured, status="approved"))

            except Exception as exc:
                png_file.unlink(missing_ok=True)
                print(f"  [{self.name}] ERROR capturing {target.url}: {exc}")
                if redirect_errors:
                    exc = CaptureFailure('duplicate', redirect_errors[-1])
                details = failure_details(exc)
                results.append(HarvestResult(self.name, target, status='rejected_duplicate' if details['failure_code'] == 'duplicate' else 'rejected_invalid',
                                             rejection_reason=str(exc), failure_code=details['failure_code']))
            finally:
                session.detach()

        for result in results:
            if result.status != "approved":
                registry.audit_log.append({
                    "agent": self.name, "target_id": result.target.target_id,
                    "url": result.target.url, "status": result.status.upper(),
                    "reason": result.rejection_reason,
                })
        return results


# ---------------------------------------------------------------------------
# Default Agent Swarm Definitions
# ---------------------------------------------------------------------------

def create_default_swarm(max_per_agent: int = 5) -> list[SwarmHarvesterAgent]:
    """
    Builds the 7 specialized visual harvester agents for 2moroBrief.
    """
    return [
        SwarmHarvesterAgent(
            name="NewsHarvester",
            role="Breaking Journalism & Investigative Press (Headlines, Byline, Date)",
            priority_domains=[
                "cyberscoop.com",
                "reuters.com",
                "wsj.com",
                "bloomberg.com",
                "theverge.com",
                "techcrunch.com",
                "wired.com",
                "arstechnica.com",
                "nytimes.com",
                "ft.com",
                "apnews.com",
                "politico.com",
                "thehill.com",
                "npr.org",
                "bbc.com",
                "thedebrief.org",
                "space.com",
                "scientificamerican.com",
                "smithsonianmag.com",
            ],
            max_screenshots=max_per_agent,
        ),
        SwarmHarvesterAgent(
            name="PlatformHarvester",
            role="Package Registries & Open-Source Code Repositories",
            priority_domains=[
                "rubygems.org",
                "pypi.org",
                "npmjs.com",
                "github.com",
                "gitlab.com",
                "huggingface.co",
                "crates.io",
            ],
            max_screenshots=max_per_agent,
        ),
        SwarmHarvesterAgent(
            name="DisclosuresHarvester",
            role="Official AI Lab Disclosures, Executive Statements & Advisories",
            priority_domains=[
                "openai.com",
                "deepmind.google",
                "anthropic.com",
                "nvidia.com",
                "x.ai",
                "microsoft.com",
                "sec.gov",
            ],
            max_screenshots=max_per_agent,
        ),
        SwarmHarvesterAgent(
            name="TelemetryHarvester",
            role="Technical Security Research, CVE Telemetry & Threat Analysis",
            priority_domains=[
                "nvd.nist.gov",
                "cve.org",
                "securityweek.com",
                "bleepingcomputer.com",
                "thehackernews.com",
                "arxiv.org",
            ],
            max_screenshots=max_per_agent,
        ),
        SwarmHarvesterAgent(
            name="CivicHarvester",
            role="Government Records, Legislation, Courts, Elections & Regulation",
            priority_domains=[
                "congress.gov",
                "senate.gov",
                "house.gov",
                "whitehouse.gov",
                "supremecourt.gov",
                "federalregister.gov",
                "federalreserve.gov",
                "consumerfinance.gov",
                "bls.gov",
                "govinfo.gov",
                "nlrb.gov",
                "cisa.gov",
                "aaro.mil",
                "defense.gov",
                "cia.gov",
                "vault.fbi.gov",
                "gov.uk",
                "europa.eu",
            ],
            max_screenshots=max_per_agent,
        ),
        SwarmHarvesterAgent(
            name="ScienceHarvester",
            role="Peer-Reviewed Journals, Agencies, Polling & Public-Benefit Data",
            priority_domains=[
                "nature.com",
                "science.org",
                "who.int",
                "nasa.gov",
                "esa.int",
                "seti.org",
                "un.org",
                "iea.org",
                "pewresearch.org",
                "ourworldindata.org",
            ],
            max_screenshots=max_per_agent,
        ),
        SwarmHarvesterAgent(
            name="ReferenceHarvester",
            role="Evergreen Datasets, Statutes, Archives & Reference Works (explainer lane)",
            priority_domains=[
                "fred.stlouisfed.org",
                "bea.gov",
                "census.gov",
                "cbo.gov",
                "crsreports.congress.gov",
                "treasury.gov",
                "nber.org",
                "archives.gov",
                "loc.gov",
                "plato.stanford.edu",
                "britannica.com",
                "marxists.org",
            ],
            max_screenshots=max_per_agent,
        ),
    ]


# ---------------------------------------------------------------------------
# Swarm Coordinator Orchestrator
# ---------------------------------------------------------------------------

class AgentSwarmCoordinator:
    """
    Orchestrates the multi-agent screenshot harvesting run.
    """

    def __init__(
        self,
        run_dir: Path,
        agents: list[SwarmHarvesterAgent] | None = None,
        max_per_agent: int = 5,
    ):
        self.run_dir = Path(run_dir)
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.captures_dir = self.run_dir / "captures"
        self.captures_dir.mkdir(parents=True, exist_ok=True)
        self.registry = SharedSwarmRegistry(max_per_agent=max_per_agent)
        self.agents = agents or create_default_swarm(max_per_agent=max_per_agent)

    def run(self, targets: list[HarvestTarget], concurrency: int = 2) -> list[MeasuredCapture]:
        from tools.swarm_runtime import run_harvest
        return run_harvest(self, targets, concurrency=concurrency)


# ---------------------------------------------------------------------------
# CLI Entry Point (Works with Antigravity, Claude, ChatGPT, or standalone shell)
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="2moroBrief Swarm Screenshot Harvester")
    parser.add_argument("--run-dir", required=True, help="Directory to store captures and assets.json")
    parser.add_argument("--targets-file", help="Path to JSON file containing list of targets")
    parser.add_argument("--concurrency", type=int, choices=(1, 2), default=2, help="Independent browser sessions, default two")
    parser.add_argument("--max-per-agent", type=int, default=5, help="Max screenshots per agent (default: 5)")
    args = parser.parse_args()

    run_dir = Path(args.run_dir)
    targets: list[HarvestTarget] = []

    if args.targets_file and Path(args.targets_file).exists():
        raw = json.loads(Path(args.targets_file).read_text(encoding="utf-8"))
        for item in raw:
            if "id" in item and "target_id" not in item:
                item["target_id"] = item.pop("id")
            targets.append(HarvestTarget(**item))
    else:
        print("No targets provided. Run with --targets-file <file.json>")
        sys.exit(1)

    coordinator = AgentSwarmCoordinator(run_dir=run_dir, max_per_agent=args.max_per_agent)
    coordinator.run(targets, concurrency=args.concurrency)


if __name__ == "__main__":
    main()
