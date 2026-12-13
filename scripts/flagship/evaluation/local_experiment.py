"""One guarded local read-only retrieval comparison; always stop the local DB."""

import importlib.util
from pathlib import Path
import signal
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
PYTHON = ROOT / ".venv/bin/python"
HARNESS = ROOT / "scripts/flagship/local-db.py"
RUNNER = Path(__file__).with_name("run.py")


def interrupted(*_):
    raise KeyboardInterrupt


def main():
    signal.signal(signal.SIGTERM, interrupted)
    try:
        subprocess.run([str(PYTHON), str(HARNESS), "init"], cwd=ROOT, check=True)
        spec = importlib.util.spec_from_file_location(
            "local_evaluation_database", HARNESS
        )
        harness = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(harness)
        env = harness.environment()
        output = Path(sys.argv[1]).resolve()
        for command, stage in [
            ("freeze", "development"),
            ("run", "development"),
            ("run", "calibration"),
            ("run", "final"),
        ]:
            subprocess.run(
                [
                    str(PYTHON),
                    str(RUNNER),
                    command,
                    "--backend",
                    "postgres",
                    "--stage",
                    stage,
                    "--output",
                    str(output),
                ],
                cwd=ROOT,
                env=env,
                check=True,
            )
    finally:
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        subprocess.run([str(PYTHON), str(HARNESS), "stop"], cwd=ROOT, check=False)


if __name__ == "__main__":
    main()
