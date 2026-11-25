import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools.swarm_screenshot_harvester import AgentSwarmCoordinator, HarvestTarget

run_dir = Path("runs/claude-hacks-openai-codebase-20260918")

targets = [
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
