"""Bounded negative packaging checks; no daemon, VM or new package."""

import subprocess
import unittest
from container_inputs import ROOT, REVIEW, copy_sources, included, rules, validate


class ContainerInputTests(unittest.TestCase):
    def test_original_rules_exclude_required_copy(self):
        old = subprocess.check_output(
            ["git", "show", "f6c0b89:.dockerignore"], cwd=ROOT, text=True
        )
        self.assertIn(REVIEW, copy_sources((ROOT / "Dockerfile").read_text()))
        self.assertFalse(included(REVIEW, rules(old)))

    def test_current_rules_reinclude_only_review_and_exclude_sensitive_paths(self):
        result = validate()
        self.assertEqual(result["docs_included"], [REVIEW])
        self.assertGreater(result["included_file_count"], 0)

    def test_ordered_parent_exception_needs_child_reexclusion(self):
        p = rules(
            "docs\n!docs\ndocs/*\n!docs/flagship\ndocs/flagship/*\n!docs/flagship/evaluation\ndocs/flagship/evaluation/*\n!"
            + REVIEW
            + "\n"
        )
        self.assertTrue(included(REVIEW, p))
        for path in [
            "docs/private.json",
            "docs/flagship/evidence/x.json",
            "docs/flagship/evaluation/other.json",
        ]:
            self.assertFalse(included(path, p))

    def test_unsupported_ignore_syntax_fails_closed(self):
        for pattern in [
            "docs/[ab]",
            "docs/?.json",
            "/absolute",
            "../outside",
            "bad\\ pattern",
        ]:
            with self.subTest(pattern=pattern), self.assertRaises(ValueError):
                rules(pattern)

    def test_unsafe_or_new_copy_syntax_fails_closed(self):
        for source in [
            "ADD https://example.test/archive /app",
            'COPY ["x", "y"]',
            "COPY ../secret /app",
            "COPY --chmod=777 x /app",
            "COPY *.txt /app",
        ]:
            with self.subTest(source=source), self.assertRaises(ValueError):
                copy_sources(source)
        self.assertEqual(
            copy_sources("COPY --from=web /app/dist dist\nCOPY source dest"), ["source"]
        )

    def test_workflow_shell_scalars_do_not_repeat_yaml_colon_bug(self):
        workflow = (ROOT / ".github/workflows/fixture-checks.yml").read_text()
        for line in workflow.splitlines():
            if line.lstrip().startswith(("run:", "- run:")):
                value = line.split("run:", 1)[1].strip()
                if value not in ("|", ">", ">-"):
                    self.assertNotIn(
                        ": ",
                        value,
                        "Use a block scalar for shell commands with colon-space",
                    )
        self.assertIn('"on":\n  workflow_dispatch:', workflow)
        self.assertNotIn("\n  push:", workflow)
        self.assertNotIn("\n  pull_request:", workflow)

    def test_double_star_and_directory_propagation(self):
        p = rules("**/node_modules\n**/__pycache__")
        for path in [
            "node_modules/x.js",
            "apps/web/node_modules/x.js",
            "a/b/__pycache__/x.pyc",
        ]:
            self.assertFalse(included(path, p))
        self.assertTrue(included("apps/web/src/main.tsx", p))


if __name__ == "__main__":
    unittest.main()
