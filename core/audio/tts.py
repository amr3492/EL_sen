"""طبقة تحويل النص إلى كلام.

محركان:
- edge: أصوات مايكروسوفت العصبية (افتراضي: ar-EG-SalmaNeural / ar-EG-ShakirNeural) — أونلاين، مجاني، بلا حساب.
- piper: محلي أوفلاين 100% (ar_JO kareem) — احتياطي تلقائي لو الشبكة فشلت.
"""
from __future__ import annotations

import os
import subprocess
import sys
import urllib.request
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent.parent / "assets"
DEFAULT_VOICE = "ar-EG-SalmaNeural"
PIPER_VOICE = Path.home() / ".cache" / "el_sen" / "voices" / "ar_JO-kareem-medium.onnx"
PIPER_URL = "https://huggingface.co/rhasspy/piper-voices/resolve/main/ar/ar_JO/kareem/medium/"
# أوامر عبر مفسّر بايثون الحالي: تشتغل على ويندوز/لينكس/ماك بنفس الطريقة (بدون مسارات ثابتة)
PIPER = [sys.executable, "-m", "piper"]
EDGE = [sys.executable, "-m", "edge_tts"]


def ensure_default_piper() -> Path:
    """أول استخدام: ينزّل صوت بايبر الأوفلاين (~63MB) من مصدره الرسمي مرة واحدة ثم يعمل بدون إنترنت."""
    PIPER_VOICE.parent.mkdir(parents=True, exist_ok=True)
    for name in (PIPER_VOICE.name + ".json", PIPER_VOICE.name):
        dst = PIPER_VOICE.parent / name
        if not dst.exists():
            tmp = dst.with_suffix(dst.suffix + ".part")
            urllib.request.urlretrieve(PIPER_URL + name, tmp)
            tmp.replace(dst)
    return PIPER_VOICE


def _synth_edge(text: str, out: Path, voice: str) -> None:
    r = subprocess.run(
        [*EDGE, "--voice", voice, "--text", text, "--write-media", str(out)],
        capture_output=True, text=True, timeout=120,
    )
    if r.returncode != 0 or not out.exists():
        raise RuntimeError(r.stderr[-300:])


def _synth_piper(text: str, out: Path, voice: str | Path) -> None:
    if not str(voice).endswith(".onnx"):
        ensure_default_piper()
    model = str(voice) if str(voice).endswith(".onnx") else str(PIPER_VOICE)
    r = subprocess.run(
        [*PIPER, "--model", model, "--output_file", str(out)],
        input=text, capture_output=True, text=True,
    )
    if r.returncode != 0 or not out.exists():
        raise RuntimeError(f"فشل توليد الصوت: {r.stderr[-400:]}")


def synthesize(text: str, out_path: str | Path, engine: str = "edge",
               voice: str = DEFAULT_VOICE) -> Path:
    """يحوّل نصا عربيا إلى ملف صوتي ويعيد مساره. يقع على بايبر تلقائيا لو فشل edge."""
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    if engine == "piper":
        _synth_piper(text, out, voice)
        return out
    try:
        _synth_edge(text, out, voice)
    except Exception:
        # أوفلاين أو فشل الشبكة: احتياطي بايبر
        _synth_piper(text, out, PIPER_VOICE)
    return out


def duration(audio: str | Path) -> float:
    """مدة ملف صوتي بالثواني."""
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(audio)],
        capture_output=True, text=True,
    )
    return float(r.stdout.strip())


def ensure_piper_voice(voice_id: str, cache: Path | None = None) -> Path:
    """ينزّل نموذج Piper من الكتالوج عند أول استخدام (مجاني، مرة واحدة) ويعيد مساره."""
    import json as _json
    import urllib.request
    cache = cache or Path.home() / ".cache" / "story-studio" / "voices"
    cache.mkdir(parents=True, exist_ok=True)
    key = voice_id.split(":", 1)[-1]
    model = cache / f"{key}.onnx"
    cfg = cache / f"{key}.onnx.json"
    if model.exists() and cfg.exists():
        return model
    catalog = _json.loads((Path(__file__).resolve().parent.parent.parent / "assets/voices/catalog.json").read_text(encoding="utf-8"))
    entry = next((v for v in catalog["voices"] if v["id"] == voice_id), None)
    if not entry or not entry.get("download"):
        raise ValueError(f"صوت Piper غير معروف: {voice_id}")
    urllib.request.urlretrieve(entry["download"], model)
    urllib.request.urlretrieve(entry["download"] + ".json", cfg)
    return model
