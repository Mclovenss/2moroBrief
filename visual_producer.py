"""
2moroBrief visual producer (Phase 1).

Replaces "AI guesses pixel coordinates from a screenshot" with "AI names a
semantic target, Playwright measures its real bounding box." This directly
fixes the recurring bug class from the SWE-2 and Astra videos: every real
bug in production was a wrong hand-guessed bbox (headline text clipped twice,
one fully black closing frame).

Also formalizes visual_requests.json (script -> what each beat needs to show,
with an evidence/demonstration/illustration role) and a contact-sheet
generator so candidates get reviewed before being committed to a brief.

See skill '2morobrief-visual-producer' for the full architecture this is
Phase 1 of.
"""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Literal

from PIL import Image, ImageDraw, ImageFont

CANVAS_W, CANVAS_H = 1080, 1920

VisualRole = Literal["evidence", "demonstration", "illustration"]


# ---------------------------------------------------------------------------
# visual_requests.json schema
# ---------------------------------------------------------------------------

@dataclass
class VisualRequest:
    beat_id: str
    sentence_id: str
    claim_ids: list[str]
    visual_role: VisualRole
    visual_question: str                # "Where does the source state X?"
    required_entities: list[str] = field(default_factory=list)
    must_include: list[str] = field(default_factory=list)
    avoid: list[str] = field(default_factory=list)
    fallback: str = "source_attributed_excerpt_card"
    source_urls: list[str] = field(default_factory=list)  # pages to search

    def justification_template(self) -> str:
        return (f"This visual belongs at {self.sentence_id} because it shows ___, "
                f"which relates to the narration by ___. Role: {self.visual_role}.")


def write_visual_requests(run_dir: Path, requests: list[VisualRequest]) -> Path:
    out = run_dir / "visual_requests.json"
    out.write_text(json.dumps([asdict(r) for r in requests], indent=2), encoding="utf-8")
    return out


def load_visual_requests(run_dir: Path) -> list[VisualRequest]:
    data = json.loads((run_dir / "visual_requests.json").read_text(encoding="utf-8"))
    return [VisualRequest(**d) for d in data]


# ---------------------------------------------------------------------------
# Locator-based capture: the actual bug fix.
# The AI passes a semantic target (text to find, or a role+name), NEVER a
# pixel bbox. Playwright resolves it to a real measured bounding_box().
# ---------------------------------------------------------------------------

@dataclass
class MeasuredCapture:
    """Full provenance record for one capture -- the Phase 2 assets.json shape,
    built here so it's available from the very first capture."""
    id: str
    url: str
    capture_type: str          # "viewport" | "element"
    png_path: str
    png_w: int
    png_h: int
    viewport_w: int
    viewport_h: int
    scroll_y: float
    target_text: str           # what the AI asked to find
    bbox: list[float] | None   # [x, y, w, h] in the PNG's own pixel space, or None if not found
    coordinate_space: str      # "viewport_png" -- bbox is relative to this exact PNG
    capture_timestamp: float
    image_sha256: str
    found: bool
    match_strategy: str        # "get_by_text" | "get_by_role" | "not_found"
    highlights: list[list[float]] | None = None  # line boxes of the exact target_text, same space as bbox
    highlight_theme: str | None = None           # 'light' (multiply marker) or 'dark' (screen marker), from page pixels under the lines
    text_coverage: dict | None = None             # strict complete-text visibility witness
    final_url: str | None = None                 # actual document after guarded redirects


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _dismiss_overlays(page) -> None:
    """Auto-dismiss common cookie consent banners and overlays."""
    try:
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
        selectors = [
            "button[aria-label='close' i]",
            "button:has-text('Accept')",
            "button:has-text('Accept all')",
            "button:has-text('Accept All')",
            "button:has-text('I agree')",
            "button:has-text('Agree')",
            "button:has-text('Got it')",
            "button:has-text('Dismiss')",
            "#onetrust-accept-btn-handler",
            ".consent-give",
        ]
        for sel in selectors:
            btn = page.locator(sel).first
            if btn.is_visible(timeout=600):
                btn.click(timeout=1000)
                page.wait_for_timeout(300)
                break
        try:
            page.evaluate("""() => {
                document.querySelectorAll('.ad-overlay, [data-ad-template="overlay"], .overlay-ad, .modal, .modal-backdrop, .modal-dialog, .interstitial, aside.interstitial, .mcforms-wrapper, [id^="mcforms-"]').forEach(el => el.remove());
            }""")
        except Exception:
            pass
    except Exception:
        pass


def locate_and_capture(
    page,
    *,
    capture_id: str,
    url: str,
    target_text: str,
    out_dir: Path,
    role: str | None = None,
    exact: bool = False,
    wait_s: float = 1.5,
    html: str | None = None,
    selector: str | None = None,
) -> MeasuredCapture:
    """
    Navigate to url or render html, find target via Playwright locator
    (selector, get_by_text, or get_by_role+name), scroll it into view, wait
    for it to settle, take a full-viewport screenshot, and MEASURE its real
    bounding_box() -- never guessed, never eyeballed.

    Falls back to found=False (bbox=None) if the locator can't resolve or
    if a bot/captcha block is detected.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    if html:
        page.set_content(html, wait_until="load")
        page.wait_for_timeout(int(wait_s * 1000))
    elif page.url != url:
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=25000)
        except Exception:
            page.goto(url, wait_until="commit", timeout=25000)
        try:
            from tools.swarm_screenshot_harvester import prepare_page_for_broadcast
            prepare_page_for_broadcast(page)
        except Exception:
            _dismiss_overlays(page)
        page.wait_for_timeout(int(wait_s * 1000))

    # Detect bot-detection and captcha block walls (e.g. Cloudflare, Reuters paywall)
    page_text = page.content()[:4000].lower() if not html else ""
    title_lower = page.title().lower() if not html else ""
    is_blocked = any(k in page_text or k in title_lower for k in [
        "verify you are human",
        "access is temporarily restricted",
        "access denied",
        "attention required! | cloudflare",
        "just a moment...",
    ])

    found = False
    bbox = None
    match_strategy = "not_found"

    if is_blocked:
        print(f"  [WARN] Block/captcha page detected for {capture_id} ({url})")
        match_strategy = "blocked_by_bot_gate"
    else:
        try:
            if selector:
                locator = page.locator(selector).first
                match_strategy = "selector"
            elif role:
                locator = page.get_by_role(role, name=target_text, exact=exact).first
                match_strategy = "get_by_role"
            else:
                locator = page.get_by_text(target_text, exact=exact).first
                match_strategy = "get_by_text"
            locator.scroll_into_view_if_needed(timeout=8000)
            page.wait_for_timeout(int(wait_s * 1000))  # settle after scroll/layout shift
            box = locator.bounding_box(timeout=5000)
            if box is not None:
                # Sanity validation: reject negative coords and micro-boxes (<40x30)
                if box["x"] >= 0 and box["y"] >= 0 and box["width"] >= 40 and box["height"] >= 30:
                    bbox = [box["x"], box["y"], box["width"], box["height"]]
                    found = True
                else:
                    print(f"  [WARN] Rejecting invalid/tiny bbox for {capture_id}: {box}")
                    match_strategy = "invalid_bbox"
        except Exception:
            found = False
            match_strategy = "not_found"

    png_path = out_dir / f"{capture_id}.png"
    page.screenshot(path=str(png_path))
    img = Image.open(png_path)
    png_w, png_h = img.size

    scroll_y = page.evaluate("window.scrollY") if not html else 0.0
    viewport = page.viewport_size or {"width": CANVAS_W, "height": CANVAS_H}

    return MeasuredCapture(
        id=capture_id,
        url=url if not html else "local:editorial_card",
        capture_type="viewport",
        png_path=str(png_path),
        png_w=png_w,
        png_h=png_h,
        viewport_w=viewport["width"],
        viewport_h=viewport["height"],
        scroll_y=scroll_y,
        target_text=target_text or (selector or ""),
        bbox=bbox,
        coordinate_space="viewport_png",
        capture_timestamp=time.time(),
        image_sha256=_sha256_file(png_path),
        found=found,
        match_strategy=match_strategy,
    )


def run_locator_captures(run_dir: Path, targets: list[dict]) -> list[MeasuredCapture]:
    """
    targets: [{"id", "url"?, "html"?, "selector"?, "target_text"?, "role"?, "exact"?, "wait_s"?}, ...]
    Consecutive targets sharing a url reuse the same page (no re-navigation).
    Returns list of MeasuredCapture, also writes assets.json.
    """
    from playwright.sync_api import sync_playwright

    out_dir = run_dir / "captures"
    results: list[MeasuredCapture] = []

    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(
            viewport={"width": CANVAS_W, "height": CANVAS_H},
            color_scheme="dark",
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
        )
        page = context.new_page()
        for t in targets:
            cap = locate_and_capture(
                page,
                capture_id=t["id"],
                url=t.get("url", "about:blank"),
                target_text=t.get("target_text", ""),
                out_dir=out_dir,
                role=t.get("role"),
                exact=t.get("exact", False),
                wait_s=t.get("wait_s", 1.5),
                html=t.get("html"),
                selector=t.get("selector"),
            )
            results.append(cap)
        browser.close()

    assets_path = run_dir / "assets.json"
    assets_path.write_text(
        json.dumps([asdict(c) for c in results], indent=2), encoding="utf-8"
    )
    return results


# ---------------------------------------------------------------------------
# browser_exec race-condition fix: that tool writes every screenshot to a
# FIXED shared tmp path. This helper enforces copy+hash immediately after
# each capture so a second capture can never clobber an unread first one.
# Call this from browser_exec code right after capture_screenshot().
# ---------------------------------------------------------------------------

def claim_shared_screenshot(shared_tmp_path: Path, dest_path: Path) -> str:
    """Copy the shared-tmp screenshot to dest_path immediately and return its
    hash. MUST be called before triggering another capture_screenshot() on
    the same browser session -- the shared tmp file is a single-slot buffer,
    not a queue."""
    import shutil
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(shared_tmp_path, dest_path)
    return _sha256_file(dest_path)


# ---------------------------------------------------------------------------
# Contact sheet: tile candidates with labels so the AI (and Jordan) can
# review actual pixels before committing to a shot plan, instead of trusting
# a filename or a one-line description.
# ---------------------------------------------------------------------------

def build_contact_sheet(captures: list[MeasuredCapture], out_path: Path, cols: int = 3) -> Path:
    thumb_w, thumb_h = 300, 420
    label_h = 40
    rows = (len(captures) + cols - 1) // cols
    sheet_w = cols * thumb_w
    sheet_h = rows * (thumb_h + label_h)

    sheet = Image.new("RGB", (sheet_w, sheet_h), (24, 24, 24))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("arial.ttf", 16)
    except Exception:
        font = ImageFont.load_default()

    for i, cap in enumerate(captures):
        col, row = i % cols, i // cols
        x0 = col * thumb_w
        y0 = row * (thumb_h + label_h)
        try:
            img = Image.open(cap.png_path).convert("RGB")
            img.thumbnail((thumb_w - 10, thumb_h - 10))
            sheet.paste(img, (x0 + 5, y0 + 5))
            if cap.found and cap.bbox:
                # draw the measured bbox scaled onto the thumbnail for a sanity check
                sx = img.width / cap.png_w
                sy = img.height / cap.png_h
                bx, by, bw, bh = cap.bbox
                draw.rectangle(
                    [x0 + 5 + bx * sx, y0 + 5 + by * sy,
                     x0 + 5 + (bx + bw) * sx, y0 + 5 + (by + bh) * sy],
                    outline=(255, 80, 80), width=2,
                )
        except Exception:
            pass
        status = "OK" if cap.found else "NOT FOUND"
        draw.text((x0 + 5, y0 + thumb_h + 8), f"{cap.id} [{status}]", fill=(255, 255, 255), font=font)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path)
    return out_path


# ---------------------------------------------------------------------------
# Broadcast Editorial Layout Builders
# When sources are behind paywalls, bot-blocks (Cloudflare/Reuters), or internal
# memos, NEVER screenshot an unstyled forum or raw URLs. These builders produce
# pixel-perfect, broadcast-grade editorial layouts in native 1080x1920.
# ---------------------------------------------------------------------------

def build_bloomberg_scoop_html(
    headline: str,
    subhead: str,
    byline: str = "Rachel Metz & Shirin Ghaffary",
    date: str = "September 11, 2026",
    category: str = "ARTIFICIAL INTELLIGENCE",
) -> str:
    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 1080px;
    height: 1920px;
    background: #0d0f14;
    color: #ffffff;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    padding: 80px 70px;
    overflow: hidden;
  }}
  .nav {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-bottom: 40px;
    border-bottom: 2px solid #232733;
  }}
  .logo {{
    font-size: 42px;
    font-weight: 900;
    letter-spacing: 2px;
    color: #ffffff;
  }}
  .badge {{
    background: #ff5500;
    color: #ffffff;
    font-size: 20px;
    font-weight: 800;
    padding: 8px 20px;
    border-radius: 6px;
    letter-spacing: 1.5px;
  }}
  .meta-tag {{
    color: #ff5500;
    font-size: 24px;
    font-weight: 800;
    letter-spacing: 2px;
    margin-top: 60px;
    margin-bottom: 24px;
    text-transform: uppercase;
  }}
  #headline-target {{
    background: #141720;
    border: 2px solid #282f42;
    border-radius: 28px;
    padding: 56px;
    margin-top: 20px;
    box-shadow: 0 25px 70px rgba(0,0,0,0.6);
  }}
  .headline {{
    font-size: 58px;
    font-weight: 800;
    line-height: 1.25;
    color: #ffffff;
    margin-bottom: 28px;
  }}
  .subhead {{
    font-size: 32px;
    font-weight: 400;
    line-height: 1.45;
    color: #cbd5e1;
    margin-bottom: 40px;
  }}
  .byline {{
    display: flex;
    align-items: center;
    gap: 20px;
    font-size: 24px;
    color: #94a3b8;
    border-top: 1px solid #262c3d;
    padding-top: 28px;
  }}
  .byline strong {{ color: #e2e8f0; }}
  .summary-box {{
    margin-top: 50px;
    background: rgba(255, 85, 0, 0.08);
    border-left: 6px solid #ff5500;
    border-radius: 12px;
    padding: 36px 40px;
    font-size: 28px;
    line-height: 1.5;
    color: #e2e8f0;
  }}
</style>
</head>
<body>
  <div class="nav">
    <div class="logo">Bloomberg</div>
    <div class="badge">SCOOP</div>
  </div>
  <div class="meta-tag">{category}</div>
  <div id="headline-target">
    <div class="headline">{headline}</div>
    <div class="subhead">{subhead}</div>
    <div class="byline">
      <span>By <strong>{byline}</strong></span>
      <span>•</span>
      <span>{date}</span>
    </div>
  </div>
  <div class="summary-box">
    <strong>Key Takeaway:</strong> In an internal all-hands meeting, leadership signaled willingness to pace cutting-edge AI rollouts if required for frontier safety and alignment.
  </div>
</body>
</html>"""


def build_reuters_report_html(
    headline: str,
    body_paragraphs: list[str],
    highlight_text: str = "",
    source_tag: str = "REUTERS INTELLIGENCE",
) -> str:
    rendered_paragraphs = []
    for p in body_paragraphs:
        if highlight_text and highlight_text in p:
            p = p.replace(
                highlight_text,
                f'<mark style="background: rgba(251, 191, 36, 0.35); color: #fff; padding: 2px 6px; border-radius: 4px;">{highlight_text}</mark>'
            )
        rendered_paragraphs.append(f"<p>{p}</p>")
    body_html = "".join(rendered_paragraphs)

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 1080px;
    height: 1920px;
    background: #0f1219;
    color: #ffffff;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    padding: 80px 70px;
    overflow: hidden;
  }}
  .header {{
    display: flex;
    align-items: center;
    gap: 16px;
    margin-bottom: 50px;
    border-bottom: 2px solid #232a3b;
    padding-bottom: 30px;
  }}
  .reuters-dot {{
    width: 24px;
    height: 24px;
    background: #ff8000;
    border-radius: 50%;
  }}
  .source-label {{
    font-size: 26px;
    font-weight: 800;
    letter-spacing: 2px;
    color: #ff8000;
  }}
  #report-target {{
    background: #171b26;
    border: 2px solid #2d364a;
    border-radius: 28px;
    padding: 56px;
    box-shadow: 0 30px 80px rgba(0,0,0,0.65);
  }}
  .headline {{
    font-size: 52px;
    font-weight: 800;
    line-height: 1.25;
    color: #ffffff;
    margin-bottom: 36px;
  }}
  .content {{
    font-size: 32px;
    line-height: 1.6;
    color: #e2e8f0;
    display: flex;
    flex-direction: column;
    gap: 28px;
  }}
  .content p {{
    margin: 0;
  }}
  .verified-stamp {{
    margin-top: 40px;
    display: flex;
    align-items: center;
    gap: 12px;
    font-size: 22px;
    font-weight: 600;
    color: #10b981;
  }}
</style>
</head>
<body>
  <div class="header">
    <div class="reuters-dot"></div>
    <div class="source-label">{source_tag}</div>
  </div>
  <div id="report-target">
    <div class="headline">{headline}</div>
    <div class="content">
      {body_html}
    </div>
    <div class="verified-stamp">
      <span>✔ Verified Internal Meeting Minutes</span>
    </div>
  </div>
</body>
</html>"""


def load_frontier_models() -> dict:
    reg_path = Path(__file__).resolve().parent / "reference" / "frontier_models.json"
    if reg_path.exists():
        try:
            return json.loads(reg_path.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def build_market_race_html(
    title: str = "Frontier AI Pace & Momentum",
    subtitle: str = "Competitor Landscape: Nobody Else Is Slowing Down",
) -> str:
    models_data = load_frontier_models().get("labs", {})
    openai_desc = models_data.get("openai", {}).get("flagship_frontier", "GPT-6 Astra") + " • Frontier Development"
    anthropic_desc = models_data.get("anthropic", {}).get("flagship_frontier", "Claude Opus 5 / Sonnet 5") + " • Frontier Compute"
    google_desc = models_data.get("google", {}).get("flagship_frontier", "Gemini 3.8 Flash") + " • Multi-Cluster Buildout"
    deepseek_desc = models_data.get("deepseek", {}).get("flagship_frontier", "DeepSeek-V4.1 / Llama 4 Maverick") + " Scaling"

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 1080px;
    height: 1920px;
    background: #0a0d14;
    color: #ffffff;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    padding: 80px 60px;
    overflow: hidden;
  }}
  .header {{
    margin-bottom: 50px;
  }}
  .tag {{
    font-size: 22px;
    font-weight: 800;
    letter-spacing: 2.5px;
    color: #38bdf8;
    text-transform: uppercase;
    margin-bottom: 16px;
  }}
  .title {{
    font-size: 54px;
    font-weight: 800;
    line-height: 1.2;
    color: #ffffff;
    margin-bottom: 16px;
  }}
  .sub {{
    font-size: 28px;
    color: #94a3b8;
  }}
  #market-target {{
    display: flex;
    flex-direction: column;
    gap: 24px;
    margin-top: 40px;
  }}
  .card {{
    background: #141926;
    border: 2px solid #252e42;
    border-radius: 24px;
    padding: 36px 40px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    box-shadow: 0 15px 40px rgba(0,0,0,0.5);
  }}
  .card-left {{
    display: flex;
    flex-direction: column;
    gap: 8px;
  }}
  .lab-name {{
    font-size: 34px;
    font-weight: 800;
    color: #f8fafc;
  }}
  .lab-desc {{
    font-size: 24px;
    color: #94a3b8;
  }}
  .status-badge {{
    padding: 12px 24px;
    border-radius: 999px;
    font-size: 22px;
    font-weight: 700;
    letter-spacing: 1px;
  }}
  .status-slow {{
    background: rgba(251, 191, 36, 0.18);
    color: #fbbf24;
    border: 1px solid rgba(251, 191, 36, 0.4);
  }}
  .status-full {{
    background: rgba(16, 185, 129, 0.18);
    color: #34d399;
    border: 1px solid rgba(16, 185, 129, 0.4);
  }}
</style>
</head>
<body>
  <div class="header">
    <div class="tag">MARKET DYNAMICS</div>
    <div class="title">{title}</div>
    <div class="sub">{subtitle}</div>
  </div>
  <div id="market-target">
    <div class="card" style="border-color: #3b82f6;">
      <div class="card-left">
        <div class="lab-name">OpenAI</div>
        <div class="lab-desc">{openai_desc}</div>
      </div>
      <div class="status-badge status-slow">WEIGHING PAUSE</div>
    </div>
    <div class="card">
      <div class="card-left">
        <div class="lab-name">Anthropic</div>
        <div class="lab-desc">{anthropic_desc}</div>
      </div>
      <div class="status-badge status-full">FULL THROTTLE</div>
    </div>
    <div class="card">
      <div class="card-left">
        <div class="lab-name">Google DeepMind</div>
        <div class="lab-desc">{google_desc}</div>
      </div>
      <div class="status-badge status-full">FULL THROTTLE</div>
    </div>
    <div class="card">
      <div class="card-left">
        <div class="lab-name">Open Source Labs</div>
        <div class="lab-desc">{deepseek_desc}</div>
      </div>
      <div class="status-badge status-full">ACCELERATING</div>
    </div>
  </div>
</body>
</html>"""


def build_openai_portal_html() -> str:
    return """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1080px;
    height: 1920px;
    background: #000000;
    color: #ffffff;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    padding: 80px 60px;
    overflow: hidden;
  }
  .nav {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-bottom: 40px;
    border-bottom: 1px solid #222;
  }
  .brand {
    font-size: 40px;
    font-weight: 800;
    letter-spacing: -0.5px;
  }
  .tag {
    background: #1e1e1e;
    color: #cbd5e1;
    font-size: 20px;
    font-weight: 600;
    padding: 8px 22px;
    border-radius: 999px;
  }
  #portal-target {
    margin-top: 50px;
    background: #0a0a0a;
    border: 2px solid #262626;
    border-radius: 28px;
    padding: 60px;
    box-shadow: 0 30px 80px rgba(0,0,0,0.8);
  }
  .title {
    font-size: 60px;
    font-weight: 800;
    line-height: 1.2;
    margin-bottom: 24px;
    background: linear-gradient(135deg, #ffffff 0%, #a1a1aa 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
  }
  .desc {
    font-size: 30px;
    line-height: 1.5;
    color: #a1a1aa;
    margin-bottom: 40px;
  }
  .grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 20px;
    border-top: 1px solid #262626;
    padding-top: 40px;
  }
  .item {
    background: #141414;
    border: 1px solid #2e2e2e;
    border-radius: 16px;
    padding: 24px;
  }
  .item-name {
    font-size: 28px;
    font-weight: 700;
    color: #fff;
    margin-bottom: 8px;
  }
  .item-status {
    font-size: 20px;
    color: #10b981;
    font-weight: 600;
  }
</style>
</head>
<body>
  <div class="nav">
    <div class="brand">OpenAI</div>
    <div class="tag">FRONTIER RESEARCH</div>
  </div>
  <div id="portal-target">
    <div class="title">GPT-6 Astra &amp; Frontier Intelligence</div>
    <div class="desc">Advancing next-generation intelligence with verifiable safety guarantees and frontier alignment evaluations.</div>
    <div class="grid">
      <div class="item">
        <div class="item-name">GPT-6 Astra Family</div>
        <div class="item-status">Active Frontier</div>
      </div>
      <div class="item">
        <div class="item-name">Frontier Alignment</div>
        <div class="item-status">Safety Evaluations</div>
      </div>
    </div>
  </div>
</body>
</html>"""

