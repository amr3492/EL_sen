# Third-party components / مكونات خارجية

| Component | Use | License |
|---|---|---|
| Fonts: Cairo, Tajawal, Almarai, Amiri, Lalezar, Changa, Reem Kufi, Noto Kufi Arabic, Noto Sans (in `assets/fonts`) | captions, titles, UI | SIL Open Font License 1.1 (from github.com/google/fonts) |
| PySide6 (Qt for Python) | desktop UI | LGPLv3 |
| Pillow, NumPy | images, math | HPND, BSD |
| edge-tts | online Microsoft neural voices (free, no account) | LGPLv3 (service terms are Microsoft's) |
| piper-tts + `ar_JO-kareem-medium` voice | offline voice, downloaded on first use from huggingface.co/rhasspy/piper-voices | MIT (engine); voice license per its model card |
| faster-whisper, demucs, rembg, onnxruntime | optional: caption timing, vocal isolation, background removal | MIT / MIT / MIT / MIT |
| FFmpeg, ImageMagick | video/audio and SVG rasterizing (installed separately by the user) | LGPL/GPL, ImageMagick License |

Commercial note: edge-tts uses Microsoft's public voice service without an account. It is fine for personal use; for commercial publishing use an official Azure Speech account with the same voices, or the offline Piper voice.
