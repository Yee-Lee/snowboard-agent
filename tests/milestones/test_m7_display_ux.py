"""M7 Display UX test suite covering M7-T01 through M7-T05."""

from __future__ import annotations

import asyncio
import math
import os
from pathlib import Path
import shutil
import time
import tomllib
from types import SimpleNamespace

import pytest
from PIL import Image, ImageDraw

from sbd.action.rest import Rest
from sbd.action.speak import Speak
from sbd.action.speak.tts import MockTTSAdapter
from sbd.action.tool import Tool, ToolRegistry
from sbd.action.tool.mock_send import MockSend
from sbd.action.payload_validator import ActionPayloadValidator
from sbd.core.audio.mock import MockAudioOutput
from sbd.core.audio.volume import VolumeControlledAudioOutput
from sbd.core.config import load_config
from sbd.core.config.models import DisplayConfig
from sbd.core.display import (
    DisplayArbiter,
    DisplayHint,
    DisplayHintError,
    DisplayLifecycle,
    Oled128Renderer,
    RenderModel,
    SessionDisplay,
    StatusBar,
    make_display,
)
from sbd.core.display.lifecycle import BLANK, BOOT_OWNER, IDLE_OWNER, SHUTDOWN_OWNER
from sbd.core.display.mock import MockDisplay
from sbd.core.display.null import NullDisplay
from sbd.core.display.renderer import (
    COLOR_BG_BLACK,
    COLOR_BG_GREEN,
    COLOR_BG_YELLOW,
    COLOR_CAP_DISABLED_DARK,
    COLOR_CAP_ENABLED_DARK,
    COLOR_DIVIDER,
    COLOR_FG_GREEN,
    COLOR_FG_WHITE,
    COLOR_FG_YELLOW,
    COLOR_INPUT_BLUE,
    M7_ACTIVITY_LABELS,
)
from sbd.core.display.text import (
    LINE_START_FORBIDDEN,
    MAX_TRANSCRIPT_CLUSTERS,
    split_graphemes,
    wrap_clusters_kinsoku,
)
from sbd.core.event_bus import EventBus
from sbd.core.events import (
    ActionCompleted,
    ButtonPressed,
    ErrorOccurred,
    LLMResponse,
    PerceptionResult,
)
from sbd.core.faults import BackendDisposition, ComponentSystemFault
from sbd.core.lifecycle import ForceAbortReport
from sbd.core.resource_manager.catalog import WorkerCatalog
from sbd.core.state_manager import StateManager
from sbd.core.state_manager.manager import DisplayProjection
from sbd.core.state_manager.ports import ConversationCloseProof, ConversationReady


ROOT = Path(__file__).resolve().parents[2]
ASSETS_ROOT = ROOT / "src" / "sbd" / "core" / "display" / "assets"


def _rgb565_quantize(rgb: tuple[int, int, int]) -> int:
    r, g, b = rgb
    return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)


def _pixel565(frame: bytes, x: int, y: int) -> int:
    offset = (y * 128 + x) * 2
    return int.from_bytes(frame[offset : offset + 2], "big")


def _rect_pixels565(frame: bytes, x0: int, y0: int, w: int, h: int) -> set[int]:
    return {_pixel565(frame, x, y) for y in range(y0, y0 + h) for x in range(x0, x0 + w)}


def _blend_38_over(bg: tuple[int, int, int]) -> tuple[int, int, int]:
    alpha = int(round(255 * 0.38))
    return tuple((255 * alpha + ch * (255 - alpha)) // 255 for ch in bg)  # type: ignore[return-value]


def _activity_hint(
    activity: str,
    *,
    tool: bool = True,
    voice: bool = True,
    vision: bool = True,
    icon_frame: int | None = None,
) -> DisplayHint:
    return DisplayHint(
        "status.activity",
        {
            "activity": activity,
            "capabilities": {"tool": tool, "voice": voice, "vision": vision},
            "icon_frame": icon_frame,
        },
    )


class _CountingDisplay(MockDisplay):
    def __init__(self) -> None:
        super().__init__(DisplayConfig())

    @property
    def frames(self) -> list[bytes]:
        return self.shown_buffers


class _CountingRenderer(Oled128Renderer):
    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.render_calls = 0

    def render(self, *, size: tuple[int, int], model: RenderModel) -> bytes:
        self.render_calls += 1
        return super().render(size=size, model=model)


class _VirtualClock:
    """Deterministic virtual clock and asyncio sleep controller for timer tests."""

    def __init__(self) -> None:
        self.now = 0.0
        self._waiters: list[tuple[float, asyncio.Future[None]]] = []

    def __call__(self) -> float:
        return self.now

    async def sleep(self, delay: float) -> None:
        if delay <= 0:
            await asyncio.sleep(0)
            return
        loop = asyncio.get_running_loop()
        fut: asyncio.Future[None] = loop.create_future()
        self._waiters.append((self.now + delay, fut))
        try:
            await fut
        finally:
            self._waiters = [(t, f) for t, f in self._waiters if f is not fut]

    async def advance(self, delta: float) -> None:
        await asyncio.sleep(0)
        target = self.now + delta
        while True:
            ready = [(t, f) for t, f in self._waiters if t <= target and not f.done()]
            if not ready:
                break
            next_time = min(t for t, _ in ready)
            self.now = next_time
            for t, fut in list(self._waiters):
                if t <= next_time and not fut.done():
                    fut.set_result(None)
            await asyncio.sleep(0)
            await asyncio.sleep(0)
        self.now = target
        await asyncio.sleep(0)

    async def jump(self, delta: float) -> None:
        """Jump clock directly (simulating slow/stalled ticks) and release due waiters."""
        await asyncio.sleep(0)
        self.now += delta
        for t, fut in list(self._waiters):
            if t <= self.now and not fut.done():
                fut.set_result(None)
        await asyncio.sleep(0)
        await asyncio.sleep(0)


# ==============================================================================
# M7-T01: M7 Hint Schema, Color Tokens, WAKE Crop, Packaging & write_normal
# ==============================================================================


def test_m7_t01_hint_schema_validation_rejects_invalid_inputs() -> None:
    renderer = Oled128Renderer()

    # Valid M7 hints
    for act in M7_ACTIVITY_LABELS:
        renderer.validate(_activity_hint(act, icon_frame=None))
    for act, count in (("LISTEN", 5), ("LOOK", 5), ("THINK", 8)):
        for idx in range(count):
            renderer.validate(_activity_hint(act, icon_frame=idx))
    renderer.validate(DisplayHint("main.dashboard", {"volume_pct": None, "mqtt": "disabled"}))
    renderer.validate(DisplayHint("main.dashboard", {"volume_pct": 0, "mqtt": "disconnected"}))
    renderer.validate(DisplayHint("main.dashboard", {"volume_pct": 100, "mqtt": "connected"}))
    renderer.validate(DisplayHint("main.transcript", {"entries": [{"role": "input", "text": "嗨"}]}))
    renderer.validate(DisplayHint("main.transcript", {"entries": [{"role": "reply", "text": "你好"}]}))
    for idx in range(12):
        renderer.validate(DisplayHint("main.wake", {"frame_index": idx}))
    for idx in range(78):
        renderer.validate(DisplayHint("fullscreen.animation", {"kind": "boot", "frame_index": idx}))
    for idx in range(28):
        renderer.validate(DisplayHint("fullscreen.animation", {"kind": "shutdown", "frame_index": idx}))
    for cat in ("audio", "asr", "llm", "tts", "input", "internal"):
        renderer.validate(DisplayHint("main.error", {"category": cat, "summary": "操作未完成"}))

    # Invalid hints: unknown template, extra/missing fields, bool-as-int, static icon_frame,
    # out-of-range indices, arbitrary path strings.
    invalid_hints = [
        DisplayHint("status.unknown", {}),
        DisplayHint("status.activity", {"activity": "IDLE", "capabilities": {"tool": True, "voice": True, "vision": True}}),
        DisplayHint("status.activity", {"activity": "IDLE", "capabilities": {"tool": True, "voice": True, "vision": True}, "icon_frame": None, "extra": 1}),
        DisplayHint("status.activity", {"activity": "BOGUS", "capabilities": {"tool": True, "voice": True, "vision": True}, "icon_frame": None}),
        DisplayHint("status.activity", {"activity": "IDLE", "capabilities": {"tool": 1, "voice": True, "vision": True}, "icon_frame": None}),
        DisplayHint("status.activity", {"activity": "IDLE", "capabilities": {"tool": True, "voice": True}, "icon_frame": None}),
        # Static activities must NOT accept non-None icon_frame
        *[_activity_hint(act, icon_frame=0) for act in ("IDLE", "WAKE", "READ", "ANSWER", "TOOL", "INTERRUPT", "ERROR")],
        # Bool masquerading as int and out-of-range icon_frame
        _activity_hint("LISTEN", icon_frame=True),  # type: ignore[arg-type]
        _activity_hint("LISTEN", icon_frame=-1),
        _activity_hint("LISTEN", icon_frame=5),
        _activity_hint("LOOK", icon_frame=5),
        _activity_hint("THINK", icon_frame=8),
        _activity_hint("LISTEN", icon_frame="/etc/passwd"),  # type: ignore[arg-type]
        # main.dashboard
        DisplayHint("main.dashboard", {"volume_pct": True, "mqtt": "connected"}),
        DisplayHint("main.dashboard", {"volume_pct": -1, "mqtt": "connected"}),
        DisplayHint("main.dashboard", {"volume_pct": 101, "mqtt": "connected"}),
        DisplayHint("main.dashboard", {"volume_pct": 50, "mqtt": "wifi"}),
        DisplayHint("main.dashboard", {"volume_pct": 50}),
        # main.transcript
        DisplayHint("main.transcript", {"entries": [{"role": "system", "text": "x"}]}),
        DisplayHint("main.transcript", {"entries": [{"role": "input", "text": 123}]}),
        DisplayHint("main.transcript", {"entries": [{"role": "input", "text": "a", "extra": 1}]}),
        DisplayHint("main.transcript", {"entries": "not-a-list"}),
        # main.wake
        DisplayHint("main.wake", {"frame_index": True}),
        DisplayHint("main.wake", {"frame_index": -1}),
        DisplayHint("main.wake", {"frame_index": 12}),
        DisplayHint("main.wake", {"frame_index": "wake/frame_00.png"}),
        DisplayHint("main.wake", {"path": "/tmp/evil.png"}),
        # fullscreen.animation
        DisplayHint("fullscreen.animation", {"kind": "boot", "frame_index": True}),
        DisplayHint("fullscreen.animation", {"kind": "boot", "frame_index": 78}),
        DisplayHint("fullscreen.animation", {"kind": "shutdown", "frame_index": 28}),
        DisplayHint("fullscreen.animation", {"kind": "wake", "frame_index": 0}),
        DisplayHint("fullscreen.animation", {"kind": "boot", "frame_index": 0, "path": "/tmp/x.png"}),
        # main.error
        DisplayHint("main.error", {"category": "unknown_cat", "summary": "x"}),
        DisplayHint("main.error", {"category": "asr", "summary": 123}),
        DisplayHint("main.error", {"category": "asr"}),
    ]
    for hint in invalid_hints:
        with pytest.raises(DisplayHintError):
            renderer.validate(hint)


def test_m7_t01_palette_layout_and_wake_crop() -> None:
    renderer = Oled128Renderer()

    def render_frame(state_hint: DisplayHint, main_hint: DisplayHint | None = None) -> bytes:
        return renderer.render(
            size=(128, 128),
            model=RenderModel(status_slots=(("state", state_hint),), main=main_hint, fullscreen=None),
        )

    # All 10 SI-01..SI-10 activities produce distinct StatusBar renders
    si_bars = {
        act: render_frame(_activity_hint(act))[: 128 * 20 * 2]
        for act in M7_ACTIVITY_LABELS
    }
    assert len(set(si_bars.values())) == 10

    # Normal dark StatusBar palette: #000000 bg, #30343A divider at y=20,
    # #2E89FF enabled capability icons, #8A2D35 disabled capability icons.
    dark_mixed = render_frame(_activity_hint("IDLE", tool=True, voice=False, vision=True))
    assert _pixel565(dark_mixed, 0, 0) == _rgb565_quantize(COLOR_BG_BLACK)
    assert all(_pixel565(dark_mixed, x, 20) == _rgb565_quantize(COLOR_DIVIDER) for x in range(128))
    assert _rgb565_quantize(COLOR_FG_WHITE) in _rect_pixels565(dark_mixed, 4, 4, 12, 12)
    assert _rgb565_quantize(COLOR_CAP_ENABLED_DARK) in _rect_pixels565(dark_mixed, 70, 2, 16, 16)
    assert _rgb565_quantize(COLOR_CAP_DISABLED_DARK) in _rect_pixels565(dark_mixed, 89, 2, 16, 16)
    assert _rgb565_quantize(COLOR_CAP_ENABLED_DARK) in _rect_pixels565(dark_mixed, 108, 2, 16, 16)

    # Deep green StatusBar for LOOK and TOOL: #14563E bg, #E9FFF2 fg,
    # bright white enabled / 38% white over #14563E disabled capability icons.
    green_disabled_565 = _rgb565_quantize(_blend_38_over(COLOR_BG_GREEN))
    for act in ("LOOK", "TOOL"):
        frame = render_frame(_activity_hint(act, tool=True, voice=False, vision=False))
        assert _pixel565(frame, 0, 0) == _rgb565_quantize(COLOR_BG_GREEN)
        assert _pixel565(frame, 127, 19) == _rgb565_quantize(COLOR_BG_GREEN)
        assert _rgb565_quantize(COLOR_FG_GREEN) in _rect_pixels565(frame, 4, 4, 12, 12)
        assert _rgb565_quantize(COLOR_FG_WHITE) in _rect_pixels565(frame, 70, 2, 16, 16)
        assert green_disabled_565 in _rect_pixels565(frame, 89, 2, 16, 16)
        assert green_disabled_565 in _rect_pixels565(frame, 108, 2, 16, 16)

    # Deep yellow StatusBar for INTERRUPT: #8B671F bg, #FFF5D8 fg,
    # bright white enabled / 38% white over #8B671F disabled capability icons.
    yellow_disabled_565 = _rgb565_quantize(_blend_38_over(COLOR_BG_YELLOW))
    yellow_frame = render_frame(_activity_hint("INTERRUPT", tool=False, voice=True, vision=False))
    assert _pixel565(yellow_frame, 0, 0) == _rgb565_quantize(COLOR_BG_YELLOW)
    assert _pixel565(yellow_frame, 127, 19) == _rgb565_quantize(COLOR_BG_YELLOW)
    assert _rgb565_quantize(COLOR_FG_YELLOW) in _rect_pixels565(yellow_frame, 4, 4, 12, 12)
    assert yellow_disabled_565 in _rect_pixels565(yellow_frame, 70, 2, 16, 16)
    assert _rgb565_quantize(COLOR_FG_WHITE) in _rect_pixels565(yellow_frame, 89, 2, 16, 16)
    assert yellow_disabled_565 in _rect_pixels565(yellow_frame, 108, 2, 16, 16)

    # Returning to dark activity immediately restores blue / dark-red capability icons.
    restored = render_frame(_activity_hint("IDLE", tool=False, voice=True, vision=False))
    assert _pixel565(restored, 0, 0) == _rgb565_quantize(COLOR_BG_BLACK)
    assert _rgb565_quantize(COLOR_CAP_DISABLED_DARK) in _rect_pixels565(restored, 70, 2, 16, 16)
    assert _rgb565_quantize(COLOR_CAP_ENABLED_DARK) in _rect_pixels565(restored, 89, 2, 16, 16)

    # WAKE frame crop: source PNG has legacy pixels in y=0..20, but rendered StatusBar
    # and divider (y=0..20) must be identical to the clean WAKE StatusBar without Main.
    wake_src = Image.open(ASSETS_ROOT / "animations/m7/wake/frame_00.png").convert("RGB")
    assert any(wake_src.getpixel((x, y)) != (0, 0, 0) for y in range(28) for x in range(128))
    wake_hint = _activity_hint("WAKE", tool=True, voice=True, vision=False)
    wake_no_main = render_frame(wake_hint, None)
    wake_with_main = render_frame(wake_hint, DisplayHint("main.wake", {"frame_index": 0}))
    assert wake_with_main[: 128 * 21 * 2] == wake_no_main[: 128 * 21 * 2]
    assert wake_with_main[128 * 21 * 2 :] != bytes(128 * 107 * 2)


def test_m7_t01_offline_package_data_and_assets_present() -> None:
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    pkg_data = pyproject["tool"]["setuptools"]["package-data"]["sbd.core.display"]
    assert "assets/fonts/*" in pkg_data
    assert "assets/icons/m7/*" in pkg_data
    assert any(pattern.startswith("assets/animations/m7/") for pattern in pkg_data)

    # All required Core offline assets exist locally
    assert (ASSETS_ROOT / "fonts/NotoSansTC-Regular.otf").is_file()
    assert (ASSETS_ROOT / "fonts/NotoSansTC-Medium.otf").is_file()
    assert len(list((ASSETS_ROOT / "animations/m7/boot").glob("frame_*.png"))) == 78
    assert len(list((ASSETS_ROOT / "animations/m7/shutdown").glob("frame_*.png"))) == 28
    assert len(list((ASSETS_ROOT / "animations/m7/wake").glob("frame_*.png"))) == 12
    assert len(list((ASSETS_ROOT / "animations/m7/status_icons/si_03_listen").glob("frame_*.png"))) == 5
    assert len(list((ASSETS_ROOT / "animations/m7/status_icons/si_05_look").glob("frame_*.png"))) == 5
    assert len(list((ASSETS_ROOT / "animations/m7/status_icons/si_06_think").glob("frame_*.png"))) == 8


def test_m7_t01_write_normal_atomic_single_flush_and_fullscreen_deferral() -> None:
    async def scenario() -> None:
        device = _CountingDisplay()
        renderer = _CountingRenderer()
        arbiter = DisplayArbiter(device, renderer)
        await arbiter.start()
        device.calls.clear()
        renderer.render_calls = 0

        # (a) Valid state + main without Fullscreen -> exactly 1 render() and 1 show()
        state1 = _activity_hint("LISTEN", icon_frame=0)
        main1 = DisplayHint("main.transcript", {"entries": [{"role": "input", "text": "你好"}]})
        arbiter.write_normal(state_hint=state1, main_hint=main1)
        assert renderer.render_calls == 1
        assert device.calls == ["clear", "write_pixels", "show"]
        snap = arbiter.snapshot()
        assert dict(snap.status_slots)["state"] == state1
        assert snap.main == main1

        # (b) Invalid state_hint OR invalid main_hint -> neither slot nor main changes, 0 shows
        device.calls.clear()
        renderer.render_calls = 0
        arbiter.write_normal(
            state_hint=_activity_hint("IDLE", icon_frame=0),  # invalid: static with frame
            main_hint=DisplayHint("main.dashboard", {"volume_pct": 50, "mqtt": "connected"}),
        )
        arbiter.write_normal(
            state_hint=_activity_hint("IDLE"),
            main_hint=DisplayHint("main.dashboard", {"volume_pct": 101, "mqtt": "connected"}),
        )
        assert renderer.render_calls == 0
        assert device.calls.count("show") == 0
        assert dict(arbiter.snapshot().status_slots)["state"] == state1
        assert arbiter.snapshot().main == main1

        # (c) main_hint=None clears Main and updates state in exactly 1 show
        device.calls.clear()
        renderer.render_calls = 0
        state2 = _activity_hint("LOOK", icon_frame=0)
        arbiter.write_normal(state_hint=state2, main_hint=None)
        assert renderer.render_calls == 1
        assert device.calls.count("show") == 1
        assert dict(arbiter.snapshot().status_slots)["state"] == state2
        assert arbiter.snapshot().main is None

        # (d) Fullscreen active -> updates backing state & main with 0 shows; release flushes once
        assert arbiter.request_fullscreen("test.fs", BLANK) is True
        device.calls.clear()
        renderer.render_calls = 0
        state3 = _activity_hint("ANSWER")
        main3 = DisplayHint("main.transcript", {"entries": [{"role": "reply", "text": "完成"}]})
        arbiter.write_normal(state_hint=state3, main_hint=main3)
        assert renderer.render_calls == 0
        assert device.calls.count("show") == 0
        assert dict(arbiter.snapshot().status_slots)["state"] == state3
        assert arbiter.snapshot().main == main3

        arbiter.release_fullscreen("test.fs")
        assert renderer.render_calls == 1
        assert device.calls.count("show") == 1
        assert arbiter.snapshot().fullscreen is None
        assert dict(arbiter.snapshot().status_slots)["state"] == state3
        assert arbiter.snapshot().main == main3
        await arbiter.stop()

    asyncio.run(scenario())


# ==============================================================================
# M7-T02: Authoritative Projection, Freshness, Dialogue, Privacy & Error Mapping
# ==============================================================================


def test_m7_t02_capability_snapshot_immutable_and_authoritative_scenarios() -> None:
    async def scenario() -> None:
        clock = _VirtualClock()
        bus = EventBus()
        device = _CountingDisplay()
        renderer = _CountingRenderer()
        arbiter = DisplayArbiter(device, renderer)
        await arbiter.start()

        vol = VolumeControlledAudioOutput(MockAudioOutput(), volume_percent=65)
        status = StatusBar(arbiter, bus, clock=clock, sleep=clock.sleep)
        session = SessionDisplay(
            arbiter,
            bus,
            SimpleNamespace(),
            status_bar=status,
            volume_control=vol,
            mqtt_enabled=True,
            clock=clock,
            sleep=clock.sleep,
        )
        await status.start()
        await session.start()

        # Before startup capability snapshot, Normal must NOT expose undetermined capabilities.
        assert arbiter.snapshot().status_slots == ()

        # Inject RM startup capability snapshot once: tool=True, listen&&speak=True, look=False
        session.set_capabilities({"tool": True, "listen": True, "speak": True, "look": False})
        snap = arbiter.snapshot()
        assert dict(snap.status_slots)["state"].data["activity"] == "IDLE"
        assert dict(snap.status_slots)["state"].data["capabilities"] == {
            "tool": True, "voice": True, "vision": False,
        }
        assert snap.main == DisplayHint("main.dashboard", {"volume_pct": 65, "mqtt": "disconnected"})

        # Volume & MQTT updates refresh ONLY when actual values change
        shows_before = device.calls.count("show")
        vol.set_volume_percent(65)  # unchanged -> 0 shows
        session.set_mqtt_state("disconnected")  # unchanged -> 0 shows
        assert device.calls.count("show") == shows_before

        vol.set_volume_percent(80)
        assert device.calls.count("show") == shows_before + 1
        assert arbiter.snapshot().main == DisplayHint("main.dashboard", {"volume_pct": 80, "mqtt": "disconnected"})

        session.set_mqtt_state("connected")
        assert arbiter.snapshot().main == DisplayHint("main.dashboard", {"volume_pct": 80, "mqtt": "connected"})

        session.set_volume_percent(None)
        assert arbiter.snapshot().main == DisplayHint("main.dashboard", {"volume_pct": None, "mqtt": "connected"})

        # WAKE -> SI-02 + main.wake (clears IDLE footer)
        session.on_projection(DisplayProjection("wake", "WAKE", "WAKE", "s1", 0))
        snap = arbiter.snapshot()
        assert dict(snap.status_slots)["state"].data["activity"] == "WAKE"
        assert snap.main == DisplayHint("main.wake", {"frame_index": 0})

        # PERCEPTION listen -> SI-03, accepted input added; blank/empty does not append or clear
        session.on_projection(DisplayProjection("perception", "PERCEPTION", "LISTEN", "s1", 1))
        assert dict(arbiter.snapshot().status_slots)["state"].data["activity"] == "LISTEN"
        assert arbiter.snapshot().main is None
        session.on_projection(DisplayProjection("perception_input", "PERCEPTION", "LISTEN", "s1", 1, text="前面有什麼？"))
        await clock.advance(3.0)
        assert arbiter.snapshot().main == DisplayHint(
            "main.transcript", {"entries": [{"role": "input", "text": "前面有什麼？"}]}
        )
        # Empty / whitespace / control-only input must neither add entry nor clear existing
        session.on_projection(DisplayProjection("perception_input", "PERCEPTION", "LISTEN", "s1", 1, text="  \x00 \n "))
        assert arbiter.snapshot().main == DisplayHint(
            "main.transcript", {"entries": [{"role": "input", "text": "前面有什麼？"}]}
        )

        # Stale session / stale turn must be completely discarded
        session.on_projection(DisplayProjection("perception_input", "PERCEPTION", "LISTEN", "stale-session", 1, text="過期內容"))
        session.on_projection(DisplayProjection("perception_input", "PERCEPTION", "LISTEN", "s1", 0, text="過期回合"))
        session.on_streaming_fragment("stale-session", 1, "不該出現")
        assert "過期" not in repr(arbiter.snapshot())
        assert "不該出現" not in repr(arbiter.snapshot())

        # THINK -> SI-06, retains current-turn dialogue without duplicating input
        session.on_projection(DisplayProjection("think", "THINK", "THINK", "s1", 1))
        assert dict(arbiter.snapshot().status_slots)["state"].data["activity"] == "THINK"
        assert arbiter.snapshot().main == DisplayHint(
            "main.transcript", {"entries": [{"role": "input", "text": "前面有什麼？"}]}
        )

        # Streaming speak begins during THINK -> immediately switches to SI-07 ANSWER
        session.on_streaming_fragment("s1", 1, "我看一下。")
        assert dict(arbiter.snapshot().status_slots)["state"].data["activity"] == "ANSWER"
        await clock.advance(3.0)
        assert arbiter.snapshot().main == DisplayHint(
            "main.transcript",
            {"entries": [{"role": "input", "text": "前面有什麼？"}, {"role": "reply", "text": "我看一下。"}]},
        )
        assert "說話：" not in repr(arbiter.snapshot())

        # PERCEPTION look -> SI-05 (deep green), does NOT show intermediate observation or "查看中"
        session.on_projection(DisplayProjection("perception", "PERCEPTION", "LOOK", "s1", 2))
        assert dict(arbiter.snapshot().status_slots)["state"].data["activity"] == "LOOK"
        assert "查看中" not in repr(arbiter.snapshot())

        # ACTION tool primary -> SI-08 (deep green), retains dialogue, no raw arguments or "傳送中"
        session.on_projection(DisplayProjection("action_tool", "ACTION", "TOOL", "s1", 2))
        assert dict(arbiter.snapshot().status_slots)["state"].data["activity"] == "TOOL"
        assert "傳送中" not in repr(arbiter.snapshot())

        # tool_feedback speech -> SI-07 ANSWER, appends safe feedback
        session.on_projection(DisplayProjection("action_tool_feedback", "ACTION", "ANSWER", "s1", 2, text="已送出。"))
        await clock.advance(3.0)
        assert dict(arbiter.snapshot().status_slots)["state"].data["activity"] == "ANSWER"
        assert arbiter.snapshot().main.data["entries"][-1] == {"role": "reply", "text": "已送出。"}

        # ACTION rest retains previous visible activity & Main until true IDLE
        before_rest = arbiter.snapshot()
        session.on_projection(DisplayProjection("action_rest", "ACTION", "IDLE", "s1", 2))
        assert arbiter.snapshot() == before_rest

        # New turn (turn 3 PERCEPTION read -> SI-04 讀取) clears previous turn history
        session.on_projection(DisplayProjection("perception", "PERCEPTION", "READ", "s1", 3))
        assert dict(arbiter.snapshot().status_slots)["state"].data["activity"] == "READ"
        assert arbiter.snapshot().main is None
        session.on_projection(DisplayProjection("perception_input", "PERCEPTION", "READ", "s1", 3, text="遠端已連線"))
        await clock.advance(3.0)
        assert arbiter.snapshot().main == DisplayHint(
            "main.transcript", {"entries": [{"role": "input", "text": "遠端已連線"}]}
        )

        # ERROR mapping for every fault category + capability icons remain immutable across error/recovery
        expected_errors = [
            ("AUDIO_CAPTURE_FAILED", "audio", "音訊暫不可用"),
            ("ASR_INFERENCE_FAILED", "asr", "語音辨識未完成"),
            ("LLM_BACKEND_FAILED", "llm", "思考未完成"),
            ("TTS_GENERATION_FAILED", "tts", "語音輸出未完成"),
            ("BUTTON_CALLBACK_FAILED", "input", "輸入暫不可用"),
            ("GPIO_EVENT_READ_FAILED", "input", "輸入暫不可用"),
            ("UNKNOWN_MYSTERY_CODE", "internal", "操作未完成"),
            (None, "internal", "操作未完成"),
        ]
        for code, exp_cat, exp_summary in expected_errors:
            session.on_projection(DisplayProjection("error", "ERROR", "ERROR", "s1", 3, error_code=code))
            snap = arbiter.snapshot()
            assert dict(snap.status_slots)["state"].data["activity"] == "ERROR"
            assert dict(snap.status_slots)["state"].data["capabilities"] == {
                "tool": True, "voice": True, "vision": False,
            }
            assert snap.main == DisplayHint("main.error", {"category": exp_cat, "summary": exp_summary})
            assert "Traceback" not in repr(snap)

        # Attempt to alter capabilities after recovery must be ignored
        session.set_capabilities({"tool": False, "listen": False, "speak": False, "look": True})
        session.on_projection(DisplayProjection("idle", "IDLE", "IDLE", None, 0))
        assert dict(arbiter.snapshot().status_slots)["state"].data["capabilities"] == {
            "tool": True, "voice": True, "vision": False,
        }
        assert arbiter.snapshot().main.template == "main.dashboard"

        await session.stop()
        await status.stop()
        await arbiter.stop()

    asyncio.run(scenario())


def test_m7_t02_stale_turn_interrupt_discarded_while_current_turn_continues() -> None:
    """Same-session stale-turn INTERRUPT/ERROR must not overwrite active turn or cancel typewriter."""
    async def scenario() -> None:
        clock = _VirtualClock()
        bus = EventBus()
        device = _CountingDisplay()
        arbiter = DisplayArbiter(device, Oled128Renderer())
        await arbiter.start()

        session = SessionDisplay(arbiter, bus, SimpleNamespace(), clock=clock, sleep=clock.sleep)
        session.set_capabilities({"tool": True, "listen": True, "speak": True, "look": True})
        await session.start()

        # Enter WAKE -> turn 1 LISTEN -> turn 2 LISTEN with active typewriter reveal
        session.on_projection(DisplayProjection("wake", "WAKE", "WAKE", "s1", 0))
        session.on_projection(DisplayProjection("perception", "PERCEPTION", "LISTEN", "s1", 1))
        session.on_projection(DisplayProjection("perception", "PERCEPTION", "LISTEN", "s1", 2))
        session.on_projection(
            DisplayProjection("perception_input", "PERCEPTION", "LISTEN", "s1", 2, text="第二回合進行中輸入")
        )
        assert dict(arbiter.snapshot().status_slots)["state"].data["activity"] == "LISTEN"
        assert arbiter.snapshot().main == DisplayHint(
            "main.transcript", {"entries": [{"role": "input", "text": "第", "revealing": True}]}
        )
        assert session._typewriter_task is not None and not session._typewriter_task.done()

        # Stale turn 1 INTERRUPT (same session), stale session INTERRUPT, and stale turn 1 ERROR
        # must all be discarded without modifying Normal model, flushing, or canceling turn 2 typewriter.
        snap_before = arbiter.snapshot()
        shows_before = device.calls.count("show")
        session.on_projection(DisplayProjection("interrupt", "PERCEPTION", "INTERRUPT", "s1", 1))
        session.on_projection(DisplayProjection("interrupt", "PERCEPTION", "INTERRUPT", "stale-s", 2))
        session.on_projection(
            DisplayProjection("error", "ERROR", "ERROR", "s1", 1, error_code="ASR_INFERENCE_FAILED")
        )
        session.on_projection(
            DisplayProjection("error", "ERROR", "ERROR", "stale-s", 2, error_code="ASR_INFERENCE_FAILED")
        )
        assert arbiter.snapshot() == snap_before
        assert device.calls.count("show") == shows_before
        assert session._typewriter_task is not None and not session._typewriter_task.done()

        # Turn 2 typewriter continues revealing normally
        await clock.advance(0.12)
        assert dict(arbiter.snapshot().status_slots)["state"].data["activity"] == "LISTEN"
        assert arbiter.snapshot().main == DisplayHint(
            "main.transcript", {"entries": [{"role": "input", "text": "第二", "revealing": True}]}
        )

        # Control: valid current-turn (turn 2) INTERRUPT switches to INTERRUPT, cancels typewriter,
        # and freezes the revealed prefix.
        session.on_projection(DisplayProjection("interrupt", "PERCEPTION", "INTERRUPT", "s1", 2))
        assert dict(arbiter.snapshot().status_slots)["state"].data["activity"] == "INTERRUPT"
        assert arbiter.snapshot().main == DisplayHint(
            "main.transcript", {"entries": [{"role": "input", "text": "第二", "revealing": True}]}
        )
        assert session._typewriter_task is None
        await clock.advance(2.0)
        assert arbiter.snapshot().main == DisplayHint(
            "main.transcript", {"entries": [{"role": "input", "text": "第二", "revealing": True}]}
        )

        await session.stop()
        await arbiter.stop()
        assert session.active_tasks() == ()

    asyncio.run(scenario())


def test_m7_t02_wrapping_kinsoku_512_cap_5_lines_missing_glyph_and_privacy() -> None:
    renderer = Oled128Renderer()

    # 1. Line-start forbidden punctuation never lands at start of wrapped line
    img = Image.new("RGB", (128, 128), (0, 0, 0))
    draw = ImageDraw.Draw(img)
    sample = "今天天氣真的很好而且我們去滑雪了。明天還要繼續去滑！太棒了，真的、"
    lines = wrap_clusters_kinsoku(
        split_graphemes(sample),
        lambda s: draw.textlength(s, font=renderer._regular),
        120,
    )
    assert len(lines) >= 2
    for line in lines[1:]:
        assert line and line[0] not in LINE_START_FORBIDDEN

    # 2. Missing glyph renders identically to □ without failing
    missing_frame = renderer.render(
        size=(128, 128),
        model=RenderModel(
            status_slots=(("state", _activity_hint("ANSWER")),),
            main=DisplayHint("main.transcript", {"entries": [{"role": "reply", "text": "A\U0010ffffB"}]}),
            fullscreen=None,
        ),
    )
    box_frame = renderer.render(
        size=(128, 128),
        model=RenderModel(
            status_slots=(("state", _activity_hint("ANSWER")),),
            main=DisplayHint("main.transcript", {"entries": [{"role": "reply", "text": "A□B"}]}),
            fullscreen=None,
        ),
    )
    assert missing_frame == box_frame

    # 3. Two-color right/left alignment & 6-line upward scroll (12 px Regular, 16 px line height)
    long_reply = "第一行測試文字\n第二行測試文字\n第三行測試文字\n第四行測試文字\n第五行測試文字\n第六行最新文字"
    scrolled = renderer.render(
        size=(128, 128),
        model=RenderModel(
            status_slots=(("state", _activity_hint("ANSWER")),),
            main=DisplayHint(
                "main.transcript",
                {"entries": [{"role": "input", "text": "問"}, {"role": "reply", "text": long_reply}]},
            ),
            fullscreen=None,
        ),
    )
    # Input ("問") was pushed off top (>6 lines), so no light-blue input pixel remains in Main
    assert _rgb565_quantize(COLOR_INPUT_BLUE) not in _rect_pixels565(scrolled, 4, 24, 120, 100)
    # When only 1 short input + 1 short reply exist, light-blue is right-aligned and white is left-aligned
    two_color = renderer.render(
        size=(128, 128),
        model=RenderModel(
            status_slots=(("state", _activity_hint("ANSWER")),),
            main=DisplayHint(
                "main.transcript",
                {"entries": [{"role": "input", "text": "嗨"}, {"role": "reply", "text": "好"}]},
            ),
            fullscreen=None,
        ),
    )
    assert any(p != 0 for p in _rect_pixels565(two_color, 90, 24, 34, 16))
    assert _rect_pixels565(two_color, 4, 24, 40, 16) == {0}
    reply_pixels = _rect_pixels565(two_color, 4, 40, 30, 16)
    # Reply on left uses neutral white grayscale anti-aliasing (R/G/B equal, non-zero, no blue tint)
    assert any(p != 0 for p in reply_pixels)
    assert all(
        abs(((p >> 11) & 0x1F) - (p & 0x1F)) <= 1
        for p in reply_pixels
        if p != 0
    )
    assert _rect_pixels565(two_color, 90, 40, 34, 16) == {0}

    # 4. 512 grapheme cluster cap + SET-SHOW-SESSION-CONTENT=false privacy boundary
    async def scenario() -> None:
        clock = _VirtualClock()
        bus = EventBus()

        # 4a. 512 cluster cap
        arbiter1 = DisplayArbiter(_CountingDisplay(), Oled128Renderer())
        await arbiter1.start()
        s1 = SessionDisplay(arbiter1, bus, SimpleNamespace(), clock=clock, sleep=clock.sleep)
        s1.set_capabilities({"tool": True, "listen": True, "speak": True, "look": True})
        await s1.start()
        s1.on_projection(DisplayProjection("wake", "WAKE", "WAKE", "s1", 0))
        s1.on_projection(DisplayProjection("perception", "PERCEPTION", "LISTEN", "s1", 1))
        s1.on_projection(DisplayProjection("perception_input", "PERCEPTION", "LISTEN", "s1", 1, text="甲" * 600))
        await clock.advance(3.0)
        entries = arbiter1.snapshot().main.data["entries"]
        total_clusters = sum(len(split_graphemes(e["text"])) for e in entries)
        assert total_clusters == MAX_TRANSCRIPT_CLUSTERS
        await s1.stop()
        await arbiter1.stop()

        # 4b. SET-SHOW-SESSION-CONTENT=false hides all dialogue & triggers 0 typewriter tasks
        arbiter2 = DisplayArbiter(_CountingDisplay(), Oled128Renderer())
        await arbiter2.start()
        s2 = SessionDisplay(
            arbiter2, bus, SimpleNamespace(),
            show_session_content=False, clock=clock, sleep=clock.sleep,
        )
        s2.set_capabilities({"tool": True, "listen": True, "speak": True, "look": True})
        await s2.start()
        assert arbiter2.snapshot().main.template == "main.dashboard"
        s2.on_projection(DisplayProjection("wake", "WAKE", "WAKE", "s2", 0))
        assert arbiter2.snapshot().main.template == "main.wake"
        s2.on_projection(DisplayProjection("perception", "PERCEPTION", "LISTEN", "s2", 1))
        s2.on_projection(DisplayProjection("perception_input", "PERCEPTION", "LISTEN", "s2", 1, text="機密問題"))
        assert arbiter2.snapshot().main is None
        assert s2._typewriter_task is None
        s2.on_projection(DisplayProjection("think", "THINK", "THINK", "s2", 1))
        s2.on_streaming_fragment("s2", 1, "機密回答")
        assert dict(arbiter2.snapshot().status_slots)["state"].data["activity"] == "ANSWER"
        assert arbiter2.snapshot().main is None
        assert s2._typewriter_task is None
        s2.on_projection(DisplayProjection("action_tool_feedback", "ACTION", "ANSWER", "s2", 1, text="已送出。"))
        assert arbiter2.snapshot().main is None
        # Safe ERROR summary STILL shows when SET-SHOW-SESSION-CONTENT=false
        s2.on_projection(DisplayProjection("error", "ERROR", "ERROR", "s2", 1, error_code="LLM_BACKEND_FAILED"))
        assert arbiter2.snapshot().main == DisplayHint("main.error", {"category": "llm", "summary": "思考未完成"})
        assert "機密" not in repr(arbiter2.snapshot())
        await s2.stop()
        await arbiter2.stop()

    asyncio.run(scenario())


# ==============================================================================
# M7-T03: Cancelable Typewriter Reveal, Step Coalescing & Non-Blocking
# ==============================================================================


def test_beta_input_reveal_starts_left_then_right_aligns_when_complete() -> None:
    renderer = Oled128Renderer()
    first_line = "第一行"
    full_text = first_line + "\n第二行文字"

    def render(text: str, *, revealing: bool = True) -> bytes:
        entry = {"role": "input", "text": text}
        if revealing:
            entry["revealing"] = True
        hint = DisplayHint("main.transcript", {"entries": [entry]})
        renderer.validate(hint)
        return renderer.render(size=(128, 128), model=RenderModel((), hint, None))

    def ink(frame: bytes, row: int) -> set[int]:
        return {x for x in range(4, 124) if any(_pixel565(frame, x, y) for y in range(row, row + 16))}

    first_character = render("第")
    next_character = render("第一")
    second_line = render(first_line + "\n第")
    completed = render(full_text, revealing=False)
    assert ink(first_character, 24) < ink(next_character, 24)
    assert min(ink(first_character, 24)) == min(ink(next_character, 24))
    assert max(ink(next_character, 24)) < min(ink(completed, 24))
    assert not ink(next_character, 40)
    assert min(ink(second_line, 24)) == min(ink(first_character, 24))
    assert max(ink(second_line, 24)) < min(ink(completed, 24))
    assert max(ink(second_line, 40)) < min(ink(completed, 40))


def test_m7_t03_typewriter_graphemes_steps_streaming_correction_and_coalescing() -> None:
    async def scenario() -> None:
        clock = _VirtualClock()
        bus = EventBus()
        device = _CountingDisplay()
        arbiter = DisplayArbiter(device, Oled128Renderer())
        await arbiter.start()

        session = SessionDisplay(arbiter, bus, SimpleNamespace(), clock=clock, sleep=clock.sleep)
        session.set_capabilities({"tool": True, "listen": True, "speak": True, "look": True})
        await session.start()
        session.on_projection(DisplayProjection("wake", "WAKE", "WAKE", "s1", 0))
        session.on_projection(DisplayProjection("perception", "PERCEPTION", "LISTEN", "s1", 1))

        # 1. Short segment with combining marks (N <= 20): never splits base + combining mark
        observed_texts: list[str] = []
        orig_write_main = arbiter.write_main

        def capture_main(hint):
            if hint is not None and hint.template == "main.transcript":
                observed_texts.append(hint.data["entries"][-1]["text"])
            orig_write_main(hint)

        arbiter.write_main = capture_main  # type: ignore[method-assign]

        combining_text = "e\u0301a\u0308中\u0300BC"  # 5 grapheme clusters
        session.on_projection(DisplayProjection("perception_input", "PERCEPTION", "LISTEN", "s1", 1, text=combining_text))
        for _ in range(10):
            await clock.advance(0.12)
        assert observed_texts == [
            "e\u0301",
            "e\u0301a\u0308",
            "e\u0301a\u0308中\u0300",
            "e\u0301a\u0308中\u0300B",
            "e\u0301a\u0308中\u0300BC",
        ]
        assert len(observed_texts) <= 20

        # 2. Long segment (N = 45 > 20): step = ceil(45/20) = 3, <= 20 updates, <= 2.4s
        observed_texts.clear()
        session.on_projection(DisplayProjection("think", "THINK", "THINK", "s1", 1))
        long_reply = "字" * 45
        t_start = clock.now
        session.on_projection(DisplayProjection("action_speak", "ACTION", "ANSWER", "s1", 1, text=long_reply))
        first_shown = arbiter.snapshot().main.data["entries"][-1]["text"]
        assert len(split_graphemes(first_shown)) == math.ceil(45 / 20) == 3
        updates = 1
        while arbiter.snapshot().main.data["entries"][-1]["text"] != long_reply:
            prev = arbiter.snapshot().main.data["entries"][-1]["text"]
            await clock.advance(0.12)
            curr = arbiter.snapshot().main.data["entries"][-1]["text"]
            if curr != prev:
                updates += 1
        elapsed = clock.now - t_start
        assert updates <= 20
        assert elapsed <= 2.41

        # 3a. Streaming append mid-reveal preserves shown prefix (no replay)
        session.on_projection(DisplayProjection("perception", "PERCEPTION", "LISTEN", "s1", 2))
        session.on_projection(DisplayProjection("think", "THINK", "THINK", "s1", 2))
        session.on_streaming_fragment("s1", 2, "天空是藍色的")  # 6 clusters, step=1 -> shows "天"
        await clock.advance(0.12)  # shows "天空"
        assert arbiter.snapshot().main.data["entries"][-1]["text"] == "天空"
        session.on_streaming_fragment("s1", 2, "因為瑞利散射。")
        # Shown prefix must NOT rewind/replay!
        assert arbiter.snapshot().main.data["entries"][-1]["text"].startswith("天空")
        await clock.advance(3.0)
        assert arbiter.snapshot().main.data["entries"][-1]["text"] == "天空是藍色的因為瑞利散射。"

        # 3b. New role / segment mid-reveal completes previous segment immediately
        session.on_projection(DisplayProjection("perception", "PERCEPTION", "LISTEN", "s1", 3))
        session.on_projection(DisplayProjection("perception_input", "PERCEPTION", "LISTEN", "s1", 3, text="第一段長輸入"))
        assert arbiter.snapshot().main.data["entries"][0]["text"] == "第"
        session.on_projection(DisplayProjection("think", "THINK", "THINK", "s1", 3))
        session.on_projection(DisplayProjection("action_speak", "ACTION", "ANSWER", "s1", 3, text="回覆"))
        entries = arbiter.snapshot().main.data["entries"]
        assert entries[0] == {"role": "input", "text": "第一段長輸入"}
        assert entries[1]["role"] == "reply"

        # 3c. Authoritative non-prefix correction replaces directly without animating wrong prefix
        session.on_projection(DisplayProjection("perception", "PERCEPTION", "LISTEN", "s1", 4))
        session.on_projection(DisplayProjection("think", "THINK", "THINK", "s1", 4))
        session.on_streaming_fragment("s1", 4, "錯誤前綴開頭")
        await clock.advance(0.12)
        assert arbiter.snapshot().main.data["entries"][-1]["text"] == "錯誤"
        session.on_projection(DisplayProjection("action_speak", "ACTION", "ANSWER", "s1", 4, text="正確取代全文"))
        assert arbiter.snapshot().main.data["entries"][-1]["text"] == "正確取代全文"
        assert session._typewriter_task is None

        # 4. Overdue tick coalescing under slow refresh: jumps multiple intervals in one update
        session.on_projection(DisplayProjection("perception", "PERCEPTION", "LISTEN", "s1", 5))
        session.on_projection(DisplayProjection("perception_input", "PERCEPTION", "LISTEN", "s1", 5, text="一二三四五六七八九十"))
        assert arbiter.snapshot().main.data["entries"][-1]["text"] == "一"
        # Simulate single stall of 0.60s (5 intervals) -> coalesces 5 steps at once!
        await clock.jump(0.60)
        assert len(split_graphemes(arbiter.snapshot().main.data["entries"][-1]["text"])) >= 6

        # 5. Sub-interval SPI show() latency (e.g. 66 ms < 120 ms) keeps smooth 1-step cadence without double-jumping
        observed_steps: list[int] = []

        class _Spi66Display(_CountingDisplay):
            def show(self) -> None:
                super().show()
                clock.now += 0.066  # simulate 66 ms SSD1351 SPI transfer

        spi_device = _Spi66Display()
        spi_arbiter = DisplayArbiter(spi_device, Oled128Renderer())
        await spi_arbiter.start()
        orig_spi_main = spi_arbiter.write_main

        def track_spi(hint):
            if hint is not None and hint.template == "main.transcript":
                observed_steps.append(len(split_graphemes(hint.data["entries"][-1]["text"])))
            orig_spi_main(hint)

        spi_arbiter.write_main = track_spi  # type: ignore[method-assign]
        spi_session = SessionDisplay(spi_arbiter, bus, SimpleNamespace(), clock=clock, sleep=clock.sleep)
        spi_session.set_capabilities({"tool": True, "listen": True, "speak": True, "look": True})
        await spi_session.start()
        spi_session.on_projection(DisplayProjection("wake", "WAKE", "WAKE", "s2", 0))
        spi_session.on_projection(DisplayProjection("perception", "PERCEPTION", "LISTEN", "s2", 1))
        spi_session.on_projection(DisplayProjection("perception_input", "PERCEPTION", "LISTEN", "s2", 1, text="一二三四五六七八"))
        for _ in range(10):
            await clock.advance(0.12)
        assert observed_steps == [1, 2, 3, 4, 5, 6, 7, 8]
        await spi_session.stop()
        await spi_arbiter.stop()

        await session.stop()
        await arbiter.stop()
        assert session.active_tasks() == ()

    asyncio.run(scenario())


def test_m7_t03_typewriter_cancellation_on_interrupt_idle_error_fullscreen_and_stop() -> None:
    async def scenario() -> None:
        clock = _VirtualClock()
        bus = EventBus()
        device = _CountingDisplay()
        arbiter = DisplayArbiter(device, Oled128Renderer())
        await arbiter.start()

        session = SessionDisplay(arbiter, bus, SimpleNamespace(), clock=clock, sleep=clock.sleep)
        session.set_capabilities({"tool": True, "listen": True, "speak": True, "look": True})
        await session.start()

        # 1. INTERRUPT cancels typewriter, switches to SI-09 INTERRUPT, retains revealed prefix (no "已中止")
        session.on_projection(DisplayProjection("wake", "WAKE", "WAKE", "s1", 0))
        session.on_projection(DisplayProjection("perception", "PERCEPTION", "LISTEN", "s1", 1))
        session.on_projection(DisplayProjection("think", "THINK", "THINK", "s1", 1))
        session.on_projection(DisplayProjection("action_speak", "ACTION", "ANSWER", "s1", 1, text="這是一段還沒說完的長回答"))
        await clock.advance(0.12)
        revealed_before = arbiter.snapshot().main.data["entries"][-1]["text"]
        assert revealed_before == "這是"
        session.on_projection(DisplayProjection("interrupt", "ACTION", "INTERRUPT", "s1", 1))
        assert dict(arbiter.snapshot().status_slots)["state"].data["activity"] == "INTERRUPT"
        assert arbiter.snapshot().main.data["entries"][-1]["text"] == revealed_before
        assert "已中止" not in repr(arbiter.snapshot())
        await clock.advance(2.0)
        assert arbiter.snapshot().main.data["entries"][-1]["text"] == revealed_before
        assert session._typewriter_task is None

        # 2. IDLE cancels typewriter and clears to main.dashboard
        session.on_projection(DisplayProjection("idle", "IDLE", "IDLE", None, 0))
        assert arbiter.snapshot().main.template == "main.dashboard"

        # 3. ERROR cancels typewriter and replaces with safe main.error
        session.on_projection(DisplayProjection("wake", "WAKE", "WAKE", "s2", 0))
        session.on_projection(DisplayProjection("perception", "PERCEPTION", "LISTEN", "s2", 1))
        session.on_projection(DisplayProjection("perception_input", "PERCEPTION", "LISTEN", "s2", 1, text="測試中斷錯誤"))
        session.on_projection(DisplayProjection("error", "ERROR", "ERROR", "s2", 1, error_code="TTS_PROTOCOL_FAILED"))
        assert arbiter.snapshot().main == DisplayHint("main.error", {"category": "tts", "summary": "語音輸出未完成"})
        assert session._typewriter_task is None

        # 4. Fullscreen stops ticking (0 flushes during cover) and release shows full safe text once
        session.on_projection(DisplayProjection("wake", "WAKE", "WAKE", "s3", 0))
        session.on_projection(DisplayProjection("perception", "PERCEPTION", "LISTEN", "s3", 1))
        session.on_projection(DisplayProjection("perception_input", "PERCEPTION", "LISTEN", "s3", 1, text="覆蓋期間完整顯示"))
        assert arbiter.snapshot().main.data["entries"][-1]["text"] == "覆"
        assert arbiter.request_fullscreen("cover.owner", BLANK) is True
        shows_during = device.calls.count("show")
        await clock.advance(2.0)
        assert device.calls.count("show") == shows_during
        assert session._typewriter_task is None
        arbiter.release_fullscreen("cover.owner")
        assert device.calls.count("show") == shows_during + 1
        assert arbiter.snapshot().main.data["entries"][-1]["text"] == "覆蓋期間完整顯示"
        assert session._typewriter_task is None

        # 5. stop() cancels and awaits task, 0 residual tasks, 0 post-stop writes
        session.on_projection(DisplayProjection("action_speak", "ACTION", "ANSWER", "s3", 1, text="停止時必須收斂的長文"))
        assert session._typewriter_task is not None
        await session.stop()
        assert session.active_tasks() == ()
        shows_after_stop = device.calls.count("show")
        await clock.advance(2.0)
        assert device.calls.count("show") == shows_after_stop
        await arbiter.stop()

    asyncio.run(scenario())


# ==============================================================================
# M7-T04: Six Animations, Missing-Asset Fallbacks, 60s IDLE Blank & Degradation
# ==============================================================================


def test_m7_t04_boot_shutdown_competition_and_missing_fallbacks(tmp_path: Path) -> None:
    async def scenario() -> None:
        clock = _VirtualClock()
        device = _CountingDisplay()
        renderer = Oled128Renderer()
        arbiter = DisplayArbiter(device, renderer)
        await arbiter.start()

        held = DisplayLifecycle(arbiter, clock=clock, sleep=clock.sleep)
        await held.start()
        assert arbiter.fullscreen_owner == BOOT_OWNER
        await clock.advance(2.1)
        assert arbiter.fullscreen_owner == BOOT_OWNER
        assert arbiter.snapshot().fullscreen.data["frame_index"] == 22
        await held.stop_boot()
        assert arbiter.fullscreen_owner is None
        assert held.active_tasks() == ()

        lifecycle = DisplayLifecycle(arbiter, clock=clock, sleep=clock.sleep)

        # Boot starts non-blocking, owns BOOT_OWNER, rejects competing owners, skips overdue frames, releases in finally
        assert lifecycle.start_boot_animation() is True
        assert arbiter.fullscreen_owner == BOOT_OWNER
        assert arbiter.request_fullscreen(IDLE_OWNER, BLANK) is False
        assert arbiter.request_fullscreen(SHUTDOWN_OWNER, BLANK) is False
        # Jump half-way -> skips intermediate overdue frames
        await clock.jump(1.0)
        assert arbiter.snapshot().fullscreen is not None
        assert arbiter.snapshot().fullscreen.template == "fullscreen.animation"
        assert arbiter.snapshot().fullscreen.data["frame_index"] >= 10
        await clock.advance(8.0)
        assert arbiter.fullscreen_owner is None
        assert lifecycle.active_tasks() == ()

        # Shutdown bounded animation -> ends on fullscreen.blank -> Arbiter.stop() shows all-black
        shutdown_task = asyncio.create_task(lifecycle.run_shutdown(max_duration_seconds=3.0))
        await asyncio.sleep(0)
        assert arbiter.fullscreen_owner == SHUTDOWN_OWNER
        await clock.advance(3.5)
        assert await shutdown_task is True
        assert arbiter.snapshot().fullscreen == BLANK
        await arbiter.stop()
        assert device.frames[-1] == bytes(32768)

        # Missing-asset fallbacks
        partial = tmp_path / "assets"
        (partial / "icons/m7").mkdir(parents=True)
        (partial / "animations/m7/wake").mkdir(parents=True)
        (partial / "animations/m7/status_icons/si_03_listen").mkdir(parents=True)
        (partial / "animations/m7/status_icons/si_05_look").mkdir(parents=True)
        (partial / "animations/m7/status_icons/si_06_think").mkdir(parents=True)
        # Copy only static fallbacks + wake frame_00 + si_06 frame_00 (missing subsequent frames & boot/shutdown)
        for icon in ("status_listen.png", "status_look.png", "status_wake.png"):
            shutil.copy2(ASSETS_ROOT / "icons/m7" / icon, partial / "icons/m7" / icon)
        shutil.copy2(
            ASSETS_ROOT / "animations/m7/status_icons/si_06_think/frame_00.png",
            partial / "animations/m7/status_icons/si_06_think/frame_00.png",
        )
        shutil.copy2(ASSETS_ROOT / "animations/m7/wake/frame_00.png", partial / "animations/m7/wake/frame_00.png")

        fallback_renderer = Oled128Renderer(m7_assets_root=partial)

        # Missing subsequent wake frame falls back to frame_00
        wake_f0 = fallback_renderer.render(
            size=(128, 128),
            model=RenderModel((("state", _activity_hint("WAKE")),), DisplayHint("main.wake", {"frame_index": 0}), None),
        )
        wake_f5 = fallback_renderer.render(
            size=(128, 128),
            model=RenderModel((("state", _activity_hint("WAKE")),), DisplayHint("main.wake", {"frame_index": 5}), None),
        )
        assert wake_f5 == wake_f0

        # Missing SI-03/05 subsequent frames fall back to status_*.png; SI-06 falls back to frame_00.png
        for act in ("LISTEN", "LOOK", "THINK"):
            static_frame = fallback_renderer.render(
                size=(128, 128),
                model=RenderModel((("state", _activity_hint(act, icon_frame=None)),), None, None),
            )
            missing_anim = fallback_renderer.render(
                size=(128, 128),
                model=RenderModel((("state", _activity_hint(act, icon_frame=3)),), None, None),
            )
            assert missing_anim == static_frame

        # Missing boot/shutdown frames fall back to all-black Blank
        assert fallback_renderer.render(
            size=(128, 128),
            model=RenderModel((), None, DisplayHint("fullscreen.animation", {"kind": "boot", "frame_index": 0})),
        ) == bytes(32768)
        assert fallback_renderer.render(
            size=(128, 128),
            model=RenderModel((), None, DisplayHint("fullscreen.animation", {"kind": "shutdown", "frame_index": 0})),
        ) == bytes(32768)

        # Even wake/frame_00 missing -> Main all-black, StatusBar still shows SI-02 準備中
        (partial / "animations/m7/wake/frame_00.png").unlink()
        empty_wake_renderer = Oled128Renderer(m7_assets_root=partial)
        no_wake_frame = empty_wake_renderer.render(
            size=(128, 128),
            model=RenderModel((("state", _activity_hint("WAKE")),), DisplayHint("main.wake", {"frame_index": 0}), None),
        )
        assert no_wake_frame[128 * 21 * 2 :] == bytes(128 * 107 * 2)
        assert no_wake_frame[: 128 * 20 * 2] != bytes(128 * 20 * 2)

    asyncio.run(scenario())


def test_m7_t04_wake_si_icon_timers_60s_idle_blank_and_degradation() -> None:
    async def scenario() -> None:
        clock = _VirtualClock()
        bus = EventBus()
        device = _CountingDisplay()
        renderer = Oled128Renderer()
        arbiter = DisplayArbiter(device, renderer)
        await arbiter.start()

        lifecycle = DisplayLifecycle(arbiter, clock=clock, sleep=clock.sleep, idle_timeout_seconds=60.0)
        status = StatusBar(arbiter, bus, clock=clock, sleep=clock.sleep)
        vol = VolumeControlledAudioOutput(MockAudioOutput(), volume_percent=50)
        session = SessionDisplay(
            arbiter, bus, SimpleNamespace(),
            status_bar=status, lifecycle=lifecycle,
            volume_control=vol, mqtt_enabled=True,
            clock=clock, sleep=clock.sleep,
        )
        await status.start()
        await session.start()
        session.set_capabilities({"tool": True, "listen": True, "speak": True, "look": True})

        # Stay in IDLE for 59.9s -> still Normal; at 60.0s -> app.lifecycle.idle fullscreen.blank
        await clock.advance(59.9)
        assert arbiter.fullscreen_owner is None
        await clock.advance(0.2)
        assert arbiter.fullscreen_owner == IDLE_OWNER
        assert arbiter.snapshot().fullscreen == BLANK
        assert device.frames[-1] == bytes(32768)

        # Background Volume & MQTT changes during 60s IDLE blank update backing model ONLY (0 shows!)
        shows_while_blank = device.calls.count("show")
        vol.set_volume_percent(75)
        session.set_mqtt_state("connected")
        assert device.calls.count("show") == shows_while_blank
        assert arbiter.snapshot().main == DisplayHint("main.dashboard", {"volume_pct": 75, "mqtt": "connected"})

        # WAKE prepares WAKE Normal model BEFORE releasing idle blank -> single atomic show directly to WAKE!
        device.calls.clear()
        device.frames.clear()
        session.on_projection(DisplayProjection("wake", "WAKE", "WAKE", "s1", 0))
        assert arbiter.fullscreen_owner is None
        assert device.calls.count("show") == 1
        assert dict(arbiter.snapshot().status_slots)["state"].data["activity"] == "WAKE"
        assert arbiter.snapshot().main == DisplayHint("main.wake", {"frame_index": 0})
        # WAKE animates through frames without taking Fullscreen
        await clock.advance(0.25)
        assert arbiter.snapshot().main.data["frame_index"] > 0
        assert arbiter.fullscreen_owner is None

        # SI-03 / SI-05 / SI-06 animate left icon only without Fullscreen or moving Main
        for act in ("LISTEN", "LOOK", "THINK"):
            if act == "THINK":
                session.on_projection(DisplayProjection("think", "THINK", "THINK", "s1", 1))
            else:
                session.on_projection(DisplayProjection("perception", "PERCEPTION", act, "s1", 1))
            assert arbiter.fullscreen_owner is None
            await clock.advance(0.6)
            assert dict(arbiter.snapshot().status_slots)["state"].data["icon_frame"] is not None
            assert arbiter.fullscreen_owner is None

        # Static activities (ANSWER, TOOL, INTERRUPT, ERROR, IDLE) stop icon animation
        session.on_projection(DisplayProjection("action_speak", "ACTION", "ANSWER", "s1", 1, text="好"))
        assert status.active_tasks() == ()
        assert dict(arbiter.snapshot().status_slots)["state"].data["icon_frame"] is None

        await session.stop()
        await status.stop()
        await lifecycle.stop()
        await arbiter.stop()
        assert session.active_tasks() == ()
        assert status.active_tasks() == ()
        assert lifecycle.active_tasks() == ()

    asyncio.run(scenario())


def test_m7_t04_render_failure_and_null_display_non_blocking() -> None:
    class _ExplodingDisplay(MockDisplay):
        def __init__(self) -> None:
            super().__init__(DisplayConfig())
            self.fail = False

        def show(self) -> None:
            if self.fail:
                raise OSError("SPI failure")
            super().show()

    class _LogSpy:
        def __init__(self) -> None:
            self.errors: list[tuple[str, dict]] = []

        def error(self, msg, *, extra=None, **kw):
            self.errors.append((msg, extra or {}))

        def warning(self, *a, **kw): pass
        def debug(self, *a, **kw): pass

    async def scenario() -> None:
        clock = _VirtualClock()
        bus = EventBus()
        errors_published: list[ErrorOccurred] = []

        async def on_err(ev: ErrorOccurred) -> None:
            errors_published.append(ev)

        bus.subscribe(ErrorOccurred, on_err)

        # 1. Runtime HAL exception -> latches _rendering_enabled=False, logs DISPLAY_RENDER_DISABLED once, 0 ErrorOccurred
        device = _ExplodingDisplay()
        log = _LogSpy()
        arbiter = DisplayArbiter(device, Oled128Renderer(), logger=log)
        await arbiter.start()
        device.fail = True
        session = SessionDisplay(arbiter, bus, SimpleNamespace(), clock=clock, sleep=clock.sleep)
        session.set_capabilities({"tool": True, "listen": True, "speak": True, "look": True})
        await session.start()
        assert arbiter._rendering_enabled is False
        assert len(log.errors) == 1
        assert log.errors[0][1]["code"] == "DISPLAY_RENDER_DISABLED"
        assert errors_published == []
        # Backing model & ownership still work after degradation
        session.on_projection(DisplayProjection("wake", "WAKE", "WAKE", "s1", 0))
        assert dict(arbiter.snapshot().status_slots)["state"].data["activity"] == "WAKE"
        assert arbiter.request_fullscreen("owner.a", BLANK) is True
        assert arbiter.request_fullscreen("owner.b", BLANK) is False
        arbiter.release_fullscreen("owner.a")
        await session.stop()
        await arbiter.stop()
        assert session.active_tasks() == ()

        # 2. NullDisplay preserves backing model & ownership with 0 renderer calls and 0 residual tasks
        null_renderer = _CountingRenderer()
        null_arbiter = DisplayArbiter(NullDisplay(), null_renderer)
        await null_arbiter.start()
        null_lifecycle = DisplayLifecycle(null_arbiter, clock=clock, sleep=clock.sleep)
        null_session = SessionDisplay(
            null_arbiter, bus, SimpleNamespace(),
            lifecycle=null_lifecycle, clock=clock, sleep=clock.sleep,
        )
        null_session.set_capabilities({"tool": False, "listen": True, "speak": True, "look": False})
        await null_session.start()
        assert null_renderer.render_calls == 0
        assert dict(null_arbiter.snapshot().status_slots)["state"].data["activity"] == "IDLE"
        assert await null_lifecycle.run_shutdown() is True
        assert null_arbiter.snapshot().fullscreen == BLANK
        await null_session.stop()
        await null_lifecycle.stop()
        await null_arbiter.stop()
        assert null_session.active_tasks() == ()
        assert errors_published == []

    asyncio.run(scenario())


def test_m7_t02_real_m3_composition_and_state_manager_integration() -> None:
    """Verify real M3Composition -> RM capability injection -> StateManager -> M7 Display."""
    from sbd.core.config.defaults import DEFAULT_CONFIG
    from sbd.core.events import ShutdownRequested, StateChanged
    from sbd.core.m3_composition import M3Composition
    from sbd.core.resource_manager import ResourceManager, ResourceSpec, StartPhase

    async def scenario() -> None:
        bus = EventBus()
        rm = ResourceManager(DEFAULT_CONFIG, bus)
        comp = M3Composition()
        sm = StateManager(DEFAULT_CONFIG, bus, rm.catalog, recovery=rm, action_validator=comp.action_validator)
        rm.set_state_manager(sm)
        comp(rm, bus, DEFAULT_CONFIG)

        class _BackendWarmupProbe:
            def __init__(self, lifecycle: DisplayLifecycle) -> None:
                self._lifecycle = lifecycle
                self.started_with_boot_visible = False

            async def start(self) -> None:
                self.started_with_boot_visible = (
                    self._lifecycle._arbiter.fullscreen_owner == BOOT_OWNER
                )

            async def stop(self) -> None:
                pass

        rm.register(ResourceSpec(
            key="test.boot_backend_overlap",
            phase=StartPhase.BACKEND,
            dependencies=("core.display.lifecycle",),
            factory=lambda resolver: _BackendWarmupProbe(
                resolver.require("core.display.lifecycle")
            ),
        ))

        idle_after_session = asyncio.Event()
        seen_states: list[str] = []

        async def on_state(ev: StateChanged) -> None:
            seen_states.append(ev.new)
            if ev.new == "IDLE" and "WAKE" in seen_states:
                idle_after_session.set()

        bus.subscribe(StateChanged, on_state, name="test.m7.comp.state")
        await sm.start()
        t0 = time.monotonic()
        await rm.start()
        startup_elapsed = time.monotonic() - t0
        # Boot animation must NOT delay App ready (~1.87s animation runs in background)
        assert startup_elapsed < 1.0
        probe = rm._records["test.boot_backend_overlap"].instance
        assert probe.started_with_boot_visible is True

        arbiter: DisplayArbiter = rm._records["core.display.arbiter"].instance
        owners = rm._records["observer.status_bar"].instance
        # Startup capability snapshot was injected into StatusBar/SessionDisplay by RM
        assert owners._status.has_capabilities is True
        snap = arbiter.snapshot()
        assert dict(snap.status_slots)["state"].template == "status.activity"
        assert dict(snap.status_slots)["state"].data["activity"] == "IDLE"
        assert dict(snap.status_slots)["state"].data["capabilities"] == {
            "tool": False, "voice": True, "vision": True,
        }
        assert snap.main == DisplayHint("main.dashboard", {"volume_pct": 100, "mqtt": "disabled"})

        # Drive one real session via ButtonPressed -> WAKE -> PERCEPTION -> THINK -> ACTION rest -> IDLE
        await bus.publish(ButtonPressed("conversation", 100))
        await asyncio.wait_for(idle_after_session.wait(), 5.0)
        await asyncio.wait_for(sm._inbox.join(), 2.0)
        assert "WAKE" in seen_states and "PERCEPTION" in seen_states and seen_states[-1] == "IDLE"

        # Clean shutdown
        await bus.publish(ShutdownRequested())
        await asyncio.wait_for(sm.wait_stopped(), 5.0)
        await sm.stop()
        report = await rm.stop_all()
        assert report.failures == ()
        assert owners._session.active_tasks() == ()
        assert owners._status.active_tasks() == ()
        assert owners._lifecycle.active_tasks() == ()

    asyncio.run(scenario())


# ==============================================================================
# M7-T05: Raspberry Pi 5 + SSD1351 Real Hardware Integration & Visual Check
# ==============================================================================


class _MeasuredDisplay:
    """Thin timing proxy around real SSD1351 DisplayDriver."""

    def __init__(self, target) -> None:
        self._target = target
        self.show_latencies_ms: list[float] = []

    async def start(self) -> None:
        await self._target.start()

    async def stop(self) -> None:
        await self._target.stop()

    def size(self) -> tuple[int, int]:
        return self._target.size()

    def clear(self) -> None:
        self._target.clear()

    def write_pixels(self, buf: bytes) -> None:
        self._target.write_pixels(buf)

    def show(self) -> None:
        t0 = time.monotonic()
        self._target.show()
        self.show_latencies_ms.append((time.monotonic() - t0) * 1000.0)


@pytest.mark.rpi
def test_m7_t05_rpi_ssd1351_full_ux_and_human_visual_checklist() -> None:
    """Real Pi 5 + SSD1351 SPI integration exercising M7-T05 (HV-01..HV-04)."""
    config_env = os.environ.get("SBD_M7_RPI_CONFIG") or os.environ.get("SBD_RPI_CONFIG")
    config_path = Path(config_env) if config_env else ROOT / "config.local.yaml"
    assert config_path.is_file(), (
        f"SSD1351 Pi config not found at {config_path}; set SBD_M7_RPI_CONFIG"
    )
    config = load_config(local_path=config_path, environ={})
    assert config.core.display.driver == "ssd1351", "M7-T05 requires real ssd1351 driver"

    hold_s = float(os.environ.get("SBD_M7_HOLD_SECONDS", "1.5"))
    idle_blank_s = float(os.environ.get("SBD_M7_IDLE_BLANK_SECONDS", "60.0"))

    async def scenario() -> dict[str, object]:
        bus = EventBus()
        raw_display = make_display(config.core.display)
        display = _MeasuredDisplay(raw_display)
        renderer = Oled128Renderer()
        arbiter = DisplayArbiter(display, renderer)
        await display.start()
        await arbiter.start()

        lifecycle = DisplayLifecycle(arbiter, idle_timeout_seconds=idle_blank_s)
        status = StatusBar(arbiter, bus)
        vol = VolumeControlledAudioOutput(MockAudioOutput(), volume_percent=70)
        session = SessionDisplay(
            arbiter,
            bus,
            SimpleNamespace(),
            status_bar=status,
            lifecycle=lifecycle,
            volume_control=vol,
            mqtt_enabled=True,
        )

        try:
            # ------------------------------------------------------------------
            # Stage A (HV-02): Six capability contrast screens across Black,
            # Deep Green, and Deep Yellow StatusBar backgrounds (all enabled &
            # all disabled) using fixed status.activity hints.
            # ------------------------------------------------------------------
            for act in ("IDLE", "LOOK", "INTERRUPT"):
                for enabled in (True, False):
                    label = "enabled" if enabled else "disabled"
                    print(f"\n[M7-T05 HV-02] {act} capabilities all-{label}", flush=True)
                    arbiter.write_normal(
                        state_hint=_activity_hint(
                            act, tool=enabled, voice=enabled, vision=enabled,
                        ),
                        main_hint=None,
                    )
                    await asyncio.sleep(hold_s)

            # ------------------------------------------------------------------
            # Stage B (HV-01, HV-03, HV-04): Full M7 lifecycle & activity flow
            # ------------------------------------------------------------------
            await status.start()
            await session.start()
            session.set_capabilities({"tool": True, "listen": True, "speak": True, "look": True})

            # 1. Boot animation (~1.87s, non-blocking)
            print("[M7-T05 HV-03] Boot animation (78 frames)", flush=True)
            assert lifecycle.start_boot_animation() is True
            while lifecycle.active_tasks() and arbiter.fullscreen_owner == BOOT_OWNER:
                await asyncio.sleep(0.05)
            assert arbiter.fullscreen_owner is None
            await asyncio.sleep(hold_s)

            # 2. IDLE dashboard (volume + MQTT)
            print("[M7-T05 HV-01] SI-01 IDLE dashboard (vol=85%, mqtt=connected)", flush=True)
            vol.set_volume_percent(85)
            session.set_mqtt_state("connected")
            await asyncio.sleep(hold_s)

            # 3. WAKE (SI-02 + 12-frame Gondola v2.0)
            print("[M7-T05 HV-01/03] SI-02 WAKE Gondola v2.0 (12 frames)", flush=True)
            session.on_projection(DisplayProjection("wake", "WAKE", "WAKE", "rpi-s1", 0))
            await asyncio.sleep(max(2.5, hold_s))

            # 4. LISTEN (SI-03 animated icon + light-blue right-aligned input)
            print("[M7-T05 HV-01/03] SI-03 LISTEN + right-aligned blue input", flush=True)
            session.on_projection(DisplayProjection("perception", "PERCEPTION", "LISTEN", "rpi-s1", 1))
            await asyncio.sleep(1.2)
            session.on_projection(
                DisplayProjection("perception_input", "PERCEPTION", "LISTEN", "rpi-s1", 1, text="今天雪場的天氣怎麼樣？")
            )
            await asyncio.sleep(1.5)

            # 5. THINK (SI-06 monochrome hourglass) -> streaming ANSWER (SI-07 + 12 px 6-line scroll typewriter)
            print("[M7-T05 HV-01/03] SI-06 THINK hourglass -> SI-07 ANSWER 12px streaming typewriter", flush=True)
            session.on_projection(DisplayProjection("think", "THINK", "THINK", "rpi-s1", 1))
            await asyncio.sleep(1.5)
            t_reveal_start = time.monotonic()
            session.on_streaming_fragment("rpi-s1", 1, "今天天氣晴朗，雪質鬆軟非常適合滑行。")
            await asyncio.sleep(0.35)
            session.on_streaming_fragment("rpi-s1", 1, "下午微風轉涼，記得注意保暖並補充水分，祝你滑得開心！")
            # Wait for typewriter reveal to finish and measure bounded completion time
            deadline = time.monotonic() + 5.0
            while session._typewriter_task is not None and time.monotonic() < deadline:
                await asyncio.sleep(0.05)
            reveal_elapsed = time.monotonic() - t_reveal_start
            assert session._typewriter_task is None
            assert reveal_elapsed <= 4.0, f"Typewriter took too long under real SPI: {reveal_elapsed:.2f}s"
            await asyncio.sleep(hold_s)

            # 6. READ (SI-04 explicitly exhibited for HV-01)
            print("[M7-T05 HV-01] SI-04 READ external message", flush=True)
            session.on_projection(DisplayProjection("perception", "PERCEPTION", "READ", "rpi-s1", 2))
            session.on_projection(
                DisplayProjection("perception_input", "PERCEPTION", "READ", "rpi-s1", 2, text="外部通知：集合時間改為三點。")
            )
            await asyncio.sleep(max(1.8, hold_s))

            # 7. LOOK (SI-05 deep green + animated eye)
            print("[M7-T05 HV-01] SI-05 LOOK deep-green + eye animation", flush=True)
            session.on_projection(DisplayProjection("perception", "PERCEPTION", "LOOK", "rpi-s1", 3))
            await asyncio.sleep(max(1.4, hold_s))

            # 8. TOOL (SI-08 deep green) -> tool_feedback ANSWER (SI-07)
            print("[M7-T05 HV-01] SI-08 TOOL deep-green -> SI-07 feedback", flush=True)
            session.on_projection(DisplayProjection("action_tool", "ACTION", "TOOL", "rpi-s1", 3))
            await asyncio.sleep(hold_s)
            session.on_projection(
                DisplayProjection("action_tool_feedback", "ACTION", "ANSWER", "rpi-s1", 3, text="已送出。")
            )
            await asyncio.sleep(hold_s)

            # 9. INTERRUPT (SI-09 deep yellow, retains revealed prefix)
            print("[M7-T05 HV-01] SI-09 INTERRUPT deep-yellow (retains revealed prefix)", flush=True)
            session.on_projection(DisplayProjection("action_speak", "ACTION", "ANSWER", "rpi-s1", 3, text="這段回答將在中途被終止以確認黃底狀態欄"))
            await asyncio.sleep(0.3)
            session.on_projection(DisplayProjection("interrupt", "ACTION", "INTERRUPT", "rpi-s1", 3))
            await asyncio.sleep(hold_s)

            # 10. ERROR (SI-10 triangle-exclamation + safe Chinese summary)
            print("[M7-T05 HV-01] SI-10 ERROR triangle-exclamation + safe summary", flush=True)
            session.on_projection(
                DisplayProjection("error", "ERROR", "ERROR", "rpi-s1", 3, error_code="ASR_INFERENCE_FAILED")
            )
            await asyncio.sleep(hold_s)

            # 11. IDLE -> 60s OLED blank -> background Volume/MQTT does not wake -> WAKE single flush
            print(f"[M7-T05 HV-04] SI-01 IDLE -> waiting {idle_blank_s:.0f}s for OLED blank...", flush=True)
            session.on_projection(DisplayProjection("idle", "IDLE", "IDLE", None, 0))
            blank_deadline = time.monotonic() + idle_blank_s + 5.0
            while arbiter.fullscreen_owner != IDLE_OWNER and time.monotonic() < blank_deadline:
                await asyncio.sleep(0.1)
            assert arbiter.fullscreen_owner == IDLE_OWNER
            print("[M7-T05 HV-04] OLED blank active; testing background volume/MQTT update (must stay black)", flush=True)
            shows_at_blank = len(display.show_latencies_ms)
            vol.set_volume_percent(60)
            session.set_mqtt_state("disconnected")
            await asyncio.sleep(1.0)
            assert len(display.show_latencies_ms) == shows_at_blank, "Background IDLE update woke OLED"

            print("[M7-T05 HV-04] WAKE from blank (single flush, no IDLE flash)", flush=True)
            session.on_projection(DisplayProjection("wake", "WAKE", "WAKE", "rpi-s2", 0))
            assert arbiter.fullscreen_owner is None
            assert len(display.show_latencies_ms) == shows_at_blank + 1
            await asyncio.sleep(hold_s)

            # 12. Graceful shutdown animation -> fullscreen.blank -> Arbiter.stop() all black
            print("[M7-T05 HV-03/04] Shutdown animation (28 frames) -> all-black OLED", flush=True)
            await session.stop()
            await status.stop()
            assert await lifecycle.run_shutdown() is True
            assert arbiter.snapshot().fullscreen == BLANK
            assert arbiter._rendering_enabled is True
            assert session.active_tasks() == ()
            assert status.active_tasks() == ()
            assert lifecycle.active_tasks() == ()
            return {
                "show_count": len(display.show_latencies_ms),
                "max_show_ms": max(display.show_latencies_ms),
                "avg_show_ms": sum(display.show_latencies_ms) / len(display.show_latencies_ms),
                "reveal_elapsed_s": reveal_elapsed,
            }
        finally:
            await session.stop()
            await status.stop()
            await lifecycle.stop()
            await arbiter.stop()
            await display.stop()

    metrics = asyncio.run(scenario())
    assert metrics["show_count"] >= 30
    print(
        f"\n[M7-T05] SSD1351 SPI shows={metrics['show_count']} "
        f"avg={metrics['avg_show_ms']:.2f}ms max={metrics['max_show_ms']:.2f}ms "
        f"typewriter_reveal={metrics['reveal_elapsed_s']:.2f}s"
    )


def test_beta_boot_v2_loop_deadlines_and_ready_atomic_flush() -> None:
    async def scenario() -> None:
        clock = _VirtualClock()
        device = _CountingDisplay()
        arbiter = DisplayArbiter(device, Oled128Renderer())
        await arbiter.start()
        lifecycle = DisplayLifecycle(arbiter, clock=clock, sleep=clock.sleep)
        await lifecycle.start()
        await clock.advance(2.85)
        assert arbiter.snapshot().fullscreen.data['frame_index'] == 30
        await clock.advance(5.17)
        assert arbiter.snapshot().fullscreen.data['frame_index'] == 77
        await clock.advance(.110001)
        assert arbiter.snapshot().fullscreen.data['frame_index'] == 30
        before = len(device.frames)
        await clock.jump(10.56 + .33)
        assert arbiter.snapshot().fullscreen.data['frame_index'] == 33
        assert len(device.frames) - before == 1  # No queued catch-up frames.
        hint = DisplayHint('main.dashboard', {'volume_pct': 100, 'mqtt': 'disabled'})
        arbiter.write_main(hint)
        before = len(device.frames)
        await lifecycle.stop_boot()
        assert len(device.frames) - before == 1
        assert arbiter.fullscreen_owner is None
        assert arbiter.snapshot().main == hint
        assert lifecycle.active_tasks() == ()
        await arbiter.stop()
    asyncio.run(scenario())


@pytest.mark.parametrize('bad_index', [0, 2, 30, 31])
@pytest.mark.parametrize('invalid_size', [False, True])
def test_beta_boot_v2_unavailable_frame_holds_blank_until_ready(
    tmp_path: Path, bad_index: int, invalid_size: bool,
) -> None:
    async def scenario() -> None:
        clock = _VirtualClock()
        root = tmp_path / 'assets'
        target = root / 'animations/m7/boot'
        target.mkdir(parents=True)
        # Only this animation fixture is needed to exercise actual lifecycle fallback.
        for index in range(78):
            if index == bad_index and not invalid_size:
                continue
            size = (1, 1) if index == bad_index else (128, 128)
            Image.new('RGB', size).save(target / f'frame_{index:02d}.png')
        arbiter = DisplayArbiter(_CountingDisplay(), Oled128Renderer())
        await arbiter.start()
        lifecycle = DisplayLifecycle(arbiter, clock=clock, sleep=clock.sleep, assets_root=root)
        await lifecycle.start()
        await clock.advance(3.2)
        assert arbiter.fullscreen_owner == BOOT_OWNER
        assert arbiter.snapshot().fullscreen == BLANK
        await clock.advance(20)
        assert arbiter.snapshot().fullscreen == BLANK
        await lifecycle.stop()
        assert lifecycle.active_tasks() == ()
        assert arbiter.fullscreen_owner is None
        await arbiter.stop()
    asyncio.run(scenario())


@pytest.mark.parametrize('degraded', [False, True])
def test_beta_boot_v2_null_or_degraded_has_no_frame_timer(degraded: bool) -> None:
    async def scenario() -> None:
        arbiter = DisplayArbiter(_CountingDisplay() if degraded else NullDisplay(), Oled128Renderer())
        await arbiter.start()
        if degraded:
            arbiter._rendering_enabled = False
        clock = _VirtualClock()
        lifecycle = DisplayLifecycle(arbiter, clock=clock, sleep=clock.sleep)
        await lifecycle.start()
        await clock.advance(100)
        assert arbiter.fullscreen_owner == BOOT_OWNER
        assert clock._waiters == []
        await lifecycle.stop()
        assert lifecycle.active_tasks() == ()
        assert arbiter.fullscreen_owner is None
        await arbiter.stop()
    asyncio.run(scenario())


def test_beta_shutdown_v2_cancels_boot_and_is_bounded() -> None:
    async def scenario() -> None:
        clock = _VirtualClock()
        arbiter = DisplayArbiter(_CountingDisplay(), Oled128Renderer())
        await arbiter.start()
        lifecycle = DisplayLifecycle(arbiter, clock=clock, sleep=clock.sleep)
        await lifecycle.start()
        await clock.advance(.2)
        task = asyncio.create_task(lifecycle.run_shutdown())
        for _ in range(8):
            await asyncio.sleep(0)
        await clock.advance(.2)
        assert arbiter.fullscreen_owner == SHUTDOWN_OWNER
        assert lifecycle.active_tasks() == ()
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        assert arbiter.snapshot().fullscreen == BLANK
        await arbiter.stop()
    asyncio.run(scenario())
