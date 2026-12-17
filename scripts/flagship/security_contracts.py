"""Exact reviewed Phase 09 security deltas; never waive arbitrary file drift."""

import hashlib
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def original(commit, name):
    return subprocess.check_output(
        ["git", "show", f"{commit}:{name}"], cwd=ROOT
    ).decode()


def check_dependency_delta(baseline):
    commit = baseline["baseline_commit"]
    previous = original(commit, "apps/api/requirements.txt")
    expected = (
        previous.replace("fastapi==0.115.14", "fastapi==0.140.0")
        .replace("starlette==0.46.2", "starlette==1.3.1")
        .replace("python-dotenv==1.2.1", "python-dotenv==1.2.4")
        + "annotated-doc==0.0.4\n"
    )
    assert (ROOT / "apps/api/requirements.txt").read_text() == expected, (
        "Unexpected dependency change"
    )
    assert (
        (ROOT / "apps/api/requirements-tooling.txt").read_text()
        == "# Install before application dependencies; environment/build tooling only.\npip==26.3.1\nsetuptools==84.2.1\n"
    ), "Unexpected tooling pin change"
    expected = (
        original(commit, "Dockerfile")
        .replace(
            "COPY packages/shared packages/shared\n",
            "COPY packages/shared packages/shared\nCOPY docs/flagship/evaluation/review-v1.json docs/flagship/evaluation/review-v1.json\n",
            1,
        )
        .replace(
            "COPY apps/api/requirements.txt apps/api/requirements.txt\nRUN pip install --no-cache-dir -r apps/api/requirements.txt",
            "COPY apps/api/requirements.txt apps/api/requirements.txt\nCOPY apps/api/requirements-tooling.txt apps/api/requirements-tooling.txt\nRUN python -m pip install --no-cache-dir --only-binary=:all: -r apps/api/requirements-tooling.txt && python -m pip install --no-cache-dir -r apps/api/requirements.txt",
            1,
        )
    )
    assert (ROOT / "Dockerfile").read_text() == expected, "Unexpected Dockerfile change"
    expected_ignore = (
        original("f6c0b89", ".dockerignore")
        + "**/.env\n**/.env.*\n.aws\n.codex\n!docs\ndocs/*\n!docs/flagship\ndocs/flagship/*\n!docs/flagship/evaluation\ndocs/flagship/evaluation/*\n!docs/flagship/evaluation/review-v1.json\n"
    )
    assert (ROOT / ".dockerignore").read_text() == expected_ignore, (
        "Unexpected Docker context exception"
    )
    return {"Dockerfile", "apps/api/requirements.txt"}


def check_runtime_delta(previous_digest):
    previous = original("60047de", "apps/api/supportloop/main.py")
    assert hashlib.sha256(previous.encode()).hexdigest() == previous_digest
    expected = previous.replace(
        "    origin = (\n",
        "    from .schema_compat import preserve_validation_schema\n\n    preserve_validation_schema(app)\n    origin = (\n",
        1,
    )
    assert (ROOT / "apps/api/supportloop/main.py").read_text() == expected, (
        "Unexpected main.py security delta"
    )

    assert (
        hashlib.sha256(
            (ROOT / "apps/api/supportloop/schema_compat.py").read_bytes()
        ).hexdigest()
        == "e114872b48c96e7cac1d489bf6689d97614670dc19fb54eb586cc085786d6d8c"
    ), "Unexpected schema compatibility module change"
