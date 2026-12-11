@echo off
setlocal
title Smart Service System - One Click Run
cd /d "%~dp0"

echo ================================================
echo       SMART SERVICE SYSTEM - ONE CLICK RUN
echo ================================================
echo.

REM Check Python installation
where py >nul 2>nul
if %errorlevel%==0 (
    set "PYTHON=py -3"
) else (
    where python >nul 2>nul
    if errorlevel 1 (
        echo Python belum terpasang atau belum masuk PATH.
        echo Install Python 3 dari https://www.python.org/downloads/
        echo Saat instalasi, centang "Add Python to PATH".
        pause
        exit /b 1
    )
    set "PYTHON=python"
)

REM Create virtual environment on first run
if not exist ".venv\Scripts\python.exe" (
    echo [1/3] Menyiapkan virtual environment...
    %PYTHON% -m venv .venv
    if errorlevel 1 goto :error
) else (
    echo [1/3] Virtual environment sudah tersedia.
)

REM Install/update dependencies
echo.
echo [2/3] Memeriksa dan memasang library yang dibutuhkan...
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto :error

REM Start browser and Streamlit
echo.
echo [3/3] Menjalankan dashboard...
echo Dashboard akan terbuka di http://localhost:8501
start "" "http://localhost:8501"
".venv\Scripts\python.exe" -m streamlit run app.py
goto :eof

:error
echo.
echo Terjadi kesalahan saat menyiapkan aplikasi.
echo Periksa koneksi internet dan pastikan Python 3 sudah terpasang.
pause
exit /b 1
