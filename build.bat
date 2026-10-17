@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
title Build - FacturBIA13 (Placoplatre BA13)

cd /d "%~dp0"

set APP_NAME=FacturBIA13
set ENTRY=run_app.py
set PY=python

REM =========================================================================
REM   OPTIONS DE BUILD  -  modifiez-les si besoin puis relancez build.bat
REM   ONEFILE = 1  ->  un seul fichier .exe (demarrage plus lent, ~300 Mo)
REM   ONEFILE = 0  ->  un dossier dist\  (demarrage plus rapide, recommande)
REM   WINDOWED = 0 ->  fenetre console visible (voir l URL, fermer = arreter)
REM   WINDOWED = 1 ->  sans console (application propre, fermer via gestionnaire)
REM =========================================================================
set ONEFILE=1
set WINDOWED=0

echo ==========================================================
echo   Build de l'application %APP_NAME%
echo   Dossier : %CD%
echo ==========================================================
echo.

REM --- [1/4] Verification de Python ----------------------------------------
%PY% --version >nul 2>&1
if errorlevel 1 (
    echo [ERREUR] Python introuvable dans le PATH.
    echo Installez Python 3.10+ et cochez "Add Python to PATH".
    pause
    exit /b 1
)

REM --- [2/4] Installation des dependances + PyInstaller ---------------------
echo [1/4] Installation / mise a jour des dependances...
%PY% -m pip install --upgrade pip
%PY% -m pip install -r requirements.txt
if errorlevel 1 (
    echo [ERREUR] Echec de l'installation des dependances.
    pause
    exit /b 1
)
echo [2/4] Installation de PyInstaller...
%PY% -m pip install pyinstaller pyinstaller-hooks-contrib
if errorlevel 1 (
    echo [ERREUR] Echec de l'installation de PyInstaller.
    pause
    exit /b 1
)

REM --- [3/4] Nettoyage ------------------------------------------------------
echo [3/4] Nettoyage des anciens builds...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist "%APP_NAME%.spec" del /q "%APP_NAME%.spec"

REM --- [4/4] Compilation ----------------------------------------------------
echo [4/4] Compilation de l'executable (peut durer plusieurs minutes)...
set MODE=--onefile
if "%ONEFILE%"=="0" set MODE=--onedir
set WINDOW=--noconsole
if "%WINDOWED%"=="0" set WINDOW=--console

%PY% -m PyInstaller --noconfirm --clean ^
  --name "%APP_NAME%" ^
  %MODE% %WINDOW% ^
  --collect-all streamlit ^
  --collect-all altair ^
  --collect-all fpdf ^
  --collect-all arabic_reshaper ^
  --copy-metadata streamlit ^
  --hidden-import streamlit.web.cli ^
  --hidden-import streamlit.runtime.scriptrunner.magic_funcs ^
  --hidden-import bidi ^
  --hidden-import bidi.algorithm ^
  --hidden-import fpdf ^
  --add-data "streamlit_app.py;." ^
  --add-data "core;core" ^
  --add-data "app_pages;app_pages" ^
  --add-data ".streamlit;.streamlit" ^
  "%ENTRY%"

if errorlevel 1 (
    echo.
    echo [ERREUR] La compilation a echoue. Lisez les messages ci-dessus.
    pause
    exit /b 1
)

REM --- Post-build : dossier de distribution ---------------------------------
echo Preparation du dossier de distribution...
set OUTDIR=dist
if "%ONEFILE%"=="0" set OUTDIR=dist\%APP_NAME%

if exist "%OUTDIR%\.streamlit" rmdir /s /q "%OUTDIR%\.streamlit"
xcopy /e /i /y ".streamlit" "%OUTDIR%\.streamlit" >nul
if not exist "%OUTDIR%\data" mkdir "%OUTDIR%\data"
if not exist "%OUTDIR%\data\invoices" mkdir "%OUTDIR%\data\invoices"

echo.
echo ==========================================================
echo   TERMINE
echo   Executable : %OUTDIR%\%APP_NAME%.exe
echo   Lancez-le : le navigateur s'ouvre automatiquement.
echo   Les donnees (matieres, prix, factures) s'enregistrent
echo   dans %OUTDIR%\data\
echo ==========================================================
pause
exit /b 0
