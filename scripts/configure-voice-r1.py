#!/usr/bin/env python3
"""Save an optional R1 voice configuration without changing the original config."""
from __future__ import annotations

import argparse
import dataclasses
import os
from pathlib import Path
import sys
from collections.abc import Mapping


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--runtime-python", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    import yaml
    from sbd.core.config import load_config
    from sbd.action.speak import make_tts_adapter

    source, output = args.base_config.resolve(), args.output.resolve()
    if not source.is_file():
        raise ValueError("BASE_CONFIG_MISSING")
    if output == source or output.exists():
        raise ValueError("OUTPUT_MUST_BE_NEW: retain the original config for rollback")
    original = load_config(local_path=source)
    raw = yaml.safe_load(source.read_text()) or {}

    def preserve_paths(value, resolved):
        if isinstance(resolved, Path):
            return str(resolved)
        if isinstance(value, dict) and dataclasses.is_dataclass(resolved):
            return {key: preserve_paths(item, getattr(resolved, key)) for key, item in value.items()}
        if isinstance(value, dict) and isinstance(resolved, Mapping):
            return {key: preserve_paths(item, resolved[key]) for key, item in value.items()}
        return value

    raw = preserve_paths(raw, original)
    assets = args.assets.resolve()
    runtime = args.runtime_python or original.action.tts.runtime_python
    if runtime is None:
        raise ValueError("TTS_RUNTIME_REQUIRED: supply --runtime-python")
    tts = raw.setdefault("action", {}).setdefault("tts", {})
    tts.update(
        driver="sherpa_matcha", voice_profile="r1",
        engine_name="sherpa-onnx-1.13.5-matcha", voice_id="matcha-r1-sid-0",
        model_path=str(assets / "model"), vocoder_path=str(assets / "vocos-16khz-univ.onnx"),
        # Keep bin/python's venv location; resolving its symlink loses the venv.
        runtime_python=str(runtime.absolute()), artifact_lock_path=None,
        native_sample_rate=16000, native_channels=1, native_sample_format="s16_le",
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    with os.fdopen(os.open(output, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as handle:
        yaml.safe_dump(raw, handle, allow_unicode=True, sort_keys=False)
    try:
        config = load_config(local_path=output)
        # Construction checks the asset closure without loading the native engine.
        make_tts_adapter(config.action.tts)
    except BaseException:
        output.unlink()
        raise
    print("R1_CONFIG_READY; restart with run.sh --config and the new output path")


if __name__ == "__main__":
    main()
