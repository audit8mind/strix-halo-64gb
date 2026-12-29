"""Offline checks only. No device, model, HTTP requests or third-party packages."""
import importlib.util
import io
import json
from pathlib import Path
import threading
import unittest

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "engines/crucible/native-k384"
RUN = ROOT / "benchmarks/nano-native"


def module(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


client = module(RUN / "workload.py")
extract = module(KIT / "extract.py")


class NativeNano(unittest.TestCase):
    def test_offline_windows(self):
        data = json.loads((RUN / "sample.json").read_bytes())
        self.assertEqual(set(data), set(client.TAGS))
        self.assertEqual(sum(r["output"] for r in data.values()), 13132)
        for r in data.values():
            self.assertEqual(set(r), {"begin", "end", "ids", "prompt", "cached", "output",
                                      "finish", "accepted", "proposed"})
            self.assertLessEqual(r["accepted"], r["proposed"])
        windows = client.intervals(data)
        self.assertEqual([round(p["tps"], 2) for p in windows.values()],
                         [168.16, 153.49, 34.10, 155.09, 164.99])
        mixed = windows["mixed"]
        self.assertAlmostEqual(mixed["seconds"], 34.809678)
        rows = list(mixed["streams"].values())
        self.assertEqual([r["tokens"] for r in rows], [511, 329, 347])
        self.assertEqual(round(max(r["intersect_ms"] for r in rows), 2), 377.82)
        self.assertEqual(round(max(r["inside_ms"] for r in rows), 2), 224.55)
        self.assertEqual(sum(r["tokens"] for r in windows["four"]["streams"].values()), 1519)

    def test_clean_build_windows(self):
        data = json.loads((RUN / "clean-build.json").read_bytes())
        self.assertEqual(set(data), set(client.TAGS))
        self.assertEqual(sum(r["output"] for r in data.values()), 14372)
        self.assertEqual(sum(r["cached"] for r in data.values()), 78)
        self.assertEqual(data["inventory"]["cached"], 0)
        windows = client.intervals(data)
        self.assertEqual([round(p["tps"], 2) for p in windows.values()],
                         [165.94, 147.74, 35.47, 148.99, 158.20])
        self.assertAlmostEqual(windows["mixed"]["seconds"], 34.532513)
        rows = windows["mixed"]["streams"].values()
        self.assertEqual([r["tokens"] for r in rows], [555, 351, 319])
        self.assertEqual(round(max(r["intersect_ms"] for r in rows), 2), 193.43)

    def test_only_inventory_bypasses_the_cache(self):
        for name in client.TAGS:
            options = client.stream_options(name, 48)
            self.assertEqual(options.get("cache_control", "auto"),
                             "bypass" if name == "inventory" else "auto")
            self.assertEqual(options["spec"], 3)
            self.assertTrue(options["return_token_ids"])

    def test_reject_invalid_runs(self):
        for k, field, value in (("inventory", "cached", 13), ("inventory", "prompt", 65535),
                                ("code", "output", 1), ("analysis", "finish", "error"),
                                ("final", "begin", 0), ("short", "ids", [])):
            data = json.loads((RUN / "sample.json").read_bytes())
            data[k][field] = value
            with self.assertRaises(ValueError):
                client.intervals(data)

    def test_sse_counts_ids_not_chunks(self):
        events = [
            {"choices": [{"delta": {"role": "assistant"}}]},
            {"choices": [{"token_id": 0, "delta": {"content": "X"}}]},
            {"choices": [{"token_id": 7, "delta": {}}]},
            {"choices": [{"finish_reason": "stop", "delta": {}}],
             "usage": {"completion_tokens": 2, "prompt_tokens": 11},
             "timings": {"predicted_n": 2, "prompt_n": 10, "cache_n": 1}},
        ]
        body = b"".join(b"data: " + json.dumps(e).encode() + b"\n\n" for e in events)
        done = b"data: [DONE]\n\n"
        def parse(raw):
            return client.stream(io.BytesIO(raw), lambda: 5, threading.Event(), "X")
        self.assertEqual(parse(body + done)["ids"], [5, 5])
        with self.assertRaises(ValueError):
            parse(body)
        with self.assertRaises(ValueError):
            parse(body.replace(b'"token_id": 0', b'"unused": 0') + done)

    def test_pins(self):
        diff = (KIT / "native-k384.patch").read_text(encoding="utf8")
        self.assertEqual(diff.count(extract.FILE), 2)
        self.assertIn(extract.PAYLOAD, diff)
        pins = json.loads((ROOT / "sources.json").read_bytes())["nano_20261228_29"]
        for name, sha in pins["crucible"]["files_sha256"].items():
            self.assertIn(f"+{sha}  {name}\n", diff)
        with self.assertRaises(ValueError):
            extract.encode({"3": [0, 1, 2]})

    def test_gate_selection_and_bias(self):
        # Keep an irregular subset. The first BF16 word distinguishes all rows.
        indices = [i for i in range(512) if i % 4]
        native = b"".join(i.to_bytes(2, "little") + bytes(6142) for i in range(512))
        gate = b"".join((i << 16).to_bytes(4, "little") + bytes(12284) for i in indices)
        bias = b"".join(i.to_bytes(4, "little") for i in range(512))
        scores = b"".join(i.to_bytes(4, "little") for i in indices)
        self.assertEqual(extract.match(native, bias, gate, scores), indices)
        with self.assertRaises(ValueError):
            extract.match(native, bias, gate, bytes(len(scores)))
        with self.assertRaises(ValueError):
            extract.match(bytes(len(native)), bias, gate, scores)
