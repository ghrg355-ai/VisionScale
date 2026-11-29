# Step 36J — OCR acceptance

Accepted for private development and staging on 29 November 2026. The tested commit is `5efc14e348d9e9f2a9adcae38781027bdbac253b`. All five jobs passed in [run 46226451314](https://github.com/ghrg355-ai/VisionScale/actions/runs/46226451314).

| Coverage | Verification |
|---|---|
| PNG and JPG text extraction with real Tesseract, ClamAV, and Ollama | [Run 46223788639](https://github.com/ghrg355-ai/VisionScale/actions/runs/46223788639) |
| Bengali and English in the same PNG and JPG | [Run 46224994615](https://github.com/ghrg355-ai/VisionScale/actions/runs/46224994615) |
| OCR preview and approval on desktop Chromium and Pixel 7 emulation | [Run 46226042653](https://github.com/ghrg355-ai/VisionScale/actions/runs/46226042653) |
| Approval invalidation after changed extraction and blocking before model execution when text differs from the reviewed excerpt | [Run 46226451314](https://github.com/ghrg355-ai/VisionScale/actions/runs/46226451314) |

Enable OCR with `VISION_IMAGE_OCR=1` in an environment with Tesseract installed. The private Docker image includes the English and Bengali language packs. `VISION_IMAGE_OCR_LANGUAGES` accepts `eng` by default, `ben` for Bengali, and `eng+ben` for both. The attachment flow requires a clean scan, preview, and explicit approval before sending extracted text to the local model. Saved answers retain source and excerpt digests.

This acceptance covers OCR. Visual analysis of objects and scenes, broader OCR accuracy across real-world images, and production readiness remain open.
