@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ================================================
echo   FF14 MP3→MIDI 轉換工具 - 安裝依賴套件
echo ================================================
echo.
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [錯誤] 找不到 Python，請先安裝 Python 3.9 以上版本。
    echo 下載網址：https://www.python.org/downloads/
    pause
    exit /b 1
)
python install.py
echo.
pause
