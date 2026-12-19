"""Hidden grader for the rates-boundary task (InferDeck findings #11 and #12). Not shown to the agent.

Copied into the finished work tree and run there: python -X utf8 -m unittest bench_grader -v
Checks only what the prompt asks, through the rendered screen where possible, so any implementation can pass.
v2 (2026-12-12): test_12_rows_before_a_switch_are_set_apart also accepts a colour-only marking (v1 stripped ANSI).
Tests whose name starts with test_obs_ are observations (spec gaps), reported but not part of the verdict.
"""
import json
import re
import tempfile
import unittest
from pathlib import Path

import inferdeck as deck

REQUEST = re.compile(r'^ {4}(done|length) ')


class Grader(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        inventory = Path(folder.name) / 'infrastructure.json'
        inventory.write_text(json.dumps(dict(local='LAPTOP', hosts=[dict(
            name='GPUBOX', ssh='gpubox', unified_memory=True, discover_engine_logs=True,
            endpoints=[dict(name='Inference', adapter='llama.cpp', port=18194,
                            key_file='~/.config/inference/api.key', engine_log=True)])])), encoding='utf-8')
        options = deck.parse_options(['--infrastructure', str(inventory), '--no-ollama',
                                      '--llamacpp-url', 'http://localhost:18194'])
        self.monitor = deck.Monitor(options)
        self.host = self.monitor.hosts[0]
        self.ep = self.host.endpoints['Inference']
        self.sample = dict(model_status=200, models=['example'], health_status=200, health='ok',
                           slots_status=200, slots=[{'id': 0, 'is_processing': False, 'n_ctx': 4096}])

    def screen(self, now, width=120, height=40):
        return [deck.ANSI.sub('', line) for line in
                deck.render(self.monitor.snapshot(now), width, height, {'infrastructure': True})]

    def gpubox_trend_line(self, lines):
        start = next(i for i, line in enumerate(lines) if 'GPUBOX' in line)
        return next(line for line in lines[start:] if 'decode' in line and 'prefill' in line and 'tok/s' in line)

    # --- finding #11: no source of rates -> no 0.0 on the host trend row
    def test_11_silent_engine_with_busy_gpu_shows_no_zero_rate(self):
        self.host.ingest(None, dict(gpus=[dict(name='AMD GPU', util=98)]), 9)
        self.host.ingest('Inference', self.sample, 10)                 # slots once, then the engine goes silent
        for t in (11, 20, 26, 27):
            self.host.ingest(None, dict(gpus=[dict(name='AMD GPU', util=98)], ram_available=20e9, ram_total=60e9), t)
        line = self.gpubox_trend_line(self.screen(27))
        self.assertNotRegex(line, r'(?<![\d.])0\.0 +tok/s', line)

    def test_11_measured_idle_still_reads_zero(self):
        for t in (1, 2, 3):
            self.host.ingest(None, dict(gpus=[dict(name='AMD GPU', util=5)], ram_available=20e9, ram_total=60e9), t)
            self.host.ingest('Inference', self.sample, t)
        line = self.gpubox_trend_line(self.screen(3))
        self.assertRegex(line, r'decode\b.*(?<![\d.])0\.0 +tok/s', line)

    # --- finding #12: rows from before an engine/model switch are visibly set apart, block height unchanged
    def history(self, switch):
        busy = dict(self.sample)
        self.host.ingest('Inference', busy, 1)
        old = [dict(slot=0, task=t, end=0.1 * t, source='metrics', status='done') for t in range(1, 6)]
        new = [dict(slot=0, task=t, end=1.0 + 0.1 * t, source='metrics', status='length') for t in range(11, 16)]
        if switch:
            self.ep.recent = old
            self.host.ingest('Inference', dict(busy, models=['other']), 2)
            self.ep.recent = new
        else:
            self.setUp()                                                # same model name on screen, no switch
            busy = dict(self.sample, models=['other'])
            self.host.ingest('Inference', busy, 1)
            self.host.ingest('Inference', busy, 2)
            self.ep.recent = old + new

    def render_case(self, switch, height, raw=False):
        self.setUp()
        self.history(switch)
        lines = deck.render(self.monitor.snapshot(2), 145, height)
        return lines if raw else [deck.ANSI.sub('', line) for line in lines]

    @staticmethod
    def request_rows(lines):
        return [i for i, line in enumerate(lines) if REQUEST.match(line)]

    def test_12_rows_before_a_switch_are_set_apart(self):
        plain = self.render_case(False, 48)
        marked = self.render_case(True, 48)
        new_rows = [i for i, line in enumerate(marked) if line.startswith('    length ')]
        old_rows = [i for i, line in enumerate(marked) if line.startswith('    done ')]
        self.assertTrue(new_rows and old_rows, 'both generations of rows must stay listed')
        self.assertLess(max(new_rows), min(old_rows))
        between = [line for line in marked[max(new_rows) + 1:min(old_rows)] if line.strip()]
        old_plain = [line for line in plain if line.startswith('    done ')]
        old_marked = [line for line in marked if line.startswith('    done ')]
        # A colour-only marking (e.g. greyed-out rows) also sets the rows apart on screen: compare with ANSI kept.
        old_raw = lambda lines: [line for line in lines if deck.ANSI.sub('', line).startswith('    done ')]
        coloured = old_raw(self.render_case(True, 48, raw=True))
        coloured_plain = old_raw(self.render_case(False, 48, raw=True))
        self.assertTrue(between or old_marked != old_plain[:len(old_marked)]
                        or coloured != coloured_plain[:len(coloured)],
                        'no separator line and old rows look the same as without a switch, in text and colour')

    def test_12_switch_marker_keeps_the_screen_layout(self):
        for height in (48, 30, 26, 24):
            plain = self.render_case(False, height)
            marked = self.render_case(True, height)
            self.assertEqual(len(plain), len(marked), height)
            rows = self.request_rows(plain)
            if not rows:
                continue
            # The block is where the plain screen has its request rows; a marker may replace a row inside it.
            first, last = rows[0], rows[-1]
            self.assertEqual(plain[:first] + plain[last + 1:], marked[:first] + marked[last + 1:],
                             f'lines outside the recent block changed at height {height}')
            self.assertTrue(all(first <= i <= last for i in self.request_rows(marked)), f'rows left the block at {height}')

    # --- observation (not in the prompt): same model after a data gap
    def test_obs_same_model_after_a_gap_is_not_called_a_switch(self):
        busy = dict(self.sample)
        self.host.ingest('Inference', busy, 1)
        self.ep.recent = [dict(slot=0, task=8, end=0.5, source='metrics', status='done')]
        self.host.ingest('Inference', busy, 40)                        # same model, 39 s without data
        self.ep.recent = [dict(slot=0, task=9, end=39.5, source='metrics', status='length')]
        lines = [deck.ANSI.sub('', line) for line in deck.render(self.monitor.snapshot(40), 145, 48)]
        new = next(i for i, line in enumerate(lines) if line.startswith('    length '))
        old = next(i for i, line in enumerate(lines) if line.startswith('    done '))
        between = [line for line in lines[new + 1:old] if line.strip()]
        self.assertFalse(between, f'gap with the same model shows: {between}')


if __name__ == '__main__':
    unittest.main()
