"""M6-V4-01 portable isolated-child lifecycle contracts."""

from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path
import sys
from time import monotonic_ns
from types import SimpleNamespace

import pytest

from sbd.core.lifecycle import TerminationProofError
from sbd.core.config.defaults import DEFAULT_CONFIG
from sbd.core.event_bus import EventBus
from sbd.core.resource_manager import ResourceManager, ResourceSpec, StartPhase
from sbd.perception.look.yolo26.adapter import Yolo26VisionAdapter
from sbd.perception.look.yolo26.facts import COCO_CLASSES
from sbd.perception.look.yolo26.worker import Runtime
from sbd.perception.look.yolo26 import worker as vision_worker
from sbd.perception.look.looker import Look


class Input:
    def __init__(self, process):
        self.process = process
        self.buffer = b""

    def write(self, value):
        self.buffer += value

    async def drain(self):
        while b"\n" in self.buffer:
            raw, self.buffer = self.buffer.split(b"\n", 1)
            frame = json.loads(raw)
            assert frame["op"] == "DESCRIBE"
            await self.process.lines.put(json.dumps({
                "event": "RESULT", "facts": self.process.facts,
            }).encode() + b"\n")


class Output:
    def __init__(self, process):
        self.process = process

    async def readline(self):
        return await self.process.lines.get()


class Process:
    def __init__(self, facts, *, exits=True):
        self.facts = facts
        self.exits = exits
        self.returncode = None
        self.lines = asyncio.Queue()
        self.lines.put_nowait(b'{"event":"READY"}\n')
        self.stdin = Input(self)
        self.stdout = Output(self)
        self.terminated = 0
        self.killed = 0

    def terminate(self):
        self.terminated += 1
        if self.exits:
            self.returncode = 0

    def kill(self):
        self.killed += 1
        if self.exits:
            self.returncode = -9

    async def wait(self):
        while self.returncode is None:
            await asyncio.sleep(0)
        return self.returncode


@pytest.mark.asyncio
async def test_m6_v4_abort_reaps_and_immediately_rebuilds_before_next_describe():
    processes = [Process("first"), Process("second")]
    launched = []

    async def factory(*args, **kwargs):
        process = processes[len(launched)]
        launched.append(process)
        return process

    adapter = Yolo26VisionAdapter(runtime_python=Path("/runtime/python"),
        model_path=Path("/model"), process_factory=factory)
    await adapter.start()
    assert (await adapter.describe(b"jpeg")).text == "first"
    await adapter.abort()
    for _ in range(20):
        if len(launched) == 2 and adapter._ready.is_set():
            break
        await asyncio.sleep(0)
    assert len(launched) == 2
    assert processes[0].terminated == 1
    assert (await adapter.describe(b"new jpeg")).text == "second"
    await adapter.stop()


@pytest.mark.asyncio
async def test_m6_v4_unproven_child_cleanup_is_not_reported_as_success():
    process = Process("never", exits=False)

    async def factory(*args, **kwargs):
        return process

    adapter = Yolo26VisionAdapter(runtime_python=Path("/runtime/python"),
        model_path=Path("/model"), terminate_timeout_seconds=0.001,
        kill_wait_timeout_seconds=0.001, process_factory=factory)
    await adapter.start()
    with pytest.raises(TerminationProofError):
        await adapter.abort()
    assert process.terminated == 1 and process.killed == 1


@pytest.mark.asyncio
async def test_m6_v4_cancelled_startup_reaps_child_instead_of_leaking_it():
    process = Process("unused")
    await process.lines.get()  # keep startup waiting before READY

    async def factory(*args, **kwargs):
        return process

    adapter = Yolo26VisionAdapter(runtime_python=Path("/runtime/python"),
        model_path=Path("/model"), process_factory=factory)
    task = asyncio.create_task(adapter.start())
    await asyncio.sleep(0)
    task.cancel()
    await asyncio.gather(task, return_exceptions=True)
    assert process.terminated == 1
    assert process.returncode == 0


@pytest.mark.asyncio
async def test_beta_t003_vision_ready_records_child_warmup_on_parent_clock(caplog):
    process = Process("unused")
    await process.lines.get()
    process_started_ns = monotonic_ns()
    warmup_started_ns = monotonic_ns()
    warmup_completed_ns = monotonic_ns()
    process.lines.put_nowait(json.dumps({"event": "READY", "startup_timing": {
        "process_started_ns": process_started_ns,
        "warmup_started_ns": warmup_started_ns,
        "warmup_completed_ns": warmup_completed_ns,
        "private_text": "worker data must stay private",
    }}).encode() + b"\n")

    async def factory(*args, **kwargs):
        return process

    adapter = Yolo26VisionAdapter(runtime_python=Path("/runtime/python"),
        model_path=Path("/model"), process_factory=factory)
    with caplog.at_level(logging.INFO):
        await adapter.start()
    [ready] = [record for record in caplog.records if record.msg == "VISION_READY"]
    assert ready.process_started_ns == process_started_ns
    assert ready.warmup_started_ns == warmup_started_ns
    assert ready.warmup_completed_ns == warmup_completed_ns
    assert warmup_completed_ns <= ready.received_ns <= monotonic_ns()
    assert not hasattr(ready, "startup_timing") and not hasattr(ready, "private_text")
    await adapter.stop()


def test_m6_v4_runtime_warms_once_before_first_describe(monkeypatch, tmp_path):
    calls = []
    predictions_ns = []

    class Values:
        def __init__(self, value):
            self.value = value

        def tolist(self):
            return self.value

    class Model:
        names = {index: name for index, (name, _translation) in enumerate(COCO_CLASSES)}

        def predict(self, **kwargs):
            predictions_ns.append(monotonic_ns())
            calls.append(kwargs)
            boxes = SimpleNamespace(cls=Values([]), conf=Values([]), xyxy=Values([]))
            return [SimpleNamespace(boxes=boxes)]

    fake_numpy = SimpleNamespace(uint8=object(), zeros=lambda shape, dtype: (shape, dtype),
                                 asarray=lambda image: image)
    fake_torch = SimpleNamespace(set_num_threads=lambda count: calls.append({"threads": count}))
    monkeypatch.setitem(sys.modules, "numpy", fake_numpy)
    monkeypatch.setitem(sys.modules, "torch", fake_torch)
    monkeypatch.setitem(sys.modules, "ultralytics", SimpleNamespace(YOLO=lambda path: Model()))
    runtime = Runtime(tmp_path / "yolo26s.pt")
    assert calls[0] == {"threads": 4}
    assert calls[1]["source"][0] == (640, 640, 3)
    assert runtime.describe(_jpeg()) == '{"observations":[],"note":"本次沒有辨識到支援的物件"}'
    assert len(calls) == 3
    warmup_ns, describe_ns = predictions_ns
    assert runtime.warmup_started_ns <= warmup_ns <= runtime.warmup_completed_ns <= describe_ns


def _jpeg():
    from io import BytesIO
    from PIL import Image
    output = BytesIO()
    Image.new("RGB", (16, 16)).save(output, "JPEG")
    return output.getvalue()


def test_m6_v4_child_stdout_contains_protocol_only(monkeypatch, capsys, tmp_path):
    class NoisyRuntime:
        def __init__(self, model):
            self.warmup_started_ns = 40
            self.warmup_completed_ns = 50
            print("third-party startup noise")

    monkeypatch.setattr(vision_worker, "Runtime", NoisyRuntime)
    monkeypatch.setattr(vision_worker, "process_start_monotonic_ns", lambda: 30)
    monkeypatch.setattr(sys, "argv", ["worker", "--model", str(tmp_path / "model")])
    monkeypatch.setattr(sys, "stdin", [])
    assert vision_worker.main() == 0
    captured = capsys.readouterr()
    assert json.loads(captured.out) == {"event": "READY", "startup_timing": {
        "process_started_ns": 30, "warmup_started_ns": 40, "warmup_completed_ns": 50,
    }}
    assert "third-party startup noise" in captured.err


@pytest.mark.asyncio
async def test_m6_v4_optional_vision_startup_failure_disables_look_only():
    class Resource:
        def __init__(self, fail=False):
            self.fail = fail

        async def start(self):
            if self.fail:
                raise RuntimeError("failed")

        async def stop(self):
            pass

    rm = ResourceManager(DEFAULT_CONFIG, EventBus())
    rm.register(ResourceSpec("core.camera", StartPhase.CORE, lambda resolver: Resource(),
                             capability_kind="camera"))
    rm.register(ResourceSpec("backend.perception.look.vision", StartPhase.BACKEND,
                             lambda resolver: Resource(fail=True)))
    rm.register(ResourceSpec("worker.perception.look", StartPhase.WORKER,
        lambda resolver: (resolver.require("core.camera"),
                          resolver.require("backend.perception.look.vision"), Resource())[-1],
        dependencies=("core.camera", "backend.perception.look.vision"),
        required=False, capability_kind="look", capability_dependencies=("camera",)))
    rm.register(ResourceSpec("worker.perception.listen", StartPhase.WORKER,
                             lambda resolver: Resource(), capability_kind="listen"))
    rm.register(ResourceSpec("worker.cognition.reasoner", StartPhase.WORKER,
                             lambda resolver: Resource()))
    rm.register(ResourceSpec("worker.action.rest", StartPhase.WORKER,
                             lambda resolver: Resource()))
    await rm.start()
    assert rm.capability_of("look") is False
    assert rm.capability_of("listen") is True
    await rm.stop_all()


@pytest.mark.asyncio
async def test_m6_v4_resource_manager_starts_vision_once_for_look_worker():
    class StrictVision:
        def __init__(self):
            self.starts = 0
            self.stops = 0

        async def start(self):
            self.starts += 1
            if self.starts != 1:
                raise RuntimeError("Vision started twice")

        async def stop(self):
            self.stops += 1

        async def abort(self):
            pass

    class Resource:
        async def start(self):
            pass

        async def stop(self):
            pass

    vision = StrictVision()
    bus = EventBus()
    rm = ResourceManager(DEFAULT_CONFIG, bus)
    rm.register(ResourceSpec("core.camera", StartPhase.CORE,
        lambda resolver: object(), capability_kind="camera"))
    rm.register(ResourceSpec("backend.perception.look.vision", StartPhase.BACKEND,
        lambda resolver: vision))
    rm.register(ResourceSpec("worker.perception.look", StartPhase.WORKER,
        lambda resolver: Look(
            camera=resolver.require("core.camera"),
            vision=resolver.require("backend.perception.look.vision"), bus=bus),
        dependencies=("core.camera", "backend.perception.look.vision"),
        required=False, capability_kind="look", capability_dependencies=("camera",)))
    rm.register(ResourceSpec("worker.perception.listen", StartPhase.WORKER,
        lambda resolver: Resource(), capability_kind="listen"))
    rm.register(ResourceSpec("worker.cognition.reasoner", StartPhase.WORKER,
        lambda resolver: Resource()))
    rm.register(ResourceSpec("worker.action.rest", StartPhase.WORKER,
        lambda resolver: Resource()))
    await rm.start()
    assert rm.capability_of("look") is True
    assert vision.starts == 1
    await rm.stop_all()
    assert vision.stops == 1
