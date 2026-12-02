@echo off
REM EL_sen — تشغيل البرنامج
cd /d "%~dp0"
if exist .venv\Scripts\activate.bat call .venv\Scripts\activate.bat
python ui\app.py
