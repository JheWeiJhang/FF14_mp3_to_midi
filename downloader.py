"""
FFmpeg 首次執行自動下載模組。

下載來源：BtbN/FFmpeg-Builds（GitHub）— LGPL-only 靜態編譯版
使用者的電腦直接從 GitHub 下載，本程式不包含也不散布 FFmpeg 執行檔。
"""

import os
import pathlib
import shutil
import urllib.request
import zipfile
from typing import Callable, Optional

# 下載快取目錄（存放在使用者的 home 目錄下，不會影響程式本身）
CACHE_DIR = pathlib.Path.home() / ".cache" / "ff14_midi_converter"
FFMPEG_EXE = CACHE_DIR / "ffmpeg.exe"

# BtbN LGPL-only build（官方 GitHub Releases）
# lgpl 版本不含 GPL 授權的 codec（如 libx264），純 LGPL 授權
FFMPEG_ZIP_URL = (
    "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest"
    "/ffmpeg-master-latest-win64-lgpl.zip"
)


def get_ffmpeg_path() -> Optional[str]:
    """
    依優先順序尋找可用的 ffmpeg 執行檔：
    1. 之前下載並快取的版本
    2. 系統 PATH（使用者自行安裝）
    3. imageio-ffmpeg（若透過 pip 安裝）
    找不到則回傳 None。
    """
    if FFMPEG_EXE.exists():
        return str(FFMPEG_EXE)

    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        return system_ffmpeg

    try:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if os.path.exists(exe):
            return exe
    except Exception:
        pass

    return None


def ensure_ffmpeg_on_path() -> bool:
    """
    確保 ffmpeg 在 PATH 上。若找到則加入 PATH 並回傳 True，否則 False。
    應在程式啟動時呼叫一次。
    """
    exe = get_ffmpeg_path()
    if exe:
        ffmpeg_dir = os.path.dirname(exe)
        if ffmpeg_dir not in os.environ.get("PATH", ""):
            os.environ["PATH"] = ffmpeg_dir + os.pathsep + os.environ.get("PATH", "")
        return True
    return False


def download_ffmpeg(progress_callback: Optional[Callable[[str, int], None]] = None) -> str:
    """
    從 BtbN 官方 GitHub Releases 下載 FFmpeg LGPL 靜態版並解壓縮至快取目錄。

    Args:
        progress_callback: 可選的進度回呼，接收 (訊息, 百分比 0-100)

    Returns:
        ffmpeg.exe 的完整路徑

    Raises:
        RuntimeError: 下載或解壓縮失敗
    """
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    zip_path = CACHE_DIR / "ffmpeg_download.zip"

    def _report(msg: str, pct: int):
        if progress_callback:
            progress_callback(msg, pct)

    # ── 下載 ──────────────────────────────────────────────────────────────────
    _report("正在連線至 GitHub...", 2)

    def _http_hook(block_num: int, block_size: int, total_size: int):
        if total_size > 0:
            pct = min(80, int(block_num * block_size * 100 / total_size))
            mb_done = block_num * block_size / 1_048_576
            mb_total = total_size / 1_048_576
            _report(f"下載 FFmpeg 中... {mb_done:.1f} / {mb_total:.1f} MB", pct)

    try:
        urllib.request.urlretrieve(FFMPEG_ZIP_URL, str(zip_path), _http_hook)
    except Exception as e:
        raise RuntimeError(f"下載失敗：{e}\n請確認網路連線後重試。") from e

    # ── 解壓縮 ────────────────────────────────────────────────────────────────
    _report("解壓縮中...", 85)

    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            # 找到壓縮檔內的 ffmpeg.exe（通常在 <dirname>/bin/ffmpeg.exe）
            ffmpeg_entry = next(
                (n for n in zf.namelist() if n.endswith("bin/ffmpeg.exe")),
                None,
            )
            if ffmpeg_entry is None:
                # fallback：直接找任何 ffmpeg.exe
                ffmpeg_entry = next(
                    (n for n in zf.namelist() if n.endswith("ffmpeg.exe")),
                    None,
                )
            if ffmpeg_entry is None:
                raise RuntimeError("壓縮檔內找不到 ffmpeg.exe，請回報此問題。")

            with zf.open(ffmpeg_entry) as src, open(FFMPEG_EXE, "wb") as dst:
                dst.write(src.read())
    except Exception as e:
        raise RuntimeError(f"解壓縮失敗：{e}") from e
    finally:
        if zip_path.exists():
            zip_path.unlink()

    _report("FFmpeg 準備完成", 100)
    return str(FFMPEG_EXE)


def get_cache_dir() -> pathlib.Path:
    return CACHE_DIR
