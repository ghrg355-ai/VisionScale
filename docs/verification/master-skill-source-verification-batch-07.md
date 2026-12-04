# SA-02 — Individual source verification, batch 07

Baseline: 9a530e49272977de75ec8b4265d629ac343e3e0b. Date: 2026-12-04.

## Scope and evidence

The unchanged SKILL.md catalogue has 1,000 entries and 323 exact candidate URLs. The existing source ledger had 30 pinned root licence evidence records. This batch independently retrieved metadata for 60 additional public GitHub repositories and directly retrieved 15 documentation pages. One additional documentation retrieval was blocked. An earlier oversized parallel metadata request exceeded the tool-call limit; its results were not counted, and the checks were repeated in smaller batches.

| Initial source evidence | Count |
|---|---:|
| Prior pinned upstream content | 30 |
| New repository metadata retrieved | 60 |
| New documentation content retrieved | 15 |
| Retrieval blocked | 1 |
| Not yet checked | 217 |
| Total | 323 |

105/323 candidate URLs have initial source evidence, including prior pinned upstream evidence. 218 remain unchecked or blocked. 525 catalogue rows reference at least one checked source. This is not complete per-skill verification: repository metadata confirms identity/access and archived state at check time, not code suitability, quality, maintenance, licence, security or functionality. Documentation retrieval is not a live API test. Prior Sentence Transformers alias resolution was not independently verified; the pinned canonical upstream evidence is preserved as such.

## Canonical names returned by GitHub

| Original candidate | Canonical repository |
|---|---|
| https://github.com/KwaiVGI/LivePortrait | https://github.com/KlingAIResearch/LivePortrait |
| https://github.com/ace-step/ACE-Step | https://github.com/ACE-Music/ACE-Step |
| https://github.com/ace-step/ACE-Step-1.5 | https://github.com/ACE-Music/ACE-Step-1.5 |

The original candidate URLs and SKILL.md remain unchanged. No source migration or dependency substitution is automatically approved.

## Newly checked repository sources

| Candidate | Canonical repository | Default branch | Archived |
|---|---|---|---|
| [AI4Bharat/IndicTrans2](https://github.com/AI4Bharat/IndicTrans2) | [AI4Bharat/IndicTrans2](https://github.com/AI4Bharat/IndicTrans2) | main | No |
| [AR-js-org/AR.js](https://github.com/AR-js-org/AR.js) | [AR-js-org/AR.js](https://github.com/AR-js-org/AR.js) | master | No |
| [AcademySoftwareFoundation/OpenColorIO](https://github.com/AcademySoftwareFoundation/OpenColorIO) | [AcademySoftwareFoundation/OpenColorIO](https://github.com/AcademySoftwareFoundation/OpenColorIO) | main | No |
| [AcademySoftwareFoundation/OpenTimelineIO](https://github.com/AcademySoftwareFoundation/OpenTimelineIO) | [AcademySoftwareFoundation/OpenTimelineIO](https://github.com/AcademySoftwareFoundation/OpenTimelineIO) | main | No |
| [AcademySoftwareFoundation/openexr](https://github.com/AcademySoftwareFoundation/openexr) | [AcademySoftwareFoundation/openexr](https://github.com/AcademySoftwareFoundation/openexr) | main | No |
| [Acly/krita-ai-diffusion](https://github.com/Acly/krita-ai-diffusion) | [Acly/krita-ai-diffusion](https://github.com/Acly/krita-ai-diffusion) | main | No |
| [Aider-AI/aider](https://github.com/Aider-AI/aider) | [Aider-AI/aider](https://github.com/Aider-AI/aider) | main | No |
| [BerriAI/litellm](https://github.com/BerriAI/litellm) | [BerriAI/litellm](https://github.com/BerriAI/litellm) | main | No |
| [Breakthrough/PySceneDetect](https://github.com/Breakthrough/PySceneDetect) | [Breakthrough/PySceneDetect](https://github.com/Breakthrough/PySceneDetect) | main | No |
| [Cisco-Talos/clamav](https://github.com/Cisco-Talos/clamav) | [Cisco-Talos/clamav](https://github.com/Cisco-Talos/clamav) | main | No |
| [Comfy-Org/ComfyUI](https://github.com/Comfy-Org/ComfyUI) | [Comfy-Org/ComfyUI](https://github.com/Comfy-Org/ComfyUI) | master | No |
| [DepthAnything/Depth-Anything-V2](https://github.com/DepthAnything/Depth-Anything-V2) | [DepthAnything/Depth-Anything-V2](https://github.com/DepthAnything/Depth-Anything-V2) | main | No |
| [EleutherAI/lm-evaluation-harness](https://github.com/EleutherAI/lm-evaluation-harness) | [EleutherAI/lm-evaluation-harness](https://github.com/EleutherAI/lm-evaluation-harness) | main | No |
| [Exiv2/exiv2](https://github.com/Exiv2/exiv2) | [Exiv2/exiv2](https://github.com/Exiv2/exiv2) | main | No |
| [FluidSynth/fluidsynth](https://github.com/FluidSynth/fluidsynth) | [FluidSynth/fluidsynth](https://github.com/FluidSynth/fluidsynth) | master | No |
| [FreeCAD/FreeCAD](https://github.com/FreeCAD/FreeCAD) | [FreeCAD/FreeCAD](https://github.com/FreeCAD/FreeCAD) | main | No |
| [GoogleChrome/lighthouse](https://github.com/GoogleChrome/lighthouse) | [GoogleChrome/lighthouse](https://github.com/GoogleChrome/lighthouse) | main | No |
| [GrapesJS/grapesjs](https://github.com/GrapesJS/grapesjs) | [GrapesJS/grapesjs](https://github.com/GrapesJS/grapesjs) | dev | No |
| [HandBrake/HandBrake](https://github.com/HandBrake/HandBrake) | [HandBrake/HandBrake](https://github.com/HandBrake/HandBrake) | master | No |
| [IfcOpenShell/IfcOpenShell](https://github.com/IfcOpenShell/IfcOpenShell) | [IfcOpenShell/IfcOpenShell](https://github.com/IfcOpenShell/IfcOpenShell) | v0.9.0 | No |
| [ImageMagick/ImageMagick](https://github.com/ImageMagick/ImageMagick) | [ImageMagick/ImageMagick](https://github.com/ImageMagick/ImageMagick) | main | No |
| [KwaiVGI/LivePortrait](https://github.com/KwaiVGI/LivePortrait) | [KlingAIResearch/LivePortrait](https://github.com/KlingAIResearch/LivePortrait) | main | No |
| [Lightricks/LTX-Video](https://github.com/Lightricks/LTX-Video) | [Lightricks/LTX-Video](https://github.com/Lightricks/LTX-Video) | main | No |
| [MTG/essentia](https://github.com/MTG/essentia) | [MTG/essentia](https://github.com/MTG/essentia) | master | No |
| [ManimCommunity/manim](https://github.com/ManimCommunity/manim) | [ManimCommunity/manim](https://github.com/ManimCommunity/manim) | main | No |
| [MatthiasValvekens/pyHanko](https://github.com/MatthiasValvekens/pyHanko) | [MatthiasValvekens/pyHanko](https://github.com/MatthiasValvekens/pyHanko) | master | No |
| [MediaArea/MediaInfoLib](https://github.com/MediaArea/MediaInfoLib) | [MediaArea/MediaInfoLib](https://github.com/MediaArea/MediaInfoLib) | master | No |
| [NVIDIA/garak](https://github.com/NVIDIA/garak) | [NVIDIA/garak](https://github.com/NVIDIA/garak) | main | No |
| [OISF/suricata](https://github.com/OISF/suricata) | [OISF/suricata](https://github.com/OISF/suricata) | main | No |
| [OSGeo/gdal](https://github.com/OSGeo/gdal) | [OSGeo/gdal](https://github.com/OSGeo/gdal) | master | No |
| [OWASP/ASVS](https://github.com/OWASP/ASVS) | [OWASP/ASVS](https://github.com/OWASP/ASVS) | master | No |
| [OpenHands/OpenHands](https://github.com/OpenHands/OpenHands) | [OpenHands/OpenHands](https://github.com/OpenHands/OpenHands) | main | No |
| [OpenLineage/OpenLineage](https://github.com/OpenLineage/OpenLineage) | [OpenLineage/OpenLineage](https://github.com/OpenLineage/OpenLineage) | main | No |
| [OpenTalker/SadTalker](https://github.com/OpenTalker/SadTalker) | [OpenTalker/SadTalker](https://github.com/OpenTalker/SadTalker) | main | No |
| [PaddlePaddle/PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) | [PaddlePaddle/PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) | main | No |
| [PixarAnimationStudios/OpenUSD](https://github.com/PixarAnimationStudios/OpenUSD) | [PixarAnimationStudios/OpenUSD](https://github.com/PixarAnimationStudios/OpenUSD) | dev | No |
| [QwenLM/Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS) | [QwenLM/Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS) | main | No |
| [RVC-Boss/GPT-SoVITS](https://github.com/RVC-Boss/GPT-SoVITS) | [RVC-Boss/GPT-SoVITS](https://github.com/RVC-Boss/GPT-SoVITS) | main | No |
| [RVC-Project/Retrieval-based-Voice-Conversion-WebUI](https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI) | [RVC-Project/Retrieval-based-Voice-Conversion-WebUI](https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI) | main | No |
| [ReFirmLabs/binwalk](https://github.com/ReFirmLabs/binwalk) | [ReFirmLabs/binwalk](https://github.com/ReFirmLabs/binwalk) | master | No |
| [Rikorose/DeepFilterNet](https://github.com/Rikorose/DeepFilterNet) | [Rikorose/DeepFilterNet](https://github.com/Rikorose/DeepFilterNet) | main | No |
| [SWE-agent/SWE-agent](https://github.com/SWE-agent/SWE-agent) | [SWE-agent/SWE-agent](https://github.com/SWE-agent/SWE-agent) | main | No |
| [SWivid/F5-TTS](https://github.com/SWivid/F5-TTS) | [SWivid/F5-TTS](https://github.com/SWivid/F5-TTS) | main | No |
| [SYSTRAN/faster-whisper](https://github.com/SYSTRAN/faster-whisper) | [SYSTRAN/faster-whisper](https://github.com/SYSTRAN/faster-whisper) | master | No |
| [Stability-AI/stable-audio-tools](https://github.com/Stability-AI/stable-audio-tools) | [Stability-AI/stable-audio-tools](https://github.com/Stability-AI/stable-audio-tools) | main | No |
| [SubtitleEdit/subtitleedit](https://github.com/SubtitleEdit/subtitleedit) | [SubtitleEdit/subtitleedit](https://github.com/SubtitleEdit/subtitleedit) | main | No |
| [TMElyralab/MuseTalk](https://github.com/TMElyralab/MuseTalk) | [TMElyralab/MuseTalk](https://github.com/TMElyralab/MuseTalk) | main | No |
| [Tencent-Hunyuan/Hunyuan3D-2](https://github.com/Tencent-Hunyuan/Hunyuan3D-2) | [Tencent-Hunyuan/Hunyuan3D-2](https://github.com/Tencent-Hunyuan/Hunyuan3D-2) | main | No |
| [Tencent-Hunyuan/Hunyuan3D-2.1](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1) | [Tencent-Hunyuan/Hunyuan3D-2.1](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1) | main | No |
| [Tencent-Hunyuan/HunyuanVideo](https://github.com/Tencent-Hunyuan/HunyuanVideo) | [Tencent-Hunyuan/HunyuanVideo](https://github.com/Tencent-Hunyuan/HunyuanVideo) | main | No |
| [TencentARC/GFPGAN](https://github.com/TencentARC/GFPGAN) | [TencentARC/GFPGAN](https://github.com/TencentARC/GFPGAN) | master | No |
| [ValveSoftware/steam-audio](https://github.com/ValveSoftware/steam-audio) | [ValveSoftware/steam-audio](https://github.com/ValveSoftware/steam-audio) | main | No |
| [Wan-Video/Wan2.2](https://github.com/Wan-Video/Wan2.2) | [Wan-Video/Wan2.2](https://github.com/Wan-Video/Wan2.2) | main | No |
| [WeblateOrg/weblate](https://github.com/WeblateOrg/weblate) | [WeblateOrg/weblate](https://github.com/WeblateOrg/weblate) | main | No |
| [WerWolv/ImHex](https://github.com/WerWolv/ImHex) | [WerWolv/ImHex](https://github.com/WerWolv/ImHex) | master | No |
| [ZhengPeng7/BiRefNet](https://github.com/ZhengPeng7/BiRefNet) | [ZhengPeng7/BiRefNet](https://github.com/ZhengPeng7/BiRefNet) | main | No |
| [aboutcode-org/scancode-toolkit](https://github.com/aboutcode-org/scancode-toolkit) | [aboutcode-org/scancode-toolkit](https://github.com/aboutcode-org/scancode-toolkit) | develop | No |
| [ace-step/ACE-Step](https://github.com/ace-step/ACE-Step) | [ACE-Music/ACE-Step](https://github.com/ACE-Music/ACE-Step) | main | No |
| [ace-step/ACE-Step-1.5](https://github.com/ace-step/ACE-Step-1.5) | [ACE-Music/ACE-Step-1.5](https://github.com/ACE-Music/ACE-Step-1.5) | main | No |
| [adbar/trafilatura](https://github.com/adbar/trafilatura) | [adbar/trafilatura](https://github.com/adbar/trafilatura) | master | No |

## Newly checked documentation

| Source | Retrieved location |
|---|---|
| [arXiv e-Print archive](https://arxiv.org/) | https://arxiv.org/ |
| [C4 model home](https://c4model.com/) | https://c4model.com/ |
| [ComfyUI workflow hub](https://comfy.org/hub/workflows/) | https://comfy.org/hub/workflows/ |
| [Creative Commons](https://creativecommons.org/) | https://creativecommons.org/ |
| [RFC 4791 — CalDAV](https://datatracker.ietf.org/doc/html/rfc4791) | https://datatracker.ietf.org/doc/html/rfc4791 |
| [MySQL documentation](https://dev.mysql.com/doc/) | https://dev.mysql.com/doc/ |
| [MDN Web Docs](https://developer.mozilla.org/) | https://developer.mozilla.org/en-US/ |
| [NVIDIA Management Library](https://developer.nvidia.com/management-library-nvml) | https://developer.nvidia.com/management-library-nvml |
| [Fact Check Tools API](https://developers.google.com/fact-check/tools/api) | https://developers.google.com/fact-check/tools/api |
| [The Rust Programming Language](https://doc.rust-lang.org/book/) | https://doc.rust-lang.org/book/ |
| [Docker Docs](https://docs.docker.com/) | https://docs.docker.com/ |
| [GitHub Actions documentation](https://docs.github.com/en/actions) | https://docs.github.com/en/actions |
| [GitHub REST API documentation](https://docs.github.com/en/rest) | https://docs.github.com/en/rest |
| [Python documentation](https://docs.python.org/) | https://docs.python.org/3/ |
| [Python email package documentation](https://docs.python.org/3/library/email.html) | https://docs.python.org/3/library/email.html |

The exact Blender manual URL https://docs.blender.org/manual/en/latest/ could not be retrieved by the available web tool. Retry or verify alternate versioned official documentation; do not classify this as a confirmed dead link.

## Decisions and remaining work

- Added a separate source_verification record to every ledger entry. Existing licence status, source and model approval fields remain unchanged. Thirty pinned root licence reviews remain the SA-03 count.
- SA-02 remains in progress. Check remaining 217 unattempted URLs and retry the blocked URL, review content relevance per skill, pin applicable releases/commits, and resolve aliases. No code executed or installed from external sources.
- SA-03 through SA-12 are outside this batch. Existing CI blocker remains unresolved. This is a documentation-only update, not application testing or formal skill acceptance.
