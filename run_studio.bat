@echo off
cd /d "%~dp0"
echo ============================================================
echo  TeamAlpha Recap Studio
echo ============================================================
echo.

REM --- Check files ---
if not exist "app.py" (
  echo [FAIL] app.py not found. Extract ALL files from the zip into ONE folder first.
  pause
  exit /b 1
)
if not exist "editor_core.py" (
  echo [FAIL] editor_core.py not found in this folder.
  pause
  exit /b 1
)

REM --- Find Python ---
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (
  where python >nul 2>nul && set "PY=python"
)
if not defined PY (
  echo [FAIL] Python not found. Install Python 3.12 from python.org, then run again.
  pause
  exit /b 1
)
echo [OK] Python found.

REM --- Check ffmpeg (needed by the editor) ---
where ffmpeg >nul 2>nul
if errorlevel 1 (
  echo [FAIL] ffmpeg not found in PATH.
  echo Install it with:  winget install Gyan.FFmpeg
  echo Then close this window and run run_studio.bat again.
  pause
  exit /b 1
)
echo [OK] ffmpeg found.

REM --- Create venv on first run ---
if not exist "studio-env\Scripts\python.exe" (
  echo [SETUP] First run: creating studio-env and installing gradio...
  echo         This takes a few minutes, only once.
  %PY% -m venv studio-env
  if errorlevel 1 (
    echo [FAIL] Could not create venv.
    pause
    exit /b 1
  )
  "studio-env\Scripts\python.exe" -m pip install --upgrade pip
  "studio-env\Scripts\python.exe" -m pip install gradio requests python-dotenv yt-dlp "faster-whisper==1.2.1" "av==18.1.0"
  if errorlevel 1 (
    echo [FAIL] gradio install failed - check your internet and run again.
    pause
    exit /b 1
  )
  echo [OK] Setup done.
)

echo.
"studio-env\Scripts\python.exe" update.py
echo Starting Studio... your browser will open at http://127.0.0.1:7861
echo Keep this window OPEN while you use the Studio. Close it to stop.
start "" /min cmd /c "timeout /t 6 >nul & start http://127.0.0.1:7861"
"studio-env\Scripts\python.exe" web\server.py
pause
