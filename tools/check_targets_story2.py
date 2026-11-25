import urllib.request
from tools.source_grounding import html_text, normalized

sources = [
    {
        "url": "https://peoplesworld.org/article/labor-civil-rights-groups-sue-to-stop-ice-at-the-polls/",
        "target": "In a 65-page brief filed in U.S. District Court in D.C., the Teachers/AFT, the Service Employees, the Painters, the United Food and Commercial Workers"
    },
    {
        "url": "https://truthout.org/articles/trump-administration-faces-second-lawsuit-to-keep-ice-agents-away-from-polls/",
        "target": "A coalition of civil rights groups and union organizations Friday sued the Trump administration to prevent the deployment of federal immigration agents to polling locations"
    },
    {
        "url": "https://www.aft.org/press-release/civil-rights-coalition-files-federal-lawsuit-challenging-threatened-use-ice-and",
        "target": "Lawsuit argues that the federal government is intimidating voters and chilling civic participation, violating the Voting Rights Act"
    },
    {
        "url": "https://www.justice.gov/crt/statutes-enforced-voting-section",
        "target": "The Voting Rights Act, also known as the VRA, was enacted by Congress in 1965."
    },
    {
        "url": "https://www.justice.gov/crt/title-52-voting-and-elections-subtitle-i-and-ii",
        "target": "No person, whether acting under color of law or otherwise, shall intimidate, threaten, or coerce, or attempt to intimidate"
    }
]

for s in sources:
    req = urllib.request.Request(s["url"], headers={"User-Agent": "Mozilla/5.0"})
    html = urllib.request.urlopen(req, timeout=15).read().decode("utf-8", errors="ignore")
    body = normalized(html_text(html))
    target_norm = normalized(s["target"])
    found = target_norm in body
    print(f"Target found: {found} in {s['url']}")
    if not found:
        # show nearby text
        first_few = " ".join(target_norm.split()[:4])
        idx = body.find(first_few)
        print("  nearby:", body[max(0, idx-50):min(len(body), idx+100)])
