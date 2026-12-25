@echo off
setlocal
cd /d "%~dp0" || exit /b 1
where ffmpeg.exe >nul 2>&1 || goto media
where ffprobe.exe >nul 2>&1 || goto media
if exist ".venv\Scripts\python.exe" goto deps
where py.exe >nul 2>&1
if errorlevel 1 (
  python -c "import sys; assert sys.version_info[:2] == (3,12)" || goto python
  python -m venv .venv || goto python
) else (
  py -3.12 -m venv .venv || goto python
)
:deps
if exist ".venv\moli-requirements.txt" (
  fc /b requirements.txt .venv\moli-requirements.txt >nul 2>&1 && goto run
)
echo Installing packages from requirements.txt into .venv ...
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto failed
copy /y requirements.txt .venv\moli-requirements.txt >nul
:run
".venv\Scripts\python.exe" studio.py %*
if errorlevel 1 goto failed
exit /b 0
:python
echo Install Python 3.12 x64 and try again.
goto failed
:media
echo Install FFmpeg with ffmpeg.exe and ffprobe.exe on PATH.
:failed
echo See README.md for manual setup.
pause
exit /b 1
