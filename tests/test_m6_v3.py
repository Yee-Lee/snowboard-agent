"""M6-V3-01 workstation empty/error/timeout Look boundaries."""

from __future__ import annotations

import asyncio

import pytest

from sbd.adaptor.errors import AdapterError
from sbd.core.config.models import CameraConfig
from sbd.core.event_bus import EventBus
from sbd.core.events import ErrorOccurred, PerceptionResult
from sbd.core.camera.mock import MockCamera
from sbd.perception.look import Look, MockVisionAdapter, VisionResult


class FailingCamera:
    async def capture(self):
        raise AdapterError("private")


class CountingBlockedVision(MockVisionAdapter):
    def __init__(self):
        super().__init__(blocked=True)
        self.aborts = 0

    async def abort(self):
        self.aborts += 1
        await super().abort()


def record_bus():
    bus = EventBus()
    facts = []
    errors = []
    bus.subscribe(PerceptionResult, lambda event: _append(facts, event))
    bus.subscribe(ErrorOccurred, lambda event: _append(errors, event))
    return bus, facts, errors


async def _append(values, value):
    values.append(value)


@pytest.mark.asyncio
async def test_m6_v3_empty_detection_is_success_not_error():
    bus, facts, errors = record_bus()
    empty = '{"observations":[],"note":"本次沒有辨識到支援的物件"}'
    look = Look(camera=MockCamera(CameraConfig(driver="mock", width=2, height=2)),
        vision=MockVisionAdapter((VisionResult(empty),)), bus=bus)
    await look.perceive("s", 1, 1, 1.0)
    assert [(fact.status, fact.text) for fact in facts] == [("ok", empty)]
    assert errors == []


@pytest.mark.asyncio
async def test_m6_v3_capture_and_inference_errors_are_translatable():
    for camera, vision in (
        (FailingCamera(), MockVisionAdapter()),
        (MockCamera(CameraConfig(driver="mock", width=2, height=2)),
         MockVisionAdapter((AdapterError("private"),))),
    ):
        bus, facts, errors = record_bus()
        await Look(camera=camera, vision=vision, bus=bus).perceive("s", 1, 1, 1.0)
        assert [(fact.status, fact.text) for fact in facts] == [("error", None)]
        assert errors == []


@pytest.mark.asyncio
async def test_m6_v3_timeout_aborts_vision_and_publishes_no_late_success():
    bus, facts, errors = record_bus()
    vision = CountingBlockedVision()
    look = Look(camera=MockCamera(CameraConfig(driver="mock", width=2, height=2)),
        vision=vision, bus=bus)
    await look.perceive("s", 1, 1, 0.001)
    await asyncio.sleep(0)
    assert vision.aborts == 1
    assert [(fact.status, fact.text) for fact in facts] == [("timeout", None)]
    assert errors == []
