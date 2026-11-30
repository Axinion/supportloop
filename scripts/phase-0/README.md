# Phase 0 probes

Run commands from the project root. These are disposable fixtures. Only the transport routes are intended for an authorized host. The microphone page is loopback-only and the server holds audio in memory.

## Local environment

Use Python 3.11 and Node 22+ with built-in WebSocket. This Mac already has Python and Node. For an isolated install:

```sh
python3 -m venv .venv
.venv/bin/pip install -r scripts/phase-0/requirements.txt
cp -n .env.example .env
chmod 600 .env
```

Edit the ignored `.env` in a local editor. The Python probes load this file without shell expansion. Existing exported variables take precedence, so use a fresh terminal if it already points at another project.

## Live text, tool and vector

1. In AI Studio select a project whose billing tier is **Free** with no linked billing account. Check active RPM, TPM and RPD for the two model IDs in the example. Set `GEMINI_API_KEY` and `GEMINI_FREE_CONFIRMED=yes` locally. If either operation requires billing, stop that probe. [Projects](https://aistudio.google.com/projects) · [Quotas](https://aistudio.google.com/rate-limit)
2. For retrieval, select a dedicated demo project in a **Free** Supabase organization. Enable the `vector` extension in Database → Extensions. Copy the **Session pooler** URI from **Connect**, replace the password placeholder with the URL-encoded database password, and set `DATABASE_URL` and `SUPABASE_FREE_CONFIRMED=yes`. If needed, set `PGSSLROOTCERT` to the path of the CA from project settings. TLS certificate and hostname verification stay enabled. No service-role JWT is needed. [Supabase connection guide](https://supabase.com/docs/guides/database/connecting-to-postgres)
3. Run each mode separately. Each execution is bounded to one stream, two tool-round-trip requests, or four embeddings against three source records and a query. The vector probe uses one connection and a transaction-local temporary table. Confirm no real records or credentials appear in saved evidence.

```sh
.venv/bin/python scripts/phase-0/provider.py text
```

Replace the final argument with `tool` or `vector`. A single text chunk is inconclusive. The tool check requires the model to use a receipt available only in the synthetic tool result. The vector check expects BILL-1, with the restricted contract excluded.

## Local or hosted transport

```sh
.venv/bin/python -m uvicorn probe_server:app --app-dir scripts/phase-0 --host 127.0.0.1 --port 48236 --ws websockets --no-access-log
# Another terminal
PHASE0_BASE_URL=http://127.0.0.1:48236 node scripts/phase-0/transport.mjs
```

The client checks three ordered, separately arriving SSE events, aborts a second stream at the reader, and checks a bounded WebSocket echo. Ctrl-C stops the server. For a public test, first identify an authorized deployment or authorize publishing these two routes. Render configuration: one **Free** Python web service in a no-card Hobby workspace, repository root, Python 3.11, build `pip install fastapi==0.115.14 uvicorn==0.35.0 websockets==16.0`, start `python -m uvicorn probe_server:app --app-dir scripts/phase-0 --host 0.0.0.0 --port "$PORT" --ws websockets --ws-max-size 4096 --limit-concurrency 8 --no-access-log`. No secrets, voice variables or database required for this service. Use a service that has the matching routes. Run `node --env-file=.env scripts/phase-0/transport.mjs` with `PHASE0_BASE_URL` set to its HTTPS origin. Record first request after genuine idle and a warm repeat. Record DNS/TLS, route or proxy failures separately from a model failure.

## Local voice with a physical microphone

Download and unpack [the 40 MB English Vosk model](https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip) outside the repo. The existing test copy on this Mac is at `/private/tmp/supportloop-phase0-model/vosk-model-small-en-us-0.15` while temporary storage lasts. Use an active audio device and a fixed synthetic reply long enough to interrupt:

```sh
export VOSK_MODEL_PATH=/private/tmp/supportloop-phase0-model/vosk-model-small-en-us-0.15
export PROBE_REPLY_WAV=/tmp/supportloop-reply.wav
say -o "$PROBE_REPLY_WAV" --file-format=WAVE --data-format=LEI16@16000 'This is a simulated support reply. You can interrupt this sentence to ask a second question about your fictional subscription.'
# On Linux with eSpeak NG installed, use instead:
# espeak-ng -w "$PROBE_REPLY_WAV" 'This is a simulated support reply. You can interrupt this sentence to ask a second question about your fictional subscription.'
.venv/bin/python -m uvicorn probe_server:app --app-dir scripts/phase-0 --host 127.0.0.1 --port 48236 --ws websockets --ws-max-size 4096 --no-access-log
```

For the already prepared Mac, the single launch command at the end of this section reuses the existing model and WAV.

Open [the local audio page](http://127.0.0.1:48236/voice/index.html). Click **Start microphone**, allow it, wait for **Listening**, then say “Please check my account” and pause. Check the moving input meter, partial text, final transcript, audible fixed reply and output meter. While it speaks, say “What about my contract?” Check playback stops on speech and a new final transcript appears. Click **Stop**, confirm the browser releases the microphone, then stop the server. Repeat with speakers to check echo. Record browser, OS, audio device, observed errors and interruption timing if measured. This page isolates speech capture and playback. Agent synthesis, memory, policy validation and run-version cancellation come later.

For a deterministic browser check with no physical device, visit [the synthetic input variant](http://127.0.0.1:48236/voice/index.html?input=fixture) and press **Start synthetic input**. It sends the fixture waveform and silence through the same worklet and recognition service. This measures the digital signal path only.

On the prepared Mac, the dependencies are already in `.venv` and the two temporary audio paths are in `.env`. Start with this single command while those files exist:

```sh
.venv/bin/python -m uvicorn probe_server:app --app-dir scripts/phase-0 --env-file .env --host 127.0.0.1 --port 48236 --ws websockets --ws-max-size 4096 --no-access-log
```

## Connected Supabase verification

The Supabase connection can run the vector search without a local database password. On November 28 the project was confirmed healthy on a Free organization. Migration `enable_pgvector_for_supportloop` enabled `vector` 0.8.2 in `extensions`.

Prepare a fresh read-only SQL statement with real document/query embeddings:

```sh
.venv/bin/python scripts/phase-0/vector-query.py /tmp/supportloop-vector-check.sql
```

Run the generated statement through the connected Supabase SQL tool against the selected demo project. It uses a VALUES CTE, filters to public passages, and returns source/version/section and cosine similarity. It creates no policy tables or durable corpus. Expected first source is BILL-1. This verifies the provider and vector operator path. The application still needs its own Postgres connection URI and a persistent ingestion check. The correct HTTPS API address is stored in `SUPABASE_URL`.

## Verified application database connection • November 29

The owner's Session pooler URI passed the full `provider.py vector` probe. Use the bundled public `scripts/phase-0/supabase-prod-ca-2021.crt` as `PGSSLROOTCERT`. The prepared private environment has an absolute path to it. Set the corresponding readable path on each deployment. This CA came from the URL in [Supabase's official Studio configuration](https://github.com/supabase/supabase/blob/master/apps/studio/hooks/custom-content/custom-content.json). Certificate and hostname verification remain enabled.

The successful probe inserts three real document embeddings into a temporary table, queries the question embedding with a visibility filter and drops the table at transaction commit. It verifies login, TLS, vector storage and retrieval. Durable ingestion belongs to the application phases.
