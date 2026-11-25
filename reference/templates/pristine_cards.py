"""
2moroBrief Pristine Card Generator Library
Design System Implementation for 1080x1920 Vertical Broadcast Video.
Provides dynamic HTML/CSS template builders for Playwright and Remotion pipelines.
"""
from __future__ import annotations
from typing import TypedDict

class TelemetryMetric(TypedDict, total=False):
    tag: str
    metric: str
    sub: str

class FlowNode(TypedDict, total=False):
    index: str
    title: str
    badge: str
    desc: str
    meta_left_label: str
    meta_left_val: str
    meta_right_label: str
    meta_right_val: str
    is_active: bool

class BaselineItem(TypedDict):
    label: str
    val: str

def build_comparative_benchmark_html(
    category: str = "⚡ Interactivity Evaluation Metric",
    title: str = "Full-Duplex Interactivity Score",
    subhead: str = "Natural conversational turn-taking, barge-in response, and interruption tolerance",
    hero_model: str = "GPT-Live-1",
    hero_val: float = 80.1,
    hero_badge: str = "NEW API MODEL",
    delta_text: str = "▲ +34.7% GAIN",
    baseline_model: str = "GPT-Realtime-2.1",
    baseline_val: float = 45.4,
    telemetry_items: list[TelemetryMetric] | None = None,
    source_pub: str = "OpenAI Technical Report",
    source_date: str = "Sept 10, 2026",
) -> str:
    if telemetry_items is None:
        telemetry_items = [
            {"tag": "Turn Latency", "metric": "0.8s", "sub": "43% Faster"},
            {"tag": "Tool Accuracy", "metric": "87.0%", "sub": "Production Tier"},
            {"tag": "API Pricing", "metric": "$0.05", "sub": "Per Minute"},
        ]

    telemetry_html = "".join([
        f"""<div class="telemetry-box">
          <span class="box-tag">{item.get('tag', '')}</span>
          <span class="box-metric">{item.get('metric', '')}</span>
          <span class="box-sub">{item.get('sub', '')}</span>
        </div>""" for item in telemetry_items
    ])

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  :root {{
    --bg-base: #06080e;
    --emerald-base: #10b981;
    --emerald-bright: #34d399;
    --sky-base: #0ea5e9;
    --sky-bright: #38bdf8;
    --card-surface: linear-gradient(180deg, rgba(17, 24, 39, 0.78) 0%, rgba(10, 15, 26, 0.88) 100%);
  }}
  body {{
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
  }}
  .broadcast-stage {{
    width: 1080px;
    height: 1920px;
    padding-top: 140px;
    display: flex;
    flex-direction: column;
    align-items: center;
  }}
  .broadcast-header {{
    width: 1000px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 24px;
  }}
  .channel-pill {{
    display: flex;
    align-items: center;
    gap: 12px;
    background: rgba(14, 20, 34, 0.6);
    border: 1px solid rgba(255, 255, 255, 0.14);
    padding: 10px 24px;
    border-radius: 999px;
    backdrop-filter: blur(12px);
  }}
  .pulse-dot {{
    width: 12px;
    height: 12px;
    background: var(--emerald-bright);
    border-radius: 50%;
    box-shadow: 0 0 12px var(--emerald-bright);
  }}
  .channel-name {{
    font-size: 20px;
    font-weight: 800;
    letter-spacing: 2.5px;
    color: #f1f5f9;
    text-transform: uppercase;
  }}
  .benchmark-badge {{
    font-size: 18px;
    font-weight: 700;
    letter-spacing: 1.5px;
    color: var(--sky-bright);
    background: rgba(14, 165, 233, 0.15);
    border: 1px solid rgba(56, 189, 248, 0.35);
    padding: 8px 22px;
    border-radius: 999px;
    text-transform: uppercase;
  }}
  #target-card {{
    width: 1000px;
    background: var(--card-surface);
    border-radius: 36px;
    padding: 56px 60px;
    position: relative;
    backdrop-filter: blur(28px);
    box-shadow: 
      0 0 0 1px rgba(255, 255, 255, 0.1),
      0 30px 80px rgba(0, 0, 0, 0.7),
      0 0 60px -10px rgba(14, 165, 233, 0.15),
      inset 0 1px 0 rgba(255, 255, 255, 0.2);
    border: 1px solid rgba(255, 255, 255, 0.12);
  }}
  #target-card::before {{
    content: "";
    position: absolute;
    top: 0;
    left: 80px;
    right: 80px;
    height: 2px;
    background: linear-gradient(90deg, transparent, var(--sky-bright), var(--emerald-bright), transparent);
    opacity: 0.8;
  }}
  .card-category {{
    font-size: 20px;
    font-weight: 800;
    letter-spacing: 2px;
    color: var(--emerald-bright);
    text-transform: uppercase;
    margin-bottom: 16px;
  }}
  .card-title {{
    font-size: 50px;
    font-weight: 800;
    line-height: 1.2;
    color: #ffffff;
    margin-bottom: 14px;
    letter-spacing: -0.5px;
  }}
  .card-subhead {{
    font-size: 26px;
    font-weight: 400;
    line-height: 1.45;
    color: #94a3b8;
    margin-bottom: 44px;
  }}
  .meter-section {{
    display: flex;
    flex-direction: column;
    gap: 32px;
    margin-bottom: 48px;
  }}
  .meter-row {{
    display: flex;
    flex-direction: column;
    gap: 12px;
  }}
  .meter-label-row {{
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
  }}
  .model-name {{
    font-size: 28px;
    font-weight: 700;
    color: #f8fafc;
    display: flex;
    align-items: center;
    gap: 12px;
  }}
  .lead-badge {{
    font-size: 16px;
    font-weight: 800;
    letter-spacing: 1px;
    background: var(--emerald-bright);
    color: #06080e;
    padding: 4px 12px;
    border-radius: 6px;
    text-transform: uppercase;
  }}
  .stat-figure {{
    font-size: 42px;
    font-weight: 900;
    font-variant-numeric: tabular-nums;
    letter-spacing: -0.5px;
  }}
  .stat-figure.emerald {{
    color: var(--emerald-bright);
    text-shadow: 0 0 20px rgba(52, 211, 153, 0.4);
  }}
  .stat-figure.muted {{
    color: #94a3b8;
  }}
  .track-wrapper {{
    position: relative;
    width: 100%;
    height: 52px;
    background: rgba(15, 23, 42, 0.8);
    border-radius: 16px;
    border: 1px solid rgba(255, 255, 255, 0.08);
    padding: 6px;
    overflow: hidden;
  }}
  .bar-fill {{
    height: 100%;
    border-radius: 10px;
    position: relative;
    display: flex;
    align-items: center;
    justify-content: flex-end;
    padding-right: 18px;
  }}
  .bar-fill.hero {{
    width: {min(max(hero_val, 5.0), 100.0)}%;
    background: linear-gradient(90deg, #0284c7 0%, #0ea5e9 40%, #10b981 100%);
    box-shadow: 0 0 24px rgba(16, 185, 129, 0.35);
  }}
  .bar-fill.hero::after {{
    content: "";
    position: absolute;
    right: 0;
    top: 0;
    bottom: 0;
    width: 4px;
    background: #ffffff;
    box-shadow: 0 0 12px #ffffff;
    border-radius: 2px;
  }}
  .bar-fill.baseline {{
    width: {min(max(baseline_val, 5.0), 100.0)}%;
    background: linear-gradient(90deg, #334155 0%, #475569 100%);
  }}
  .delta-pill {{
    background: rgba(6, 8, 14, 0.7);
    border: 1px solid rgba(255, 255, 255, 0.25);
    color: #ffffff;
    font-size: 18px;
    font-weight: 800;
    padding: 3px 10px;
    border-radius: 8px;
    font-variant-numeric: tabular-nums;
  }}
  .scale-legend {{
    display: flex;
    justify-content: space-between;
    font-size: 18px;
    font-weight: 600;
    color: #64748b;
    padding: 0 4px;
    margin-top: 4px;
    font-variant-numeric: tabular-nums;
  }}
  .telemetry-grid {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 20px;
    border-top: 1px solid rgba(255, 255, 255, 0.08);
    padding-top: 36px;
  }}
  .telemetry-box {{
    background: rgba(15, 23, 42, 0.5);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 20px;
    padding: 24px 22px;
    display: flex;
    flex-direction: column;
    gap: 6px;
    position: relative;
    overflow: hidden;
  }}
  .telemetry-box::before {{
    content: "";
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 2px;
    background: var(--sky-bright);
    opacity: 0.4;
  }}
  .box-tag {{
    font-size: 18px;
    font-weight: 700;
    letter-spacing: 1px;
    color: #94a3b8;
    text-transform: uppercase;
  }}
  .box-metric {{
    font-size: 34px;
    font-weight: 900;
    color: #ffffff;
    font-variant-numeric: tabular-nums;
    letter-spacing: -0.5px;
  }}
  .box-sub {{
    font-size: 18px;
    font-weight: 600;
    color: var(--emerald-bright);
  }}
  .card-footer {{
    margin-top: 32px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 19px;
    color: #64748b;
  }}
  .verified-token {{
    display: flex;
    align-items: center;
    gap: 8px;
    color: var(--emerald-bright);
    font-weight: 700;
  }}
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
    <div id="target-card">
      <div class="card-category"><span>{category}</span></div>
      <h1 class="card-title">{title}</h1>
      <p class="card-subhead">{subhead}</p>
      <div class="meter-section">
        <div class="meter-row">
          <div class="meter-label-row">
            <div class="model-name">
              <span>{hero_model}</span>
              <span class="lead-badge">{hero_badge}</span>
            </div>
            <div class="stat-figure emerald">{hero_val}%</div>
          </div>
          <div class="track-wrapper">
            <div class="bar-fill hero">
              <span class="delta-pill">{delta_text}</span>
            </div>
          </div>
        </div>
        <div class="meter-row">
          <div class="meter-label-row">
            <div class="model-name"><span>{baseline_model}</span></div>
            <div class="stat-figure muted">{baseline_val}%</div>
          </div>
          <div class="track-wrapper">
            <div class="bar-fill baseline"></div>
          </div>
        </div>
        <div class="scale-legend">
          <span>0%</span>
          <span>25%</span>
          <span>50% (Baseline Bot)</span>
          <span>75%</span>
          <span>100% (Parity)</span>
        </div>
      </div>
      <div class="telemetry-grid">
        {telemetry_html}
      </div>
      <div class="card-footer">
        <div class="verified-token"><span>✔ Verified Primary Source</span></div>
        <span>{source_pub} • {source_date}</span>
      </div>
    </div>
  </div>
</body>
</html>"""


def build_pipeline_flow_html(
    category: str = "⚡ Full-Duplex Speech Engine",
    title: str = "Zero-Interruption Audio Pipeline",
    subhead: str = "Continuous bidirectional streaming replacing cascaded ASR, LLM, and TTS bottlenecks",
    nodes: list[FlowNode] | None = None,
    footer_tag: str = "Production API Protocol Spec",
    source_info: str = "OpenAI Realtime Infrastructure • Verified Primary Source",
) -> str:
    if nodes is None:
        nodes = [
            {
                "index": "01",
                "title": "Bidirectional PCM Ingestion",
                "badge": "24kHz Audio",
                "desc": "Continuous streaming microphone input with instant voice activity detection and local noise suppression.",
                "meta_left_label": "Barge-in",
                "meta_left_val": "Instant Trigger",
                "meta_right_label": "Buffer Delay",
                "meta_right_val": "< 5ms",
                "is_active": False,
            },
            {
                "index": "02",
                "title": "GPT-Live-1 Multimodal Transformer",
                "badge": "Simultaneous Processing",
                "desc": "Single unified neural network generates conversational voice tokens while actively listening to incoming audio.",
                "meta_left_label": "Turn Latency",
                "meta_left_val": "0.8 Seconds",
                "meta_right_label": "Interactivity",
                "meta_right_val": "80.1% Score",
                "is_active": True,
            },
            {
                "index": "03",
                "title": "Realtime Voice Synthesis & Dispatch",
                "badge": "12 Native Voices",
                "desc": "Expressive low-latency audio packet delivery with automated cancellation upon user interruption.",
                "meta_left_label": "Tool Accuracy",
                "meta_left_val": "87.0%",
                "meta_right_label": "Pricing",
                "meta_right_val": "$0.05 / min",
                "is_active": False,
            },
        ]

    nodes_html = []
    for i, node in enumerate(nodes):
        active_cls = " active" if node.get("is_active") else ""
        idx_style = " style=\"border-color: var(--sky-bright);\"" if node.get("is_active") else ""
        badge_style = (
            " style=\"background: rgba(14,165,233,0.18); color: var(--sky-bright); border-color: rgba(56,189,248,0.4);\""
            if node.get("is_active") else ""
        )
        node_block = f"""
        <div class="flow-node{active_cls}">
          <div class="node-index"{idx_style}>{node.get('index', f'0{i+1}')}</div>
          <div class="node-body">
            <div class="node-header">
              <span class="node-title">{node.get('title', '')}</span>
              <span class="node-telemetry-badge"{badge_style}>{node.get('badge', '')}</span>
            </div>
            <p class="node-desc">{node.get('desc', '')}</p>
            <div class="node-meta">
              <span>{node.get('meta_left_label', '')}: <strong>{node.get('meta_left_val', '')}</strong></span>
              <span>•</span>
              <span>{node.get('meta_right_label', '')}: <strong>{node.get('meta_right_val', '')}</strong></span>
            </div>
          </div>
        </div>"""
        nodes_html.append(node_block)

        if i < len(nodes) - 1:
            connector_block = """
        <div class="connector-wrapper">
          <div class="connector-line">
            <div class="connector-arrow"></div>
          </div>
          <span class="connector-tag">Low-Latency Stream Bus</span>
        </div>"""
            nodes_html.append(connector_block)

    rendered_nodes = "".join(nodes_html)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  :root {{
    --bg-base: #06080e;
    --sky-base: #0ea5e9;
    --sky-bright: #38bdf8;
    --emerald-base: #10b981;
    --emerald-bright: #34d399;
    --violet-base: #8b5cf6;
    --violet-bright: #a855f7;
    --card-surface: linear-gradient(180deg, rgba(17, 24, 39, 0.82) 0%, rgba(10, 15, 26, 0.90) 100%);
  }}
  body {{
    width: 1080px;
    height: 1920px;
    background-color: var(--bg-base);
    background-image: 
      radial-gradient(circle at 80% 20%, rgba(14, 165, 233, 0.18) 0%, transparent 45%),
      radial-gradient(circle at 20% 75%, rgba(139, 92, 246, 0.14) 0%, transparent 45%),
      radial-gradient(ellipse at 50% 0%, #0e172a 0%, transparent 70%),
      radial-gradient(rgba(255, 255, 255, 0.08) 1.5px, transparent 1.5px);
    background-size: 100% 100%, 100% 100%, 100% 100%, 36px 36px;
    color: #ffffff;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    overflow: hidden;
    -webkit-font-smoothing: antialiased;
  }}
  .broadcast-stage {{
    width: 1080px;
    height: 1920px;
    padding-top: 140px;
    display: flex;
    flex-direction: column;
    align-items: center;
  }}
  .broadcast-header {{
    width: 1000px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 24px;
  }}
  .brand-pill {{
    display: flex;
    align-items: center;
    gap: 12px;
    background: rgba(14, 20, 34, 0.65);
    border: 1px solid rgba(255, 255, 255, 0.14);
    padding: 10px 24px;
    border-radius: 999px;
    backdrop-filter: blur(12px);
  }}
  .pulse-node {{
    width: 12px;
    height: 12px;
    background: var(--sky-bright);
    border-radius: 50%;
    box-shadow: 0 0 12px var(--sky-bright);
  }}
  .brand-text {{
    font-size: 20px;
    font-weight: 800;
    letter-spacing: 2.5px;
    color: #f1f5f9;
    text-transform: uppercase;
  }}
  .header-badge {{
    font-size: 18px;
    font-weight: 700;
    letter-spacing: 1.5px;
    color: var(--emerald-bright);
    background: rgba(16, 185, 129, 0.15);
    border: 1px solid rgba(52, 211, 153, 0.35);
    padding: 8px 22px;
    border-radius: 999px;
    text-transform: uppercase;
  }}
  #target-card {{
    width: 1000px;
    background: var(--card-surface);
    border-radius: 36px;
    padding: 52px 56px;
    position: relative;
    backdrop-filter: blur(28px);
    box-shadow: 
      0 0 0 1px rgba(255, 255, 255, 0.1),
      0 30px 80px rgba(0, 0, 0, 0.7),
      0 0 60px -10px rgba(14, 165, 233, 0.18),
      inset 0 1px 0 rgba(255, 255, 255, 0.2);
    border: 1px solid rgba(255, 255, 255, 0.12);
  }}
  #target-card::before {{
    content: "";
    position: absolute;
    top: 0;
    left: 80px;
    right: 80px;
    height: 2px;
    background: linear-gradient(90deg, transparent, var(--sky-bright), var(--violet-bright), transparent);
    opacity: 0.85;
  }}
  .tag-label {{
    font-size: 20px;
    font-weight: 800;
    letter-spacing: 2px;
    color: var(--sky-bright);
    text-transform: uppercase;
    margin-bottom: 14px;
  }}
  .headline {{
    font-size: 48px;
    font-weight: 800;
    line-height: 1.22;
    color: #ffffff;
    margin-bottom: 14px;
    letter-spacing: -0.5px;
  }}
  .subhead {{
    font-size: 26px;
    line-height: 1.45;
    color: #94a3b8;
    margin-bottom: 40px;
  }}
  .flow-container {{
    display: flex;
    flex-direction: column;
    gap: 0;
  }}
  .flow-node {{
    display: flex;
    align-items: flex-start;
    gap: 24px;
    background: rgba(15, 23, 42, 0.6);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 24px;
    padding: 28px 32px;
    position: relative;
    z-index: 2;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.4);
  }}
  .flow-node.active {{
    background: rgba(14, 25, 45, 0.75);
    border-color: rgba(56, 189, 248, 0.35);
    box-shadow: 0 10px 40px rgba(0, 0, 0, 0.5), 0 0 20px rgba(14, 165, 233, 0.15);
  }}
  .node-index {{
    width: 54px;
    height: 54px;
    border-radius: 16px;
    background: linear-gradient(135deg, rgba(14, 165, 233, 0.25) 0%, rgba(16, 185, 129, 0.25) 100%);
    border: 1px solid rgba(56, 189, 248, 0.4);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 22px;
    font-weight: 900;
    color: #ffffff;
    flex-shrink: 0;
    font-variant-numeric: tabular-nums;
  }}
  .node-body {{
    flex-grow: 1;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }}
  .node-header {{
    display: flex;
    justify-content: space-between;
    align-items: center;
  }}
  .node-title {{
    font-size: 28px;
    font-weight: 800;
    color: #f8fafc;
  }}
  .node-telemetry-badge {{
    font-size: 17px;
    font-weight: 800;
    color: var(--emerald-bright);
    background: rgba(16, 185, 129, 0.15);
    border: 1px solid rgba(52, 211, 153, 0.3);
    padding: 4px 14px;
    border-radius: 8px;
    font-variant-numeric: tabular-nums;
  }}
  .node-desc {{
    font-size: 22px;
    line-height: 1.45;
    color: #cbd5e1;
  }}
  .node-meta {{
    display: flex;
    align-items: center;
    gap: 16px;
    font-size: 19px;
    color: #64748b;
    margin-top: 4px;
  }}
  .node-meta strong {{
    color: var(--sky-bright);
  }}
  .connector-wrapper {{
    height: 48px;
    display: flex;
    align-items: center;
    padding-left: 56px;
    position: relative;
    z-index: 1;
  }}
  .connector-line {{
    width: 3px;
    height: 100%;
    background: linear-gradient(180deg, var(--sky-bright) 0%, var(--emerald-bright) 100%);
    box-shadow: 0 0 10px rgba(56, 189, 248, 0.6);
    position: relative;
  }}
  .connector-arrow {{
    position: absolute;
    bottom: -6px;
    left: -5px;
    width: 0;
    height: 0;
    border-left: 6px solid transparent;
    border-right: 6px solid transparent;
    border-top: 8px solid var(--emerald-bright);
    filter: drop-shadow(0 0 6px var(--emerald-bright));
  }}
  .connector-tag {{
    margin-left: 24px;
    font-size: 17px;
    font-weight: 700;
    color: #64748b;
    letter-spacing: 1px;
    text-transform: uppercase;
  }}
  .pipeline-footer {{
    margin-top: 36px;
    border-top: 1px solid rgba(255, 255, 255, 0.08);
    padding-top: 24px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 19px;
    color: #64748b;
  }}
  .footer-live-status {{
    display: flex;
    align-items: center;
    gap: 8px;
    color: var(--emerald-bright);
    font-weight: 700;
  }}
</style>
</head>
<body>
  <div class="broadcast-stage">
    <div class="broadcast-header">
      <div class="brand-pill">
        <div class="pulse-node"></div>
        <span class="brand-text">2moroBrief Architecture</span>
      </div>
      <div class="header-badge">Live Telemetry</div>
    </div>
    <div id="target-card">
      <div class="tag-label"><span>{category}</span></div>
      <h1 class="headline">{title}</h1>
      <p class="subhead">{subhead}</p>
      <div class="flow-container">
        {rendered_nodes}
      </div>
      <div class="pipeline-footer">
        <div class="footer-live-status"><span>✔ {footer_tag}</span></div>
        <span>{source_info}</span>
      </div>
    </div>
  </div>
</body>
</html>"""


def build_stat_callout_html(
    category: str = "Verified Benchmark Metric",
    stat_display: str = "80.1%",
    delta_text: str = "▲ +34.7% GAIN OVER PREDECESSOR",
    headline: str = "Full-Duplex Interactivity Benchmark",
    paragraph: str = "Measures instantaneous conversational turn-taking and natural speech interruption tolerance across multi-turn human evaluation dialogues.",
    baseline_items: list[BaselineItem] | None = None,
    source_claim: str = "OpenAI Technical Evaluations • Sept 10, 2026",
) -> str:
    if baseline_items is None:
        baseline_items = [
            {"label": "GPT-Live-1", "val": "80.1%"},
            {"label": "GPT-Realtime-2.1", "val": "45.4%"},
        ]

    items_html = "".join([
        f"""<div class="baseline-item">
          <span class="item-label">{item['label']}</span>
          <span class="item-val">{item['val']}</span>
        </div>""" for item in baseline_items
    ])

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  :root {{
    --bg-base: #06080e;
    --emerald-base: #10b981;
    --emerald-bright: #34d399;
    --sky-base: #0ea5e9;
    --sky-bright: #38bdf8;
    --card-surface: linear-gradient(180deg, rgba(17, 24, 39, 0.85) 0%, rgba(10, 15, 26, 0.92) 100%);
  }}
  body {{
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
  }}
  .broadcast-stage {{
    width: 1080px;
    height: 1920px;
    padding-top: 140px;
    display: flex;
    flex-direction: column;
    align-items: center;
  }}
  .broadcast-header {{
    width: 1000px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 24px;
  }}
  .brand-pill {{
    display: flex;
    align-items: center;
    gap: 12px;
    background: rgba(14, 20, 34, 0.65);
    border: 1px solid rgba(255, 255, 255, 0.14);
    padding: 10px 24px;
    border-radius: 999px;
    backdrop-filter: blur(12px);
  }}
  .pulse-node {{
    width: 12px;
    height: 12px;
    background: var(--emerald-bright);
    border-radius: 50%;
    box-shadow: 0 0 12px var(--emerald-bright);
  }}
  .brand-text {{
    font-size: 20px;
    font-weight: 800;
    letter-spacing: 2.5px;
    color: #f1f5f9;
    text-transform: uppercase;
  }}
  .header-badge {{
    font-size: 18px;
    font-weight: 700;
    letter-spacing: 1.5px;
    color: var(--sky-bright);
    background: rgba(14, 165, 233, 0.15);
    border: 1px solid rgba(56, 189, 248, 0.35);
    padding: 8px 22px;
    border-radius: 999px;
    text-transform: uppercase;
  }}
  #target-card {{
    width: 1000px;
    background: var(--card-surface);
    border-radius: 36px;
    padding: 64px 60px;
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
  }}
  #target-card::before {{
    content: "";
    position: absolute;
    top: 0;
    left: 80px;
    right: 80px;
    height: 2px;
    background: linear-gradient(90deg, transparent, var(--emerald-bright), var(--sky-bright), transparent);
    opacity: 0.85;
  }}
  .metric-category {{
    font-size: 20px;
    font-weight: 800;
    letter-spacing: 2px;
    color: var(--emerald-bright);
    text-transform: uppercase;
    margin-bottom: 20px;
  }}
  .hero-stat-display {{
    font-size: 156px;
    font-weight: 900;
    line-height: 1;
    font-variant-numeric: tabular-nums;
    letter-spacing: -3px;
    background: linear-gradient(180deg, #ffffff 40%, var(--emerald-bright) 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    filter: drop-shadow(0 0 36px rgba(16, 185, 129, 0.45));
    margin-bottom: 16px;
  }}
  .delta-callout-pill {{
    display: inline-flex;
    align-items: center;
    gap: 10px;
    background: rgba(16, 185, 129, 0.16);
    border: 1px solid rgba(52, 211, 153, 0.45);
    color: var(--emerald-bright);
    font-size: 22px;
    font-weight: 800;
    padding: 10px 24px;
    border-radius: 999px;
    letter-spacing: 1px;
    margin-bottom: 32px;
    box-shadow: 0 0 20px rgba(16, 185, 129, 0.25);
  }}
  .metric-definition {{
    width: 100%;
    background: rgba(15, 23, 42, 0.55);
    border: 1px solid rgba(255, 255, 255, 0.09);
    border-radius: 24px;
    padding: 32px 36px;
    margin-bottom: 36px;
    text-align: left;
  }}
  .metric-headline {{
    font-size: 34px;
    font-weight: 800;
    color: #ffffff;
    margin-bottom: 12px;
    letter-spacing: -0.3px;
  }}
  .metric-paragraph {{
    font-size: 24px;
    line-height: 1.5;
    color: #cbd5e1;
  }}
  .baseline-comparison {{
    width: 100%;
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 20px;
  }}
  .baseline-item {{
    background: rgba(15, 23, 42, 0.4);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 18px;
    padding: 20px 24px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    text-align: left;
  }}
  .item-label {{
    font-size: 20px;
    color: #94a3b8;
    font-weight: 600;
  }}
  .item-val {{
    font-size: 26px;
    font-weight: 800;
    color: #ffffff;
    font-variant-numeric: tabular-nums;
  }}
  .footer-provenance {{
    width: 100%;
    margin-top: 32px;
    border-top: 1px solid rgba(255, 255, 255, 0.08);
    padding-top: 24px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 19px;
    color: #64748b;
  }}
  .verified-stamp {{
    display: flex;
    align-items: center;
    gap: 8px;
    color: var(--emerald-bright);
    font-weight: 700;
  }}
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
    <div id="target-card">
      <div class="metric-category">{category}</div>
      <div class="hero-stat-display">{stat_display}</div>
      <div class="delta-callout-pill">
        <span>▲</span>
        <span>{delta_text}</span>
      </div>
      <div class="metric-definition">
        <div class="metric-headline">{headline}</div>
        <p class="metric-paragraph">{paragraph}</p>
      </div>
      <div class="baseline-comparison">
        {items_html}
      </div>
      <div class="footer-provenance">
        <div class="verified-stamp"><span>✔ Verified Primary Source Telemetry</span></div>
        <span>{source_claim}</span>
      </div>
    </div>
  </div>
</body>
</html>"""


def build_quote_card_html(
    quote_text: str,
    highlight_phrase: str = "",
    author_name: str = "Elon Musk",
    author_title: str = "Founder & Chief Executive, xAI",
    author_initials: str = "EM",
    verification_label: str = "✔ Direct Statement",
    source_context: str = "Official Statement on X • Sept 2, 2024 / Colossus 200k Scaling",
) -> str:
    body_text = quote_text
    if highlight_phrase and highlight_phrase in quote_text:
        body_text = body_text.replace(
            highlight_phrase,
            f"<mark>{highlight_phrase}</mark>"
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  :root {{
    --bg-base: #06080e;
    --sky-base: #0ea5e9;
    --sky-bright: #38bdf8;
    --emerald-base: #10b981;
    --emerald-bright: #34d399;
    --card-surface: linear-gradient(180deg, rgba(17, 24, 39, 0.85) 0%, rgba(10, 15, 26, 0.94) 100%);
  }}
  body {{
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
  }}
  .broadcast-stage {{
    width: 1080px;
    height: 1920px;
    padding-top: 140px;
    display: flex;
    flex-direction: column;
    align-items: center;
  }}
  .broadcast-header {{
    width: 1000px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 24px;
  }}
  .brand-pill {{
    display: flex;
    align-items: center;
    gap: 12px;
    background: rgba(14, 20, 34, 0.65);
    border: 1px solid rgba(255, 255, 255, 0.14);
    padding: 10px 24px;
    border-radius: 999px;
    backdrop-filter: blur(12px);
  }}
  .pulse-node {{
    width: 12px;
    height: 12px;
    background: var(--sky-bright);
    border-radius: 50%;
    box-shadow: 0 0 12px var(--sky-bright);
  }}
  .brand-text {{
    font-size: 20px;
    font-weight: 800;
    letter-spacing: 2.5px;
    color: #f1f5f9;
    text-transform: uppercase;
  }}
  .header-badge {{
    font-size: 18px;
    font-weight: 700;
    letter-spacing: 1.5px;
    color: var(--sky-bright);
    background: rgba(14, 165, 233, 0.15);
    border: 1px solid rgba(56, 189, 248, 0.35);
    padding: 8px 22px;
    border-radius: 999px;
    text-transform: uppercase;
  }}
  #target-card {{
    width: 1000px;
    background: var(--card-surface);
    border-radius: 36px;
    padding: 56px 64px;
    position: relative;
    backdrop-filter: blur(28px);
    box-shadow: 
      0 0 0 1px rgba(255, 255, 255, 0.1),
      0 30px 80px rgba(0, 0, 0, 0.7),
      0 0 60px -10px rgba(14, 165, 233, 0.18),
      inset 0 1px 0 rgba(255, 255, 255, 0.2);
    border: 1px solid rgba(255, 255, 255, 0.12);
  }}
  #target-card::before {{
    content: "";
    position: absolute;
    top: 0;
    left: 80px;
    right: 80px;
    height: 2px;
    background: linear-gradient(90deg, transparent, var(--sky-bright), var(--emerald-bright), transparent);
    opacity: 0.85;
  }}
  .quote-glyph {{
    font-family: Georgia, "Times New Roman", serif;
    font-size: 140px;
    line-height: 0.8;
    color: var(--sky-bright);
    opacity: 0.85;
    margin-bottom: 8px;
    filter: drop-shadow(0 0 20px rgba(14, 165, 233, 0.4));
    user-select: none;
  }}
  .quote-text {{
    font-size: 46px;
    font-weight: 700;
    line-height: 1.32;
    color: #ffffff;
    margin-bottom: 48px;
    letter-spacing: -0.5px;
  }}
  .quote-text mark {{
    background: transparent;
    color: var(--sky-bright);
    text-shadow: 0 0 24px rgba(56, 189, 248, 0.45);
  }}
  .author-card {{
    display: flex;
    align-items: center;
    gap: 24px;
    background: rgba(15, 23, 42, 0.55);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 24px;
    padding: 24px 32px;
  }}
  .author-avatar-ring {{
    width: 72px;
    height: 72px;
    border-radius: 50%;
    background: linear-gradient(135deg, var(--sky-bright) 0%, var(--emerald-bright) 100%);
    padding: 3px;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    box-shadow: 0 0 16px rgba(14, 165, 233, 0.4);
  }}
  .author-avatar-inner {{
    width: 100%;
    height: 100%;
    background: #0b0f19;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 26px;
    font-weight: 900;
    color: #ffffff;
    letter-spacing: 1px;
  }}
  .author-details {{
    display: flex;
    flex-direction: column;
    gap: 6px;
    flex-grow: 1;
  }}
  .author-name-row {{
    display: flex;
    align-items: center;
    gap: 12px;
  }}
  .author-name {{
    font-size: 32px;
    font-weight: 800;
    color: #ffffff;
    letter-spacing: -0.3px;
  }}
  .verified-badge {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: rgba(16, 185, 129, 0.15);
    border: 1px solid rgba(52, 211, 153, 0.35);
    color: var(--emerald-bright);
    font-size: 16px;
    font-weight: 800;
    padding: 3px 10px;
    border-radius: 6px;
    letter-spacing: 0.5px;
    text-transform: uppercase;
  }}
  .author-title {{
    font-size: 22px;
    color: #94a3b8;
    font-weight: 500;
  }}
  .quote-footer {{
    margin-top: 32px;
    border-top: 1px solid rgba(255, 255, 255, 0.08);
    padding-top: 24px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 19px;
    color: #64748b;
  }}
  .provenance-status {{
    display: flex;
    align-items: center;
    gap: 8px;
    color: var(--emerald-bright);
    font-weight: 700;
  }}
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
    <div id="target-card">
      <div class="quote-glyph">&ldquo;</div>
      <div class="quote-text">
        {body_text}
      </div>
      <div class="author-card">
        <div class="author-avatar-ring">
          <div class="author-avatar-inner">{author_initials}</div>
        </div>
        <div class="author-details">
          <div class="author-name-row">
            <span class="author-name">{author_name}</span>
            <span class="verified-badge">{verification_label}</span>
          </div>
          <div class="author-title">{author_title}</div>
        </div>
      </div>
      <div class="quote-footer">
        <div class="provenance-status"><span>✔ Exact Verbatim Grounding</span></div>
        <span>{source_context}</span>
      </div>
    </div>
  </div>
</body>
</html>"""
