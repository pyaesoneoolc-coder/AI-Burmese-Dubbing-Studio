@echo off
setlocal
cd /d "%~dp0"
py -3.11 -m venv .venv
if errorlevel 1 goto failed
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 goto failed
echo Setup complete. Install FFmpeg and add it to PATH if needed.
echo Then double-click run_app.bat
pause
exit /b 0
:failed
echo Setup failed. Read the error above.
pause
exit /b 1
