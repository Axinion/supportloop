"""Read-only safe operational snapshot: no connection strings or user records."""

import json
import sys
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps/api"))
from supportloop.database import make_pool  # noqa: E402


def main():
    pool = make_pool()
    pool.open()
    try:
        with pool.connection() as db:
            snapshot = dict(
                checked_at=datetime.now(timezone.utc).isoformat(),
                migrations=[
                    r["name"]
                    for r in db.execute(
                        "SELECT name FROM supabase_migrations.schema_migrations ORDER BY version"
                    ).fetchall()
                ],
                browser_schema_access=db.execute(
                    "SELECT has_schema_privilege('anon','supportloop','USAGE') OR has_schema_privilege('authenticated','supportloop','USAGE') AS allowed"
                ).fetchone()["allowed"],
                dispatch_tables=db.execute(
                    "SELECT tablename,rowsecurity FROM pg_tables WHERE schemaname='supportloop' AND tablename LIKE 'dispatch_%' ORDER BY tablename"
                ).fetchall(),
                browser_reservation_execute=db.execute(
                    "SELECT has_function_privilege('anon','supportloop.reserve_dispatch(text,integer,integer,integer,timestamptz)','EXECUTE') OR has_function_privilege('authenticated','supportloop.reserve_dispatch(text,integer,integer,integer,timestamptz)','EXECUTE') AS allowed"
                ).fetchone()["allowed"],
                browser_cleanup_execute=db.execute(
                    "SELECT has_function_privilege('anon','supportloop.cleanup_expired(integer)','EXECUTE') OR has_function_privilege('authenticated','supportloop.cleanup_expired(integer)','EXECUTE') AS allowed"
                ).fetchone()["allowed"],
                cleanup_job=db.execute(
                    "SELECT jobname,schedule,active FROM cron.job WHERE jobname='supportloop-retention'"
                ).fetchone(),
                cleanup_last_execution=db.execute(
                    "SELECT r.status,r.start_time,r.end_time FROM cron.job_run_details r JOIN cron.job j ON j.jobid=r.jobid WHERE j.jobname='supportloop-retention' ORDER BY r.start_time DESC LIMIT 1"
                ).fetchone(),
                combined_usage=db.execute(
                    "SELECT day,total_calls,text_calls,embedding_calls,embedding_items_known,legacy_embedding_calls FROM supportloop.dispatch_budget WHERE day=(now() AT TIME ZONE 'America/Los_Angeles')::date"
                ).fetchone(),
            )
        (ROOT / "docs/phase-6/operational-verification.json").write_text(
            json.dumps(snapshot, default=str, indent=2) + "\n"
        )
        print("Saved safe operational snapshot.")
    finally:
        pool.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"Status check failed ({type(exc).__name__}).")
