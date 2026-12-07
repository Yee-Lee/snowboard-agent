"""M4A-TTS-001 — fixed Matcha generation profile and PCM handoff."""

from __future__ import annotations

import asyncio
import hashlib
import os
import struct
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

from sbd.action.speak.matcha.adapter import MatchaTTSAdapter
from sbd.action.speak.matcha import worker as matcha_worker
from sbd.action.speak.matcha.worker import float_samples_to_s16le
from sbd.adaptor.audio_lock import AudioArtifactLock
from sbd.core.audio.mock import MockAudioOutput
from sbd.core.config.models import TTSConfig
from sbd.core.event_bus import EventBus
from sbd.core.events import ActionCompleted
from sbd.action.speak import Speak
from tests.fakes.m4a import ScriptedChild
import pytest
from sbd.adaptor.framed_child import AudioProtocolError, MAX_PCM_BYTES
from sbd.core.faults import ComponentSystemFault


LOCK = AudioArtifactLock.load(Path(__file__).parent.parent / "requirements/m4a/audio-artifacts.json")
CONFIG = TTSConfig(driver="sherpa_matcha")


def _header(payload: bytes, request_id: int = 1):
    return {
        "protocol": 1, "event": "PCM", "request_id": request_id,
        "sample_rate_hz": 16000, "channels": 1, "sample_format": "S16_LE",
        "sample_count": len(payload) // 2, "payload_bytes": len(payload),
        "pcm_sha256": hashlib.sha256(payload).hexdigest(),
    }


def test_m4a_tts_001_conversion_oracle_is_clamped_rounded_little_endian_once() -> None:
    payload = float_samples_to_s16le([-2, -1, -0.5, 0, 0.5, 1, 2])
    assert struct.unpack("<7h", payload) == (-32768, -32768, -16384, 0, 16384, 32767, 32767)


def test_m4a_tts_001_actual_worker_invocation_uses_sid_speed_and_one_conversion(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[str, int, float]] = []

    class Engine:
        def generate(self, text: str, *, sid: int, speed: float):
            calls.append((text, sid, speed))
            return SimpleNamespace(sample_rate=16000, samples=[-0.5, 0.5])

    conversions = 0
    original = matcha_worker.float_samples_to_s16le

    def convert(samples):
        nonlocal conversions
        conversions += 1
        return original(samples)

    monkeypatch.setattr(matcha_worker, "float_samples_to_s16le", convert)
    payload, latency_ms = matcha_worker.synthesize(Engine(), "private")
    assert calls == [("private", 0, 1.0)]
    assert conversions == 1
    assert struct.unpack("<2h", payload) == (-16384, 16384)
    assert latency_ms >= 0


def test_m4a_tts_001_lazy_generator_pcm_chunks_and_speak_drain_completion() -> None:
    async def run() -> None:
        payload = bytes(index % 256 for index in range(650))
        child = ScriptedChild([_header(payload)], payload=payload)
        adapter = MatchaTTSAdapter(CONFIG, lock=LOCK, child_factory=lambda: child)
        await adapter.start()
        generator = adapter.synthesize("不記錄的測試文字")
        assert child.messages == []
        chunks = [chunk async for chunk in generator]
        assert [len(chunk) for chunk in chunks] == [640, 10]
        assert b"".join(chunks) == payload
        assert child.messages[0][0]["op"] == "GENERATE"
        assert child.messages[0][0]["voice_id"] == "matcha-zh-en-default-sid-0"

        second_child = ScriptedChild([_header(payload)], payload=payload)
        second = MatchaTTSAdapter(CONFIG, lock=LOCK, child_factory=lambda: second_child)
        await second.start()
        bus = EventBus()
        events: list[ActionCompleted] = []
        bus.subscribe(ActionCompleted, events.append)
        output = MockAudioOutput()
        speaker = Speak(tts=second, audio_output=output, bus=bus)
        await speaker.execute("session", 1, 1, {"text": "播放"})
        assert b"".join(output.frames_played) == payload
        assert [(event.kind, event.status) for event in events] == [("speak", "ok")]

    asyncio.run(run())


def test_m4a_tts_001_profile_is_fixed_cpu_two_threads_one_sentence() -> None:
    assert LOCK.profiles["tts"] == {
        "engine": "sherpa-onnx-1.13.5-matcha", "voice_id": "matcha-zh-en-default-sid-0",
        "sid": 0, "speed": 1.0, "provider": "cpu", "threads": 2, "max_sentences": 1,
        "sample_rate_hz": 16000, "channels": 1, "sample_format": "S16_LE",
    }


def test_m4a_tts_001_product_entry_sets_native_thread_policy_before_imports() -> None:
    environment = os.environ.copy()
    environment["OPENBLAS_NUM_THREADS"] = "8"
    source_root = str(Path(__file__).resolve().parents[1] / "src")
    environment["PYTHONPATH"] = source_root + os.pathsep + environment.get("PYTHONPATH", "")
    completed = subprocess.run(
        [
            sys.executable,
            "-c",
            "import os; import sbd.main; print(os.environ['OPENBLAS_NUM_THREADS'])",
        ],
        env=environment,
        text=True,
        capture_output=True,
        check=False,
        timeout=10,
    )
    assert completed.returncode == 0, completed.stderr
    assert completed.stdout.strip() == "1"


@pytest.mark.parametrize("voice_profile", ["baseline", "r1"])
def test_m4a_tts_001_actual_worker_builds_fixed_cpu_profile(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    voice_profile: str,
) -> None:
    captured = {}

    class MatchaConfig:
        def __init__(self, **kwargs):
            captured["matcha"] = kwargs

    class ModelConfig:
        def __init__(self, **kwargs):
            captured["model"] = kwargs

    class Config:
        def __init__(self, **kwargs):
            captured["tts"] = kwargs

        def validate(self):
            return True

    class Engine:
        def __init__(self, config):
            captured["engine_config"] = config

    fake = SimpleNamespace(
        OfflineTtsMatchaModelConfig=MatchaConfig,
        OfflineTtsModelConfig=ModelConfig,
        OfflineTtsConfig=Config,
        OfflineTts=Engine,
    )
    monkeypatch.setattr(matcha_worker, "require_runtime_identity", lambda: None)
    monkeypatch.setitem(sys.modules, "sherpa_onnx", fake)
    matcha_worker.load_tts(tmp_path / "model", tmp_path / "vocoder.onnx", voice_profile=voice_profile)
    assert captured["model"]["provider"] == "cpu"
    assert captured["model"]["num_threads"] == 2
    assert captured["tts"]["max_num_sentences"] == 1
    if voice_profile == "r1":
        assert captured["tts"]["silence_scale"] == 0.2
    assert captured["matcha"] == {
        "acoustic_model": str(tmp_path / "model" / (
            "model-steps-6.onnx" if voice_profile == "r1" else "model-steps-3.onnx"
        )),
        "vocoder": str(tmp_path / "vocoder.onnx"),
        "lexicon": str(tmp_path / "model" / "lexicon.txt"),
        "tokens": str(tmp_path / "model" / "tokens.txt"),
        "data_dir": str(tmp_path / "model" / "espeak-ng-data"),
        **({"noise_scale": 0.0, "length_scale": 1.0} if voice_profile == "r1" else {}),
    }


@pytest.mark.parametrize(
    "mutate",
    [
        lambda header: header.__setitem__("sample_rate_hz", 22050),
        lambda header: header.__setitem__("payload_bytes", 0),
        lambda header: header.__setitem__("payload_bytes", 3),
        lambda header: header.__setitem__("payload_bytes", MAX_PCM_BYTES + 2),
        lambda header: header.__setitem__("sample_count", 2),
        lambda header: header.__setitem__("pcm_sha256", "Z" * 64),
        lambda header: header.__setitem__("extra", True),
    ],
)
def test_m4a_tts_001_rejects_malformed_pcm_header_before_yield(mutate) -> None:
    async def run() -> None:
        payload = b"\x00\x00"
        header = _header(payload)
        mutate(header)
        child = ScriptedChild([header], payload=payload)
        adapter = MatchaTTSAdapter(CONFIG, lock=LOCK, child_factory=lambda: child)
        await adapter.start()
        with pytest.raises(ComponentSystemFault) as raised:
            [chunk async for chunk in adapter.synthesize("private")]
        assert raised.value.code == "TTS_PROTOCOL_FAILED"
        assert child.force_count == 1

    asyncio.run(run())


@pytest.mark.parametrize(("samples", "expected"), [
    ([0.0, 0.0], [0, 0]),
    ([-0.1, 0.0, 0.15], [-7954, 0, 11931]),
    ([-0.8, 0.0, 0.5], [-31129, 0, 19455]),
])
def test_vr1_a_002_actual_synthesis_has_one_sentence_gain_and_peak_headroom(samples, expected, monkeypatch):
    calls = []
    eq_inputs = []

    def observe_gain(pcm):
        eq_inputs.append(pcm)
        return pcm

    monkeypatch.setattr(matcha_worker, "r1_clarity_pcm", observe_gain)

    class Engine:
        def generate(self, text, *, sid, speed):
            calls.append((sid, speed))
            return SimpleNamespace(sample_rate=16000, samples=samples)

    payload, _ = matcha_worker.synthesize(Engine(), "private", voice_profile="r1")
    actual = struct.unpack(f"<{len(samples)}h", payload)
    assert calls == [(0, 1.0)]
    assert eq_inputs == [payload]
    assert all(abs(value - reference) <= 1 for value, reference in zip(actual, expected))
    assert max(abs(value) for value in actual) <= 31130


def test_vr1_a_002_nonfinite_samples_cannot_become_playable_pcm():
    class Engine:
        def generate(self, *args, **kwargs):
            return SimpleNamespace(sample_rate=16000, samples=[0.1, float("nan")])

    with pytest.raises(RuntimeError, match="INVALID_PCM"):
        matcha_worker.synthesize(Engine(), "private", voice_profile="r1")


def test_vr1_a_002_clarity_is_applied_in_worker_without_changing_rms_or_format():
    import math
    count = 16000
    samples = [sum(0.02 * math.sin(2 * math.pi * frequency * i / 16000)
                   for frequency in (20, 400, 2500)) for i in range(count)]

    class Engine:
        def generate(self, *args, **kwargs):
            return SimpleNamespace(sample_rate=16000, samples=samples)

    pcm, _ = matcha_worker.synthesize(Engine(), "private", voice_profile="r1")
    output = [v / 32768 for v in struct.unpack(f"<{count}h", pcm)]

    def level(values, frequency):
        # Ignore filter startup; compare spectral projections, not DSP coefficients.
        return abs(sum(value * complex(math.cos(2 * math.pi * frequency * i / 16000),
                                       math.sin(2 * math.pi * frequency * i / 16000))
                       for i, value in enumerate(values) if i >= 1024))

    assert level(output, 2500) / level(output, 400) > 1.4
    assert level(output, 20) / level(output, 2500) < 0.1
    expected_rms = math.sqrt(sum(v * v for v in samples) / count) * 10 ** (7.7033 / 20)
    actual_rms = math.sqrt(sum(v * v for v in output) / count)
    assert actual_rms == pytest.approx(expected_rms, rel=0.005)
    assert max(abs(v) for v in output) <= 0.95 + 1 / 32768
    assert matcha_worker.r1_clarity_pcm(bytes(640)) == bytes(640)
    loud = struct.pack("<5h", 31129, -31129, 31129, -31129, 31129)
    limited = struct.unpack("<5h", matcha_worker.r1_clarity_pcm(loud))
    assert max(abs(value) for value in limited) <= 31130
