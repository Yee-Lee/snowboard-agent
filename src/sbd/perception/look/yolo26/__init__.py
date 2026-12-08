"""YOLO26s Vision adapter and deterministic public-facts formatting."""

from .adapter import Yolo26VisionAdapter
from .facts import COCO_CLASSES, Detection, format_detections, region_for_box

__all__ = [
    "COCO_CLASSES",
    "Detection",
    "Yolo26VisionAdapter",
    "format_detections",
    "region_for_box",
]
