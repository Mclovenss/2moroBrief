"""Download and SHA-256-verify pinned Kokoro v1.0 Heart assets for Linux/cloud CI."""
from __future__ import annotations

from pathlib import Path
import sys
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.kokoro_tts import ASSETS, REPO, REVISION, assets_identity


def main() -> None:
    model_dir = ROOT / "tools" / "kokoro" / "models"
    model_dir.mkdir(parents=True, exist_ok=True)
    for rel in ASSETS:
        dst = model_dir / rel
        if dst.is_file() and dst.stat().st_size > 0:
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        url = f"https://huggingface.co/{REPO}/resolve/{REVISION}/{rel}"
        print(f"Downloading {url} -> {dst}", flush=True)
        urllib.request.urlretrieve(url, dst)
    info = assets_identity(model_dir)
    print(f"Verified Kokoro assets ({len(info['assets'])} files) at {model_dir}")


if __name__ == "__main__":
    main()
