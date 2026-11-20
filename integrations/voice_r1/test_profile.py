"""Focused R1 risks; run against a Core tree with core-r1.patch applied."""
import struct
from pathlib import Path
from types import SimpleNamespace
import sys
import pytest
from sbd.action.speak.matcha import worker
from sbd.action.speak import make_tts_adapter
from sbd.adaptor.audio_lock import AudioArtifactLock
from sbd.core.config.models import TTSConfig


def test_r1_loads_actual_six_step_path_with_zero_noise(monkeypatch,tmp_path):
    captured={}
    class Config:
        def __init__(self,**kwargs):self.__dict__.update(kwargs)
        def validate(self):return True
    def engine(config):
        captured['config']=config
        return object()
    monkeypatch.setattr(worker,'require_runtime_identity',lambda:None)
    monkeypatch.setitem(sys.modules,'sherpa_onnx',SimpleNamespace(
        OfflineTtsMatchaModelConfig=Config,OfflineTtsModelConfig=Config,
        OfflineTtsConfig=Config,OfflineTts=engine))
    worker.load_tts(tmp_path,tmp_path/'vocos.onnx',voice_profile='r1')
    config=captured['config']
    assert Path(config.model.matcha.acoustic_model).name=='model-steps-6.onnx'
    assert config.model.matcha.noise_scale==0 and config.model.matcha.length_scale==1
    assert config.model.num_threads==2 and config.model.provider=='cpu'


@pytest.mark.parametrize('values',[[.1,-.1],[.9,-.9]])
def test_r1_gain_preserves_signal_and_leaves_peak_headroom(values):
    class Engine:
        def generate(self,text,*,sid,speed):
            assert sid==0 and speed==1
            return SimpleNamespace(sample_rate=16000,samples=values)
    pcm,_=worker.synthesize(Engine(),'測試',voice_profile='r1')
    actual=struct.unpack('<2h',pcm)
    gain=min(10**(7.703298130339608/20),.95/max(abs(v) for v in values))
    assert actual==tuple(round(v*gain*32767) for v in values)
    assert max(abs(v) for v in actual)<32767


def test_r1_missing_asset_is_not_silently_replaced_by_baseline(monkeypatch,tmp_path):
    def forbidden(*args,**kwargs):
        raise AssertionError('R1 must not use the old model lock or fallback')
    monkeypatch.setattr(AudioArtifactLock,'load',forbidden)
    cfg=TTSConfig(driver='sherpa_matcha',voice_profile='r1',model_path=tmp_path,
        vocoder_path=tmp_path/'vocos.onnx',runtime_python=Path(sys.executable))
    with pytest.raises(ValueError,match='R1 asset missing'):
        make_tts_adapter(cfg)
