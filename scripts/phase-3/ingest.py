"""Validate first, embed changed chunks, then atomically replace the canonical corpus."""

import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps/api"))
from supportloop.database import make_pool  # noqa: E402
from supportloop.grounding import (  # noqa: E402
    load_documents,
    embed,
    publish,
)  # noqa: E402


async def main():
    docs = load_documents(ROOT / "knowledge/policies.json")
    pool = make_pool()
    pool.open()
    try:
        with pool.connection() as db:
            old = {
                (r["id"], r["version"], r["section"]): r
                for r in db.execute(
                    "SELECT * FROM supportloop.knowledge_chunks"
                ).fetchall()
            }
        changed = [
            d
            for d in docs
            if (d.id, d.version, d.section) not in old
            or old[(d.id, d.version, d.section)]["checksum"] != d.checksum()
        ]
        vectors = (
            await embed(
                pool,
                [
                    d.title + "\n" + d.section + "\n" + d.keywords + "\n" + d.text
                    for d in changed
                ],
                "RETRIEVAL_DOCUMENT",
            )
            if changed
            else []
        )
        bykey = {
            (d.id, d.version, d.section): (
                vectors[changed.index(d)]
                if d in changed
                else old[(d.id, d.version, d.section)]["embedding"]
            )
            for d in docs
        }
        with pool.connection() as db:
            publish(db, docs, bykey)
        print(
            f"Published {len(docs)} canonical chunks; embedded {len(changed)} changed chunks."
        )
    finally:
        pool.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as exc:
        sys.exit(
            f"Ingestion failed ({type(exc).__name__}); no partial corpus publication."
        )
