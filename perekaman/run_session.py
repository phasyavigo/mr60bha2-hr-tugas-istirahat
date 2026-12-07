#!/usr/bin/env python3
"""Record one condition for one participant: MR60BHA2 radar + Polar H10.

    python run_session.py --participant P01 --condition C1_duduk_diam
    python run_session.py --list            # conditions and durations
    python run_session.py --test-voice      # check the spoken cues on this computer
    python run_session.py --test-h10 --h10 <ID>   # 30 s H10 check: ECG ~130/s and ACC ~50/s (strap worn)
    python run_session.py --participant P01 --condition C5_stres --dry-run
    python run_session.py --participant P01 --condition C6_stres_diam --dry-run
    python run_session.py --participant P05 --condition C8_tes_urutan_angka --h10 <ID>
    python run_session.py --participant P05 --condition C8M_motorik_awal --h10 <ID>   # or C8M_motorik_akhir

(python = .venv/bin/python on macOS/Linux, .venv\\Scripts\\python on Windows)

Flow: checks participants.csv (ID present, consent = yes) -> operator confirms
the setup -> recorder starts (radar USB + H10 BLE) -> warm-up -> radar version
check (v1.6.12 only) -> collection mode ON -> spoken protocol blocks ->
collection OFF -> a short normal-mode tail. Everything lands in
data/<participant>/<participant>_<condition>_<timestamp>/ (recorder files +
events.csv + session_info.json). Ctrl+C stops early and still sends OFF.

Requires the ESP32 firmware in firmware/esp32 (CMD path, 460800 radar UART)
and the 460800-baud radar application (see firmware/README.md).
"""
import argparse
import csv
import datetime as dt
import json
import os
import signal
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "lib"))

from hrv.recorder import Recorder          # noqa: E402
from platform_io import find_xiao_ports, speak, speech_engine  # noqa: E402
from hrv.session import RADAR_RAW          # noqa: E402
from chimp_blocks import ChimpBlocks, uses_games  # noqa: E402

from protocols import (CONDITIONS, PROTOCOL_VERSION, build_schedule,  # noqa: E402
                       total_seconds)

EXPECTED_VERSION = "0401060C"
PRE_S, POST_S = 5.0, 10.0


def participant_ok(pid):
    path = os.path.join(HERE, "participants.csv")
    with open(path) as f:
        for row in csv.DictReader(f):
            if row["participant_id"].strip() == pid:
                return row.get("consent", "").strip().lower() == "yes", row
    return False, None


class EventLog:
    def __init__(self, folder):
        self.f = open(os.path.join(folder, "events.csv"), "w", newline="", buffering=1)
        self.w = csv.writer(self.f)
        self.w.writerow(["host_t", "kind", "value"])

    def write(self, kind, value):
        self.w.writerow(["%.6f" % time.monotonic(), kind, value])


def radar_version(folder):
    path = os.path.join(folder, RADAR_RAW)
    if not os.path.exists(path):
        return None
    with open(path) as f:
        for line in f:
            p = line.strip().split(",")
            if len(p) == 6 and p[3] == "FFFF":
                return p[5]
    return None


def wait_for(rec, cond, timeout):
    t0 = time.time()
    while time.time() - t0 < timeout and (rec.phase == "idle" or rec.is_running()):
        if cond():
            return True
        time.sleep(0.1)
    return cond()


def run_protocol(rec, a, status):
    if not wait_for(rec, lambda: rec.phase == "measuring", a.warmup + 180):
        status["error"] = "measurement never started"
        rec.log("protocol: measurement never started")
        rec.stop()
        return
    missing = [k for k in ("radar", "h10") if k not in rec.state["first"]]
    if missing:                          # no reference ECG = nothing to validate against
        status["error"] = "no data from %s" % ", ".join(missing)
        rec.log("protocol: no data from %s - stopping before the protocol" % ", ".join(missing))
        rec.stop()
        return
    log = EventLog(rec.folder)
    status["log"] = log
    rec.send_radar("VER")
    if not wait_for(rec, lambda: radar_version(rec.folder) is not None, 5):
        status["error"] = "no radar version reply"
        rec.log("protocol: no radar version reply - collection NOT enabled")
        rec.stop()
        return
    ver = radar_version(rec.folder)
    log.write("radar_version", ver)
    if ver != EXPECTED_VERSION:
        status["error"] = "radar version %s" % ver
        rec.log("protocol: radar version %s != %s - stopping" % (ver, EXPECTED_VERSION))
        rec.stop()
        return
    time.sleep(PRE_S)
    rec.send_radar("ON")
    log.write("collection", "ON")
    status["on"] = True
    time.sleep(3.0)                      # first tiles arrive, then block 0 starts
    t0 = time.monotonic()
    schedule = build_schedule(a.condition, seed=a.seed)
    spec = CONDITIONS[a.condition]
    games = ChimpBlocks(spec, schedule, t0, rec.folder, a.participant, a.seed) if uses_games(spec) else None
    status["games"] = games
    try:
        for t, kind, value, speech in schedule:
            while time.monotonic() - t0 < t:
                if not rec.is_running():
                    return
                time.sleep(0.02)
            if games:
                speech = games.speech(speech)          # {skor1} -> chimp1 score
            log.write(kind, value)
            if speech:
                speak(speech)
            if kind != "cue":
                rec.log("protocol: %s %s" % (kind, value))
            for k, v in (games.event(kind, value) if games else ()):
                log.write(k, v)
                rec.log("protocol: %s %s" % (k, v))
    finally:
        if games:
            games.close()
        rec.send_radar("OFF")
        log.write("collection", "OFF")
        status["on"] = False


def test_h10(h10, seconds=30.0, out=None, on_log=print):
    """Stream the worn H10 alone (no radar) and report ECG/ACC sample rates.
    Nothing is kept unless ``out`` is given. Returns (ok, rates)."""
    import shutil
    import tempfile
    tmp = out or tempfile.mkdtemp(prefix="h10test_")
    try:
        rec = Recorder("h10test", seconds, 0, "none", h10, "none", tmp, on_log=on_log, h10_acc=True)
        rec.run()
        rows = rec.meta.get("rows", {})
        span = max(1e-9, rec.meta.get("end_host_t", 0) - (rec.state["first"].get("h10") or rec.t_begin))
        rates = {"ecg_per_s": rows.get("h10_ecg", 0) / span, "acc_per_s": rows.get("h10_acc", 0) / span,
                 "rr": rows.get("h10_rr", 0)}
        ok = rates["ecg_per_s"] > 115 and rates["acc_per_s"] > 40
        return ok, rates
    finally:
        if out is None:
            shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--participant")
    ap.add_argument("--condition", choices=sorted(CONDITIONS))
    ap.add_argument("--list", action="store_true", help="list conditions and exit")
    ap.add_argument("--test-voice", action="store_true", help="speak a test cue and exit")
    ap.add_argument("--test-h10", action="store_true",
                    help="30 s check of the worn H10 alone: ECG ~130/s and accelerometer ~50/s, then exit")
    ap.add_argument("--dry-run", action="store_true", help="speak the schedule (fast) without hardware")
    ap.add_argument("--warmup", type=float, default=60.0)
    ap.add_argument("--distance-cm", type=float, default=50.0)
    ap.add_argument("--port")
    ap.add_argument("--h10", help="H10 device ID printed on the strap (recommended)")
    ap.add_argument("--no-acc", action="store_true",
                    help="do not record the H10 chest accelerometer (h10_acc.csv; on by default from P05)")
    ap.add_argument("--seed", type=int, default=None, help="PASAT digit seed (default: random)")
    ap.add_argument("--yes", action="store_true", help="skip the setup confirmation")
    ap.add_argument("--notes", default="")
    a = ap.parse_args()

    if a.test_voice:
        print("speech engine:", speech_engine()[0])
        speak("Tes suara. Tarik napas. Buang napas.")
        time.sleep(4)
        return 0
    if a.test_h10:
        if not a.h10:
            print("WARNING: no --h10 ID given: connecting to the first Polar device found")
        ok, r = test_h10(a.h10)
        print("\nH10: ECG %.1f/s (expected ~130), ACC %.1f/s (expected ~50), RR %d intervals -> %s"
              % (r["ecg_per_s"], r["acc_per_s"], r["rr"], "OK" if ok else "CHECK"))
        if not ok and r["ecg_per_s"] > 115:
            print("ECG is fine; only the accelerometer is missing. Sessions can still run "
                  "(motion reference absent); report the log above.")
        return 0 if ok else 1
    if a.list:
        for c, spec in CONDITIONS.items():
            print(f"{c:24s} {total_seconds(c):5.0f} s  {spec['posture']:9s} "
                  + ", ".join(f"{b['name']}({b['seconds']}s)" for b in spec["blocks"]))
        return 0
    if not a.participant or not a.condition:
        ap.error("--participant and --condition are required")

    ok, row = participant_ok(a.participant)
    if not ok:
        sys.exit("participant %s missing from participants.csv or consent != yes" % a.participant)
    spec = CONDITIONS[a.condition]
    seed = a.seed if a.seed is not None else int(time.time()) % 100000
    a.seed = seed

    if a.dry_run:
        print("dry run, schedule 10x faster:")
        t0 = time.monotonic()
        for t, kind, value, speech in build_schedule(a.condition, seed=seed):
            while time.monotonic() - t0 < t / 10:
                time.sleep(0.01)
            print(f"{t:7.1f}s {kind:12s} {value:14s} {speech or ''}")
        return 0

    if a.port is None and not find_xiao_ports():
        sys.exit("no XIAO serial port found. Re-plug the XIAO USB cable, then run\n"
                 "  python firmware/check_radar.py --collection   (must print OK)")
    if not a.h10:
        print("WARNING: no --h10 ID given: connecting to the first Polar device found")

    print(f"\nParticipant {a.participant}, condition {a.condition} ({total_seconds(a.condition):.0f} s "
          f"+ {a.warmup:.0f} s warm-up)\nSetup: {spec['setup']}\n"
          "Check: H10 strap moistened and worn, no other app connected to it, "
          "only the participant in front of the radar, phone silent.")
    ratings_spec = spec.get("ratings", {})
    ratings = {}
    if not a.yes:
        for key, prompt in ratings_spec.get("before", ()):
            ratings[key] = input(prompt).strip()
    if not a.yes:
        input("Press Enter to start recording ...")

    out = os.path.join(HERE, "data", a.participant)
    os.makedirs(out, exist_ok=True)
    duration = PRE_S + 3.0 + total_seconds(a.condition) + POST_S
    rec = Recorder("%s_%s" % (a.participant, a.condition), duration, a.warmup, a.port, a.h10, "none",
                   out, spec["posture"], a.distance_cm,
                   "protocol %s %s. %s" % (PROTOCOL_VERSION, a.condition, a.notes), 5.0,
                   on_log=lambda line: print(line, flush=True), h10_acc=not a.no_acc)
    status = {"on": False}

    def shutdown(*_):
        if status.get("games"):
            status["games"].close()
        if status.get("on"):
            rec.send_radar("OFF")
            time.sleep(0.5)
        rec.stop()
    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)
    th = threading.Thread(target=run_protocol, args=(rec, a, status), daemon=True)
    th.start()
    rec.run()
    th.join(timeout=5)

    failure = "; ".join(e for e in (rec.error, status.get("error")) if e)
    if not a.yes and not failure:
        for key, prompt in ratings_spec.get("after", ()):
            ratings[key] = input(prompt).strip()
    info = {
        "participant": a.participant, "condition": a.condition, "posture": spec["posture"],
        "protocol_version": PROTOCOL_VERSION, "distance_cm": a.distance_cm, "pasat_seed": seed,
        "voice": speech_engine()[0], "recorded_wall": dt.datetime.now().astimezone().isoformat(),
        "recorder_phase": rec.phase, "error": failure or None,
        "stress_rating_before": ratings.get("stress_rating_before"),
        "stress_rating_task": ratings.get("stress_rating_task"),
        **{k: v for k, v in ratings.items() if k not in ("stress_rating_before", "stress_rating_task")},
        "devices": rec.meta.get("devices", {}), "notes": a.notes,
        "h10_acc": not a.no_acc, "h10_acc_rows": rec.meta.get("rows", {}).get("h10_acc", 0),
    }
    if status.get("games"):
        info["skor_game"] = status["games"].score
    with open(os.path.join(rec.folder, "session_info.json"), "w") as f:
        json.dump(info, f, indent=2)
    print("saved", rec.folder)
    if not a.no_acc and not info["h10_acc_rows"]:
        print("WARNING: no H10 accelerometer data (h10_acc.csv is empty). ECG is unaffected; "
              "the motion reference is missing for this session.")
    if status.get("games"):
        print("skor game:", ", ".join("%s = %s" % kv for kv in status["games"].score.items()) or "-")
    if failure:
        print("\nRECORDING FAILED: %s\nThe protocol did not run. Move this folder to aborted/, "
              "fix the cause, then record again." % failure)
        return 1
    if spec.get("after"):
        print("\n>>> " + spec["after"] + "\n")
    print("sesi tersimpan di", rec.folder)
    print("QC dan analisis: lihat analisis/ (notebook, Bagian 5 untuk QC)")
    return 0 if rec.phase == "done" and not status.get("error") else 1


if __name__ == "__main__":
    sys.exit(main())
