"""Managed App subprocess and Linux unit cleanup."""

import asyncio
import ctypes
import os
from pathlib import Path
import signal
import subprocess

UNIT = "snowboard-management.service"
CGROUP = f"/system.slice/{UNIT}"


def enable_subreaper():
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(36, 1, 0, 0, 0) != 0:  # PR_SET_CHILD_SUBREAPER
        errno = ctypes.get_errno()
        raise OSError(errno, os.strerror(errno))


def unit_members_file() -> Path:
    root = Path("/sys/fs/cgroup")
    if not (root / "cgroup.controllers").is_file():
        raise RuntimeError("management requires cgroup v2")
    if f"0::{CGROUP}" not in Path("/proc/self/cgroup").read_text().splitlines():
        raise RuntimeError(f"management must run in {UNIT}")
    result = subprocess.run(
        ["systemctl", "show", "-p", "ControlGroup", "-p", "MainPID", UNIT],
        check=True, capture_output=True, text=True, timeout=5,
    )
    properties = dict(line.split("=", 1) for line in result.stdout.splitlines())
    if properties != {"ControlGroup": CGROUP, "MainPID": str(os.getpid())}:
        raise RuntimeError("management is not the main process of its dedicated unit")
    return root / CGROUP.lstrip("/") / "cgroup.procs"


def reap_adopted():
    # Call after asyncio has collected the direct child and any other handles.
    while True:
        try:
            if os.waitpid(-1, os.WNOHANG)[0] == 0:
                return
        except ChildProcessError:
            return


async def clean_unit(members_file: Path) -> bool:
    """Return whether any live worker needed a signal."""
    own_pid = os.getpid()
    loop = asyncio.get_running_loop()
    handled_workers = False

    def members():
        return set(map(int, members_file.read_text().split())) - {own_pid}

    for sig in (signal.SIGTERM, signal.SIGKILL):
        deadline = loop.time() + 5
        # Keep signaled pidfds open during this phase so each live process is
        # signaled only once. Drop an entry if that PID exits and is reused.
        sent = {}
        try:
            while True:
                reap_adopted()
                living = members()
                if not living:
                    reap_adopted()
                    return handled_workers
                for pid, fd in list(sent.items()):
                    try:
                        signal.pidfd_send_signal(fd, 0)
                    except ProcessLookupError:
                        os.close(sent.pop(pid))
                if loop.time() >= deadline:
                    break
                for pid in living - sent.keys():
                    try:
                        fd = os.pidfd_open(pid)
                    except ProcessLookupError:
                        continue
                    try:
                        if pid in members():
                            signal.pidfd_send_signal(fd, sig)
                            handled_workers = True
                            sent[pid] = fd
                    except ProcessLookupError:
                        pass
                    finally:
                        if pid not in sent:
                            os.close(fd)
                await asyncio.sleep(0.05)
        finally:
            for fd in sent.values():
                os.close(fd)
    raise RuntimeError("APP_CLEANUP_FAILED: unit still has live workers")


class ReadyPipe:
    def __init__(self):
        self.read_fd, self.write_fd = os.pipe2(os.O_CLOEXEC | os.O_NONBLOCK)
        self.loop = asyncio.get_running_loop()
        self.ready = self.loop.create_future()
        self.buffer = bytearray()

    async def spawn(self, settings):
        env = os.environ.copy()
        env.pop("NOTIFY_SOCKET", None)
        try:
            proc = await asyncio.create_subprocess_exec(
                str(settings.launcher), "--config", str(settings.app_config),
                "--python", str(settings.python), "--ready-fd", str(self.write_fd),
                cwd=settings.root, env=env, pass_fds=(self.write_fd,),
            )
        finally:
            os.close(self.write_fd)
        self.loop.add_reader(self.read_fd, self._read)
        return proc

    def _read(self):
        try:
            data = os.read(self.read_fd, 7 - len(self.buffer))
        except BlockingIOError:
            return
        except OSError:
            data = b""
        self.buffer.extend(data)
        message = bytes(self.buffer)
        if data and len(message) < 6 and b"READY\n".startswith(message):
            return
        self.loop.remove_reader(self.read_fd)
        self.ready.set_result("READY" if message == b"READY\n" else "INVALID" if data else "EOF")

    def close(self):
        self.loop.remove_reader(self.read_fd)
        os.close(self.read_fd)
