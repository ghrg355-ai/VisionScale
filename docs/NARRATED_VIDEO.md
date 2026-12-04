# Local narrated video renderer

VisionScale can assemble a short MP4 from an approved script, one supplied PNG/JPEG per scene, ordinary narration, and optional background music. It produces H.264/AAC at 854×480. It preserves input files and refuses to overwrite an output. It does not generate artwork, clone a voice, publish video, or expose a web upload route.

## Run privately

Use trusted local assets in a resource-constrained, network-disabled workspace. Install FFmpeg and FFprobe with the required H.264/AAC codecs separately. Copy only authorized assets into the asset folder. A scene requires PCM WAV narration unless local speech synthesis is enabled explicitly. Supply PCM WAV music you have permission to use.

Example `lesson.json`:

```json
{
  "scenes": [
    {
      "image": "intro.png",
      "script": "Welcome to our lesson.",
      "duration_ms": 4000,
      "narration_wav": "intro.wav"
    },
    {
      "image": "example.jpg",
      "script": "Here is a worked example.",
      "duration_ms": 5000,
      "narration_wav": "example.wav"
    }
  ],
  "music_wav": "background.wav",
  "music_gain_percent": 12,
  "speech_language": "en"
}
```

```sh
python -m multimedia.narrated_video lesson.json --assets ./approved-media --output ./lesson.mp4
```

To synthesize a scene from its script, omit only that scene's `narration_wav` and add `--local-speech`. This uses installed eSpeak NG when available, or FFmpeg Flite for English if that optional filter is available. Bengali and Hindi require the corresponding installed eSpeak NG voice or a narration WAV you supply. These are ordinary synthetic voices, not cloned voices. The engine refuses to crop speech to an undersized scene.

Limits: 12 scenes, 1–60 seconds each in quarter-second increments, up to three minutes total, and bounded input/output sizes. Source stills and audio are staged locally; no remote URLs are accepted. Background music loops quietly under narration and is optional. Review the result before using it.

## Isolated worker option (Linux operator)

The Docker recipe packages FFmpeg and the optional eSpeak NG speech engine in a non-root worker. The host sends only referenced files over standard input and gives the worker no network or host mounts. The host demands a pinned local image, bounds CPU, memory, process count, time and output, then launches a second worker to verify the exact output bytes before publishing. Never give the HTTP process Docker access. Pin and review the base image and packages for real deployment.

```sh
docker build -f Dockerfile.processing-narrated -t visionscale-narrated:local .
IMAGE_ID=$(docker image inspect --format '{{.Id}}' visionscale-narrated:local)
python -m multimedia.narrated_container lesson.json --assets ./approved-media --output ./lesson.mp4 --image "$IMAGE_ID"
```

The direct worker protocol and real FFmpeg output were tested on Linux. A Docker command was tested with a fake runner; the actual container build, runtime constraints, and approved attachment/job integration are unverified.

## GitHub source comparison

- [FFmpeg](https://github.com/FFmpeg/FFmpeg): chosen for the render path. Its [audio filters](https://ffmpeg.org/ffmpeg-filters.html#amix) support mixing narration and music, and the same executable handles image decoding, timing, encoding and export.
- [eSpeak NG](https://github.com/espeak-ng/espeak-ng): optional lightweight local synthesis; language and pronunciation quality must be evaluated on the target installation.
- [MoviePy](https://github.com/Zulko/moviepy): a candidate for future Python editing and animation. Not installed; the MVP does not need another authoring layer.
- [VoiceStudio](https://github.com/debpalash/VoiceStudio): a candidate for separately reviewed voice workflows. Not installed or enabled. Use no speaker sample without explicit permission and approved handling.

## Remaining work

Hook the renderer to the admin chat through a permission-checked job queue, vetted attachment inputs, isolated workers, and private downloads. Test Bengali and Hindi narration on installed voices. Any future cloning feature requires explicit permission to use the selected speaker sample, local storage and revocation controls, and separate evaluation. No continuous voice sampling or cloning was added here.
