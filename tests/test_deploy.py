"""Deploy Test Spec §2, using the real CLI, mock HAL and OS subprocesses."""

import asyncio
from contextlib import asynccontextmanager, suppress
from datetime import datetime
import json
import os
from pathlib import Path
import shlex
import signal
import sys
from threading import get_ident

import pytest

from sbd.core.config.validate import ConfigValueError
from sbd.core.display.mock.driver import MockDisplay
from sbd.management.__main__ import serve_control
from sbd.management.config import Settings, load_hardware
from sbd.management.hardware import AnalogReading, CLOCK_COLORS, Standby
from sbd.management.process import enable_subreaper
from sbd.management.service import Management

FIXTURE = Path(__file__).with_name("deploy_fixture_app.py").resolve()
APP_LAUNCHER = FIXTURE.parents[1] / "scripts/run-app.sh"
CONFIG = """
core:
  gpio:
    pins:
      conversation:
        pin: 17
        active_low: true
"""


class FakeClock:
    def __init__(self):
        self.value = 0
        self.tick = asyncio.Event()

    def now(self):
        return self.value

    async def sleep_until(self, deadline):
        while self.value < deadline:
            await self.tick.wait()

    async def advance_to(self, value):
        assert value >= self.value
        self.value = value
        old_tick, self.tick = self.tick, asyncio.Event()
        old_tick.set()
        # Flush state transitions due on this tick before inspecting the state.
        for _ in range(6):
            await asyncio.sleep(0)


async def observe(predicate, seconds=6):
    async with asyncio.timeout(seconds):
        while not predicate():
            await asyncio.sleep(0.01)


class Scenario:
    def __init__(self, root, cases, launcher=None):
        self.root = root
        self.config = root / "config.yaml"
        self.config.write_text(CONFIG)
        (root / "fixture.json").write_text(json.dumps(cases))
        if launcher is None:
            launcher = root / "run.sh"
            launcher.write_text(f'#!/bin/sh\nexec {shlex.quote(sys.executable)} {shlex.quote(str(FIXTURE))} "$@"\n')
            launcher.chmod(0o700)
        self.settings = Settings(root, launcher, Path(sys.executable), self.config)
        self.socket_path = root / "test.sock"
        self.clock = FakeClock()
        self.cleanup_entered = asyncio.Event()
        self.cleanup_gate = asyncio.Event()
        self.cleanup_gate.set()

    async def cleanup(self):
        self.cleanup_entered.set()
        await self.cleanup_gate.wait()
        workers = False
        for marker in self.root.glob("attempt-*/worker"):
            pid = int(marker.read_text())
            try:
                if os.waitpid(pid, os.WNOHANG)[0]:
                    continue
                fd = os.pidfd_open(pid)
            except (ChildProcessError, ProcessLookupError):
                continue
            try:
                signal.pidfd_send_signal(fd, signal.SIGTERM)
                workers = True
            except ProcessLookupError:
                pass
            finally:
                os.close(fd)
            async with asyncio.timeout(4):
                while not os.waitpid(pid, os.WNOHANG)[0]:
                    await asyncio.sleep(0.01)
        return workers

    def mark(self, attempt, name):
        (self.root / f"attempt-{attempt}" / name).touch()

    async def marker(self, attempt, name):
        await observe((self.root / f"attempt-{attempt}" / name).exists)

    def count(self):
        counter = self.root / "fixture-count"
        return int(counter.read_text() or 0) if counter.exists() else 0

    async def cli(self, command):
        child = await asyncio.create_subprocess_exec(
            sys.executable, "-c", "from sbd.management.sbdctl import main; "
            "import sys; sys.exit(main([sys.argv[1]], socket_path=sys.argv[2]))",
            command, str(self.socket_path), stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await asyncio.wait_for(child.communicate(), 8)
        assert not stderr, stderr
        return child.returncode, json.loads(stdout)

    async def state(self, state):
        await observe(lambda: self.management.state == state)
        return (await self.cli("status"))[1]

    async def gesture(self, start, end):
        await self.hardware.gpio.simulate_event(17, "falling", at=start)
        await self.hardware.gpio.simulate_event(17, "rising", at=end)
        await self.hardware.gpio.wait_callbacks()

    @asynccontextmanager
    async def run(self, *, poweroff=None):
        enable_subreaper()
        self.hardware = Standby(*load_hardware(self.config))
        self.management = Management(self.settings, self.hardware, self.cleanup,
                                     clock=self.clock, poweroff=poweroff)
        self.hardware.management = self.management
        await self.hardware.acquire()
        server = None
        try:
            server = await serve_control(self.management, self.socket_path)
            async with asyncio.timeout(45):
                yield self
        finally:
            self.cleanup_gate.set()
            self.management.request_shutdown()
            if self.management.task is not None:
                proc = self.management.proc
                if proc is not None:
                    with suppress(ProcessLookupError):
                        proc.kill()
                await asyncio.wait_for(self.management.task, 6)
            await self.hardware.release()
            if server is not None:
                server.close()
                await server.wait_closed()


def test_clock_changes_color_at_the_hour(tmp_path, monkeypatch):
    class WallClock:
        time = datetime(2026, 12, 8, 23, 58)

        @classmethod
        def now(cls):
            return cls.time

    monkeypatch.setattr("sbd.management.hardware.datetime", WallClock)
    monkeypatch.setattr("sbd.management.hardware.choice", lambda colors: colors[-1])
    scenario = Scenario(tmp_path, [])
    standby = Standby(*load_hardware(scenario.config))
    standby.management = Management(scenario.settings, standby, scenario.cleanup)

    panel_colors = {(r >> 3, g >> 2, b >> 3) for r, g, b in CLOCK_COLORS}
    assert len(panel_colors) == len(CLOCK_COLORS) == 72
    assert all(max(color) - min(color) >= 100 for color in CLOCK_COLORS)

    first = standby._frame_key()[1]
    assert first.label == "23:58"
    assert first.color == CLOCK_COLORS[-1]
    WallClock.time = datetime(2026, 12, 8, 23, 59)
    assert standby._frame_key()[1].color == first.color
    WallClock.time = datetime(2026, 12, 9, 0, 0)
    second = standby._frame_key()[1]
    assert second.label == "00:00"
    assert second.color == CLOCK_COLORS[-2]
    WallClock.time = datetime(2026, 12, 9, 0, 1)
    assert standby._frame_key()[1].color == second.color
    WallClock.time = datetime(2026, 12, 9, 1, 0)
    standby.app_stopped()
    assert standby._frame_key()[1].color == first.color


def test_analog_clock_places_hands_and_ticks_seconds(tmp_path, monkeypatch):
    class WallClock:
        time = datetime(2026, 12, 8, 3, 0, 45)

        @classmethod
        def now(cls):
            return cls.time

    monkeypatch.setattr("sbd.management.hardware.datetime", WallClock)
    scenario = Scenario(tmp_path, [])
    standby = Standby(*load_hardware(scenario.config))
    standby.management = Management(scenario.settings, standby, scenario.cleanup)
    digital = standby._frame_key()
    assert digital[1].date_label == "週二 8"
    standby.analog_clock = True
    analog = standby._frame_key()
    assert analog[1].date_label == digital[1].date_label

    reading = analog[1].analog
    assert reading == AnalogReading(3, 0, 45)
    mask = standby._analog_face(reading)
    assert mask.size == (112, 112)
    center = mask.width // 2
    assert mask.getpixel((center + 20, center)) > 200
    assert mask.getpixel((center + 2, center - 28)) > 170
    assert mask.getpixel((center - 30, center)) > 120
    WallClock.time = datetime(2026, 12, 8, 3, 0, 46)
    assert standby._frame_key()[1].analog.second == 46


@pytest.mark.asyncio
async def test_deploy_t001_start_ready_and_button_handoff(tmp_path, monkeypatch):
    class ThreadBoundDisplay(MockDisplay):
        async def start(self):
            self.owner_thread = get_ident()
            await super().start()

        def show(self):
            assert self.owner_thread == get_ident()
            super().show()

        async def stop(self):
            assert self.owner_thread == get_ident()
            await super().stop()

    monkeypatch.setattr("sbd.management.hardware.make_display", ThreadBoundDisplay)
    async with Scenario(tmp_path, [{"hold_ready": True}]).run() as s:
        initial_color = s.hardware.clock_color
        (code, response), _ = await asyncio.gather(s.cli("start"), s.gesture(10, 12))
        assert code == 0 and response["code"] in {"ACCEPTED", "ALREADY_ACTIVE"}
        await s.marker(0, "pid")
        code, response = await s.cli("start")
        assert (code, response["code"], response["state"]) == (0, "ALREADY_ACTIVE", "STARTING")
        assert not s.hardware.display_open and not s.hardware.gpio_open
        status = await s.state("STARTING")
        assert status["app_pid"] == int((tmp_path / "attempt-0/pid").read_text())
        s.mark(0, "ready")
        assert (await s.state("RUNNING"))["app_pid"] == status["app_pid"]
        s.mark(0, "exit")
        await s.state("IDLE")
        first_return_color = s.hardware.clock_color
        assert first_return_color != initial_color
        await s.hardware.gpio.simulate_event(17, "rising", at=15)
        await s.hardware.gpio.wait_callbacks()
        clock_frame = s.hardware.display.shown_buffers[-1]
        assert not s.hardware.analog_clock
        await s.gesture(16, 16.2)
        await s.clock.advance_to(0.4)
        await observe(lambda: s.hardware.analog_clock)
        assert s.hardware.analog_clock and s.hardware.clock_color == first_return_color
        await observe(lambda: s.hardware.display.shown_buffers[-1] != clock_frame)
        assert s.count() == 1 and s.management.state == "IDLE"
        await s.gesture(17, 19)
        await s.marker(1, "pid")
        s.mark(1, "ready")
        await s.state("RUNNING")
        s.mark(1, "exit")
        await s.state("IDLE")
        assert s.hardware.analog_clock and s.hardware.clock_color != first_return_color
        await s.gesture(20, 20.2)
        await s.clock.advance_to(0.8)
        await observe(lambda: not s.hardware.analog_clock)
        assert not s.hardware.analog_clock and s.count() == 2


@pytest.mark.asyncio
async def test_deploy_t008_clock_button_poweroff(tmp_path):
    requests = 0
    fail = asyncio.Event()

    async def poweroff():
        nonlocal requests
        requests += 1
        if requests == 1:
            await fail.wait()
            raise OSError("power-off request denied")

    async with Scenario(tmp_path, []).run(poweroff=poweroff) as s:
        async def double_press(start):
            await s.clock.advance_to(start)
            await s.gesture(start, start + 0.1)
            await s.clock.advance_to(start + 0.2)
            await s.gesture(start + 0.15, start + 0.25)
            assert s.hardware._frame_key()[2] == ("關閉電源？", "短按-取消", "長按-確定")
            assert not s.hardware.analog_clock

        await double_press(1)
        # The cancel row must contain bright green (#39FF14) in the OLED frame.
        width, height = s.hardware.display.size()
        cancel_top = 2 * width * (height // 2 - 9)
        cancel_bottom = 2 * width * (height // 2 + 9)
        await observe(lambda: b"\x3f\xe2" in
                      s.hardware.display.shown_buffers[-1][cancel_top:cancel_bottom])
        await s.gesture(2, 2.1)
        assert s.hardware._frame_key()[1] is not None

        await double_press(3)
        await s.clock.advance_to(13.19)
        assert s.hardware._frame_key()[1] is None
        await s.clock.advance_to(13.2)
        assert s.hardware._frame_key()[1] is not None

        await double_press(14)
        await s.hardware.gpio.simulate_event(17, "falling", at=23)
        await s.hardware.gpio.wait_callbacks()
        await s.clock.advance_to(24.2)
        await s.hardware.gpio.simulate_event(17, "rising", at=25)
        await s.hardware.gpio.wait_callbacks()
        assert s.hardware._frame_key()[1] is not None
        assert s.management.state == "IDLE" and s.count() == requests == 0

        await double_press(26)
        await s.gesture(27, 29)
        await observe(lambda: requests == 1)
        assert (await s.cli("start"))[1]["code"] == "BUSY"
        assert s.hardware._frame_key()[2] == ("Pi 關機中",)
        assert b"\xff\xff" in s.hardware.display.shown_buffers[-1]
        fail.set()
        await s.state("IDLE")
        assert s.hardware._frame_key()[2] == ("Pi 關機失敗",)
        await s.clock.advance_to(30)
        assert s.hardware._frame_key()[1] is not None

        await double_press(31)
        await s.gesture(32, 34)
        await s.state("POWERING_OFF")
        await observe(lambda: requests == 2)
        assert s.count() == 0


@pytest.mark.asyncio
async def test_deploy_t002_retry_and_lock(tmp_path):
    plan = [{"ready": False, "worker": True, "exit_code": 2},
            {"exit_code": 4}, {"ready": False, "exit_code": 3}]
    async with Scenario(tmp_path, plan).run() as s:
        s.cleanup_gate.clear()
        await s.cli("start")
        await s.marker(0, "pid")
        s.mark(0, "exit")
        await asyncio.wait_for(s.cleanup_entered.wait(), 4)
        await s.clock.advance_to(20)
        assert s.count() == 1 and not s.hardware.display_open
        s.cleanup_gate.set()
        await s.state("RETRY_WAIT")
        await s.clock.advance_to(24.99)
        assert s.count() == 1
        await s.clock.advance_to(25)
        await s.state("RUNNING")
        s.mark(1, "exit")
        await s.state("RETRY_WAIT")
        await s.clock.advance_to(29.99)
        assert s.count() == 2
        await s.clock.advance_to(30)
        await s.marker(2, "pid")
        s.mark(2, "exit")
        state = await s.state("ERROR")
        assert s.count() == 3 and state["retries_used"] == 2
        assert state["last_error"] == {"code": "APP_EXIT_NONZERO", "exit_code": 3, "signal": None}
        for command in ("start", "restart"):
            code, result = await s.cli(command)
            assert (code, result["code"]) == (3, "APP_FAILED_LOCKED")
        assert not s.hardware.registered
        await s.clock.advance_to(50)
        assert s.count() == 3 and s.management.state == "ERROR"


@pytest.mark.asyncio
async def test_deploy_t002_stop_cancels_retry(tmp_path):
    async with Scenario(tmp_path, [{"exit_code": 3}]).run() as s:
        await s.cli("start")
        await s.marker(0, "pid")
        s.mark(0, "exit")
        await s.state("RETRY_WAIT")
        assert (await s.cli("stop"))[1]["state"] == "IDLE"
        await s.clock.advance_to(10)
        await s.state("IDLE")
        assert s.count() == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(("case", "action", "expected", "failure"), [
    ({"ready": False, "worker": True}, "early_stop", "IDLE", None),
    ({"ready": False, "eof": True, "exit_code": 2}, "eof_exit", "RETRY_WAIT", "APP_EXIT_NONZERO"),
    ({"ready": False, "eof": True}, "eof_timeout", "RETRY_WAIT", "APP_READY_CHANNEL_FAILED"),
    ({"ready": False, "ignore_term": True}, "ready_timeout", "RETRY_WAIT", "APP_READY_TIMEOUT"),
    ({"ignore_term": True}, "stop_timeout", "ERROR", "APP_STOP_TIMEOUT"),
    ({"worker": True}, "exit", "ERROR", "APP_CLEANUP_FAILED"),
    ({"hold_term": True}, "restart_stop", "IDLE", None),
])
async def test_deploy_t003_exit_and_cleanup(tmp_path, case, action, expected, failure):
    control = await asyncio.create_subprocess_exec(sys.executable, "-c", "import time; time.sleep(45)")
    try:
        async with Scenario(tmp_path, [case]).run() as s:
            await s.cli("start")
            await s.marker(0, "pid")
            if case.get("eof"):
                await s.marker(0, "notified")
                await s.state("STARTING")
            if action == "early_stop":
                await s.cli("stop")
            elif action == "eof_exit":
                s.mark(0, "exit")
            elif action == "eof_timeout":
                await s.clock.advance_to(1)
            elif action == "ready_timeout":
                await s.clock.advance_to(180)
                await s.marker(0, "term")
                await s.clock.advance_to(189.99)
                assert s.management.proc.returncode is None and not s.hardware.display_open
                await s.clock.advance_to(190)
            else:
                await s.state("RUNNING")
                if action == "exit":
                    s.mark(0, "exit")
                elif action == "restart_stop":
                    await s.cli("restart")
                    await s.marker(0, "term")
                    deadline = s.management.stop_deadline
                    result = (await s.cli("stop"))[1]
                    assert result["code"] == "ALREADY_STOPPING" and s.management.stop_deadline == deadline
                    s.mark(0, "exit")
                else:
                    await s.cli("stop")
                    await s.marker(0, "term")
                    await s.clock.advance_to(119.99)
                    assert s.management.proc.returncode is None and not s.hardware.display_open
                    await s.clock.advance_to(120)
            result = await s.state(expected)
            assert result["app_pid"] is None and s.count() == 1
            assert (result["last_error"] or {}).get("code") == failure
            if action == "eof_exit":
                assert result["last_error"]["exit_code"] == 2
            if action == "stop_timeout":
                assert result["last_error"]["signal"] == signal.SIGKILL
            if case.get("worker"):
                worker = int((tmp_path / "attempt-0/worker").read_text())
                with pytest.raises(ProcessLookupError):
                    os.kill(worker, 0)
            assert control.returncode is None
    finally:
        control.terminate()
        await control.wait()


@pytest.mark.asyncio
async def test_deploy_t004_model_failure_is_app_only(tmp_path, capfd):
    s = Scenario(tmp_path, [], APP_LAUNCHER)
    s.config.write_text(CONFIG + f"""
cognition:
  llm:
    driver: litert_lm
    runtime_python: {sys.executable}
    model_path: {tmp_path / 'missing-model'}
""")
    async with s.run():
        assert (await s.state("IDLE"))["last_error"] is None
        assert s.hardware.display.shown_buffers
        await s.cli("start")
        await s.state("RETRY_WAIT")
        await s.clock.advance_to(5)
        await observe(lambda: s.management.retries_used == 2)
        await s.state("RETRY_WAIT")
        await s.clock.advance_to(10)
        status = await s.state("ERROR")
        assert status["last_error"]["exit_code"] == 2
        assert "cognition.llm.model_path" in capfd.readouterr().err
    s.config.write_text(CONFIG.replace("pin: 17", "pin: -1"))
    with pytest.raises(ConfigValueError, match="valid conversation GPIO pin"):
        load_hardware(s.config)
