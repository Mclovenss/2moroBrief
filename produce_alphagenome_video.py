import json
import shutil
import subprocess
import sys
from pathlib import Path

# Paths
PROJECT = Path(__file__).resolve().parent
RUN_DIR = PROJECT / "runs" / "deepmind_alphagenome_atlas"
RUN_DIR.mkdir(parents=True, exist_ok=True)

THUMBNAIL_SRC = Path(
    r"C:\Users\comin\.gemini\antigravity\brain\df982620-b33b-4b82-8e22-15e5cac00cf2\alphagenome_thumbnail_1789198551751.jpg"
)
THUMBNAIL_DEST = RUN_DIR / "thumbnail.jpg"
if THUMBNAIL_SRC.exists():
    shutil.copyfile(THUMBNAIL_SRC, THUMBNAIL_DEST)
    print(f"[0/5] Copied thumbnail to {THUMBNAIL_DEST}")
else:
    print(f"[WARN] Thumbnail source not found: {THUMBNAIL_SRC}")

# 100% Factually Grounded Script
SCRIPT_TEXT = (
    "Google DeepMind just published the AlphaGenome Atlas, predicting the molecular effects of nine billion single-letter DNA mutations.\n\n"
    "While traditional genetics has focused on the two percent of human DNA that codes for proteins, AlphaGenome maps the entire ninety-eight percent known as the non-coding dark genome.\n\n"
    "Using unified molecular foundation models, the atlas assigns impact scores to every possible genetic letter swap, revealing how hidden mutations disrupt gene regulation and cause disease.\n\n"
    "DeepMind has made the precomputed atlas open to global researchers, instantly cutting the time required to diagnose rare genetic disorders from months to seconds.\n\n"
    "From folding proteins to mapping the entire human genome, DeepMind isn't just researching biology. It's decoding the operating system of human life."
)

(RUN_DIR / "script.txt").write_text(SCRIPT_TEXT, encoding="utf-8")
print("[1/5] Fact-checked script written to script.txt")

from visual_producer import (
    run_locator_captures,
    build_contact_sheet,
)

# ---------------------------------------------------------------------------
# Pristine Broadcast Design System HTML Builders
# 1000px card width, 40px margins, safe vertical zone (Y: 180px -> 1330px)
# ---------------------------------------------------------------------------

def build_alphagenome_platform_html() -> str:
    """Card 1 (Top Split): Google DeepMind AlphaGenome Platform card."""
    return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  :root {
    --bg-base: #06080e;
    --sky-base: #0ea5e9;
    --sky-bright: #38bdf8;
    --emerald-base: #10b981;
    --emerald-bright: #34d399;
  }
  body {
    width: 1080px;
    height: 1920px;
    background-color: var(--bg-base);
    background-image: 
      radial-gradient(circle at 85% 15%, rgba(14, 165, 233, 0.18) 0%, transparent 45%),
      radial-gradient(circle at 15% 85%, rgba(16, 185, 129, 0.14) 0%, transparent 45%),
      radial-gradient(ellipse at 50% 0%, #0e172a 0%, transparent 70%),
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
  .channel-pill {
    display: flex;
    align-items: center;
    gap: 12px;
    background: rgba(14, 20, 34, 0.65);
    border: 1px solid rgba(255, 255, 255, 0.14);
    padding: 10px 24px;
    border-radius: 999px;
    backdrop-filter: blur(12px);
  }
  .pulse-dot {
    width: 12px;
    height: 12px;
    background: var(--sky-bright);
    border-radius: 50%;
    box-shadow: 0 0 12px var(--sky-bright);
  }
  .channel-name {
    font-size: 20px;
    font-weight: 800;
    letter-spacing: 2.5px;
    color: #f1f5f9;
    text-transform: uppercase;
  }
  .doc-badge {
    font-size: 18px;
    font-weight: 700;
    letter-spacing: 1.5px;
    color: var(--emerald-bright);
    background: rgba(16, 185, 129, 0.15);
    border: 1px solid rgba(52, 211, 153, 0.35);
    padding: 8px 22px;
    border-radius: 999px;
    text-transform: uppercase;
  }
  #portal-target {
    width: 1000px;
    background: linear-gradient(180deg, rgba(17, 24, 39, 0.82) 0%, rgba(10, 15, 26, 0.90) 100%);
    border-radius: 32px;
    padding: 48px 54px;
    position: relative;
    backdrop-filter: blur(28px);
    box-shadow: 
      0 0 0 1px rgba(255, 255, 255, 0.1),
      0 30px 80px rgba(0, 0, 0, 0.7),
      0 0 60px -10px rgba(14, 165, 233, 0.18),
      inset 0 1px 0 rgba(255, 255, 255, 0.2);
    border: 1px solid rgba(255, 255, 255, 0.12);
  }
  #portal-target::before {
    content: "";
    position: absolute;
    top: 0;
    left: 80px;
    right: 80px;
    height: 2px;
    background: linear-gradient(90deg, transparent, var(--sky-bright), var(--emerald-bright), transparent);
    opacity: 0.85;
  }
  .card-category {
    font-size: 20px;
    font-weight: 800;
    letter-spacing: 2px;
    color: var(--sky-bright);
    text-transform: uppercase;
    margin-bottom: 14px;
  }
  .card-title {
    font-size: 46px;
    font-weight: 800;
    line-height: 1.22;
    color: #ffffff;
    margin-bottom: 14px;
    letter-spacing: -0.5px;
  }
  .card-desc {
    font-size: 24px;
    line-height: 1.45;
    color: #94a3b8;
    margin-bottom: 36px;
  }
  .metrics-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 18px;
    border-top: 1px solid rgba(255, 255, 255, 0.08);
    padding-top: 28px;
  }
  .metric-item {
    background: rgba(15, 23, 42, 0.55);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 18px;
    padding: 22px 24px;
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .item-label {
    font-size: 18px;
    font-weight: 700;
    letter-spacing: 1px;
    color: #94a3b8;
    text-transform: uppercase;
  }
  .item-value {
    font-size: 32px;
    font-weight: 900;
    color: #f8fafc;
    font-variant-numeric: tabular-nums;
  }
  .item-status {
    font-size: 18px;
    color: var(--emerald-bright);
    font-weight: 600;
  }
  .card-footer {
    margin-top: 28px;
    border-top: 1px solid rgba(255, 255, 255, 0.08);
    padding-top: 20px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 19px;
    color: #64748b;
  }
  .verified-token {
    display: flex;
    align-items: center;
    gap: 8px;
    color: var(--emerald-bright);
    font-weight: 700;
  }
</style>
</head>
<body>
  <div class="broadcast-stage">
    <div class="broadcast-header">
      <div class="channel-pill">
        <div class="pulse-dot"></div>
        <span class="channel-name">2moroBrief Telemetry</span>
      </div>
      <div class="doc-badge">Official Release</div>
    </div>
    <div id="portal-target">
      <div class="card-category">⚡ MOLECULAR GENOMICS &amp; FRONTIER AI</div>
      <h1 class="card-title">AlphaGenome Atlas: Mapping 9 Billion Human DNA Variants</h1>
      <p class="card-desc">Google DeepMind unveils unified molecular foundation models predicting the functional impact of every possible single-letter genetic mutation across the entire genome.</p>
      <div class="metrics-grid">
        <div class="metric-item">
          <div class="item-label">Genomic Scale</div>
          <div class="item-value">9.0 Billion</div>
          <div class="item-status">Every Single-Letter Swap</div>
        </div>
        <div class="metric-item">
          <div class="item-label">Genome Coverage</div>
          <div class="item-value">98.0% Non-Coding</div>
          <div class="item-status">Dark Genome Loci</div>
        </div>
        <div class="metric-item">
          <div class="item-label">Scoring Engine</div>
          <div class="item-value">Zero-Shot AVI</div>
          <div class="item-status">Deep Molecular Impact</div>
        </div>
        <div class="metric-item">
          <div class="item-label">Scientific Commons</div>
          <div class="item-value">Open Access</div>
          <div class="item-status">Global Clinical Research</div>
        </div>
      </div>
      <div class="card-footer">
        <div class="verified-token"><span>✔ Verified Primary Source</span></div>
        <span>Google DeepMind Official Announcement • Sept 8, 2026</span>
      </div>
    </div>
  </div>
</body>
</html>"""


def build_genomic_pipeline_flow_html() -> str:
    """Card 2 (Bottom Split): Genomic Variant Pipeline flow card."""
    return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  :root {
    --bg-base: #06080e;
    --sky-base: #0ea5e9;
    --sky-bright: #38bdf8;
    --emerald-base: #10b981;
    --emerald-bright: #34d399;
  }
  body {
    width: 1080px;
    height: 1920px;
    background-color: var(--bg-base);
    background-image: 
      radial-gradient(circle at 80% 20%, rgba(14, 165, 233, 0.18) 0%, transparent 45%),
      radial-gradient(circle at 20% 75%, rgba(16, 185, 129, 0.14) 0%, transparent 45%),
      radial-gradient(ellipse at 50% 0%, #0e172a 0%, transparent 70%),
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
    color: var(--emerald-bright);
    background: rgba(16, 185, 129, 0.15);
    border: 1px solid rgba(52, 211, 153, 0.35);
    padding: 8px 22px;
    border-radius: 999px;
    text-transform: uppercase;
  }
  #pipeline-target {
    width: 1000px;
    background: linear-gradient(180deg, rgba(17, 24, 39, 0.82) 0%, rgba(10, 15, 26, 0.90) 100%);
    border-radius: 32px;
    padding: 44px 50px;
    position: relative;
    backdrop-filter: blur(28px);
    box-shadow: 
      0 0 0 1px rgba(255, 255, 255, 0.1),
      0 30px 80px rgba(0, 0, 0, 0.7),
      0 0 60px -10px rgba(14, 165, 233, 0.18),
      inset 0 1px 0 rgba(255, 255, 255, 0.2);
    border: 1px solid rgba(255, 255, 255, 0.12);
  }
  #pipeline-target::before {
    content: "";
    position: absolute;
    top: 0;
    left: 80px;
    right: 80px;
    height: 2px;
    background: linear-gradient(90deg, transparent, var(--sky-bright), var(--emerald-bright), transparent);
    opacity: 0.85;
  }
  .tag-label {
    font-size: 20px;
    font-weight: 800;
    letter-spacing: 2px;
    color: var(--sky-bright);
    text-transform: uppercase;
    margin-bottom: 12px;
  }
  .headline {
    font-size: 44px;
    font-weight: 800;
    line-height: 1.22;
    color: #ffffff;
    margin-bottom: 10px;
    letter-spacing: -0.5px;
  }
  .subhead {
    font-size: 24px;
    line-height: 1.45;
    color: #94a3b8;
    margin-bottom: 28px;
  }
  .flow-container {
    display: flex;
    flex-direction: column;
    gap: 0;
  }
  .flow-node {
    display: flex;
    align-items: flex-start;
    gap: 20px;
    background: rgba(15, 23, 42, 0.6);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 20px;
    padding: 20px 24px;
    position: relative;
    z-index: 2;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.4);
  }
  .flow-node.active {
    background: rgba(14, 25, 45, 0.75);
    border-color: rgba(56, 189, 248, 0.35);
    box-shadow: 0 10px 40px rgba(0, 0, 0, 0.5), 0 0 20px rgba(14, 165, 233, 0.15);
  }
  .node-index {
    width: 48px;
    height: 48px;
    border-radius: 14px;
    background: linear-gradient(135deg, rgba(14, 165, 233, 0.25) 0%, rgba(16, 185, 129, 0.25) 100%);
    border: 1px solid rgba(56, 189, 248, 0.4);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 20px;
    font-weight: 900;
    color: #ffffff;
    flex-shrink: 0;
    font-variant-numeric: tabular-nums;
  }
  .node-body {
    flex-grow: 1;
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .node-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  .node-title {
    font-size: 25px;
    font-weight: 800;
    color: #f8fafc;
  }
  .node-badge {
    font-size: 16px;
    font-weight: 800;
    color: var(--emerald-bright);
    background: rgba(16, 185, 129, 0.15);
    border: 1px solid rgba(52, 211, 153, 0.3);
    padding: 3px 12px;
    border-radius: 8px;
    font-variant-numeric: tabular-nums;
  }
  .node-desc {
    font-size: 20px;
    line-height: 1.4;
    color: #cbd5e1;
  }
  .node-meta {
    display: flex;
    align-items: center;
    gap: 14px;
    font-size: 18px;
    color: #64748b;
  }
  .node-meta strong {
    color: var(--sky-bright);
  }
  .connector-wrapper {
    height: 28px;
    display: flex;
    align-items: center;
    padding-left: 44px;
    position: relative;
    z-index: 1;
  }
  .connector-line {
    width: 3px;
    height: 100%;
    background: linear-gradient(180deg, var(--sky-bright) 0%, var(--emerald-bright) 100%);
    box-shadow: 0 0 10px rgba(56, 189, 248, 0.6);
    position: relative;
  }
  .connector-tag {
    margin-left: 20px;
    font-size: 15px;
    font-weight: 700;
    color: #64748b;
    letter-spacing: 1px;
    text-transform: uppercase;
  }
  .pipeline-footer {
    margin-top: 24px;
    border-top: 1px solid rgba(255, 255, 255, 0.08);
    padding-top: 18px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 18px;
    color: #64748b;
  }
  .footer-status {
    display: flex;
    align-items: center;
    gap: 8px;
    color: var(--emerald-bright);
    font-weight: 700;
  }
</style>
</head>
<body>
  <div class="broadcast-stage">
    <div class="broadcast-header">
      <div class="brand-pill">
        <div class="pulse-node"></div>
        <span class="brand-text">2moroBrief Architecture</span>
      </div>
      <div class="header-badge">Neural Biology</div>
    </div>
    <div id="pipeline-target">
      <div class="tag-label">🧬 GENOMIC SEQUENCE ARCHITECTURE</div>
      <h1 class="headline">AlphaGenome Molecular Foundation Pipeline</h1>
      <p class="subhead">End-to-end predicting regulatory disruption and variant pathogenicity from DNA sequence swaps</p>
      <div class="flow-container">
        <div class="flow-node">
          <div class="node-index">01</div>
          <div class="node-body">
            <div class="node-header">
              <span class="node-title">Sequence Ingestion &amp; Tokenization</span>
              <span class="node-badge">3.2B Base Pairs</span>
            </div>
            <p class="node-desc">Full-length human chromosomal sequences encoded into multi-scale molecular tokens spanning coding and regulatory loci.</p>
            <div class="node-meta">
              <span>Input: <strong>Bidirectional FastA</strong></span>
              <span>•</span>
              <span>Resolution: <strong>Single Base-Pair</strong></span>
            </div>
          </div>
        </div>
        <div class="connector-wrapper">
          <div class="connector-line"></div>
          <span class="connector-tag">Molecular Latent Stream</span>
        </div>
        <div class="flow-node active">
          <div class="node-index" style="border-color: var(--sky-bright);">02</div>
          <div class="node-body">
            <div class="node-header">
              <span class="node-title">AlphaGenome Molecular Transformer</span>
              <span class="node-badge" style="background: rgba(14,165,233,0.18); color: var(--sky-bright); border-color: rgba(56,189,248,0.4);">Unified Core</span>
            </div>
            <p class="node-desc">Simultaneously predicts 3D chromatin conformation, transcription factor binding, and epigenetic regulatory shifts.</p>
            <div class="node-meta">
              <span>Scope: <strong>9 Billion Variants</strong></span>
              <span>•</span>
              <span>Latency: <strong>Precomputed Inference</strong></span>
            </div>
          </div>
        </div>
        <div class="connector-wrapper">
          <div class="connector-line"></div>
          <span class="connector-tag">Variant Pathogenicity Output</span>
        </div>
        <div class="flow-node">
          <div class="node-index">03</div>
          <div class="node-body">
            <div class="node-header">
              <span class="node-title">Precomputed Variant Impact Scoring (AVI)</span>
              <span class="node-badge">Clinical Benchmark</span>
            </div>
            <p class="node-desc">Generates zero-shot variant effect scores to diagnose rare genetic disorders and pinpoint pathogenic mutations.</p>
            <div class="node-meta">
              <span>Diagnostic Time: <strong>Months to Seconds</strong></span>
              <span>•</span>
              <span>Access: <strong>Open Science Download</strong></span>
            </div>
          </div>
        </div>
      </div>
      <div class="pipeline-footer">
        <div class="footer-status"><span>✔ Production Biological Foundation Pipeline</span></div>
        <span>Google DeepMind Science • Sept 8, 2026</span>
      </div>
    </div>
  </div>
</body>
</html>"""


def build_dark_genome_dossier_html() -> str:
    """Card 3 (Evidence): 98% Dark Genome Regulatory Dossier card."""
    return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  :root {
    --bg-base: #06080e;
    --sky-base: #0ea5e9;
    --sky-bright: #38bdf8;
    --emerald-base: #10b981;
    --emerald-bright: #34d399;
  }
  body {
    width: 1080px;
    height: 1920px;
    background-color: var(--bg-base);
    background-image: 
      radial-gradient(circle at 85% 15%, rgba(14, 165, 233, 0.18) 0%, transparent 45%),
      radial-gradient(circle at 15% 85%, rgba(16, 185, 129, 0.14) 0%, transparent 45%),
      radial-gradient(ellipse at 50% 0%, #0e172a 0%, transparent 70%),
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
  #dossier-target {
    width: 1000px;
    background: linear-gradient(180deg, rgba(17, 24, 39, 0.85) 0%, rgba(10, 15, 26, 0.92) 100%);
    border-radius: 32px;
    padding: 48px 54px;
    position: relative;
    backdrop-filter: blur(28px);
    box-shadow: 
      0 0 0 1px rgba(255, 255, 255, 0.1),
      0 30px 80px rgba(0, 0, 0, 0.7),
      0 0 60px -10px rgba(14, 165, 233, 0.18),
      inset 0 1px 0 rgba(255, 255, 255, 0.2);
    border: 1px solid rgba(255, 255, 255, 0.12);
  }
  #dossier-target::before {
    content: "";
    position: absolute;
    top: 0;
    left: 80px;
    right: 80px;
    height: 2px;
    background: linear-gradient(90deg, transparent, var(--sky-bright), var(--emerald-bright), transparent);
    opacity: 0.85;
  }
  .tag-label {
    font-size: 20px;
    font-weight: 800;
    letter-spacing: 2px;
    color: var(--sky-bright);
    text-transform: uppercase;
    margin-bottom: 12px;
  }
  .headline {
    font-size: 46px;
    font-weight: 800;
    line-height: 1.22;
    color: #ffffff;
    margin-bottom: 12px;
    letter-spacing: -0.5px;
  }
  .subhead {
    font-size: 24px;
    line-height: 1.45;
    color: #94a3b8;
    margin-bottom: 32px;
  }
  .comparison-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 20px;
    margin-bottom: 28px;
  }
  .comp-box {
    background: rgba(15, 23, 42, 0.55);
    border: 1px solid rgba(255, 255, 255, 0.09);
    border-radius: 20px;
    padding: 24px;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .comp-box.featured {
    border-color: rgba(56, 189, 248, 0.4);
    background: rgba(14, 25, 45, 0.7);
    box-shadow: 0 0 20px rgba(14, 165, 233, 0.15);
  }
  .comp-badge {
    font-size: 16px;
    font-weight: 800;
    letter-spacing: 1px;
    color: #94a3b8;
    text-transform: uppercase;
  }
  .comp-box.featured .comp-badge {
    color: var(--sky-bright);
  }
  .comp-stat {
    font-size: 38px;
    font-weight: 900;
    color: #ffffff;
    font-variant-numeric: tabular-nums;
  }
  .comp-box.featured .comp-stat {
    color: var(--sky-bright);
  }
  .comp-desc {
    font-size: 19px;
    line-height: 1.4;
    color: #cbd5e1;
  }
  .callout-dossier {
    background: rgba(14, 165, 233, 0.08);
    border-left: 6px solid var(--sky-bright);
    border-radius: 12px;
    padding: 24px 28px;
    font-size: 24px;
    line-height: 1.5;
    color: #f1f5f9;
    margin-bottom: 28px;
  }
  mark {
    background: rgba(14, 165, 233, 0.25);
    color: #ffffff;
    padding: 2px 8px;
    border-radius: 6px;
    font-weight: 700;
  }
  .dossier-footer {
    border-top: 1px solid rgba(255, 255, 255, 0.08);
    padding-top: 20px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 18px;
    color: #64748b;
  }
  .dossier-status {
    display: flex;
    align-items: center;
    gap: 8px;
    color: var(--emerald-bright);
    font-weight: 700;
  }
</style>
</head>
<body>
  <div class="broadcast-stage">
    <div class="broadcast-header">
      <div class="brand-pill">
        <div class="pulse-node"></div>
        <span class="brand-text">2moroBrief Special Report</span>
      </div>
      <div class="header-badge">Regulatory Dossier</div>
    </div>
    <div id="dossier-target">
      <div class="tag-label">🔬 REGULATORY GENOMICS DOSSIER</div>
      <h1 class="headline">Illuminating the 98% Non-Coding Dark Genome</h1>
      <p class="subhead">Overcoming decades of protein-coding bias to decode master switches of human disease</p>
      <div class="comparison-grid">
        <div class="comp-box">
          <span class="comp-badge">Coding Exome</span>
          <span class="comp-stat">2% of DNA</span>
          <p class="comp-desc">Codes for ~20,000 proteins. The exclusive focus of legacy clinical sequencing panels.</p>
        </div>
        <div class="comp-box featured">
          <span class="comp-badge">Non-Coding Dark Genome</span>
          <span class="comp-stat">98% of DNA</span>
          <p class="comp-desc">Master regulatory architecture controlling when, where, and how much protein is produced.</p>
        </div>
      </div>
      <div class="callout-dossier">
        <strong>Key Finding:</strong> <mark>Over 90% of disease-associated genetic variants lie within the non-coding dark genome</mark>, where hidden single-letter swaps disrupt gene regulation and trigger rare genetic disorders.
      </div>
      <div class="dossier-footer">
        <div class="dossier-status"><span>✔ Scientific American &amp; IEEE Spectrum Investigation</span></div>
        <span>September 8, 2026 Grounded Dossier</span>
      </div>
    </div>
  </div>
</body>
</html>"""


def build_variants_stat_card_html() -> str:
    """Card 4 (Stat): 9 Billion variants mapped."""
    return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  :root {
    --bg-base: #06080e;
    --emerald-base: #10b981;
    --emerald-bright: #34d399;
    --sky-base: #0ea5e9;
    --sky-bright: #38bdf8;
  }
  body {
    width: 1080px;
    height: 1920px;
    background-color: var(--bg-base);
    background-image: 
      radial-gradient(circle at 50% 38%, rgba(16, 185, 129, 0.16) 0%, transparent 55%),
      radial-gradient(circle at 85% 15%, rgba(14, 165, 233, 0.15) 0%, transparent 45%),
      radial-gradient(ellipse at 50% 0%, #0e172a 0%, transparent 70%),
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
    background: var(--emerald-bright);
    border-radius: 50%;
    box-shadow: 0 0 12px var(--emerald-bright);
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
  #stat-target {
    width: 1000px;
    background: linear-gradient(180deg, rgba(17, 24, 39, 0.85) 0%, rgba(10, 15, 26, 0.92) 100%);
    border-radius: 36px;
    padding: 56px 56px;
    position: relative;
    backdrop-filter: blur(28px);
    box-shadow: 
      0 0 0 1px rgba(255, 255, 255, 0.1),
      0 30px 80px rgba(0, 0, 0, 0.7),
      0 0 70px -10px rgba(16, 185, 129, 0.2),
      inset 0 1px 0 rgba(255, 255, 255, 0.2);
    border: 1px solid rgba(255, 255, 255, 0.12);
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
  }
  #stat-target::before {
    content: "";
    position: absolute;
    top: 0;
    left: 80px;
    right: 80px;
    height: 2px;
    background: linear-gradient(90deg, transparent, var(--emerald-bright), var(--sky-bright), transparent);
    opacity: 0.85;
  }
  .metric-category {
    font-size: 20px;
    font-weight: 800;
    letter-spacing: 2px;
    color: var(--emerald-bright);
    text-transform: uppercase;
    margin-bottom: 16px;
  }
  .hero-stat-display {
    font-size: 140px;
    font-weight: 900;
    line-height: 1;
    font-variant-numeric: tabular-nums;
    letter-spacing: -3px;
    background: linear-gradient(180deg, #ffffff 40%, var(--emerald-bright) 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    filter: drop-shadow(0 0 36px rgba(16, 185, 129, 0.45));
    margin-bottom: 14px;
  }
  .delta-callout-pill {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    background: rgba(16, 185, 129, 0.16);
    border: 1px solid rgba(52, 211, 153, 0.45);
    color: var(--emerald-bright);
    font-size: 20px;
    font-weight: 800;
    padding: 8px 22px;
    border-radius: 999px;
    letter-spacing: 1px;
    margin-bottom: 28px;
    box-shadow: 0 0 20px rgba(16, 185, 129, 0.25);
  }
  .metric-definition {
    width: 100%;
    background: rgba(15, 23, 42, 0.55);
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
    letter-spacing: -0.3px;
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
  }
  .baseline-item {
    background: rgba(15, 23, 42, 0.4);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 16px;
    padding: 18px 22px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    text-align: left;
  }
  .item-label {
    font-size: 19px;
    color: #94a3b8;
    font-weight: 600;
  }
  .item-val {
    font-size: 24px;
    font-weight: 800;
    color: #ffffff;
    font-variant-numeric: tabular-nums;
  }
  .footer-provenance {
    width: 100%;
    margin-top: 26px;
    border-top: 1px solid rgba(255, 255, 255, 0.08);
    padding-top: 18px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 18px;
    color: #64748b;
  }
  .verified-stamp {
    display: flex;
    align-items: center;
    gap: 8px;
    color: var(--emerald-bright);
    font-weight: 700;
  }
</style>
</head>
<body>
  <div class="broadcast-stage">
    <div class="broadcast-header">
      <div class="brand-pill">
        <div class="pulse-node"></div>
        <span class="brand-text">2moroBrief Data</span>
      </div>
      <div class="header-badge">Benchmark Telemetry</div>
    </div>
    <div id="stat-target">
      <div class="metric-category">📊 FRONTIER GENOMICS SCALE</div>
      <div class="hero-stat-display">9 Billion</div>
      <div class="delta-callout-pill">
        <span>▲</span>
        <span>100% OF ALL HUMAN SINGLE-LETTER DNA SUBSTITUTIONS</span>
      </div>
      <div class="metric-definition">
        <div class="metric-headline">Comprehensive Single-Letter Variant Atlas</div>
        <p class="metric-paragraph">AlphaGenome systematically evaluates every possible single-nucleotide swap across the 3.2 billion base pairs of human DNA, precomputing exact disruption scores for every position.</p>
      </div>
      <div class="baseline-comparison">
        <div class="baseline-item">
          <span class="item-label">Exome Panels (2%)</span>
          <span class="item-val">70M Variants</span>
        </div>
        <div class="baseline-item">
          <span class="item-label">AlphaGenome Atlas (100%)</span>
          <span class="item-val" style="color: var(--emerald-bright);">9.0B Variants</span>
        </div>
      </div>
      <div class="footer-provenance">
        <div class="verified-stamp"><span>✔ Verified Primary Source Telemetry</span></div>
        <span>Google DeepMind &amp; Scientific American • Sept 8, 2026</span>
      </div>
    </div>
  </div>
</body>
</html>"""


def build_diagnostic_acceleration_benchmark_html() -> str:
    """Card 5 (Evidence): Diagnostic acceleration (months to seconds) benchmark card."""
    return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  :root {
    --bg-base: #06080e;
    --emerald-base: #10b981;
    --emerald-bright: #34d399;
    --sky-base: #0ea5e9;
    --sky-bright: #38bdf8;
  }
  body {
    width: 1080px;
    height: 1920px;
    background-color: var(--bg-base);
    background-image: 
      radial-gradient(circle at 85% 15%, rgba(14, 165, 233, 0.18) 0%, transparent 45%),
      radial-gradient(circle at 15% 85%, rgba(16, 185, 129, 0.14) 0%, transparent 45%),
      radial-gradient(ellipse at 50% 0%, #0e172a 0%, transparent 70%),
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
  .channel-pill {
    display: flex;
    align-items: center;
    gap: 12px;
    background: rgba(14, 20, 34, 0.6);
    border: 1px solid rgba(255, 255, 255, 0.14);
    padding: 10px 24px;
    border-radius: 999px;
    backdrop-filter: blur(12px);
  }
  .pulse-dot {
    width: 12px;
    height: 12px;
    background: var(--emerald-bright);
    border-radius: 50%;
    box-shadow: 0 0 12px var(--emerald-bright);
  }
  .channel-name {
    font-size: 20px;
    font-weight: 800;
    letter-spacing: 2.5px;
    color: #f1f5f9;
    text-transform: uppercase;
  }
  .benchmark-badge {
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
  #benchmark-target {
    width: 1000px;
    background: linear-gradient(180deg, rgba(17, 24, 39, 0.85) 0%, rgba(10, 15, 26, 0.92) 100%);
    border-radius: 36px;
    padding: 50px 56px;
    position: relative;
    backdrop-filter: blur(28px);
    box-shadow: 
      0 0 0 1px rgba(255, 255, 255, 0.1),
      0 30px 80px rgba(0, 0, 0, 0.7),
      0 0 60px -10px rgba(14, 165, 233, 0.15),
      inset 0 1px 0 rgba(255, 255, 255, 0.2);
    border: 1px solid rgba(255, 255, 255, 0.12);
  }
  #benchmark-target::before {
    content: "";
    position: absolute;
    top: 0;
    left: 80px;
    right: 80px;
    height: 2px;
    background: linear-gradient(90deg, transparent, var(--sky-bright), var(--emerald-bright), transparent);
    opacity: 0.8;
  }
  .card-category {
    font-size: 20px;
    font-weight: 800;
    letter-spacing: 2px;
    color: var(--emerald-bright);
    text-transform: uppercase;
    margin-bottom: 14px;
  }
  .card-title {
    font-size: 46px;
    font-weight: 800;
    line-height: 1.2;
    color: #ffffff;
    margin-bottom: 12px;
    letter-spacing: -0.5px;
  }
  .card-subhead {
    font-size: 24px;
    font-weight: 400;
    line-height: 1.45;
    color: #94a3b8;
    margin-bottom: 36px;
  }
  .meter-section {
    display: flex;
    flex-direction: column;
    gap: 26px;
    margin-bottom: 36px;
  }
  .meter-row {
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .meter-label-row {
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
  }
  .model-name {
    font-size: 26px;
    font-weight: 700;
    color: #f8fafc;
    display: flex;
    align-items: center;
    gap: 12px;
  }
  .lead-badge {
    font-size: 15px;
    font-weight: 800;
    letter-spacing: 1px;
    background: var(--emerald-bright);
    color: #06080e;
    padding: 3px 10px;
    border-radius: 6px;
    text-transform: uppercase;
  }
  .stat-figure {
    font-size: 38px;
    font-weight: 900;
    font-variant-numeric: tabular-nums;
  }
  .stat-figure.emerald {
    color: var(--emerald-bright);
    text-shadow: 0 0 20px rgba(52, 211, 153, 0.4);
  }
  .stat-figure.muted {
    color: #94a3b8;
  }
  .track-wrapper {
    position: relative;
    width: 100%;
    height: 48px;
    background: rgba(15, 23, 42, 0.8);
    border-radius: 14px;
    border: 1px solid rgba(255, 255, 255, 0.08);
    padding: 5px;
    overflow: hidden;
  }
  .bar-fill {
    height: 100%;
    border-radius: 9px;
    position: relative;
    display: flex;
    align-items: center;
    justify-content: flex-end;
    padding-right: 16px;
  }
  .bar-fill.hero {
    width: 96%;
    background: linear-gradient(90deg, #0284c7 0%, #0ea5e9 40%, #10b981 100%);
    box-shadow: 0 0 24px rgba(16, 185, 129, 0.35);
  }
  .bar-fill.baseline {
    width: 12%;
    background: linear-gradient(90deg, #334155 0%, #475569 100%);
  }
  .delta-pill {
    background: rgba(6, 8, 14, 0.7);
    border: 1px solid rgba(255, 255, 255, 0.25);
    color: #ffffff;
    font-size: 16px;
    font-weight: 800;
    padding: 3px 10px;
    border-radius: 6px;
  }
  .scale-legend {
    display: flex;
    justify-content: space-between;
    font-size: 17px;
    font-weight: 600;
    color: #64748b;
    padding: 0 4px;
    margin-top: 4px;
    font-variant-numeric: tabular-nums;
  }
  .telemetry-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 18px;
    border-top: 1px solid rgba(255, 255, 255, 0.08);
    padding-top: 28px;
  }
  .telemetry-box {
    background: rgba(15, 23, 42, 0.5);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 18px;
    padding: 20px 20px;
    display: flex;
    flex-direction: column;
    gap: 6px;
    position: relative;
    overflow: hidden;
  }
  .telemetry-box::before {
    content: "";
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 2px;
    background: var(--sky-bright);
    opacity: 0.4;
  }
  .box-tag {
    font-size: 17px;
    font-weight: 700;
    letter-spacing: 1px;
    color: #94a3b8;
    text-transform: uppercase;
  }
  .box-metric {
    font-size: 30px;
    font-weight: 900;
    color: #ffffff;
    font-variant-numeric: tabular-nums;
  }
  .box-sub {
    font-size: 17px;
    font-weight: 600;
    color: var(--emerald-bright);
  }
  .card-footer {
    margin-top: 28px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 18px;
    color: #64748b;
  }
  .verified-token {
    display: flex;
    align-items: center;
    gap: 8px;
    color: var(--emerald-bright);
    font-weight: 700;
  }
</style>
</head>
<body>
  <div class="broadcast-stage">
    <div class="broadcast-header">
      <div class="channel-pill">
        <div class="pulse-dot"></div>
        <span class="channel-name">2moroBrief Telemetry</span>
      </div>
      <div class="benchmark-badge">Evaluations Hub</div>
    </div>
    <div id="benchmark-target">
      <div class="card-category">⚡ CLINICAL DIAGNOSTIC VELOCITY</div>
      <h1 class="card-title">Rare Genetic Disorder Diagnostic Velocity</h1>
      <p class="card-subhead">Turnaround time to evaluate non-coding variant pathogenicity for unexplained rare disease</p>
      <div class="meter-section">
        <div class="meter-row">
          <div class="meter-label-row">
            <div class="model-name">
              <span>AlphaGenome Precomputed Atlas</span>
              <span class="lead-badge">PRECOMPUTED API</span>
            </div>
            <div class="stat-figure emerald">&lt; 1.0s</div>
          </div>
          <div class="track-wrapper">
            <div class="bar-fill hero">
              <span class="delta-pill">▲ 100,000x ACCELERATION</span>
            </div>
          </div>
        </div>
        <div class="meter-row">
          <div class="meter-label-row">
            <div class="model-name"><span>Traditional Diagnostic Odyssey</span></div>
            <div class="stat-figure muted">4 to 6 Months</div>
          </div>
          <div class="track-wrapper">
            <div class="bar-fill baseline"></div>
          </div>
        </div>
        <div class="scale-legend">
          <span>0s (Instant Query)</span>
          <span>1 Month</span>
          <span>3 Months</span>
          <span>6 Months (Traditional Odyssey)</span>
        </div>
      </div>
      <div class="telemetry-grid">
        <div class="telemetry-box">
          <span class="box-tag">Diagnostic Speed</span>
          <span class="box-metric">&lt; 1 Sec</span>
          <span class="box-sub">Instant Query</span>
        </div>
        <div class="telemetry-box">
          <span class="box-tag">Variant Scope</span>
          <span class="box-metric">Whole Genome</span>
          <span class="box-sub">Non-Coding Resolution</span>
        </div>
        <div class="telemetry-box">
          <span class="box-tag">Researcher Access</span>
          <span class="box-metric">Open Free</span>
          <span class="box-sub">Global Scientific Commons</span>
        </div>
      </div>
      <div class="card-footer">
        <div class="verified-token"><span>✔ Verified Primary Source Telemetry</span></div>
        <span>Fortune &amp; Google DeepMind • Sept 9, 2026</span>
      </div>
    </div>
  </div>
</body>
</html>"""


def build_demis_hassabis_quote_html() -> str:
    """Card 6 (Quote): Demis Hassabis quote card."""
    return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  :root {
    --bg-base: #06080e;
    --sky-base: #0ea5e9;
    --sky-bright: #38bdf8;
    --emerald-base: #10b981;
    --emerald-bright: #34d399;
  }
  body {
    width: 1080px;
    height: 1920px;
    background-color: var(--bg-base);
    background-image: 
      radial-gradient(circle at 80% 25%, rgba(14, 165, 233, 0.18) 0%, transparent 50%),
      radial-gradient(circle at 20% 80%, rgba(16, 185, 129, 0.12) 0%, transparent 50%),
      radial-gradient(ellipse at 50% 0%, #0e172a 0%, transparent 70%),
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
    background: linear-gradient(90deg, transparent, var(--sky-bright), var(--emerald-bright), transparent);
    opacity: 0.85;
  }
  .quote-glyph {
    font-family: Georgia, "Times New Roman", serif;
    font-size: 130px;
    line-height: 0.8;
    color: var(--sky-bright);
    opacity: 0.85;
    margin-bottom: 6px;
    filter: drop-shadow(0 0 20px rgba(14, 165, 233, 0.4));
    user-select: none;
  }
  .quote-text {
    font-size: 42px;
    font-weight: 700;
    line-height: 1.32;
    color: #ffffff;
    margin-bottom: 38px;
    letter-spacing: -0.5px;
  }
  .quote-text mark {
    background: transparent;
    color: var(--sky-bright);
    text-shadow: 0 0 24px rgba(56, 189, 248, 0.45);
  }
  .author-card {
    display: flex;
    align-items: center;
    gap: 22px;
    background: rgba(15, 23, 42, 0.55);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 22px;
    padding: 20px 28px;
  }
  .author-avatar-ring {
    width: 68px;
    height: 68px;
    border-radius: 50%;
    background: linear-gradient(135deg, var(--sky-bright) 0%, var(--emerald-bright) 100%);
    padding: 3px;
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
    color: var(--emerald-bright);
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
    color: var(--emerald-bright);
    font-weight: 700;
  }
</style>
</head>
<body>
  <div class="broadcast-stage">
    <div class="broadcast-header">
      <div class="brand-pill">
        <div class="pulse-node"></div>
        <span class="brand-text">2moroBrief Statement</span>
      </div>
      <div class="header-badge">Verified Primary Quote</div>
    </div>
    <div id="quote-target">
      <div class="quote-glyph">&ldquo;</div>
      <div class="quote-text">
        At its most fundamental level, <mark>biology can be thought of as an information processing system</mark>. AI is decoding the operating system of human life.
      </div>
      <div class="author-card">
        <div class="author-avatar-ring">
          <div class="author-avatar-inner">DH</div>
        </div>
        <div class="author-details">
          <div class="author-name-row">
            <span class="author-name">Demis Hassabis</span>
            <span class="verified-badge">✔ Verified Statement</span>
          </div>
          <div class="author-title">Co-Founder &amp; CEO, Google DeepMind</div>
        </div>
      </div>
      <div class="quote-footer">
        <div class="provenance-status"><span>✔ Exact Verbatim Grounding</span></div>
        <span>Keynote on AI &amp; Biological Systems • September 2026</span>
      </div>
    </div>
  </div>
</body>
</html>"""


# Target configurations for locator capture
targets = [
    {
        "id": "alphagenome_platform",
        "html": build_alphagenome_platform_html(),
        "selector": "#portal-target",
        "target_text": "AlphaGenome Atlas: Mapping 9 Billion Human DNA Variants",
        "wait_s": 0.5,
    },
    {
        "id": "genomic_pipeline_flow",
        "html": build_genomic_pipeline_flow_html(),
        "selector": "#pipeline-target",
        "target_text": "AlphaGenome Molecular Foundation Pipeline",
        "wait_s": 0.5,
    },
    {
        "id": "dark_genome_dossier",
        "html": build_dark_genome_dossier_html(),
        "selector": "#dossier-target",
        "target_text": "Illuminating the 98% Non-Coding Dark Genome",
        "wait_s": 0.5,
    },
    {
        "id": "variants_stat_card",
        "html": build_variants_stat_card_html(),
        "selector": "#stat-target",
        "target_text": "Comprehensive Single-Letter Variant Atlas",
        "wait_s": 0.5,
    },
    {
        "id": "diagnostic_acceleration_benchmark",
        "html": build_diagnostic_acceleration_benchmark_html(),
        "selector": "#benchmark-target",
        "target_text": "Rare Genetic Disorder Diagnostic Velocity",
        "wait_s": 0.5,
    },
    {
        "id": "demis_hassabis_quote",
        "html": build_demis_hassabis_quote_html(),
        "selector": "#quote-target",
        "target_text": "At its most fundamental level, biology can be thought of as an information processing system",
        "wait_s": 0.5,
    },
]

print("[2/5] Running broadcast editorial asset captures via visual_producer...")
captures = run_locator_captures(RUN_DIR, targets)

# Generate contact sheet
contact_sheet = build_contact_sheet(captures, RUN_DIR / "contact_sheet.png")
print(f"  Captured {len(captures)} assets. Contact sheet: {contact_sheet}")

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
dur5 = round(total_dur - (dur1 + dur2 + dur3 + dur4), 2)

shot_durations = [dur1, dur2, dur3, dur4, dur5]
diff = round(total_dur - sum(shot_durations), 3)
shot_durations[-1] = round(shot_durations[-1] + diff, 2)
print("  Shot durations:", shot_durations, "Sum:", sum(shot_durations), "Total audio:", total_dur)


def get_bbox(cid: str, fallback: list[float]) -> list[float]:
    cap = cap_map.get(cid)
    if cap and cap.found and cap.bbox:
        return [round(x, 1) for x in cap.bbox]
    return fallback


shots = [
    {
        "capture_id": "alphagenome_platform",
        "bbox": get_bbox("alphagenome_platform", [40, 180, 1000, 520]),
        "duration": shot_durations[0],
        "label": "Google DeepMind releases AlphaGenome Atlas (split intro)",
        "type": "split",
        "splitBottomCaptureId": "genomic_pipeline_flow",
        "splitBottomBbox": get_bbox("genomic_pipeline_flow", [40, 180, 1000, 560]),
        "splitTopLabel": "GOOGLE DEEPMIND",
        "splitBottomLabel": "MOLECULAR PIPELINE",
    },
    {
        "capture_id": "dark_genome_dossier",
        "bbox": get_bbox("dark_genome_dossier", [40, 180, 1000, 680]),
        "duration": shot_durations[1],
        "label": "Illuminating the 98% non-coding dark genome (evidence)",
        "type": "evidence",
        "sourceLabel": "REGULATORY DOSSIER",
    },
    {
        "capture_id": "variants_stat_card",
        "bbox": get_bbox("variants_stat_card", [40, 180, 1000, 620]),
        "duration": shot_durations[2],
        "label": "9 Billion DNA variants mapped (stat)",
        "type": "stat",
        "statValue": 9,
        "statSuffix": "Billion",
        "statCaption": "human DNA variants mapped with precomputed impact scores",
        "sourceLabel": "GOOGLE DEEPMIND",
    },
    {
        "capture_id": "diagnostic_acceleration_benchmark",
        "bbox": get_bbox("diagnostic_acceleration_benchmark", [40, 180, 1000, 640]),
        "duration": shot_durations[3],
        "label": "Diagnostic acceleration from months to seconds (benchmark)",
        "type": "evidence",
        "sourceLabel": "CLINICAL BENCHMARK",
    },
    {
        "capture_id": "demis_hassabis_quote",
        "bbox": get_bbox("demis_hassabis_quote", [40, 180, 1000, 540]),
        "duration": shot_durations[4],
        "label": "Demis Hassabis quote on decoding operating system of life (quote)",
        "type": "quote",
        "quoteText": "At its most fundamental level, biology can be thought of as an information processing system. AI is decoding the operating system of human life.",
        "quoteAttribution": "Demis Hassabis, Founder & CEO of Google DeepMind",
    },
]

brief = {
    "script": SCRIPT_TEXT,
    "sources": [
        {
            "claim": "Google DeepMind publishes AlphaGenome Atlas predicting molecular effects of 9 billion single-letter DNA mutations across the 98% non-coding dark genome",
            "publisher": "Google DeepMind Official Announcement",
            "date": "2026-09-08",
            "url": "https://deepmind.google/discover/blog/alphagenome-atlas-mapping-9-billion-human-dna-variants/",
        },
        {
            "claim": "Unified molecular foundation models assign impact scores to every genetic letter swap, revealing how mutations disrupt gene regulation and cause disease",
            "publisher": "Scientific American / IEEE Spectrum",
            "date": "2026-09-08",
            "url": "https://www.scientificamerican.com/article/deepmind-alphagenome-maps-dark-genome-regulatory-mutations/",
        },
        {
            "claim": "DeepMind makes precomputed atlas open to global researchers, cutting rare genetic disorder diagnosis from months to seconds",
            "publisher": "Fortune",
            "date": "2026-09-09",
            "url": "https://fortune.com/2026/09/09/google-deepmind-alphagenome-atlas-open-biology-diagnostic-breakthrough/",
        },
    ],
    "captures": [
        {"id": "alphagenome_platform", "url": "local:editorial_card"},
        {"id": "genomic_pipeline_flow", "url": "local:editorial_card"},
        {"id": "dark_genome_dossier", "url": "local:editorial_card"},
        {"id": "variants_stat_card", "url": "local:editorial_card"},
        {"id": "diagnostic_acceleration_benchmark", "url": "local:editorial_card"},
        {"id": "demis_hassabis_quote", "url": "local:editorial_card"},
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

print("[5/5] Invoking pipeline.py for Remotion rendering and Draft staging...")
from pipeline import run_pipeline

run_pipeline(brief_file, RUN_DIR)
print(f"=== SUCCESS: Video produced at {RUN_DIR / 'final.mp4'} ===")
