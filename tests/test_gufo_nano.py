"""Offline checks for the two Nano profiles. No server or weights required."""
import csv
import hashlib
import json
import runpy
import unittest
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "benchmarks/gufo-nano"
ENGINE = ROOT / "engines/gufo-nano"


def counters(table):
    with (BENCH / table).open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


class GufoNano(unittest.TestCase):
    def test_pins(self):
        pins = json.loads((ROOT / "sources.json").read_bytes())["nano_gufo_20270101"]
        self.assertEqual(hashlib.sha256((ENGINE / "nano-rank.patch").read_bytes()).hexdigest(),
                         pins["patch_sha256"])
        elastic = (ROOT / "profiles/nano-elastic.md").read_text(encoding="utf-8")
        for key in ("gufo_release", "elastic", "table_sha256", "ranked_engine_sha256"):
            self.assertIn(pins[key], elastic)
        files = (ENGINE / "SHA256SUMS").read_text().splitlines()
        self.assertEqual(len(files), 5)
        for line in files:
            self.assertRegex(line, r"^[0-9a-f]{64}  [A-Za-z0-9._/-]+$")

    def test_archived_inputs(self):
        code = runpy.run_path(str(BENCH / "workload.py"))
        for case, expected in {
            "warmup": ["0fc1b6fe2e271cb606b56e44aea01ec799c8d7fb86b146884fda7e8702c34a3c"],
            "solo": ["6373a663e83dff954845e8efb9a4bea3455f0db563c6d4be5e892c794c1b28bb"],
            "pair": ["7c7a4461d49a2c31f3aee36ac4508754298c356c251ba27a7732303a11aa2536",
                     "76bfcc3a49b21ca13f2f2b7086b6638f8db703b28db97dea4a3bd6a44d34dc98"],
            "ranking": ["4519bb1f3f7233b411f7a34d8a4033250325b231ec265762d663b6535f016b2b",
                        "38529d6ee60294126b7c515a17dd007dc7204ff38efe9b94306bdbccf2ba46df",
                        "ad486d81419da2228a5405bb2cafadc42e4a2d70e503d1b34711d4b50fa03c60",
                        "76f04e66b7f043d389262882894516179464806f86b0e687d2ef458b4c564fe1"],
        }.items():
            for index, checksum in enumerate(expected):
                self.assertEqual(code["digest"](case, code["request"](case, index)), checksum)

    def test_slots(self):
        data = counters("slots.csv")
        self.assertEqual(len(data), 18)
        for profile, solo, pair in [("three", 43.38, 71.62), ("two-capped", 46.40, 75.28),
                                    ("two", 58.61, 96.85)]:
            for n, tokens, seconds, expected in [
                ("1", "generated", "sum_decode_s", solo),
                ("2", "sampled_tokens", "sampled_s", pair),
            ]:
                rows = [r for r in data if r["profile"] == profile and r["clients"] == n]
                self.assertEqual(len(rows), 3)
                rate = sum(float(r[tokens]) for r in rows) / sum(float(r[seconds]) for r in rows)
                self.assertEqual(round(rate, 2), expected)

    def test_ranking(self):
        data = counters("ranking.csv")
        self.assertEqual("".join(r["build"] for r in data), "ABBAABBA")
        for build, time, reads in [("A", 44.23, 33.97), ("B", 40.01, 26.84)]:
            rows = [r for r in data if r["build"] == build and r["clients"] == "4"]
            self.assertEqual(len(rows), 3)
            for suffix, expected in [("s", time), ("read_GiB", reads)]:
                total = [float(r["fresh_" + suffix]) + float(r["repeat_" + suffix]) for r in rows]
                self.assertEqual(round(median(total), 2), expected)

    def test_live_prefix(self):
        data = counters("agent.csv")
        for row in data:
            self.assertEqual(int(row["cached"]) + int(row["fresh"]), int(row["prompt"]))
            self.assertLessEqual(int(row["accepted"]), int(row["proposed"]))
        totals = {key: sum(int(row[key]) for row in data)
                  for key in ("requests", "cached", "fresh", "generated", "disconnected")}
        self.assertEqual(totals, dict(requests=403, cached=146178321, fresh=321787,
                                      generated=273330, disconnected=8))
        self.assertEqual(totals["fresh"] + totals["generated"], 593663 + 1454)
