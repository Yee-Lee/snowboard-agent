#!/usr/bin/env python3
"""Explicit operator-run Pi integration probe; never part of application startup."""
from __future__ import annotations
import argparse
import asyncio
import json
import os
from pathlib import Path
import struct
import sys
import time
import wave

TEXTS = (
    ('short','已經送出了，目前還沒有收到回覆。'),
    ('long','因為大氣比較容易散射陽光中的藍光，所以天空看起來是藍色的。'),
    ('mixed','現在開始測試。Take your time，慢慢來，不用急。'),
    ('development','這條路現在有點滑，先慢慢走。'),
    ('development_long','我還在確認今天的風況，等有比較可靠的消息再告訴你。'),
)


def rss(pid):
    try:
        lines = Path(f'/proc/{pid}/status').read_text().splitlines()
        return {s.split(':')[0]:int(s.split()[1]) for s in lines if s.startswith(('VmRSS:','VmHWM:'))}
    except (FileNotFoundError,ProcessLookupError):
        return {}


def alive(pid):
    if not pid:
        return False
    try:
        os.kill(pid,0)
        return True
    except ProcessLookupError:
        return False


def save(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2))
    path.chmod(0o600)


async def standalone(config,out):
    from sbd.action.speak import make_tts_adapter
    from sbd.core.event_bus import EventBus
    tts = make_tts_adapter(config.action.tts)
    rows=[];pids=[];start=time.monotonic()
    try:
        await tts.start();startup=time.monotonic()-start
        pids.append(tts.backend_identity()['pid'])

        async def collect(text):
            began=time.monotonic();first=None;chunks=[]
            async for chunk in tts.synthesize(text):
                assert len(chunk)%2==0 and len(chunk)<=640
                if first is None:first=time.monotonic()-began
                chunks.append(chunk)
            data=b''.join(chunks)
            assert data and any(data) and first is not None
            return data,first,time.monotonic()-began

        for name,text in TEXTS+TEXTS[:1]:
            data,first,seconds=await collect(text)
            samples=struct.unpack(f'<{len(data)//2}h',data)
            peak=max(abs(v) for v in samples)/32768
            assert peak<1
            filename=f'{len(rows)+1:02d}-{name}.wav'
            with wave.open(str(out/filename),'wb') as f:
                f.setparams((1,2,16000,0,'NONE','not compressed'));f.writeframes(data)
            (out/filename).chmod(0o600)
            duration=len(samples)/16000
            rows.append({'case':name,'first_pcm_s':first,'generation_s':seconds,'audio_s':duration,
                'rtf':seconds/duration,'peak':peak,'wav':filename,'worker_memory_kib':rss(pids[-1])})
        before=pids[-1]
        task=asyncio.create_task(collect(TEXTS[1][1]*12))
        await asyncio.sleep(.15)
        assert not task.done(),'Interrupt probe did not encounter in-flight work'
        began=time.monotonic();await tts.force_abort()
        await asyncio.gather(task,return_exceptions=True)
        abort_seconds=time.monotonic()-began
        assert not alive(before)
        await tts.rebuild(EventBus(),config)
        pids.append(tts.backend_identity()['pid'])
        assert pids[-1]!=before
        await collect(TEXTS[0][1])
        await tts.stop()
        assert not any(alive(pid) for pid in pids)
        return {'mode':'standalone','status':'pass','profile':config.action.tts.voice_profile,
            'startup_s':startup,'rows':rows,'abort_s':abort_seconds,
            'interrupt_rebuild_and_reuse':True,'own_children_stopped':True,
            'note':'Core buffers each generated utterance before its first PCM; this is not streaming acoustic onset.',
            'human_listening':'not_evaluated'}
    finally:
        await tts.stop()


async def app(config_path,out):
    from sbd.main import run_app
    from sbd.core.m3_composition import M3Composition
    from sbd.core.resource_manager import ResourceSpec,StartPhase
    from sbd.core.events import ShutdownRequested
    report={'mode':'app','status':'running','human_listening':'not_evaluated',
        'scope':'Unmodified full M3 composition plus an operator probe invoking its actual Speak action; real configured ASR/LLM/TTS/audio. No microphone-driven conversation claim.'}
    pids=[];started=time.monotonic();samples=[];task=None

    def compose(rm,bus,config):
        nonlocal task
        M3Composition()(rm,bus,config)

        async def observe():
            try:
                while not rm._startup_complete:
                    await asyncio.sleep(.05)
                report['startup_s']=time.monotonic()-started
                backends={}
                for key in ('backend.perception.listen.asr','backend.cognition.reasoner.llm','backend.action.speak.tts'):
                    record=rm._records[key]
                    assert record.started and not record.using_null
                    backend=record.instance
                    identity=backend.backend_identity()
                    pid=identity.get('pid')
                    assert isinstance(pid,int) and pid>0
                    pids.append(pid);backends[key]={'pid':pid,'memory_kib':rss(pid)}
                report['backends']=backends
                speaker=rm.catalog.action('speak')
                before=time.monotonic()
                await speaker.execute('voice-r1-p5',1,1,{'text':'現在開始測試，這是新聲音的實機播放。'})
                report['hardware_speak_s']=time.monotonic()-before
                report['real_speak_completed']=True
                report['memory_after_speak_kib']={str(pid):rss(pid) for pid in pids}
                report['status']='pass'
            except BaseException as exc:
                report.update(status='fail',error_type=type(exc).__name__,error=str(exc)[:240])
            finally:
                await bus.publish(ShutdownRequested())

        class Probe:
            async def start(self):
                nonlocal task
                task=asyncio.create_task(observe())
            async def stop(self):
                if task is not None and not task.done():
                    task.cancel()
                    await asyncio.gather(task,return_exceptions=True)

        rm.register(ResourceSpec(key='voice.r1.integration.probe',phase=StartPhase.INPUT_PRODUCER,
            dependencies=('worker.action.speak',),factory=lambda resolver:Probe()))

    code=await asyncio.wait_for(run_app(str(config_path),composition=compose),180)
    report['app_exit_code']=code
    report['own_children_stopped']=not any(alive(pid) for pid in pids)
    assert code==0 and report['status']=='pass' and report['own_children_stopped'],report
    return report


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--core-root',type=Path,required=True)
    parser.add_argument('--config',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--mode',choices=('standalone','app'),required=True)
    args=parser.parse_args()
    sys.path.insert(0,str(args.core_root.resolve()/'src'))
    sys.path.insert(0,str(args.core_root.resolve()))
    from sbd.core.config import load_config
    cfg=load_config(local_path=args.config)
    args.output.mkdir(parents=True,exist_ok=False,mode=0o700)
    try:
        report=asyncio.run(standalone(cfg,args.output) if args.mode=='standalone' else app(args.config,args.output))
    except BaseException as exc:
        save(args.output/'failure.json',{'error_type':type(exc).__name__,'error':str(exc)[:600]})
        raise
    save(args.output/'result.json',report)
    print(json.dumps({'mode':args.mode,'status':report['status'],'report':str(args.output/'result.json')}))


if __name__=='__main__':
    main()
