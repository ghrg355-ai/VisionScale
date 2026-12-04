"""Real media fixtures for the local renderer, with no network or user data."""
import cmath
from array import array
import math
import shutil
import struct
import subprocess
import wave
import zlib

import pytest
from multimedia.narrated_video import render

pytestmark=pytest.mark.skipif(not shutil.which("ffmpeg") or not shutil.which("ffprobe"),reason="FFmpeg required")

def png(path, rgb):
    def chunk(kind,data):
        return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data))
    width=32
    raw=(b"\x00"+bytes(rgb)*width)*width
    ihdr=struct.pack(">IIBBBBB",width,width,8,2,0,0,0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",ihdr)+chunk(b"IDAT",zlib.compress(raw))+chunk(b"IEND",b""))

def tone(path,frequency,duration=.6):
    with wave.open(str(path),"wb") as target:
        target.setparams((1,2,16000,0,"NONE","not compressed"))
        target.writeframes(b"".join(struct.pack("<h",int(7500*math.sin(2*math.pi*frequency*i/16000)))
                           for i in range(int(16000*duration))))

def power(path,at,frequency):
    data=subprocess.check_output(["ffmpeg","-v","error","-ss",str(at),"-i",str(path),"-t","0.2",
                                   "-vn","-ac","1","-ar","8000","-f","s16le","-"])
    y=array("h",data)
    assert len(y)>1200
    return abs(sum(v*cmath.exp(2j*math.pi*frequency*i/8000) for i,v in enumerate(y)))/len(y)

def sample_pixel(path,at):
    data=subprocess.check_output(["ffmpeg","-v","error","-ss",str(at),"-i",str(path),"-frames:v","1",
        "-vf","crop=16:16:420:232,scale=1:1","-pix_fmt","rgb24","-threads","1","-f","rawvideo","-"])
    assert len(data)==3
    return tuple(data)

@pytest.fixture
def sample(tmp_path):
    png(tmp_path/"red.png",(255,0,0));png(tmp_path/"blue.png",(0,0,255))
    tone(tmp_path/"first.wav",440);tone(tmp_path/"second.wav",660);tone(tmp_path/"music.wav",220)
    return {"scenes":[{"image":"red.png","script":"First lesson sentence","duration_ms":1000,"narration_wav":"first.wav"},
                      {"image":"blue.png","script":"Second lesson sentence","duration_ms":1000,"narration_wav":"second.wav"}]}

def test_real_scene_order_and_music_mix(tmp_path,sample):
    out=tmp_path/"lesson.mp4"
    report=render({**sample,"music_wav":"music.wav","music_gain_percent":15},tmp_path,out)
    assert report["duration_ms"]==2000 and report["width"]==854 and report["bytes"]==out.stat().st_size
    r,_,b=sample_pixel(out,.25);assert r>160 and b<60
    r,_,b=sample_pixel(out,1.25);assert b>160 and r<60
    assert power(out,.2,440)>600 and power(out,1.2,660)>600
    assert 150<power(out,.2,220)<power(out,.2,440)*.5

def test_existing_file_never_overwritten_and_no_music_mode(tmp_path,sample):
    out=tmp_path/"plain.mp4"
    render(sample,tmp_path,out)
    original=out.read_bytes()
    assert power(out,.2,220)<100
    with pytest.raises(ValueError,match="new MP4"):
        render(sample,tmp_path,out)
    assert out.read_bytes()==original

@pytest.mark.parametrize("change,error",[(dict(image="../red.png"),"simple asset"),
    (dict(duration_ms=999),"duration"),(dict(narration_wav=None),"Supply narration"),
    (dict(narration_wav="red.png"),"asset")])
def test_refuses_invalid_inputs_before_publishing(tmp_path,sample,change,error):
    sample["scenes"][0].update(change)
    out=tmp_path/"bad.mp4"
    with pytest.raises(ValueError,match=error):
        render(sample,tmp_path,out)
    assert not out.exists()

def test_refuses_narration_longer_than_script_timing(tmp_path,sample):
    tone(tmp_path/"first.wav",440,1.3)
    with pytest.raises(ValueError,match="longer than its scene"):
        render(sample,tmp_path,tmp_path/"too-short.mp4")

def test_local_speech_is_explicit_and_requires_installed_engine(tmp_path,sample,monkeypatch):
    sample["scenes"][0].pop("narration_wav")
    sample["speech_language"]="bn"
    monkeypatch.setattr("multimedia.narrated_video.shutil.which",lambda _:None)
    with pytest.raises(ValueError,match="requires installed eSpeak NG"):
        render(sample,tmp_path,tmp_path/"voice.mp4",synthesize=True)


def test_real_local_english_script_synthesis(tmp_path,sample,monkeypatch):
    filters=subprocess.check_output(["ffmpeg","-hide_banner","-filters"],text=True)
    if "flite" not in filters:
        pytest.skip("Optional Flite filter is unavailable")
    monkeypatch.setattr("multimedia.narrated_video.shutil.which",lambda _:None)
    sample["scenes"]=[{"image":"red.png","script":"Here is a private test lesson.","duration_ms":4000}]
    result=render(sample,tmp_path,tmp_path/"speech.mp4",synthesize=True)
    assert result["duration_ms"]==4000
    data=subprocess.check_output(["ffmpeg","-v","error","-i",str(tmp_path/"speech.mp4"),"-vn","-f","s16le","-"])
    assert any(data)
