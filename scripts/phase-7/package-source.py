"""Prepare a reproducible source ZIP and manifest without Git or live credentials."""

import hashlib
import json
import re
from pathlib import Path
import sys
import zipfile

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[2]
ROOT_FILES = {
    ".env.example",
    ".gitignore",
    ".dockerignore",
    ".nvmrc",
    "Dockerfile",
    "package.json",
    "package-lock.json",
    "render.yaml",
    "README.md",
    "SUBMISSION.md",
    "PROJECT_HANDOFF.md",
    "PHASE_0_PROMPT.md",
    "THIRD_PARTY_NOTICES.md",
}
DIRECTORIES = (
    "apps",
    "db",
    "docs",
    "fixtures",
    "knowledge",
    "packages",
    "scripts",
    "licenses",
)
BLOCKED = {
    "node_modules",
    "dist",
    "__pycache__",
    ".venv",
    ".local",
    ".git",
    ".codex",
    ".agents",
    ".aws",
}
EXTENSIONS = {
    ".py",
    ".mjs",
    ".js",
    ".ts",
    ".tsx",
    ".css",
    ".html",
    ".json",
    ".txt",
    ".md",
    ".sql",
    ".crt",
    ".sha256",
    ".yaml",
    ".yml",
    ".jpg",
    ".png",
}


def has_private_key(data):
    # Require a PEM payload, not a source-code literal describing its marker.
    return bool(
        re.search(
            rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----(?:\s|\\n|\\r)+[A-Za-z0-9+/=]{16,}",
            data,
        )
    )


def main():
    env = (
        dotenv_values(ROOT / ".env", interpolate=False)
        if (ROOT / ".env").exists()
        else {}
    )
    live = [
        value.encode()
        for key, value in env.items()
        if value
        and len(value) > 12
        and ("KEY" in key or "PASSWORD" in key or key == "DATABASE_URL")
    ]
    paths = [ROOT / name for name in ROOT_FILES if (ROOT / name).is_file()]
    for directory in DIRECTORIES:
        for path in (ROOT / directory).rglob("*"):
            rel = path.relative_to(ROOT)
            if any(part in BLOCKED or part.startswith(".") for part in rel.parts):
                continue
            if path.is_file() and path.suffix in EXTENSIONS:
                paths.append(path)
    files = []
    payloads = []
    for path in sorted(set(paths)):
        rel = path.relative_to(ROOT).as_posix()
        if path.is_symlink() or not path.resolve().is_relative_to(ROOT):
            raise ValueError("Source symlink rejected")
        if path.name.startswith(".env") and path.name != ".env.example":
            raise ValueError("Private environment file rejected")
        data = path.read_bytes()
        if len(data) > 5_000_000:
            raise ValueError("Unexpected large source file")
        if any(secret in data for secret in live):
            raise ValueError("Known live credential found; refusing archive")
        if has_private_key(data):
            raise ValueError("Private key rejected")
        files.append(
            {
                "path": rel,
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            }
        )
        payloads.append((rel, data))
    output = ROOT / "artifacts"
    output.mkdir(exist_ok=True)
    target = output / "supportloop-source.zip"
    temporary = output / "supportloop-source.tmp"
    with zipfile.ZipFile(
        temporary, "w", zipfile.ZIP_DEFLATED, compresslevel=9
    ) as archive:
        for rel, data in payloads:
            info = zipfile.ZipInfo(
                "supportloop/" + rel, date_time=(2026, 11, 30, 0, 0, 0)
            )
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    with zipfile.ZipFile(temporary) as archive:
        if archive.testzip() is not None:
            raise ValueError("Archive CRC failed")
        if len(archive.namelist()) != len(files):
            raise ValueError("Archive membership mismatch")
    temporary.replace(target)
    manifest = {
        "artifact": target.name,
        "archive_sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
        "file_count": len(files),
        "known_live_credential_scan": "passed; credential values are never logged",
        "source_only": True,
        "excluded": "Private env, installed dependencies, caches, Git metadata, .local runtime/model/audio assets and output artifacts",
        "files": files,
    }
    (output / "source-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Prepared source archive: {len(files)} files; known credential scan passed.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(
            f"Source packaging failed ({type(exc).__name__}); no archive should be published."
        )
