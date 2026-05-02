#!/usr/bin/env python3
"""一鍵安裝所有依賴套件（解決 Python 3.11+ 與 TensorFlow 不相容問題）"""
import subprocess
import sys

def run(cmd):
    print(f"\n>>> {' '.join(cmd)}")
    result = subprocess.run(cmd, check=False)
    return result.returncode == 0

print("=" * 55)
print("  FF14 MP3→MIDI 轉換工具 - 依賴套件安裝程式")
print("=" * 55)

# Step 1: basic-pitch 不安裝 TF 依賴
print("\n[1/2] 安裝 basic-pitch (跳過 TensorFlow)...")
ok = run([sys.executable, "-m", "pip", "install", "basic-pitch", "--no-deps"])
if not ok:
    print("❌ basic-pitch 安裝失敗，請確認網路連線。")
    sys.exit(1)

# Step 2: 其他套件含 ONNX 後端
print("\n[2/2] 安裝其他依賴（ONNX Runtime、librosa 等）...")
packages = [
    "onnxruntime",
    "imageio-ffmpeg",   # bundles ffmpeg binary — no separate FFmpeg install needed
    "mir-eval",
    "resampy<0.4.3",
    "scikit-learn",
    "scipy>=1.4.1",
    "pretty_midi",
    "librosa",
    "soundfile",
    "audioread",
    "tkinterdnd2",
]
ok = run([sys.executable, "-m", "pip", "install"] + packages)
if not ok:
    print("❌ 部分套件安裝失敗，請查看上方錯誤訊息。")
    sys.exit(1)

# 驗證
print("\n✅ 安裝完成！驗證中...")
try:
    import onnxruntime
    from basic_pitch import ICASSP_2022_MODEL_PATH
    import pretty_midi
    import librosa
    print(f"   ONNX Runtime: {onnxruntime.__version__}")
    print(f"   pretty_midi: {pretty_midi.__version__}")
    print(f"   librosa: {librosa.__version__}")
    print("\n🎵 準備就緒！執行 python gui.py 啟動圖形介面。")
except ImportError as e:
    print(f"⚠ 驗證失敗：{e}")
    print("  請重新執行此腳本或手動安裝缺少的套件。")
