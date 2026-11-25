import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools.swarm_screenshot_harvester import AgentSwarmCoordinator, HarvestTarget

run_dir = Path("runs/solar-for-all-ruling-20260918")
run_dir.mkdir(parents=True, exist_ok=True)

targets = [
    HarvestTarget(
        target_id="apnews_solar",
        url="https://apnews.com/article/climate-solar-for-all-trump-biden-lawsuit-0bae42fcf85906ea48ee0f6f4d6c83a9",
        selector="h1"
    ),
    HarvestTarget(
        target_id="wtop_solar",
        url="https://wtop.com/national/2026/09/judge-rules-epa-illegally-terminated-7-billion-solar-program-intended-to-help-poorer-americans/",
        selector="h1"
    ),
    HarvestTarget(
        target_id="mynorthwest_solar",
        url="https://mynorthwest.com/national/judge-rules-epa-illegally-terminated-7-billion-solar-program-intended-to-help-poorer-americans/",
        selector="h1"
    ),
    HarvestTarget(
        target_id="canary_solar",
        url="https://www.canarymedia.com/articles/emissions-reduction/trumps-epa-gut-climate-rules-power-plants-what-now",
        selector="h1"
    ),
]

coordinator = AgentSwarmCoordinator(run_dir, max_per_agent=5)
measured = coordinator.run(targets)

print("Harvest completed, measured count:", len(measured) if measured else 0)
for m in (measured or []):
    print(f"  {m.id}: found={m.found}, bbox={m.bbox}")
