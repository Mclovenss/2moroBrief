import json
import subprocess
import sys
from pathlib import Path

# Paths
PROJECT = Path(__file__).resolve().parent
RUN_DIR = PROJECT / "runs" / "openai_slowing_ai"
RUN_DIR.mkdir(parents=True, exist_ok=True)

SCRIPT_TEXT = (
    "OpenAI is making headlines today after Sam Altman reportedly told employees the company is open to slowing down its development of cutting-edge AI models.\n\n"
    "According to reporting from Bloomberg, Altman addressed staff in an internal meeting, acknowledging that the breakneck pace of frontier AI may need to be tapped if safety risks or alignment challenges require it.\n\n"
    "That's a striking statement from the company leading the generative AI boom. But it comes with a major catch: rivals like Anthropic, Google, and open-source labs aren't slowing down either.\n\n"
    "With billions on the line and the race at full throttle, the question isn't whether OpenAI is willing to pause. It's whether the market will let them."
)

(RUN_DIR / "script.txt").write_text(SCRIPT_TEXT, encoding="utf-8")
print("[1/5] Script written.")

from visual_producer import (
    run_locator_captures,
    build_contact_sheet,
    build_bloomberg_scoop_html,
    build_reuters_report_html,
    build_market_race_html,
    build_openai_portal_html,
)

# Targets for broadcast editorial asset capture
targets = [
    {
        "id": "bloomberg_scoop",
        "html": build_bloomberg_scoop_html(
            headline="OpenAI Considers Slowing Advanced AI Development, Altman Tells Staff",
            subhead="CEO tells all-hands meeting company is open to tapping brakes if safety or alignment challenges require it",
            byline="Rachel Metz & Shirin Ghaffary",
            date="September 11, 2026",
            category="BLOOMBERG SCOOP",
        ),
        "selector": "#headline-target",
        "target_text": "OpenAI Considers Slowing Advanced AI Development",
        "wait_s": 0.5,
    },
    {
        "id": "openai_portal",
        "html": build_openai_portal_html(),
        "selector": "#portal-target",
        "target_text": "GPT-6 Astra & Frontier Intelligence",
        "wait_s": 0.5,
    },
    {
        "id": "reuters_memo_report",
        "html": build_reuters_report_html(
            headline="Internal All-Hands: Safety May Require Pacing Pause",
            body_paragraphs=[
                "According to internal meeting minutes, Sam Altman addressed OpenAI staff regarding the future pace of frontier model deployment.",
                "Altman acknowledged that the breakneck pace of frontier AI may need to be tapped if safety risks or alignment challenges require it.",
                "The remarks come as competitors accelerate their own frontier training clusters.",
            ],
            highlight_text="the breakneck pace of frontier AI may need to be tapped if safety risks or alignment challenges require it.",
            source_tag="REUTERS / BLOOMBERG EXCLUSIVE",
        ),
        "selector": "#report-target",
        "target_text": "Internal All-Hands: Safety May Require Pacing Pause",
        "wait_s": 0.5,
    },
    {
        "id": "market_race",
        "html": build_market_race_html(
            title="Frontier AI Pace & Momentum",
            subtitle="Competitors Aren't Slowing Down",
        ),
        "selector": "#market-target",
        "target_text": "Frontier AI Pace & Momentum",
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

# Compute sentence durations
chunks = metrics["chunks"]
# Align 5 shot durations to match total_dur exactly
dur1 = chunks[0]["audio_seconds"] + 0.45
dur2 = chunks[1]["audio_seconds"] + 0.45
c3_dur = chunks[2]["audio_seconds"] + 0.45
dur3 = round(c3_dur * 0.45, 2)
dur4 = round(c3_dur - dur3, 2)
dur5 = round(total_dur - (dur1 + dur2 + dur3 + dur4), 2)

shot_durations = [dur1, dur2, dur3, dur4, dur5]
diff = round(total_dur - sum(shot_durations), 3)
shot_durations[-1] += diff
print("  Shot durations:", shot_durations, "Sum:", sum(shot_durations))

# Fallback bboxes if locator didn't find exact text
def get_bbox(cid: str, fallback: list[float]) -> list[float]:
    cap = cap_map.get(cid)
    if cap and cap.found and cap.bbox:
        return [round(x, 1) for x in cap.bbox]
    return fallback

shots = [
    {
        "capture_id": "bloomberg_scoop",
        "bbox": get_bbox("bloomberg_scoop", [70, 200, 940, 500]),
        "duration": shot_durations[0],
        "label": "Bloomberg scoop: OpenAI open to slowing frontier AI (split intro)",
        "type": "split",
        "splitBottomCaptureId": "openai_portal",
        "splitBottomBbox": get_bbox("openai_portal", [60, 180, 960, 600]),
        "splitTopLabel": "BLOOMBERG",
        "splitBottomLabel": "OPENAI",
    },
    {
        "capture_id": "reuters_memo_report",
        "bbox": get_bbox("reuters_memo_report", [70, 180, 940, 640]),
        "duration": shot_durations[1],
        "label": "Altman tells all-hands meeting development may slow for safety (evidence)",
        "type": "evidence",
        "sourceLabel": "REUTERS / BLOOMBERG",
    },
    {
        "capture_id": "openai_portal",
        "bbox": get_bbox("openai_portal", [60, 180, 960, 600]),
        "duration": shot_durations[2],
        "label": "Altman internal quote on slowing development (quote)",
        "type": "quote",
        "quoteText": "We are open to slowing down our development if that is what safety requires.",
        "quoteAttribution": "Sam Altman, OpenAI Staff Meeting (via Bloomberg)",
    },
    {
        "capture_id": "market_race",
        "bbox": get_bbox("market_race", [60, 200, 960, 680]),
        "duration": shot_durations[3],
        "label": "The market dilemma: competitors are not slowing down (evidence)",
        "type": "evidence",
        "sourceLabel": "MARKET DYNAMICS",
    },
    {
        "capture_id": "bloomberg_scoop",
        "bbox": get_bbox("bloomberg_scoop", [70, 200, 940, 500]),
        "duration": shot_durations[4],
        "label": "Opening hook callback: will the market let them pause? (bookend)",
        "type": "full_bleed",
    },
]

brief = {
    "script": SCRIPT_TEXT,
    "captures": [
        {"id": "bloomberg_scoop", "url": "local:editorial_card"},
        {"id": "openai_portal", "url": "local:editorial_card"},
        {"id": "reuters_memo_report", "url": "local:editorial_card"},
        {"id": "market_race", "url": "local:editorial_card"},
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
