"""Bounded regressions for the framework update; no external services/provider."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from starlette.applications import Starlette
from starlette.datastructures import URL
from starlette.responses import FileResponse
from starlette.routing import Route

ROOT = Path(__file__).resolve().parents[3]


class FrameworkSecurityTests(unittest.TestCase):
    def test_published_schema_is_exact_and_has_no_input_context_echo(self):
        from supportloop.main import create_app

        with patch.dict(
            "os.environ", {"APP_ORIGIN": "http://testserver", "APP_ENV": "development"}
        ):
            app = create_app()
            expected = json.loads((ROOT / "packages/shared/openapi.json").read_text())
            self.assertEqual(app.openapi(), expected)
            self.assertEqual(app.openapi(), expected)  # Cached path too.
            self.assertNotIn(
                "input",
                app.openapi()["components"]["schemas"]["ValidationError"]["properties"],
            )
            self.assertNotIn(
                "ctx",
                app.openapi()["components"]["schemas"]["ValidationError"]["properties"],
            )

    def test_host_header_cannot_change_path_or_url_authority(self):
        for host in [
            b"evil.example/forged",
            b"evil.example?x=1",
            b"trusted@evil.example",
            b"evil.example#fragment",
            b"evil.example\\\\share",
        ]:
            scope = {
                "type": "http",
                "scheme": "http",
                "server": ("testserver", 80),
                "path": "/api/sessions",
                "query_string": b"page=1",
                "headers": [(b"host", host)],
            }
            url = URL(scope=scope)
            self.assertEqual(url.path, "/api/sessions")
            self.assertEqual(url.hostname, "testserver")
            self.assertEqual(url.query, "page=1")

    def test_overlapping_reversed_ranges_merge_and_valid_ranges_still_work(self):
        # Bounded, no load test or timing assertion; verifies sorted merge correctness.
        ranges = "bytes=" + ",".join(f"{i}-{i + 1}" for i in reversed(range(1000)))
        self.assertEqual(FileResponse._parse_range_header(ranges, 2000), [(0, 1001)])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.txt"
            path.write_bytes(b"abcdefghij")

            async def file(request):
                return FileResponse(path)

            app = Starlette(routes=[Route("/file", file)])
            with TestClient(app) as client:
                r = client.get("/file", headers={"Range": "bytes=2-4"})
                self.assertEqual((r.status_code, r.content), (206, b"cde"))
                self.assertEqual(r.headers["content-range"], "bytes 2-4/10")
                self.assertEqual(
                    client.get("/file", headers={"Range": "bytes=100-200"}).status_code,
                    416,
                )
                self.assertEqual(
                    client.get("/file", headers={"Range": "garbage"}).status_code, 400
                )

    def test_invalid_json_body_is_sanitized_and_host_is_rejected(self):
        from supportloop.main import create_app

        with patch.dict(
            "os.environ", {"APP_ORIGIN": "http://testserver", "APP_ENV": "development"}
        ):
            # No lifespan/DB required: validation rejects before the handler executes.
            client = TestClient(create_app(), headers={"X-SupportLoop-Client": "web"})
            try:
                secret = "SYNTHETIC_PRIVATE_INPUT_XX"
                r = client.post(
                    "/api/sessions",
                    json={"request_id": secret, "scenario_id": {secret: True}},
                )
                self.assertEqual(r.status_code, 422)
                self.assertEqual(
                    r.json(),
                    {
                        "detail": "Invalid request. Check the message length and required fields."
                    },
                )
                self.assertNotIn(secret, r.text)
                self.assertEqual(
                    client.get(
                        "/health", headers={"Host": "untrusted.example"}
                    ).status_code,
                    400,
                )
            finally:
                client.close()

    def test_schema_wrapper_does_not_remove_required_or_unrelated_fields(self):
        from types import SimpleNamespace
        from supportloop.schema_compat import preserve_validation_schema

        schema = {
            "components": {
                "schemas": {
                    "ValidationError": {
                        "properties": {"input": {}, "ctx": {}, "loc": {}},
                        "required": ["input"],
                    },
                    "Other": {"properties": {"input": {}}},
                }
            }
        }
        app = SimpleNamespace(openapi=lambda: schema)
        preserve_validation_schema(app)
        result = app.openapi()
        self.assertIn(
            "input", result["components"]["schemas"]["ValidationError"]["properties"]
        )
        self.assertNotIn(
            "ctx", result["components"]["schemas"]["ValidationError"]["properties"]
        )
        self.assertIn("input", result["components"]["schemas"]["Other"]["properties"])
