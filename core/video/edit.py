"""عدة تعديل الفيديو: قص/دمج/سرعة/نصوص/فلاتر/مقاسات/مزج موسيقى — كلها ffmpeg أوفلاين."""
from __future__ import annotations

import subprocess
from pathlib import Path


def _run(cmd: list[str]) -> None:
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"فشل الأمر: {cmd[0]}\n{r.stderr[-600:]}")


def trim(src: str | Path, dst: str | Path, start: float, end: float) -> Path:
    _run(["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-to", f"{end:.3f}",
          "-i", str(src), "-c", "copy", "-y", str(dst)])
    return Path(dst)


def merge(parts: list[str | Path], dst: str | Path) -> Path:
    lst = Path(dst).with_suffix(".txt")
    lst.write_text("".join(f"file '{Path(p).resolve()}'\n" for p in parts), encoding="utf-8")
    _run(["ffmpeg", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
          "-c", "copy", "-y", str(dst)])
    lst.unlink()
    return Path(dst)


def change_speed(src: str | Path, dst: str | Path, factor: float) -> Path:
    """سرعة الفيديو (0.5..4) مع ضبط الصوت تلقائيا."""
    f = min(max(factor, 0.25), 4.0)
    vchain = f"setpts={1 / f:.6f}*PTS"
    achain = f"atempo={f}" if f <= 2.0 else f"atempo=2.0,atempo={f / 2}"
    _run(["ffmpeg", "-v", "error", "-i", str(src), "-vf", vchain, "-af", achain,
          "-c:v", "libx264", "-pix_fmt", "yuv420p", "-y", str(dst)])
    return Path(dst)


def add_text(src: str | Path, dst: str | Path, text: str, position: str = "bottom",
             size_ratio: float = 0.05, color: str = "white") -> Path:
    """نص عربي RTL محروق على الفيديو (bottom/center/top)."""
    y = {"bottom": "h-text_h-h*0.07", "center": "(h-text_h)/2", "top": "h*0.06"}.get(position, "h-text_h-h*0.07")
    esc = text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
    vf = (f"drawtext=font='Noto Sans Arabic':text='\u200f{esc}':"
          f"fontsize=h*{size_ratio}:fontcolor={color}:borderw=3:bordercolor=black@0.6:"
          f"x=(w-text_w)/2:y={y}")
    _run(["ffmpeg", "-v", "error", "-i", str(src), "-vf", vf,
          "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "copy", "-y", str(dst)])
    return Path(dst)


FILTERS = {
    "sharpen": "unsharp=5:5:0.6",
    "soft": "gblur=sigma=1.2",
    "vivid": "eq=saturation=1.3:contrast=1.05",
    "bw": "hue=s=0",
    "warm": "colorbalance=rm=0.08:gm=0.03:bm=-0.05",
    "cool": "colorbalance=bm=0.08:gm=0.02:rm=-0.05",
}


def apply_filter(src: str | Path, dst: str | Path, name: str) -> Path:
    vf = FILTERS.get(name)
    if not vf:
        raise ValueError(f"فلتر غير معروف: {name} — المتاح: {list(FILTERS)}")
    _run(["ffmpeg", "-v", "error", "-i", str(src), "-vf", vf,
          "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "copy", "-y", str(dst)])
    return Path(dst)


def resize_video(src: str | Path, dst: str | Path, width: int, height: int) -> Path:
    """تغيير المقاس مع قص مركزي للحفاظ على الملء."""
    vf = f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height}"
    _run(["ffmpeg", "-v", "error", "-i", str(src), "-vf", vf,
          "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "copy", "-y", str(dst)])
    return Path(dst)


def has_audio(src: str | Path) -> bool:
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a",
                        "-show_entries", "stream=index", "-of", "csv=p=0", str(src)],
                       capture_output=True, text=True)
    return bool(r.stdout.strip())


def mix_music(src: str | Path, music: str | Path, dst: str | Path, level: float = 0.18) -> Path:
    """مزج موسيقى خلفية على فيديو (مع بقاء صوته الأصلي لو موجود)."""
    if has_audio(src):
        flt = (f"[1:a]volume={level}[m];"
               "[0:a][m]amix=inputs=2:normalize=0[a]")
        _run(["ffmpeg", "-v", "error", "-i", str(src), "-stream_loop", "-1", "-i", str(music),
              "-filter_complex", flt, "-map", "0:v", "-map", "[a]", "-shortest",
              "-c:v", "copy", "-y", str(dst)])
    else:
        _run(["ffmpeg", "-v", "error", "-i", str(src), "-stream_loop", "-1", "-i", str(music),
              "-map", "0:v", "-map", "1:a", f"-c:a", "aac", "-shortest",
              "-c:v", "copy", "-y", str(dst)])
    return Path(dst)
