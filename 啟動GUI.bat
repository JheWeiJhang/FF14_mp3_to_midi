@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 啟動 FF14 MP3 ^→ MIDI 轉換工具...
python gui.py
if %errorlevel% neq 0 (
    echo.
    echo [錯誤] 程式啟動失敗，請確認已執行 安裝套件.bat
    pause
)
