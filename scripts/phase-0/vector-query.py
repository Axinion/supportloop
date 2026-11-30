"""Prepare a read-only pgvector query for execution through the connected Supabase tool."""
import json
import math
import os
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env", override=False, interpolate=False)


def literal(value):
    return "'" + value.replace("'", "''") + "'"


def embed(client, text, task):
    response = client.post(
        "https://generativelanguage.googleapis.com/v1beta/models/gemini-embedding-001:embedContent",
        headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
        json={"content": {"parts": [{"text": text}]}, "taskType": task, "outputDimensionality": 768},
    )
    if not response.is_success:
        raise RuntimeError(f"Embedding HTTP {response.status_code}")
    values = response.json()["embedding"]["values"]
    if len(values) != 768 or not all(math.isfinite(x) for x in values):
        raise RuntimeError("Invalid embedding")
    return literal(json.dumps(values)) + "::extensions.vector(768)"


def main():
    if os.getenv("GEMINI_FREE_CONFIRMED") != "yes" or not os.getenv("GEMINI_API_KEY"):
        raise RuntimeError("Missing Gemini Free confirmation or key")
    if os.getenv("SUPABASE_FREE_CONFIRMED") != "yes":
        raise RuntimeError("Missing Supabase Free confirmation")
    corpus = json.loads(Path(__file__).with_name("corpus.json").read_text())
    with httpx.Client(timeout=25) as client:
        rows = []
        for row in corpus:
            fields = [literal(row["id"]), str(row["version"]), literal(row["section"]), literal(row["tier"])]
            fields.append(embed(client, row["text"], "RETRIEVAL_DOCUMENT"))
            rows.append("(" + ", ".join(fields) + ")")
        query = embed(client, "I cancelled, then was billed. Can I get my money back?", "RETRIEVAL_QUERY")
    sql = """WITH passages(id, version, section, tier, embedding) AS (VALUES
""" + ",\n".join(rows) + """
), question(embedding) AS (VALUES (""" + query + """))
SELECT id, version, section, round((1 - (p.embedding OPERATOR(extensions.<=>) q.embedding))::numeric, 6) AS cosine_similarity
FROM passages p CROSS JOIN question q
WHERE tier = 'public'
ORDER BY cosine_similarity DESC;
"""
    Path(sys.argv[1]).write_text(sql)
    print(json.dumps({"documents": len(rows), "dimensions": 768, "model": "gemini-embedding-001"}))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"Vector query preparation failed ({type(exc).__name__})")
