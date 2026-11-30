"""Small, bounded requests. Only allowlisted metrics and synthetic IDs reach stdout."""
import argparse
import json
import math
import os
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from dotenv import load_dotenv

class ProbeError(Exception):
    pass


def require(condition, message):
    if not condition:
        raise ProbeError(message)


def call(model, method, payload, stream=False):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:{method}"
    request = httpx.Request("POST", url, params={"alt": "sse"} if stream else {},
                            json=payload, headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]})
    response = client.send(request, stream=stream)
    if not response.is_success:
        response.close()
        raise ProbeError(f"Provider HTTP {response.status_code}")
    return response


def content(text):
    return {"role": "user", "parts": [{"text": text}]}


def parts(event):
    return event.get("candidates", [{}])[0].get("content", {}).get("parts", [])


def text_probe(model):
    start = time.monotonic()
    response = call(model, "streamGenerateContent", {
        "contents": [content("Write twelve short numbered tips about sorting fictional support tickets.")],
        "generationConfig": {"maxOutputTokens": 512}
    }, stream=True)
    arrivals = []
    usage = {}
    finished = None
    try:
        for line in response.iter_lines():
            if not line.startswith("data:"):
                continue
            event = json.loads(line[5:].strip())
            if any(p.get("text") and not p.get("thought") for p in parts(event)):
                arrivals.append(round(1000 * (time.monotonic() - start)))
            finished = event.get("candidates", [{}])[0].get("finishReason", finished)
            usage.update({k: v for k, v in event.get("usageMetadata", {}).items()
                          if k in ("promptTokenCount", "candidatesTokenCount", "totalTokenCount")})
    finally:
        response.close()
    print(json.dumps(dict(model=model, deltaMs=arrivals, totalMs=round((time.monotonic()-start)*1000),
                          finish=finished, usage=usage or "unavailable")))
    require(len(arrivals) >= 2 and arrivals[-1] > arrivals[0] and finished in ("STOP", "MAX_TOKENS"),
            "Incremental text delivery was not demonstrated")


def tool_probe(model):
    query = content("Use lookup_tier for DEMO-01. Then reply with its receipt code.")
    tools = [{"functionDeclarations": [{"name": "lookup_tier", "description": "Get a fictional tier",
              "parameters": {"type": "OBJECT", "properties": {"customer": {"type": "STRING"}},
                             "required": ["customer"]}}]}]
    payload = {"contents": [query], "tools": tools, "generationConfig": {"maxOutputTokens": 256},
               "toolConfig": {"functionCallingConfig": {"mode": "ANY"}}}
    result = call(model, "generateContent", payload).json()
    turn = result["candidates"][0]["content"]  # replay intact, including opaque thought signatures
    calls = [p["functionCall"] for p in turn["parts"] if "functionCall" in p]
    require(len(calls) == 1 and calls[0]["name"] == "lookup_tier"
            and calls[0]["args"] == {"customer": "DEMO-01"}, "Unexpected structured tool request")
    fc = calls[0]
    reply = {"name": fc["name"], "response": {"tier": "Pro", "receipt": "MAPLE-736"}}
    if "id" in fc:
        reply["id"] = fc["id"]
    payload["contents"] += [turn, {"role": "user", "parts": [{"functionResponse": reply}]}]
    payload["toolConfig"]["functionCallingConfig"]["mode"] = "NONE"
    answer = call(model, "generateContent", payload).json()
    require(any("MAPLE-736" in p.get("text", "") for p in parts(answer) if not p.get("thought")),
            "Synthetic result was not reflected in the answer")
    print(json.dumps(dict(model=model, tool=fc["name"], receiptMatched=True)))


def vector_probe(model):
    import psycopg
    require(os.environ.get("SUPABASE_FREE_CONFIRMED") == "yes" and os.environ.get("DATABASE_URL"),
            "Missing Free demo database confirmation or DATABASE_URL")
    require(urlsplit(os.environ["DATABASE_URL"]).scheme in ("postgres", "postgresql"),
            "DATABASE_URL must be a Postgres connection URI from Connect > Session pooler")
    corpus = json.loads(Path(__file__).with_name("corpus.json").read_text())
    def embed(text, task):
        result = call(model, "embedContent", {"content": content(text), "taskType": task,
                                              "outputDimensionality": 768}).json()["embedding"]["values"]
        require(len(result) == 768 and all(math.isfinite(x) for x in result), "Invalid embedding")
        return json.dumps(result)
    with psycopg.connect(os.environ["DATABASE_URL"], sslmode="verify-full",
                         sslrootcert=os.environ.get("PGSSLROOTCERT") or "system", connect_timeout=8) as db:
        with db.cursor() as cur:
            cur.execute("SET LOCAL statement_timeout='5s'")
            cur.execute("SET LOCAL search_path TO pg_temp, extensions, public")
            cur.execute("CREATE TEMP TABLE passages (id text, version int, section text, tier text, embedding vector(768)) ON COMMIT DROP")
            for row in corpus:
                cur.execute("INSERT INTO passages VALUES (%s,%s,%s,%s,%s::vector)",
                            (row["id"], row["version"], row["section"], row["tier"], embed(row["text"], "RETRIEVAL_DOCUMENT")))
            q = embed("I cancelled, then was billed. Can I get my money back?", "RETRIEVAL_QUERY")
            cur.execute("""SELECT id,version,section,1-(embedding <=> %s::vector) AS score
                           FROM passages WHERE tier = 'public' ORDER BY score DESC""", (q,))
            rows = cur.fetchall()
            print(json.dumps(dict(model=model, dimensions=768, matches=rows)))
            require(rows[0][0] == "BILL-1", "Expected BILL-1 as first public passage")


if __name__ == "__main__":
    load_dotenv(Path(__file__).resolve().parents[2] / ".env", override=False, interpolate=False)
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["text", "tool", "vector"])
    mode = parser.parse_args().mode
    try:
        require(os.environ.get("GEMINI_FREE_CONFIRMED") == "yes" and os.environ.get("GEMINI_API_KEY"),
                "Missing Gemini free-tier confirmation or GEMINI_API_KEY")
        vector = mode == "vector"
        expected = "gemini-embedding-001" if vector else "gemini-3.1-flash-lite"
        model = os.getenv("GEMINI_EMBED_MODEL" if vector else "GEMINI_TEXT_MODEL") or expected
        require(model == expected, "Review pricing and input compatibility before changing model IDs")
        with httpx.Client(timeout=25) as client:
            {"text": text_probe, "tool": tool_probe, "vector": vector_probe}[mode](model)
    except ProbeError as exc:
        sys.exit(str(exc))
    except Exception as exc:
        # External exception text can include a connection string or a rendered request.
        sys.exit(f"Probe failed ({type(exc).__name__})")
