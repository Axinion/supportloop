"""Static COPY/context preflight for this repo's restricted Dockerignore syntax.

Not a Docker parser or Linux image test. Unsupported rule/instruction syntax fails
closed. Actual BuildKit remains the authoritative check in the opt-in CI job.
"""

import hashlib
from pathlib import Path, PurePosixPath
import os
import re
import shlex

ROOT = Path(__file__).resolve().parents[2]
REVIEW = "docs/flagship/evaluation/review-v1.json"


def rules(text):
    result = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        allow = line.startswith("!")
        pattern = line[1:] if allow else line
        if (
            not pattern
            or any(c in pattern for c in "?[]\\ ")
            or pattern.startswith("/")
            or ".." in PurePosixPath(pattern).parts
        ):
            raise ValueError("Unsupported ignore pattern; verify with actual Docker")
        pattern = pattern.rstrip("/")
        regex = ""
        i = 0
        while i < len(pattern):
            if pattern[i : i + 3] == "**/":
                regex += "(?:.*/)?"
                i += 3
            elif pattern[i : i + 2] == "**":
                regex += ".*"
                i += 2
            elif pattern[i] == "*":
                regex += "[^/]*"
                i += 1
            else:
                regex += re.escape(pattern[i])
                i += 1
        result.append((allow, re.compile("^" + regex + "$")))
    return result


def included(name, parsed):
    p = PurePosixPath(name)
    if p.is_absolute() or ".." in p.parts:
        raise ValueError("Unsafe context path")
    candidates = [str(p), *(str(a) for a in p.parents if str(a) != ".")]
    allowed = True
    for allow, pattern in parsed:
        if any(pattern.fullmatch(c) for c in candidates):
            allowed = allow
    return allowed


def copy_sources(text):
    result = []
    for line in text.splitlines():
        if not line.strip().upper().startswith(("COPY ", "ADD ")):
            continue
        tokens = shlex.split(line.strip())
        if tokens[0].upper() != "COPY" or line.rstrip().endswith("\\"):
            raise ValueError("Only existing one-line COPY syntax is supported")
        if tokens[1].startswith("--from="):
            continue  # Produced by an earlier image stage, not a context source.
        if tokens[1].startswith("--") or "[" in line:
            raise ValueError("Unsupported COPY flags/JSON syntax")
        for name in tokens[1:-1]:
            if (
                any(c in name for c in "*?$[]")
                or PurePosixPath(name).is_absolute()
                or ".." in PurePosixPath(name).parts
            ):
                raise ValueError("Unsupported context COPY source")
            result.append(name.rstrip("/"))
    return result


def validate(root=ROOT):
    root = Path(root)
    parsed = rules((root / ".dockerignore").read_text())
    sources = copy_sources((root / "Dockerfile").read_text())
    # Enumerate the actual context, not just Git files: ignored/untracked files
    # can still be sent by Docker. Prune excluded dirs before touching contents.
    allowed = []
    for folder, dirs, files in os.walk(root, followlinks=False):
        relative = Path(folder).relative_to(root)
        dirs[:] = [d for d in dirs if included((relative / d).as_posix(), parsed)]
        if any((Path(folder) / d).is_symlink() for d in dirs):
            raise ValueError("Review directory symlinks before constructing context")
        allowed.extend(
            (relative / f).as_posix()
            for f in files
            if included((relative / f).as_posix(), parsed)
        )
    allowed = sorted(set(allowed))
    if any((root / n).is_symlink() for n in allowed):
        raise ValueError("Review symlinks before constructing context")
    for name in sources:
        p = root / name
        if (
            not p.exists()
            or p.is_symlink()
            or not p.resolve().is_relative_to(root.resolve())
        ):
            raise ValueError(f"Missing/unsafe COPY source: {name}")
        if p.is_file() and not included(name, parsed):
            raise ValueError(f"COPY source excluded by Dockerignore: {name}")
        if p.is_dir() and not any(n.startswith(name + "/") for n in allowed):
            raise ValueError(f"COPY directory has no allowed files: {name}")
    if [n for n in allowed if n.startswith("docs/")] != [REVIEW]:
        raise ValueError(
            "Only the required public review artifact may enter docs context"
        )
    for probe in [
        ".env",
        ".env.local",
        ".env.production",
        "apps/web/.env.local",
        "apps/api/supportloop/.env",
        "nested/.env.production",
        ".aws/credentials",
        ".codex/settings.json",
        ".git/config",
        ".local/postgres/local.json",
        ".venv/bin/python",
        "node_modules/example.js",
        "apps/web/node_modules/example.js",
        "apps/web/dist/index.html",
        "apps/api/supportloop/__pycache__/x.pyc",
        "docs/flagship/evidence/private.json",
    ]:
        if included(probe, parsed):
            raise ValueError(f"Excluded context probe included: {probe}")
    return {
        "scope": "static preflight for pinned repo patterns; not actual Docker/OS validation",
        "copy_sources": sources,
        "included_file_count": len(allowed),
        "included_file_bytes": sum((root / n).stat().st_size for n in allowed),
        "docs_included": [REVIEW],
        "dockerignore_sha256": hashlib.sha256(
            (root / ".dockerignore").read_bytes()
        ).hexdigest(),
        "dockerfile_sha256": hashlib.sha256(
            (root / "Dockerfile").read_bytes()
        ).hexdigest(),
    }
