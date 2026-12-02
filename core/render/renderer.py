"""خط رندر الفيديو: مشهد -> إطارات SVG -> PNG -> mp4، ثم دمج المشاهد بانتقالات ffmpeg.

كل خطوة تُختبر أثناء الكتابة. الاعتماديات: ImageMagick (magick) و ffmpeg.
"""
from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

from ..audio import ambience, captions, tts
from ..project import Project, Scene
from ..scenes.engine import scene_to_svg

XFADE = {"fade": "fade", "smart": "fade", "dissolve": "dissolve", "slide": "slideleft",
         "wipe": "wipeleft", "iris": "circleopen", "fade_black": "fadeblack", "cut": None}


def _run(cmd: list[str]) -> None:
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"فشل الأمر: {cmd[0]}\n{r.stderr[-800:]}")


def _render_clip_scene(scene: Scene, width: int, height: int, fps: int, out_dir: Path) -> Path:
    """مشهد صورته مقطع خارجي: يُقص/يُكرّر لمدة المشهد ويُكيَّف على الكادر."""
    dur = scene.duration or 4.0
    out = out_dir / f"scene_{scene.id}.mp4"
    vf = (f"scale={width}:{height}:force_original_aspect_ratio=increase,"
          f"crop={width}:{height},fps={fps},setsar=1")
    _run([
        "ffmpeg", "-y", "-stream_loop", "-1", "-i", scene.clip,
        "-t", f"{dur:.2f}", "-vf", vf, "-an",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out),
    ])
    return out


_FONTS_DIR = Path(__file__).resolve().parent.parent.parent / "assets" / "fonts"


_MAGICK_RSVG: bool | None = None


def _magick_has_rsvg() -> bool:
    """ImageMagick أسرع لو معاه librsvg (لينكس/ماك عادة)؛ نسخة ويندوز الرسمية غالبا بدونه فنستخدم resvg."""
    global _MAGICK_RSVG
    if _MAGICK_RSVG is None:
        try:
            out = subprocess.run(["magick", "-list", "format"], capture_output=True, text=True, timeout=30).stdout
            _MAGICK_RSVG = "RSVG" in out
        except Exception:
            _MAGICK_RSVG = False
    return _MAGICK_RSVG


def rasterize(svg: Path, png: Path) -> None:
    """SVG -> PNG بجودة موحدة على كل الأنظمة: ImageMagick+librsvg لو متاح، وإلا resvg (pip)."""
    if _magick_has_rsvg():
        _run(["magick", str(svg), str(png)])
        return
    import resvg_py
    data = resvg_py.svg_to_bytes(svg_path=str(svg), font_dirs=[str(_FONTS_DIR)])
    Path(png).write_bytes(bytes(data))


def render_scene(scene: Scene, width: int, height: int, fps: int, out_dir: Path, faceless: bool = False) -> Path:
    """يرندر مشهدا واحدا إلى mp4 صامت ويعيد مساره. لو للمشهد مقطع خارجي يُستخدم بدل الرسم."""
    if scene.clip:
        return _render_clip_scene(scene, width, height, fps, out_dir)
    frames = out_dir / f"frames_{scene.id}"
    frames.mkdir(parents=True, exist_ok=True)
    dur = scene.duration or 4.0
    n = max(int(dur * fps), 1)

    def one(i: int) -> None:
        t = i / max(n - 1, 1)
        svg = frames / f"f{i:04d}.svg"
        svg.write_text(scene_to_svg(scene, width, height, t, faceless=faceless), encoding="utf-8")
        rasterize(svg, svg.with_suffix(".png"))
        svg.unlink()

    from concurrent.futures import ThreadPoolExecutor
    from ..hardware import render_workers
    with ThreadPoolExecutor(max_workers=render_workers()) as ex:
        list(ex.map(one, range(n)))
    out = out_dir / f"scene_{scene.id}.mp4"
    _run([
        "ffmpeg", "-y", "-framerate", str(fps), "-i", str(frames / "f%04d.png"),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(fps), str(out),
    ])
    shutil.rmtree(frames)
    return out


def concat_scenes(clips: list[Path], audios: list[Path | None], scenes: list[Scene], out: Path, fps: int) -> Path:
    """يدمج مقاطع المشاهد مع انتقالات xfade للفيديو و acrossfade للصوت.

    audios[i] هو تعليق المشهد i (أو None = صمت). الصمت يُولّد من anullsrc.
    """
    cmd = ["ffmpeg", "-y"]
    for c in clips:
        cmd += ["-i", str(c)]
    for a in audios:
        if a:
            cmd += ["-i", str(a)]
    n = len(clips)
    audio_idx = {}
    next_i = n
    for i, a in enumerate(audios):
        if a:
            audio_idx[i] = next_i
            next_i += 1
    # تجهيز مصادر الصوت لكل مشهد (تعليق أو صمت بطول المشهد)
    parts = []
    for i in range(n):
        dur = scenes[i].duration or 4.0
        if i in audio_idx:
            parts.append(f"[{audio_idx[i]}:a]apad=whole_dur={dur}[a{i}]")
        else:
            parts.append(f"anullsrc=r=44100:cl=stereo,atrim=duration={dur}[a{i}]")
    if n == 1:
        cmd += ["-filter_complex", ";".join(parts), "-map", "0:v", "-map", "[a0]",
                "-c:v", "copy", "-c:a", "aac", "-shortest", str(out)]
        _run(cmd)
        return out
    vlabel, alabel, offset = "[0:v]", "[a0]", 0.0
    for i in range(1, n):
        dur_prev = scenes[i - 1].duration or 4.0
        xf = XFADE.get(scenes[i].transition, "fade")
        vnew, anew = f"[v{i}]", f"[x{i}]"
        if xf:
            xdur = 0.6
            offset += dur_prev - xdur
            parts.append(f"{vlabel}[{i}:v]xfade=transition={xf}:duration={xdur}:offset={offset:.2f}{vnew}")
            parts.append(f"{alabel}[a{i}]acrossfade=d={xdur}[x{i}]")
        else:
            offset += dur_prev
            parts.append(f"{vlabel}[{i}:v]concat=n=2:v=1{vnew}")
            parts.append(f"{alabel}[a{i}]concat=n=2:v=0:a=1{anew}")
        vlabel, alabel = vnew, anew
    cmd += ["-filter_complex", ";".join(parts), "-map", vlabel, "-map", alabel,
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(fps), "-c:a", "aac", str(out)]
    _run(cmd)
    return out


_GLOW = ("split[a][b];[a]scale=iw/4:ih/4,gblur=sigma=4,scale=iw*4:ih*4[soft];"
         "[b][soft]blend=all_mode=screen:all_opacity=0.12,")

# وصفة معالجة لكل ستايل تصوير
GRADES = {
    "none": "null",
    "cinematic": _GLOW + "colorbalance=rs=0.02:bs=0.04:rm=0.01:bm=0.015:rh=0.03:bh=-0.02,"
        "curves=master='0/0.01 0.5/0.51 1/0.99',eq=saturation=1.1,noise=alls=3.5:allf=t,vignette=PI/4.6",
    "cartoon": "eq=saturation=1.35:contrast=1.06,unsharp=5:5:0.4,vignette=PI/5",
    "documentary": "eq=saturation=0.85:contrast=1.02,noise=alls=2:allf=t",
    "hakawati": _GLOW + "colorbalance=rm=0.06:gm=0.03:bm=-0.05:rh=0.05:bh=-0.04,"
        "eq=saturation=1.12:brightness=0.015,vignette=PI/4.8",
    "night_drama": _GLOW + "colorbalance=bs=0.06:bm=0.03,"
        "eq=brightness=-0.05:contrast=1.18:saturation=0.92,vignette=PI/4.2",
    "custom": _GLOW + "colorbalance=rs=0.02:bs=0.04:rm=0.01:bm=0.015:rh=0.03:bh=-0.02,"
        "curves=master='0/0.01 0.5/0.51 1/0.99',eq=saturation=1.1,noise=alls=3.5:allf=t,vignette=PI/4.6",
}


def grade_video(src: Path, out: Path, fps: int, ass: Path | None = None, style: str = "cinematic") -> Path:
    """تمريرة أخيرة: حرق الكابشن (manifest صور شفافة) ثم المعالجة اللونية حسب ستايل التصوير."""
    import json
    grade = GRADES.get(style, GRADES["cinematic"])
    cmd = ["ffmpeg", "-y", "-i", str(src)]
    if ass and str(ass).endswith(".json"):
        items = json.loads(Path(ass).read_text(encoding="utf-8"))
        for it in items:
            cmd += ["-i", it["png"]]
        chain, last = [], "0:v"
        for i, it in enumerate(items, 1):
            nxt = f"v{i}"
            chain.append(f"[{last}][{i}:v]overlay={it['x']}:{it['y']}:enable='between(t,{it['start']},{it['end']})'[{nxt}]")
            last = nxt
        chain.append(f"[{last}]{grade}[vout]")
        cmd += ["-filter_complex", ";".join(chain), "-map", "[vout]", "-map", "0:a?"]
    else:
        cmd += ["-vf", grade]
    cmd += ["-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(fps), "-c:a", "copy", str(out)]
    _run(cmd)
    return out


def scene_audio_with_ambience(scene: Scene, narr: Path | None, tmp: Path) -> Path | None:
    """صوت المشهد: التعليق + صوت الجو المطابق للطقس (يُولَّد أوفلاين) لو مفعّل."""
    w = getattr(scene, "weather", "clear")
    if not (getattr(scene, "ambient", True) and w in ambience.supported()):
        return narr
    amb = ambience.make(w, Path(tmp) / f"amb_{scene.id}.wav", scene.duration or 4.0)
    if not narr:
        return amb
    mixed = Path(tmp) / f"mixamb_{scene.id}.wav"
    _run(["ffmpeg", "-y", "-i", str(narr), "-i", str(amb), "-filter_complex",
          "[1:a]volume=0.35[b];[0:a]aresample=44100[a];[a][b]amix=inputs=2:duration=first:normalize=0", str(mixed)])
    return mixed


def render_project(project: Project, out_path: str | Path, scale: float = 1.0, voice: str | Path | None = None, grade: bool = True) -> Path:
    """يرندر المشروع كاملا: تعليق صوتي (إن وُجد نص) يحدد مدة كل مشهد، ثم الفيديو والانتقالات."""
    base_w, base_h = project.resolution
    width, height = int(base_w * scale), int(base_h * scale)
    width -= width % 2
    height -= height % 2
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        audios: list[Path | None] = []
        cap_words: list[tuple[Scene, list[dict]]] = []
        for s in project.scenes:
            if s.narration.strip():
                wav = tts.synthesize(s.narration, tdp / f"narr_{s.id}.wav", engine=(voice or project.voice.engine), voice=(project.voice.voice if not voice else tts.DEFAULT_VOICE))
                # مدة المشهد تتبع طول التعليق + لحظة سماح
                if s.duration is None or s.duration < tts.duration(wav):
                    s.duration = tts.duration(wav) + 0.5
                audios.append(wav)
                if project.caption.enabled:
                    words = captions.timed_words(s.narration, wav)
                    cap_words.append((s, words))
            else:
                s.duration = s.duration or 4.0
                audios.append(None)
        for i, s in enumerate(project.scenes):
            audios[i] = scene_audio_with_ambience(s, audios[i], tdp)
        clips = [render_scene(s, width, height, project.fps, tdp, faceless=project.faceless) for s in project.scenes]
        # توقيت عالمي للكابشن: نفس حساب إزاحات الدمج
        ass_path = None
        if cap_words:
            starts = {}
            off = 0.0
            for i, s in enumerate(project.scenes):
                starts[s.id] = off
                xdur = 0.6 if i + 1 < len(project.scenes) and XFADE.get(project.scenes[i + 1].transition, "fade") else 0.0
                off += (s.duration or 4.0) - xdur
            all_words = []
            for s, words in cap_words:
                for w in words:
                    all_words.append({**w, "start": w["start"] + starts[s.id], "end": w["end"] + starts[s.id]})
            ass_path = captions.to_overlays(all_words, width, height, tdp / "caps", style=project.caption)
        if grade:
            raw = tdp / "merged.mp4"
            concat_scenes(clips, audios, project.scenes, raw, project.fps)
            grade_video(raw, out, project.fps, ass_path, style=project.style)
        else:
            concat_scenes(clips, audios, project.scenes, out, project.fps)
    return out
