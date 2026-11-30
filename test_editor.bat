@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================================
echo  TeamAlpha Recap Studio - V1 Editor Test
echo  (9:16 ratio + 120%% zoom + bottom blur + cinematic + logo)
echo ============================================================
echo.

REM --- Check editor_core.py ---
if not exist "editor_core.py" (
  echo [FAIL] editor_core.py not found in this folder.
  echo Extract ALL files from the zip into ONE folder first.
  pause
  exit /b 1
)

REM --- Check Python ---
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (
  where python >nul 2>nul && set "PY=python"
)
if not defined PY (
  echo [FAIL] Python not found. Install Python 3.12 from python.org first.
  pause
  exit /b 1
)
echo [OK] Python found.

REM --- Check ffmpeg ---
where ffmpeg >nul 2>nul
if errorlevel 1 (
  echo [FAIL] ffmpeg not found in PATH.
  echo Install it with:  winget install Gyan.FFmpeg
  echo Then close this window and run test_editor.bat again.
  pause
  exit /b 1
)
echo [OK] ffmpeg found.

REM --- Check input.mp4 ---
if not exist "input.mp4" (
  echo [FAIL] input.mp4 not found in this folder.
  echo Copy ONE short mp4 into this folder and rename it to input.mp4
  echo Tip: use a video you already downloaded, e.g. from Downloads\Bilibili
  pause
  exit /b 1
)
echo [OK] input.mp4 found.
echo.

REM --- Trim first 30 seconds for a fast test ---
echo [1/2] Cutting first 30 seconds for the test...
ffmpeg -y -v error -i "input.mp4" -t 30 -c copy "test_input.mp4"
if errorlevel 1 (
  echo [FAIL] Could not read input.mp4 - is it a valid mp4 file?
  pause
  exit /b 1
)

if not exist "outputs" mkdir "outputs"
echo [2/2] Running editor: ratio 9:16, zoom 120%%, blur bottom, cinematic...
%PY% editor_core.py "test_input.mp4" "outputs\recap_out.mp4" --ratio 9:16 --zoom 120 --blur-bottom 0.82 --filter cinematic
if errorlevel 1 (
  echo.
  echo [FAIL] Editor failed. Take a screenshot of the error above and send it to Pip.
  pause
  exit /b 1
)

echo.
echo ============================================================
echo  SUCCESS - Open the outputs folder and play recap_out.mp4
echo  Check: vertical 9:16, zoomed in, bottom strip blurred,
echo  yellow MMmovierecap logo on top.
echo ============================================================
start "" "outputs"
pause
