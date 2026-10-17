@echo off
setlocal
chcp 65001 >nul
title Build - Placoplatre BA13 (Tkinter)

cd /d "%~dp0"

set APP=app.py
set NAME=PlacoplatreBA13

echo ==========================================================
echo   Build de %NAME%.exe  (une seule etape)
echo   Dossier : %CD%
echo ==========================================================
echo.

REM --- 1) Verification de Python ------------------------------------------
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERREUR] Python introuvable dans le PATH.
    echo Installez Python 3.10+ ^(cochez "Add Python to PATH"^) puis relancez.
    pause
    exit /b 1
)

REM --- 2) Installation automatique des dependances ------------------------
echo [1/3] Installation des dependances (fpdf2, arabic-reshaper, python-bidi, pyinstaller)...
python -m pip install --upgrade pip
python -m pip install fpdf2 arabic-reshaper python-bidi pyinstaller pyinstaller-hooks-contrib
if errorlevel 1 (
    echo [ERREUR] Echec de l'installation des dependances.
    pause
    exit /b 1
)

REM --- 3) Nettoyage -------------------------------------------------------
echo [2/3] Nettoyage des anciens builds...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist "%NAME%.spec" del /q "%NAME%.spec"

REM --- 4) Compilation -----------------------------------------------------
echo [3/3] Compilation de l'executable (peut durer quelques minutes)...
python -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name "%NAME%" ^
  --collect-all arabic_reshaper ^
  --collect-all fpdf ^
  --hidden-import bidi ^
  --hidden-import bidi.algorithm ^
  --hidden-import fpdf ^
  "%APP%"
if errorlevel 1 (
    echo.
    echo [ERREUR] La compilation a echoue. Lisez les messages ci-dessus.
    pause
    exit /b 1
)

echo.
echo ==========================================================
echo   TERMINE
echo   Executable : dist\%NAME%.exe
echo   La base de donnees placoplatre.db sera creee
echo   automatiquement a cote de l'executable au 1er lancement.
echo ==========================================================
pause
exit /b 0
