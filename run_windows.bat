@echo off
setlocal
if not exist .env (
  echo Missing .env. Copy .env.example to .env and edit your MySQL settings.
  pause
  exit /b 1
)
if not exist .venv py -m venv .venv
call .venv\Scripts\activate.bat
py -m pip install --upgrade pip
pip install -r requirements.txt
py app.py
