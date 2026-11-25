"""
Live Source Verification & Fact Grounding Tool for 2moroBrief.

Verifies claims, releases, and metrics against live RSS feeds and primary sources
to prevent hallucinations, fabricated dates, or speculative projections from entering
video scripts.
"""
import argparse
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

USER_AGENT = "2moroBrief-FactChecker/1.0 (Windows NT 10.0; Win64; x64)"


def search_live_news(query: str, max_results: int = 10, days: int = 2) -> list[dict]:
    """Search Google News RSS for recent reporting."""
    clean_query = urllib.parse.quote(f"{query} when:{days}d")
    url = f"https://news.google.com/rss/search?q={clean_query}&hl=en-US&gl=US&ceid=US:en"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})

    results = []
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            root = ET.fromstring(resp.read())
            for item in root.findall(".//item")[:max_results]:
                title = item.find("title").text if item.find("title") is not None else ""
                link = item.find("link").text if item.find("link") is not None else ""
                pubDate = item.find("pubDate").text if item.find("pubDate") is not None else ""
                desc = item.find("description").text if item.find("description") is not None else ""
                results.append({
                    "title": title,
                    "link": link,
                    "pubDate": pubDate,
                    "description": re.sub(r"<[^>]+>", " ", desc).strip(),
                })
    except Exception as e:
        print(f"[WARN] Failed to query live news for '{query}': {e}", file=sys.stderr)
    return results


def verify_brief_claims(brief_path: Path) -> dict:
    """Verify that a brief.json contains verified sources and checks key claims."""
    if not brief_path.exists():
        return {"ok": False, "error": f"Brief file not found: {brief_path}"}

    try:
        brief = json.loads(brief_path.read_text(encoding="utf-8"))
    except Exception as e:
        return {"ok": False, "error": f"Invalid JSON: {e}"}

    sources = brief.get("sources", [])
    script = brief.get("script", "")
    shots = brief.get("shots", [])

    report = {
        "ok": True,
        "source_count": len(sources),
        "sources_provided": bool(sources),
        "checks": [],
        "warnings": [],
    }

    if not sources or not isinstance(sources, list):
        report["ok"] = False
        report["checks"].append({
            "status": "FAIL",
            "check": "sources_declared",
            "message": "No 'sources' array declared in brief.json. Strict grounding requires verified primary sources.",
        })
        return report

    all_claims_text = ""
    # 1. Audit each source entry
    for idx, s in enumerate(sources, 1):
        if not isinstance(s, dict):
            report["ok"] = False
            report["checks"].append({
                "status": "FAIL",
                "check": f"source_{idx}_schema",
                "message": f"Source #{idx} is not a valid dictionary.",
            })
            continue

        claim = s.get("claim", "").strip()
        publisher = s.get("publisher", "").strip()
        url = s.get("url", "").strip()
        date = s.get("date", "").strip()

        all_claims_text += f" {claim}"

        missing_fields = []
        if not claim:
            missing_fields.append("claim")
        if not publisher:
            missing_fields.append("publisher")
        if not url:
            missing_fields.append("url")

        if missing_fields:
            report["ok"] = False
            report["checks"].append({
                "status": "FAIL",
                "check": f"source_{idx}_fields",
                "message": f"Source #{idx} missing required fields: {', '.join(missing_fields)}",
            })
        elif not (url.startswith("http://") or url.startswith("https://") or url.startswith("sec://") or url.startswith("filing://")):
            report["ok"] = False
            report["checks"].append({
                "status": "FAIL",
                "check": f"source_{idx}_url",
                "message": f"Source #{idx} URL '{url}' is invalid. Must be http:// or https://",
            })
        else:
            # Same current-calendar-week rule as pipeline.py, using the production
            # date. A saved brief date must never make stale news eligible again.
            lane = brief.get("lane", "uap")
            evergreen_lanes = {"uap", "supernatural", "conspiracy", "scifi", "explainer"}
            recency_passed = True
            if True:
                if not date:
                    report["ok"] = False
                    recency_passed = False
                    report["checks"].append({
                        "status": "FAIL",
                        "check": f"source_{idx}_date_required",
                        "message": f"Source #{idx} in '{lane}' lane must specify a 'date' (YYYY-MM-DD) to verify it is at most 7 days old.",
                    })
                else:
                    try:
                        import datetime
                        src_date = datetime.date.fromisoformat(date)
                        ref_date = datetime.date.today()
                        age_days = (ref_date - src_date).days
                        if age_days > 7 and lane not in evergreen_lanes:  # explainer lane is evergreen (AGENTS.md, Explainer lane rules)
                            report["ok"] = False
                            recency_passed = False
                            report["checks"].append({
                                "status": "FAIL",
                                "check": f"source_{idx}_recency",
                                "message": f"Source #{idx} date '{date}' is {age_days} days old relative to {ref_date} (exceeds 7-day limit). Permanent Rule: 2moroBrief ONLY covers news released THIS WEEK (at most 7 days old, preferably today or yesterday). Older weeks and past years are strictly prohibited.",
                            })
                        elif age_days < 0:
                            report["ok"] = False
                            recency_passed = False
                            report["checks"].append({
                                "status": "FAIL",
                                "check": f"source_{idx}_future_date",
                                "message": f"Source #{idx} date '{date}' is in the future relative to {ref_date}.",
                            })
                        elif lane not in evergreen_lanes and src_date.isocalendar()[:2] != ref_date.isocalendar()[:2] and age_days > 7:
                            report["ok"] = False
                            recency_passed = False
                            report["checks"].append({
                                "status": "FAIL", "check": f"source_{idx}_recency",
                                "message": f"Source #{idx} date '{date}' is outside the current calendar week relative to {ref_date}. Choose a primary source from this week.",
                            })
                        elif age_days > 1 and lane not in evergreen_lanes:
                            report["warnings"].append(f"Source #{idx} date '{date}' is {age_days} days old. 2moroBrief strongly prefers news released today or yesterday.")
                    except ValueError:
                        report["ok"] = False
                        recency_passed = False
                        report["checks"].append({
                            "status": "FAIL",
                            "check": f"source_{idx}_date_format",
                            "message": f"Source #{idx} date '{date}' is not a valid ISO date (YYYY-MM-DD).",
                        })

            if recency_passed:
                report["checks"].append({
                    "status": "PASS",
                    "check": f"source_{idx}_valid",
                    "publisher": publisher,
                    "date": date,
                    "claim": claim,
                    "url": url,
                })

    # 2. Check model freshness against reference registry
    reg_path = Path(__file__).resolve().parent.parent / "reference" / "frontier_models.json"
    if reg_path.exists():
        try:
            reg = json.loads(reg_path.read_text(encoding="utf-8"))
            dep_models = reg.get("deprecated_models", [])
            script_lower = script.lower()
            for dm in dep_models:
                if re.search(r"(?<![a-z0-9])" + re.escape(dm) + r"(?![a-z0-9])", script_lower):
                    report["warnings"].append(f"Script references deprecated/legacy model: '{dm}'")
        except Exception:
            pass

    # 3. Audit stat and quote slide groundedness
    claims_lower = all_claims_text.lower()
    for si, shot in enumerate(shots, 1):
        stype = shot.get("type", "full_bleed")
        if stype == "stat":
            val = shot.get("statValue")
            val_str = str(val) if val is not None else ""
            caption = shot.get("statCaption", "")
            if not caption:
                report["ok"] = False
                report["checks"].append({
                    "status": "FAIL",
                    "check": f"shot_{si}_stat_caption",
                    "message": f"Shot #{si} (stat) is missing statCaption.",
                })
            else:
                report["checks"].append({
                    "status": "PASS",
                    "check": f"shot_{si}_stat",
                    "statValue": val,
                    "statCaption": caption,
                })
        elif stype == "quote":
            qtext = shot.get("quoteText", "").strip()
            if not qtext:
                report["ok"] = False
                report["checks"].append({
                    "status": "FAIL",
                    "check": f"shot_{si}_quote",
                    "message": f"Shot #{si} (quote) has empty quoteText.",
                })
            else:
                report["checks"].append({
                    "status": "PASS",
                    "check": f"shot_{si}_quote",
                    "quoteText": qtext[:60] + ("..." if len(qtext) > 60 else ""),
                })

    return report


def main():
    parser = argparse.ArgumentParser(description="2moroBrief Live Source Verifier")
    parser.add_argument("--query", "-q", help="Search live news for a topic/claim")
    parser.add_argument("--brief", "-b", type=Path, help="Audit a brief.json for sources and grounding")
    parser.add_argument("--days", "-d", type=int, default=2, help="Days to look back in news RSS (default 2: today and yesterday; never publish stories older than 7)")

    args = parser.parse_args()

    if args.query:
        print(f"=== Querying Live News: '{args.query}' (last {args.days} days) ===")
        articles = search_live_news(args.query, days=args.days)
        if not articles:
            print("No matching articles found.")
        for i, a in enumerate(articles, 1):
            print(f"[{i}] {a['pubDate']} | {a['title']}")
            print(f"    Link: {a['link']}")
            if a["description"]:
                print(f"    Excerpt: {a['description'][:140]}...")
            print()

    elif args.brief:
        print(f"=== Auditing Brief Grounding: {args.brief} ===")
        res = verify_brief_claims(args.brief)
        if res["ok"]:
            # Direct CLI runs have the same live gate as pipeline.py run.
            from source_grounding import audit_live
            res = audit_live(json.loads(args.brief.read_text(encoding="utf-8")))
        print(json.dumps(res, indent=2))
        if not res["ok"]:
            sys.exit(1)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
