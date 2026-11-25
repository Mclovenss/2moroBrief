"""Retired Google narration entrypoints. Production uses offline Kokoro Heart."""
import json
import sys

MESSAGE = "Google TTS narration is retired. Use produce.ps1 with local Kokoro v1.0 Heart (af_heart); there is no cloud fallback."

def _retired(*args, **kwargs):
    raise RuntimeError(MESSAGE)

get_gemini_client = _retired
synthesize_speech = _retired
generate_gemini_narration = _retired
run_audition = _retired

if __name__ == "__main__":
    print(json.dumps({"ok": False, "message": MESSAGE}), file=sys.stderr)
    raise SystemExit(1)
