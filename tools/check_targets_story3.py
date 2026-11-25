import urllib.request
from tools.source_grounding import html_text, normalized

sources = [
    {
        "url": "https://wccftech.com/openai-unleashes-a-new-price-war-with-gpt-6-sol-and-gpt-6-luna-now-priced-below-claude-opus-5-5-and-deepseeks-v4-1-flash-respectively-negating-the-rationale-for-open-weight-models/",
        "target": "OpenAI Unleashes A New Price War, With GPT-6 Sol And GPT-6 Luna Now Priced Below Claude Opus 5.5"
    },
    {
        "url": "https://newscord.org/article/anthropic-releases-claude-opus-55-with-40-lower-costs-and-faster-performance--Story_20260922_AnthropicreleasesOpuf486c306",
        "target": "Opus 5.5 matches Fable 5.1 performance with about 40% lower running cost."
    },
    {
        "url": "https://infoworld.com/article/4225637/openai-anthropic-cut-ai-model-costs-as-price-performance-race-intensifies.html",
        "target": "OpenAI released GPT-6 Sol and GPT-6 Luna with per-token costs half those of their GPT-5.6 predecessors."
    },
    {
        "url": "https://dev.to/jamilxt/claude-opus-55-vs-gpt-6-sol-the-same-day-price-war-deciding-what-your-ai-bill-looks-like-4a83",
        "target": "Claude Opus 5.5 vs GPT-6 Sol: The Same-Day Price War Deciding What Your AI Bill Looks Like"
    },
    {
        "url": "https://simonwillison.net/2026/Sep/22/opus-and-sol-and-luna/",
        "target": "The price war currently affects the next tier of models below that."
    }
]

for s in sources:
    req = urllib.request.Request(s["url"], headers={"User-Agent": "Mozilla/5.0"})
    html = urllib.request.urlopen(req, timeout=10).read().decode("utf-8", errors="ignore")
    body = normalized(html_text(html))
    target_norm = normalized(s["target"])
    found = target_norm in body
    print(f"Target found: {found} in {s['url']}")
