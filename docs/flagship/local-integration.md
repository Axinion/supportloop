# Disposable local integration environment

Phase 02 resolves the restored checkout's database and digital speech blockers without touching Supabase, Render, billing or real provider quota. Everything below is local; do not substitute a connected project's URL. The harness never reads `.env` and explicitly shadows provider and Supabase credentials with empty values before the existing application's dotenv loader can run.

## Installed tools and provenance

This checkout uses PostgreSQL 17.12, pgvector 1.0.0, pg_cron 1.6.8, the existing checksum-pinned small English Vosk model, and Node 24.11.1. No application dependency or lockfile changed. Local build tools are ignored under `.local/`; no global Postgres service was installed. Supabase CLI 3.5.0 was used solely to generate the migration filename, without login or a remote connection.

| Tool/source | SHA-256 of downloaded archive |
| --- | --- |
| [PostgreSQL 17.12](https://ftp.postgresql.org/pub/source/v17.12/postgresql-17.12.tar.bz2) | `9cf136a703d8ee2f83465c43be4e9e8e7930c82b0bfba13be7e2537be769ac55` |
| [pgvector v1.0.0](https://github.com/pgvector/pgvector/archive/refs/tags/v1.0.0.tar.gz) | `4c51677b5620bce4544f06b34e354805ce05662be58927ae6119ce54c4d15952` |
| [pg_cron v1.6.8](https://github.com/citusdata/pg_cron/archive/refs/tags/v1.6.8.tar.gz) | `c19ab9bb35406c60fb51ecda993737c083850abe424acb6c1030439d00a1f8e4` |
| [Supabase CLI v3.5.0 darwin_arm64](https://github.com/supabase/cli/releases/tag/v3.5.0) | `cb2a3640d496c20ad376b4a7bae709c228ef22d95bd6860c9c250f0dd35ba282` |

The exact migration name `20261210041130_flagship_handoff.sql` came from `supabase --workdir .local/phase02/authoring migration new flagship_handoff`. Its UTC filename falls on December 10; the owner's phase approval/report date is December 9 in America/Chicago. No remote migration was applied.

To reproduce tools on this ARM64 Mac, download/extract the pinned archives to `.local/postgres`, compare `shasum -a 256` with this table, then build PostgreSQL from its extracted directory:

```sh
supportloop_root=/absolute/path/to/SupportLoop
./configure --prefix="$supportloop_root/.local/postgres/runtime" --without-icu --without-readline --with-openssl --with-includes=/opt/homebrew/opt/openssl@3/include --with-libraries=/opt/homebrew/opt/openssl@3/lib
make -j2
make install
```

Build each extension from its own extracted directory with `make PG_CONFIG="$supportloop_root/.local/postgres/runtime/bin/pg_config"`, then `make PG_CONFIG="$supportloop_root/.local/postgres/runtime/bin/pg_config" install`. This uses the already installed Apple command-line tools and Homebrew OpenSSL; adjust that prerequisite explicitly on another machine. These are source builds, not a mandatory Docker stack.

## Lifecycle and safeguards

From the repository root:

```sh
.venv/bin/python scripts/flagship/local-db.py init
.venv/bin/python scripts/flagship/local-db.py run .venv/bin/python scripts/phase-5/install-model.py
.venv/bin/python scripts/flagship/local-db.py run .venv/bin/python -m unittest discover -s apps/api/tests -v
.venv/bin/python scripts/flagship/local-db.py run .venv/bin/python scripts/flagship/local-db-status.py
```

`init` creates a new isolated cluster if absent, applies migrations only to `127.0.0.1:55432/supportloop_test`, and seeds the canonical 24 chunks with explicitly synthetic 768-dimensional basis vectors. These vectors exercise SQL, state and access contracts; they do **not** validate embedding quality or retrieval performance. Existing data is not reset or replaced. Tests deliberately alter disposable quota, expiry and schema state: finish the Python suite before using that same database for a browser journey.

The database listens only on loopback with SCRAM host authentication, rejects non-TLS host connections, and uses `verify-full` against a private local self-signed certificate. Its 30-day certificate is never installed in system trust. Credentials are generated under ignored `.local/postgres/` with mode 0600; the local-trust Unix socket is inside a mode-0700 private temporary directory. The disposable bootstrap role is a local superuser needed for extensions/migrations, and is not a production privilege recommendation. Ports 55432 and 48240 are task-specific; the harness fails rather than selecting a remote target.

Resource settings: `shared_buffers=32MB`, `work_mem=2MB`, `maintenance_work_mem=16MB`, 24 connections, four worker processes, two maximum cron jobs; build concurrency is two. This is a small local testing setup, not a hosted sizing claim. `.local/postgres` including source, binaries and data measured about 330 MiB; speech assets 68 MiB; Node toolchain 177 MiB. The recorded volume had 97 GiB available. One idle `ps` snapshot records resident pages only (API 7,584 KiB; Postgres process sum 12,720 KiB); compression, shared pages, model load and peak working set are not captured, so these values do not establish sustained 8 GB capacity or acoustic performance. See the raw resource evidence before drawing conclusions.

Start the already built frontend and API on one origin:

```sh
npm run build
.venv/bin/python scripts/flagship/local-db.py run .venv/bin/python -m uvicorn supportloop.main:app --app-dir apps/api --host 127.0.0.1 --port 48240 --ws websockets --ws-max-size 4096 --ws-max-queue 16 --no-proxy-headers --no-access-log
```

Open `http://127.0.0.1:48240/`. The model is deliberately unconfigured. Request a human handoff, explicitly enter the simulated agent role, and use Inbox; all of those operations work without a model. The API also serves `/?mode=fixture` without model calls. The existing Vite development proxy at 5174 remains useful for fixtures, but the isolated harness sets the allowed mutation origin to 48240; use the built same-origin page for integration and do not broaden production origin checks.

With the build frozen and the API running, execute `node scripts/flagship/phase-02-browser.mjs`. Chrome is expected at `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`. Avoid running another Vite build during browser tests because it replaces `dist`. The fixture and synthetic-SSE browser suites use separate harnesses and do not prove backend authorization.

Stop the API with Ctrl-C, then `.venv/bin/python scripts/flagship/local-db.py stop` when done. The harness does not delete data. Old local certificates or an occupied task port require explicit local maintenance rather than falling back to a remote database. Never check in `.local` credentials, binaries, database files or raw microphone audio.


## Phase 09 security prerequisite

After creating the project virtual environment, install the pinned packaging tools before application requirements:

```sh
.venv/bin/python -m pip install --only-binary=:all: -r apps/api/requirements-tooling.txt
.venv/bin/python -m pip install -r apps/api/requirements-dev.txt
.venv/bin/python -m pip check
```

The tested FastAPI/Starlette/python-dotenv security update and its exact contract compatibility are described in [the follow-up](phase-09-hardening.md). This does not upgrade a deployed or already-running API process; restart/deployment remain separate decisions. Do not repurpose the disposable integration harness for production.
