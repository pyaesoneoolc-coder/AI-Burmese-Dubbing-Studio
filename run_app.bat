@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\activate.bat" (
  echo Please run install_windows.bat first.
  pause
  exit /b 1
)
call .venv\Scripts\activate.bat
streamlit run app\main.py
