"""M7 StatusBar owner: startup capabilities, status.activity hints, and SI-03/05/06 timers."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Mapping
import time

from sbd.core.display.arbiter import DisplayArbiter
from sbd.core.display.hints import DisplayHint
from sbd.core.display.renderer import M7_ACTIVITY_LABELS, M7_ANIMATED_ICON_COUNTS
from sbd.core.event_bus import EventBus
from sbd.core.events import StateChanged
from sbd.core.faults import safe_category_for_code


# Exact durations from src/sbd/core/display/assets/animations/m7/status_icons/*/motion.txt
SI_ICON_DURATIONS_MS: dict[str, tuple[int, ...]] = {
    "LISTEN": (240, 160, 240, 160, 280),
    "LOOK": (260, 220, 260, 220, 300),
    "THINK": (200, 200, 200, 200, 220, 120, 120, 120),
}


def project_capabilities(snapshot: Mapping[str, bool]) -> dict[str, bool]:
    """Project RM startup capability map onto the three M7 StatusBar capability icons."""
    if any(key in snapshot for key in ("listen", "speak", "look")):
        return {
            "tool": bool(snapshot.get("tool", False)),
            "voice": bool(snapshot.get("listen", False) and snapshot.get("speak", False)),
            "vision": bool(snapshot.get("look", False)),
        }
    return {
        "tool": bool(snapshot.get("tool", False)),
        "voice": bool(snapshot.get("voice", False)),
        "vision": bool(snapshot.get("vision", False)),
    }


class StatusBar:
    """Owns the startup capability snapshot, status.activity projection, and SI-03/05/06 timers."""

    def __init__(
        self,
        arbiter: DisplayArbiter,
        bus: EventBus,
        *,
        coordinated: bool = False,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
        icon_durations_ms: Mapping[str, tuple[int, ...]] | None = None,
    ) -> None:
        self._arbiter = arbiter
        self._bus = bus
        self._coordinated = coordinated
        self._clock = clock
        self._sleep = sleep
        self._icon_durations_ms = dict(icon_durations_ms or SI_ICON_DURATIONS_MS)
        self._capabilities: dict[str, bool] | None = None
        self._activity: str = "IDLE"
        self._icon_frame: int | None = None
        self._icon_task: asyncio.Task[None] | None = None
        self._started = False
        self._subscriptions = []

    @property
    def has_capabilities(self) -> bool:
        return self._capabilities is not None

    @property
    def capabilities(self) -> dict[str, bool] | None:
        return None if self._capabilities is None else dict(self._capabilities)

    @property
    def activity(self) -> str:
        return self._activity

    def active_tasks(self) -> tuple[asyncio.Task[None], ...]:
        if self._icon_task is not None and not self._icon_task.done():
            return (self._icon_task,)
        return ()

    def set_capabilities(self, snapshot: Mapping[str, bool]) -> None:
        """Latch RM startup capability snapshot once; subsequent calls (e.g. recovery) are ignored."""
        if self._capabilities is not None:
            return
        self._capabilities = project_capabilities(snapshot)

    def build_hint(
        self,
        activity: str,
        *,
        icon_frame: int | None = None,
    ) -> DisplayHint | None:
        """Build a validated M7 status.activity hint, or None before capabilities are injected."""
        if self._capabilities is None:
            return None
        if activity not in M7_ACTIVITY_LABELS:
            raise ValueError(f"unknown M7 activity: {activity}")
        if activity in M7_ANIMATED_ICON_COUNTS:
            frame = 0 if icon_frame is None else icon_frame
        else:
            frame = None
        return DisplayHint(
            "status.activity",
            {
                "activity": activity,
                "capabilities": dict(self._capabilities),
                "icon_frame": frame,
            },
        )

    async def start(self) -> None:
        self._started = True
        add_listener = getattr(self._arbiter, "add_fullscreen_listener", None)
        if callable(add_listener):
            add_listener(self._on_fullscreen_change)
        if not self._coordinated and self._capabilities is None:
            # Legacy standalone M3/M4B compatibility (e.g. run-m4b-pv.py without SessionDisplay).
            self._arbiter.write_status_slot("state", DisplayHint("status.state", {"state": "IDLE"}))
            self._subscriptions = [
                self._bus.subscribe(
                    StateChanged, self._on_legacy_state_changed,
                    name="observer.status_bar.state",
                ),
            ]

    async def stop(self) -> None:
        self._started = False
        remove_listener = getattr(self._arbiter, "remove_fullscreen_listener", None)
        if callable(remove_listener):
            remove_listener(self._on_fullscreen_change)
        for sub in self._subscriptions:
            self._bus.unsubscribe(sub)
        self._subscriptions.clear()
        await self.stop_animation()

    async def _on_legacy_state_changed(self, event: StateChanged) -> None:
        if self._coordinated or self._capabilities is not None:
            return
        self._arbiter.write_status_slot("state", DisplayHint("status.state", {"state": event.new}))

    def set_activity(self, activity: str) -> DisplayHint | None:
        """Update active label, manage SI-03/05/06 timer, and return the initial hint for write_normal."""
        self._cancel_icon_task()
        self._activity = activity
        hint = self.build_hint(activity, icon_frame=0 if activity in M7_ANIMATED_ICON_COUNTS else None)
        if hint is None:
            self._icon_frame = None
            return None
        self._icon_frame = hint.data["icon_frame"]
        if (
            self._started
            and activity in M7_ANIMATED_ICON_COUNTS
            and not getattr(self._arbiter, "fullscreen_active", False)
        ):
            self._icon_task = asyncio.create_task(
                self._animate_icon(activity),
                name=f"m7-status-icon-{activity.lower()}",
            )
        return hint

    async def stop_animation(self) -> None:
        task = self._icon_task
        self._icon_task = None
        if task is not None and not task.done():
            task.cancel()
        if task is not None:
            await asyncio.gather(task, return_exceptions=True)

    def _cancel_icon_task(self) -> None:
        task = self._icon_task
        self._icon_task = None
        if task is not None and not task.done():
            task.cancel()

    def _on_fullscreen_change(self, active: bool, _owner_id: str | None) -> None:
        if active:
            self._cancel_icon_task()

    async def _animate_icon(self, activity: str) -> None:
        durations = self._icon_durations_ms.get(activity)
        if not durations or len(durations) <= 1:
            return
        frame_count = len(durations)
        cycle_ends_ms: list[int] = []
        acc = 0
        for ms in durations:
            acc += int(ms)
            cycle_ends_ms.append(acc)
        cycle_total_ms = cycle_ends_ms[-1]
        if cycle_total_ms <= 0:
            return

        current_idx = 0
        start_time = self._clock()
        try:
            while (
                self._started
                and self._activity == activity
                and not getattr(self._arbiter, "fullscreen_active", False)
            ):
                elapsed_ms = int(round(max(0.0, self._clock() - start_time) * 1000.0))
                pos_ms = elapsed_ms % cycle_total_ms
                target_idx = 0
                while target_idx < frame_count - 1 and cycle_ends_ms[target_idx] <= pos_ms:
                    target_idx += 1
                wait_ms = cycle_ends_ms[target_idx] - pos_ms
                if wait_ms <= 0:
                    wait_ms = max(1, int(durations[target_idx]))
                await self._sleep(wait_ms / 1000.0)
                if (
                    not self._started
                    or self._activity != activity
                    or getattr(self._arbiter, "fullscreen_active", False)
                ):
                    break
                elapsed_after_ms = int(round(max(0.0, self._clock() - start_time) * 1000.0))
                pos_after_ms = elapsed_after_ms % cycle_total_ms
                next_idx = 0
                while next_idx < frame_count - 1 and cycle_ends_ms[next_idx] <= pos_after_ms:
                    next_idx += 1
                if next_idx == current_idx:
                    next_idx = (current_idx + 1) % frame_count
                current_idx = next_idx
                self._icon_frame = current_idx
                hint = self.build_hint(activity, icon_frame=current_idx)
                if hint is not None:
                    self._arbiter.write_status_slot("state", hint)
        except asyncio.CancelledError:
            raise
        finally:
            if self._icon_task is asyncio.current_task():
                self._icon_task = None
