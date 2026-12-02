"""اكتشاف العتاد تلقائيا واختيار الأحجام المناسبة (متطلب 13: يعمل على أي جهاز)."""
from __future__ import annotations

import os
import shutil
import subprocess


def detect() -> dict:
    """يعيد مواصفات الجهاز: أنوية، ذاكرة، وجود GPU."""
    cpus = os.cpu_count() or 2
    ram_gb = 0.0
    try:
        for line in open("/proc/meminfo"):
            if line.startswith("MemTotal"):
                ram_gb = int(line.split()[1]) / 1e6
                break
    except OSError:
        pass
    gpu = False
    if shutil.which("nvidia-smi"):
        gpu = subprocess.run(["nvidia-smi"], capture_output=True).returncode == 0
    elif os.path.exists("/dev/dri"):
        gpu = True
    return {"cpus": cpus, "ram_gb": round(ram_gb, 1), "gpu": gpu}


def whisper_model() -> str:
    """حجم نموذج التعرف الصوتي حسب الإمكانيات: خفيف/متوازن/أعلى جودة.
    يمكن فرضه يدويا بمتغير البيئة STUDIO_WHISPER_MODEL."""
    forced = os.environ.get("STUDIO_WHISPER_MODEL")
    if forced:
        return forced
    d = detect()
    if d["gpu"] or d["ram_gb"] >= 16:
        return "small"
    if d["ram_gb"] >= 6:
        return "base"
    return "tiny"


def render_workers() -> int:
    """عدد خيوط رسم الإطارات حسب الأنوية المتاحة.
    يمكن فرضه يدويا بمتغير البيئة STUDIO_RENDER_WORKERS."""
    forced = os.environ.get("STUDIO_RENDER_WORKERS")
    if forced:
        return max(1, int(forced))
    return max(2, min((os.cpu_count() or 4), 12))
