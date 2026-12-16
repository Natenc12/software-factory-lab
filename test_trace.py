"""Boundary tests for the offline release of the lab's trace formatter."""

import json
import tempfile
import unittest
from pathlib import Path

from trace_view import tool_calls


class TraceEvidence(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.log = self.folder / "transcript.jsonl"

    def test_missing_evidence(self):
        with self.assertRaises(FileNotFoundError):
            tool_calls(self.folder)

    def test_unreadable_evidence(self):
        self.log.write_text('{"type": "assistant"}\n{"type":\n', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "line 2"):
            tool_calls(self.folder)

    def test_last_check_survives_budget(self):
        with self.log.open("w", encoding="utf-8") as f:
            for i in range(1, 152):
                command = "npm test" if i == 151 else "x" * 300
                call = {"type": "tool_use", "id": str(i), "name": "Bash", "input": {"command": command}}
                answer = {
                    "type": "tool_result",
                    "tool_use_id": str(i),
                    "content": "ok" if i == 151 else "y" * 160,
                }
                for kind, block in [("assistant", call), ("user", answer)]:
                    print(json.dumps({"type": kind, "message": {"content": [block]}}), file=f)
        view = tool_calls(self.folder)
        self.assertLessEqual(len(view), 60000)
        self.assertTrue(view.startswith("1. Bash:"))
        self.assertTrue(view.endswith("151. Bash: npm test -> ok"), "missing final evidence")
        self.assertTrue("omitted" in view, "missing omission marker")

    def test_interleaved_nested_calls(self):
        def call(name, command, ident, parent=None):
            b = {"type": "tool_use", "id": ident, "name": name, "input": {"command": command}}
            return {"type": "assistant", "parent_tool_use_id": parent, "message": {"content": [b]}}

        def result(ident, text, error=False):
            b = {"type": "tool_result", "tool_use_id": ident, "content": text, "is_error": error}
            return {"type": "user", "message": {"content": [b]}}

        events = [
            call("Agent", "", "a"),
            call("Bash", "npm test", "t", "a"),
            call("Bash", "npm run lint", "l"),
            result("t", "8 passed"),
            call("Agent", "", "b", "a"),
            call("Bash", "npm run build", "c", "b"),
            result("c", "failed", True),
            result("b", "done"),
            result("l", "ok"),
            {"type": "system", "message": "permission_denied"},
            result("a", "done"),
            call("Bash", "whoami", "d", "unknown"),
        ]
        self.log.write_text("\n".join(map(json.dumps, events)), encoding="utf-8")
        view = tool_calls(self.folder)
        self.assertIn("Worker A: started by call 1", view)
        self.assertIn("Worker B: started by call A2", view)
        self.assertIn("started by a call not in this list", view)
        self.assertIn("A1. Bash: npm test -> 8 passed", view)
        self.assertNotRegex(view, r"(?m)^\d+\. Bash: npm test")
        self.assertIn("2. Bash: npm run lint -> ok", view)
        self.assertIn("B1. Bash: npm run build [ERROR]", view)
        self.assertLess(view.index("A2 returned"), view.index("1 returned"))
        self.assertIn("2. Bash: npm test -> 8 passed", tool_calls(self.folder, flat=True))

    def test_direct_calls_unchanged(self):
        self.log.write_text(
            json.dumps(
                {
                    "type": "assistant",
                    "message": {
                        "content": [
                            {
                                "type": "tool_use",
                                "id": "x",
                                "name": "Bash",
                                "input": {"command": "npm test"},
                            }
                        ]
                    },
                }
            ),
            encoding="utf-8",
        )
        self.assertEqual(tool_calls(self.folder, flat=True), tool_calls(self.folder))

    def test_hono_projection(self):
        from trace_view import projected_calls

        flat, labeled = projected_calls()
        self.assertIn("20. Bash", flat)
        self.assertIn("A13. Bash", labeled)
        self.assertIn("Worker A: started by call 7", labeled)
        self.assertLess(labeled.index("A16."), labeled.index("7 returned"))
        self.assertLess(labeled.index("7 returned"), labeled.index("\n8. Bash"))
