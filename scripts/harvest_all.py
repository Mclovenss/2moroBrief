import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools.swarm_screenshot_harvester import AgentSwarmCoordinator, HarvestTarget

run_dir = Path("runs/claude-hacks-openai-codebase-20260918")

targets = [
    HarvestTarget(
        target_id="techcrunch_hack",
        url="https://techcrunch.com/2026/09/18/researchers-used-anthropics-claude-to-hack-into-openai/",
        selector="h1"
    ),
    HarvestTarget(
        target_id="guardian_breach",
        url="https://www.theguardian.com/technology/2026/sep/18/openai-hacked-anthropic-claude-chatbot",
        selector="h1"
    ),
    HarvestTarget(
        target_id="tomshardware_pr",
        url="https://www.tomshardware.com/tech-industry/cyber-security/hackers-breach-openai-using-claude-tools-gaining-access-to-employee-accounts-and-the-companys-internal-codebase-initiating-a-harmless-pull-request-as-proof-of-the-hack",
        selector="h1"
    ),
    HarvestTarget(
        target_id="theregister_hack",
        url="https://www.theregister.com/security/2026/09/18/researchers-used-claude-to-hack-openai-employees-chatgpt-accounts/5297517",
        selector="h1"
    )
]

coordinator = AgentSwarmCoordinator(run_dir, max_per_agent=5)
measured = coordinator.run(targets)

print("Harvest completed, measured count:", len(measured) if measured else 0)
for m in (measured or []):
    print(f"  {m.id}: found={m.found}, bbox={m.bbox}")
