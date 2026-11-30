# Voice wire contract v1

Connect to `/api/sessions/:sessionId/voice` with the owning HttpOnly cookie and an exact allowed Origin after selecting voice mode. The server assigns a fresh database lease, input turn IDs and run IDs. A reconnect starts a new capture epoch and discards old partials/audio. One worker admits one recognizer; connection length is 60 seconds, idle frame timeout 20 seconds.

Input binary is unsigned epoch (four bytes, network order) followed by mono PCM16 little-endian at 16 kHz. Frames contain at most 1,600 samples / 100 ms. Stale epochs are dropped. Malformed or excessive input ends the connection. The browser resamples its actual AudioContext input rate.

Client JSON controls, each at most 1,024 characters:

- `{"type":"interrupt","epoch":1}` advances exactly one epoch and invalidates prior processing/audio. It does not undo a committed action.
- `{"type":"speak","runId":"<uuid>"}` requests the latest completed authorized run's approved answer. No arbitrary text is accepted. Each run is synthesized once per connection.
- `{"type":"metrics","runId":"<uuid>","values":{...}}` accepts only bounded client timing fields. These values cannot affect authorization or confirmation.
- `{"type":"end"}` ends this connection and releases its voice slot after cancelling/awaiting owned work. The browser sends it before closing so an intermediary delaying the WebSocket close frame cannot keep the recognizer occupied. It does not undo a committed action or affect another session.

Server JSON always has `type` and `epoch`. It can include:

- `ready`: canonical session, input sampleRate, maxSeconds, speechEngine.
- `transcript.partial`: replaceable turnId/text, not a persisted user message.
- `transcript.final`: committed turnId, runId, text, generation and run version.
- `event`: an existing discriminated RunEvent envelope with its own ordered sequence.
- `session`: canonical Session after state changes or completion.
- `audio.start`: runId, turnId, generation, version, sampleRate and measured synthesis preparation/duration.
- `audio.end`: runId, meaning transmission ended; browser playback may still be queued.
- `interrupted`: acknowledgment of the new epoch.
- `error`: fixed safe detail and text recovery path.

Output binary has a 24-byte header: epoch uint32, run UUID bytes16, sequence uint32, all header integers in network order. Remaining bytes are PCM16 little-endian at audio.start's rate. Payload is at most 3,200 bytes. The browser requires exact epoch/run/sequence, converts samples, schedules Web Audio sources and clears all queued sources on interruption.

Model-generated support prose is not sent to TTS. New voice turns that do not match a supported policy/tool topic produce a deterministic repeat request. Policy/tool speech is rechecked against current visibility, source version and session lease before synthesis and again before delivery. Voice identity codes and action confirmations use dedicated visible controls.

Raw microphone bytes never enter Postgres, disk artifacts, model prompts or trace records. Final recognized text is persisted like chat. Audio metrics live in runs.voice_metrics; browser timing fields remain explicitly client reported.
