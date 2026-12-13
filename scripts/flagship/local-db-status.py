"""Sanitized inventory; run only through local-db.py (no credential output)."""

import json
import os
from urllib.parse import urlparse

import psycopg
from psycopg.rows import dict_row

url = urlparse(os.environ["DATABASE_URL"])
assert (url.hostname, url.port, url.path) == (
    "127.0.0.1",
    55432,
    "/supportloop_test",
)
with psycopg.connect(
    os.environ["DATABASE_URL"],
    sslmode="verify-full",
    sslrootcert=os.environ["PGSSLROOTCERT"],
    row_factory=dict_row,
) as db:
    result = {
        "provenance": "disposable loopback PostgreSQL; synthetic one-hot vectors; no model quality inference",
        "version": db.execute("SHOW server_version").fetchone()["server_version"],
        "database_bytes": db.execute(
            "SELECT pg_database_size(current_database()) AS n"
        ).fetchone()["n"],
        "tls": db.execute(
            "SELECT ssl,version,cipher FROM pg_stat_ssl WHERE pid=pg_backend_pid()"
        ).fetchone(),
        "extensions": db.execute(
            "SELECT extname,extversion FROM pg_extension ORDER BY extname"
        ).fetchall(),
        "corpus_chunks": db.execute(
            "SELECT count(*) AS n FROM supportloop.knowledge_chunks"
        ).fetchone()["n"],
        "ticket_rls": db.execute(
            "SELECT relname,relrowsecurity FROM pg_class WHERE relnamespace='supportloop'::regnamespace AND relname IN ('tickets','ticket_notes','ticket_audit','agent_access') ORDER BY relname"
        ).fetchall(),
        "cron_jobs": db.execute("SELECT count(*) AS n FROM cron.job").fetchone()["n"],
    }
print(json.dumps(result, indent=2))
