"""VR1-A-001 — save optional voice settings without changing the user's base."""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys

import yaml

from sbd.core.config import load_config
from tests.test_config import _vr1_document


def test_r1_config_tool_preserves_paths_other_settings_and_existing_files(tmp_path):
    document = _vr1_document(tmp_path, profile="baseline")
    document["log"] = {"file": "logs/private.log", "level": "WARNING"}
    source = tmp_path / "base.yaml"
    source.write_text(yaml.safe_dump(document))
    original_bytes = source.read_bytes()
    before = load_config(local_path=source, environ={})
    assets = tmp_path / "r1-assets"
    assets.mkdir()
    (assets / "model").symlink_to(tmp_path / "model", target_is_directory=True)
    (assets / "vocos-16khz-univ.onnx").symlink_to(tmp_path / "vocos-16khz-univ.onnx")
    output = tmp_path / "other-directory" / "r1.yaml"
    script = Path(__file__).resolve().parents[1] / "scripts/configure-voice-r1.py"
    environment = {k: v for k, v in os.environ.items() if not k.startswith("SBD_")}
    command = [sys.executable, str(script), "--base-config", str(source),
               "--output", str(output), "--assets", str(assets)]
    completed = subprocess.run(command, capture_output=True, env=environment, timeout=10)
    assert completed.returncode == 0, completed.stderr
    after = load_config(local_path=output, environ={})
    assert source.read_bytes() == original_bytes
    assert after.action.tts.voice_profile == "r1"
    assert after.action.tts.artifact_lock_path is None
    assert after.action.tts.runtime_python == before.action.tts.runtime_python
    from dataclasses import replace
    assert replace(after, action=replace(after.action, tts=before.action.tts)) == before
    assert output.stat().st_mode & 0o777 == 0o600
    saved = output.read_bytes()
    repeated = subprocess.run(command, capture_output=True, env=environment, timeout=10)
    assert repeated.returncode != 0
    assert output.read_bytes() == saved
    assert source.read_bytes() == original_bytes
