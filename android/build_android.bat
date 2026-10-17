@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
title Build Android APK - Placoplatre BA13

REM =========================================================================
REM   buildozer لا يعمل على ويندوز مباشرة. هذا السكربت يستدعي WSL (Ubuntu).
REM   أول مرة فقط، ثبّت المتطلبات داخل WSL:
REM     wsl bash -lc "sudo apt update && sudo apt install -y git zip unzip \
REM         openjdk-17-jdk python3-pip python3-venv autoconf libtool pkg-config \
REM         zlib1g-dev libncurses5-dev libncursesw5-dev libtinfo5 cmake libffi-dev \
REM         libssl-dev"
REM     wsl bash -lc "pip install --user buildozer cython==0.29.36"
REM =========================================================================

cd /d "%~dp0"

where wsl >nul 2>&1
if errorlevel 1 (
    echo [ERREUR] WSL غير مثبّت. ثبّت WSL ثم أعد المحاولة:
    echo         wsl --install
    pause
    exit /b 1
)

for /f "usebackq delims=" %%p in (`wsl wslpath -a "%CD%"`) do set WD=%%p

echo ==========================================================
echo   بناء APK (debug) من: %WD%
echo   قد يستغرق أول بناء 30-60 دقيقة.
echo ==========================================================
wsl bash -lc "cd '%WD%' && buildozer -v android debug"
if errorlevel 1 (
    echo.
    echo [ERREUR] فشل البناء. راجع الرسائل أعلاه.
    pause
    exit /b 1
)

echo.
echo ==========================================================
echo   تم البناء. الملف موجود في مجلد bin\ :
echo   %CD%\bin\*.apk
echo   انقله إلى الهاتف وثبّته (مع السماح بالمصادر غير المعروفة).
echo ==========================================================
pause
exit /b 0
