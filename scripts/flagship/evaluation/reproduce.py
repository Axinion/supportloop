"""Reproduce frozen PostgreSQL and portable fixture cores; timing is excluded."""

from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]
PY = ROOT / ".venv/bin/python"
SCRIPTS = Path(__file__).parent


def main():
    second = ROOT / ".local/phase04/postgres-reproduction"
    subprocess.run(
        [str(PY), str(SCRIPTS / "local_experiment.py"), str(second)],
        cwd=ROOT,
        check=True,
    )
    for name in ("development", "calibration", "final"):
        assert (second / f"{name}.json").read_bytes() == (
            ROOT / f".local/phase04/postgres-v2/{name}.json"
        ).read_bytes(), name
    fixture_outputs = []
    for name in ("fixture-one", "fixture-two"):
        output = ROOT / ".local/phase04" / name
        for command, stage in [
            ("freeze", "development"),
            ("run", "development"),
            ("run", "calibration"),
            ("run", "final"),
        ]:
            subprocess.run(
                [
                    str(PY),
                    str(SCRIPTS / "run.py"),
                    command,
                    "--stage",
                    stage,
                    "--output",
                    str(output),
                ],
                cwd=ROOT,
                check=True,
            )
        fixture_outputs.append((output / "final.json").read_bytes())
    assert fixture_outputs[0] == fixture_outputs[1]
    print(
        "PASS: all PostgreSQL core stages and full portable fixture core are byte-identical across repeated executions; measured timings remain separate. No parameter tuning between holdout repetitions."
    )


if __name__ == "__main__":
    main()
