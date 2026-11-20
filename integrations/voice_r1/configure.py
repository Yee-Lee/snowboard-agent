#!/usr/bin/env python3
"""Create a private R1 config from an existing Core config; preserve other settings."""
from __future__ import annotations
import argparse
import dataclasses
import os
from pathlib import Path
import sys


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--core-root', type=Path, required=True)
    parser.add_argument('--base-config', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--runtime-python', type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.core_root.resolve()/'src'))
    import yaml
    from sbd.core.config import load_config
    source = args.base_config.resolve(); output = args.output.resolve()
    if output == source or output.exists():
        raise ValueError('Use a new output path; the original config is retained for rollback')
    original = load_config(local_path=source)
    raw = yaml.safe_load(source.read_text()) or {}

    def preserve_paths(value, resolved):
        if isinstance(resolved, Path):
            return str(resolved)
        if isinstance(value, dict) and dataclasses.is_dataclass(resolved):
            return {k:preserve_paths(v,getattr(resolved,k)) for k,v in value.items()}
        return value

    raw = preserve_paths(raw,original)
    assets = args.assets.resolve()
    runtime = args.runtime_python or original.action.tts.runtime_python
    if runtime is None:
        raise ValueError('Provide the existing sherpa-onnx 1.13.5 runtime with --runtime-python')
    model = assets/'model'
    for name in ('model-steps-6.onnx','lexicon.txt','tokens.txt','phone-zh.fst','date-zh.fst','number-zh.fst'):
        if not (model/name).is_file():
            raise ValueError(f'R1 asset missing: {name}')
    if not (model/'espeak-ng-data').is_dir() or not (assets/'vocos-16khz-univ.onnx').is_file():
        raise ValueError('R1 espeak or vocoder assets are missing')
    tts = raw.setdefault('action',{}).setdefault('tts',{})
    tts.update(driver='sherpa_matcha',voice_profile='r1',
        engine_name='sherpa-onnx-1.13.5-matcha',voice_id='matcha-r1-sid-0',
        model_path=str(model),vocoder_path=str(assets/'vocos-16khz-univ.onnx'),
        runtime_python=str(runtime.absolute()),artifact_lock_path=None,
        native_sample_rate=16000,native_channels=1,native_sample_format='s16_le')
    output.parent.mkdir(parents=True,exist_ok=True)
    with os.fdopen(os.open(output,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),'w') as f:
        yaml.safe_dump(raw,f,allow_unicode=True,sort_keys=False)
    try:
        load_config(local_path=output)
    except BaseException:
        output.unlink()
        raise
    print(f'R1 config ready: {output}')


if __name__ == '__main__':
    main()
