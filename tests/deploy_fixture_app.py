#!/usr/bin/env python3
"""Controllable App substitute for Deploy workstation and systemd tests."""

import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--python")
    parser.add_argument("--ready-fd", type=int)
    args = parser.parse_args()
    root = args.config.parent
    plan = json.loads((root / "fixture.json").read_text())
    sequence_file = root / "fixture-count"
    index = int(sequence_file.read_text()) if sequence_file.exists() else 0
    case = plan[min(index, len(plan) - 1)]
    attempt = root / f"attempt-{index}"
    attempt.mkdir()
    fd = args.ready_fd
    if fd is not None:
        os.set_inheritable(fd, False)

    def on_term(sig, frame):
        (attempt / "term").touch()
        if case.get("hold_term"):
            until(attempt / "exit")
        if not case.get("ignore_term"):
            if case.get("ready", True):
                sys.exit(0)
            signal.signal(signal.SIGTERM, signal.SIG_DFL)
            os.kill(os.getpid(), signal.SIGTERM)

    signal.signal(signal.SIGTERM, on_term)
    if case.get("worker"):
        child = subprocess.Popen(
            [sys.executable, "-c", "import time; time.sleep(300)"],
            start_new_session=True,
        )
        (attempt / "worker").write_text(str(child.pid))
    if case.get("exited_worker"):
        # Leave an already-exited descendant for the unit subreaper.
        subprocess.Popen([sys.executable, "-c", "pass"], start_new_session=True)
    sequence_file.write_text(str(index + 1))
    (attempt / "pid").write_text(str(os.getpid()))
    (root / "logs").mkdir(exist_ok=True)
    with (root / "logs/application.log").open("a") as log:
        log.write("fixture started\n")

    if case.get("hold_ready"):
        until(attempt / "ready")
    if fd is not None and (case.get("ready", True) or case.get("eof")):
        if case.get("ready", True):
            os.write(fd, b"READY\n")
        os.close(fd)
        (attempt / "notified").touch()
    until(attempt / "exit")
    return case.get("exit_code", 0)


def until(path):
    while not path.exists():
        time.sleep(0.01)


if __name__ == "__main__":
    raise SystemExit(main())
