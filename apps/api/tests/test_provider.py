"""The real HTTP adapter tested against a local transport, with no network access."""

import asyncio
import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from supportloop.provider import Delta, Finished, GeminiProvider, ProviderFailure, Usage  # noqa: E402


class ProviderTransportAcceptance(unittest.TestCase):
    def test_recorded_system_prompt_and_usage_without_thought_text(self):
        async def handler(request):
            body = json.loads(request.content)
            self.assertEqual(
                body["systemInstruction"]["parts"][0]["text"], "Recorded system prompt"
            )
            self.assertEqual(
                body["contents"], [{"role": "user", "parts": [{"text": "Hello"}]}]
            )
            events = [
                {
                    "candidates": [
                        {
                            "content": {
                                "parts": [
                                    {"text": "Hidden reasoning", "thought": True},
                                    {"text": "Hello"},
                                ]
                            }
                        }
                    ]
                },
                {
                    "candidates": [
                        {
                            "content": {"parts": [{"text": " world"}]},
                            "finishReason": "STOP",
                        }
                    ],
                    "usageMetadata": {
                        "promptTokenCount": 20,
                        "candidatesTokenCount": 30,
                        "totalTokenCount": 50,
                    },
                },
            ]
            return httpx.Response(
                200,
                headers={"content-type": "text/event-stream"},
                text="".join("data: " + json.dumps(e) + "\n\n" for e in events),
            )

        original = httpx.AsyncClient

        def client(**kwargs):
            return original(transport=httpx.MockTransport(handler), **kwargs)

        async def collect():
            return [
                item
                async for item in GeminiProvider().stream(
                    [
                        {
                            "role": "system",
                            "parts": [{"text": "Recorded system prompt"}],
                        },
                        {"role": "user", "parts": [{"text": "Hello"}]},
                    ]
                )
            ]

        with patch.dict(
            os.environ,
            {
                "GEMINI_API_KEY": "synthetic-test-key",
                "GEMINI_FREE_CONFIRMED": "yes",
                "GEMINI_TEXT_MODEL": "gemini-3.1-flash-lite",
            },
        ):
            with patch("supportloop.provider.httpx.AsyncClient", side_effect=client):
                items = asyncio.run(collect())
        self.assertEqual(
            "".join(item.text for item in items if isinstance(item, Delta)),
            "Hello world",
        )
        self.assertEqual(
            [item.total_tokens for item in items if isinstance(item, Usage)], [50]
        )
        self.assertEqual(
            [item.reason for item in items if isinstance(item, Finished)], ["STOP"]
        )

    def test_rate_limit_is_classified_without_exposing_response_body(self):
        original = httpx.AsyncClient

        def client(**kwargs):
            return original(
                transport=httpx.MockTransport(
                    lambda _: httpx.Response(429, text="SYNTHETIC-PRIVATE-ERROR")
                ),
                **kwargs,
            )

        async def collect():
            return [
                item
                async for item in GeminiProvider().stream(
                    [
                        {"role": "user", "parts": [{"text": "Hello"}]},
                    ]
                )
            ]

        with patch.dict(
            os.environ,
            {
                "GEMINI_API_KEY": "synthetic-test-key",
                "GEMINI_FREE_CONFIRMED": "yes",
                "GEMINI_TEXT_MODEL": "gemini-3.1-flash-lite",
            },
        ):
            with patch("supportloop.provider.httpx.AsyncClient", side_effect=client):
                with self.assertRaises(ProviderFailure) as result:
                    asyncio.run(collect())
        self.assertEqual(result.exception.code, "rate_limit")
        self.assertNotIn("SYNTHETIC-PRIVATE-ERROR", str(result.exception))


if __name__ == "__main__":
    unittest.main()
