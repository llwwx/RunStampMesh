"""Regression cases for selectors."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import runstampmesh as tool

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def load(name="selectors"):
    return json.loads((EXAMPLES / (name + ".json")).read_text(encoding="utf8"))


def check(**changes):
    return tool.analyze({**load(), **changes}, EXAMPLES)


class SelectorsTest(unittest.TestCase):
    def test_example_and_cli(self):
        payload = load()
        expected = load("selectors.report")
        self.assertEqual(tool.analyze(payload, EXAMPLES), expected)
        self.assertEqual(payload, load())
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(tool.main([str(EXAMPLES / "selectors.json"), "--json"]), 1)
        self.assertEqual(json.loads(output.getvalue()), expected)

    def test_unrepresentable_input(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for invalid in ("1e999", "[" * 10000 + "0" + "]" * 10000):
                path.write_text(
                    json.dumps(load())[:-1] + ', "extra":' + invalid + "}", encoding="utf8"
                )
                stderr, stdout = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    self.assertEqual(tool.main([str(path), "--json"]), 2)
                self.assertFalse(stdout.getvalue())
                self.assertIn("input error:", stderr.getvalue())

    def test_drift_and_no_raw_values(self):
        result = check()
        good, bad = result["details"]["runs"]
        self.assertTrue(good["pass"])
        self.assertEqual(bad["changed"], ["framework"])
        self.assertEqual(bad["missing"], ["first_seed"])
        for value in ('"torch"', '"2.6"', '"seeds"'):
            self.assertNotIn(value, json.dumps(result))

    def test_null_and_missing_are_distinct(self):
        report = check(
            reference={"a.b": [None]},
            required_paths={"alias": ["a.b", 0]},
            runs=[
                {"id": "a", "provenance": {"a.b": [None]}},
                {"id": "b", "provenance": {"a.b": {"0": None}}},
            ],
        )
        self.assertEqual(report["summary"]["flagged_runs"], 1)
        self.assertEqual(report["details"]["runs"][1]["missing"], ["alias"])

    def test_alias_ambiguity_and_missing_reference(self):
        for path in ([], ["deps", True], ["deps", {}], ["seeds", -1], ["seeds", 1], ["missing"]):
            with self.assertRaises(ValueError):
                check(required_paths={"x": path})
        with self.assertRaises(ValueError):
            check(required_equal=["framework"])

    def test_combined_selectors(self):
        result = check(required_equal=["seeds"])
        self.assertEqual(result["summary"]["required_fields"], 3)
        self.assertEqual(result["details"]["runs"][1]["changed"], ["framework", "seeds"])
