"""Linux process creation timestamps on the application's monotonic clock."""

import os
from pathlib import Path
import time


def process_start_monotonic_ns() -> int | None:
    """Return the kernel start time, at /proc clock-tick precision, when available."""
    if not hasattr(time, "CLOCK_BOOTTIME"):
        return None
    try:
        # Field 22 follows the process name, which can contain spaces or ')'.
        fields = Path("/proc/self/stat").read_bytes().rsplit(b")", 1)[1].split()
        start_ticks = int(fields[19])
        ticks_per_second = os.sysconf("SC_CLK_TCK")
        before_ns = time.monotonic_ns()
        boottime_ns = time.clock_gettime_ns(time.CLOCK_BOOTTIME)
        after_ns = time.monotonic_ns()
    except (IndexError, OSError, ValueError):
        return None
    if ticks_per_second <= 0:
        return None

    # /proc start ticks include time spent suspended, unlike CLOCK_MONOTONIC.
    start_boottime_ns = start_ticks * 1_000_000_000 // ticks_per_second
    monotonic_at_sample_ns = (before_ns + after_ns) // 2
    started_ns = start_boottime_ns - boottime_ns + monotonic_at_sample_ns
    return started_ns if 0 <= started_ns <= after_ns else None
