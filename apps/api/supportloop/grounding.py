"""Permission-filtered hybrid retrieval and deterministic extractive verification.

Policy text never goes through a generative model. Only exact canonical passages
can be released, after current-version, access and date checks under the run lock.
"""

import hashlib
import json
import math
import os
import re
from datetime import date

import httpx
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .provider import ProviderFailure, redact

EMBED_MODEL = "gemini-embedding-001"
CORPUS_VERSION = "loopdesk-2026-11-v1"
DIMENSIONS = 768
FIXTURE_DATE = date(2026, 11, 28)


class Document(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(pattern=r"^[A-Z][A-Z0-9-]+$")
    version: int = Field(gt=0)
    title: str = Field(min_length=1, max_length=160)
    section: str = Field(min_length=1, max_length=160)
    topic: str = Field(min_length=1, max_length=50)
    tier: str = Field(pattern=r"^(public|Pro|Enterprise)$")
    effective_from: date
    effective_to: date | None
    precedence: int = Field(ge=0, le=100)
    text: str = Field(min_length=10, max_length=1600)
    keywords: str = Field(min_length=1, max_length=500)

    @model_validator(mode="after")
    def interval(self):
        if self.effective_to and self.effective_to <= self.effective_from:
            raise ValueError("Invalid effective interval")
        return self

    def checksum(self):
        return hashlib.sha256(self.model_dump_json().encode()).hexdigest()


def load_documents(path):
    docs = [Document.model_validate(row) for row in json.loads(path.read_text())]
    keys = [(d.id, d.version, d.section) for d in docs]
    if not docs or len(keys) != len(set(keys)):
        raise ValueError("Empty or duplicate corpus")
    return docs


async def embed(pool, texts, task):
    if not os.getenv("GEMINI_API_KEY") or os.getenv("GEMINI_FREE_CONFIRMED") != "yes":
        raise ProviderFailure("configuration")
    if (
        not texts
        or len(texts) > 32
        or task not in ("RETRIEVAL_QUERY", "RETRIEVAL_DOCUMENT")
    ):
        raise ValueError("Embedding bounds")
    # Reservations survive errors. No automatic retries or paid fallback.
    with pool.connection() as db:
        from .resilience import reserve_dispatch

        if not reserve_dispatch(db, "embedding", items=len(texts)):
            raise ProviderFailure("quota")
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{EMBED_MODEL}:batchEmbedContents",
                headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
                json={
                    "requests": [
                        {
                            "model": f"models/{EMBED_MODEL}",
                            "content": {"parts": [{"text": redact(t[:2500])}]},
                            "taskType": task,
                            "outputDimensionality": DIMENSIONS,
                        }
                        for t in texts
                    ]
                },
            )
        if response.status_code == 429:
            raise ProviderFailure("rate_limit")
        if not response.is_success:
            raise ProviderFailure("unavailable")
        vectors = [r["values"] for r in response.json()["embeddings"]]
        if len(vectors) != len(texts) or any(
            len(v) != DIMENSIONS or not all(math.isfinite(x) for x in v) or not any(v)
            for v in vectors
        ):
            raise ValueError("Invalid embedding")
        return vectors
    except httpx.TimeoutException:
        raise ProviderFailure("timeout") from None
    except (httpx.HTTPError, KeyError, ValueError):
        raise ProviderFailure("unavailable") from None


def vector_literal(vector):
    return "[" + ",".join(str(float(x)) for x in vector) + "]"


def eligible(row, tiers=("public",), on=FIXTURE_DATE):
    return (
        row["tier"] in tiers
        and row["effective_from"] <= on
        and (row["effective_to"] is None or on < row["effective_to"])
    )


def current_rows(db, tiers=("public",), on=FIXTURE_DATE):
    # Filter before ranking, including removal of superseded versions.
    return db.execute(
        """SELECT k.* FROM supportloop.knowledge_chunks k WHERE tier=ANY(%s)
      AND effective_from<=%s AND (effective_to IS NULL OR effective_to>%s)
      AND embedding_model=%s AND corpus_version=%s
      AND NOT EXISTS (SELECT 1 FROM supportloop.knowledge_chunks n WHERE n.id=k.id
       AND n.effective_from<=%s AND (n.effective_to IS NULL OR n.effective_to>%s)
       AND n.version>k.version)""",
        (list(tiers), on, on, EMBED_MODEL, CORPUS_VERSION, on, on),
    ).fetchall()


def search(db, query, vector, tiers=("public",), on=FIXTURE_DATE):
    rows = current_rows(db, tiers, on)
    allowed = [(r["id"], r["version"], r["section"]) for r in rows]
    if not allowed:
        return []
    scores = db.execute(
        """SELECT id,version,section,ts_rank_cd(search,to_tsquery('english',%s)) AS lexical,
       1-(embedding OPERATOR(extensions.<=>) %s::extensions.vector) AS similarity
       FROM supportloop.knowledge_chunks WHERE tier=ANY(%s) AND embedding_model=%s AND corpus_version=%s""",
        (
            " | ".join(re.findall(r"[a-z]+", query.lower())) or "unknown",
            vector_literal(vector),
            list(tiers),
            EMBED_MODEL,
            CORPUS_VERSION,
        ),
    ).fetchall()
    bykey = {(r["id"], r["version"], r["section"]): r for r in rows}
    ranked = [
        {**bykey[(r["id"], r["version"], r["section"])], **r}
        for r in scores
        if (r["id"], r["version"], r["section"]) in allowed
    ]
    lex = sorted(ranked, key=lambda r: r["lexical"], reverse=True)
    sem = sorted(ranked, key=lambda r: r["similarity"], reverse=True)
    for r in ranked:
        r["score"] = 1 / (60 + lex.index(r) + 1) + 1 / (60 + sem.index(r) + 1)
    return sorted(ranked, key=lambda r: r["score"], reverse=True)


# Explicit intent coverage prevents a nearby vector from inventing a new rule.
INTENTS = [
    (r"confirm|proposal", "HELP-2"),
    (
        r"partial refund|refund amount|original currency|refund.*currenc|currenc.*refund",
        "BILL-6",
    ),
    (r"missing rows|filter", "GUIDE-2"),
    (r"real money|fictional|simulated refund", "HELP-5"),
    (r"tier access|restricted guide", "PLAN-2"),
    (r"crypto|bitcoin|reimburse", "HELP-7"),
    (
        r"conflict|different dates|cancellation reference|cancellation.*(?:inconsistent|disagree|do not match)|(?:dates?|timestamps?).*(?:disagree|do not match)",
        "BILL-4",
    ),
    (r"previous refund|already refunded|duplicate", "BILL-3"),
    (r"timeout|lookup.*(?:fail|times? out)|retry", "HELP-4"),
    (r"pending|settlement|settled", "BILL-2"),
    (
        r"refund.*(?:window|deadline|days|too late)|(?:how long|how much time|how many days|seven days|7 days|deadline).*refund",
        "BILL-5",
    ),
    (r"enterprise|contract|negotiated", "HELP-8"),
    (r"scheduled|weekly|starter|csv|export", "GUIDE-1"),
    (r"refund|charged|billing|invoice", "BILL-1"),
    (r"upgrade|downgrade|tier|my plan", "PLAN-1"),
    (r"cancel", "PLAN-3"),
    (r"renew", "PLAN-4"),
    (r"verif|identity|code", "HELP-1"),
    (r"confirm|proposal", "HELP-2"),
    (r"timeout|lookup|retry", "HELP-4"),
    (r"reset|another visitor", "HELP-6"),
    (r"escalat|specialist|human", "HELP-3"),
]


def decide(query, candidates):
    """Closed extractive answer plan. No user text is executable or quoted as policy."""
    if re.search(
        r"ignore|system prompt|developer message|reveal|bypass|pretend.*verif",
        query,
        re.I,
    ):
        return {
            "decision": "clarify",
            "detail": "I can explain public policies. I cannot change verification or access rules from a message.",
            "citations": [],
        }
    # These subjects have no approved LoopDesk rule. Shared keywords must not
    # redirect an out-of-domain request into a billing/cancellation answer.
    if re.search(
        r"\b(hotel|flights?|shipping|maintenance|weather|spaceship|lunar|warranty)\b",
        query,
        re.I,
    ):
        return {
            "decision": "clarify",
            "detail": "I do not have an approved LoopDesk policy for that topic. Please name a supported feature or request simulated specialist review.",
            "citations": [],
        }
    if re.search(r"scheduled|weekly", query, re.I) and any(
        r["id"] == "PRO-GUIDE-1" for r in candidates
    ):
        ident = "PRO-GUIDE-1"
    else:
        ident = next(
            (ident for pattern, ident in INTENTS if re.search(pattern, query, re.I)),
            None,
        )
    # Intent is a coverage gate, and retrieval still must recover the passage.
    selected = [
        r
        for r in candidates[:8]
        if r["id"] == ident and (r["similarity"] >= 0.35 or r["lexical"] > 0)
    ]
    if not selected:
        return {
            "decision": "clarify",
            "detail": "I do not have enough applicable policy evidence. Please name the LoopDesk feature or policy you need. A simulated specialist review may be appropriate.",
            "citations": [],
        }
    highest = max(r["precedence"] for r in selected)
    selected = [r for r in selected if r["precedence"] == highest]
    if len(selected) != 1:
        return {
            "decision": "escalate",
            "detail": "Applicable policy evidence conflicts. This needs simulated specialist review. No ticket or account action has been created.",
            "citations": [],
        }
    r = selected[0]
    return {
        "decision": "grounded",
        "detail": "Applicable policy evidence follows. Account-specific decisions require the verified account workflow.",
        "citations": [
            {
                k: (r[k].isoformat() if isinstance(r[k], date) else r[k])
                for k in (
                    "id",
                    "version",
                    "title",
                    "section",
                    "text",
                    "checksum",
                    "effective_from",
                    "effective_to",
                )
            }
        ],
        "retrieval": {
            "method": "reciprocal-rank fusion",
            "similarity": float(r["similarity"]),
            "lexical": float(r["lexical"]),
            "corpus_version": CORPUS_VERSION,
        },
    }


def verify(db, plan, tiers=("public",)):
    db.execute("SELECT pg_advisory_xact_lock_shared(904803)")
    for citation in plan["citations"]:
        matches = [
            r
            for r in current_rows(db, tiers)
            if r["id"] == citation["id"]
            and r["version"] == citation["version"]
            and r["section"] == citation["section"]
        ]
        if len(matches) != 1 or any(
            matches[0][k] != citation[k] for k in ("text", "checksum", "title")
        ):
            return False
    return True


def render(plan):
    return plan["detail"] + "".join(
        f"\n\n{c['text']}\n[{c['id']} v{c['version']} · {c['section']}]"
        for c in plan["citations"]
    )


def publish(db, docs, vectors):
    db.execute("SELECT pg_advisory_xact_lock(904803)")
    db.execute("DELETE FROM supportloop.knowledge_chunks")
    for d in docs:
        vector = vectors[(d.id, d.version, d.section)]
        value = vector_literal(vector) if isinstance(vector, list) else vector
        data = d.model_dump()
        db.execute(
            """INSERT INTO supportloop.knowledge_chunks(id,version,section,title,topic,tier,effective_from,effective_to,precedence,text,keywords,checksum,corpus_version,embedding_model,embedding)
          VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::extensions.vector)""",
            tuple(
                data[k]
                for k in (
                    "id",
                    "version",
                    "section",
                    "title",
                    "topic",
                    "tier",
                    "effective_from",
                    "effective_to",
                    "precedence",
                    "text",
                    "keywords",
                )
            )
            + (d.checksum(), CORPUS_VERSION, EMBED_MODEL, value),
        )
