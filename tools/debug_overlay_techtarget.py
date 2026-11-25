from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1080, "height": 1920})
    url = "https://techtarget.com/ai/news/366651014/OpenAI-takes-AI-price-war-to-next-level-with-GPT-6-Sol-Luna-pricing"
    text = "OpenAI takes AI price war to next level with GPT-6 Sol, Luna pricing"
    page.goto(url, wait_until="domcontentloaded")
    page.wait_for_timeout(2000)
    loc = page.get_by_text(text).first
    loc.evaluate("el => el.scrollIntoView({block: 'center', inline: 'nearest', behavior: 'instant'})")
    page.evaluate("""() => {
        document.querySelectorAll('iframe[class*="ad"], iframe[class*="ay-"], .ay-ad-frame, iframe[id*="ad"]').forEach(el => el.remove());
    }""")
    top_elements = loc.evaluate("""el => {
        const b = el.getBoundingClientRect();
        return [[.15,.25],[.5,.5],[.85,.75]].map(([x,y]) => {
            const top = document.elementFromPoint(b.x+b.width*x,b.y+b.height*y);
            return {
                point: [b.x+b.width*x, b.y+b.height*y],
                topTag: top ? top.tagName : null,
                topClass: top ? String(top.className) : null,
                topId: top ? top.id : null,
                isSelf: top && (el === top || el.contains(top) || top.contains(el))
            };
        });
    }""")
    print("Top elements:", top_elements)
    browser.close()
