"""Native YOLO26s JSON-lines child. Private images and boxes never leave it."""

from __future__ import annotations

import argparse
import base64
from contextlib import redirect_stdout
from io import BytesIO
import json
from pathlib import Path
import sys
from time import monotonic_ns

from PIL import Image, UnidentifiedImageError

from sbd.core.startup_timing import process_start_monotonic_ns

from .facts import COCO_CLASSES, Detection, format_detections


MAX_JPEG_BYTES = 8 * 1024 * 1024
MAX_SIDE = 4096
MAX_PIXELS = 8_000_000


def decode_jpeg(value: bytes) -> tuple[Image.Image, int, int]:
    if not value or len(value) > MAX_JPEG_BYTES:
        raise ValueError("IMAGE_REJECTED")
    try:
        with Image.open(BytesIO(value)) as candidate:
            if candidate.format != "JPEG":
                raise ValueError("IMAGE_REJECTED")
            width, height = candidate.size
            if (width < 1 or height < 1 or width > MAX_SIDE or height > MAX_SIDE
                    or width * height > MAX_PIXELS):
                raise ValueError("IMAGE_REJECTED")
            candidate.verify()
        with Image.open(BytesIO(value)) as candidate:
            image = candidate.convert("RGB")
            image.load()
        return image, width, height
    except (OSError, UnidentifiedImageError, ValueError, Image.DecompressionBombError):
        raise ValueError("IMAGE_REJECTED") from None


class Runtime:
    def __init__(self, model_path: Path) -> None:
        import numpy
        import torch
        from ultralytics import YOLO

        torch.set_num_threads(4)
        self._numpy = numpy
        self._model = YOLO(str(model_path))
        names = self._model.names
        actual = tuple(names[index] for index in range(len(names)))
        expected = tuple(name for name, _translation in COCO_CLASSES)
        if actual != expected:
            raise RuntimeError("CLASS_MAP_MISMATCH")
        black = numpy.zeros((640, 640, 3), dtype=numpy.uint8)
        self.warmup_started_ns = monotonic_ns()
        self._predict(black)
        self.warmup_completed_ns = monotonic_ns()

    def _predict(self, source):
        return self._model.predict(source=source, imgsz=640, rect=True, conf=0.5,
            iou=0.7, max_det=100, device="cpu", verbose=False)

    def describe(self, payload: bytes) -> str:
        image, width, height = decode_jpeg(payload)
        results = self._predict(self._numpy.asarray(image))
        if len(results) != 1:
            raise RuntimeError("INFERENCE_RESULT_INVALID")
        detections = []
        boxes = results[0].boxes
        for class_id, confidence, xyxy in zip(
                boxes.cls.tolist(), boxes.conf.tolist(), boxes.xyxy.tolist(), strict=True):
            x1, y1, x2, y2 = xyxy
            detections.append(Detection(int(class_id), float(confidence),
                (x1 / width, y1 / height, x2 / width, y2 / height)))
        return format_detections(tuple(detections))


def _write(value: dict[str, object]) -> None:
    sys.stdout.write(json.dumps(value, ensure_ascii=True, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=Path, required=True)
    args = parser.parse_args()
    process_started_ns = process_start_monotonic_ns()
    try:
        # Ultralytics may announce first-use settings or warnings on stdout.
        # Keep the child stdout reserved exclusively for the JSON-lines wire.
        with redirect_stdout(sys.stderr):
            runtime = Runtime(args.model)
        _write({"event": "READY", "startup_timing": {
            "process_started_ns": process_started_ns,
            "warmup_started_ns": runtime.warmup_started_ns,
            "warmup_completed_ns": runtime.warmup_completed_ns,
        }})
    except Exception:
        _write({"event": "START_FAILED"})
        return 2
    for raw in sys.stdin:
        try:
            frame = json.loads(raw)
            if type(frame) is not dict or set(frame) != {"op", "image"} or frame["op"] != "DESCRIBE":
                raise RuntimeError("PROTOCOL_FAILED")
            image = base64.b64decode(frame["image"], validate=True)
            with redirect_stdout(sys.stderr):
                facts = runtime.describe(image)
            _write({"event": "RESULT", "facts": facts})
        except ValueError:
            _write({"event": "REQUEST_FAILED", "code": "IMAGE_REJECTED"})
        except Exception:
            _write({"event": "REQUEST_FAILED", "code": "INFERENCE_FAILED"})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
