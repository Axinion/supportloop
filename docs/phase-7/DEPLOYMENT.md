# Publish the prepared SupportLoop app

Status on November 30, 2026: local source, evaluation and a Render Free configuration are prepared. GitHub CLI and Render Dashboard access are verified after owner sign-in/authorization; the new private repository is Axinion/supportloop. The existing Hobby workspace shows no card on file and available free allowances. The reviewed 150-file source was pushed to the private repository and verified against every remote Git blob. One Free Docker service is being prepared; the owner has been asked to approve transfer of the existing DATABASE_URL and GEMINI_API_KEY through Render’s environment import. No local Docker/Podman runtime is available. No public URL or deployed pass is claimed.

## Smallest remaining setup

Both plugins are installed; action tools remain unavailable in this chat, so publication uses the verified GitHub CLI and Render Dashboard sessions. The owner completed browser sign-in and approved GitHub CLI authorization. Keep passwords and verification codes in the sites, never in chat. If using plugin tools instead, OpenAI's [installation instructions](https://learn.chatgpt.com/docs/plugins#install-and-use-a-plugin) recommend starting a new chat after installation; do not create a new chat automatically. GitHub needs access to a new private `supportloop` repository or a specific existing repository you choose. Render needs access to its free workspace and that repository. Once connected, the agent can inspect account/repository/workspace state, publish the reviewed secret-free source, create one Free web service and run the hosted checks. A connection alone is not evidence that a deployment exists.

Keep $0 in new spending: confirm the Render workspace has no payment method that permits overages, or an effective zero spend/usage control for every billable category before building. Keep one Free service and no paid disk/database/worker. The current [Render Free documentation](https://render.com/docs/free) says bandwidth/build overages can be billed when a payment method exists; no payment method leads to suspension instead. Included workspace hours/build/bandwidth are shared with other apps. The app's request quotas cannot enforce a Render billing ceiling. Gemini must remain the owner-confirmed unbilled Free project, and Supabase must remain Free. Never activate billing or accept a paid upgrade to complete this demo.

An alternative is to publish the source yourself using the reviewed archive and perform the dashboard steps below. Do not paste credentials into this chat, the repository, a command argument, screenshots or a frontend environment variable.

## Reviewable source

Run `.venv/bin/python scripts/phase-7/package-source.py` to produce `artifacts/supportloop-source.zip` and `artifacts/source-manifest.json`. The manifest lists file checksums and the ZIP SHA-256. Packaging uses an allowlist and rejects known live credential values, private environment files, caches, local runtime/model/audio assets and Git metadata. It does not initialize Git, push, create a paid resource or publish anything. The archive includes source, fixtures, migrations, lockfile, checks and documentation; `npm ci` builds assets afresh.

For an empty private GitHub repository, upload the reviewed source or push from the extracted folder. Check `.env` and `.local` are absent before adding files. Do not force-push or overwrite an existing repository. The absence of account access is the remaining setup gate, not an instruction to add credentials to source.

## Render dashboard path

1. Open the [Render dashboard](https://dashboard.render.com/), choose **New → Web Service**, then connect the private repository.
2. Select **Docker** runtime and the root `Dockerfile`. Use one **Free** instance. Choose the intended region; proximity to the Supabase project may reduce database round trips. Do not select a paid disk, extra worker or Render database.
3. Supply server-only settings through Render's secret environment UI: `DATABASE_URL` from the prepared Supabase Session pooler and `GEMINI_API_KEY` from the existing Free project. Set `GEMINI_FREE_CONFIRMED=yes` only while that key/project is still unbilled and eligible.
4. Use the checked-in `render.yaml` values for `APP_ENV=production`, text model `gemini-3.1-flash-lite`, embedding model `gemini-embedding-001`, `MODEL_REQUESTS_PER_DAY=100`, `ENABLE_DEMO_FAILURES=no` and the bundled CA path. `APP_ORIGIN` can use Render's automatic `RENDER_EXTERNAL_URL` fallback; if explicitly supplied, use the exact final HTTPS origin without a trailing path. Never enable public demo failure controls in production.
5. Health-check `/health`; verify `/ready` separately. The image runs one worker, bounded WebSockets and conservative proxy-header handling. Automatic deploys are off in the Blueprint (`autoDeployTrigger: "off"`) to avoid unreviewed rebuilds. Use a manual deploy after reviewing source and the workspace's free allowance. A Blueprint can prompt `sync:false` secrets only during initial creation; existing services require secret variables to be added manually. [Blueprint reference](https://render.com/docs/blueprint-spec).
6. Watch the actual build. It downloads the pinned Vosk model from its official source, verifies 14 file checksums and runs `scripts/phase-7/check-linux-runtime.py` as the unprivileged app user. The output reports Linux model load, actual nonzero eSpeak PCM and peak RSS. This is an asset smoke, not proof of simultaneous hosted ASR/API capacity. A failed check stops the build.
7. Open the returned HTTPS URL only after the deployment reports success. Record the URL, build identifier and measured acceptance results. Do not replace missing hosted evidence with localhost screenshots.

## Database setup and seeds

The current project already has eight checked-in migrations applied, 24 policy sections and the explicitly owner-approved retention schedule. A read-only status check is `python scripts/phase-7/status.py`. No new schema migration is required by Phase 7. Keep applied SQL immutable.

A fresh project needs verified TLS Session-pooler credentials and the same private schema privileges. The migration set includes permanent recurring retention; apply it only with the project's owner's approval of that policy. Run `scripts/phase-1/migrate.py`, then `scripts/phase-3/ingest.py` with the verified Free embedding configuration. Ingestion consumes shared budget only for changed documents. Confirm public/restricted visibility and exact corpus checksums. Fixture snapshots are created on demand per session; there are no real customer seeds.

For hosted walkthrough and digital voice probes, set `TEST_BASE_URL` to the verified HTTPS origin and `TEST_OUTPUT_DIRECTORY` to a new evidence directory (for example, `docs/phase-7/hosted/run-1`). HTTPS walkthroughs use normal exact confirmation plus duplicate replay; they never enable or request the development-only lost-response injection. Both hosted probes refuse to overwrite existing evidence before opening a network/database connection. The original local failure-injection evidence remains unchanged.

## Hosted acceptance gate

| Check | Required evidence |
| --- | --- |
| Origin/cookies | Exact HTTPS origin, Secure/HttpOnly/SameSite cookie, cross-owner 404 and rejected foreign mutation/voice Origins |
| SSE | Incremental model/released events, contiguous cursor replay after disconnect, no duplicate saved message, exact-run Stop |
| Account actions | D01 exact USD29/I01 with explicit confirmation; repeated/lost response returns one receipt; D02/D05 review; D04 blocked |
| Grounding | Public source opener, Starter restricted source denied, unknown-topic clarification, private excerpts absent from foreign traces/replay/audio |
| Voice | Actual Linux Vosk/eSpeak, real microphone grant/denial, intelligibility, interruption, cleanup, explicit reconnect with shared memory, no old audio replay |
| Capacity | CPU/RSS/backlog with one recognizer plus HTTP; reject overload without overspending; no unexplained out-of-memory restart |
| Cold start | Separately record first request after actual idle spin-down and a warm request; preserve request ID/draft and safe retry guidance |
| Recovery | Lost action response, stale lease/process loss, provider limits, database outage/readiness, approved Cron schedule and last success |
| Spend/retention | Free/no-overage controls verified in each account; no unwanted resource; private cleanup active and receipt expiry semantics clear |

Render documents idle spin-down after 15 minutes and a wake-up that can take about a minute. [Free-service behavior](https://render.com/docs/free). Those are platform descriptions, not measurements of this app. A paused Supabase project must be restored in its dashboard before `/ready` can pass; keep `/health` as liveness so storage downtime is not disguised as a successful data check. Do not add a paid keep-alive service or artificial traffic to evade idle behavior.

## Local/container commands

Use Node24 and Python3.11; README has environment installation. A typical local launch is:

```sh
npm ci
npm run build
.venv/bin/python -m uvicorn supportloop.main:app --app-dir apps/api --host 127.0.0.1 --port 48240 --workers 1 --ws websockets --ws-max-size 4096 --ws-max-queue 16 --no-proxy-headers --no-access-log
```

When Docker is available, `docker build -t supportloop:phase7 .` executes the Linux asset check. To inspect it separately: `docker run --rm supportloop:phase7 python scripts/phase-7/check-linux-runtime.py`. These commands do not call a provider or need secrets. Real server acceptance still needs the existing private runtime environment through the host's secret mechanism. Docker/container execution has not been tested on this Mac.

Stop the local server with Ctrl-C after tests; delete only disposable owned test sessions. Supabase Cron continues independently. Removing a hosted service or disabling the approved Cron schedule changes live behavior and is outside ordinary local teardown.
