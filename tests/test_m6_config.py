"""M6-V4-01 fixed product configuration contract."""

from dataclasses import replace

import pytest

from sbd.core.config.models import VisionConfig
from sbd.core.config.validate import ConfigValueError, validate_config
from tests.test_m5t_config import m5_config


def m6_config(tmp_path):
    config = m5_config(tmp_path)
    runtime = tmp_path / "vision-python"
    runtime.write_bytes(b"python")
    model = tmp_path / "yolo26s.pt"
    model.write_bytes(b"weights")
    startup = replace(config.resource.startup_timeout_seconds,
        by_kind={**config.resource.startup_timeout_seconds.by_kind,
                 "backend.perception.look.vision": 30.0})
    return replace(config,
        perception=replace(config.perception,
            timeout_seconds=replace(config.perception.timeout_seconds, look=5.0),
            look=replace(config.perception.look, adapter=VisionConfig(
                driver="yolo26s", model_path=model, runtime_python=runtime))),
        resource=replace(config.resource, startup_timeout_seconds=startup),
        core=replace(config.core, camera=replace(config.core.camera,
            driver="picamera2", format="JPEG", width=1640, height=1232, quality=90)))


def test_m6_config_accepts_only_fixed_camera_timeouts_and_paths(tmp_path):
    config = m6_config(tmp_path)
    validate_config(config)
    invalid = (
        replace(config, perception=replace(config.perception,
            timeout_seconds=replace(config.perception.timeout_seconds, look=4.9))),
        replace(config, core=replace(config.core,
            camera=replace(config.core.camera, width=640))),
        replace(config, resource=replace(config.resource,
            startup_timeout_seconds=replace(config.resource.startup_timeout_seconds,
                by_kind={**config.resource.startup_timeout_seconds.by_kind,
                         "backend.perception.look.vision": 29.0}))),
        replace(config, perception=replace(config.perception,
            look=replace(config.perception.look, adapter=replace(
                config.perception.look.adapter, model_path=tmp_path / "missing")))),
    )
    for value in invalid:
        with pytest.raises(ConfigValueError):
            validate_config(value)
