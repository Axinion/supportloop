"""Apply checked-in migrations once, using the Supabase migration ledger."""

import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "apps/api"))
from supportloop.database import make_pool  # noqa: E402


def normalize(sql):
    return re.sub(r"\s+", " ", sql).strip(" ;")


def main():
    pool = make_pool()
    pool.open()
    try:
        with pool.connection() as db:
            db.execute("SELECT pg_advisory_xact_lock(904801)")
            db.execute("CREATE SCHEMA IF NOT EXISTS supabase_migrations")
            db.execute("""CREATE TABLE IF NOT EXISTS supabase_migrations.schema_migrations (
                version text PRIMARY KEY, statements text[], name text)""")
            for path in sorted((root / "db/migrations").glob("*.sql")):
                version, name = path.stem.split("_", 1)
                sql = path.read_text()
                existing = db.execute(
                    "SELECT statements FROM supabase_migrations.schema_migrations WHERE version=%s OR name=%s",
                    (version, name),
                ).fetchone()
                if existing:
                    if normalize(";\n".join(existing["statements"])) != normalize(sql):
                        raise RuntimeError(
                            "An applied migration differs from the checked-in SQL"
                        )
                    print(f"Already applied: {name}")
                    continue
                db.execute(sql, prepare=False)
                db.execute(
                    "INSERT INTO supabase_migrations.schema_migrations(version,statements,name) VALUES (%s,%s,%s)",
                    (version, [sql], name),
                )
                print(f"Applied: {name}")
    finally:
        pool.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(
            f"Migration failed ({type(exc).__name__}). Check database access and migration history."
        )
