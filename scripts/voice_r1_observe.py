"""Operator-only Voice R1 timing/RSS observation; loaded by a private sitecustomize.

Not imported by normal App startup. The operator sets VR1_OBSERVATIONS and puts
``from scripts.voice_r1_observe import install; install()`` in sitecustomize.py.
The original composition, hardware playback and input flows remain in control.
"""
from __future__ import annotations

import atexit
import json
import os
from pathlib import Path
import threading
import time


def install() -> None:
    # Apply the normal entry point's thread policy before composition imports.
    import sbd.main  # noqa: F401
    from sbd.core.m3_composition import M3Composition

    destination = Path(os.environ["VR1_OBSERVATIONS"])
    lock = threading.Lock()
    stopped = threading.Event()
    samples: dict[int, int] = {}
    started: list[int | None] = [None]
    original = M3Composition.__call__

    def memory_kb() -> int:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1])
        raise RuntimeError("MEMAVAILABLE_UNAVAILABLE")

    def emit(event: str, **values) -> None:
        with lock:
            with destination.open("a") as output:
                output.write(json.dumps({"event": event, "monotonic_ns": time.monotonic_ns(),
                                         **values}, separators=(",", ":")) + "\n")

    def configured(self, rm, bus, config):
        result = original(self, rm, bus, config)
        speak = self._speak_worker
        tts = speak._tts
        before_start = speak._before_start
        native = speak._audio_output._output
        original_observe = native._observe

        async def beginning():
            started[0] = time.monotonic_ns()
            emit("speak_begin", mem_available_kb=memory_kb())
            if before_start is not None:
                await before_start()

        def audio(node):
            if node == "audio_first_write" and started[0] is not None:
                now = time.monotonic_ns()
                emit("first_audio_write", wait_ms=(now - started[0]) / 1_000_000,
                     mem_available_kb=memory_kb())
                started[0] = None
            if original_observe is not None:
                original_observe(node)

        speak._before_start = beginning
        native._observe = audio

        def sample():
            ready_seen = False
            while not stopped.wait(0.1):
                identity = tts.backend_identity()
                pid = identity["pid"]
                if pid and identity["live"]:
                    try:
                        lines = Path(f"/proc/{pid}/status").read_text().splitlines()
                        hwm = next(int(line.split()[1]) for line in lines if line.startswith("VmHWM:"))
                        if hwm > samples.get(pid, 0):
                            samples[pid] = hwm
                            emit("tts_hwm", pid=pid, vm_hwm_kb=hwm)
                        if not ready_seen:
                            emit("tts_ready", mem_available_kb=memory_kb(),
                                 volume_percent=config.core.audio.output.volume_percent,
                                 r1_selected=config.action.tts.voice_profile == "r1")
                            ready_seen = True
                    except (OSError, StopIteration):
                        pass
            emit("final_memory", mem_available_kb=memory_kb())

        threading.Thread(target=sample, daemon=True, name="vr1-observer").start()
        return result

    M3Composition.__call__ = configured

    def finish():
        stopped.set()
        emit("process_exit", mem_available_kb=memory_kb())

    atexit.register(finish)
