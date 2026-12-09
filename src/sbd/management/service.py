"""Serialized App lifecycle. All state transitions run on one event loop."""

import asyncio
import logging
import signal
from dataclasses import dataclass
from contextlib import suppress

from .process import ReadyPipe
from .sbdctl import SUCCESS

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Failure:
    code: str
    returncode: int | None = None

    def response(self):
        rc = self.returncode
        return {
            "code": self.code,
            "exit_code": rc if rc is not None and rc >= 0 else None,
            "signal": -rc if rc is not None and rc < 0 else None,
        }


class Clock:
    def now(self):
        return asyncio.get_running_loop().time()

    async def sleep_until(self, deadline):
        await asyncio.sleep(max(0, deadline - self.now()))


class Management:
    def __init__(self, settings, hardware, cleanup, *, clock=None, poweroff=None):
        self.settings = settings
        self.hardware = hardware
        self.cleanup = cleanup
        self.clock = clock or Clock()
        self.poweroff = poweroff
        self.poweroff_failure_until = None
        self.state = "IDLE"
        self.last_error = None
        self.retries_used = 0
        self.proc = None
        self.stopping = asyncio.Event()
        self.shutdown = asyncio.Event()
        self.stop_deadline = None
        self.restart_pending = False
        self.retry_cancelled = False
        self.task = None
        self.fatal = None

    def _state(self, state):
        self.state = state
        log.info("APP_STATE %s retries_used=%d", state, self.retries_used)

    def command(self, command):
        code = self._handle_command(command)
        response = {
            "ok": code in SUCCESS, "code": code, "state": self.state,
            "retries_used": self.retries_used,
        }
        if command == "status":
            response["app_pid"] = self.proc.pid if self.proc is not None else None
            response["last_error"] = self.last_error.response() if self.last_error else None
        return response

    def _handle_command(self, command):
        if command == "status":
            return "STATUS"
        if self.shutdown.is_set() or self.state == "POWERING_OFF":
            return "BUSY"
        if self.state == "ERROR":
            return "APP_FAILED_LOCKED"
        if command == "stop":
            if self.state == "IDLE":
                return "ALREADY_STOPPED"
            if self.state == "STOPPING":
                self.restart_pending = False
                self.retry_cancelled = True
                return "ALREADY_STOPPING"
            if self.state == "RETRY_WAIT":
                self.stopping.set()
                self.last_error = None
                self._state("IDLE")
                return "ACCEPTED"
            self._request_stop()
            return "ACCEPTED"
        if self.state == "IDLE":
            self._begin()
            return "ACCEPTED"
        if self.state in {"STARTING", "RUNNING"} and command == "start":
            return "ALREADY_ACTIVE"
        if self.state == "RUNNING" and command == "restart":
            self.restart_pending = True
            self._request_stop()
            return "ACCEPTED"
        return "BUSY"

    def button_start(self):
        if self.state == "IDLE":
            self.command("start")

    def button_poweroff(self):
        if (self.state != "IDLE" or self.shutdown.is_set() or self.poweroff is None):
            return
        self.poweroff_failure_until = None
        self._state("POWERING_OFF")
        self.task = asyncio.create_task(self._poweroff(self.task))

    async def _poweroff(self, previous):
        if previous is not None:
            await previous
        if self.shutdown.is_set():
            return
        try:
            await self.hardware.show_poweroff()
            await self.poweroff()
        except Exception:
            log.exception("PI_POWER_OFF_FAILED")
            self.poweroff_failure_until = self.clock.now() + 3
            self._state("IDLE")

    def request_shutdown(self):
        self.shutdown.set()
        self.restart_pending = False
        self.retry_cancelled = True
        if self.state in {"STARTING", "RUNNING"}:
            self._request_stop()
        else:
            self.stopping.set()

    def _request_stop(self):
        self.stop_deadline = self.clock.now() + self.settings.stop_seconds
        self._state("STOPPING")
        self.stopping.set()

    def _begin(self):
        self.retries_used = 0
        self.last_error = None
        self.poweroff_failure_until = None
        self.stop_deadline = None
        self.retry_cancelled = False
        self.stopping = asyncio.Event()
        self._state("STARTING")
        previous = self.task
        self.task = asyncio.create_task(self._run(previous))

    async def _run(self, previous):
        try:
            # A new start immediately after a retry cancellation must wait
            # for the old task to observe its own cancellation event.
            if previous is not None:
                await previous
            while not self.shutdown.is_set():
                failure, retry, retry_at = await self._attempt()
                if self.shutdown.is_set():
                    return
                if failure is None and self.restart_pending:
                    self.restart_pending = False
                    self.stop_deadline = None
                    self.stopping.clear()
                    self.retries_used = 0
                    self.last_error = None
                    self._state("STARTING")
                    continue
                self.restart_pending = False
                self.last_error = failure
                if failure is None:
                    await self.hardware.acquire()
                    if not self.shutdown.is_set():
                        self._state("IDLE")
                    return
                log.warning("APP_FAILURE %s returncode=%s", failure.code, failure.returncode)
                if not retry or self.retry_cancelled or self.retries_used >= 2:
                    self._state("ERROR")
                    await self.hardware.acquire()
                    return
                self.retries_used += 1
                self.stop_deadline = None
                self._state("RETRY_WAIT")
                # Capture this event before command admission can begin a new round.
                stop_event = self.stopping
                stopped = asyncio.create_task(stop_event.wait())
                try:
                    await self.hardware.acquire()
                    await self._wait(stopped, deadline=retry_at)
                    if stop_event.is_set() or self.shutdown.is_set():
                        return
                finally:
                    stopped.cancel()
                self._state("STARTING")
        except Exception as exc:
            self.fatal = exc
            self.request_shutdown()

    async def _wait(self, *tasks, deadline=None):
        timer = None
        if deadline is not None:
            timer = asyncio.create_task(self.clock.sleep_until(deadline))
            tasks = (*tasks, timer)
        try:
            await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        finally:
            if timer is not None:
                timer.cancel()

    async def _attempt(self):
        if self.stopping.is_set():
            return None, False, None
        await self.hardware.release()
        if self.stopping.is_set():
            return None, False, None

        ready_deadline = self.clock.now() + self.settings.ready_seconds
        pipe = ReadyPipe()
        try:
            try:
                self.proc = await pipe.spawn(self.settings)
            except OSError:
                log.exception("App spawn failed")
                return Failure("APP_SPAWN_FAILED"), self.stop_deadline is None, self.clock.now() + 5
            exited = asyncio.create_task(self.proc.wait())
            stopped = asyncio.create_task(self.stopping.wait())
            try:
                return await self._supervise(pipe.ready, exited, stopped, ready_deadline)
            finally:
                stopped.cancel()
        finally:
            pipe.close()

    async def _supervise(self, ready, exited, stopped, deadline):
        await self._wait(exited, stopped, ready, deadline=deadline)
        reached_ready = False
        start_failure = None
        forced = False
        # A pending wait callback may lag the process transport's returncode.
        if self.proc.returncode is None and not self.stopping.is_set():
            if ready.done() and ready.result() == "READY":
                reached_ready = True
                self._state("RUNNING")
                await self._wait(exited, stopped)
            else:
                if ready.done() and ready.result() == "EOF":
                    await self._wait(exited, stopped, deadline=min(deadline, self.clock.now() + 1))
                if self.proc.returncode is None and not self.stopping.is_set():
                    code = "APP_READY_TIMEOUT" if self.clock.now() >= deadline else "APP_READY_CHANNEL_FAILED"
                    start_failure = Failure(code)
                    self._state("STOPPING")
                    self.stop_deadline = self.clock.now() + 10

        if self.stop_deadline is not None and self.proc.returncode is None:
            with suppress(ProcessLookupError):
                self.proc.terminate()
            await self._wait(exited, deadline=self.stop_deadline)
            if self.proc.returncode is None:
                try:
                    self.proc.kill()
                    forced = True
                except ProcessLookupError:
                    pass
                await self._wait(exited, deadline=self.clock.now() + 5)
                if self.proc.returncode is None:
                    raise RuntimeError("APP_STOP_TIMEOUT: cannot collect App")
        rc = await exited
        explicit = self.stop_deadline is not None and start_failure is None
        # Both state and deadline remain STOPPING during cleanup so further
        # commands cannot spawn or reset an in-progress termination.
        self._state("STOPPING")
        workers = await self.cleanup()
        self.proc = None
        retry_at = self.clock.now() + 5
        if start_failure is not None:
            return start_failure, True, retry_at
        if forced:
            return Failure("APP_STOP_TIMEOUT", rc), False, None
        if rc == 0 and reached_ready and workers:
            return Failure("APP_CLEANUP_FAILED", rc), False, None
        if rc == 0 or (explicit and not reached_ready and rc == -signal.SIGTERM):
            if not self.restart_pending and not self.shutdown.is_set():
                self.hardware.app_stopped()
            return None, False, None
        code = "APP_SIGNALLED" if rc < 0 else "APP_EXIT_NONZERO"
        return Failure(code, rc), not explicit, retry_at
