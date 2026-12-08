#!/usr/bin/env python3
"""Isolated persistent sherpa/Matcha Audio Protocol v1 child."""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import importlib.metadata
import json
import math
import os
import select
import struct
import sys
import time
from collections.abc import Iterable
from pathlib import Path
from typing import Any


# sherpa-onnx embeds ONNX Runtime.  Disable its 1DS uploader before any direct
# or indirect native-engine initialization, including diagnostic invocation.
os.environ["ORT_DISABLE_TELEMETRY"] = "1"


MAX_CONTROL_BYTES = 16 * 1024
MAX_PCM_BYTES = 64 * 1024 * 1024
VOICE_ID = "matcha-zh-en-default-sid-0"
TTS_RUNTIME_DISTRIBUTIONS = {
    "sherpa-onnx": "1.13.5",
    "sherpa-onnx-core": "1.13.5",
    "numpy": "2.5.2",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def require_runtime_identity() -> None:
    try:
        actual = {
            name: importlib.metadata.version(name)
            for name in TTS_RUNTIME_DISTRIBUTIONS
        }
    except importlib.metadata.PackageNotFoundError as error:
        raise RuntimeError("TTS_RUNTIME_IDENTITY") from error
    if actual != TTS_RUNTIME_DISTRIBUTIONS:
        raise RuntimeError("TTS_RUNTIME_IDENTITY")


def float_samples_to_s16le(samples: Iterable[float]) -> bytes:
    values = []
    for sample in samples:
        value = float(sample)
        if value <= -1.0:
            values.append(-32768)
        elif value >= 1.0:
            values.append(32767)
        else:
            values.append(round(value * 32767))
    return struct.pack(f"<{len(values)}h", *values)


def emit(value: dict[str, Any], payload: bytes | None = None) -> None:
    encoded = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n"
    if len(encoded) > MAX_CONTROL_BYTES:
        raise RuntimeError("CONTROL_BOUND")
    sys.stdout.buffer.write(encoded)
    if payload is not None:
        sys.stdout.buffer.write(payload)
    sys.stdout.buffer.flush()


def _exit_after_shutdown_ack() -> None:
    """Exit the isolated child without re-entering native module teardown."""
    os._exit(0)


def read_control() -> dict[str, Any] | None:
    # Keep select() and reads on the same unbuffered fd model.  A buffered
    # readline may otherwise hide a coalesced CANCEL/GENERATE from select().
    stream = getattr(sys.stdin.buffer, "raw", sys.stdin.buffer)
    raw = stream.readline(MAX_CONTROL_BYTES + 1)
    if raw == b"":
        return None
    if len(raw) > MAX_CONTROL_BYTES or not raw.endswith(b"\n"):
        raise RuntimeError("CONTROL_BOUND")
    try:
        value = json.loads(raw[:-1].decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise RuntimeError("CONTROL_JSON") from error
    if not isinstance(value, dict) or value.get("protocol") != 1:
        raise RuntimeError("CONTROL_SCHEMA")
    return value


def load_tts(model_dir: Path, vocoder: Path, *, voice_profile: str = "baseline"):
    require_runtime_identity()
    import sherpa_onnx

    rule_fsts = ",".join(str(model_dir / name) for name in ("phone-zh.fst", "date-zh.fst", "number-zh.fst"))
    config = sherpa_onnx.OfflineTtsConfig(
        model=sherpa_onnx.OfflineTtsModelConfig(
            matcha=sherpa_onnx.OfflineTtsMatchaModelConfig(
                acoustic_model=str(model_dir / ("model-steps-6.onnx" if voice_profile == "r1" else "model-steps-3.onnx")),
                vocoder=str(vocoder),
                lexicon=str(model_dir / "lexicon.txt"),
                tokens=str(model_dir / "tokens.txt"),
                data_dir=str(model_dir / "espeak-ng-data"),
                **({"noise_scale": 0.0, "length_scale": 1.0} if voice_profile == "r1" else {}),
            ),
            provider="cpu",
            num_threads=2,
        ),
        rule_fsts=rule_fsts,
        max_num_sentences=1,
        **({"silence_scale": 0.2} if voice_profile == "r1" else {}),
    )
    if not config.validate():
        raise RuntimeError("MATCHA_CONFIG")
    return sherpa_onnx.OfflineTts(config)


def _biquad(samples: list[float], b: tuple[float, float, float],
            a: tuple[float, float, float]) -> list[float]:
    """One fresh filter per synthesized fragment; no cross-turn DSP state."""
    b0, b1, b2 = (value / a[0] for value in b)
    a1, a2 = a[1] / a[0], a[2] / a[0]
    z1 = z2 = 0.0
    result = []
    for sample in samples:
        value = b0 * sample + z1
        z1 = b1 * sample - a1 * value + z2
        z2 = b2 * sample - a2 * value
        result.append(value)
    return result


def r1_clarity_pcm(pcm: bytes) -> bytes:
    """USER-selected B EQ; playback volume is applied separately by AudioOutput."""
    samples = [value / 32768 for value in struct.unpack(f"<{len(pcm) // 2}h", pcm)]
    energy = sum(value * value for value in samples)
    if not energy:
        return pcm
    omega = 2 * math.pi * 90 / 16000
    cosine = math.cos(omega)
    alpha = math.sin(omega) / (2 * 0.7071)
    filtered = _biquad(samples, ((1 + cosine) / 2, -(1 + cosine), (1 + cosine) / 2),
                       (1 + alpha, -2 * cosine, 1 - alpha))
    for frequency, gain_db in ((400, -2.5), (2500, 2.0)):
        amplitude = 10 ** (gain_db / 40)
        omega = 2 * math.pi * frequency / 16000
        alpha = math.sin(omega) / (2 * 0.8)
        cosine = math.cos(omega)
        filtered = _biquad(filtered,
            (1 + alpha * amplitude, -2 * cosine, 1 - alpha * amplitude),
            (1 + alpha / amplitude, -2 * cosine, 1 - alpha / amplitude))
    filtered_energy = sum(value * value for value in filtered)
    if filtered_energy <= 1e-24:
        return bytes(len(pcm))
    gain = min(math.sqrt(energy / filtered_energy),
               0.95 / max(abs(value) for value in filtered))
    return struct.pack(f"<{len(filtered)}h", *(round(value * gain * 32768) for value in filtered))


def synthesize(engine, text: str, *, voice_profile: str = "baseline") -> tuple[bytes, float]:
    started = time.monotonic()
    audio = engine.generate(text, sid=0, speed=1.0)
    latency_ms = (time.monotonic() - started) * 1000
    if audio.sample_rate != 16000 or not len(audio.samples):
        raise RuntimeError("INVALID_PCM")
    samples = audio.samples
    if voice_profile == "r1":
        samples = [float(value) for value in samples]
        if not all(math.isfinite(value) for value in samples):
            raise RuntimeError("INVALID_PCM")
        peak = max(abs(value) for value in samples)
        gain = 10 ** (7.7033 / 20)
        if peak:
            gain = min(gain, 0.95 / peak)
        samples = (value * gain for value in samples)
    pcm = float_samples_to_s16le(samples)
    if voice_profile == "r1":
        pcm = r1_clarity_pcm(pcm)
    if not pcm or len(pcm) > MAX_PCM_BYTES or len(pcm) % 2:
        raise RuntimeError("INVALID_PCM")
    return pcm, latency_ms


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--vocoder", type=Path, required=True)
    parser.add_argument("--runtime-lock", type=Path)
    parser.add_argument("--profile-sha256")
    parser.add_argument("--voice-profile", choices=("baseline", "r1"), default="baseline")
    parser.add_argument("--work-dir", type=Path, required=True)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if os.getpid() != os.getpgrp() or args.work_dir.resolve() != Path.cwd().resolve():
        raise RuntimeError("PROCESS_OWNERSHIP")
    acoustic_name = "model-steps-6.onnx" if args.voice_profile == "r1" else "model-steps-3.onnx"
    for name in (acoustic_name, "lexicon.txt", "tokens.txt", "espeak-ng-data"):
        if not (args.model_dir / name).exists():
            raise RuntimeError("MODEL_CLOSURE")
    if args.voice_profile == "baseline" and (args.runtime_lock is None or args.profile_sha256 is None):
        raise RuntimeError("BASELINE_RUNTIME_PROFILE_REQUIRED")
    engine = load_tts(args.model_dir, args.vocoder, voice_profile=args.voice_profile)
    if args.voice_profile == "r1":
        # Real runtime load and PCM format are checked; no content digests at R1 startup.
        emit({"protocol": 1, "event": "READY", "pid": os.getpid(), "pgid": os.getpgrp()})
    else:
        emit({
            "protocol": 1, "event": "READY", "pid": os.getpid(), "pgid": os.getpgrp(),
            "runtime_lock_sha256": sha256_file(args.runtime_lock),
            "acoustic_model_sha256": sha256_file(args.model_dir / "model-steps-3.onnx"),
            "vocoder_sha256": sha256_file(args.vocoder), "profile_sha256": args.profile_sha256,
        })
    voice_id = "matcha-r1-sid-0" if args.voice_profile == "r1" else VOICE_ID
    executor = concurrent.futures.ThreadPoolExecutor(max_workers=1, thread_name_prefix="matcha")
    future: concurrent.futures.Future[tuple[bytes, float]] | None = None
    active_id: int | None = None
    cancelled = False
    last_id = 0
    try:
        while True:
            if future is not None and future.done():
                request_id = active_id
                assert request_id is not None
                try:
                    pcm, _latency_ms = future.result()
                    if cancelled:
                        emit({"protocol": 1, "event": "CANCELLED", "request_id": request_id})
                    else:
                        emit({
                            "protocol": 1, "event": "PCM", "request_id": request_id,
                            "sample_rate_hz": 16000, "channels": 1, "sample_format": "S16_LE",
                            "sample_count": len(pcm) // 2, "payload_bytes": len(pcm),
                            "pcm_sha256": hashlib.sha256(pcm).hexdigest(),
                        }, pcm)
                except BaseException:
                    emit({"protocol": 1, "event": "ERROR", "request_id": request_id, "code": "GENERATION_REJECTED"})
                future = None
                active_id = None
                cancelled = False
                continue
            readable, _, _ = select.select([sys.stdin.buffer], [], [], 0.05 if future is not None else None)
            if not readable:
                continue
            command = read_control()
            if command is None:
                return 3
            op = command.get("op")
            if op == "SHUTDOWN":
                if set(command) != {"protocol", "op"} or future is not None:
                    return 3
                emit({"protocol": 1, "event": "SHUTDOWN_ACK"})
                _exit_after_shutdown_ack()
                return 0
            if op == "GENERATE":
                if set(command) != {"protocol", "op", "request_id", "text", "voice_id"}:
                    return 3
                request_id = command["request_id"]
                if type(request_id) is not int or request_id <= last_id:
                    return 3
                if future is not None:
                    last_id = request_id
                    emit({"protocol": 1, "event": "BUSY", "request_id": request_id})
                    continue
                text = command["text"]
                if type(text) is not str or not text or "\x00" in text or command["voice_id"] != voice_id:
                    emit({"protocol": 1, "event": "ERROR", "request_id": request_id, "code": "INVALID_TEXT"})
                    last_id = request_id
                    continue
                last_id = request_id
                active_id = request_id
                future = executor.submit(synthesize, engine, text, voice_profile=args.voice_profile)
                continue
            if op == "CANCEL":
                if set(command) != {"protocol", "op", "request_id"} or future is None or command["request_id"] != active_id:
                    return 3
                cancelled = True
                emit({"protocol": 1, "event": "CANCEL_DEFERRED", "request_id": active_id})
                continue
            return 3
    finally:
        executor.shutdown(wait=False, cancel_futures=True)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except BaseException as error:
        print(json.dumps({"stage": "worker", "code": type(error).__name__}, separators=(",", ":")), file=sys.stderr)
        raise
