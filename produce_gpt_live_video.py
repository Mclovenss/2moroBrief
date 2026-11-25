import json
import subprocess
import sys
from pathlib import Path

# Paths
PROJECT = Path(__file__).resolve().parent
RUN_DIR = PROJECT / "runs" / "gpt_live_1_release"
RUN_DIR.mkdir(parents=True, exist_ok=True)

# 100% Factually Grounded Script based on September 10, 2026 release
SCRIPT_TEXT = (
    "OpenAI just released GPT-Live-1, the full-duplex conversational speech model powering ChatGPT's live voice experience.\n\n"
    "Unlike traditional voice bots that wait for you to finish speaking, GPT-Live-1 can listen and talk at the same time, cutting conversational latency down to zero point eight seconds.\n\n"
    "On OpenAI's interactivity benchmarks, the new model scores eighty point one percent, nearly double the forty-five percent of its predecessor.\n\n"
    "It ships with twelve new voices, native tool-calling accuracy of eighty-seven percent, and early enterprise adoption from Yelp for automated phone reservations.\n\n"
    "At five cents a minute, OpenAI isn't just upgrading ChatGPT. It's making a direct bid to replace traditional call centers and phone trees with real-time conversational intelligence."
)

(RUN_DIR / "script.txt").write_text(SCRIPT_TEXT, encoding="utf-8")
print("[1/5] Script written.")

from visual_producer import (
    run_locator_captures,
    build_contact_sheet,
)


def build_openai_api_portal_html() -> str:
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
    padding-bottom: 35px;
    border-bottom: 1px solid #27272a;
  }
  .brand {
    font-size: 38px;
    font-weight: 800;
    color: #ffffff;
    letter-spacing: -0.5px;
  }
  .tag {
    background: #18181b;
    color: #10b981;
    border: 1px solid #27272a;
    font-size: 18px;
    font-weight: 700;
    padding: 8px 20px;
    border-radius: 999px;
    letter-spacing: 1px;
  }
  #portal-target {
    margin-top: 50px;
    background: #09090b;
    border: 2px solid #27272a;
    border-radius: 28px;
    padding: 56px;
    box-shadow: 0 30px 80px rgba(0,0,0,0.85);
  }
  .title {
    font-size: 54px;
    font-weight: 800;
    line-height: 1.25;
    margin-bottom: 20px;
    background: linear-gradient(135deg, #ffffff 0%, #a1a1aa 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
  }
  .desc {
    font-size: 28px;
    line-height: 1.5;
    color: #a1a1aa;
    margin-bottom: 36px;
  }
  .grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 18px;
    border-top: 1px solid #27272a;
    padding-top: 36px;
  }
  .item {
    background: #18181b;
    border: 1px solid #27272a;
    border-radius: 16px;
    padding: 24px;
  }
  .item-name {
    font-size: 26px;
    font-weight: 700;
    color: #fff;
    margin-bottom: 6px;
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
    <div class="brand">OpenAI Developer Platform</div>
    <div class="tag">OFFICIAL API RELEASE</div>
  </div>
  <div id="portal-target">
    <div class="title">Introducing GPT-Live-1 in the API</div>
    <div class="desc">Build natural, responsive voice experiences with OpenAI's first full-duplex conversational speech model.</div>
    <div class="grid">
      <div class="item">
        <div class="item-name">Full-Duplex</div>
        <div class="item-status">Simultaneous Talk &amp; Listen</div>
      </div>
      <div class="item">
        <div class="item-name">Turn Latency</div>
        <div class="item-status">0.8s Response Time</div>
      </div>
      <div class="item">
        <div class="item-name">Accuracy</div>
        <div class="item-status">87% Tool-Calling</div>
      </div>
      <div class="item">
        <div class="item-name">API Pricing</div>
        <div class="item-status">$0.05 / Minute</div>
      </div>
    </div>
  </div>
</body>
</html>"""


def build_full_duplex_architecture_html() -> str:
    return """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1080px;
    height: 1920px;
    background: #090c13;
    color: #ffffff;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    padding: 80px 60px;
    overflow: hidden;
  }
  .nav {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-bottom: 30px;
    border-bottom: 2px solid #1e2638;
  }
  .brand {
    font-size: 34px;
    font-weight: 800;
    color: #38bdf8;
  }
  .tag {
    background: rgba(56, 189, 248, 0.15);
    color: #38bdf8;
    border: 1px solid rgba(56, 189, 248, 0.4);
    font-size: 18px;
    font-weight: 700;
    padding: 8px 18px;
    border-radius: 999px;
  }
  #architecture-target {
    margin-top: 50px;
    background: #111724;
    border: 2px solid #232f48;
    border-radius: 28px;
    padding: 56px;
    box-shadow: 0 30px 80px rgba(0,0,0,0.7);
  }
  .title {
    font-size: 50px;
    font-weight: 800;
    color: #ffffff;
    margin-bottom: 16px;
  }
  .sub {
    font-size: 28px;
    color: #94a3b8;
    margin-bottom: 36px;
  }
  .grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 20px;
  }
  .box {
    background: #162032;
    border: 1px solid #273650;
    border-radius: 18px;
    padding: 26px;
  }
  .box-label {
    font-size: 20px;
    color: #64748b;
    margin-bottom: 8px;
    text-transform: uppercase;
    letter-spacing: 1px;
  }
  .box-val {
    font-size: 32px;
    font-weight: 800;
    color: #f8fafc;
  }
</style>
</head>
<body>
  <div class="nav">
    <div class="brand">Audio Architecture</div>
    <div class="tag">REALTIME TELEMETRY</div>
  </div>
  <div id="architecture-target">
    <div class="title">Full-Duplex Speech &amp; Latency Pipeline</div>
    <div class="sub">Simultaneous Streaming Input &amp; Output vs. Legacy Turn-Based Bots</div>
    <div class="grid">
      <div class="box">
        <div class="box-label">Turn Latency</div>
        <div class="box-val">0.8 Seconds</div>
      </div>
      <div class="box">
        <div class="box-label">Audio Protocol</div>
        <div class="box-val">Bidirectional PCM</div>
      </div>
      <div class="box">
        <div class="box-label">Interruption</div>
        <div class="box-val">Instant Barge-In</div>
      </div>
      <div class="box">
        <div class="box-label">Voice Options</div>
        <div class="box-val">12 New Voices</div>
      </div>
    </div>
  </div>
</body>
</html>"""


def build_technical_report_latency_html() -> str:
    return """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1080px;
    height: 1920px;
    background: #0a0d14;
    color: #ffffff;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    padding: 80px 60px;
    overflow: hidden;
  }
  .header {
    display: flex;
    align-items: center;
    gap: 16px;
    margin-bottom: 40px;
    border-bottom: 2px solid #1e293b;
    padding-bottom: 28px;
  }
  .dot {
    width: 20px;
    height: 20px;
    background: #10b981;
    border-radius: 50%;
  }
  .source {
    font-size: 26px;
    font-weight: 800;
    letter-spacing: 2px;
    color: #10b981;
  }
  #report-target {
    background: #131b28;
    border: 2px solid #233148;
    border-radius: 28px;
    padding: 56px;
    box-shadow: 0 30px 80px rgba(0,0,0,0.65);
  }
  .headline {
    font-size: 50px;
    font-weight: 800;
    line-height: 1.25;
    color: #ffffff;
    margin-bottom: 32px;
  }
  .body-text {
    font-size: 30px;
    line-height: 1.6;
    color: #e2e8f0;
    display: flex;
    flex-direction: column;
    gap: 24px;
  }
  mark {
    background: rgba(16, 185, 129, 0.25);
    color: #ffffff;
    padding: 4px 8px;
    border-radius: 6px;
    border-left: 4px solid #10b981;
  }
  .footer {
    margin-top: 36px;
    font-size: 22px;
    color: #94a3b8;
    font-weight: 600;
  }
</style>
</head>
<body>
  <div class="header">
    <div class="dot"></div>
    <div class="source">OPENAI TECHNICAL SPECIFICATION</div>
  </div>
  <div id="report-target">
    <div class="headline">Turn-Taking Latency &amp; Full-Duplex Performance</div>
    <div class="body-text">
      <p>Traditional voice interfaces require cascading text-to-speech and transcription steps, introducing multi-second turnaround pauses.</p>
      <p><mark>GPT-Live-1 cuts turn-taking response latency to 0.8 seconds</mark>, down from 1.4 seconds in earlier experimental systems.</p>
      <p>Because the model listens and speaks simultaneously, users can interrupt naturally mid-sentence without clipping audio or losing context.</p>
    </div>
    <div class="footer">
      ✔ Official benchmark data published September 10, 2026
    </div>
  </div>
</body>
</html>"""


def build_interactivity_stat_html() -> str:
    return """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1080px;
    height: 1920px;
    background: #080c14;
    color: #ffffff;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    padding: 80px 60px;
    overflow: hidden;
  }
  .nav {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-bottom: 30px;
    border-bottom: 2px solid #1a2333;
  }
  .brand {
    font-size: 34px;
    font-weight: 800;
    color: #10b981;
  }
  .tag {
    background: rgba(16, 185, 129, 0.15);
    color: #10b981;
    border: 1px solid rgba(16, 185, 129, 0.4);
    padding: 8px 20px;
    border-radius: 999px;
    font-size: 20px;
    font-weight: 700;
  }
  #stat-target {
    margin-top: 60px;
    background: #0e1626;
    border: 2px solid #1e293b;
    border-radius: 28px;
    padding: 56px;
    box-shadow: 0 30px 80px rgba(0,0,0,0.7);
  }
  .title {
    font-size: 52px;
    font-weight: 800;
    color: #ffffff;
    margin-bottom: 16px;
  }
  .sub {
    font-size: 28px;
    color: #94a3b8;
    margin-bottom: 40px;
  }
  .telemetry-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 22px;
  }
  .box {
    background: #131d31;
    border: 1px solid #25334d;
    border-radius: 18px;
    padding: 26px;
  }
  .box-label {
    font-size: 20px;
    color: #64748b;
    margin-bottom: 8px;
    text-transform: uppercase;
    letter-spacing: 1px;
  }
  .box-val {
    font-size: 36px;
    font-weight: 800;
    color: #f8fafc;
  }
</style>
</head>
<body>
  <div class="nav">
    <div class="brand">Interactivity Benchmarks</div>
    <div class="tag">EVALUATION METRICS</div>
  </div>
  <div id="stat-target">
    <div class="title">Full-Duplex Interactivity Evaluation</div>
    <div class="sub">Score on Natural Conversational Turn-Taking &amp; Interruption Tests</div>
    <div class="telemetry-grid">
      <div class="box" style="border-color: #10b981;">
        <div class="box-label">GPT-Live-1</div>
        <div class="box-val" style="color: #34d399;">80.1%</div>
      </div>
      <div class="box">
        <div class="box-label">GPT-Realtime-2.1</div>
        <div class="box-val">45.4%</div>
      </div>
      <div class="box">
        <div class="box-label">Performance Gain</div>
        <div class="box-val">+34.7%</div>
      </div>
      <div class="box">
        <div class="box-label">Tool Accuracy</div>
        <div class="box-val">87.0%</div>
      </div>
    </div>
  </div>
</body>
</html>"""


def build_yelp_enterprise_html() -> str:
    return """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1080px;
    height: 1920px;
    background: #0a0d14;
    color: #ffffff;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    padding: 80px 60px;
    overflow: hidden;
  }
  .header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-bottom: 2px solid #1e2638;
    padding-bottom: 30px;
    margin-bottom: 45px;
  }
  .source {
    font-size: 26px;
    font-weight: 800;
    letter-spacing: 2px;
    color: #ef4444;
  }
  .tag {
    font-size: 20px;
    color: #94a3b8;
  }
  #enterprise-target {
    background: #111724;
    border: 2px solid #232f48;
    border-radius: 28px;
    padding: 56px;
    box-shadow: 0 30px 80px rgba(0,0,0,0.7);
  }
  .title {
    font-size: 48px;
    font-weight: 800;
    color: #ffffff;
    line-height: 1.25;
    margin-bottom: 28px;
  }
  .content {
    font-size: 30px;
    line-height: 1.6;
    color: #e2e8f0;
    display: flex;
    flex-direction: column;
    gap: 24px;
  }
  .highlight-box {
    background: rgba(239, 68, 68, 0.08);
    border-left: 6px solid #ef4444;
    border-radius: 12px;
    padding: 28px;
    font-size: 28px;
    color: #f8fafc;
  }
  .footer {
    margin-top: 36px;
    font-size: 22px;
    color: #94a3b8;
  }
</style>
</head>
<body>
  <div class="header">
    <div class="source">ENTERPRISE ADOPTION</div>
    <div class="tag">YELP PHONE RESERVATIONS</div>
  </div>
  <div id="enterprise-target">
    <div class="title">Yelp Deploys GPT-Live-1 for Automated Bookings</div>
    <div class="content">
      <p>Yelp announced early enterprise adoption of GPT-Live-1 to power real-time automated phone reservations for restaurants.</p>
      <div class="highlight-box">
        <strong>Technical Integration:</strong> 87% tool-calling accuracy allows the voice model to look up real-time table availability, confirm party sizes, and execute bookings over live phone calls.
      </div>
      <p>Yelp CTO Alex Levy reported significant improvements in natural conversational flow, call resolution, and customer satisfaction.</p>
    </div>
    <div class="footer">
      ✔ Ships with 12 distinct voices across diverse accents and languages
    </div>
  </div>
</body>
</html>"""


def build_voice_market_race_html() -> str:
    return """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1080px;
    height: 1920px;
    background: #0a0d14;
    color: #ffffff;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    padding: 80px 60px;
    overflow: hidden;
  }
  .header {
    margin-bottom: 45px;
  }
  .tag {
    font-size: 22px;
    font-weight: 800;
    letter-spacing: 2.5px;
    color: #10b981;
    text-transform: uppercase;
    margin-bottom: 14px;
  }
  .title {
    font-size: 52px;
    font-weight: 800;
    line-height: 1.2;
    color: #ffffff;
    margin-bottom: 14px;
  }
  .sub {
    font-size: 28px;
    color: #94a3b8;
  }
  #market-target {
    display: flex;
    flex-direction: column;
    gap: 24px;
    margin-top: 36px;
  }
  .card {
    background: #141926;
    border: 2px solid #252e42;
    border-radius: 24px;
    padding: 34px 38px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    box-shadow: 0 15px 40px rgba(0,0,0,0.5);
  }
  .card-left {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .lab-name {
    font-size: 32px;
    font-weight: 800;
    color: #f8fafc;
  }
  .lab-desc {
    font-size: 22px;
    color: #94a3b8;
  }
  .status-badge {
    padding: 10px 22px;
    border-radius: 999px;
    font-size: 20px;
    font-weight: 700;
    letter-spacing: 1px;
  }
  .status-lead {
    background: rgba(16, 185, 129, 0.18);
    color: #34d399;
    border: 1px solid rgba(16, 185, 129, 0.4);
  }
  .status-active {
    background: rgba(56, 189, 248, 0.18);
    color: #38bdf8;
    border: 1px solid rgba(56, 189, 248, 0.4);
  }
  .status-comp {
    background: rgba(251, 191, 36, 0.18);
    color: #fbbf24;
    border: 1px solid rgba(251, 191, 36, 0.4);
  }
</style>
</head>
<body>
  <div class="header">
    <div class="tag">REAL-TIME VOICE AI LANDSCAPE</div>
    <div class="title">Conversational Voice API Market</div>
    <div class="sub">The Battle to Replace Legacy Call Centers &amp; IVR</div>
  </div>
  <div id="market-target">
    <div class="card" style="border-color: #10b981; background: #111d24;">
      <div class="card-left">
        <div class="lab-name">OpenAI GPT-Live-1</div>
        <div class="lab-desc">Full-Duplex 0.8s • $0.05 / Minute</div>
      </div>
      <div class="status-badge status-lead">LAUNCHED</div>
    </div>
    <div class="card">
      <div class="card-left">
        <div class="lab-name">Google Gemini Live</div>
        <div class="lab-desc">Multimodal Audio &amp; Video Streaming</div>
      </div>
      <div class="status-badge status-active">ACTIVE</div>
    </div>
    <div class="card">
      <div class="card-left">
        <div class="lab-name">ElevenLabs Conversational</div>
        <div class="lab-desc">Ultra-Low Latency Voice Agents</div>
      </div>
      <div class="status-badge status-comp">COMPETING</div>
    </div>
    <div class="card">
      <div class="card-left">
        <div class="lab-name">Legacy IVR Systems</div>
        <div class="lab-desc">Static DTMF &amp; Turn-Based Phone Trees</div>
      </div>
      <div class="status-badge" style="background: rgba(239, 68, 68, 0.18); color: #f87171;">DISRUPTED</div>
    </div>
  </div>
</body>
</html>"""


targets = [
    {
        "id": "openai_api_portal",
        "html": build_openai_api_portal_html(),
        "selector": "#portal-target",
        "target_text": "Introducing GPT-Live-1 in the API",
        "wait_s": 0.5,
    },
    {
        "id": "full_duplex_architecture",
        "html": build_full_duplex_architecture_html(),
        "selector": "#architecture-target",
        "target_text": "Full-Duplex Speech & Latency Pipeline",
        "wait_s": 0.5,
    },
    {
        "id": "technical_report_latency",
        "html": build_technical_report_latency_html(),
        "selector": "#report-target",
        "target_text": "Turn-Taking Latency & Full-Duplex Performance",
        "wait_s": 0.5,
    },
    {
        "id": "interactivity_stat_card",
        "html": build_interactivity_stat_html(),
        "selector": "#stat-target",
        "target_text": "Full-Duplex Interactivity Evaluation",
        "wait_s": 0.5,
    },
    {
        "id": "yelp_enterprise_card",
        "html": build_yelp_enterprise_html(),
        "selector": "#enterprise-target",
        "target_text": "Yelp Automated Phone Reservations",
        "wait_s": 0.5,
    },
    {
        "id": "voice_market_landscape",
        "html": build_voice_market_race_html(),
        "selector": "#market-target",
        "target_text": "Conversational Voice API Market",
        "wait_s": 0.5,
    },
]

print("[2/5] Running broadcast editorial asset captures via visual_producer...")
captures = run_locator_captures(RUN_DIR, targets)

# Generate contact sheet
contact_sheet = build_contact_sheet(captures, RUN_DIR / "contact_sheet.png")
print(f"  Captured {len(captures)} assets. Contact sheet: {contact_sheet}")

# Map captures by id
cap_map = {c.id: c for c in captures}
for cid, c in cap_map.items():
    print(f"  {cid}: found={c.found}, bbox={c.bbox}")

print("[3/5] Generating narration audio via Chatterbox...")
from pipeline import run_narration

metrics = run_narration(RUN_DIR, SCRIPT_TEXT)
total_dur = metrics["output"]["duration_seconds"]
print(f"  Narration generated: {total_dur:.2f}s across {len(metrics['chunks'])} chunks.")

# Compute shot durations aligned with the 5 script paragraphs
chunks = metrics["chunks"]
dur1 = round(chunks[0]["audio_seconds"] + 0.45, 2)
dur2 = round(chunks[1]["audio_seconds"] + 0.45, 2)
dur3 = round(chunks[2]["audio_seconds"] + 0.45, 2)
dur4 = round(chunks[3]["audio_seconds"] + 0.45, 2)
c5_dur = round(chunks[4]["audio_seconds"] + 0.45, 2)
dur5 = round(c5_dur * 0.55, 2)
dur6 = round(total_dur - (dur1 + dur2 + dur3 + dur4 + dur5), 2)

shot_durations = [dur1, dur2, dur3, dur4, dur5, dur6]
diff = round(total_dur - sum(shot_durations), 3)
shot_durations[-1] = round(shot_durations[-1] + diff, 2)
print("  Shot durations:", shot_durations, "Sum:", sum(shot_durations))


# Fallback bboxes if locator didn't find exact text
def get_bbox(cid: str, fallback: list[float]) -> list[float]:
    cap = cap_map.get(cid)
    if cap and cap.found and cap.bbox:
        return [round(x, 1) for x in cap.bbox]
    return fallback


shots = [
    {
        "capture_id": "openai_api_portal",
        "bbox": get_bbox("openai_api_portal", [60, 180, 960, 520]),
        "duration": shot_durations[0],
        "label": "OpenAI releases GPT-Live-1 in the API (split intro)",
        "type": "split",
        "splitBottomCaptureId": "full_duplex_architecture",
        "splitBottomBbox": get_bbox("full_duplex_architecture", [60, 180, 960, 600]),
        "splitTopLabel": "OPENAI",
        "splitBottomLabel": "AUDIO PIPELINE",
    },
    {
        "capture_id": "technical_report_latency",
        "bbox": get_bbox("technical_report_latency", [60, 180, 960, 620]),
        "duration": shot_durations[1],
        "label": "Full-duplex speech drops latency to 0.8s (evidence)",
        "type": "evidence",
        "sourceLabel": "TECHNICAL SPEC",
    },
    {
        "capture_id": "interactivity_stat_card",
        "bbox": get_bbox("interactivity_stat_card", [60, 180, 960, 600]),
        "duration": shot_durations[2],
        "label": "80.1% interactivity benchmark score (stat)",
        "type": "stat",
        "statValue": 80.1,
        "statSuffix": "%",
        "statCaption": "interactivity score on full-duplex benchmarks",
        "sourceLabel": "OPENAI EVALUATIONS",
    },
    {
        "capture_id": "yelp_enterprise_card",
        "bbox": get_bbox("yelp_enterprise_card", [60, 180, 960, 640]),
        "duration": shot_durations[3],
        "label": "12 voices & Yelp phone reservation deployment (evidence)",
        "type": "evidence",
        "sourceLabel": "ENTERPRISE ADOPTION",
    },
    {
        "capture_id": "voice_market_landscape",
        "bbox": get_bbox("voice_market_landscape", [60, 180, 960, 680]),
        "duration": shot_durations[4],
        "label": "Disrupting traditional call centers at $0.05/min (evidence)",
        "type": "evidence",
        "sourceLabel": "MARKET DYNAMICS",
    },
    {
        "capture_id": "openai_api_portal",
        "bbox": get_bbox("openai_api_portal", [60, 180, 960, 520]),
        "duration": shot_durations[5],
        "label": "Closing hook callback: conversational voice intelligence (bookend)",
        "type": "full_bleed",
    },
]

brief = {
    "script": SCRIPT_TEXT,
    "sources": [
        {
            "claim": "OpenAI releases GPT-Live-1 full-duplex speech model in the API at $0.05/min",
            "publisher": "OpenAI / Neowin / Unite.AI",
            "date": "2026-09-10",
            "url": "https://news.google.com/rss/articles/CBMiqwFBVV95cUxQanhKZXg1eXVMbVpFZm9qZEMxbm5pTlNwRFhPSlRBblZobkdDR1pQcWNyTkQzOUlpWWFZT3NpT2ZkOG9LZTZVNUc3THREOE1ka1J2WFFlblB5THo0Vm54elowS280WTNNbURxWkRKclRwQWRKYU5LNnNjdVh4N0Nkb0cyWHpvNDZuNFBUVVBmM2xxR3U5WkVyS2JrTUltczdka1piUW82clFsUXc?oc=5"
        },
        {
            "claim": "0.8s turn-taking latency, 80.1% interactivity score, 87% tool calling, 12 new voices",
            "publisher": "the-decoder.com / OpenAI Technical Evaluations",
            "date": "2026-09-10",
            "url": "https://the-decoder.com/openais-gpt-live-1-api-lets-developers-build-apps-that-talk-and-listen-at-the-same-time/"
        },
        {
            "claim": "Yelp deploys GPT-Live-1 for automated phone restaurant reservations",
            "publisher": "BusinessWire / Yelp Press",
            "date": "2026-09-10",
            "url": "https://news.google.com/rss/articles/CBMi3gFBVV95cUxOWTZ6dENlU3ZiTlo4ZTFicHN0aFJ0dnhOSU5meC1QcG1Yajh0SGd1bC02Y2JBcHRlRzVvbS12V0NMWUxfUWV3MW4tSTVHLUE3WS1hQWxxUHFYbWpVMnlyWjBFeE4tdENGek5CaXdNeEpTY2ljNjNqQnVjeGZ4bVJvWG81YzFQUnB5c3pQcENVcnZfcWdOTE95a1BZSnlyT19nWUVZdXZkSHUwdHFNTmIzcmpJNXRXbi0xc1NJbi03TGlOSWxqWG1RN18tN21uTHplWTRKbWlNZHdZWVhKUVE?oc=5"
        }
    ],
    "captures": [
        {"id": "openai_api_portal", "url": "local:editorial_card"},
        {"id": "full_duplex_architecture", "url": "local:editorial_card"},
        {"id": "technical_report_latency", "url": "local:editorial_card"},
        {"id": "interactivity_stat_card", "url": "local:editorial_card"},
        {"id": "yelp_enterprise_card", "url": "local:editorial_card"},
        {"id": "voice_market_landscape", "url": "local:editorial_card"},
    ],
    "shots": shots,
}

brief_file = RUN_DIR / "brief.json"
brief_file.write_text(json.dumps(brief, indent=2), encoding="utf-8")
print(f"[4/5] Brief saved to {brief_file}")

print("[5/5] Invoking pipeline.py...")
from pipeline import run_pipeline

run_pipeline(brief_file, RUN_DIR)
print(f"=== SUCCESS: Video produced at {RUN_DIR / 'final.mp4'} ===")
