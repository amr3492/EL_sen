"""استوديو الصوت: قص ولصق وتحسين وخلط وعزل صوت.

كل العمليات ffmpeg أوفلاين بالكامل. عزل الصوت عن الموسيقى يفضّل Demucs
(تعلم عميق مفتوح المصدر) لو متاح، ورجعة احتياطية بفلتر استخراج القناة الوسطى.
"""
from __future__ import annotations

import shutil
import sys
import subprocess
from pathlib import Path


def _run(cmd: list[str]) -> None:
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"فشل الأمر: {' '.join(cmd[:2])}\n{p.stderr[-600:]}")


def duration(path: str | Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)], capture_output=True, text=True).stdout.strip()
    return float(out or 0)


def cut(src: str | Path, dst: str | Path, start: float, end: float) -> Path:
    """قص مقطع من start إلى end (ثواني)."""
    _run(["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-to", f"{end:.3f}",
          "-i", str(src), "-c", "copy", "-y", str(dst)])
    return Path(dst)


def concat(parts: list[str | Path], dst: str | Path) -> Path:
    """لصق مقاطع ورا بعض."""
    lst = Path(dst).with_suffix(".txt")
    lst.write_text("".join(f"file '{Path(p).resolve()}'\n" for p in parts), encoding="utf-8")
    _run(["ffmpeg", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
          "-c", "copy", "-y", str(dst)])
    lst.unlink()
    return Path(dst)


def enhance(src: str | Path, dst: str | Path) -> Path:
    """تحسين: تنقية من الضوضاء + ضبط ضجيج موحد (بثّ) + معادل صوت بشري."""
    _run(["ffmpeg", "-v", "error", "-i", str(src), "-af",
          "afftdn=nf=-25,highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=11", "-y", str(dst)])
    return Path(dst)


def mix_voice_music(voice: str | Path, music: str | Path, dst: str | Path,
                    music_level: float = 0.18, duck: bool = True) -> Path:
    """خلط تعليق صوتي فوق موسيقى خلفية مع خفض الموسيقى تلقائيا وقت الكلام (ducking)."""
    flt = (
        f"[1:a]volume={music_level}[m];"
        + ("[m][0:a]sidechaincompress=threshold=0.02:ratio=8:attack=40:release=600[mix];"
           "[0:a][mix]amix=inputs=2:normalize=0[out]" if duck
           else "[0:a][m]amix=inputs=2:normalize=0[out]")
    )
    _run(["ffmpeg", "-v", "error", "-i", str(voice), "-stream_loop", "-1", "-i", str(music),
          "-filter_complex", flt, "-map", "[out]", "-shortest", "-y", str(dst)])
    return Path(dst)


def fade(src: str | Path, dst: str | Path, fade_in: float = 0.0, fade_out: float = 0.0) -> Path:
    """فيد دخول/خروج بالثواني."""
    dur = duration(src)
    af = []
    if fade_in > 0:
        af.append(f"afade=t=in:st=0:d={fade_in}")
    if fade_out > 0:
        af.append(f"afade=t=out:st={max(dur - fade_out, 0):.3f}:d={fade_out}")
    _run(["ffmpeg", "-v", "error", "-i", str(src), "-af", ",".join(af) or "anull", "-y", str(dst)])
    return Path(dst)


def equalizer(src: str | Path, dst: str | Path, bass: float = 0.0, mid: float = 0.0, treble: float = 0.0) -> Path:
    """إيكولايزر ثلاثي النطاقات بالديسيبل (-20..20)."""
    af = (f"bass=g={bass},equalizer=f=1000:t=q:w=1.2:g={mid},treble=g={treble}")
    _run(["ffmpeg", "-v", "error", "-i", str(src), "-af", af, "-y", str(dst)])
    return Path(dst)


def compress(src: str | Path, dst: str | Path, threshold_db: float = -20.0, ratio: float = 4.0) -> Path:
    """ضاغط ديناميكي: يوحّد الفروق بين الهمس والصوت العالي."""
    t = 10 ** (threshold_db / 20)
    af = f"acompressor=threshold={t:.4f}:ratio={ratio}:attack=8:release=120:makeup=2"
    _run(["ffmpeg", "-v", "error", "-i", str(src), "-af", af, "-y", str(dst)])
    return Path(dst)


def speed_pitch(src: str | Path, dst: str | Path, speed: float = 1.0, semitones: float = 0.0) -> Path:
    """سرعة (0.5..2) ونبرة بالنصف نغمات (-12..12) مع الحفاظ على الوضوح."""
    af = []
    if abs(speed - 1.0) > 1e-3:
        s = min(max(speed, 0.5), 2.0)
        af.append(f"atempo={s}")
    if abs(semitones) > 1e-3:
        import math
        r = 2 ** (semitones / 12)
        af.append(f"asetrate=44100*{r:.6f},aresample=44100,atempo={1 / r:.6f}")
    _run(["ffmpeg", "-v", "error", "-i", str(src), "-af", ",".join(af) or "anull", "-y", str(dst)])
    return Path(dst)


def isolate_vocals(src: str | Path, out_dir: str | Path) -> tuple[Path, Path]:
    """يفصل الصوت عن الموسيقى. يعيد (vocals, accompaniment).

    Demucs لو متاح (htdemucs أوفلاين بعد أول تحميل للنموذج)، وإلا رجعة احتياطية
    بفلتر إزالة القناة الوسطى/استخراجها — أضعف لكنه يعمل بلا نماذج.
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    import importlib.util
    demucs_cmd = None
    if shutil.which("demucs"):
        demucs_cmd = [shutil.which("demucs")]
    elif importlib.util.find_spec("demucs"):
        demucs_cmd = [sys.executable, "-m", "demucs"]
    if demucs_cmd:
        _run([*demucs_cmd, "--two-stems=vocals", "-o", str(out_dir), str(src)])
        stem = out_dir / "htdemucs" / Path(src).stem
        return stem / "vocals.wav", stem / "no_vocals.wav"
    vocals = out_dir / f"{Path(src).stem}_vocals.wav"
    music = out_dir / f"{Path(src).stem}_music.wav"
    # الرجعة الاحتياطية: الصوت الغنائي عادة في المنتصف — استخراجه وعكسه
    _run(["ffmpeg", "-v", "error", "-i", str(src), "-af",
          "pan=stereo|c0=0.5*c0+0.5*c1|c1=0.5*c0+0.5*c1", "-y", str(vocals)])
    _run(["ffmpeg", "-v", "error", "-i", str(src), "-af",
          "pan=stereo|c0=c0-0.5*c1|c1=c1-0.5*c0", "-y", str(music)])
    return vocals, music
