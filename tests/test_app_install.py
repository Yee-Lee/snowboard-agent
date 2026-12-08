"""Offline install deployment paths and safety; real runtime proof is on Pi."""
from pathlib import Path
import shutil
import subprocess

import pytest
import yaml

from scripts.install_app import install


@pytest.fixture
def inputs(tmp_path, monkeypatch):
    source = tmp_path / "source"
    for name in ("src", "requirements", "scripts"):
        (source / name).mkdir(parents=True)
    (source / "src/example.py").write_text("value = 1")
    shutil.copy2(Path(__file__).resolve().parents[1] / "scripts/run-app.sh",
                 source / "scripts/run-app.sh")
    for name in ("alpha_product.py", "alpha_oracle.py", "acoustic_supervisor.py",
                 "m5tool_manual.py", "m5mqtt_peer.py", "m5mqtt_read_probe.py",
                 "m6_manual.py",
                 "run-alpha-pv.py", "run-acoustic-asr.py", "run-manual-debug.py"):
        (source / "scripts" / name).write_text("# packaged experiment instrumentation\n")
    for name in ("controller", "llm-runtime", "vision-runtime"):
        runtime = tmp_path / name
        (runtime / "bin").mkdir(parents=True)
        (runtime / "bin/python").write_text("python")
        (runtime / "pyvenv.cfg").write_text("runtime")
        (runtime / "__editable__old.pth").write_text("old development path")
    assets = tmp_path / "assets"
    assets.mkdir()
    for name in ("model", "profile", "lock", "display"):
        (assets / name).write_text(name)
    raw = {"cognition": {"llm": {"driver": "litert_lm",
               "runtime_python": str(tmp_path / "llm-runtime/bin/python"),
               "model_path": str(assets / "model"), "product_profile_path": str(assets / "profile"),
               "artifact_lock_path": str(assets / "lock")}},
           "perception": {"listen": {"adapter": {"driver": "whispercpp",
               "artifact_lock_path": str(assets / "lock")}}},
           "action": {"tts": {"driver": "sherpa_matcha", "artifact_lock_path": str(assets / "lock")}},
           "core": {"display": {"driver": "ssd1351", "native_library_path": str(assets / "display")}}}
    config = tmp_path / "config.yaml"
    config.write_text(yaml.safe_dump(raw))
    return source, config, tmp_path / "controller/bin/python", tmp_path / "installed"


def test_install_copies_runtime_assets_and_removes_development_references(inputs):
    source, config, python, prefix = inputs
    original = config.read_bytes()
    install(*inputs)
    raw = yaml.safe_load((prefix / "config.local.yaml").read_text())
    assert raw["cognition"]["llm"]["runtime_python"] == str(prefix / "runtimes/llm/bin/python")
    assert raw["cognition"]["llm"]["model_path"] == str(prefix / "artifacts/llm/model")
    assert Path(raw["cognition"]["llm"]["artifact_lock_path"]).parents[2] == prefix
    assert Path(raw["perception"]["listen"]["adapter"]["artifact_lock_path"]).parent == prefix / "requirements/m4a"
    assert Path(raw["action"]["tts"]["artifact_lock_path"]).parent == prefix / "requirements/m4a"
    assert raw["core"]["display"]["native_library_path"] == str(prefix / "native/libdisplay.so")
    assert raw["log"]["file"] == str(prefix / "logs/application.log")
    assert str(source.parent / "assets") not in (prefix / "config.local.yaml").read_text()
    assert (prefix / ".venv/bin/python").read_text() == "python"
    assert not list(prefix.rglob("__editable__*"))
    assert config.read_bytes() == original
    for name in ("acoustic_supervisor.py", "m5tool_manual.py", "m5mqtt_peer.py",
                 "m5mqtt_read_probe.py", "m6_manual.py", "run-alpha-pv.py",
                 "run-acoustic-asr.py", "run-manual-debug.py"):
        assert (prefix / "scripts" / name).read_bytes() == (source / "scripts" / name).read_bytes()
    assert (prefix / "run.sh").stat().st_mode & 0o111
    assert (prefix / "config.local.yaml").stat().st_mode & 0o777 == 0o600
    help_result = subprocess.run([str(prefix / "run.sh"), "--help"], cwd=config.parent,
                                 check=True, capture_output=True, text=True, timeout=5)
    assert str(prefix / "run.sh") in help_result.stdout
    assert raw["log"]["file"] in help_result.stdout


def test_existing_install_is_not_overwritten(inputs):
    *_, prefix = inputs
    prefix.mkdir()
    (prefix / "user-config").write_text("keep")
    with pytest.raises(ValueError, match="DESTINATION_EXISTS"):
        install(*inputs)
    assert (prefix / "user-config").read_text() == "keep"


def test_fixed_entry_selects_release_without_overwriting_original_source(inputs):
    *_, prefix = inputs
    install(*inputs)
    release = prefix / "releases/fix"
    (release / "scripts").mkdir(parents=True)
    launcher = release / "scripts/run-app.sh"
    launcher.write_text('#!/bin/sh\n[ "$1" = "--help" ] && exit 23\nexit 1\n')
    launcher.chmod(0o755)
    (prefix / "current").symlink_to(release)
    result = subprocess.run([str(prefix / "run.sh"), "--help"], timeout=5)
    assert result.returncode == 23
    assert (prefix / "src/example.py").read_text() == "value = 1"


def test_symlink_destination_is_rejected(inputs):
    *_, prefix = inputs
    prefix.symlink_to(prefix.parent / "absent")
    with pytest.raises(ValueError, match="DESTINATION_EXISTS"):
        install(*inputs)


def test_missing_input_does_not_create_partial_install(inputs):
    source, config, python, prefix = inputs
    raw = yaml.safe_load(config.read_text())
    Path(raw["cognition"]["llm"]["model_path"]).unlink()
    with pytest.raises(ValueError, match="INPUT_MISSING"):
        install(*inputs)
    assert not prefix.exists()


def test_temporary_audio_dependencies_are_rejected(inputs):
    source, config, python, prefix = inputs
    raw = yaml.safe_load(config.read_text())
    raw["action"]["tts"]["runtime_python"] = str(python)
    config.write_text(yaml.safe_dump(raw))
    with pytest.raises(ValueError, match="INSTALLED_AUDIO_PRODUCT_REQUIRED"):
        install(*inputs)
    assert not prefix.exists()


def test_mqtt_install_rejects_controller_without_paho_before_copy(inputs):
    source, config, python, prefix = inputs
    raw = yaml.safe_load(config.read_text())
    raw["cognition"]["llm"]["profile_id"] = "core-m5-tool-001"
    raw["adaptors"] = {"mqtt": {"policy": {"enabled": True}}}
    config.write_text(yaml.safe_dump(raw))
    with pytest.raises(ValueError, match="MQTT_RUNTIME_DEPENDENCY_MISSING"):
        install(*inputs)
    assert not prefix.exists()


def test_m6_install_copies_and_rewrites_isolated_vision_runtime(inputs):
    source, config, python, prefix = inputs
    raw = yaml.safe_load(config.read_text())
    model = config.parent / "assets/yolo26s.pt"
    model.write_bytes(b"vision")
    raw["cognition"]["llm"]["profile_id"] = "core-m5-tool-001"
    raw["perception"]["look"] = {"adapter": {
        "driver": "yolo26s",
        "runtime_python": str(config.parent / "vision-runtime/bin/python"),
        "model_path": str(model),
    }}
    config.write_text(yaml.safe_dump(raw))
    install(*inputs)
    installed = yaml.safe_load((prefix / "config.local.yaml").read_text())
    vision = installed["perception"]["look"]["adapter"]
    assert vision["runtime_python"] == str(prefix / "runtimes/vision/bin/python")
    assert vision["model_path"] == str(prefix / "artifacts/vision/yolo26s.pt")
    assert (prefix / "runtimes/vision/pyvenv.cfg").is_file()
    assert (prefix / "artifacts/vision/yolo26s.pt").read_bytes() == b"vision"
