@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
title Build Android APK - Placoplatre BA13

REM =========================================================================
REM   buildozer لا يعمل على ويندوز مباشرة — يستخدم WSL (Ubuntu).
REM   أول مرة فقط، ثبّت المتطلبات (التفاصيل في android\README_BUILD.md):
REM     wsl --install -d Ubuntu
REM     wsl bash -lc "sudo apt update && sudo apt install -y git zip unzip ^
REM         openjdk-17-jdk python3-pip python3-venv autoconf libtool pkg-config ^
REM         zlib1g-dev libncurses5-dev libncursesw5-dev libtinfo5 cmake ^
REM         libffi-dev libssl-dev"
REM     wsl bash -lc "pip install --user buildozer==1.5.0 cython==0.29.36"
REM
REM   البناء الناتج: android\bin\*.apk
REM =========================================================================

cd /d "%~dp0"

where wsl >nul 2>&1
if errorlevel 1 (
    echo [ERREUR] WSL غير مثبّت. نفّذ أولاً:
    echo         wsl --install -d Ubuntu
    pause
    exit /b 1
)

wsl bash -lc "echo WSL_OK" >nul 2>&1
if errorlevel 1 (
    echo [ERREUR] لا يوجد توزيع Linux يعمل في WSL. نفّذ:
    echo         wsl --install -d Ubuntu
    echo ثم أعد تشغيل هذا الملف بعد اكتمال التثبيت.
    pause
    exit /b 1
)

for /f "usebackq delims=" %%p in (`wsl wslpath -a "%CD%"`) do set "WD=%%p"

REM ---------------------------------------------------------------- Android SDK
REM   buildozer يقرأ android.sdk_path من buildozer.spec، ومتغيّر البيئة
REM   APP_ANDROID_SDK_PATH يتجاوزه تلقائياً. نربط الـ SDK الموجود على الجهاز
REM   فقط إذا كان مكتملاً (يحتوي sdkmanager بانتظار buildozer)، وإلا نتركه
REM   فارغاً فيُنزّله buildozer بنفسه داخل WSL (وهو ما يوصي به CI).
set "SDKDIR=%LOCALAPPDATA%\Android\Sdk"
set "ENVSET=export PATH=$HOME/.local/bin:$PATH;"
if exist "%SDKDIR%\tools\bin\sdkmanager" (
    for /f "usebackq delims=" %%s in (`wsl wslpath -u "%SDKDIR%"`) do set "SDKWSL=%%s"
    set "ENVSET=export PATH=$HOME/.local/bin:$PATH; export APP_ANDROID_SDK_PATH=!SDKWSL!; export ANDROID_HOME=!SDKWSL!; export ANDROID_SDK_ROOT=!SDKWSL!;"
    echo [INFO] ربط Android SDK على الجهاز: !SDKWSL!
) else (
    echo [INFO] SDK الجهاز غير مكتمل ^(-- لا sdkmanager --^): سينزّله buildozer تلقائياً في WSL.
)

echo ==========================================================
echo   بناء APK ^(debug^) من: %WD%
echo   قد يستغرق أول بناء 30-60 دقيقة.
echo ==========================================================

wsl bash -lc "!ENVSET! cd '%WD%' && buildozer -v android debug"
if errorlevel 1 (
    echo.
    echo [ERREUR] فشل البناء. راجع الرسائل أعلاه ^(أو شغّل buildozer -v android debug يدوياً^).
    pause
    exit /b 1
)

echo.
echo ==========================================================
echo   تم البناء بنجاح. الملفات في مجلد bin\ :
echo   %CD%\bin\
dir /b "%CD%\bin\*.apk" 2>nul
echo   انقله إلى الهاتف وثبّته ^(مع السماح بالمصادر غير المعروفة^).
echo ==========================================================
pause
exit /b 0
