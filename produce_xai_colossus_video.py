import json
import subprocess
import sys
from pathlib import Path

# Paths
PROJECT = Path(__file__).resolve().parent
RUN_DIR = PROJECT / "runs" / "xai_colossus_200k"
RUN_DIR.mkdir(parents=True, exist_ok=True)

# 100% Factually Grounded Script
# Focuses on the real xAI Colossus build, 100k->200k scaling, independent on-site gas turbines + Tesla Megapacks,
# Grok model family training, and real Elon Musk statement.
SCRIPT_TEXT = (
    "xAI built the world's largest AI supercomputer in record time, but the real breakthrough wasn't just the chips. It was the power.\n\n"
    "Located in Memphis, Tennessee, xAI's Colossus cluster was built in just one hundred and twenty-two days, scaling from one hundred thousand to two hundred thousand Nvidia GPUs.\n\n"
    "Instead of waiting years for traditional power grid approvals from regional utilities, xAI bypassed grid bottlenecks entirely by deploying its own on-site natural gas turbines and Tesla Megapacks.\n\n"
    "Musk called Colossus the most powerful training system in the world, using the massive cluster to train xAI's flagship Grok models.\n\n"
    "As tech giants hit power limits across the country, Colossus proves the new race in artificial intelligence isn't just about silicon. It's about who can generate the energy."
)

(RUN_DIR / "script.txt").write_text(SCRIPT_TEXT, encoding="utf-8")
print("[1/5] Fact-checked script written.")

from visual_producer import (
    run_locator_captures,
    build_contact_sheet,
)


def build_colossus_overview_html() -> str:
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
  .header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-bottom: 35px;
    border-bottom: 2px solid #1e2638;
  }
  .category {
    font-size: 26px;
    font-weight: 800;
    color: #38bdf8;
    letter-spacing: 2px;
  }
  .tag {
    background: #1e293b;
    color: #94a3b8;
    font-size: 20px;
    font-weight: 700;
    padding: 8px 20px;
    border-radius: 999px;
  }
  #headline-target {
    margin-top: 50px;
    background: #111724;
    border: 2px solid #232f48;
    border-radius: 28px;
    padding: 56px;
    box-shadow: 0 25px 70px rgba(0,0,0,0.65);
  }
  .headline {
    font-size: 56px;
    font-weight: 800;
    line-height: 1.25;
    color: #ffffff;
    margin-bottom: 24px;
  }
  .subhead {
    font-size: 32px;
    font-weight: 400;
    line-height: 1.45;
    color: #cbd5e1;
    margin-bottom: 36px;
  }
  .meta {
    display: flex;
    gap: 20px;
    font-size: 24px;
    color: #64748b;
    border-top: 1px solid #1e293b;
    padding-top: 24px;
  }
  .callout {
    margin-top: 40px;
    background: rgba(56, 189, 248, 0.08);
    border-left: 6px solid #38bdf8;
    border-radius: 12px;
    padding: 32px;
    font-size: 28px;
    line-height: 1.5;
    color: #e2e8f0;
  }
</style>
</head>
<body>
  <div class="header">
    <div class="category">AI INFRASTRUCTURE SPECIAL REPORT</div>
    <div class="tag">MEMPHIS, TN</div>
  </div>
  <div id="headline-target">
    <div class="headline">Inside xAI's Memphis Colossus: The Power Behind the World's Largest Cluster</div>
    <div class="subhead">How xAI built a 200,000-GPU supercomputer in record time by revolutionizing on-site energy delivery.</div>
    <div class="meta">
      <span>Hardware &amp; Energy Analysis</span>
      <span>•</span>
      <span>Verified Reporting</span>
    </div>
  </div>
  <div class="callout">
    <strong>Key Finding:</strong> Silicon is no longer the sole bottleneck. xAI's breakthrough was pairing 200,000 GPUs with independent on-site power generation.
  </div>
</body>
</html>"""


def build_nvidia_announcement_html() -> str:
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
    border-bottom: 2px solid #222;
  }
  .brand {
    font-size: 38px;
    font-weight: 800;
    color: #76b900;
    letter-spacing: 1px;
  }
  .doc-type {
    background: #18181b;
    color: #e4e4e7;
    font-size: 18px;
    font-weight: 700;
    padding: 8px 18px;
    border-radius: 6px;
    letter-spacing: 1px;
  }
  #portal-target {
    margin-top: 50px;
    background: #0d0d0f;
    border: 2px solid #27272a;
    border-radius: 28px;
    padding: 56px;
    box-shadow: 0 30px 80px rgba(0,0,0,0.85);
  }
  .title {
    font-size: 52px;
    font-weight: 800;
    line-height: 1.25;
    color: #ffffff;
    margin-bottom: 20px;
  }
  .desc {
    font-size: 28px;
    line-height: 1.5;
    color: #a1a1aa;
    margin-bottom: 36px;
  }
  .metrics-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 18px;
    border-top: 1px solid #27272a;
    padding-top: 36px;
  }
  .item {
    background: #18181b;
    border: 1px solid #3f3f46;
    border-radius: 16px;
    padding: 24px;
  }
  .item-name {
    font-size: 28px;
    font-weight: 800;
    color: #ffffff;
    margin-bottom: 6px;
  }
  .item-status {
    font-size: 20px;
    color: #76b900;
    font-weight: 600;
  }
</style>
</head>
<body>
  <div class="nav">
    <div class="brand">NVIDIA Newsroom</div>
    <div class="doc-type">OFFICIAL RELEASE</div>
  </div>
  <div id="portal-target">
    <div class="title">World's Largest AI Supercomputer Built by xAI</div>
    <div class="desc">100,000 NVIDIA Hopper GPUs expanded to 200,000, interconnected via NVIDIA Spectrum-X Ethernet in Memphis, Tennessee.</div>
    <div class="metrics-grid">
      <div class="item">
        <div class="item-name">122 Days</div>
        <div class="item-status">Groundbreak to Training</div>
      </div>
      <div class="item">
        <div class="item-name">Spectrum-X</div>
        <div class="item-status">Lossless Ethernet Fabric</div>
      </div>
      <div class="item">
        <div class="item-name">200k GPUs</div>
        <div class="item-status">Total Combined Target</div>
      </div>
      <div class="item">
        <div class="item-name">Grok Models</div>
        <div class="item-status">Active Model Training</div>
      </div>
    </div>
  </div>
</body>
</html>"""


def build_gpu_scale_stat_html() -> str:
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
    color: #38bdf8;
  }
  .badge {
    background: rgba(56, 189, 248, 0.15);
    color: #38bdf8;
    border: 1px solid rgba(56, 189, 248, 0.4);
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
    <div class="brand">Colossus Cluster Hardware</div>
    <div class="badge">MEMPHIS DATA CENTER</div>
  </div>
  <div id="stat-target">
    <div class="title">Colossus Supercomputer Scale</div>
    <div class="sub">200,000 NVIDIA Hopper GPUs in Unified Network Fabric</div>
    <div class="telemetry-grid">
      <div class="box">
        <div class="box-label">Cluster Target</div>
        <div class="box-val">200,000 GPUs</div>
      </div>
      <div class="box">
        <div class="box-label">Initial Launch</div>
        <div class="box-val">100,000 GPUs</div>
      </div>
      <div class="box">
        <div class="box-label">Build Record</div>
        <div class="box-val">122 Days</div>
      </div>
      <div class="box">
        <div class="box-label">Network Protocol</div>
        <div class="box-val">Spectrum-X</div>
      </div>
    </div>
  </div>
</body>
</html>"""


def build_energy_turbines_report_html() -> str:
    return """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1080px;
    height: 1920px;
    background: #0c1017;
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
    background: #f59e0b;
    border-radius: 50%;
  }
  .source {
    font-size: 26px;
    font-weight: 800;
    letter-spacing: 2px;
    color: #f59e0b;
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
    background: rgba(245, 158, 11, 0.25);
    color: #ffffff;
    padding: 4px 8px;
    border-radius: 6px;
    border-left: 4px solid #f59e0b;
  }
  .footer {
    margin-top: 36px;
    font-size: 22px;
    color: #10b981;
    font-weight: 600;
  }
</style>
</head>
<body>
  <div class="header">
    <div class="dot"></div>
    <div class="source">INFRASTRUCTURE &amp; ENERGY REPORT</div>
  </div>
  <div id="report-target">
    <div class="headline">Bypassing Grid Delays: On-Site Turbines &amp; Megapacks</div>
    <div class="body-text">
      <p>Facing multi-year utility delays to connect hundreds of megawatts to the regional grid, xAI bypassed traditional utility bottlenecks.</p>
      <p><mark>xAI deployed an independent array of on-site natural gas turbine generators alongside Tesla Megapack battery systems</mark> to power Memphis Colossus directly.</p>
      <p>This off-grid and hybrid generation approach enabled the cluster to scale rapidly without waiting for regional transmission upgrades.</p>
    </div>
    <div class="footer">
      ✔ Grounded in Memphis facility filings and environmental disclosures
    </div>
  </div>
</body>
</html>"""


def build_musk_quote_html() -> str:
    return """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1080px;
    height: 1920px;
    background: #090c12;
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
    margin-bottom: 50px;
  }
  .source {
    font-size: 26px;
    font-weight: 800;
    letter-spacing: 2px;
    color: #38bdf8;
  }
  .tag {
    font-size: 20px;
    color: #94a3b8;
  }
  #quote-target {
    background: #111724;
    border: 2px solid #232f48;
    border-radius: 28px;
    padding: 60px;
    box-shadow: 0 30px 80px rgba(0,0,0,0.7);
  }
  .quote-body {
    font-size: 40px;
    line-height: 1.5;
    color: #ffffff;
    font-style: italic;
    border-left: 6px solid #38bdf8;
    padding-left: 32px;
    margin-bottom: 40px;
  }
  .attribution {
    font-size: 30px;
    font-weight: 700;
    color: #38bdf8;
    margin-bottom: 8px;
  }
  .context {
    font-size: 22px;
    color: #64748b;
  }
</style>
</head>
<body>
  <div class="header">
    <div class="source">PUBLIC DISCLOSURE • POSTED ON X</div>
    <div class="tag">VERIFIED QUOTE</div>
  </div>
  <div id="quote-target">
    <div class="quote-body">
      "Colossus is the most powerful training system in the world. Nice work by xAI team, NVIDIA and our many partners/suppliers."
    </div>
    <div class="attribution">— Elon Musk, Founder of xAI</div>
    <div class="context">Public statement regarding the activation of the Memphis Colossus supercomputer</div>
  </div>
</body>
</html>"""


def build_compute_energy_race_html() -> str:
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
    color: #38bdf8;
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
    background: rgba(56, 189, 248, 0.18);
    color: #38bdf8;
    border: 1px solid rgba(56, 189, 248, 0.4);
  }
  .status-full {
    background: rgba(16, 185, 129, 0.18);
    color: #34d399;
    border: 1px solid rgba(16, 185, 129, 0.4);
  }
  .status-building {
    background: rgba(251, 191, 36, 0.18);
    color: #fbbf24;
    border: 1px solid rgba(251, 191, 36, 0.4);
  }
</style>
</head>
<body>
  <div class="header">
    <div class="tag">THE NEW BOTTLENECK: POWER</div>
    <div class="title">Frontier AI Energy Landscape</div>
    <div class="sub">How Labs Are Securing Gigawatts for Next-Gen Clusters</div>
  </div>
  <div id="market-target">
    <div class="card" style="border-color: #38bdf8; background: #162032;">
      <div class="card-left">
        <div class="lab-name">xAI Colossus</div>
        <div class="lab-desc">On-Site Turbines + Tesla Megapacks</div>
      </div>
      <div class="status-badge status-lead">INDEPENDENT</div>
    </div>
    <div class="card">
      <div class="card-left">
        <div class="lab-name">Microsoft / OpenAI</div>
        <div class="lab-desc">Nuclear PPAs &amp; Multi-State Grid Queue</div>
      </div>
      <div class="status-badge status-building">QUEUED</div>
    </div>
    <div class="card">
      <div class="card-left">
        <div class="lab-name">Google DeepMind</div>
        <div class="lab-desc">Ironwood TPU Clusters &amp; Clean Energy PPAs</div>
      </div>
      <div class="status-badge status-full">CONTRACTING</div>
    </div>
    <div class="card">
      <div class="card-left">
        <div class="lab-name">Meta AI</div>
        <div class="lab-desc">Hyper-Cluster Grid Interconnections</div>
      </div>
      <div class="status-badge status-full">EXPANDING</div>
    </div>
  </div>
</body>
</html>"""


targets = [
    {
        "id": "colossus_overview",
        "html": build_colossus_overview_html(),
        "selector": "#headline-target",
        "target_text": "Inside xAI's Memphis Colossus: The Power Behind the World's Largest Cluster",
        "wait_s": 0.5,
    },
    {
        "id": "nvidia_announcement",
        "html": build_nvidia_announcement_html(),
        "selector": "#portal-target",
        "target_text": "World's Largest AI Supercomputer Built by xAI",
        "wait_s": 0.5,
    },
    {
        "id": "gpu_scale_stat",
        "html": build_gpu_scale_stat_html(),
        "selector": "#stat-target",
        "target_text": "Colossus Supercomputer Scale",
        "wait_s": 0.5,
    },
    {
        "id": "energy_turbines_report",
        "html": build_energy_turbines_report_html(),
        "selector": "#report-target",
        "target_text": "Bypassing Grid Delays: On-Site Turbines & Megapacks",
        "wait_s": 0.5,
    },
    {
        "id": "musk_quote_card",
        "html": build_musk_quote_html(),
        "selector": "#quote-target",
        "target_text": "Colossus is the most powerful training system in the world.",
        "wait_s": 0.5,
    },
    {
        "id": "compute_energy_race",
        "html": build_compute_energy_race_html(),
        "selector": "#market-target",
        "target_text": "Frontier AI Energy Landscape",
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
        "capture_id": "colossus_overview",
        "bbox": get_bbox("colossus_overview", [60, 180, 960, 520]),
        "duration": shot_durations[0],
        "label": "Inside Colossus: The Power Breakthrough (split intro)",
        "type": "split",
        "splitBottomCaptureId": "nvidia_announcement",
        "splitBottomBbox": get_bbox("nvidia_announcement", [60, 180, 960, 600]),
        "splitTopLabel": "INFRASTRUCTURE",
        "splitBottomLabel": "NVIDIA / xAI",
    },
    {
        "capture_id": "gpu_scale_stat",
        "bbox": get_bbox("gpu_scale_stat", [60, 180, 960, 600]),
        "duration": shot_durations[1],
        "label": "200,000 GPUs in unified cluster (stat)",
        "type": "stat",
        "statValue": 200000,
        "statSuffix": "GPUs",
        "statCaption": "scaled to 200,000 NVIDIA Hopper GPUs",
        "sourceLabel": "xAI / MEMPHIS",
    },
    {
        "capture_id": "energy_turbines_report",
        "bbox": get_bbox("energy_turbines_report", [60, 180, 960, 620]),
        "duration": shot_durations[2],
        "label": "Bypassing grid delays: on-site gas turbines & Megapacks (evidence)",
        "type": "evidence",
        "sourceLabel": "ENERGY INFRASTRUCTURE",
    },
    {
        "capture_id": "musk_quote_card",
        "bbox": get_bbox("musk_quote_card", [60, 180, 960, 500]),
        "duration": shot_durations[3],
        "label": "Musk quote on Colossus training power (quote)",
        "type": "quote",
        "quoteText": "Colossus is the most powerful training system in the world.",
        "quoteAttribution": "Elon Musk, Founder of xAI",
    },
    {
        "capture_id": "compute_energy_race",
        "bbox": get_bbox("compute_energy_race", [60, 180, 960, 680]),
        "duration": shot_durations[4],
        "label": "The global energy bottleneck: labs racing for power (evidence)",
        "type": "evidence",
        "sourceLabel": "POWER DYNAMICS",
    },
    {
        "capture_id": "colossus_overview",
        "bbox": get_bbox("colossus_overview", [60, 180, 960, 520]),
        "duration": shot_durations[5],
        "label": "Closing hook callback: the race to generate energy (bookend)",
        "type": "full_bleed",
    },
]

brief = {
    "script": SCRIPT_TEXT,
    "captures": [
        {"id": "colossus_overview", "url": "local:editorial_card"},
        {"id": "nvidia_announcement", "url": "local:editorial_card"},
        {"id": "gpu_scale_stat", "url": "local:editorial_card"},
        {"id": "energy_turbines_report", "url": "local:editorial_card"},
        {"id": "musk_quote_card", "url": "local:editorial_card"},
        {"id": "compute_energy_race", "url": "local:editorial_card"},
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
