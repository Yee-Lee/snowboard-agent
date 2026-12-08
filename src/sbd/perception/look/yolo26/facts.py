"""Deterministic conversion of private YOLO boxes into bounded public facts."""

from __future__ import annotations

import json
import math
import unicodedata
from dataclasses import dataclass


COCO_CLASSES: tuple[tuple[str, str], ...] = (
    ("person", "人"), ("bicycle", "自行車"), ("car", "汽車"),
    ("motorcycle", "機車"), ("airplane", "飛機"), ("bus", "公車"),
    ("train", "火車"), ("truck", "卡車"), ("boat", "船"),
    ("traffic light", "交通號誌"), ("fire hydrant", "消防栓"),
    ("stop sign", "停止標誌"), ("parking meter", "停車收費表"),
    ("bench", "長椅"), ("bird", "鳥"), ("cat", "貓"), ("dog", "狗"),
    ("horse", "馬"), ("sheep", "羊"), ("cow", "牛"),
    ("elephant", "大象"), ("bear", "熊"), ("zebra", "斑馬"),
    ("giraffe", "長頸鹿"), ("backpack", "背包"), ("umbrella", "雨傘"),
    ("handbag", "手提包"), ("tie", "領帶"), ("suitcase", "行李箱"),
    ("frisbee", "飛盤"), ("skis", "滑雪板"), ("snowboard", "單板滑雪板"),
    ("sports ball", "球"), ("kite", "風箏"), ("baseball bat", "棒球棒"),
    ("baseball glove", "棒球手套"), ("skateboard", "滑板"),
    ("surfboard", "衝浪板"), ("tennis racket", "網球拍"),
    ("bottle", "瓶子"), ("wine glass", "酒杯"), ("cup", "杯子"),
    ("fork", "叉子"), ("knife", "刀子"), ("spoon", "湯匙"),
    ("bowl", "碗"), ("banana", "香蕉"), ("apple", "蘋果"),
    ("sandwich", "三明治"), ("orange", "柳橙"), ("broccoli", "花椰菜"),
    ("carrot", "胡蘿蔔"), ("hot dog", "熱狗"), ("pizza", "披薩"),
    ("donut", "甜甜圈"), ("cake", "蛋糕"), ("chair", "椅子"),
    ("couch", "沙發"), ("potted plant", "植物"), ("bed", "床"),
    ("dining table", "餐桌"), ("toilet", "馬桶"), ("tv", "電視"),
    ("laptop", "筆記型電腦"), ("mouse", "滑鼠"), ("remote", "遙控器"),
    ("keyboard", "鍵盤"), ("cell phone", "手機"), ("microwave", "微波爐"),
    ("oven", "烤箱"), ("toaster", "烤麵包機"), ("sink", "水槽"),
    ("refrigerator", "冰箱"), ("book", "書"), ("clock", "時鐘"),
    ("vase", "花瓶"), ("scissors", "剪刀"), ("teddy bear", "絨毛玩偶"),
    ("hair drier", "吹風機"), ("toothbrush", "牙刷"),
)


@dataclass(frozen=True, slots=True)
class Detection:
    class_id: int
    confidence: float
    xyxy: tuple[float, float, float, float]


def region_for_box(xyxy: tuple[float, float, float, float]) -> str:
    center_x = (xyxy[0] + xyxy[2]) / 2
    if center_x < 1 / 3:
        return "左邊"
    if center_x < 2 / 3:
        return "中間"
    return "右邊"


def _validate_detection(value: Detection) -> None:
    if (type(value.class_id) is not int or not 0 <= value.class_id < len(COCO_CLASSES)
            or type(value.confidence) not in {int, float}
            or not math.isfinite(value.confidence)
            or type(value.xyxy) is not tuple or len(value.xyxy) != 4
            or any(type(item) not in {int, float} or not math.isfinite(item)
                   for item in value.xyxy)
            or not (0 <= value.xyxy[0] <= value.xyxy[2] <= 1)
            or not (0 <= value.xyxy[1] <= value.xyxy[3] <= 1)):
        raise ValueError("invalid detection")


def _encode(observations: list[dict[str, object]], note: str | None) -> str:
    value: dict[str, object] = {"observations": observations}
    if note is not None:
        value["note"] = note
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def format_detections(detections: tuple[Detection, ...], *, limit: int = 512) -> str:
    """Filter first, select three physical boxes, then group without raw values."""
    if type(detections) is not tuple or type(limit) is not int or limit < 1:
        raise ValueError("invalid formatter input")
    for detection in detections:
        if not isinstance(detection, Detection):
            raise ValueError("invalid detection")
        _validate_detection(detection)

    qualified = [item for item in detections if item.confidence >= 0.5]
    qualified.sort(key=lambda item: (-item.confidence, item.class_id, item.xyxy))
    selected = qualified[:3]
    partial = len(qualified) > len(selected)
    if not selected:
        output = _encode([], "本次沒有辨識到支援的物件")
        if len(unicodedata.normalize("NFC", output)) > limit:
            raise ValueError("facts limit cannot hold empty observation")
        return output

    groups: dict[tuple[int, str], dict[str, object]] = {}
    region_order = ("左邊", "中間", "右邊")
    for item in selected:
        certainty = "較明確" if item.confidence >= 0.75 else "不確定"
        key = (item.class_id, certainty)
        group = groups.setdefault(key, {"regions": {name: 0 for name in region_order}})
        group["regions"][region_for_box(item.xyxy)] += 1

    observations: list[dict[str, object]] = []
    certainty_order = {"較明確": 0, "不確定": 1}
    for (class_id, certainty), group in sorted(
            groups.items(), key=lambda pair: (pair[0][0], certainty_order[pair[0][1]])):
        regions = group["regions"]
        positions = "、".join(f"{name}{regions[name]}個" for name in region_order
                             if regions[name])
        observations.append({
            "name": COCO_CLASSES[class_id][1],
            "count": sum(regions.values()),
            "positions": positions,
            "certainty": certainty,
        })

    note = "僅列出部分辨識結果" if partial else None
    while True:
        output = _encode(observations, note)
        if len(unicodedata.normalize("NFC", output)) <= limit:
            return output
        if observations:
            observations.pop()
            note = "僅列出部分辨識結果"
            continue
        raise ValueError("facts limit cannot hold bounded observation")
