from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1080, "height": 1920})
    
    # 1. PeoplesWorld
    url = "https://peoplesworld.org/article/labor-civil-rights-groups-sue-to-stop-ice-at-the-polls/"
    text = "In a 65-page brief filed in U.S. District Court in D.C., the Teachers/AFT, the Service Employees, the Painters, the United Food and Commercial Workers"
    page.goto(url, wait_until="domcontentloaded")
    page.wait_for_timeout(2000)
    page.evaluate("() => { document.querySelectorAll('.modal, .modal-backdrop, .modal-dialog').forEach(el => el.remove()); }")
    loc = page.get_by_text(text).first
    loc.evaluate("el => el.scrollIntoView({block: 'center', inline: 'nearest', behavior: 'instant'})")
    clear = loc.evaluate("""el => {
        const b = el.getBoundingClientRect();
        return [[.15,.25],[.5,.5],[.85,.75]].every(([x,y]) => {
            const top = document.elementFromPoint(b.x+b.width*x,b.y+b.height*y);
            return top && (el === top || el.contains(top) || top.contains(el));
        });
    }""")
    print("peoplesworld clear after modal removal:", clear)

    # 2. AFT
    url_aft = "https://www.aft.org/press-release/civil-rights-coalition-files-federal-lawsuit-challenging-threatened-use-ice-and"
    text_aft = "Lawsuit argues that the federal government is intimidating voters and chilling civic participation, violating the Voting Rights Act"
    page.goto(url_aft, wait_until="domcontentloaded")
    page.wait_for_timeout(2000)
    loc_aft = page.get_by_text(text_aft).first
    loc_aft.evaluate("el => el.scrollIntoView({block: 'center', inline: 'nearest', behavior: 'instant'})")
    clear_aft = loc_aft.evaluate("""el => {
        const b = el.getBoundingClientRect();
        return [[.15,.25],[.5,.5],[.85,.75]].every(([x,y]) => {
            const top = document.elementFromPoint(b.x+b.width*x,b.y+b.height*y);
            return top && (el === top || el.contains(top) || top.contains(el));
        });
    }""")
    print("aft clear with top.contains(el):", clear_aft)
    browser.close()
