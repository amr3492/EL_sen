@echo off
chcp 65001 >nul
cd /d "%~dp0\.."
echo === EL_sen Story Studio - Install / التثبيت ===
set PY=
py -3.13 --version >nul 2>&1 && set PY=py -3.13
if not defined PY py -3.12 --version >nul 2>&1 && set PY=py -3.12
if not defined PY py -3.11 --version >nul 2>&1 && set PY=py -3.11
if not defined PY (
  echo Python 3.11 or newer is required: https://www.python.org / مطلوب Python 3.11 او احدث
  exit /b 1
)
echo 1/5 Python ready / Python جاهز
where ffmpeg >nul 2>&1 || (echo Install ffmpeg from ffmpeg.org and add it to PATH / ثبت ffmpeg واضفه للـPATH & exit /b 1)
echo 2/5 ffmpeg found / ffmpeg موجود
%PY% -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install --quiet --upgrade pip
echo 3/5 Virtual environment ready / البيئة الافتراضية جاهزة
pip install --quiet -r requirements.txt
echo 4/5 Core libraries installed / مكتبات النواة مثبتة
pip install --quiet -r requirements-ml.txt || echo Note: optional ML add-ons not finished; install later: pip install -r requirements-ml.txt / تنبيه: اضافات ML لم تكتمل
python -c "import sys; sys.path.insert(0,'.'); from core.project import Scene, Actor; from core.scenes.engine import scene_to_svg; svg=scene_to_svg(Scene(id='t', background='oasis', time_of_day='sunset', weather='rain', actors=[Actor(character='donkey', x=0.5, y=0.8, scale=0.6)], duration=1.0), 540, 960, 0.0); assert 'leg-fl' in svg; print('5/5 Self-test passed / اختبار ذاتي ناجح')"
REM Desktop shortcut with the EL_sen icon / اختصار على سطح المكتب
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\EL_sen.lnk'); $s.TargetPath='%CD%\EL_sen.bat'; $s.WorkingDirectory='%CD%'; $s.IconLocation='%CD%\assets\brand\logo.ico'; $s.Save()" && echo Desktop shortcut created / تم إنشاء اختصار EL_sen على سطح المكتب
echo === Done. Double-click EL_sen on your Desktop / تم. اضغط مرتين على EL_sen من سطح المكتب ===
