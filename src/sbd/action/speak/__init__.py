from .speaker import Speak
from .streaming import StreamingSpeakControl, StreamingSpeakError, StreamingSpeakProof
from sbd.core.config.models import TTSConfig

from .tts import MockTTSAdapter, NullTTSAdapter, TTSAdapter


def make_tts_adapter(cfg: TTSConfig) -> TTSAdapter:
    if cfg.driver == "mock":
        return MockTTSAdapter()
    if cfg.driver == "null":
        return NullTTSAdapter()
    if cfg.driver == "sherpa_matcha":
        if cfg.voice_profile == "r1":
            from .matcha.adapter import MatchaTTSAdapter
            from sbd.core.config.validate import ConfigValueError

            assert cfg.model_path and cfg.vocoder_path and cfg.runtime_python
            for name in (
                "model-steps-6.onnx", "lexicon.txt", "tokens.txt",
                "phone-zh.fst", "date-zh.fst", "number-zh.fst",
            ):
                if not (cfg.model_path / name).is_file():
                    raise ConfigValueError(f"action.tts.model_path: R1_ASSET_MISSING ({name})")
            if not (cfg.model_path / "espeak-ng-data").is_dir():
                raise ConfigValueError("action.tts.model_path: R1_ESPEAK_MISSING")
            return MatchaTTSAdapter(cfg, lock=None)
        from sbd.adaptor.audio_lock import AudioArtifactLock

        assert cfg.artifact_lock_path is not None
        lock = AudioArtifactLock.load(cfg.artifact_lock_path)
        lock.verify_tts_config(cfg)
        from .matcha.adapter import MatchaTTSAdapter

        return MatchaTTSAdapter(cfg, lock=lock)
    raise ValueError(
        f"TTS driver '{cfg.driver}' is unsupported"
    )


__all__ = [
    "MockTTSAdapter", "NullTTSAdapter", "Speak", "StreamingSpeakControl",
    "StreamingSpeakError", "StreamingSpeakProof", "TTSAdapter", "make_tts_adapter",
]
