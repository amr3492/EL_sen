"""أصوات الجو (مطر، ريح، رعد…) تُولَّد أوفلاين بـ ffmpeg من ضوضاء وإشارات؛ بدون تحميل ولا حقوق."""
from __future__ import annotations

import subprocess
from pathlib import Path

# كل وصفة: (مدخلات lavfi, سلسلة فلاتر). المدة تُمرَّر بـ -t.
_RECIPES = {
    "rain": ("anoisesrc=c=white:r=44100:a=0.9", "highpass=f=900,lowpass=f=9500,tremolo=f=11:d=0.25,volume=0.55"),
    "storm": ("anoisesrc=c=white:r=44100:a=0.9", "highpass=f=700,lowpass=f=8000,tremolo=f=7:d=0.3,volume=0.7"),
    "windy": ("anoisesrc=c=pink:r=44100:a=0.9", "bandpass=f=500:w=400,tremolo=f=0.35:d=0.7,volume=1.4"),
    "sandstorm": ("anoisesrc=c=white:r=44100:a=0.9", "bandpass=f=1200:w=1500,tremolo=f=0.5:d=0.5,volume=0.9"),
    "snow": ("anoisesrc=c=brown:r=44100:a=0.6", "lowpass=f=420,tremolo=f=0.2:d=0.6,volume=0.8"),
    "cold": ("anoisesrc=c=pink:r=44100:a=0.5", "bandpass=f=350:w=250,tremolo=f=0.25:d=0.6,volume=0.8"),
    "fog": ("anoisesrc=c=brown:r=44100:a=0.5", "lowpass=f=260,volume=0.7"),
    "cloudy": ("anoisesrc=c=pink:r=44100:a=0.4", "bandpass=f=400:w=300,tremolo=f=0.15:d=0.5,volume=0.6"),
    # صراصير الحر: نغمة عالية بتقطيع سريع
    "hot": ("aevalsrc=0.30*sin(2*PI*4300*t)*gt(sin(2*PI*38*t)\\,0.1)*(0.6+0.4*sin(2*PI*0.7*t)):s=44100", "lowpass=f=6000,volume=0.55"),
    # زقزقة خفيفة: نغمات صاعدة متقطعة
    "sunny": ("aevalsrc=0.25*sin(2*PI*(2600+900*sin(2*PI*5*t))*t)*gt(sin(2*PI*0.6*t)\\,0.82)+0.18*sin(2*PI*(3300+700*sin(2*PI*8*t))*t)*gt(sin(2*PI*0.37*t+1)\\,0.85):s=44100", "volume=0.8"),
}
_RECIPES["storm_thunder"] = ("aevalsrc=(random(0)*2-1)*pow(max(0\\,sin(2*PI*t/6.5))\\,24):s=44100", "lowpass=f=150,volume=14")


def supported() -> list[str]:
    return [k for k in _RECIPES if k != "storm_thunder"]


def make(weather: str, out: Path, seconds: float) -> Path | None:
    """يولّد ملف wav لصوت الطقس بالمدة المطلوبة، أو None لو الطقس بلا صوت."""
    if weather not in _RECIPES:
        return None
    out = Path(out)
    src, fl = _RECIPES[weather]

    def run(src_, fl_, dst):
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", src_, "-t", f"{seconds:.2f}", "-af", fl_ + ",loudnorm=I=-24:TP=-3:LRA=7,afade=t=in:d=0.4,afade=t=out:st=%.2f:d=0.4" % max(seconds - 0.4, 0), "-ac", "1", "-ar", "44100", str(dst)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(r.stderr[-400:])
    run(src, fl, out)
    if weather == "storm":
        th = out.with_name(out.stem + "_th.wav")
        run(*_RECIPES["storm_thunder"], th)
        mixed = out.with_name(out.stem + "_mix.wav")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(out), "-i", str(th), "-filter_complex",
                        "amix=inputs=2:duration=first:normalize=0", str(mixed)], check=True)
        mixed.replace(out)
    return out
