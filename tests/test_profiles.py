"""Offline regression checks for the recipes and clients."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import re
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "benchmarks")]
import assets
import nano
import qwen
import serve
import tree_hash


class Profiles(unittest.TestCase):
    def test_profiles(self):
        expected = {"nano192": (192, 1), "nano128": (128, 1), "nano256": (256, 1),
                    "nano128off": (128, 1), "swift": (256, 4), "swift384": (384, 2),
                    "bf16": (256, 4), "old": (256, 4), "new": (256, 4)}
        self.assertEqual(set(expected) | {"glimmer"}, set(serve.PROFILES))
        caches = set()
        for name, (k, slots) in expected.items():
            with self.subTest(name=name):
                cmd, spec, cache = serve.command(name, Path("/lab with spaces"))
                caches.add(cache)
                self.assertIn(spec["ref"], cmd)
                self.assertRegex(spec["ref"], "@sha256:[0-9a-f]{64}$")
                self.assertIn("127.0.0.1", cmd)
                for key, value in (("-c", k * 1024), ("-j", slots)):
                    self.assertEqual(cmd[cmd.index(key) + 1], str(value))
                off = name in ("nano256", "nano128off")
                self.assertEqual(cmd[cmd.index("--speculative") + 1], "off" if off else "mtp")
                self.assertEqual("NEMOCHONK_MTP=0" in cmd, off)
                self.assertEqual("NEMOCHONK_CHUNK=512" in cmd, name == "nano192")
                self.assertEqual("NEMOCHONK_EMBED=file" in cmd, slots == 1)
                self.assertEqual("--mtp-model" in cmd, slots > 1 and name != "old")
                if name == "old":
                    self.assertFalse(any("mtp-" in s or s.endswith(":/models:ro") for s in cmd))
        self.assertEqual(len(caches), len(expected))

    def test_glimmer(self):
        root = Path("/lab with spaces")
        cmd, spec, cache = serve.command("glimmer", root)
        self.assertEqual(spec, assets.LOCK["nano_image"])
        self.assertIn(spec["ref"], cmd)
        self.assertIsNone(cache)
        self.assertNotIn("--cache-disk", cmd)
        self.assertNotIn("--mtp-model", cmd)
        self.assertNotIn("--mmproj", cmd)
        for source, target in (("glimmer-build/build/gufo", "gufo"),
                               ("glimmer/model", "model"), ("glimmer/assistant", "assistant")):
            self.assertIn(f"{root / source}:/eval/{target}:ro", cmd)
        start = cmd.index(spec["ref"]) + 1
        self.assertEqual(cmd[start:start + 3], ["/eval/gufo", "serve", "llm"])
        profile = (ROOT / "profiles/glimmer.md").read_text(encoding="utf-8")
        provider = json.loads(re.search(r"```json\n(.*?)\n```", profile, re.S)[1])["glimmer"]
        model, = provider["models"]
        self.assertEqual(provider["baseUrl"], "http://127.0.0.1:8080/v1")
        self.assertEqual(model["input"], ["text", "image"])
        self.assertEqual(model["contextWindow"], 524288)
        self.assertEqual(model["maxTokens"], 16384)
        for key, value in {"--host": "127.0.0.1", "--port": "8080", "--sessions": "4",
                           "--context": str(model["contextWindow"]), "--served-model-name": model["id"],
                           "--model": "/eval/model", "--speculative": "dflash2",
                           "--dflash-model": "/eval/assistant", "--cache-ram-bytes": str(3 * 2**30),
                           "--max-pending": "16", "--reasoning-effort": "high"}.items():
            self.assertEqual(cmd[cmd.index(key) + 1], value)

    def test_glimmer_int4_six_sessions(self):
        profile = (ROOT / "profiles/glimmer-int4-6x320k.md").read_text(encoding="utf-8")
        for needle in ("6 × 327,680", "494.9 tok/s", "4783 / 4286 / 3223 / 2048",
                       "6/6 exact", "9.416 s", "No full-context fill", "Reboot untested",
                       "Gufo 0.44.0", "muse_glimmer` 0.6.0",
                       "131,340", "511.6", "not isolated"):
            self.assertIn(needle, profile)
        kdr = (ROOT / "benchmarks/swift-kdr-blind-review.md").read_text(encoding="utf-8")
        for needle in ("87,015", "930.27 s", "2,290 tok/s", "98.1 tok/s"):
            self.assertIn(needle, kdr)
        system = (ROOT / "system.md").read_text(encoding="utf-8")
        self.assertIn("ttm.pages_limit=15204352", system)
        self.assertIn("62277025792", system)

    def test_assets(self):
        for group in assets.GROUPS:
            seen = set()
            for url, filename, digest in assets.files(group):
                self.assertRegex(url, r"^https://.*/[0-9a-f]{40}(/|$)")
                self.assertNotIn(filename, seen)
                if group == "glimmer":
                    self.assertRegex(filename, r"^(model|assistant)/[\w.-]+$")
                    self.assertTrue(url.endswith("/" + Path(filename).name))
                else:
                    self.assertEqual(Path(filename).name, filename)
                self.assertRegex(digest, "^[a-f0-9]{64}$")
                seen.add(filename)
        swift = list(assets.files("swift"))
        self.assertIn("/UD-Q6_K/", swift[1][0])
        self.assertEqual(swift[0][1].replace("00001", "00002"), swift[1][1])
        self.assertTrue(swift[1][2].startswith("537fac73"))

    def test_glimmer_inputs(self):
        files = {name for _, name, _ in assets.files("glimmer")}
        self.assertEqual(len(files), 23)
        for folder in ("model", "assistant"):
            for name in ("LICENSE", "USAGE_POLICY.md", "config.json", "model.safetensors.index.json"):
                self.assertIn(f"{folder}/{name}", files)
        self.assertIn("assistant/model.safetensors", files)
        for i in range(1, 5):
            self.assertIn(f"model/model-{i:05d}-of-00004.safetensors", files)
        self.assertIn("model/processor_config.json", files)
        recipe = (ROOT / "engines/glimmer/compile.sh").read_text()
        for part, flag in (("gufo", "GUFO_REVISION"), ("extension", "GUFO_EXTENSION_DIR_REVISIONS")):
            pin = assets.LOCK[part + "_glimmer"]
            self.assertEqual(pin["archive"], part + ".tar.gz")
            self.assertTrue(pin["url"].endswith("/" + pin["commit"]))
            self.assertIn(f"-D{flag}={pin['commit']}", recipe)

    def test_gguf_fields(self):
        def header(a, b, c):
            return b"".join(struct.pack("<Q", len(key)) + key + struct.pack("<I" + fmt, ty, value)
                            for key, fmt, ty, value in [(b"split.no", "H", 2, a),
                                (b"split.count", "H", 2, b), (b"split.tensors.count", "i", 5, c)])
        data = io.BytesIO(header(0, 1, 882))
        assets.patch_header(data)
        self.assertEqual(data.getvalue(), header(1, 2, 912))
        data.seek(0)
        with self.assertRaises(ValueError):
            assets.patch_header(data)

    def test_diffs_and_hashes(self):
        series = assets.LOCK["series"]
        paths = sorted((ROOT / "engines/nano/patches").glob("*.patch"))
        self.assertEqual(len(series), 5)
        for path, entry in zip(paths, series, strict=True):
            self.assertEqual(entry["file"], path.name)
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), entry["sha256"])
        self.assertEqual(series[-1]["tree"], assets.LOCK["extension_nano"]["after"])
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            before = tree_hash.fingerprint(directory)
            (directory / "extra").write_bytes(b"x")
            self.assertNotEqual(before, tree_hash.fingerprint(directory))

    def test_relative_links(self):
        for path in ROOT.rglob("*.md"):
            if path.is_relative_to(ROOT / ".local"):
                continue
            for target in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
                if not target.startswith("https://"):
                    self.assertTrue((path.parent / target.split("#")[0]).exists(), (path, target))

    def test_measurements(self):
        rows = json.loads((ROOT / "benchmarks/observations.json").read_text())["observations"]
        tasks = [r for r in rows if r["id"].startswith("task-b-")]
        self.assertEqual(sum(t["full_prefix"] for t in tasks), 140)
        self.assertEqual(sum(t["adjacent_pairs"] for t in tasks), 150)
        self.assertEqual(sum(len(r["requests"]) for r in rows if r["id"] in
                             ["qwen-old", "qwen-new", "qwen-old2"]), 18)

    def test_glimmer_measurements(self):
        data = json.loads((ROOT / "benchmarks/glimmer.json").read_text())
        vision = data["vision"]
        before, after = vision["before"], vision["after"]
        self.assertEqual(round(after["gtt_used_mib"] - before["gtt_used_mib"]), 4297)
        self.assertEqual(round(before["available_mib"] - after["available_mib"]), 4405)
        for group, calls, tokens in (("paired", 91, 88836), ("single", 80, 67419)):
            rows = data[group]["workloads"]
            self.assertEqual(sum(r["completed"] for r in rows), calls)
            self.assertEqual(sum(r["generated_total"] for r in rows), tokens)
            for r in rows:
                self.assertEqual(r["input_total"], r["fresh_total"] + r["cached_total"])
        run = data["single"]
        before, after = run["workloads"]
        resume = run["resume"]
        self.assertEqual(before["last_input"], resume["cached_tokens"])
        self.assertEqual(resume["cached_tokens"] + resume["prefill_tokens"], resume["prompt_tokens"])
        self.assertEqual(1 + resume["subsequent_live_calls"], after["completed"])
        self.assertEqual(after["last_input"] + after["last_output"], 153938)
        self.assertEqual(run["failed_stream"]["outcome"], "stream_error")

    def test_stream(self):
        def event(delta, finish=None):
            return b"data: " + json.dumps({"choices": [{"delta": delta, "finish_reason": finish}]}).encode() + b"\n"
        stream = event({"reasoning_content": "private"}) + event({"content": "answer"}, "stop")
        with patch("urllib.request.urlopen", return_value=io.BytesIO(stream)):
            with self.assertRaises(ValueError):
                nano.send({})
        stream += b'data: {"usage":{"prompt_tokens":5,"completion_tokens":2,"cached_tokens":0}}\ndata: [DONE]\n'
        with patch("urllib.request.urlopen", return_value=io.BytesIO(stream)):
            result, calls, stats = nano.send({})
        self.assertEqual((result, calls, stats["completion_tokens"]), ("answer", [], 2))
        self.assertTrue(nano.ordered("\n".join(nano.CODES)))
        self.assertFalse(nano.ordered(" ".join(reversed(nano.CODES))))

    def test_tool_roundtrip(self):
        call = {"id": "1", "type": "function", "function": {"name": "read_file",
                "arguments": json.dumps({"path": "/etc/hostname"})}}
        replies = [("", [call], {}), ("pruefstand-7431", [], {"finish": "stop"})]
        with patch.object(nano, "send", side_effect=replies) as mock, contextlib.redirect_stdout(io.StringIO()):
            nano.tool_probe()
        self.assertEqual(mock.call_args.args[0]["messages"][-1]["role"], "tool")

    def test_parallel_and_replay(self):
        with patch.object(qwen, "send", return_value=("ok", [], {"finish": "stop", "completion_tokens": 2})) as mock:
            with contextlib.redirect_stdout(io.StringIO()) as out:
                qwen.parallel(32, 19, 4, 2)
                qwen.replay(32, 19)
            self.assertEqual(mock.call_count, 14)
            self.assertEqual(len(mock.call_args.args[0]["tools"]), 15)
            self.assertEqual(len(out.getvalue().splitlines()), 16)


if __name__ == "__main__":
    unittest.main()
