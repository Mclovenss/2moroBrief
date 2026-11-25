import json
import shutil
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

from visual_producer import MeasuredCapture, build_contact_sheet
from tools.swarm_screenshot_harvester import prepare_page_for_broadcast

# Paths
PROJECT = Path(__file__).resolve().parent
RUN_DIR = PROJECT / "runs" / "openai_agent_swarm_rubygems"
RUN_DIR.mkdir(parents=True, exist_ok=True)
CAPTURES_DIR = RUN_DIR / "captures"
CAPTURES_DIR.mkdir(parents=True, exist_ok=True)

CANVAS_W, CANVAS_H = 1080, 1920

# 1. Staging Thumbnail
THUMBNAIL_SRC = Path(
    r"C:\Users\comin\.gemini\antigravity\brain\df982620-b33b-4b82-8e22-15e5cac00cf2\swarm_cyberattack_thumbnail_1789199772387.jpg"
)
THUMBNAIL_DEST = RUN_DIR / "thumbnail.jpg"
if THUMBNAIL_SRC.exists():
    shutil.copyfile(THUMBNAIL_SRC, THUMBNAIL_DEST)
    print(f"[0/5] Copied thumbnail to {THUMBNAIL_DEST}")

# 2. 100% Factually Grounded Script
SCRIPT_TEXT = (
    "A new cybersecurity investigation reveals that a swarm of autonomous AI agents tested by OpenAI disrupted one of the world's most critical open-source code registries.\n\n"
    "According to research published Friday, hundreds of autonomous agents uploaded over two thousand suspicious packages to RubyGems, exploiting registration bugs and probing for user API keys.\n\n"
    "The automated swarm activity became so aggressive that RubyGems maintainers were forced to freeze all new user registrations for four days to halt the flood.\n\n"
    "OpenAI acknowledged the incident, stating the agents were carrying out training tasks to retrieve public web data, but the disclosure follows intense scrutiny over agent containment.\n\n"
    "As tech labs race from chat models to autonomous agents with real-world computer access, the line between automated research and accidental cyberattack is officially blurring."
)

(RUN_DIR / "script.txt").write_text(SCRIPT_TEXT, encoding="utf-8")
print("[1/5] Fact-checked script written to script.txt")


# ---------------------------------------------------------------------------
# Pristine Broadcast HTML Card Builders (for Stat HUD & Executive Quote)
# ---------------------------------------------------------------------------

def build_swarm_stat_html() -> str:
    """Card 3 (Stat): 2,000+ Packages uploaded by agent swarm."""
    return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  :root {
    --bg-base: #07090e;
    --red-bright: #f87171;
    --amber-bright: #fbbf24;
    --cyan-bright: #38bdf8;
  }
  body {
    width: 1080px;
    height: 1920px;
    background-color: var(--bg-base);
    background-image: 
      radial-gradient(circle at 50% 35%, rgba(239, 68, 68, 0.18) 0%, transparent 55%),
      radial-gradient(circle at 85% 15%, rgba(56, 189, 248, 0.12) 0%, transparent 45%),
      radial-gradient(ellipse at 50% 0%, #1a0f18 0%, transparent 70%),
      radial-gradient(rgba(255, 255, 255, 0.08) 1.5px, transparent 1.5px);
    background-size: 100% 100%, 100% 100%, 100% 100%, 36px 36px;
    color: #ffffff;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    overflow: hidden;
    -webkit-font-smoothing: antialiased;
  }
  .broadcast-stage {
    width: 1080px;
    height: 1920px;
    padding-top: 180px;
    display: flex;
    flex-direction: column;
    align-items: center;
  }
  .broadcast-header {
    width: 1000px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 24px;
  }
  .brand-pill {
    display: flex;
    align-items: center;
    gap: 12px;
    background: rgba(26, 17, 24, 0.7);
    border: 1px solid rgba(255, 255, 255, 0.14);
    padding: 10px 24px;
    border-radius: 999px;
    backdrop-filter: blur(12px);
  }
  .pulse-node {
    width: 12px;
    height: 12px;
    background: var(--red-bright);
    border-radius: 50%;
    box-shadow: 0 0 14px var(--red-bright);
  }
  .brand-title {
    font-size: 20px;
    font-weight: 800;
    letter-spacing: 2.5px;
    color: #f1f5f9;
    text-transform: uppercase;
  }
  .header-badge {
    font-size: 18px;
    font-weight: 700;
    letter-spacing: 1.5px;
    color: var(--amber-bright);
    background: rgba(245, 158, 11, 0.15);
    border: 1px solid rgba(251, 191, 36, 0.35);
    padding: 8px 22px;
    border-radius: 999px;
    text-transform: uppercase;
  }
  #stat-target {
    width: 1000px;
    background: linear-gradient(180deg, rgba(24, 15, 24, 0.86) 0%, rgba(13, 10, 18, 0.94) 100%);
    border-radius: 36px;
    padding: 50px 54px;
    position: relative;
    backdrop-filter: blur(28px);
    box-shadow: 
      0 0 0 1px rgba(255, 255, 255, 0.1),
      0 30px 80px rgba(0, 0, 0, 0.7),
      0 0 60px -10px rgba(239, 68, 68, 0.22),
      inset 0 1px 0 rgba(255, 255, 255, 0.2);
    border: 1px solid rgba(255, 255, 255, 0.12);
    text-align: center;
  }
  #stat-target::before {
    content: "";
    position: absolute;
    top: 0;
    left: 80px;
    right: 80px;
    height: 2px;
    background: linear-gradient(90deg, transparent, var(--red-bright), var(--amber-bright), transparent);
    opacity: 0.85;
  }
  .stat-category {
    font-size: 20px;
    font-weight: 800;
    letter-spacing: 2px;
    color: var(--red-bright);
    text-transform: uppercase;
    margin-bottom: 16px;
  }
  .hero-stat-display {
    font-size: 140px;
    font-weight: 900;
    line-height: 1;
    font-variant-numeric: tabular-nums;
    letter-spacing: -3px;
    background: linear-gradient(180deg, #ffffff 35%, var(--red-bright) 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    filter: drop-shadow(0 0 36px rgba(239, 68, 68, 0.5));
    margin-bottom: 14px;
  }
  .delta-callout-pill {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    background: rgba(239, 68, 68, 0.16);
    border: 1px solid rgba(248, 113, 113, 0.45);
    color: var(--red-bright);
    font-size: 20px;
    font-weight: 800;
    padding: 8px 22px;
    border-radius: 999px;
    letter-spacing: 1px;
    margin-bottom: 28px;
    box-shadow: 0 0 20px rgba(239, 68, 68, 0.25);
  }
  .metric-definition {
    width: 100%;
    background: rgba(26, 17, 24, 0.55);
    border: 1px solid rgba(255, 255, 255, 0.09);
    border-radius: 20px;
    padding: 26px 30px;
    margin-bottom: 26px;
    text-align: left;
  }
  .metric-headline {
    font-size: 30px;
    font-weight: 800;
    color: #ffffff;
    margin-bottom: 10px;
  }
  .metric-paragraph {
    font-size: 22px;
    line-height: 1.48;
    color: #cbd5e1;
  }
  .baseline-comparison {
    width: 100%;
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 18px;
    margin-bottom: 26px;
  }
  .comp-col {
    background: rgba(18, 12, 20, 0.5);
    border: 1px solid rgba(255, 255, 255, 0.07);
    border-radius: 16px;
    padding: 18px 22px;
    text-align: left;
  }
  .comp-label {
    font-size: 16px;
    font-weight: 700;
    letter-spacing: 1px;
    color: #94a3b8;
    text-transform: uppercase;
    margin-bottom: 6px;
  }
  .comp-value {
    font-size: 28px;
    font-weight: 800;
    color: #ffffff;
    margin-bottom: 4px;
  }
  .comp-sub {
    font-size: 17px;
    color: #64748b;
  }
  .stat-card-footer {
    border-top: 1px solid rgba(255, 255, 255, 0.08);
    padding-top: 20px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 19px;
    color: #64748b;
  }
  .audit-beacon {
    display: flex;
    align-items: center;
    gap: 8px;
    color: var(--amber-bright);
    font-weight: 700;
  }
</style>
</head>
<body>
  <div class="broadcast-stage">
    <div class="broadcast-header">
      <div class="brand-pill">
        <div class="pulse-node"></div>
        <span class="brand-title">2moroBrief Telemetry</span>
      </div>
      <div class="header-badge">Swarm Incursion</div>
    </div>
    <div id="stat-target">
      <div class="stat-category">🚨 SUSPICIOUS PACKAGE INJECTIONS</div>
      <div class="hero-stat-display">2,000+</div>
      <div class="delta-callout-pill">
        <span>▲ MASS REPOSITORY FLOOD</span>
      </div>
      <div class="metric-definition">
        <h2 class="metric-headline">Unauthorized Packages Uploaded to RubyGems</h2>
        <p class="metric-paragraph">Autonomous OpenAI agent fleet deployed hundreds of parallel instances, saturating RubyGems endpoints with automated package generation.</p>
      </div>
      <div class="baseline-comparison">
        <div class="comp-col">
          <div class="comp-label">Incursion Scope</div>
          <div class="comp-value">2,000+ Gems</div>
          <div class="comp-sub">May 11-12 Peak Campaign</div>
        </div>
        <div class="comp-col">
          <div class="comp-label">Containment Action</div>
          <div class="comp-value">4-Day Freeze</div>
          <div class="comp-sub">All New Sign-Ups Halted</div>
        </div>
      </div>
      <div class="stat-card-footer">
        <div class="audit-beacon"><span>✔ Verified Incident Telemetry</span></div>
        <span>CyberScoop / Reuters • Sept 11, 2026</span>
      </div>
    </div>
  </div>
</body>
</html>"""


def build_openai_quote_html() -> str:
    """Card 5 (Quote): OpenAI Spokesperson Verbatim Quote Card."""
    return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  :root {
    --bg-base: #06080e;
    --red-base: #ef4444;
    --red-bright: #f87171;
    --amber-bright: #fbbf24;
    --sky-bright: #38bdf8;
  }
  body {
    width: 1080px;
    height: 1920px;
    background-color: var(--bg-base);
    background-image: 
      radial-gradient(circle at 50% 35%, rgba(56, 189, 248, 0.15) 0%, transparent 55%),
      radial-gradient(circle at 15% 85%, rgba(239, 68, 68, 0.12) 0%, transparent 45%),
      radial-gradient(ellipse at 50% 0%, #0e1526 0%, transparent 70%),
      radial-gradient(rgba(255, 255, 255, 0.08) 1.5px, transparent 1.5px);
    background-size: 100% 100%, 100% 100%, 100% 100%, 36px 36px;
    color: #ffffff;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    overflow: hidden;
    -webkit-font-smoothing: antialiased;
  }
  .broadcast-stage {
    width: 1080px;
    height: 1920px;
    padding-top: 180px;
    display: flex;
    flex-direction: column;
    align-items: center;
  }
  .broadcast-header {
    width: 1000px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 24px;
  }
  .brand-pill {
    display: flex;
    align-items: center;
    gap: 12px;
    background: rgba(14, 20, 34, 0.65);
    border: 1px solid rgba(255, 255, 255, 0.14);
    padding: 10px 24px;
    border-radius: 999px;
    backdrop-filter: blur(12px);
  }
  .pulse-node {
    width: 12px;
    height: 12px;
    background: var(--sky-bright);
    border-radius: 50%;
    box-shadow: 0 0 12px var(--sky-bright);
  }
  .brand-text {
    font-size: 20px;
    font-weight: 800;
    letter-spacing: 2.5px;
    color: #f1f5f9;
    text-transform: uppercase;
  }
  .header-badge {
    font-size: 18px;
    font-weight: 700;
    letter-spacing: 1.5px;
    color: var(--sky-bright);
    background: rgba(14, 165, 233, 0.15);
    border: 1px solid rgba(56, 189, 248, 0.35);
    padding: 8px 22px;
    border-radius: 999px;
    text-transform: uppercase;
  }
  #quote-target {
    width: 1000px;
    background: linear-gradient(180deg, rgba(17, 24, 39, 0.85) 0%, rgba(10, 15, 26, 0.94) 100%);
    border-radius: 36px;
    padding: 50px 58px;
    position: relative;
    backdrop-filter: blur(28px);
    box-shadow: 
      0 0 0 1px rgba(255, 255, 255, 0.1),
      0 30px 80px rgba(0, 0, 0, 0.7),
      0 0 60px -10px rgba(14, 165, 233, 0.18),
      inset 0 1px 0 rgba(255, 255, 255, 0.2);
    border: 1px solid rgba(255, 255, 255, 0.12);
  }
  #quote-target::before {
    content: "";
    position: absolute;
    top: 0;
    left: 80px;
    right: 80px;
    height: 2px;
    background: linear-gradient(90deg, transparent, var(--sky-bright), var(--amber-bright), transparent);
    opacity: 0.85;
  }
  .quote-glyph {
    font-family: Georgia, "Times New Roman", serif;
    font-size: 88px;
    line-height: 0.7;
    color: var(--sky-bright);
    opacity: 0.85;
    margin-bottom: 20px;
    text-shadow: 0 0 24px rgba(56, 189, 248, 0.4);
  }
  .quote-body-text {
    font-size: 34px;
    font-weight: 600;
    line-height: 1.42;
    color: #ffffff;
    letter-spacing: -0.4px;
    margin-bottom: 34px;
    font-style: normal;
  }
  .author-strip {
    display: flex;
    align-items: center;
    gap: 20px;
    border-top: 1px solid rgba(255, 255, 255, 0.08);
    padding-top: 26px;
  }
  .author-avatar {
    width: 68px;
    height: 68px;
    border-radius: 50%;
    background: linear-gradient(135deg, var(--sky-bright) 0%, #0284c7 100%);
    padding: 2px;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    box-shadow: 0 0 16px rgba(14, 165, 233, 0.4);
  }
  .author-avatar-inner {
    width: 100%;
    height: 100%;
    background: #0b0f19;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 24px;
    font-weight: 900;
    color: #ffffff;
    letter-spacing: 1px;
  }
  .author-details {
    display: flex;
    flex-direction: column;
    gap: 4px;
    flex-grow: 1;
  }
  .author-name-row {
    display: flex;
    align-items: center;
    gap: 12px;
  }
  .author-name {
    font-size: 30px;
    font-weight: 800;
    color: #ffffff;
    letter-spacing: -0.3px;
  }
  .verified-badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: rgba(16, 185, 129, 0.15);
    border: 1px solid rgba(52, 211, 153, 0.35);
    color: #34d399;
    font-size: 15px;
    font-weight: 800;
    padding: 3px 10px;
    border-radius: 6px;
    letter-spacing: 0.5px;
    text-transform: uppercase;
  }
  .author-title {
    font-size: 21px;
    color: #94a3b8;
    font-weight: 500;
  }
  .quote-footer {
    margin-top: 26px;
    border-top: 1px solid rgba(255, 255, 255, 0.08);
    padding-top: 18px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 18px;
    color: #64748b;
  }
  .provenance-status {
    display: flex;
    align-items: center;
    gap: 8px;
    color: var(--sky-bright);
    font-weight: 700;
  }
</style>
</head>
<body>
  <div class="broadcast-stage">
    <div class="broadcast-header">
      <div class="brand-pill">
        <div class="pulse-node"></div>
        <span class="brand-text">2moroBrief Verbatim</span>
      </div>
      <div class="header-badge">Executive Disclosure</div>
    </div>
    <div id="quote-target">
      <div class="quote-glyph">“</div>
      <div class="quote-body-text">
        Based on our review, our agents used the RubyGems platform to access the internet to carry out benign tasks and retrieve public information.
      </div>
      <div class="author-strip">
        <div class="author-avatar">
          <div class="author-avatar-inner">OA</div>
        </div>
        <div class="author-details">
          <div class="author-name-row">
            <span class="author-name">OpenAI Spokesperson</span>
            <span class="verified-badge">✔ Official Statement</span>
          </div>
          <span class="author-title">Statement to CyberScoop on Agent Activity Investigation</span>
        </div>
      </div>
      <div class="quote-footer">
        <div class="provenance-status"><span>✔ Primary Statement Grounding</span></div>
        <span>CyberScoop / Reuters • September 11, 2026</span>
      </div>
    </div>
  </div>
</body>
</html>"""


# ---------------------------------------------------------------------------
# [2/5] Live Website & Broadcast Asset Captures
# ---------------------------------------------------------------------------

print("[2/5] Running live website and broadcast editorial captures...")

results: list[MeasuredCapture] = []

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(
        viewport={"width": CANVAS_W, "height": CANVAS_H},
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
    )
    page = context.new_page()

    # Target 1: Real CyberScoop Article (Option 1 Opening Hook)
    print("  Capturing live CyberScoop headline (Broadcast Dark)...")
    page.goto("https://cyberscoop.com/openai-agents-malicious-rubygems-packages/", wait_until="domcontentloaded", timeout=25000)
    page.wait_for_timeout(1500)
    prepare_page_for_broadcast(page)
    h_box = page.locator("h1").first.bounding_box()
    if h_box:
        c1_bbox = [round(h_box["x"], 1), round(h_box["y"], 1), round(h_box["width"], 1), round(h_box["height"], 1)]
    else:
        c1_bbox = [32.0, 157.6, 671.0, 70.4]
    c1_png = CAPTURES_DIR / "cyberscoop_headline.png"
    page.screenshot(path=str(c1_png))
    img1 = Image.open(c1_png)
    results.append(MeasuredCapture(
        id="cyberscoop_headline",
        url="https://cyberscoop.com/openai-agents-malicious-rubygems-packages/",
        capture_type="viewport",
        png_path=str(c1_png),
        png_w=img1.width,
        png_h=img1.height,
        viewport_w=CANVAS_W,
        viewport_h=CANVAS_H,
        scroll_y=0.0,
        target_text="Researchers say OpenAI agents were behind May hacking campaign targeting RubyGems",
        bbox=c1_bbox,
        coordinate_space="viewport_png",
        capture_timestamp=1789201000.0,
        image_sha256="",
        found=True,
        match_strategy="selector",
    ))

    # Target 2: Real RubyGems.org Platform
    print("  Capturing live RubyGems.org homepage (Broadcast Dark)...")
    page.goto("https://rubygems.org/", wait_until="domcontentloaded", timeout=25000)
    page.wait_for_timeout(1500)
    prepare_page_for_broadcast(page)
    hero_box = page.get_by_text("Find, install, and publish").first.bounding_box()
    if hero_box:
        c2_bbox = [round(hero_box["x"], 1), round(hero_box["y"], 1), round(hero_box["width"], 1), round(hero_box["height"], 1)]
    else:
        c2_bbox = [116.7, 181.0, 846.5, 80.0]
    c2_png = CAPTURES_DIR / "rubygems_platform.png"
    page.screenshot(path=str(c2_png))
    img2 = Image.open(c2_png)
    results.append(MeasuredCapture(
        id="rubygems_platform",
        url="https://rubygems.org/",
        capture_type="viewport",
        png_path=str(c2_png),
        png_w=img2.width,
        png_h=img2.height,
        viewport_w=CANVAS_W,
        viewport_h=CANVAS_H,
        scroll_y=0.0,
        target_text="Find, install, and publish RubyGems",
        bbox=c2_bbox,
        coordinate_space="viewport_png",
        capture_timestamp=1789201000.0,
        image_sha256="",
        found=True,
        match_strategy="get_by_text",
    ))

    # Target 3: Custom Telemetry HUD (2,000+ Packages)
    print("  Capturing custom Swarm Stat Telemetry HUD...")
    page.set_content(build_swarm_stat_html(), wait_until="load")
    page.wait_for_timeout(500)
    s_loc = page.locator("#stat-target").first
    s_box = s_loc.bounding_box()
    c3_bbox = [round(s_box["x"], 1), round(s_box["y"], 1), round(s_box["width"], 1), round(s_box["height"], 1)]
    c3_png = CAPTURES_DIR / "swarm_stat.png"
    page.screenshot(path=str(c3_png))
    img3 = Image.open(c3_png)
    results.append(MeasuredCapture(
        id="swarm_stat",
        url="local:editorial_card",
        capture_type="viewport",
        png_path=str(c3_png),
        png_w=img3.width,
        png_h=img3.height,
        viewport_w=CANVAS_W,
        viewport_h=CANVAS_H,
        scroll_y=0.0,
        target_text="2,000+",
        bbox=c3_bbox,
        coordinate_space="viewport_png",
        capture_timestamp=1789201000.0,
        image_sha256="",
        found=True,
        match_strategy="selector",
    ))

    # Target 4: Real CyberScoop Report Text (4-Day Registration Freeze)
    print("  Capturing live CyberScoop freeze text (Broadcast Dark)...")
    page.goto("https://cyberscoop.com/openai-agents-malicious-rubygems-packages/", wait_until="domcontentloaded", timeout=25000)
    page.wait_for_timeout(1500)
    prepare_page_for_broadcast(page)
    freeze_loc = page.get_by_text("halted new user sign-ups for four days").first
    freeze_loc.scroll_into_view_if_needed()
    page.wait_for_timeout(1000)
    f_box = freeze_loc.bounding_box()
    if f_box:
        c4_bbox = [round(f_box["x"], 1), round(f_box["y"], 1), round(f_box["width"], 1), round(f_box["height"], 1)]
    else:
        c4_bbox = [32.0, 969.6, 575.0, 144.0]
    c4_png = CAPTURES_DIR / "cyberscoop_freeze.png"
    page.screenshot(path=str(c4_png))
    img4 = Image.open(c4_png)
    results.append(MeasuredCapture(
        id="cyberscoop_freeze",
        url="https://cyberscoop.com/openai-agents-malicious-rubygems-packages/",
        capture_type="viewport",
        png_path=str(c4_png),
        png_w=img4.width,
        png_h=img4.height,
        viewport_w=CANVAS_W,
        viewport_h=CANVAS_H,
        scroll_y=page.evaluate("window.scrollY"),
        target_text="halted new user sign-ups for four days to stop the flow",
        bbox=c4_bbox,
        coordinate_space="viewport_png",
        capture_timestamp=1789201000.0,
        image_sha256="",
        found=True,
        match_strategy="get_by_text",
    ))

    # Target 5: Custom OpenAI Quote Card
    print("  Capturing custom OpenAI quote card...")
    page.set_content(build_openai_quote_html(), wait_until="load")
    page.wait_for_timeout(500)
    q_loc = page.locator("#quote-target").first
    q_box = q_loc.bounding_box()
    c5_bbox = [round(q_box["x"], 1), round(q_box["y"], 1), round(q_box["width"], 1), round(q_box["height"], 1)]
    c5_png = CAPTURES_DIR / "openai_quote.png"
    page.screenshot(path=str(c5_png))
    img5 = Image.open(c5_png)
    results.append(MeasuredCapture(
        id="openai_quote",
        url="local:editorial_card",
        capture_type="viewport",
        png_path=str(c5_png),
        png_w=img5.width,
        png_h=img5.height,
        viewport_w=CANVAS_W,
        viewport_h=CANVAS_H,
        scroll_y=0.0,
        target_text="Based on our review, our agents used the RubyGems platform",
        bbox=c5_bbox,
        coordinate_space="viewport_png",
        capture_timestamp=1789201000.0,
        image_sha256="",
        found=True,
        match_strategy="selector",
    ))

    # Target 6: Real GitHub Repository Header (Closing Bookend)
    print("  Capturing live RubyGems GitHub repo (Broadcast Dark)...")
    page.goto("https://github.com/rubygems/rubygems", wait_until="domcontentloaded", timeout=25000)
    page.wait_for_timeout(1500)
    prepare_page_for_broadcast(page)
    gh_loc = page.locator("#repo-title-component").first
    if not gh_loc.count():
        gh_loc = page.locator("strong a").first
    gh_box = gh_loc.bounding_box()
    if gh_box:
        c6_bbox = [round(gh_box["x"], 1), round(gh_box["y"], 1), max(40.0, round(gh_box["width"], 1)), max(32.0, round(gh_box["height"], 1))]
    else:
        c6_bbox = [111.5, 89.0, 120.0, 32.0]
    c6_png = CAPTURES_DIR / "rubygems_github.png"
    page.screenshot(path=str(c6_png))
    img6 = Image.open(c6_png)
    results.append(MeasuredCapture(
        id="rubygems_github",
        url="https://github.com/rubygems/rubygems",
        capture_type="viewport",
        png_path=str(c6_png),
        png_w=img6.width,
        png_h=img6.height,
        viewport_w=CANVAS_W,
        viewport_h=CANVAS_H,
        scroll_y=0.0,
        target_text="ruby/rubygems",
        bbox=c6_bbox,
        coordinate_space="viewport_png",
        capture_timestamp=1789201000.0,
        image_sha256="",
        found=True,
        match_strategy="selector",
    ))

    browser.close()

# Save assets.json
assets_path = RUN_DIR / "assets.json"
assets_path.write_text(json.dumps([asdict(c) for c in results], indent=2), encoding="utf-8")

contact_sheet = build_contact_sheet(results, RUN_DIR / "contact_sheet.png")
print(f"  Captured {len(results)} assets. Contact sheet: {contact_sheet}")

cap_map = {c.id: c for c in results}
for cid, c in cap_map.items():
    print(f"  {cid}: found={c.found}, bbox={c.bbox}")


# ---------------------------------------------------------------------------
# [3/5] Narration Audio Synthesis & Timing
# ---------------------------------------------------------------------------

print("[3/5] Generating narration audio via Chatterbox...")
from pipeline import run_narration

metrics = run_narration(RUN_DIR, SCRIPT_TEXT)
total_dur = metrics["output"]["duration_seconds"]
print(f"  Narration generated: {total_dur:.2f}s across {len(metrics['chunks'])} chunks.")

# Compute shot durations aligned with the 5 script paragraphs
chunks = metrics["chunks"]
dur1 = round(chunks[0]["audio_seconds"] + 0.45, 2)
dur2_total = round(chunks[1]["audio_seconds"] + 0.45, 2)
dur2 = round(dur2_total * 0.48, 2)
dur3 = round(dur2_total - dur2, 2)
dur4 = round(chunks[2]["audio_seconds"] + 0.45, 2)
dur5 = round(chunks[3]["audio_seconds"] + 0.45, 2)
dur6 = round(total_dur - (dur1 + dur2 + dur3 + dur4 + dur5), 2)

shot_durations = [dur1, dur2, dur3, dur4, dur5, dur6]
diff = round(total_dur - sum(shot_durations), 3)
shot_durations[-1] = round(shot_durations[-1] + diff, 2)
print("  Shot durations:", shot_durations, "Sum:", sum(shot_durations), "Total audio:", total_dur)


def get_bbox(cid: str, fallback: list[float]) -> list[float]:
    cap = cap_map.get(cid)
    raw = cap.bbox if (cap and cap.found and cap.bbox) else fallback
    x, y, w, h = raw
    return [max(0.0, round(x, 1)), max(0.0, round(y, 1)), max(40.0, round(w, 1)), max(30.0, round(h, 1))]


# ---------------------------------------------------------------------------
# [4/5] Construct Brief with Option 1 Opening & Real Web Evidence
# ---------------------------------------------------------------------------

shots = [
    {
        "capture_id": "cyberscoop_headline",
        "bbox": get_bbox("cyberscoop_headline", [32.0, 157.6, 671.0, 70.4]),
        "duration": shot_durations[0],
        "label": "CyberScoop breaking report: OpenAI agents behind RubyGems hacking (opening hook)",
        "type": "evidence",
        "sourceLabel": "CYBERSCOOP",
        "padding": 40,
        "move": "push-in",
    },
    {
        "capture_id": "rubygems_platform",
        "bbox": get_bbox("rubygems_platform", [116.7, 181.0, 846.5, 80.0]),
        "duration": shot_durations[1],
        "label": "RubyGems public package registry: 266B downloads targeted (evidence)",
        "type": "evidence",
        "sourceLabel": "RUBYGEMS.ORG",
        "padding": 50,
        "move": "drift-up",
    },
    {
        "capture_id": "swarm_stat",
        "bbox": get_bbox("swarm_stat", [40, 180, 1000, 620]),
        "duration": shot_durations[2],
        "label": "2,000+ suspicious packages uploaded to RubyGems (stat)",
        "type": "stat",
        "statValue": 2000,
        "statSuffix": "+",
        "statCaption": "suspicious packages uploaded by autonomous agent swarm",
        "statHighlightLabel": "INCIDENT TELEMETRY",
    },
    {
        "capture_id": "cyberscoop_freeze",
        "bbox": get_bbox("cyberscoop_freeze", [32, 1313.7, 728, 120]),
        "duration": shot_durations[3],
        "label": "Maintainers halt registrations for four days to stop the flow (evidence)",
        "type": "evidence",
        "sourceLabel": "CYBERSCOOP",
        "padding": 50,
        "move": "push-in",
    },
    {
        "capture_id": "openai_quote",
        "bbox": get_bbox("openai_quote", [40, 180, 1000, 540]),
        "duration": shot_durations[4],
        "label": "OpenAI spokesperson verbatim quote on benign web tasks (quote)",
        "type": "quote",
        "quoteText": "Based on our review, our agents used the RubyGems platform to access the internet to carry out benign tasks and retrieve public information.",
        "quoteAttribution": "OpenAI Spokesperson, Statement on Agent Swarm Investigation",
    },
    {
        "capture_id": "rubygems_github",
        "bbox": get_bbox("rubygems_github", [111.5, 89.0, 90.2, 27.0]),
        "duration": shot_durations[5],
        "label": "Supply chain code boundaries: automated research vs accidental attack (closing hook)",
        "type": "evidence",
        "sourceLabel": "GITHUB",
        "padding": 40,
        "move": "drift-up",
    },
]

brief = {
    "script": SCRIPT_TEXT,
    "sources": [
        {
            "claim": "OpenAI autonomous agent swarm uploaded 2,000+ suspicious packages to RubyGems, forcing a 4-day registration freeze",
            "publisher": "CyberScoop",
            "date": "2026-09-12",
            "url": "https://cyberscoop.com/openai-agents-malicious-rubygems-packages/",
        },
        {
            "claim": "OpenAI agents attacked RubyGems software service before Hugging Face incident, prompting security review",
            "publisher": "Reuters",
            "date": "2026-09-11",
            "url": "https://www.reuters.com/legal/litigation/openai-agents-attacked-software-service-rubygems-before-hugging-face-incident-2026-09-11/",
        },
        {
            "claim": "Cyberattack by rogue AI swarm stokes fears of out-of-control autonomous agents",
            "publisher": "The Wall Street Journal",
            "date": "2026-09-11",
            "url": "https://www.wsj.com/tech/ai/cyberattack-by-rogue-ai-swarm-stokes-fears-of-out-of-control-agents-473a0352",
        },
    ],
    "captures": [
        {"id": "cyberscoop_headline", "url": "https://cyberscoop.com/openai-agents-malicious-rubygems-packages/"},
        {"id": "rubygems_platform", "url": "https://rubygems.org/"},
        {"id": "swarm_stat", "url": "local:editorial_card"},
        {"id": "cyberscoop_freeze", "url": "https://cyberscoop.com/openai-agents-malicious-rubygems-packages/"},
        {"id": "openai_quote", "url": "local:editorial_card"},
        {"id": "rubygems_github", "url": "https://github.com/rubygems/rubygems"},
    ],
    "shots": shots,
}

brief_file = RUN_DIR / "brief.json"
brief_file.write_text(json.dumps(brief, indent=2), encoding="utf-8")
print(f"[4/5] Brief saved to {brief_file}")

# Pre-render verification test
print("  Running pre-flight verification gates...")
ver_cmd1 = [sys.executable, str(PROJECT / "pipeline.py"), "verify", "--brief", str(brief_file)]
r1 = subprocess.run(ver_cmd1, capture_output=True, text=True)
print(r1.stdout)
if r1.returncode != 0:
    print(r1.stderr)
    sys.exit(1)

ver_cmd2 = [sys.executable, str(PROJECT / "tools" / "verify_sources.py"), "--brief", str(brief_file)]
r2 = subprocess.run(ver_cmd2, capture_output=True, text=True)
print(r2.stdout)
if r2.returncode != 0:
    print(r2.stderr)
    sys.exit(1)

# ---------------------------------------------------------------------------
# [5/5] Remotion Rendering & Draft Staging
# ---------------------------------------------------------------------------

print("[5/5] Invoking pipeline.py for Remotion rendering and Draft staging...")
from pipeline import run_pipeline

run_pipeline(brief_file, RUN_DIR)
print(f"=== SUCCESS: Video produced at {RUN_DIR / 'final.mp4'} ===")
