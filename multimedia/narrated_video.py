"""Bounded, local-only narrated slides. Run with trusted assets in an isolated workspace."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import wave

MAX_SCENES = 12
MAX_DURATION_MS = 180_000
MAX_IMAGE_BYTES = 8 * 1024 * 1024
MAX_AUDIO_BYTES = 50 * 1024 * 1024
MAX_OUTPUT_BYTES = 64 * 1024 * 1024
WIDTH, HEIGHT, FPS = 854, 480, 24
LANGUAGES = {"en": "en", "bn": "bn", "hi": "hi"}

def _command(args, timeout=45, *, input_text=None, cwd=None):
    try:
        return subprocess.run(args, input=input_text, text=True, capture_output=True,
                              check=True, timeout=timeout, cwd=cwd).stdout
    except (subprocess.SubprocessError, OSError) as exc:
        raise ValueError(f"Local {Path(args[0]).name} step failed") from exc

def _check_plan(plan, synthesize):
    if not isinstance(plan, dict) or set(plan)-{"scenes","music_wav","music_gain_percent","speech_language"}:
        raise ValueError("Invalid plan fields")
    scenes=plan.get("scenes")
    if not isinstance(scenes,list) or not 1<=len(scenes)<=MAX_SCENES:
        raise ValueError("Use one to twelve scenes")
    language=plan.get("speech_language","en")
    if not isinstance(language,str) or language not in LANGUAGES:
        raise ValueError("Choose en, bn, or hi")
    volume=plan.get("music_gain_percent",12)
    if type(volume) is not int or not 0<=volume<=25:
        raise ValueError("Music gain must be between 0 and 25")
    total=0
    for scene in scenes:
        if not isinstance(scene,dict) or set(scene)-{"image","script","duration_ms","narration_wav"}:
            raise ValueError("Invalid scene fields")
        if not isinstance(scene.get("image"),str) or not isinstance(scene.get("script"),str) or not 1<=len(scene["script"].strip())<=1500:
            raise ValueError("Each scene needs a still image and script text")
        duration=scene.get("duration_ms")
        if type(duration) is not int or not 1000<=duration<=60_000 or duration%250:
            raise ValueError("Each duration must be 1–60 seconds in 250 ms steps")
        if scene.get("narration_wav") is None:
            if not synthesize:
                raise ValueError("Supply narration WAV or explicitly enable local speech synthesis")
        elif not isinstance(scene["narration_wav"],str):
            raise ValueError("Invalid narration filename")
        total+=duration
    if total>MAX_DURATION_MS:
        raise ValueError("Video exceeds three minutes")
    if plan.get("music_wav") is not None and not isinstance(plan["music_wav"],str):
        raise ValueError("Invalid music filename")
    return scenes,language,volume,total

def _asset(root,name,extensions,limit,dst):
    if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,119}",name):
        raise ValueError("Use a simple asset filename, without directories")
    path=root/name
    if path.suffix.lower() not in extensions or path.is_symlink() or not path.is_file():
        raise ValueError("Required local asset unavailable or invalid")
    with path.open("rb") as fd:
        data=fd.read(limit+1)
    if not data or len(data)>limit:
        raise ValueError("Asset exceeds the byte limit")
    dst.write_bytes(data)
    return dst

def _wave_ms(path):
    if path.stat().st_size>MAX_AUDIO_BYTES:
        raise ValueError("Audio exceeds byte limit")
    try:
        with wave.open(str(path),"rb") as wav:
            channels,rate,frames,width=wav.getnchannels(),wav.getframerate(),wav.getnframes(),wav.getsampwidth()
            if channels not in (1,2) or not 8000<=rate<=96000 or width not in (1,2,3,4) or frames<=0:
                raise ValueError("Unsupported PCM WAV layout")
            if frames*channels*width>path.stat().st_size:
                raise ValueError("Truncated WAV")
            return frames*1000/rate
    except (EOFError,wave.Error) as exc:
        raise ValueError("Expected a PCM WAV file") from exc

def _speak(script,language,target):
    executable=shutil.which("espeak-ng")
    if not executable:
        if language!="en":
            raise ValueError("Optional local speech synthesis for this language requires installed eSpeak NG")
        # FFmpeg's optional Flite filter reads text from a fixed local filename.
        speech=target.with_suffix(".txt")
        speech.write_text(script,encoding="utf-8")
        _command(["ffmpeg","-nostdin","-v","error","-f","lavfi","-i",
                  f"flite=textfile={speech.name}:voice=slt","-c:a","pcm_s16le",target.name],
                 20,cwd=target.parent)
        return target
    inventory=_command([executable,"--voices"],8)
    if not any(len(line.split())>1 and line.split()[1].split("-")[0]==LANGUAGES[language]
               for line in inventory.splitlines()[1:]):
        raise ValueError("The requested local speech language is not installed")
    _command([executable,"-v",LANGUAGES[language],"-w",str(target),"--stdin"],20,input_text=script)
    return target

def _still_ffmpeg_format(source):
    signature=source.read_bytes()[:12]
    if signature.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png_pipe"
    if signature.startswith(b"\xff\xd8\xff"):
        return "jpeg_pipe"
    raise ValueError("Expected a PNG or JPEG still image")

def _probe_output(path,duration_ms):
    data=json.loads(_command(["ffprobe","-v","error","-protocol_whitelist","file","-show_streams","-show_format","-of","json",str(path)],12))
    streams=data.get("streams",[])
    if len(streams)!=2:
        raise ValueError("Output needs exactly one video and one audio stream")
    video=next((s for s in streams if s["codec_type"]=="video"),{})
    audio=next((s for s in streams if s["codec_type"]=="audio"),{})
    if (video.get("codec_name"),video.get("width"),video.get("height"),audio.get("codec_name"))!=("h264",WIDTH,HEIGHT,"aac"):
        raise ValueError("Unexpected rendered stream format")
    if abs(float(data["format"]["duration"])*1000-duration_ms)>130:
        raise ValueError("Rendered duration differs from the script plan")
    size=path.stat().st_size
    if not 0<size<=MAX_OUTPUT_BYTES:
        raise ValueError("Output exceeds byte limit")
    return {"duration_ms":duration_ms,"width":WIDTH,"height":HEIGHT,"bytes":size,"audio":"aac"}

def render(plan,assets,output,*,synthesize=False):
    scenes,language,gain,total=_check_plan(plan,synthesize)
    root=Path(assets).resolve(strict=True)
    target=Path(output)
    if not root.is_dir() or target.suffix.lower()!=".mp4" or target.exists() or target.is_symlink():
        raise ValueError("Choose an existing asset directory and a new MP4 output path")
    target_parent=target.parent.resolve(strict=True)
    ff=["ffmpeg","-nostdin","-v","error","-xerror","-protocol_whitelist","file","-filter_threads","1"]
    with tempfile.TemporaryDirectory(prefix=".vision-narrated-",dir=target_parent) as directory:
        work=Path(directory)
        listing=[]
        for ix,scene in enumerate(scenes):
            image=_asset(root,scene["image"],{".png",".jpg",".jpeg"},MAX_IMAGE_BYTES,work/f"still-{ix}")
            wav=work/f"voice-{ix}.wav"
            if scene.get("narration_wav") is not None:
                _asset(root,scene["narration_wav"],{".wav"},MAX_AUDIO_BYTES,wav)
            else:
                _speak(scene["script"],language,wav)
            if _wave_ms(wav)>scene["duration_ms"]:
                raise ValueError("Narration is longer than its scene; extend the duration")
            # Loop the decoded single still in the filter graph, not in the file parser.
            segment=work/f"scene-{ix}.mkv"
            vf=f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={WIDTH}:{HEIGHT}:(ow-iw)/2:(oh-ih)/2,setsar=1,loop=loop=-1:size=1:start=0,setpts=N/({FPS}*TB),fps={FPS},format=yuv420p"
            _command(ff+["-f",_still_ffmpeg_format(image),"-max_pixels","4000000","-i",str(image),"-f","wav","-i",str(wav),
                         "-map","0:v:0","-map","1:a:0","-map_metadata","-1","-vf",vf,"-af","apad",
                         "-t",f"{scene['duration_ms']/1000:.3f}","-c:v","libx264","-threads","1","-preset","fast",
                         "-c:a","pcm_s16le","-ar","48000","-ac","2","-fs",str(MAX_OUTPUT_BYTES),str(segment)])
            listing.append(f"file {segment.name}\n")
        manifest=work/"concat.txt"
        manifest.write_text("".join(listing),encoding="ascii")
        video=work/"render.mp4"
        join=ff+["-f","concat","-safe","1","-i",str(manifest)]
        if plan.get("music_wav"):
            music=_asset(root,plan["music_wav"],{".wav"},MAX_AUDIO_BYTES,work/"music.wav")
            _wave_ms(music)
            join+=["-stream_loop","-1","-f","wav","-i",str(music),"-filter_complex_threads","1",
                   "-filter_complex",f"[1:a]volume={gain/100:.2f}[music];[0:a][music]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95:level=0[a]",
                   "-map","0:v:0","-map","[a]","-c:v","copy","-c:a","aac"]
        else:
            join+=["-map","0:v:0","-map","0:a:0","-c:v","copy","-c:a","aac"]
        _command(join+["-t",f"{total/1000:.3f}","-map_metadata","-1","-movflags","+faststart",
                       "-fs",str(MAX_OUTPUT_BYTES),str(video)])
        result=_probe_output(video,total)
        # Same-filesystem link publishes a complete validated file; cannot overwrite.
        try:
            target.hardlink_to(video)
        except FileExistsError as exc:
            raise ValueError("Output already exists") from exc
    return result

def main():
    parser=argparse.ArgumentParser(description="Render a local narrated video from an approved scene manifest.")
    parser.add_argument("manifest",type=Path)
    parser.add_argument("--assets",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--local-speech",action="store_true",help="Use installed eSpeak NG for scenes without narration WAV.")
    opts=parser.parse_args()
    try:
        with opts.manifest.open("rb") as fd:
            raw=fd.read(32769)
        if len(raw)>32768:
            raise ValueError("Manifest exceeds size limit")
        result=render(json.loads(raw),opts.assets,opts.output,synthesize=opts.local_speech)
    except (OSError,ValueError,KeyError) as exc:
        parser.exit(2,f"Render refused: {exc}\n")
    print(json.dumps(result,sort_keys=True))

if __name__=="__main__":
    main()
