"""Async parent for the restartable, isolated YOLO26s worker."""

from __future__ import annotations

import asyncio
import base64
import json
import logging
from pathlib import Path
from time import monotonic_ns
from typing import Awaitable, Callable

from sbd.adaptor.errors import AdapterError, AdapterUnavailable
from sbd.core.lifecycle import ForceAbortReport, TerminationProofError
from sbd.perception.look.vision import VisionResult


ProcessFactory = Callable[..., Awaitable[asyncio.subprocess.Process]]
logger = logging.getLogger(__name__)


class Yolo26VisionAdapter:
    def __init__(self, *, runtime_python: Path, model_path: Path,
                 terminate_timeout_seconds: float = 2.0,
                 kill_wait_timeout_seconds: float = 1.0,
                 process_factory: ProcessFactory | None = None) -> None:
        self._runtime_python = runtime_python
        self._model_path = model_path
        self._terminate_timeout = terminate_timeout_seconds
        self._kill_timeout = kill_wait_timeout_seconds
        self._process_factory = process_factory or asyncio.create_subprocess_exec
        self._process: asyncio.subprocess.Process | None = None
        self._unproven_process: asyncio.subprocess.Process | None = None
        self._ready = asyncio.Event()
        self._lifecycle_lock = asyncio.Lock()
        self._io_lock = asyncio.Lock()
        self._rebuild_task: asyncio.Task[None] | None = None
        self._rebuild_error: BaseException | None = None
        self._stopping = False

    async def start(self) -> None:
        async with self._lifecycle_lock:
            if self._process is not None or self._ready.is_set():
                raise RuntimeError("Vision adapter already started")
            self._stopping = False
            await self._spawn_locked()

    async def _spawn_locked(self) -> None:
        process = await self._process_factory(
            str(self._runtime_python), "-m", "sbd.perception.look.yolo26.worker",
            "--model", str(self._model_path),
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
        self._process = process
        try:
            if process.stdout is None:
                raise RuntimeError("Vision child has no stdout")
            line = await process.stdout.readline()
            received_ns = monotonic_ns()
            try:
                frame = json.loads(line)
            except (ValueError, UnicodeError):
                frame = None
            if (not isinstance(frame, dict) or frame.get("event") != "READY"
                    or frame.keys() - {"event", "startup_timing"}):
                raise RuntimeError("Vision child failed startup")
        except BaseException as error:
            self._process = None
            try:
                await asyncio.shield(self._terminate_locked(process))
            except TerminationProofError:
                self._unproven_process = process
                raise
            raise error
        self._rebuild_error = None
        self._ready.set()
        timing = frame.get("startup_timing")
        extra = {"received_ns": received_ns}
        if isinstance(timing, dict):
            for key in ("process_started_ns", "warmup_started_ns", "warmup_completed_ns"):
                value = timing.get(key)
                if type(value) is int:
                    extra[key] = value
        logger.info("VISION_READY", extra=extra)

    async def describe(self, image: bytes) -> VisionResult:
        await self._ready.wait()
        if self._rebuild_error is not None:
            raise RuntimeError("Vision rebuild failed") from self._rebuild_error
        async with self._io_lock:
            process = self._process
            if (process is None or process.returncode is not None
                    or process.stdin is None or process.stdout is None):
                raise AdapterUnavailable("Vision child is unavailable")
            frame = {"op": "DESCRIBE", "image": base64.b64encode(image).decode("ascii")}
            process.stdin.write((json.dumps(frame, separators=(",", ":")) + "\n").encode())
            await process.stdin.drain()
            line = await process.stdout.readline()
            if not line:
                raise RuntimeError("Vision child ended without a terminal")
            try:
                result = json.loads(line)
            except (ValueError, UnicodeError):
                raise RuntimeError("Vision child protocol failed") from None
            if (type(result) is dict and set(result) == {"event", "facts"}
                    and result["event"] == "RESULT" and type(result["facts"]) is str):
                return VisionResult(result["facts"])
            if (type(result) is dict and result.get("event") == "REQUEST_FAILED"
                    and result.get("code") in {"IMAGE_REJECTED", "INFERENCE_FAILED"}):
                raise AdapterError(result["code"])
            raise RuntimeError("Vision child protocol failed")

    async def abort(self) -> None:
        async with self._lifecycle_lock:
            if self._stopping:
                return
            process = self._process
            if process is None:
                return
            self._ready.clear()
            self._process = None
            try:
                await self._terminate_locked(process)
            except TerminationProofError:
                self._unproven_process = process
                raise
            self._schedule_rebuild_locked()

    def _schedule_rebuild_locked(self) -> None:
        if self._stopping:
            return
        if self._rebuild_task is None or self._rebuild_task.done():
            self._rebuild_task = asyncio.create_task(self._rebuild(), name="vision-rebuild")

    async def _rebuild(self) -> None:
        try:
            async with self._lifecycle_lock:
                if not self._stopping and self._process is None:
                    await self._spawn_locked()
        except Exception as exc:
            self._rebuild_error = exc
            self._ready.set()

    async def stop(self) -> None:
        async with self._lifecycle_lock:
            self._stopping = True
            self._ready.clear()
            rebuild, self._rebuild_task = self._rebuild_task, None
            if rebuild is not None and rebuild is not asyncio.current_task():
                rebuild.cancel()
            process, self._process = self._process, None
            if process is None:
                process, self._unproven_process = self._unproven_process, None
            if process is not None:
                try:
                    await self._terminate_locked(process)
                except TerminationProofError:
                    self._unproven_process = process
                    raise
        if rebuild is not None and rebuild is not asyncio.current_task():
            await asyncio.gather(rebuild, return_exceptions=True)

    async def _terminate_locked(self, process: asyncio.subprocess.Process) -> None:
        if process.returncode is not None:
            return
        try:
            process.terminate()
        except ProcessLookupError:
            await process.wait()
            return
        try:
            await asyncio.wait_for(process.wait(), self._terminate_timeout)
            return
        except TimeoutError:
            try:
                process.kill()
            except ProcessLookupError:
                await process.wait()
                return
        try:
            await asyncio.wait_for(process.wait(), self._kill_timeout)
        except TimeoutError:
            raise TerminationProofError("Vision child termination is unproven") from None

    async def force_abort(self) -> ForceAbortReport:
        if self._unproven_process is not None:
            async with self._lifecycle_lock:
                process, self._unproven_process = self._unproven_process, None
                try:
                    await self._terminate_locked(process)
                except TerminationProofError:
                    self._unproven_process = process
                    raise
        else:
            await self.abort()
        return ForceAbortReport(("backend.perception.look.vision",))

    async def rebuild(self, _bus=None, _config=None) -> None:
        async with self._lifecycle_lock:
            rebuild = self._rebuild_task
            if rebuild is not None and rebuild is not asyncio.current_task():
                rebuild.cancel()
            process, self._process = self._process, None
            if process is None:
                process, self._unproven_process = self._unproven_process, None
            self._ready.clear()
            self._rebuild_error = None
            if process is not None:
                await self._terminate_locked(process)
            await self._spawn_locked()
        if rebuild is not None and rebuild is not asyncio.current_task():
            await asyncio.gather(rebuild, return_exceptions=True)
