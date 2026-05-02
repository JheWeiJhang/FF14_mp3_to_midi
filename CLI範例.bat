@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ================================================
echo   FF14 MP3→MIDI 轉換工具 - CLI 使用範例
echo ================================================
echo.
echo 用法：
echo   python cli.py "你的歌曲.mp3"
echo   python cli.py "你的歌曲.mp3" -o "output.mid"
echo   python cli.py "你的歌曲.mp3" --onset 0.3 --verify
echo   python cli.py "你的歌曲.mp3" --tempo 90 --clamp-strategy clamp
echo.
echo 請將 MP3 檔案路徑拖放到這個視窗，或直接輸入路徑：
set /p INPUT_FILE=輸入檔案路徑:
if "%INPUT_FILE%"=="" (
    echo 未輸入路徑，結束。
    pause
    exit /b
)
echo.
echo 正在轉換：%INPUT_FILE%
python cli.py %INPUT_FILE% --verify
echo.
pause
