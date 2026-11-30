"""Disposable transport service. The optional microphone page is loopback-only."""
import asyncio
import json
import os
from pathlib import Path
from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, StreamingResponse

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
here = Path(__file__).parent
model = None
voice_slot = asyncio.Lock()


@app.post("/probe/events")
async def events():
    async def sequence():
        for i in range(3):
            yield f"id: {i}\ndata: {i}\n\n"
            await asyncio.sleep(.25)
    return StreamingResponse(sequence(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-store, no-transform", "X-Accel-Buffering": "no"})


@app.websocket("/probe/ws")
async def echo(ws: WebSocket):
    await ws.accept()
    try:
        async with asyncio.timeout(5):
            if await ws.receive_text() == "ping":
                await ws.send_text("pong")
    except (TimeoutError, WebSocketDisconnect):
        return
    await ws.close()


def local_voice(request):
    return (os.environ.get("VOSK_MODEL_PATH") and os.environ.get("PROBE_REPLY_WAV")
            and request.client.host in ("127.0.0.1", "::1")
            and request.url.hostname in ("localhost", "127.0.0.1", "::1"))


@app.get("/voice/{asset}")
async def asset(asset: str, request: Request):
    if not local_voice(request):
        raise HTTPException(404)
    files = {"index.html": here / "voice.html", "capture.js": here / "capture.js",
             "reply.wav": os.environ["PROBE_REPLY_WAV"]}
    if asset not in files:
        raise HTTPException(404)
    return FileResponse(files[asset])


@app.websocket("/voice")
async def voice(ws: WebSocket):
    global model
    if (not local_voice(ws) or urlparse(ws.headers.get("origin", "")).netloc != ws.url.netloc
            or voice_slot.locked()):
        await ws.close(code=1008)
        return
    async with voice_slot:
        await ws.accept()
        try:
            from vosk import Model, KaldiRecognizer, SetLogLevel
            SetLogLevel(-1)
            if model is None:
                model = await asyncio.to_thread(Model, os.environ["VOSK_MODEL_PATH"])
            recognizer = KaldiRecognizer(model, 16000)
            await ws.send_json({"state": "ready"})
            async with asyncio.timeout(60):
                while True:
                    data = await ws.receive_bytes()
                    if not 0 < len(data) <= 4096 or len(data) % 2:
                        await ws.close(code=1003)
                        return
                    final = await asyncio.to_thread(recognizer.AcceptWaveform, data)
                    result = json.loads(recognizer.Result() if final else recognizer.PartialResult())
                    value = result.get("text" if final else "partial")
                    if value:
                        await ws.send_json({"kind": "final" if final else "partial", "text": value})
        except WebSocketDisconnect:
            pass
        except TimeoutError:
            await ws.close(code=1000)
