import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        
        links = [
            ('WTOP', 'https://news.google.com/rss/articles/CBMiyAFBVV95cUxOSm5wdHhxWVlFOV9ZT0xmTUlUZERVZXdIemxxN3B4WmxMc3BFOGNvZlg0WUZvdWN5cVdMRV9UaXVLSXA1dFRLTFF2SElNbDF4Y0JqLUVhU3ZBOWtKdGpGQmt5SXAxNVFycWpQbVI2dWJVbVloY1ZwUDdJdklhZXM3ODYzRExYYmFWQVkzQmNZcW9zeGtMMlVlN1QtYkpCbndSM3NQQlFLOVF1NjJtVTFzYmpNMXlZc2xsWkd0U21yU281MUFHZ3BIOQ?oc=5'),
            ('CanaryMedia', 'https://news.google.com/rss/articles/CBMiqwFBVV95cUxPZHJZY0xCd1FYc0hZRzBiaVdIZ0U3NmU0QUZjZmJxeV84cmVHZmp5aFpzUDZka3pzTW9TNDBSbHVkdVNCcVMzWXJIcG1lOHhlNGNKbktvaV8zcTBNbGpoNmZjTjhqdFhQaFAzWEFLa0RkVV9iMXd1azViTUFrWE4tTktYdkNqTVVWY1NJeXhQUXU2VHE1aEpSTDR2c0NRMnpKQjdWcTYyUHBsRDA?oc=5')
        ]
        
        for name, url in links:
            try:
                await page.goto(url, wait_until='domcontentloaded', timeout=15000)
                await page.wait_for_timeout(3000)
                print(f"{name}: {page.url}")
            except Exception as e:
                print(f"{name} failed: {e}")
                
        await browser.close()

asyncio.run(main())
