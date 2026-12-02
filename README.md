<p align="center"><img src="docs/img/hero.png" alt="EL_sen" width="100%"></p>

<p align="center">
  <b>English</b> · <a href="README.ar.md">العربية</a>
</p>

# EL_sen — Story Studio

A local desktop app that turns a script into a finished vertical story video (1080x1920, 30 fps) with animated cartoon characters, Egyptian-Arabic narration, burned-in captions, camera moves, sky, weather and sound. It runs on your own computer, needs no account and no paid service, and the whole interface works in **Arabic (RTL)** and **English (LTR)** with one click.

<p align="center"><img src="docs/img/demo.gif" alt="demo" width="270"></p>

## Features

- **Script to video.** One scene = narration text + camera + background + characters. Duration comes from the voice, or you type it (typed values always win).
- **Voices.** 506 voices in 80 languages ([list](docs/VOICES.md)), 36 Arabic voices across 16 dialects. Default is Egyptian (`ar-EG-SalmaNeural`). Per-scene voice override. Offline fallback voice (Piper, downloaded once on first use).
- **Captions.** Word-timed Arabic captions that never split a phrase on a connector, drawn with correct RTL shaping. 8 bundled Arabic/Latin fonts (Cairo, Tajawal, Almarai, Amiri, Lalezar, Changa, Reem Kufi, Noto Kufi) plus your own font files, exact font size and exact x/y position for captions and on-screen titles.
- **Camera and director tools.** 5 shot sizes, 5 angles, 8 camera moves, 8 transitions, timeline editor (split, reorder, trim by dragging).
- **Time of day.** 12 options, each with its own sky, sun or moon, stars and light: dawn, sunrise, morning, noon, afternoon, golden hour, sunset, dusk, night, midnight, overcast, indoor. One-click day/night toggle.
- **Weather.** 10 options with animated effects: sunny, hot (heat haze), cold (frost, breath), windy (swaying trees and characters), rain, thunderstorm (lightning), fog, snow, sandstorm, cloudy. Matching ambient sound is generated offline.
- **Characters.** Library plus a generator from a text description ("small white rabbit"), walk/run/jump/sit/nod motions, faceless mode.
- **Audio studio.** Trim, fade, auto-enhance, EQ, compression, speed/pitch, vocal isolation (Demucs), music mixing.
- **Video and image tools.** Trim, merge, speed, text, color filters, resize, music mix.
- **Looks.** Modern dark and light themes, switchable and remembered. Cinematic, cartoon, documentary and storyteller grading.
- **Portable projects.** A project is a folder with `project.json`. Move it to another machine and it opens.

<p align="center">
  <img src="docs/img/ui-en-dark.png" width="48%"> <img src="docs/img/ui-ar-dark.png" width="48%">
</p>
<p align="center">
  <img src="docs/img/times-of-day.png" width="48%"> <img src="docs/img/weather.png" width="48%">
</p>

## Install

You need three things on your computer: **Python 3.11+**, **ffmpeg**, and an internet connection for the first run (to install libraries and fetch voices).

**Windows**
1. Install Python from python.org (tick "Add python.exe to PATH") and ffmpeg (`winget install ffmpeg`).
2. Unzip EL_sen, double-click `installer\install.bat`. It creates an isolated `.venv` folder, installs the libraries, runs a self-test and puts an **EL_sen** shortcut on your Desktop.
3. Double-click the **EL_sen** shortcut.

**Linux / macOS**
```bash
bash installer/install.sh
bash EL_sen.sh
```

The installer writes only inside the app folder, adds nothing to startup and installs no services. To remove EL_sen, delete the folder (and `~/.el_sen`, `~/.cache/el_sen` if you want the settings and downloaded voice gone).

Models are downloaded on first use only: the offline Piper voice (about 63 MB), and, if you use them, Demucs (vocal isolation) and Whisper (caption timing). After that those features work offline. Online voices (edge) need internet.

## Usage walkthrough

1. **New project** or open the example in `examples/`.
2. Write the narration of scene 1. Pick camera, background, **time of day** and **weather**. Add characters and a motion.
3. Add scenes with **+ New scene**. Reorder or split them in the timeline at the bottom.
4. Choose the narrator voice and caption style (font, size, color, exact x/y) on the right.
5. **Quick preview** for a fast 540x960 render, or **Full export** for 1080x1920. The result is in `out/`.

Header buttons: Audio Studio, Video Tools, Character Studio, **dark/light mode**, **English/العربية**.

## Architecture

```
core/         engine: project model, scene->SVG, atmosphere (sky, weather), rendering, TTS, captions, ambience
  scenes/     engine.py (camera, characters, layers), atmosphere.py (times of day, weather)
  audio/      tts.py, captions.py (PIL/raqm shaped overlays), ambience.py, studio.py
  render/     renderer.py (frames -> clips -> merged video -> grade -> captions)
ui/           PySide6 desktop app (app.py), studios (audio, video, characters), timeline, i18n.py (AR/EN, themes)
assets/       characters, backgrounds, fx, fonts (OFL), brand, voices catalog
installer/    install.bat, install.sh
tests/        run_checks.py (offline checks)
docs/         SPEC, QUALITY gates, security audit, VOICES, images
```

Scenes are drawn as SVG per frame and rasterized with ImageMagick+librsvg when available, otherwise with resvg (a pip package, so Windows needs nothing extra). FFmpeg assembles clips, transitions, audio and grading.

Run the checks: `python tests/run_checks.py`

## Roadmap

- Neural 3D / realistic character styles (needs a GPU, planned as an optional local Stable Diffusion plugin).
- XTTS v2 / Supertonic voices (license and hardware review pending).
- Freehand brush in the image tool.
- Code-signed Windows installer and a VirusTotal scan from a packaging machine.

## Contributing

Issues and pull requests are welcome. Keep the interface fully translatable (Arabic key text goes in `ui/i18n.py`), keep projects portable, and run `python tests/run_checks.py` before opening a PR.

## License and notices

EL_sen is MIT licensed ([LICENSE](LICENSE)). Bundled fonts are under the SIL Open Font License. Third-party components and the voice-service note are in [THIRD_PARTY.md](THIRD_PARTY.md). Online edge voices use Microsoft's public voice service: fine for personal use, for commercial publishing use an official Azure Speech account or the offline voice.
