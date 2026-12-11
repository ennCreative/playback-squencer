@echo off
cd /d "%~dp0"
if not exist .venv (
  echo Membuat virtual environment Python...
  py -3.11 -m venv .venv 2>nul || py -3.10 -m venv .venv 2>nul || python -m venv .venv
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip >nul
pip install -r requirements.txt
start "" http://localhost:8000
python server.py
pause
