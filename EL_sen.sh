#!/usr/bin/env bash
# EL_sen — تشغيل البرنامج
cd "$(dirname "$0")"
[ -f .venv/bin/activate ] && . .venv/bin/activate
python ui/app.py
