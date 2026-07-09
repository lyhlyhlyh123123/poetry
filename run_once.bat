@echo off
setlocal
cd /d %~dp0

if not exist .venv (
  py -3 -m venv .venv || goto :error
)

call .venv\Scripts\activate.bat || goto :error
python -m pip install --upgrade pip || goto :error
python -m pip install -e . || goto :error

if not exist .env (
  echo [quote-video] Missing .env file. Copy .env.example to .env and fill in your settings.
  goto :error
)

python -m quote_video.cli preflight || goto :error
.venv\Scripts\streamlit run src\quote_video\ui_app.py
if errorlevel 1 goto :error

echo.
echo [quote-video] Done.
exit /b 0

:error
echo.
echo [quote-video] Run failed.
exit /b 1
