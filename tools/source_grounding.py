"""Bounded live source retrieval; evidence matching is not semantic fact-checking."""
from __future__ import annotations

import hashlib
import math
import re
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
from urllib.error import HTTPError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

BROWSER_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36")


class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "noscript"}:
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in {"script", "style", "noscript"}:
            self.skip = max(0, self.skip - 1)

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def normalized(text):
    collapsed = " ".join(str(text).split()).casefold()
    return re.sub(r"\s+([,.;:!?])", r"\1", collapsed)


def html_text(html):
    parser = VisibleText()
    parser.feed(html)
    return " ".join(parser.parts)


def pdf_text(data):
    """Court opinions, bills and agency reports are often PDF-only primary records."""
    import io
    import logging
    from pypdf import PdfReader
    logging.getLogger("pypdf").setLevel(logging.ERROR)  # font-encoding notices are not audit findings
    return " ".join((page.extract_text() or "") for page in PdfReader(io.BytesIO(data)).pages)


def retrieve(url):
    try:
        return retrieve_http(url)
    except (HTTPError, TimeoutError, OSError) as error:
        if isinstance(error, HTTPError) and error.code not in (401, 403):
            raise
        # Bot walls and slow/intermittent endpoints fall back to Chromium
        return retrieve_browser(url)


def retrieve_http(url):
    req = Request(url, headers={"User-Agent": "Mozilla/5.0 (2moroBrief source audit)"})
    with urlopen(req, timeout=20) as response:
        data = response.read(16_000_001)
        if len(data) > 16_000_000:
            raise ValueError("Source exceeds 16 MB retrieval limit")
        content_type = response.headers.get_content_type()
        if content_type == "application/pdf":
            return pdf_text(data), response.geturl(), hashlib.sha256(data).hexdigest()
        if content_type not in {"text/html", "text/plain", "application/json"}:
            raise ValueError(f"Unsupported source format {content_type}; use a readable primary page")
        text = data.decode(response.headers.get_content_charset() or "utf-8", errors="replace")
        if content_type == "text/html":
            text = html_text(text)
        return text, response.geturl(), hashlib.sha256(data).hexdigest()


def retrieve_browser(url):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            page = browser.new_page(user_agent=BROWSER_UA)
            response = page.goto(url, wait_until="domcontentloaded", timeout=25000)
            if response is None or response.status >= 400:
                raise ValueError(f"Source returned HTTP {response.status if response else 'none'} in browser")
            page.wait_for_timeout(1500)
            title = page.title().lower()
            if any(marker in title for marker in ("just a moment", "access denied", "verify you are human", "security challenge")):
                raise ValueError("Source is blocked by an access or browser challenge")
            html = page.content()
            final_url = page.url
        finally:
            browser.close()
    data = html.encode("utf-8")
    return html_text(html), final_url, hashlib.sha256(data).hexdigest()


def audit_live(brief, fetch=retrieve):
    from tools.editorial_gate import digest_json
    report = {"ok": True, "checked_at": datetime.now(timezone.utc).isoformat(), "scope": "Live retrieval, declared excerpt and statistic/quote matching; editorial meaning and publication dates require source review", "checks": [], "sources": []}
    report['brief_sha256'] = digest_json(brief)
    bodies = {}
    if not isinstance(brief.get("sources"), list) or not brief["sources"]:
        report["ok"] = False
        report["checks"].append({"status": "FAIL", "message": "At least one declared source is required"})
        return report
    for i, source in enumerate(brief.get("sources", [])):
        try:
            url = source["url"]
            parsed = urlparse(url)
            if parsed.scheme not in {"http", "https"} or not parsed.hostname:
                raise ValueError("Source requires an absolute HTTP(S) URL")
            published = date.fromisoformat(source.get("date", ""))
            if published > date.today():
                raise ValueError("Publication date is in the future")
            if url not in bodies:
                bodies[url] = fetch(url)
            body, final_url, digest = bodies[url]
            excerpt = source.get("excerpt")
            if fetch is retrieve and (len(normalized(body)) < 80 or (excerpt and normalized(excerpt) not in normalized(body))):
                bodies[url] = retrieve_browser(url)
                body, final_url, digest = bodies[url]
            if len(normalized(body)) < 80:
                raise ValueError("Source page has insufficient readable text")
            if excerpt and normalized(excerpt) not in normalized(body):
                raise ValueError("Declared source excerpt was not found on the live page")
            report["sources"].append({"url": url, "final_url": final_url, "sha256": digest, "date": source["date"]})
        except Exception as exc:
            report["ok"] = False
            report["checks"].append({"source": i + 1, "status": "FAIL", "message": str(exc)})

    for i, shot in enumerate(brief.get("shots", [])):
        if shot.get("type") not in {"stat", "quote"}:
            continue
        linked = shot.get("source_url")
        relevant = [s for s in brief.get("sources", []) if not linked or s.get("url") == linked]
        supported = False
        for source in relevant:
            if source.get("url") not in bodies:
                continue
            body = normalized(bodies[source["url"]][0])
            claim = normalized(source.get("claim", ""))
            if shot["type"] == "quote":
                quote = normalized(shot.get("quoteText", ""))
                supported = bool(quote) and quote in body
            else:
                try:
                    number = float(shot["statValue"])
                    if not math.isfinite(number):
                        continue
                    value = format(Decimal(str(shot["statValue"])), "f")
                    if "." in value:
                        value = value.rstrip("0").rstrip(".")
                except (KeyError, ValueError, TypeError, InvalidOperation):
                    continue
                pattern = r"(?<![\d.])" + re.escape(value) + r"(?![\d.])"
                # A number elsewhere on the page (navigation, a date, another
                # metric) cannot support the declared passage. Production
                # requires excerpts; retain legacy standalone audits without one.
                excerpt = normalized(source.get("excerpt", ""))
                evidence = excerpt if excerpt else body
                supported = bool(re.search(pattern, evidence.replace(",", ""))
                                 and re.search(pattern, body.replace(",", ""))
                                 and re.search(pattern, claim.replace(",", "")))
            if supported:
                break
        report["checks"].append({"shot": i + 1, "status": "PASS" if supported else "FAIL", "message": "Source evidence match" if supported else "Statistic missing from declared excerpt/claim or exact quote missing from linked live source; review evidence"})
        report["ok"] &= supported
    return report
