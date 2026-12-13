"""Small guard tests using fake child processes; never allocate a large heap."""

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch

spec = importlib.util.spec_from_file_location(
    "guard", Path(__file__).with_name("low-memory.py")
)
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)


class GuardTests(unittest.TestCase):
    def test_headroom_floor_and_critical_pressure_fail_closed(self):
        self.assertFalse(guard.safe_memory(1, 34))
        self.assertTrue(guard.safe_memory(2, 44))
        self.assertFalse(guard.safe_memory(4, 80))
        self.assertFalse(guard.safe_memory(None, 80))
        self.assertFalse(guard.safe_memory(1, None))

    def test_moderate_profile_is_explicit_and_retains_critical_stop(self):
        self.assertEqual(guard.memory_policy("conservative"), (524288, 35, 192))
        self.assertEqual(guard.memory_policy("moderate"), (1048576, 20, 256))
        self.assertTrue(guard.safe_memory(2, 25, 20))
        self.assertFalse(guard.safe_memory(2, 19, 20))
        self.assertFalse(guard.safe_memory(4, 80, 20))
        with self.assertRaises(ValueError):
            guard.memory_policy("unlimited")

    def test_elevated_pressure_launches_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".local").mkdir()
            output = root / "memory.json"
            with (
                patch.object(guard, "ROOT", root),
                patch.object(guard, "pressure", return_value=2),
                patch.object(guard, "headroom", return_value=20),
                patch.object(guard.sys, "argv", ["guard", str(output), "node"]),
                patch.object(guard.subprocess, "Popen") as spawn,
            ):
                self.assertEqual(guard.main(), 75)
                spawn.assert_not_called()
            self.assertIsNotNone(json.loads(output.read_text())["guard"])

    def test_job_over_budget_is_stopped_without_killing_user_apps(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".local").mkdir()
            child = MagicMock(pid=99999)
            child.poll.return_value = None
            child.wait.return_value = -15
            with (
                patch.object(guard, "ROOT", root),
                patch.object(guard, "pressure", return_value=1),
                patch.object(guard, "headroom", return_value=50),
                patch.object(
                    guard, "process_tree", return_value=({99999, 100000}, 600000)
                ),
                patch.object(
                    guard.sys, "argv", ["guard", str(root / "memory.json"), "node"]
                ),
                patch.object(guard.subprocess, "Popen", return_value=child),
                patch.object(guard.os, "kill") as kill,
            ):
                self.assertEqual(guard.main(), 75)
                self.assertEqual(
                    {call.args[0] for call in kill.call_args_list}, {99999, 100000}
                )

    def test_normal_job_has_low_priority_and_bounded_worker_environment(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".local").mkdir()
            child = MagicMock(pid=99999)
            child.poll.return_value = 0
            child.wait.return_value = 0
            with (
                patch.object(guard, "ROOT", root),
                patch.object(guard, "pressure", return_value=1),
                patch.object(guard, "headroom", return_value=50),
                patch.object(
                    guard.sys, "argv", ["guard", str(root / "memory.json"), "node"]
                ),
                patch.object(guard.subprocess, "Popen", return_value=child) as spawn,
            ):
                self.assertEqual(guard.main(), 0)
                self.assertEqual(spawn.call_args.args[0], ["nice", "-n", "15", "node"])
                self.assertEqual(
                    spawn.call_args.kwargs["env"]["UV_THREADPOOL_SIZE"], "1"
                )
                self.assertIn("192", spawn.call_args.kwargs["env"]["NODE_OPTIONS"])


if __name__ == "__main__":
    unittest.main()
