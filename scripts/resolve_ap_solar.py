import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        
        url = 'https://news.google.com/rss/articles/CBMiowFBVV95cUxQOFFDbnhhV2xuYndOcy1LVVd5Z2kyR1dLT05ZVXhyaFB1R2J5VTdSOHctTUo4cDhlbExQZFpSaW5CTVplVkRxVWRFVlJHaDIzNWt1U1NfSzczX0loYUx5VmdnM0FDUWl2am96S0FwU0lYVURpekdtdFM2SElzcnBwOWdXaExqeW9kVXY4ZmVyM3VfNVVsbnUzX1lPQVpYMHFEV2pF?oc=5'
        try:
            await page.goto(url, wait_until='domcontentloaded', timeout=15000)
            await page.wait_for_timeout(3000)
            print(f"AP: {page.url}")
        except Exception as e:
            print(f"failed: {e}")
            
        await browser.close()

asyncio.run(main())
