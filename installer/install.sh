#!/usr/bin/env bash
# EL_sen — مثبّت لينكس/ماك
set -euo pipefail
cd "$(dirname "$0")/.."
echo "=== EL_sen Story Studio — Install / التثبيت ==="
# 1) Python 3.11+
PY=$(command -v python3.13 || command -v python3.12 || command -v python3.11 || true)
if [ -z "$PY" ]; then echo "Python 3.11+ is required (python.org) / مطلوب Python 3.11 أو أحدث"; exit 1; fi
echo "1/5 Python: $($PY --version) / جاهز"
# 2) أدوات النظام: ffmpeg + ImageMagick
for tool in ffmpeg; do
  command -v $tool >/dev/null || { echo "Install $tool first (sudo apt install ffmpeg / brew install ffmpeg) / ثبّت $tool أولا"; exit 1; }
done
echo "2/5 ffmpeg found / ffmpeg موجود"
# 3) بيئة افتراضية نظيفة
$PY -m venv .venv
. .venv/bin/activate
pip install --quiet --upgrade pip
echo "3/5 Virtual environment ready / البيئة الافتراضية جاهزة"
# 4) المتطلبات المثبتة بالنسخ
pip install --quiet -r requirements.txt
echo "4/5 Core libraries installed / مكتبات النواة مثبتة"
pip install --quiet -r requirements-ml.txt || echo "Note: optional ML add-ons not finished; install later: pip install -r requirements-ml.txt / تنبيه: إضافات ML لم تكتمل"
# 5) اختبار ذاتي: رندر إطار تجريبي أوفلاين
python - <<'PY'
import sys; sys.path.insert(0, ".")
from core.project import Scene, Actor
from core.scenes.engine import scene_to_svg
svg = scene_to_svg(Scene(id="t", background="oasis", time_of_day="sunset", weather="rain",
                   actors=[Actor(character="donkey", x=0.5, y=0.8, scale=0.6)], duration=1.0), 540, 960, 0.0)
assert "<svg" in svg and "leg-fl" in svg
print("5/5 Self-test passed / اختبار ذاتي ناجح")
PY
echo "=== Done. Run: bash EL_sen.sh / تم التثبيت. شغّل: bash EL_sen.sh ==="
