"""Read-only page/readiness/header checks; never creates sessions or provider calls."""

import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit

import httpx

ROOT = Path(__file__).resolve().parents[2]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--base-url", default="http://127.0.0.1:48240")
    p.add_argument("--outage-preview", action="store_true")
    args = p.parse_args()
    url = urlsplit(args.base_url)
    if (
        url.scheme not in ("http", "https")
        or not url.hostname
        or url.username
        or url.password
        or url.query
        or url.fragment
        or url.path not in ("", "/")
    ):
        p.error("Use a bare HTTP(S) origin without credentials.")
    result = {
        "base_url": args.base_url.rstrip("/"),
        "read_only": True,
        "checks": {},
        "passed": False,
    }
    try:
        with httpx.Client(base_url=result["base_url"], timeout=20) as c:
            for path in ("/health", "/ready", "/", "/assets/DM-Sans-OFL.txt"):
                r = c.get(path)
                result["checks"][path] = r.status_code
                assert r.status_code == 200
                if path == "/health":
                    assert r.json() == {"status": "ok"}
                if path == "/ready":
                    assert r.json() == {"status": "ready"}
                if path == "/":
                    assert "SupportLoop" in r.text
                    assert r.headers.get("x-content-type-options") == "nosniff"
                    assert "microphone=(self)" in r.headers.get(
                        "permissions-policy", ""
                    )
                    assert "frame-ancestors 'none'" in r.headers.get(
                        "content-security-policy", ""
                    )
                    result["security_headers"] = "present"
                if path.endswith("OFL.txt"):
                    assert "SIL OPEN FONT LICENSE" in r.text
        if args.outage_preview:
            with httpx.Client(base_url="http://127.0.0.1:48241", timeout=20) as c:
                result["isolated_outage"] = {
                    "health": c.get("/health").status_code,
                    "ready": c.get("/ready").status_code,
                }
                assert result["isolated_outage"] == {"health": 200, "ready": 503}
        result["passed"] = True
    except Exception as exc:
        result["failure_type"] = type(exc).__name__
    (ROOT / "docs/phase-7/http-verification.json").write_text(
        json.dumps(result, indent=2) + "\n"
    )
    print(json.dumps(result))
    return result["passed"]


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
