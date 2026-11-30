@echo off
chcp 65001 >nul
echo ============================================================
echo  Recap Studio - PC Check (send ONE screenshot of this window)
echo ============================================================
echo.
echo --- Python ---
where py >nul 2>nul && py -3 --version
where python >nul 2>nul && python --version
echo.
echo --- ffmpeg ---
where ffmpeg >nul 2>nul && ffmpeg -version 2>nul | findstr /b "ffmpeg version"
echo.
echo --- GPU ---
nvidia-smi --query-gpu=name,memory.total --format=csv 2>nul
echo.
echo --- Files in this folder ---
dir /b
echo.
pause
