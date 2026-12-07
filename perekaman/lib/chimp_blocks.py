"""Game blocks of protocol C8 (tes urutan angka): the number-sequence game window, opened and closed by the schedule.

Used by run_session.py (C8_tes_urutan_angka) and mock_session.py (C8_mock, tidak disertakan).
- cue game_open_<block>: start perekaman/chimp_game.py as its own process. The window shows
  the rules and a countdown, starts by itself exactly at block_start <block> and stops exactly at
  block_end <block> (--mulai-mono/--akhir-mono, the same time.monotonic() clock as events.csv).
- block_end <block>: read that game's score from its summary file (waits up to 3 s for it).
- "{skor1}" in a spoken text is replaced by the chimp1 score.
- C8-L blocks (C8L_mock_u*): game options n_tetap (fixed number count) and selalu_terlihat (numbers never
  hidden) become --n-tetap / --selalu-terlihat; their number of completed rounds is logged as game_tahap_berhasil.
- C8A blocks (C8A_mock_u*, "chimp acak"): game options acak_detik (seconds from block start, scaled with the
  block length) and acak_kontrol become --acak-detik / --acak-kontrol.
Game logs land in the session folder: <pid>_<block>_<time>_{percobaan.csv,klik.csv,ringkasan.json}.
"""
import glob
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.join(os.path.dirname(HERE), "chimp_game.py")
CLOSE_AFTER_S = 1.5          # "Waktu habis" stays on screen this long, then the window closes
SCORE_WAIT_S = 3.0


def uses_games(spec):
    return any(b.get("game") for b in spec["blocks"])


class ChimpBlocks:
    def __init__(self, spec, schedule, t0, folder, pid, seed, fullscreen=True, popen=subprocess.Popen):
        self.blocks = {b["name"]: b for b in spec["blocks"]}
        self.start = {v: t for t, k, v, _ in schedule if k == "block_start"}
        self.end = {v: t for t, k, v, _ in schedule if k == "block_end"}
        self.t0, self.folder, self.pid, self.seed = t0, folder, pid, seed
        self.fullscreen, self.popen = fullscreen, popen
        self.score, self.summary, self.proc, self.cmd = {}, {}, {}, {}

    def speech(self, text):
        if text and "{skor1}" in text:
            s = self.score.get("chimp1")
            text = text.replace("{skor1}", str(s) if s is not None else "belum tercatat")
        return text

    def event(self, kind, value):
        """Call after a schedule event was logged. Returns extra (kind, value) rows for events.csv."""
        if kind == "cue" and value.startswith("game_open_"):
            block = value[len("game_open_"):]
            self.open(block)
            return [("game_open", block)]
        if kind == "block_end" and value in self.proc:
            self.score[value] = self.read_score(value)
            rows = [("game_score", "%s=%s" % (value, self.score[value]))]
            done = (self.summary.get(value) or {}).get("n_berhasil")
            if done is not None:
                rows.append(("game_tahap_berhasil", "%s=%s" % (value, done)))
            return rows
        return []

    def open(self, block):
        g = self.blocks[block]["game"]
        cmd = [sys.executable, GAME, "--pid", self.pid, "--blok", block, "--mode", "uji", "--out", self.folder,
               "--mulai-mono", "%.6f" % (self.t0 + self.start[block]),
               "--akhir-mono", "%.6f" % (self.t0 + self.end[block]),
               "--tutup-otomatis", str(CLOSE_AFTER_S), "--seed", str(self.seed * 10 + len(self.proc) + 1)]
        if not g.get("latihan", True):
            cmd.append("--tanpa-latihan")
        if g.get("n_tetap"):
            cmd += ["--n-tetap", str(g["n_tetap"])]
        if g.get("selalu_terlihat"):
            cmd.append("--selalu-terlihat")
        if g.get("acak_detik"):
            # seconds from block start; scaled with the block when a rehearsal runs at --skala != 1
            scale = (self.end[block] - self.start[block]) / float(self.blocks[block]["seconds"])
            cmd += ["--acak-detik", ",".join("%.3f" % (t * scale) for t in g["acak_detik"])]
            if g.get("acak_kontrol"):
                cmd.append("--acak-kontrol")
        target = g.get("target")
        if target and self.score.get(target) is not None:
            cmd += ["--target", str(self.score[target])]
        if self.fullscreen:
            cmd.append("--layar-penuh")
        self.cmd[block] = cmd
        self.proc[block] = self.popen(cmd)

    def read_score(self, block, wait=SCORE_WAIT_S):
        deadline = time.monotonic() + wait
        pattern = os.path.join(self.folder, "%s_%s_*_ringkasan.json" % (self.pid, block))
        while True:
            files = sorted(glob.glob(pattern))
            if files:
                try:
                    with open(files[-1]) as f:
                        summary = json.load(f)
                    self.summary[block] = summary
                    return summary["skor_tertinggi"]
                except (ValueError, KeyError, OSError):   # still being written
                    pass
            if time.monotonic() > deadline:
                return None
            time.sleep(0.05)

    def close(self):
        for p in self.proc.values():
            if p.poll() is None:
                p.terminate()
