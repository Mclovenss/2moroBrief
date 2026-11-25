"""
Sync and audit frontier AI models registry for 2moroBrief.

Ensures scripts, briefs, and visual producer editorial cards always reference
the latest generation of AI models (2026 frontier) and avoids outdated names.
Supports live querying of model catalogs (e.g. OpenRouter API) to maintain
an up-to-the-minute source of truth.
"""
import argparse
import json
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

REGISTRY_PATH = Path(__file__).resolve().parent.parent / "reference" / "frontier_models.json"


def fetch_live_catalog() -> list[dict]:
    """Fetch live model catalog from OpenRouter public API."""
    url = "https://openrouter.ai/api/v1/models"
    req = urllib.request.Request(url, headers={"User-Agent": "2moroBrief-ModelSync/2.0"})
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data.get("data", [])
    except Exception as e:
        print(f"Warning: Failed to fetch live model catalog ({e}).")
        return []


def sync_registry_from_live():
    """Query live model catalog and update reference/frontier_models.json."""
    print("Fetching live models from OpenRouter...")
    models = fetch_live_catalog()
    if not models:
        print("No live models retrieved; keeping existing registry.")
        return

    print(f"Retrieved {len(models)} models from live catalog.")

    # Load existing registry as base template
    existing = {}
    if REGISTRY_PATH.exists():
        try:
            existing = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        except Exception:
            existing = {}

    today_str = datetime.now().strftime("%Y-%m-%d")
    existing["updated_at"] = today_str
    existing["version"] = datetime.now().strftime("%Y.%m")
    existing["source"] = "OpenRouter Live Catalog Sync"

    # Filter active clean models per lab (exclude batch, nitro, free test tags)
    clean = [
        m for m in models
        if not m["id"].endswith(":batch")
        and not m["id"].endswith(":nitro")
        and not m["id"].endswith(":free")
        and not m["id"].endswith(":extended")
    ]

    def get_lab_models(prefix, name_filter=None):
        matched = [
            m for m in clean
            if m["id"].startswith(prefix) or (name_filter and name_filter(m))
        ]
        matched.sort(key=lambda x: x.get("created", 0), reverse=True)
        return matched

    openai_models = get_lab_models("openai/", lambda m: "openai" in m["id"].lower())
    anthropic_models = get_lab_models("anthropic/")
    google_models = get_lab_models("google/")
    deepseek_models = get_lab_models("deepseek/")
    meta_models = get_lab_models("meta-llama/", lambda m: "llama" in m["id"].lower())
    xai_models = get_lab_models("x-ai/", lambda m: "grok" in m["id"].lower() or "x-ai" in m["id"].lower())

    labs = existing.setdefault("labs", {})

    # Update OpenAI
    if openai_models:
        top_name = openai_models[0].get("name", openai_models[0]["id"])
        labs["openai"] = {
            "name": "OpenAI",
            "flagship_frontier": top_name,
            "reasoning_series": [m.get("name", m["id"]) for m in openai_models if "o1" in m["id"].lower() or "o3" in m["id"].lower()][:4],
            "general_series": [m.get("name", m["id"]) for m in openai_models if "gpt-4" in m["id"].lower() or "gpt-5" in m["id"].lower()][:5],
            "research_preview": "Frontier Full-Duplex Speech & Reasoning Architectures",
            "compute_infrastructure": "Microsoft Azure / Stargate Supercluster",
        }

    # Update Anthropic
    if anthropic_models:
        top_name = anthropic_models[0].get("name", anthropic_models[0]["id"])
        labs["anthropic"] = {
            "name": "Anthropic",
            "flagship_frontier": top_name,
            "reasoning_series": [m.get("name", m["id"]) for m in anthropic_models if "sonnet" in m["id"].lower() or "opus" in m["id"].lower()][:3],
            "general_series": [m.get("name", m["id"]) for m in anthropic_models][:4],
            "research_preview": "Claude Extended Thinking & Computer Use",
            "compute_infrastructure": "AWS Bedrock / Google Cloud TPU v6e Ironwood",
        }

    # Update Google DeepMind
    if google_models:
        top_name = google_models[0].get("name", google_models[0]["id"])
        labs["google"] = {
            "name": "Google DeepMind",
            "flagship_frontier": top_name,
            "reasoning_series": [m.get("name", m["id"]) for m in google_models if "flash" in m["id"].lower() or "pro" in m["id"].lower()][:3],
            "general_series": [m.get("name", m["id"]) for m in google_models][:5],
            "vision_multimodal": [m.get("name", m["id"]) for m in google_models if "image" in m["id"].lower() or "multimodal" in m["id"].lower()][:3],
            "research_preview": "Native Multimodal Real-Time Agentic Reasoning",
            "compute_infrastructure": "Google TPU v5p / TPU v6e Ironwood Superclusters",
        }

    # Update DeepSeek
    if deepseek_models:
        top_name = deepseek_models[0].get("name", deepseek_models[0]["id"])
        labs["deepseek"] = {
            "name": "DeepSeek AI",
            "flagship_frontier": top_name,
            "reasoning_series": [m.get("name", m["id"]) for m in deepseek_models if "r1" in m["id"].lower()][:2],
            "general_series": [m.get("name", m["id"]) for m in deepseek_models][:4],
            "research_preview": "Domestic Open-Weights FP8 MoE Architecture",
            "compute_infrastructure": "High-Density Domestic FP8 / MoE Clusters",
        }

    # Update Meta
    if meta_models:
        top_name = meta_models[0].get("name", meta_models[0]["id"])
        labs["meta"] = {
            "name": "Meta AI (FAIR)",
            "flagship_frontier": top_name,
            "reasoning_series": [m.get("name", m["id"]) for m in meta_models if "70b" in m["id"].lower() or "405b" in m["id"].lower()],
            "general_series": [m.get("name", m["id"]) for m in meta_models][:3],
            "research_preview": "Llama Open Multi-Modal & Agentic Foundation Models",
            "compute_infrastructure": "Meta Hyper-Cluster (350k+ H100 equivalents)",
        }

    # Update xAI
    if xai_models:
        top_name = xai_models[0].get("name", xai_models[0]["id"])
        labs["xai"] = {
            "name": "xAI (SpaceXAI)",
            "flagship_frontier": top_name,
            "reasoning_series": [m.get("name", m["id"]) for m in xai_models if "grok" in m["id"].lower()][:2],
            "general_series": [m.get("name", m["id"]) for m in xai_models][:4],
            "research_preview": "Frontier Multi-Agent Supercluster Training",
            "compute_infrastructure": "Memphis Colossus Supercluster (200k+ NVIDIA Hopper GPUs, on-site natural gas turbines, Tesla Megapacks)",
        }

    REGISTRY_PATH.write_text(json.dumps(existing, indent=2), encoding="utf-8")
    print(f"Registry successfully synced and written to {REGISTRY_PATH}")


def audit_models():
    """Print the current model registry."""
    if not REGISTRY_PATH.exists():
        print(f"Error: Registry not found at {REGISTRY_PATH}")
        return

    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    print(f"=== 2moroBrief Frontier AI Models Registry (Updated: {registry.get('updated_at')}) ===")
    print(f"Source: {registry.get('source', 'Local')}")
    labs = registry.get("labs", {})
    for k, lab in labs.items():
        print(f"\n[{lab['name'].upper()}]")
        print(f"  Flagship Frontier : {lab['flagship_frontier']}")
        print(f"  Reasoning Series  : {', '.join(lab.get('reasoning_series', []))}")
        print(f"  General / Fast    : {', '.join(lab.get('general_series', []))}")
        if "vision_multimodal" in lab:
            print(f"  Vision / Media    : {', '.join(lab.get('vision_multimodal', []))}")
        print(f"  Infrastructure    : {lab.get('compute_infrastructure', 'N/A')}")


def check_text_freshness(text: str) -> list[str]:
    """Check text for deprecated legacy model names."""
    if not REGISTRY_PATH.exists():
        return []
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    deprecated = registry.get("deprecated_models", [])
    found = []
    text_lower = text.lower()
    for m in deprecated:
        if m in text_lower:
            found.append(m)
    return found


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="2moroBrief Frontier Model Registry Sync & Audit")
    parser.add_argument("--sync", action="store_true", help="Fetch live catalog and sync registry")
    parser.add_argument("--audit", action="store_true", help="Audit current registry")
    parser.add_argument("--check", type=str, help="Check text for outdated model names")

    args = parser.parse_args()

    if args.sync:
        sync_registry_from_live()
        audit_models()
    elif args.check:
        outdated = check_text_freshness(args.check)
        if outdated:
            print(f"Warning: Found deprecated models in text: {outdated}")
            sys.exit(1)
        else:
            print("Text is fresh. No legacy models detected.")
    else:
        audit_models()

