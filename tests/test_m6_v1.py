"""M6-V1-01 workstation contracts for JPEG admission and public facts."""

from __future__ import annotations

from io import BytesIO
import json
import math

from PIL import Image
import pytest

from sbd.perception.look.yolo26.facts import (
    COCO_CLASSES, Detection, format_detections, region_for_box,
)
from sbd.perception.look.yolo26.worker import decode_jpeg


def detection(class_id, confidence, center_x, *, width=0.1):
    return Detection(class_id, confidence,
        (center_x - width / 2, 0.1, center_x + width / 2, 0.4))


def jpeg(width, height):
    output = BytesIO()
    Image.new("RGB", (width, height)).save(output, "JPEG", quality=90)
    return output.getvalue()


@pytest.mark.parametrize("payload", [b"", b"not jpeg", b"x" * (8 * 1024 * 1024 + 1)])
def test_m6_v1_rejects_empty_corrupt_and_oversize_payloads(payload):
    with pytest.raises(ValueError, match="IMAGE_REJECTED"):
        decode_jpeg(payload)


@pytest.mark.parametrize("size", [(4097, 100), (3200, 2600)])
def test_m6_v1_rejects_excessive_decoded_dimensions(size):
    with pytest.raises(ValueError, match="IMAGE_REJECTED"):
        decode_jpeg(jpeg(*size))


def test_m6_v1_selects_three_physical_boxes_before_grouping():
    values = (
        detection(41, 0.90, 0.1), detection(41, 0.80, 0.5),
        detection(73, 0.75, 0.9), detection(0, 0.50, 0.5),
        detection(0, 0.499, 0.1),
    )
    raw = format_detections(values)
    value = json.loads(raw)
    assert sum(item["count"] for item in value["observations"]) == 3
    assert value["note"] == "僅列出部分辨識結果"
    assert raw == json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    assert not any(token in raw for token in ("0.9", "xyxy", "filename"))


def test_m6_v1_confidence_groups_ties_and_output_are_deterministic():
    values = (
        detection(41, 0.75, 0.5), detection(41, 0.749, 0.1),
        detection(73, 0.75, 0.9),
    )
    outputs = {format_detections(tuple(reversed(values))) for _ in range(20)}
    assert len(outputs) == 1
    observations = json.loads(outputs.pop())["observations"]
    cup = [item for item in observations if item["name"] == "杯子"]
    assert [item["certainty"] for item in cup] == ["較明確", "不確定"]


def test_m6_v1_region_boundaries_and_position_counts():
    assert region_for_box((0.0, 0.0, 2 * math.nextafter(1 / 3, 0), 1.0)) == "左邊"
    assert region_for_box((1 / 3, 0.0, 1 / 3, 1.0)) == "中間"
    assert region_for_box((math.nextafter(2 / 3, 0), 0.0,
                           math.nextafter(2 / 3, 0), 1.0)) == "中間"
    assert region_for_box((2 / 3, 0.0, 2 / 3, 1.0)) == "右邊"
    value = json.loads(format_detections((
        detection(41, 0.9, 0.1), detection(41, 0.8, 0.5),
    )))
    assert value["observations"][0]["positions"] == "左邊1個、中間1個"
    assert "畫面" not in json.dumps(value, ensure_ascii=False)


def test_m6_v1_empty_and_small_limit_remain_complete_json():
    assert format_detections(()) == '{"observations":[],"note":"本次沒有辨識到支援的物件"}'
    values = (detection(41, 0.9, 0.1), detection(73, 0.8, 0.5))
    raw = format_detections(values, limit=90)
    assert len(raw) <= 90
    assert json.loads(raw)["note"] == "僅列出部分辨識結果"


def test_m6_v1_class_map_is_complete_and_has_selected_wide_names():
    assert len(COCO_CLASSES) == 80
    assert [english for english, _ in COCO_CLASSES][58] == "potted plant"
    assert COCO_CLASSES[58][1] == "植物"
    assert COCO_CLASSES[77] == ("teddy bear", "絨毛玩偶")
