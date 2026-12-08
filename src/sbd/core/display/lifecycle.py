"""Boot, shutdown, and 60s IDLE OLED protection fullscreen lifecycle ownership."""

from __future__ import annotations

import asyncio
from bisect import bisect_right
from itertools import accumulate

from PIL import Image
from collections.abc import Awaitable, Callable
from pathlib import Path
import time

from sbd.core.display.arbiter import DisplayArbiter
from sbd.core.display.hints import DisplayHint


BOOT_OWNER = "app.lifecycle.boot"
SHUTDOWN_OWNER = "app.lifecycle.shutdown"
IDLE_OWNER = "app.lifecycle.idle"
BLANK = DisplayHint("fullscreen.blank")

# Exact durations from src/sbd/core/display/assets/animations/m7/{boot,shutdown}/motion.txt
BOOT_FRAME_DURATIONS_MS: tuple[int, ...] = (95,) * 30 + (110,) * 48
BOOT_LOOP_START_INDEX = 30
SHUTDOWN_FRAME_DURATIONS_MS: tuple[int, ...] = (95,) * 25 + (110, 110, 205)
IDLE_BLANK_TIMEOUT_SECONDS = 60.0


class DisplayLifecycle:
    """Bounded, cancelable Fullscreen animation and OLED burn-in blank owner."""

    def __init__(
        self,
        arbiter: DisplayArbiter,
        *,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
        idle_timeout_seconds: float = IDLE_BLANK_TIMEOUT_SECONDS,
        boot_durations_ms: tuple[int, ...] = BOOT_FRAME_DURATIONS_MS,
        shutdown_durations_ms: tuple[int, ...] = SHUTDOWN_FRAME_DURATIONS_MS,
        assets_root: Path | None = None,
    ) -> None:
        self._arbiter = arbiter
        self._clock = clock
        self._sleep = sleep
        self._idle_timeout_seconds = idle_timeout_seconds
        self._boot_durations_ms = boot_durations_ms
        self._shutdown_durations_ms = shutdown_durations_ms
        self._assets_root = assets_root or Path(__file__).with_name("assets")
        self._boot_owned = False
        self._hold_boot_until_ready = False
        self._shutdown_owned = False
        self._idle_owned = False
        self._boot_task: asyncio.Task[None] | None = None
        self._idle_task: asyncio.Task[None] | None = None

    @property
    def idle_blank_active(self) -> bool:
        return self._idle_owned and self._arbiter.fullscreen_owner == IDLE_OWNER

    def active_tasks(self) -> tuple[asyncio.Task[None], ...]:
        tasks: list[asyncio.Task[None]] = []
        for task in (self._boot_task, self._idle_task):
            if task is not None and not task.done():
                tasks.append(task)
        return tuple(tasks)

    async def start(self) -> None:
        """Start Boot as soon as the display resource is ready, before backend warmup."""
        self.start_boot_animation(hold_until_ready=True)

    # ------------------------------------------------------------------
    # Boot (sync baseline + async bounded non-blocking M7 animation)
    # ------------------------------------------------------------------
    def begin_boot(self) -> bool:
        self._boot_owned = self._arbiter.request_fullscreen(BOOT_OWNER, BLANK)
        return self._boot_owned

    def finish_boot(self) -> None:
        if self._boot_task is not None and not self._boot_task.done():
            self._boot_task.cancel()
        if self._boot_owned:
            try:
                self._arbiter.release_fullscreen(BOOT_OWNER)
            finally:
                self._boot_owned = False

    def start_boot_animation(self, *, hold_until_ready: bool = False) -> bool:
        """Acquire BOOT_OWNER and play the bounded boot animation without delaying App ready."""
        if self._boot_task is not None and not self._boot_task.done():
            return True
        self._hold_boot_until_ready = hold_until_ready
        initial = (
            DisplayHint("fullscreen.animation", {"kind": "boot", "frame_index": 0})
            if self._frame_exists("boot", 0)
            else BLANK
        )
        acquired = self._arbiter.request_fullscreen(BOOT_OWNER, initial)
        self._boot_owned = acquired
        if not acquired:
            return False
        self._boot_task = asyncio.create_task(self._run_boot_animation(), name="m7-display-boot")
        return True

    async def stop_boot(self) -> None:
        task = self._boot_task
        if task is not None and not task.done():
            task.cancel()
        if task is not None:
            await asyncio.gather(task, return_exceptions=True)
        self._boot_task = None
        if self._boot_owned:
            try:
                self._arbiter.release_fullscreen(BOOT_OWNER)
            finally:
                self._boot_owned = False

    async def _run_boot_animation(self) -> None:
        try:
            if (self._arbiter._device.size() == (0, 0)
                    or not self._arbiter._rendering_enabled):
                if self._hold_boot_until_ready:
                    await asyncio.Future()
                return
            ends = tuple(accumulate(self._boot_durations_ms))
            if not ends:
                raise ValueError("empty boot sequence")
            intro_ms = sum(self._boot_durations_ms[:BOOT_LOOP_START_INDEX])
            loop_ms = ends[-1] - intro_ms
            started = self._clock()
            current = -1
            while True:
                if not self._arbiter._rendering_enabled:
                    if self._hold_boot_until_ready:
                        await asyncio.Future()
                    return
                elapsed = max(0, int(round((self._clock() - started) * 1000)))
                position = elapsed
                if elapsed >= ends[-1]:
                    if not self._hold_boot_until_ready:
                        return
                    position = intro_ms + (elapsed - intro_ms) % loop_ms
                index = bisect_right(ends, position)
                if index != current:
                    if not self._frame_exists("boot", index):
                        raise ValueError("boot frame unavailable")
                    if not self._arbiter.request_fullscreen(
                        BOOT_OWNER,
                        DisplayHint("fullscreen.animation", {"kind": "boot", "frame_index": index}),
                    ):
                        return
                    current = index
                # Use the absolute deadline, including time spent rendering.
                deadline = started + (elapsed + ends[index] - position) / 1000
                await self._sleep(max(0, deadline - self._clock()))
        except asyncio.CancelledError:
            raise
        except Exception:
            self._arbiter.request_fullscreen(BOOT_OWNER, BLANK)
            if self._hold_boot_until_ready:
                await asyncio.Future()
        finally:
            try:
                self._arbiter.release_fullscreen(BOOT_OWNER)
            finally:
                self._boot_owned = False
                self._boot_task = None
                self._hold_boot_until_ready = False

    # ------------------------------------------------------------------
    # 60s IDLE OLED burn-in protection (app.lifecycle.idle)
    # ------------------------------------------------------------------
    def schedule_idle_blank(self) -> None:
        self.cancel_idle_timer()
        if self._idle_timeout_seconds <= 0:
            self._acquire_idle_blank()
            return
        self._idle_task = asyncio.create_task(
            self._run_idle_timer(), name="m7-display-idle-blank"
        )

    def cancel_idle_timer(self) -> None:
        task = self._idle_task
        self._idle_task = None
        if task is not None and not task.done():
            task.cancel()

    def release_idle_blank(self) -> None:
        self.cancel_idle_timer()
        if self._idle_owned:
            try:
                self._arbiter.release_fullscreen(IDLE_OWNER)
            finally:
                self._idle_owned = False

    async def stop_idle(self) -> None:
        task = self._idle_task
        self._idle_task = None
        if task is not None and not task.done():
            task.cancel()
        if task is not None:
            await asyncio.gather(task, return_exceptions=True)
        if self._idle_owned:
            try:
                self._arbiter.release_fullscreen(IDLE_OWNER)
            finally:
                self._idle_owned = False

    def _acquire_idle_blank(self) -> bool:
        acquired = self._arbiter.request_fullscreen(IDLE_OWNER, BLANK)
        if acquired:
            self._idle_owned = True
        return acquired

    async def _run_idle_timer(self) -> None:
        try:
            await self._sleep(self._idle_timeout_seconds)
            self._acquire_idle_blank()
        except asyncio.CancelledError:
            raise
        finally:
            if self._idle_task is asyncio.current_task():
                self._idle_task = None

    # ------------------------------------------------------------------
    # Shutdown (sync Blank + bounded M7 animation ending in Blank)
    # ------------------------------------------------------------------
    def begin_shutdown(self) -> bool:
        self._shutdown_owned = self._arbiter.request_fullscreen(SHUTDOWN_OWNER, BLANK)
        return self._shutdown_owned

    async def run_shutdown(self, *, max_duration_seconds: float = 3.0) -> bool:
        """Stop own boot/idle owners, acquire SHUTDOWN_OWNER, play bounded animation, end Blank."""
        await self.stop_boot()
        await self.stop_idle()
        acquired = self.begin_shutdown()
        if not acquired:
            return False
        # Skip animation pacing if device is NullDisplay or rendering is degraded.
        if (
            self._arbiter._device.size() == (0, 0)
            or not self._arbiter._rendering_enabled
            or not self._frame_exists("shutdown", 0)
        ):
            return True
        try:
            if not self._arbiter.request_fullscreen(
                SHUTDOWN_OWNER,
                DisplayHint("fullscreen.animation", {"kind": "shutdown", "frame_index": 0}),
            ):
                return False
            await self._play_frames(
                SHUTDOWN_OWNER,
                "shutdown",
                self._shutdown_durations_ms,
                max_duration_seconds=max_duration_seconds,
            )
        except asyncio.CancelledError:
            self._arbiter.request_fullscreen(SHUTDOWN_OWNER, BLANK)
            raise
        except Exception:
            pass
        finally:
            try:
                self._arbiter.request_fullscreen(SHUTDOWN_OWNER, BLANK)
            except Exception:
                pass
        return True

    async def stop(self) -> None:
        await self.stop_boot()
        await self.stop_idle()

    # ------------------------------------------------------------------
    # Internal bounded frame player with overdue frame skipping
    # ------------------------------------------------------------------
    def _frame_exists(self, kind: str, index: int) -> bool:
        path = self._assets_root / "animations" / "m7" / kind / f"frame_{index:02d}.png"
        try:
            with Image.open(path) as frame:
                return frame.size == (128, 128)
        except (OSError, ValueError):
            return False

    async def _play_frames(
        self,
        owner_id: str,
        kind: str,
        durations_ms: tuple[int, ...],
        *,
        max_duration_seconds: float | None = None,
    ) -> None:
        if not durations_ms:
            return
        ends_ms: list[int] = []
        acc = 0
        for ms in durations_ms:
            acc += int(ms)
            ends_ms.append(acc)
        total_ms = ends_ms[-1]
        if total_ms <= 0:
            return
        budget_ms = (
            total_ms
            if max_duration_seconds is None
            else min(total_ms, int(round(max_duration_seconds * 1000.0)))
        )
        start_time = self._clock()
        current_idx = 0

        while True:
            elapsed_ms = int(round(max(0.0, self._clock() - start_time) * 1000.0))
            if elapsed_ms >= budget_ms:
                break
            # Find frame covering current elapsed time (skips overdue frames).
            target_idx = current_idx
            while target_idx < len(ends_ms) and ends_ms[target_idx] <= elapsed_ms:
                target_idx += 1
            if target_idx >= len(ends_ms):
                break
            if target_idx > current_idx:
                if not self._frame_exists(kind, target_idx):
                    self._arbiter.request_fullscreen(owner_id, BLANK)
                    break
                ok = self._arbiter.request_fullscreen(
                    owner_id,
                    DisplayHint("fullscreen.animation", {"kind": kind, "frame_index": target_idx}),
                )
                if not ok:
                    break
                current_idx = target_idx
            next_deadline_ms = min(ends_ms[current_idx], budget_ms)
            now_elapsed_ms = int(round(max(0.0, self._clock() - start_time) * 1000.0))
            remaining_ms = next_deadline_ms - now_elapsed_ms
            if remaining_ms > 0:
                await self._sleep(remaining_ms / 1000.0)
            else:
                await self._sleep(0)
            after_elapsed_ms = int(round(max(0.0, self._clock() - start_time) * 1000.0))
            if current_idx == len(ends_ms) - 1 and after_elapsed_ms >= next_deadline_ms:
                break
