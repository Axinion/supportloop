"""One isolated DB/HTTP test job with cleanup, including guard interruption.

Run via low-memory.py, separately from previews and other database suites.
"""

import importlib.util
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2]
PYTHON = ROOT / ".venv/bin/python"
HARNESS = ROOT / "scripts/flagship/local-db.py"


def stop(signum, frame):
    raise KeyboardInterrupt


signal.signal(signal.SIGTERM, stop)
api = None
log = None
try:
    subprocess.run([str(PYTHON), str(HARNESS), "init"], cwd=ROOT, check=True)
    spec = importlib.util.spec_from_file_location("local_database", HARNESS)
    harness = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(harness)
    env = harness.environment()  # Loopback-only target, explicit empty provider keys.
    port = int(os.environ.get("SUPPORTLOOP_TEST_PORT", "48240"))
    if not 1024 <= port <= 65535:
        raise ValueError("Local test port must be unprivileged and valid")
    env["APP_ORIGIN"] = f"http://127.0.0.1:{port}"
    env["TEST_BASE_URL"] = env["APP_ORIGIN"]
    log = (ROOT / f".local/check-http-{port}.log").open("w")
    api = subprocess.Popen(
        [
            str(PYTHON),
            "-m",
            "uvicorn",
            "supportloop.main:app",
            "--app-dir",
            "apps/api",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--workers",
            "1",
            "--ws",
            "websockets",
            "--ws-max-size",
            "4096",
            "--ws-max-queue",
            "16",
            "--no-proxy-headers",
            "--no-access-log",
        ],
        cwd=ROOT,
        env=env,
        stdout=log,
        stderr=log,
    )
    for _ in range(30):
        if api.poll() is not None:
            raise RuntimeError(
                "Disposable HTTP API failed to start; inspect local test log."
            )
        try:
            with urlopen(f"http://127.0.0.1:{port}/ready", timeout=1) as response:
                if response.status == 200:
                    break
        except OSError:
            time.sleep(0.25)
    else:
        raise RuntimeError("Disposable API did not become ready.")
    subprocess.run(sys.argv[1:], cwd=ROOT, env=env, check=True)
finally:
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    if api and api.poll() is None:
        api.terminate()
        try:
            api.wait(timeout=4)
        except subprocess.TimeoutExpired:
            api.kill()
            api.wait()
    if log:
        log.close()
    subprocess.run([str(PYTHON), str(HARNESS), "stop"], cwd=ROOT, check=False)
