"""M6 test-only one-shot faults preserve the real adapter lifecycle seam."""

import asyncio
import stat
from types import SimpleNamespace

import pytest

from sbd.adaptor.errors import AdapterError
from scripts import m6_manual


class Inner:
    def __init__(self, **kwargs):
        self.aborts = 0
        self.calls = 0

    async def describe(self, image):
        self.calls += 1
        return SimpleNamespace(text="ok")

    async def abort(self):
        self.aborts += 1


@pytest.mark.asyncio
async def test_m6_second_describe_error_is_one_shot(monkeypatch):
    monkeypatch.setattr(m6_manual, "Yolo26VisionAdapter", Inner)
    vision = m6_manual.OneShotFaultVision(fault="error")
    assert (await vision.describe(b"one")).text == "ok"
    with pytest.raises(AdapterError):
        await vision.describe(b"two")
    assert (await vision.describe(b"three")).text == "ok"
    assert vision._inner.calls == 2


@pytest.mark.asyncio
async def test_m6_second_describe_timeout_can_abort_and_then_reuse(monkeypatch):
    monkeypatch.setattr(m6_manual, "Yolo26VisionAdapter", Inner)
    vision = m6_manual.OneShotFaultVision(fault="timeout")
    assert (await vision.describe(b"one")).text == "ok"
    task = asyncio.create_task(vision.describe(b"two"))
    await asyncio.sleep(0)
    task.cancel()
    await asyncio.gather(task, return_exceptions=True)
    await vision.abort()
    assert vision._inner.aborts == 1
    assert (await vision.describe(b"three")).text == "ok"


@pytest.mark.asyncio
async def test_m6_manual_capture_records_exact_input_before_fault(monkeypatch, tmp_path):
    monkeypatch.setattr(m6_manual, "Yolo26VisionAdapter", Inner)
    vision = m6_manual.OneShotFaultVision(fault="error", capture_dir=tmp_path)
    await vision.describe(b"first JPEG")
    with pytest.raises(AdapterError):
        await vision.describe(b"second JPEG")
    assert (tmp_path / "look-001.jpg").read_bytes() == b"first JPEG"
    assert (tmp_path / "look-001.facts.json").read_bytes() == b"ok"
    second = tmp_path / "look-002.jpg"
    assert second.read_bytes() == b"second JPEG"
    assert not (tmp_path / "look-002.facts.json").exists()
    assert stat.S_IMODE(second.stat().st_mode) == 0o600
