"""Container-local offline speech smoke. No database, credentials or provider calls."""

import asyncio
import json
from pathlib import Path
import resource
import sys
import time

from vosk import Model, KaldiRecognizer, SetLogLevel

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps/api"))
from supportloop.voice import synthesize  # noqa: E402


async def main():
    if sys.platform != "linux":
        raise RuntimeError("This check requires the actual Linux image")
    SetLogLevel(-1)
    began = time.perf_counter()
    model = Model(str(ROOT / "assets/vosk-model-small-en-us-0.15"))
    recognizer = KaldiRecognizer(model, 16000)
    loaded = time.perf_counter()
    for _ in range(10):
        recognizer.AcceptWaveform(b"\0" * 3200)
    json.loads(recognizer.FinalResult())
    rate, pcm = await synthesize(
        "The complete verified answer is saved in the conversation."
    )
    if not pcm or not any(pcm):
        raise RuntimeError("Silent synthesis")
    print(
        json.dumps(
            {
                "platform": "linux",
                "recognizer": "Vosk small-en-us-0.15",
                "synthesizer": "eSpeak NG",
                "model_load_ms": round(1000 * (loaded - began)),
                "sample_rate": rate,
                "pcm_bytes": len(pcm),
                "max_rss_mib": round(
                    resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1
                ),
                "elapsed_ms": round(1000 * (time.perf_counter() - began)),
                "note": "Container asset smoke only; hosted concurrent API capacity remains unverified.",
            }
        )
    )


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as exc:
        sys.exit(f"Linux speech check failed ({type(exc).__name__}).")
