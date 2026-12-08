"""M7 SessionDisplay presenter: authoritative projection, typewriter reveal, WAKE animation, and privacy."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Mapping
import math
import time
from typing import Any, Literal

from sbd.core.display.arbiter import DisplayArbiter
from sbd.core.display.hints import DisplayHint
from sbd.core.display.lifecycle import DisplayLifecycle
from sbd.core.display.status_bar import StatusBar
from sbd.core.display.text import (
    MAX_TRANSCRIPT_CLUSTERS,
    cap_transcript_entries,
    sanitize_display_text,
    split_graphemes,
)
from sbd.core.event_bus import EventBus
from sbd.core.events import ErrorOccurred
from sbd.core.faults import safe_category_for_code
from sbd.core.state_manager.manager import DisplayProjection


# Exact WAKE Main durations from animations/m7/wake/motion.txt (12 frames, 996 ms)
WAKE_FRAME_DURATIONS_MS: tuple[int, ...] = (83,) * 12
TYPEWRITER_INTERVAL_SECONDS = 0.12
TYPEWRITER_MAX_STEPS = 20

# Safe Chinese error summaries (display_spec.md §7.3)
ERROR_SUMMARIES: dict[str, str] = {
    "audio": "音訊暫不可用",
    "asr": "語音辨識未完成",
    "llm": "思考未完成",
    "tts": "語音輸出未完成",
    "input": "輸入暫不可用",
    "internal": "操作未完成",
}


class SessionDisplay:
    """Render authoritative, freshness-checked current-turn activity and content."""

    def __init__(
        self,
        arbiter: DisplayArbiter,
        bus: EventBus,
        state_manager: Any,
        *,
        status_bar: StatusBar | None = None,
        lifecycle: DisplayLifecycle | None = None,
        show_session_content: bool = True,
        volume_control: Any = None,
        mqtt_enabled: bool = False,
        mqtt_client: Any = None,
        speak_worker: Any = None,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
        typewriter_interval_seconds: float = TYPEWRITER_INTERVAL_SECONDS,
        wake_durations_ms: tuple[int, ...] = WAKE_FRAME_DURATIONS_MS,
    ) -> None:
        self._arbiter = arbiter
        self._bus = bus
        self._state_manager = state_manager
        self._owns_status_bar = status_bar is None
        self._status_bar = status_bar or StatusBar(
            arbiter, bus, coordinated=True, clock=clock, sleep=sleep,
        )
        self._status_bar._coordinated = True
        self._lifecycle = lifecycle
        self._show_session_content = bool(show_session_content)
        self._volume_control = volume_control
        self._mqtt_enabled = bool(mqtt_enabled)
        self._mqtt_client = mqtt_client
        self._speak_worker = speak_worker
        self._clock = clock
        self._sleep = sleep
        self._typewriter_interval = typewriter_interval_seconds
        self._wake_durations_ms = wake_durations_ms

        self._started = False
        self._initial_projected = False
        self._subscriptions = []

        # IDLE dashboard backing values
        self._volume_pct: int | None = self._read_initial_volume()
        self._mqtt_state: Literal["connected", "disconnected", "disabled"] = (
            self._read_initial_mqtt()
        )

        # Authoritative session / turn freshness state
        self._active_session_id: str | None = None
        self._active_turn_id: int = 0
        self._current_activity: str = "IDLE"
        self._interrupted: bool = False
        self._pending_error_code: str | None = None
        self._has_streamed_reply: bool = False
        self._last_feedback_text: tuple[str | None, int, str] | None = None

        # Current-turn transcript and typewriter reveal state
        self._entries: list[tuple[str, str]] = []
        self._last_clusters: list[str] = []
        self._shown_count: int = 0
        self._reveal_step: int = 1
        self._last_committed_transcript: tuple[tuple[str, str], ...] | None = None
        self._typewriter_task: asyncio.Task[None] | None = None
        self._wake_task: asyncio.Task[None] | None = None

    def _read_initial_volume(self) -> int | None:
        if self._volume_control is None:
            return None
        getter = getattr(self._volume_control, "get_volume_percent", None)
        if not callable(getter):
            return None
        try:
            value = getter()
        except Exception:
            return None
        if type(value) is int and 0 <= value <= 100:
            return value
        return None

    def _read_initial_mqtt(self) -> Literal["connected", "disconnected", "disabled"]:
        if not self._mqtt_enabled:
            return "disabled"
        if self._mqtt_client is not None:
            checker = getattr(self._mqtt_client, "is_connected", None)
            if callable(checker):
                try:
                    return "connected" if checker() else "disconnected"
                except Exception:
                    return "disconnected"
        return "disconnected"

    @property
    def status_bar(self) -> StatusBar:
        return self._status_bar

    def active_tasks(self) -> tuple[asyncio.Task[None], ...]:
        tasks: list[asyncio.Task[None]] = list(self._status_bar.active_tasks())
        for task in (self._typewriter_task, self._wake_task):
            if task is not None and not task.done():
                tasks.append(task)
        if self._lifecycle is not None:
            tasks.extend(self._lifecycle.active_tasks())
        return tuple(tasks)

    def set_capabilities(self, snapshot: Mapping[str, bool]) -> None:
        """Inject RM startup capability snapshot once and project initial IDLE if started."""
        already_had = self._status_bar.has_capabilities
        self._status_bar.set_capabilities(snapshot)
        if not already_had and self._started and not self._initial_projected:
            self._project_initial_idle()

    async def start(self) -> None:
        self._started = True
        if self._owns_status_bar:
            await self._status_bar.start()

        add_observer = getattr(self._state_manager, "add_display_observer", None)
        if callable(add_observer):
            add_observer(self.on_projection)
        set_feedback = getattr(self._state_manager, "set_feedback_display", None)
        if callable(set_feedback):
            set_feedback(self._show_feedback)
        if self._speak_worker is not None:
            setter = getattr(self._speak_worker, "set_display_fragment_callback", None)
            if callable(setter):
                setter(self.on_streaming_fragment)
        if self._volume_control is not None:
            add_vol = getattr(self._volume_control, "add_volume_listener", None)
            if callable(add_vol):
                add_vol(self.set_volume_percent)
        if self._mqtt_client is not None:
            add_mqtt = getattr(self._mqtt_client, "add_connection_listener", None)
            if callable(add_mqtt):
                add_mqtt(self._on_mqtt_connected_changed)
        add_fs = getattr(self._arbiter, "add_fullscreen_listener", None)
        if callable(add_fs):
            add_fs(self._on_fullscreen_change)

        self._subscriptions = [
            self._bus.subscribe(
                ErrorOccurred, self._on_error_event,
                name="observer.session_display.error",
            ),
        ]

        if self._status_bar.has_capabilities and not self._initial_projected:
            self._project_initial_idle()

    async def stop(self) -> None:
        self._started = False
        remove_observer = getattr(self._state_manager, "remove_display_observer", None)
        if callable(remove_observer):
            remove_observer(self.on_projection)
        set_feedback = getattr(self._state_manager, "set_feedback_display", None)
        if callable(set_feedback):
            set_feedback(None)
        if self._speak_worker is not None:
            setter = getattr(self._speak_worker, "set_display_fragment_callback", None)
            if callable(setter):
                setter(None)
        if self._volume_control is not None:
            rem_vol = getattr(self._volume_control, "remove_volume_listener", None)
            if callable(rem_vol):
                rem_vol(self.set_volume_percent)
        if self._mqtt_client is not None:
            rem_mqtt = getattr(self._mqtt_client, "remove_connection_listener", None)
            if callable(rem_mqtt):
                rem_mqtt(self._on_mqtt_connected_changed)
        remove_fs = getattr(self._arbiter, "remove_fullscreen_listener", None)
        if callable(remove_fs):
            remove_fs(self._on_fullscreen_change)
        for sub in self._subscriptions:
            self._bus.unsubscribe(sub)
        self._subscriptions.clear()

        await self._stop_typewriter()
        await self._stop_wake_animation()
        if self._owns_status_bar:
            await self._status_bar.stop()

    # ------------------------------------------------------------------
    # IDLE dashboard real-value updates (VolumeControl & MQTT)
    # ------------------------------------------------------------------
    def set_volume_percent(self, volume_pct: int | None) -> None:
        if volume_pct is not None and (type(volume_pct) is not int or not 0 <= volume_pct <= 100):
            return
        if volume_pct == self._volume_pct:
            return
        self._volume_pct = volume_pct
        self._refresh_idle_dashboard_if_applicable()

    def set_mqtt_state(self, state: Literal["connected", "disconnected", "disabled"]) -> None:
        if state not in {"connected", "disconnected", "disabled"}:
            return
        if state == self._mqtt_state:
            return
        self._mqtt_state = state
        self._refresh_idle_dashboard_if_applicable()

    def _on_mqtt_connected_changed(self, connected: bool) -> None:
        if not self._mqtt_enabled:
            return
        self.set_mqtt_state("connected" if connected else "disconnected")

    def _dashboard_hint(self) -> DisplayHint:
        return DisplayHint(
            "main.dashboard",
            {"volume_pct": self._volume_pct, "mqtt": self._mqtt_state},
        )

    def _refresh_idle_dashboard_if_applicable(self) -> None:
        if not self._started or not self._status_bar.has_capabilities:
            return
        if self._current_activity != "IDLE":
            return
        # When Fullscreen (e.g. app.lifecycle.idle blank) is active, write_main updates
        # the backing model only and does NOT flush/wake the OLED.
        self._arbiter.write_main(self._dashboard_hint())

    def _project_initial_idle(self) -> None:
        self._initial_projected = True
        self._current_activity = "IDLE"
        state_hint = self._status_bar.set_activity("IDLE")
        if state_hint is not None:
            self._arbiter.write_normal(state_hint=state_hint, main_hint=self._dashboard_hint())
        if self._lifecycle is not None:
            self._lifecycle.schedule_idle_blank()

    # ------------------------------------------------------------------
    # Authoritative projection handler (SM read-only observer)
    # ------------------------------------------------------------------
    def on_projection(self, proj: DisplayProjection) -> None:
        if not self._started:
            return
        event = proj.event

        if event == "idle":
            if (
                proj.session_id is not None
                and self._active_session_id is not None
                and proj.session_id != self._active_session_id
            ):
                return
            self._handle_idle()
            return
        if event == "wake":
            self._handle_wake(proj.session_id, proj.turn_id)
            return
        if event == "error":
            if (
                proj.session_id is not None
                and self._active_session_id is not None
                and (
                    proj.session_id != self._active_session_id
                    or proj.turn_id < self._active_turn_id
                )
            ):
                return
            self._handle_error(proj.error_code)
            return
        if event == "action_rest":
            # Internal wrap-up: retain previous visible activity and Main until true IDLE.
            return

        # All other events require matching active session freshness
        if not self._is_fresh_session(proj.session_id):
            return

        if event == "interrupt":
            if proj.turn_id != self._active_turn_id or self._interrupted:
                return
            self._handle_interrupt()
            return

        if self._interrupted:
            return

        if event == "perception":
            if proj.turn_id < self._active_turn_id:
                return
            self._handle_perception(proj.activity, proj.turn_id)
            return

        if proj.turn_id != self._active_turn_id:
            return

        if event == "perception_input":
            self._handle_perception_input(proj.text)
        elif event == "think":
            self._handle_think()
        elif event == "action_speak":
            self._handle_action_speak(proj.text)
        elif event == "action_tool":
            self._handle_action_tool()
        elif event == "action_tool_result":
            self._handle_action_tool_result(proj.text)
        elif event == "action_tool_feedback":
            self._handle_action_tool_feedback(proj.text)

    def on_streaming_fragment(self, session_id: str, turn_id: int, fragment: str) -> None:
        """Non-blocking callback when streaming speak admits a validated fragment during THINK."""
        if not self._started or self._interrupted:
            return
        if session_id != self._active_session_id or turn_id != self._active_turn_id:
            return
        if self._current_activity not in {"THINK", "ANSWER"}:
            return
        clean = sanitize_display_text(fragment)
        first_switch = self._current_activity == "THINK"
        if first_switch:
            self._current_activity = "ANSWER"
        self._has_streamed_reply = True

        if not self._show_session_content:
            if first_switch:
                self._commit_normal("ANSWER", None)
            return

        if clean:
            if self._entries and self._entries[-1][0] == "reply" and not first_switch:
                self._extend_last_reply_suffix(clean, flush=True)
            elif self._entries and self._entries[-1][0] == "reply" and first_switch:
                # Start a fresh reply segment if a prior reply already existed (e.g. look flow)
                self._append_new_entry("reply", clean, commit_activity="ANSWER")
            else:
                self._append_new_entry(
                    "reply",
                    clean,
                    commit_activity="ANSWER" if first_switch else None,
                )
        elif first_switch:
            self._commit_normal("ANSWER", self._visible_transcript_hint())

    def _show_feedback(self, text: str) -> None:
        """Backward-compatible feedback callback if SM did not route via DisplayProjection."""
        if not self._started or self._interrupted:
            return
        key = (self._active_session_id, self._active_turn_id, text)
        if self._last_feedback_text == key:
            return
        self._handle_action_tool_feedback(text)

    async def _on_error_event(self, event: ErrorOccurred) -> None:
        self._pending_error_code = event.code

    def _is_fresh_session(self, session_id: str | None) -> bool:
        return (
            session_id is not None
            and self._active_session_id is not None
            and session_id == self._active_session_id
        )

    # ------------------------------------------------------------------
    # Activity transition handlers
    # ------------------------------------------------------------------
    def _handle_idle(self) -> None:
        self._cancel_typewriter()
        self._cancel_wake_animation()
        self._active_session_id = None
        self._active_turn_id = 0
        self._interrupted = False
        self._pending_error_code = None
        self._has_streamed_reply = False
        self._last_feedback_text = None
        self._clear_transcript()
        self._current_activity = "IDLE"
        self._initial_projected = True
        self._commit_normal("IDLE", self._dashboard_hint())
        if self._lifecycle is not None:
            self._lifecycle.schedule_idle_blank()

    def _handle_wake(self, session_id: str | None, turn_id: int) -> None:
        self._cancel_typewriter()
        self._cancel_wake_animation()
        if self._lifecycle is not None:
            # Cancel pending timer only; release idle blank AFTER writing WAKE Normal model.
            self._lifecycle.cancel_idle_timer()
        self._active_session_id = session_id
        self._active_turn_id = turn_id
        self._interrupted = False
        self._pending_error_code = None
        self._has_streamed_reply = False
        self._last_feedback_text = None
        self._clear_transcript()
        self._current_activity = "WAKE"
        self._initial_projected = True
        self._commit_normal("WAKE", DisplayHint("main.wake", {"frame_index": 0}))
        if self._lifecycle is not None:
            self._lifecycle.release_idle_blank()
        self._start_wake_animation()

    def _handle_perception(self, activity: str, turn_id: int) -> None:
        self._cancel_wake_animation()
        self._active_turn_id = turn_id
        self._has_streamed_reply = False
        self._last_feedback_text = None
        if activity in {"LISTEN", "READ"}:
            self._cancel_typewriter()
            self._clear_transcript()
        else:
            # LOOK continues the current round without showing intermediate observation or "查看中".
            self._complete_reveal_in_memory()
            self._cancel_typewriter()
        self._current_activity = activity
        self._commit_normal(activity, self._visible_transcript_hint())

    def _handle_perception_input(self, text: str | None) -> None:
        if not self._show_session_content:
            return
        clean = sanitize_display_text(text)
        if not clean:
            return
        self._append_new_entry("input", clean, commit_activity=None)

    def _handle_think(self) -> None:
        self._cancel_wake_animation()
        self._has_streamed_reply = False
        self._current_activity = "THINK"
        self._commit_normal("THINK", self._visible_transcript_hint())

    def _handle_action_speak(self, text: str | None) -> None:
        self._cancel_wake_animation()
        clean = sanitize_display_text(text)
        self._current_activity = "ANSWER"
        if not self._show_session_content or not clean:
            self._commit_normal("ANSWER", self._visible_transcript_hint())
            return

        if self._has_streamed_reply and self._entries and self._entries[-1][0] == "reply":
            shown_prefix = "".join(self._last_clusters[: self._shown_count])
            if clean.startswith(shown_prefix):
                self._update_last_reply_cumulative(clean, commit_activity="ANSWER")
            else:
                # Authoritative correction: replace directly with corrected safe full text,
                # do not animate the wrong prefix.
                self._replace_last_reply_immediately(clean, commit_activity="ANSWER")
        else:
            self._append_new_entry("reply", clean, commit_activity="ANSWER")

    def _handle_action_tool(self) -> None:
        self._cancel_wake_animation()
        self._complete_reveal_in_memory()
        self._cancel_typewriter()
        self._current_activity = "TOOL"
        # Retain current-turn transcript; never display raw tool arguments or "傳送中".
        self._commit_normal("TOOL", self._visible_transcript_hint())

    def _handle_action_tool_result(self, text: str | None) -> None:
        if not self._show_session_content:
            return
        clean = sanitize_display_text(text)
        if not clean:
            return
        self._append_new_entry("reply", clean, commit_activity=None)

    def _handle_action_tool_feedback(self, text: str | None) -> None:
        self._cancel_wake_animation()
        self._last_feedback_text = (self._active_session_id, self._active_turn_id, text or "")
        clean = sanitize_display_text(text)
        self._current_activity = "ANSWER"
        if not self._show_session_content or not clean:
            self._commit_normal("ANSWER", self._visible_transcript_hint())
            return
        self._append_new_entry("reply", clean, commit_activity="ANSWER")

    def _handle_interrupt(self) -> None:
        self._interrupted = True
        self._cancel_typewriter()
        self._cancel_wake_animation()
        # Freeze a partial input at its typing position; completed entries use normal alignment.
        if self._entries and self._entries[-1][0] != "input":
            revealed_last = "".join(self._last_clusters[: self._shown_count])
            if revealed_last:
                self._entries[-1] = (self._entries[-1][0], revealed_last)
                self._last_clusters = split_graphemes(revealed_last)
                self._shown_count = len(self._last_clusters)
            else:
                self._entries.pop()
                if self._entries:
                    self._last_clusters = split_graphemes(self._entries[-1][1])
                    self._shown_count = len(self._last_clusters)
                else:
                    self._last_clusters = []
                    self._shown_count = 0
        self._current_activity = "INTERRUPT"
        self._commit_normal("INTERRUPT", self._visible_transcript_hint())

    def _handle_error(self, error_code: str | None) -> None:
        self._cancel_typewriter()
        self._cancel_wake_animation()
        if self._lifecycle is not None:
            self._lifecycle.cancel_idle_timer()
        self._interrupted = False
        self._clear_transcript()
        code = error_code or self._pending_error_code or ""
        category = safe_category_for_code(code)
        summary = ERROR_SUMMARIES.get(category, ERROR_SUMMARIES["internal"])
        self._current_activity = "ERROR"
        self._commit_normal(
            "ERROR",
            DisplayHint("main.error", {"category": category, "summary": summary}),
        )
        if self._lifecycle is not None:
            self._lifecycle.release_idle_blank()

    # ------------------------------------------------------------------
    # Normal atomic commit & transcript helpers
    # ------------------------------------------------------------------
    def _commit_normal(self, activity: str, main_hint: DisplayHint | None) -> None:
        state_hint = self._status_bar.set_activity(activity)
        if state_hint is None:
            # Startup capability snapshot not yet injected; do not prematurely expose Normal.
            return
        self._arbiter.write_normal(state_hint=state_hint, main_hint=main_hint)
        if main_hint is not None and main_hint.template == "main.transcript":
            self._last_committed_transcript = self._visible_entries_tuple()
        else:
            self._last_committed_transcript = None

    def _clear_transcript(self) -> None:
        self._entries.clear()
        self._last_clusters = []
        self._shown_count = 0
        self._reveal_step = 1
        self._last_committed_transcript = None

    def _visible_entries_tuple(self) -> tuple[tuple[str, str], ...]:
        if not self._show_session_content or not self._entries:
            return ()
        visible: list[tuple[str, str]] = list(self._entries[:-1])
        last_role = self._entries[-1][0]
        revealed = "".join(self._last_clusters[: self._shown_count])
        if revealed:
            visible.append((last_role, revealed))
        return tuple(visible)

    def _visible_transcript_hint(self) -> DisplayHint | None:
        entries = self._visible_entries_tuple()
        if not entries:
            return None
        payload = [{"role": role, "text": text} for role, text in entries]
        if self._entries[-1][0] == "input" and 0 < self._shown_count < len(self._last_clusters):
            payload[-1]["revealing"] = True
        return DisplayHint("main.transcript", {"entries": payload})

    def _complete_reveal_in_memory(self) -> None:
        if self._entries:
            self._last_clusters = split_graphemes(self._entries[-1][1])
            self._shown_count = len(self._last_clusters)

    def _apply_cluster_cap(self, *, preserve_shown_suffix: bool = False) -> None:
        if not self._entries:
            self._last_clusters = []
            self._shown_count = 0
            return
        old_last_len = len(self._last_clusters)
        capped = cap_transcript_entries(self._entries, max_clusters=MAX_TRANSCRIPT_CLUSTERS)
        self._entries = capped
        if not self._entries:
            self._last_clusters = []
            self._shown_count = 0
            return
        new_last_clusters = split_graphemes(self._entries[-1][1])
        self._last_clusters = new_last_clusters
        if preserve_shown_suffix:
            trimmed_front = max(0, old_last_len - len(new_last_clusters))
            self._shown_count = max(0, min(len(new_last_clusters), self._shown_count - trimmed_front))
        else:
            self._shown_count = min(self._shown_count, len(new_last_clusters))

    # ------------------------------------------------------------------
    # Typewriter reveal engine (display_spec.md §7.4)
    # ------------------------------------------------------------------
    def _append_new_entry(
        self,
        role: str,
        text: str,
        *,
        commit_activity: str | None,
    ) -> None:
        # Complete any previous revealing segment before starting the new segment.
        self._cancel_typewriter()
        self._complete_reveal_in_memory()
        self._entries.append((role, text))
        self._entries = cap_transcript_entries(self._entries, max_clusters=MAX_TRANSCRIPT_CLUSTERS)
        self._last_clusters = split_graphemes(self._entries[-1][1])
        total = len(self._last_clusters)

        if getattr(self._arbiter, "fullscreen_active", False):
            # While Fullscreen is active, do not tick or flush; store full safe text.
            self._shown_count = total
            if commit_activity is not None:
                self._commit_normal(commit_activity, self._visible_transcript_hint())
            else:
                self._flush_transcript_if_changed()
            return

        self._reveal_step = max(1, math.ceil(total / TYPEWRITER_MAX_STEPS))
        self._shown_count = min(total, self._reveal_step)

        if commit_activity is not None:
            self._commit_normal(commit_activity, self._visible_transcript_hint())
        else:
            self._flush_transcript_if_changed()

        if self._shown_count < total and self._started:
            self._typewriter_task = asyncio.create_task(
                self._run_typewriter(), name="m7-display-typewriter"
            )

    def _extend_last_reply_suffix(self, fragment: str, *, flush: bool) -> None:
        old_full = self._entries[-1][1]
        new_full = old_full + fragment
        self._update_last_reply_cumulative(new_full, commit_activity=None, flush=flush)

    def _update_last_reply_cumulative(
        self,
        new_full: str,
        *,
        commit_activity: str | None,
        flush: bool = True,
    ) -> None:
        self._entries[-1] = ("reply", new_full)
        self._last_clusters = split_graphemes(new_full)
        self._apply_cluster_cap(preserve_shown_suffix=True)
        total = len(self._last_clusters)
        remaining = max(0, total - self._shown_count)

        if getattr(self._arbiter, "fullscreen_active", False):
            self._cancel_typewriter()
            self._shown_count = total
            if commit_activity is not None:
                self._commit_normal(commit_activity, self._visible_transcript_hint())
            elif flush:
                self._flush_transcript_if_changed()
            return

        if remaining > 0:
            self._reveal_step = max(1, math.ceil(remaining / TYPEWRITER_MAX_STEPS))
            if self._shown_count == 0:
                self._shown_count = min(total, self._reveal_step)
        if commit_activity is not None:
            self._commit_normal(commit_activity, self._visible_transcript_hint())
        elif flush:
            self._flush_transcript_if_changed()

        if self._shown_count < total and self._started:
            if self._typewriter_task is None or self._typewriter_task.done():
                self._typewriter_task = asyncio.create_task(
                    self._run_typewriter(), name="m7-display-typewriter"
                )

    def _replace_last_reply_immediately(
        self,
        corrected_text: str,
        *,
        commit_activity: str | None,
    ) -> None:
        self._cancel_typewriter()
        self._entries[-1] = ("reply", corrected_text)
        self._entries = cap_transcript_entries(self._entries, max_clusters=MAX_TRANSCRIPT_CLUSTERS)
        self._last_clusters = split_graphemes(self._entries[-1][1])
        self._shown_count = len(self._last_clusters)
        if commit_activity is not None:
            self._commit_normal(commit_activity, self._visible_transcript_hint())
        else:
            self._flush_transcript_if_changed()

    def _flush_transcript_if_changed(self) -> None:
        if not self._status_bar.has_capabilities:
            return
        current = self._visible_entries_tuple()
        if current == self._last_committed_transcript:
            return
        self._last_committed_transcript = current
        self._arbiter.write_main(self._visible_transcript_hint())

    async def _run_typewriter(self) -> None:
        interval = self._typewriter_interval
        next_tick = self._clock() + interval
        try:
            while (
                self._started
                and not self._interrupted
                and not getattr(self._arbiter, "fullscreen_active", False)
                and self._entries
                and self._shown_count < len(self._last_clusters)
            ):
                wait = next_tick - self._clock()
                if wait > 0:
                    await self._sleep(wait)
                else:
                    await self._sleep(0)
                if (
                    not self._started
                    or self._interrupted
                    or getattr(self._arbiter, "fullscreen_active", False)
                    or not self._entries
                ):
                    break
                now = self._clock()
                overdue = now - next_tick
                if interval > 0 and overdue + 1e-9 >= interval:
                    ticks_due = 1 + int((overdue + 1e-9) // interval)
                    next_tick += ticks_due * interval
                else:
                    ticks_due = 1
                    next_tick = max(next_tick + interval, now + interval) if interval <= 0 else next_tick + interval
                target = len(self._last_clusters)
                next_shown = min(target, self._shown_count + self._reveal_step * ticks_due)
                if next_shown != self._shown_count:
                    self._shown_count = next_shown
                    self._flush_transcript_if_changed()
        except asyncio.CancelledError:
            raise
        finally:
            if self._typewriter_task is asyncio.current_task():
                self._typewriter_task = None

    def _cancel_typewriter(self) -> None:
        task = self._typewriter_task
        self._typewriter_task = None
        if task is not None and not task.done():
            task.cancel()

    async def _stop_typewriter(self) -> None:
        task = self._typewriter_task
        self._typewriter_task = None
        if task is not None and not task.done():
            task.cancel()
        if task is not None:
            await asyncio.gather(task, return_exceptions=True)

    # ------------------------------------------------------------------
    # Fullscreen cover / release hook
    # ------------------------------------------------------------------
    def _on_fullscreen_change(self, active: bool, _owner_id: str | None) -> None:
        if active:
            self._cancel_typewriter()
            self._cancel_wake_animation()
            return
        # Pre-release: flush full safe transcript into backing model once (no animation replay).
        if (
            self._started
            and not self._interrupted
            and self._show_session_content
            and self._entries
            and self._current_activity not in {"IDLE", "WAKE", "ERROR"}
        ):
            self._complete_reveal_in_memory()
            self._flush_transcript_if_changed()

    # ------------------------------------------------------------------
    # WAKE 12-frame loop animation
    # ------------------------------------------------------------------
    def _start_wake_animation(self) -> None:
        self._cancel_wake_animation()
        if (
            not self._started
            or not self._status_bar.has_capabilities
            or getattr(self._arbiter, "fullscreen_active", False)
            or len(self._wake_durations_ms) <= 1
        ):
            return
        self._wake_task = asyncio.create_task(
            self._run_wake_animation(), name="m7-display-wake"
        )

    def _cancel_wake_animation(self) -> None:
        task = self._wake_task
        self._wake_task = None
        if task is not None and not task.done():
            task.cancel()

    async def _stop_wake_animation(self) -> None:
        task = self._wake_task
        self._wake_task = None
        if task is not None and not task.done():
            task.cancel()
        if task is not None:
            await asyncio.gather(task, return_exceptions=True)

    async def _run_wake_animation(self) -> None:
        durations = self._wake_durations_ms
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
                and self._current_activity == "WAKE"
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
                    or self._current_activity != "WAKE"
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
                self._arbiter.write_main(DisplayHint("main.wake", {"frame_index": current_idx}))
        except asyncio.CancelledError:
            raise
        finally:
            if self._wake_task is asyncio.current_task():
                self._wake_task = None


__all__ = ["ERROR_SUMMARIES", "SessionDisplay", "TYPEWRITER_INTERVAL_SECONDS", "WAKE_FRAME_DURATIONS_MS"]
