from rembg import remove
from PIL import Image
from pathlib import Path

run_cutouts = Path("runs/claude-hacks-openai-codebase-20260918/cutouts")
run_cutouts.mkdir(parents=True, exist_ok=True)

jobs = [
    (r"C:\Users\comin\.gemini\antigravity\brain\25632da7-0824-4911-b747-a3f1ebb32684\sam_altman_bust_1789763891230.jpg", run_cutouts / "sam_altman.png"),
    (r"C:\Users\comin\.gemini\antigravity\brain\25632da7-0824-4911-b747-a3f1ebb32684\claude_lockpick_1789763902615.jpg", run_cutouts / "claude_lockpick.png"),
    (r"C:\Users\comin\.gemini\antigravity\brain\25632da7-0824-4911-b747-a3f1ebb32684\bounty_payout_1789763912731.jpg", run_cutouts / "bounty_payout.png"),
    (r"C:\Users\comin\.gemini\antigravity\brain\25632da7-0824-4911-b747-a3f1ebb32684\mustafa_suleyman_bust_1789763927544.jpg", run_cutouts / "mustafa_suleyman.png"),
]

for src, dst in jobs:
    print(f"Processing {dst.name}...")
    inp = Image.open(src)
    out = remove(inp)
    out.save(dst)
    img = Image.open(dst)
    alpha = img.getchannel('A')
    hist = alpha.histogram()
    pixels = img.width * img.height
    print(f"Done {dst.name}: size={img.size}, trans={hist[0]/pixels:.3f}, solid={sum(hist[128:])/pixels:.3f}")
