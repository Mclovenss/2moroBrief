import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding='utf-8')
from playwright.sync_api import sync_playwright
from visual_producer import CANVAS_W, CANVAS_H, _dismiss_overlays

run_dir = Path('runs/2026-09-18-clean-desalination')
run_dir.mkdir(parents=True, exist_ok=True)

targets = [
    {
        'id': 'nature_paper',
        'url': 'https://www.nature.com/articles/s41560-026-02130-6',
        'selector': 'h1'
    },
    {
        'id': 'nature_listing',
        'url': 'https://www.nature.com/nenergy/research-articles',
        'selector': 'h1'
    },
    {
        'id': 'canary_clean_power',
        'url': 'https://www.canarymedia.com/articles/offshore-wind/revolution-installs-last-turbine-despite-trump',
        'selector': 'h1'
    },
    {
        'id': 'energy_gov_news',
        'url': 'https://www.energy.gov/newsroom',
        'selector': 'h1'
    },
    {
        'id': 'unep_ocean',
        'url': 'https://www.unep.org/news-and-stories',
        'selector': 'h1'
    }
]

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    for t in targets:
        page = browser.new_page(viewport={'width': CANVAS_W, 'height': CANVAS_H})
        try:
            page.goto(t['url'], wait_until='domcontentloaded', timeout=25000)
            _dismiss_overlays(page)
            page.wait_for_timeout(1000)
            locator = page.locator(t['selector']).first
            locator.scroll_into_view_if_needed(timeout=5000)
            box = locator.bounding_box()
            png_path = run_dir / f"{t['id']}.png"
            page.screenshot(path=str(png_path))
            print(f"Captured {t['id']}: bbox={box}")
        except Exception as e:
            print(f"Failed {t['id']}: {e}")
        finally:
            page.close()
    browser.close()
print("Capture script completed.")
