# 2moroBrief Pristine Broadcast Design System Specification
**Version**: 2.0.0 (Frontier Broadcast Standard)  
**Target Format**: 1080x1920 Vertical Broadcast Video (9:16 Aspect Ratio)  
**Scope**: All automated editorial cards, visual producer captures, and Remotion slide components.

---

## 1. Core Visual Architecture & Diagnosis

### The Flaws of the Legacy Design
1. **Dead Black Voids**: Backgrounds used flat `#000000` or `#0a0a0a`, making graphic elements feel like isolated floating boxes in a pitch-black abyss.
2. **Small Dull Footprints**: Cards occupied only 70–80% of canvas width with tiny padding, leaving excessive negative space that weakened mobile viewing retention.
3. **Walls of Text vs. Telemetry**: Information was displayed as raw text blocks within primitive 1px borders rather than rich broadcast-grade data visualizations (comparative meters, glowing flow nodes, metric deltas).
4. **Caption Collision**: Subtitle captions rendered at `bottom: 260px` collided directly with card bottoms, while entering the YouTube Shorts / TikTok UI dead zone (bottom 380px).

### The Pristine Philosophy
Every 2moroBrief graphic must look like high-budget network broadcast telemetry (Bloomberg Technology meets Apple Keynote meets cyberpunk HUD). Cards must feel expansive, deep, luminescent, and physically grounded in a multi-layered ambient space.

---

## 2. Canvas Geometry & Safe Zone Blueprint (1080x1920)

```
+-------------------------------------------------------------------+ Y = 0px
| [HEADER SAFE ZONE: 0 - 180px]                                      |
| Status bar, back button, platform search, audio reel title        |
+-------------------------------------------------------------------+ Y = 180px
|                                                                   |
|   +-----------------------------------------------------------+   |
|   | 2moroBrief Active Broadcast Card Envelope                 |   |
|   | Width: 1000px (92.6% Canvas Width)                        |   |
|   | X: 40px left / 40px right (Centered)                      |   |
|   | Max Height: 1260px (Y = 200px to Y = 1460px)              |   |
|   | Multi-stop glassmorphism border + top accent glow        |   |
|   +-----------------------------------------------------------+   |
|                                                                   |
+-------------------------------------------------------------------+ Y = 1460px
|   [40px Clear Buffer Zone]                                        |
+-------------------------------------------------------------------+ Y = 1500px
|   [DEDICATED SUBTITLE CAPTION CHANNEL: Y = 1500px - 1620px]       |
|   Zero collision with card boundary                               |
+-------------------------------------------------------------------+ Y = 1620px
| [SHORTS / REELS / TIKTOK UI SAFE ZONE: Y = 1540px - 1920px]       |
| Channel avatar, subscribe button, video title, like/share icons  |
+-------------------------------------------------------------------+ Y = 1920px
```

### Exact Safe Zone Rules
* **Header Zone (`0px - 180px`)**: No critical text, headlines, or cards may enter this zone. Dedicated solely to the subtle top broadcast bar (`2moroBrief Telemetry` pill).
* **Card Envelope (`X: 40px - 1040px`, `Y: 200px - 1460px`)**:
  - Width: `1000px` (exactly 92.6% of canvas width).
  - Maximum Bottom Limit: `Y = 1460px`.
* **Subtitle Channel (`Y = 1500px - 1620px`)**:
  - Subtitles have a dedicated 120px band completely detached from cards.
* **Platform Bottom Safe Zone (`Y = 1540px - 1920px`)**:
  - The bottom 380px accommodates mobile app overlays without obstructing slide content.

---

## 3. Design Tokens & Visual Language

### 3.1 Color Palette & Accents

| Token Name | Hex Code | Dark Glow / Scrim | Usage |
| :--- | :--- | :--- | :--- |
| **Obsidian Base** | `#06080e` | `N/A` | Foundational background base tone |
| **Slate Surface** | `#0a0e17` | `rgba(10, 14, 23, 0.90)` | Secondary card layer & panel backgrounds |
| **Cyber Emerald** | `#10b981` / `#34d399` | `rgba(16, 185, 129, 0.22)` | Primary positive, verification stamps, gains, frontier leads |
| **Electric Sky** | `#0ea5e9` / `#38bdf8` | `rgba(14, 165, 233, 0.22)` | Architecture pipelines, technical telemetry, hardware badges |
| **Laser Violet** | `#8b5cf6` / `#a855f7` | `rgba(139, 92, 246, 0.20)` | Deep research, reasoning models, frontier evaluations |
| **Solar Amber** | `#f59e0b` / `#fbbf24` | `rgba(245, 158, 11, 0.22)` | Market dynamics, latency warnings, high-impact highlights |
| **Crimson Alert** | `#ef4444` / `#f87171` | `rgba(239, 68, 68, 0.20)` | Disruption, legacy obsolescence, compute bottlenecks |

### 3.2 Multi-Layer Ambient Background Architecture
Dead black is eliminated through a 4-tier CSS background composition:

```css
body {
  background-color: #06080e;
  background-image: 
    /* Tier 1: Electric Sky Aurora Glow (Top-Right) */
    radial-gradient(circle at 85% 15%, rgba(14, 165, 233, 0.18) 0%, transparent 45%),
    /* Tier 2: Cyber Emerald / Violet Aurora Glow (Bottom-Left) */
    radial-gradient(circle at 15% 85%, rgba(16, 185, 129, 0.14) 0%, transparent 45%),
    /* Tier 3: Deep Slate Vignette Cone */
    radial-gradient(ellipse at 50% 0%, #0e172a 0%, transparent 70%),
    /* Tier 4: Technical Micro-Dot Grid Matrix */
    radial-gradient(rgba(255, 255, 255, 0.08) 1.5px, transparent 1.5px);
  background-size: 100% 100%, 100% 100%, 100% 100%, 36px 36px;
}
```

### 3.3 Glassmorphism & Card Construction
* **Backdrop Blur**: `backdrop-filter: blur(28px) saturate(180%);`
* **Surface Fill**: `background: linear-gradient(180deg, rgba(17, 24, 39, 0.78) 0%, rgba(10, 15, 26, 0.88) 100%);`
* **Multi-Layer Drop Shadow**:
  ```css
  box-shadow: 
    0 0 0 1px rgba(255, 255, 255, 0.10),
    0 30px 80px rgba(0, 0, 0, 0.70),
    0 0 60px -10px rgba(14, 165, 233, 0.16),
    inset 0 1px 0 rgba(255, 255, 255, 0.20);
  ```
* **Top Luminescent Accent Line**:
  ```css
  #target-card::before {
    content: "";
    position: absolute;
    top: 0;
    left: 80px;
    right: 80px;
    height: 2px;
    background: linear-gradient(90deg, transparent, #38bdf8, #34d399, transparent);
    opacity: 0.85;
  }
  ```

### 3.4 Typography & Numbers
* **Numeric Standard**: `font-variant-numeric: tabular-nums;` is mandatory on all percentages, latencies, dollar figures, and GPU counts. Prevents character jitter during animated counts.
* **Font Hierarchy**:
  - Headings: 48–52px, `font-weight: 800`, letter spacing `-0.5px`.
  - Subheads: 24–26px, `font-weight: 400`, line height `1.45`, Slate 400 (`#94a3b8`).
  - Giant Tabular Figures: 140–160px, `font-weight: 900`, linear gradient text clip.
  - Micro Badges: 16–18px, `font-weight: 700`, uppercase, letter spacing `1px`.

---

## 4. Telemetry & Data Viz Components

### 4.1 Comparative Benchmark Meter
Used for model comparisons, benchmark scores, speedup ratios:
* **Target Model (Hero Bar)**: Full height (52px), glowing cyan-to-emerald gradient (`linear-gradient(90deg, #0284c7 0%, #0ea5e9 40%, #10b981 100%)`), end-cap light pulse, embedded delta pill badge (`▲ +34.7% GAIN`).
* **Baseline Model (Comparison Bar)**: 40px height, dark slate gradient (`linear-gradient(90deg, #334155 0%, #475569 100%)`).
* **Scale Legends**: Crisp percentage tick indicators (0%, 25%, 50%, 75%, 100%).
* **Micro-Telemetry Grid**: 3-box lower dashboard showing secondary figures (latency, tool accuracy, pricing).

### 4.2 Architecture / Pipeline Flow Nodes
Used for systems, hardware cluster topology, inference routing:
* **3-Stage Sequential Nodes**:
  - Stage 01: Ingestion / Protocol input.
  - Stage 02: Processing Core / Active Neural Transformer (featured with cyan highlight glow).
  - Stage 03: Output / Dispatch tier.
* **Luminescent Pulse Connectors**:
  - Vertical glowing SVG lines with neon directional chevrons.
  - Micro-labels detailing protocol transmission (`Direct Latent Projection`, `Low-Jitter WebSocket Bus`).

### 4.3 Stat Callout Slides
Used for high-impact statistical claims:
* **Massive Numeric Glyph**: 156px figure featuring vertical text gradient (`#ffffff` down to `#34d399`) with drop-shadow neon bloom.
* **Delta Pill**: Integrated comparison badge with arrow glyph.
* **Context Definition Panel**: Glass container explaining methodology or sample size.
* **Dual-Metric Baseline**: 2-column comparison table beneath the explanation.

### 4.4 Executive Quote Slides
Used for verified primary source quotes (Elon Musk, Sam Altman, Dario Amodei):
* **Giant Stylized Serif Glyph**: 140px `&ldquo;` in Electric Sky with glowing shadow.
* **High-Contrast Body**: 46px headline typography with highlighted glowing `<mark>` phrase.
* **Author Card**: Luminous ring avatar with initials, verified statement badge, and title.
* **Provenance Footer**: Exact citation, publisher, and timestamp.

---

## 5. Python Template Library Integration

All components are fully implemented and available in `reference/templates/pristine_cards.py`:

```python
from reference.templates.pristine_cards import (
    build_comparative_benchmark_html,
    build_pipeline_flow_html,
    build_stat_callout_html,
    build_quote_card_html,
)

# Example: Generate benchmark HTML for visual producer
html_content = build_comparative_benchmark_html(
    title="Full-Duplex Interactivity Benchmark",
    hero_model="GPT-Live-1",
    hero_val=80.1,
    baseline_model="GPT-Realtime-2.1",
    baseline_val=45.4,
    source_pub="OpenAI Technical Evaluations",
    source_date="Sept 10, 2026"
)
```

Standalone test templates are also available for Playwright locators:
* `reference/templates/comparative_benchmark.html`
* `reference/templates/pipeline_flow.html`
* `reference/templates/stat_callout.html`
* `reference/templates/quote_card.html`
