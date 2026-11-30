"""Isolated localhost failure preview; never changes .env or contacts the real DB."""

import os
from pathlib import Path
import sys

import uvicorn

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps/api"))
os.environ["DATABASE_URL"] = "postgresql://invalid@127.0.0.1:9/invalid"
os.environ["APP_ENV"] = "development"
os.environ["APP_ORIGIN"] = "http://127.0.0.1:48241"
os.environ["ENABLE_DEMO_FAILURES"] = "no"

if __name__ == "__main__":
    uvicorn.run(
        "supportloop.main:app",
        host="127.0.0.1",
        port=48241,
        access_log=False,
        proxy_headers=False,
    )
