#!/usr/bin/env python3
"""Run the M6 product path with an optional one-shot second-Look fault.

The ordinary product composition remains intact.  This test-only entry wraps
the real Vision adapter; Camera, YOLO, Gemma, Audio, GPIO, and Display stay real.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sbd.adaptor.errors import AdapterError
from sbd.cognition.litert_lm.adapter import LiteRTLMAdapter
from sbd.core import m2_composition
from sbd.core.config.loader import load_config
from sbd.main import bootstrap_logging, run_app
from sbd.perception.look.yolo26.adapter import Yolo26VisionAdapter


class OneShotFaultVision:
    def __init__(self, *, fault: str, capture_dir: Path | None = None, **kwargs) -> None:
        self._inner = Yolo26VisionAdapter(**kwargs)
        self._fault = fault
        self._capture_dir = capture_dir
        self.describe_count = 0

    async def start(self):
        await self._inner.start()

    async def stop(self):
        await self._inner.stop()

    async def abort(self):
        await self._inner.abort()

    async def force_abort(self):
        return await self._inner.force_abort()

    async def rebuild(self, bus=None, config=None):
        await self._inner.rebuild(bus, config)

    async def describe(self, image: bytes):
        self.describe_count += 1
        if self._capture_dir is not None:
            self._save_private("jpg", image)
        if self.describe_count == 2 and self._fault == "error":
            raise AdapterError("M6_TEST_SECOND_DESCRIBE_ERROR")
        if self.describe_count == 2 and self._fault == "timeout":
            await asyncio.Future()
        result = await self._inner.describe(image)
        if self._capture_dir is not None:
            self._save_private("facts.json", result.text.encode("utf-8"))
        return result

    def _save_private(self, suffix: str, payload: bytes) -> None:
        path = self._capture_dir / f"look-{self.describe_count:03d}.{suffix}"
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "wb") as output:
            output.write(payload)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--fault-second", choices=("none", "error", "timeout"),
                        default="none")
    parser.add_argument("--capture-dir", type=Path,
                        help="new private directory for the JPEG sent to each Look inference")
    parser.add_argument("--trace-dir", type=Path,
                        help="new private directory for the exact LLM inputs and outputs")
    args = parser.parse_args()
    config = load_config(local_path=args.config)
    if (config.cognition.llm.profile_id != "core-m5-tool-001"
            or config.perception.look.adapter.driver != "yolo26s"):
        parser.error("M6 product config with real yolo26s Vision required")
    if args.capture_dir is not None:
        args.capture_dir.mkdir(parents=True, mode=0o700, exist_ok=False)
    if args.trace_dir is not None:
        args.trace_dir.mkdir(parents=True, mode=0o700, exist_ok=False)

        original_measure = LiteRTLMAdapter.measure
        original_generate = LiteRTLMAdapter.generate
        trace_index = 0
        current_index: dict[int, int] = {}

        def save_trace(index: int, stage: str, value: dict) -> None:
            path = args.trace_dir / f"turn-{index:03d}-{stage}.json"
            descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(descriptor, "w", encoding="utf-8") as output:
                json.dump(value, output, ensure_ascii=False)

        async def traced_measure(adapter, session_id, generation, text, *, user_text=None):
            nonlocal trace_index
            trace_index += 1
            current_index[id(adapter)] = trace_index
            save_trace(trace_index, "input", {"text": text, "user_text": user_text})
            return await original_measure(adapter, session_id, generation, text,
                                          user_text=user_text)

        async def traced_generate(adapter, snapshot, text, on_safe_text=None):
            index = current_index[id(adapter)]
            try:
                result = await original_generate(adapter, snapshot, text,
                                                 on_safe_text=on_safe_text)
            except Exception as error:
                save_trace(index, "output", {"error": type(error).__name__})
                raise
            save_trace(index, "output", {"semantic": result.semantic})
            return result

        LiteRTLMAdapter.measure = traced_measure
        LiteRTLMAdapter.generate = traced_generate

    instances: list[OneShotFaultVision] = []

    def factory(**kwargs):
        instance = OneShotFaultVision(fault=args.fault_second,
                                     capture_dir=args.capture_dir, **kwargs)
        instances.append(instance)
        return instance

    m2_composition.Yolo26VisionAdapter = factory
    bootstrap_logging()
    status = asyncio.run(run_app(str(args.config)))
    print(json.dumps({
        "fault_second": args.fault_second,
        "describe_count": sum(item.describe_count for item in instances),
        "exit_code": status,
    }, separators=(",", ":")))
    return status


if __name__ == "__main__":
    raise SystemExit(main())
