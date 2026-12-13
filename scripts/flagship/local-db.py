"""Disposable loopback-only PostgreSQL harness. Never reads production .env.

Requires the documented PostgreSQL/pgvector/pg_cron binaries under .local/postgres.
Commands: init, start, stop, run <command...>. Credentials stay in ignored local files.
"""

import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / ".local/postgres"
BIN = BASE / "runtime/bin"
DATA = BASE / "data"
CONFIG = BASE / "local.json"


def call(args, **kwargs):
    return subprocess.run([str(x) for x in args], cwd=ROOT, check=True, **kwargs)


def environment():
    config = json.loads(CONFIG.read_text())
    parsed = urlparse(config["database_url"])
    if (
        parsed.hostname != "127.0.0.1"
        or parsed.port != 55432
        or parsed.path != "/supportloop_test"
    ):
        raise RuntimeError("Only the disposable loopback test database is allowed")
    env = dict(os.environ)
    for name in (
        "GEMINI_API_KEY",
        "GEMINI_FREE_CONFIRMED",
        "DATABASE_URL",
        "SUPABASE_URL",
        "SUPABASE_PROJECT_REF",
        "APP_ENV",
        "APP_ORIGIN",
        "PGSSLROOTCERT",
    ):
        env.pop(name, None)
    env.update(
        GEMINI_API_KEY="",
        GEMINI_FREE_CONFIRMED="no",
        SUPABASE_URL="",
        SUPABASE_PROJECT_REF="",
        DATABASE_URL=config["database_url"],
        PGSSLROOTCERT=str(BASE / "server.crt"),
        APP_ENV="development",
        APP_ORIGIN="http://127.0.0.1:48240",
        TEST_BASE_URL="http://127.0.0.1:48240",
    )
    return env


def initialise():
    if not (BIN / "postgres").is_file():
        raise RuntimeError("Build the documented local PostgreSQL tools first")
    if not CONFIG.exists():
        password = secrets.token_hex(32)
        socket = tempfile.mkdtemp(prefix="supportloop-pg-", dir="/private/tmp")
        CONFIG.write_text(
            json.dumps(
                {
                    "database_url": f"postgresql://supportloop_local:{password}@127.0.0.1:55432/supportloop_test",
                    "socket": socket,
                }
            )
        )
        CONFIG.chmod(0o600)
        (BASE / "password").write_text(password)
        (BASE / "password").chmod(0o600)
    if not DATA.exists():
        call(
            [
                BIN / "initdb",
                "-D",
                DATA,
                "-U",
                "supportloop_local",
                "--auth-host=scram-sha-256",
                "--auth-local=trust",
                "--pwfile",
                BASE / "password",
                "--locale=C",
                "--encoding=UTF8",
            ],
            stdout=subprocess.DEVNULL,
        )
        call(
            [
                "/opt/homebrew/opt/openssl@3/bin/openssl",
                "req",
                "-x509",
                "-newkey",
                "rsa:2048",
                "-nodes",
                "-keyout",
                BASE / "server.key",
                "-out",
                BASE / "server.crt",
                "-subj",
                "/CN=localhost",
                "-addext",
                "subjectAltName=DNS:localhost,IP:127.0.0.1",
                "-days",
                "30",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        (BASE / "server.key").chmod(0o600)
        config = json.loads(CONFIG.read_text())
        with (DATA / "postgresql.conf").open("a") as f:
            f.write(
                f"\nlisten_addresses='127.0.0.1'\nport=55432\nunix_socket_directories='{config['socket']}'\nssl=on\nssl_cert_file='{BASE / 'server.crt'}'\nssl_key_file='{BASE / 'server.key'}'\nshared_buffers='32MB'\nwork_mem='2MB'\nmaintenance_work_mem='16MB'\nmax_connections=24\nmax_worker_processes=4\nshared_preload_libraries='pg_cron'\ncron.database_name='supportloop_test'\ncron.use_background_workers=on\ncron.max_running_jobs=2\n"
            )
        (DATA / "pg_hba.conf").write_text(
            "local all all trust\nhostssl all all 127.0.0.1/32 scram-sha-256\nhostnossl all all 127.0.0.1/32 reject\n"
        )
    start()
    config = json.loads(CONFIG.read_text())
    existing = call(
        [
            BIN / "psql",
            "-p",
            "55432",
            "-h",
            config["socket"],
            "-U",
            "supportloop_local",
            "-d",
            "postgres",
            "-Atc",
            "SELECT 1 FROM pg_database WHERE datname='supportloop_test'",
        ],
        capture_output=True,
        text=True,
    ).stdout.strip()
    if not existing:
        call(
            [
                BIN / "createdb",
                "-p",
                "55432",
                "-h",
                config["socket"],
                "-U",
                "supportloop_local",
                "supportloop_test",
            ]
        )
    sys.path.insert(0, str(ROOT / "apps/api"))
    os.environ.update(environment())
    import psycopg

    with psycopg.connect(
        os.environ["DATABASE_URL"],
        sslmode="verify-full",
        sslrootcert=os.environ["PGSSLROOTCERT"],
    ) as db:
        for role in ("anon", "authenticated"):
            db.execute(
                f"DO $$ BEGIN IF NOT EXISTS(SELECT 1 FROM pg_roles WHERE rolname='{role}') THEN CREATE ROLE {role} NOLOGIN; END IF; END $$"
            )
        db.execute("CREATE SCHEMA IF NOT EXISTS extensions")
        db.execute("CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA extensions")
    call(
        [ROOT / ".venv/bin/python", ROOT / "scripts/phase-1/migrate.py"],
        env=environment(),
    )
    from supportloop.grounding import load_documents, publish, DIMENSIONS

    docs = load_documents(ROOT / "knowledge/policies.json")
    with psycopg.connect(
        os.environ["DATABASE_URL"],
        sslmode="verify-full",
        sslrootcert=os.environ["PGSSLROOTCERT"],
    ) as db:
        if (
            db.execute("SELECT count(*) FROM supportloop.knowledge_chunks").fetchone()[
                0
            ]
            == 0
        ):
            # Explicit synthetic basis vectors: exercise SQL/contracts, not model quality.
            vectors = {}
            for index, doc in enumerate(docs):
                vector = [0.0] * DIMENSIONS
                vector[index] = 1.0
                vectors[(doc.id, doc.version, doc.section)] = vector
            publish(db, docs, vectors)
        assert db.execute(
            "SELECT ssl FROM pg_stat_ssl WHERE pid=pg_backend_pid()"
        ).fetchone()[0]
    print(
        "Local disposable PostgreSQL ready: verified TLS, pgvector/pg_cron, migrations, synthetic corpus vectors. No live provider access."
    )


def start():
    status = subprocess.run(
        [str(BIN / "pg_ctl"), "-D", str(DATA), "status"], capture_output=True
    )
    if status.returncode:
        call([BIN / "pg_ctl", "-D", DATA, "-l", BASE / "server.log", "-w", "start"])


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "status"
    if command == "init":
        initialise()
    elif command == "start":
        start()
    elif command == "stop":
        call([BIN / "pg_ctl", "-D", DATA, "-w", "stop"])
    elif command == "run":
        if len(sys.argv) < 3:
            raise SystemExit("Specify the local command to run")
        call(sys.argv[2:], env=environment())
    else:
        call([BIN / "pg_ctl", "-D", DATA, "status"])
