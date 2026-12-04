"""Verify framing, real synthetic rendering, and a mocked Docker policy."""
import io
import shutil
import sys

import pytest

from backend.services.media_bounded_process import bounded_run
from multimedia import narrated_container
from workers.processing_narrated import pack, run
from tests.test_narrated_video import sample

PIN="sha256:"+"c"*64

@pytest.mark.skipif(not shutil.which("ffmpeg") or not shutil.which("ffprobe"),reason="FFmpeg required")
def test_host_round_trip_via_two_real_worker_processes(sample,tmp_path,monkeypatch):
    called=[]
    def child(image,mode,payload,limit):
        assert image==PIN
        called.append(mode)
        return bounded_run([sys.executable,"-m","workers.processing_narrated",mode],payload,25,limit=limit)
    monkeypatch.setattr(narrated_container,"_run",child)
    target=tmp_path/"assembled.mp4"
    result=narrated_container.render_isolated({**sample,"music_wav":"music.wav"},tmp_path,target,image=PIN)
    assert called==["render","verify"]
    assert result["duration_ms"]==2000 and result["width"]==854 and target.stat().st_size==result["bytes"]

def test_container_command_is_pinned_and_bounded(monkeypatch):
    removals=[]
    monkeypatch.setattr(narrated_container,"ensure_removed",removals.append)
    def fake(command,payload,seconds,limit):
        assert command[command.index("--network")+1]=="none"
        assert command[command.index("--pull")+1]=="never"
        assert command[command.index("--user")+1]=="10001:10001"
        assert command[command.index("--cap-drop")+1]=="ALL"
        assert "--read-only" in command and "--memory" in command and "--pids-limit" in command
        assert "--mount" not in command and "--volume" not in command and PIN in command
        assert seconds==330 and limit==50
        raise ValueError("fixture process failure")
    monkeypatch.setattr(narrated_container,"bounded_run",fake)
    with pytest.raises(ValueError,match="fixture"):
        narrated_container._run(PIN,"render",b"a",50)
    assert len(removals)==1 and removals[0].startswith("vision-narrated-")
    with pytest.raises(ValueError,match="Pinned"):
        narrated_container._run("latest","render",b"a",50)
    assert len(removals)==1

def test_unknown_asset_never_sent_to_decoder(sample):
    envelope={"plan":sample,"synthesize":False,"asset_sizes":{"unreferenced.wav":10}}
    with pytest.raises(ValueError,match="only referenced"):
        run("render",io.BytesIO(pack(envelope,b"1234567890")))
    with pytest.raises(ValueError,match="Unexpected"):
        run("verify",io.BytesIO(pack({"duration_ms":1000,"size":1},b"two")))

def test_verification_mismatch_never_publishes(sample,tmp_path,monkeypatch):
    target=tmp_path/"bad.mp4"
    monkeypatch.setattr(narrated_container,"_run",lambda image,mode,payload,limit:
        b"mock footage" if mode=="render" else b'{"sha256":"wrong","bytes":12,"duration_ms":2000}')
    with pytest.raises(ValueError,match="verification mismatch"):
        narrated_container.render_isolated(sample,tmp_path,target,image=PIN)
    assert not target.exists()
