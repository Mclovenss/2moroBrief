from rembg import remove
from PIL import Image
from pathlib import Path

run_cutouts = Path("runs/solar-for-all-ruling-20260918/cutouts")
run_cutouts.mkdir(parents=True, exist_ok=True)

jobs = [
    (r"C:\Users\comin\.gemini\antigravity\brain\25632da7-0824-4911-b747-a3f1ebb32684\gavel_justice_1789773688998.jpg", run_cutouts / "gavel_justice.png"),
    (r"C:\Users\comin\.gemini\antigravity\brain\25632da7-0824-4911-b747-a3f1ebb32684\rooftop_solar_1789773718197.jpg", run_cutouts / "rooftop_solar.png"),
    (r"C:\Users\comin\.gemini\antigravity\brain\25632da7-0824-4911-b747-a3f1ebb32684\utility_savings_1789773735171.jpg", run_cutouts / "utility_savings.png"),
    (r"C:\Users\comin\.gemini\antigravity\brain\25632da7-0824-4911-b747-a3f1ebb32684\clean_grid_beacon_1789773750635.jpg", run_cutouts / "clean_grid_beacon.png"),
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
