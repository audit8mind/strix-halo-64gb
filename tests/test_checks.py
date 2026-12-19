"""Offline checks. No model, server, network or external package required."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def load(relative):
    path = ROOT / relative
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


retrieval = load("benchmarks/retrieval.py")
capacity = load("scripts/check_sessions.py")
event = ("[memory] event=sessions_share_state sessions=4 context=262144 "
         "full_context_sessions=3 shared_state_bytes=10000")


class Checks(unittest.TestCase):
    def test_fixture(self):
        data, answer = retrieval.build(4096, 64)
        self.assertEqual(hashlib.sha256(data).hexdigest(),
                         "e01fb1f787074a9c1c6f598198bc3244ce3699f0fce832d1cf4ec676da2efd05")
        lines = data.decode("ascii").splitlines()
        pairs = dict(line.split() for line in lines[2:4098])
        ids = lines[-2].split(": ")[-1].rstrip(".").split(", ")
        self.assertEqual(len(pairs), 4096)
        self.assertEqual(len(set(ids)), 4)
        self.assertEqual(" ".join(pairs[key] for key in ids), answer)

    def test_visible_output(self):
        _, expected = retrieval.build(32, 17)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "answer.json"
            for visible, stop, valid in [
                (expected, "stop", True),
                (expected, "length", False),
                ("", "stop", False),
                (" ".join(reversed(expected.split())), "stop", False),
                ("Here: " + expected, "stop", False),
            ]:
                choice = {"finish_reason": stop, "message": {"role": "assistant",
                          "content": visible, "reasoning_content": expected}}
                path.write_text(json.dumps({"choices": [choice]}), encoding="utf-8")
                with self.subTest(visible=visible, stop=stop):
                    if valid:
                        retrieval.check_reply(path, expected)
                    else:
                        with self.assertRaises(ValueError):
                            retrieval.check_reply(path, expected)

    def test_shared_capacity(self):
        self.assertEqual(capacity.parse(["unrelated", event]), {
            "sessions": 4, "context": 262144,
            "full_context_sessions": 3, "shared_state_bytes": 10000})

    def test_ambiguous_or_incomplete(self):
        for lines in ([], [event, event], [event.split(" shared")[0]],
                      [event + " sessions=2"], [event.replace("=3 ", "=0 ")]):
            with self.assertRaises(ValueError):
                capacity.parse(lines)

    def test_observations(self):
        items = json.loads((ROOT / "benchmarks/observations.json").read_text(encoding="utf-8"))
        rows = {r["id"]: r for r in items["observations"]}
        self.assertEqual(len(rows), len(items["observations"]))
        self.assertIsNone(rows["nano-first-attempt"]["retrieval"])
        r = rows["nano-retrieval"]
        self.assertLessEqual(r["input_tokens"] + r["output_tokens"], r["context_tokens"])
        fresh = r["input_tokens"] - r["prefix_tokens"]
        self.assertAlmostEqual(fresh / r["fresh_prefill_tps"], r["ttft_s"], delta=1.0)
        self.assertEqual(r["retrieval"], {"found": 4, "total": 4})


if __name__ == "__main__":
    unittest.main()
