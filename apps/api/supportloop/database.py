import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

ROOT = Path(__file__).resolve().parents[3]
load_dotenv(ROOT / ".env", override=False, interpolate=False)

# libpq failures may contain connection details. API responses use fixed safe messages.
logging.getLogger("psycopg.pool").addHandler(logging.NullHandler())
logging.getLogger("psycopg.pool").propagate = False


def make_pool():
    if not os.getenv("DATABASE_URL"):
        raise RuntimeError("Set DATABASE_URL in the server environment")
    return ConnectionPool(
        os.environ["DATABASE_URL"],
        min_size=0,
        max_size=4,
        max_waiting=8,
        timeout=8,
        open=False,
        kwargs={
            "sslmode": "verify-full",
            "sslrootcert": os.getenv("PGSSLROOTCERT")
            or str(ROOT / "scripts/phase-0/supabase-prod-ca-2021.crt"),
            "connect_timeout": 8,
            "options": "-c statement_timeout=8000 -c idle_in_transaction_session_timeout=15000",
            "row_factory": dict_row,
        },
    )
