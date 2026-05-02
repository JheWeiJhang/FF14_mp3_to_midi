# FF14 MP3 → MIDI 轉換工具

將 MP3（或其他音訊格式）自動轉換為可在 **Final Fantasy XIV 演奏模式**中使用的 MIDI 檔案。  

---

## 目錄

- [功能特色](#功能特色)
- [系統需求](#系統需求)
- [快速開始（一般使用者）](#快速開始一般使用者)
- [開發者安裝](#開發者安裝)
- [使用方式](#使用方式)
  - [圖形介面（GUI）](#圖形介面gui)
  - [命令列（CLI）](#命令列cli)
- [驗證 MIDI 是否正常](#驗證-midi-是否正常)
- [在 FF14 中演奏](#在-ff14-中演奏)
- [轉換參數說明](#轉換參數說明)
- [常見問題](#常見問題)
- [專案結構](#專案結構)

---

## 功能特色

- 使用 **Spotify basic-pitch** ML 模型進行高精度音符辨識
- 自動將音符限制在 FF14 可演奏音域（**C3 ～ C6**）
- 自動修正超出音域的音符（八度位移）
- 自動移除太短的音符（避免 BMP 卡音）
- 自動處理同音符重疊（避免卡鍵）
- 支援多種音訊格式：`.mp3` `.wav` `.flac` `.ogg` `.m4a` `.aac`
- **圖形介面**支援拖放操作，附即時進度條
- **命令列介面**支援批次腳本自動化

---

## 系統需求

| 項目 | 需求 |
|------|------|
| 作業系統 | Windows 10 / 11（64 位元） |
| 磁碟空間 | 約 350MB（含 ML 模型） |
| 記憶體 | 建議 4GB 以上 |
| 網路 | 首次執行時需下載 ML 模型（~10MB）與 FFmpeg（~30MB）|
| FFmpeg | **不需要手動安裝**，首次執行時程式會自動從 GitHub 下載並快取 |

> **一般使用者**只需要下載打包好的 `.exe` 版本，**不需要安裝 Python**。

---

## 快速開始（一般使用者）

1. 下載 `FF14轉換工具.zip`，解壓縮到任意位置
2. 雙擊 **`FF14轉換工具.exe`** 開啟程式
3. 拖放 MP3 檔案到視窗中央區域
4. 點擊「**開始轉換 MIDI**」
5. 等待 1～2 分鐘（依電腦效能而定）
6. 完成後程式會詢問是否開啟輸出資料夾

> **分享給朋友**：把整個 `FF14轉換工具` 資料夾壓縮後分享，對方不需要安裝任何程式。

---

## 開發者安裝

需要 Python 3.9 以上版本。**不需要另外安裝 FFmpeg**，程式啟動時會自動從 GitHub 下載並快取在 `~/.cache/ff14_midi_converter/`。

### 1. 安裝 Python 套件

由於 Python 3.11+ 與舊版 TensorFlow 不相容，請使用以下方式安裝：

```bash
# 方法一：雙擊 安裝套件.bat（最簡單）

# 方法二：命令列一鍵安裝
python install.py

# 方法三：手動安裝
pip install basic-pitch --no-deps
pip install onnxruntime mir-eval "resampy<0.4.3" scikit-learn scipy pretty_midi librosa soundfile audioread tkinterdnd2
# imageio-ffmpeg 為選用：已安裝則優先使用，未安裝則程式啟動時自動下載 FFmpeg
```

### 2. 啟動程式

```bash
# 圖形介面（雙擊 啟動GUI.bat，或）
python gui.py

# 命令列
python cli.py 你的歌曲.mp3
```

### 3. 開發者用 .bat 工具

| 檔案 | 用途 |
|------|------|
| `安裝套件.bat` | 一鍵安裝所有 Python 依賴套件 |
| `啟動GUI.bat` | 啟動圖形介面 |
| `CLI範例.bat` | 互動式命令列轉換（可直接拖放 MP3）|

### 4. 打包成 .exe（給其他人用）

安裝 PyInstaller 後執行：

```bash
pip install pyinstaller
pyinstaller FF14轉換工具.spec
```

輸出在 `dist/FF14轉換工具/`，將整個資料夾壓縮後分享即可，對方不需要安裝任何程式。

---

## 使用方式

### 圖形介面（GUI）

執行 `python gui.py` 或雙擊打包好的 `FF14轉換工具.exe`。

```
┌─────────────────────────────────────────┐
│   FF14 MP3 → MIDI 轉換工具              │
│   ┌─────────────────────────────────┐   │
│   │  拖放 MP3 到這裡 或 點擊選擇    │   │
│   └─────────────────────────────────┘   │
│                                         │
│   音符靈敏度 (Onset)：  [0.50] ────     │
│   音符持續 (Frame)：    [0.30] ────     │
│   速度 (BPM)：          [120 ]          │
│   音域超界處理：        [octave_shift]  │
│   [✓] 合併為單一音軌                   │
│                                         │
│   [        開始轉換 MIDI        ]       │
│   ████████░░░░░░░░ 45%                  │
└─────────────────────────────────────────┘
```

### 命令列（CLI）

```bash
# 基本用法
python cli.py 你的歌曲.mp3

# 指定輸出路徑
python cli.py 你的歌曲.mp3 -o output/output.mid

# 調整靈敏度（偵測不到音符時降低 onset）
python cli.py 你的歌曲.mp3 --onset 0.3

# 轉換後驗證 FF14 相容性
python cli.py 你的歌曲.mp3 --verify

# 所有參數
python cli.py 你的歌曲.mp3 --onset 0.4 --frame 0.25 --tempo 100 --clamp-strategy clamp
```

---

## 驗證 MIDI 是否正常

轉換完成後，建議先用 MIDI 編輯軟體確認輸出結果，再載入 FF14。

### 推薦工具：Anvil Studio（免費）

**[https://www.anvilstudio.com/](https://www.anvilstudio.com/)**

Anvil Studio 是一款免費的 MIDI 編輯與播放軟體，適合用來快速檢查轉換結果。

**驗證步驟：**

1. 前往 [https://www.anvilstudio.com/](https://www.anvilstudio.com/) 下載並安裝
2. 開啟 Anvil Studio，選擇 **File → Open**，載入轉換好的 `.mid` 檔案
3. 點擊播放按鈕，用耳朵確認旋律是否正確
4. 切換到「**Piano Roll**（鋼琴捲軸）」檢視，確認：
   - 音符是否集中在 **C3 ～ C6** 範圍內（第 3 到第 6 個八度）
   - 是否有明顯的旋律輪廓（而非一片混亂的音符）
   - 音符長度是否合理（沒有太多極短的音符）
5. 若旋律聽起來正確，即可載入 Bard Music Player 在 FF14 中使用

**常見問題排除：**

| 觀察到的現象 | 解決方式 |
|-------------|----------|
| 音符很少或幾乎沒有 | 降低 Onset 靈敏度至 0.3，重新轉換 |
| 音符過多、雜亂 | 提高 Onset 靈敏度至 0.6～0.7 |
| 音符都堆在最高或最低 | 改用 `clamp` 策略取代 `octave_shift` |
| 旋律速度太快或太慢 | 調整 BPM 參數（預設 120） |

---

## 轉換參數說明

| 參數 | 預設值 | 說明 |
|------|--------|------|
| `onset` | `0.5` | 音符起始偵測靈敏度（0～1）。降低可偵測更多音符，但可能包含雜音。 |
| `frame` | `0.3` | 音符持續偵測靈敏度（0～1）。影響音符長度的判斷。 |
| `tempo` | `120` | 輸出 MIDI 的速度（BPM）。 |
| `clamp_strategy` | `octave_shift` | 超出 C3-C6 音域的音符處理方式：`octave_shift`（八度位移，保持旋律）、`clamp`（強制限制）、`drop`（刪除）。 |
| `velocity_min` | `40` | 最小力度（音量下限）。 |
| `velocity_max` | `100` | 最大力度（音量上限）。 |
| `single_track` | `true` | 是否合併為單一音軌（BMP 單人模式推薦開啟）。 |

---

## 常見問題

**Q：轉換需要多久？**  
A：視音訊長度與電腦效能而定，一首 3～4 分鐘的歌曲通常需要 30 秒到 2 分鐘。

**Q：什麼樣的 MP3 轉換效果最好？**  
A：建議使用**純樂器版**（去除人聲的版本，又稱 Instrumental / Karaoke 版）。鼓聲、人聲、多重和聲都會干擾 ML 辨識準確度。

**Q：為什麼有些音符跑到奇怪的地方？**  
A：ML 模型是以音高辨識為主，對於和弦或泛音豐富的音源（如鋼琴、吉他），可能會辨識到非主旋律的音符。可在 Anvil Studio 開啟後手動刪除不需要的音符。

**Q：能轉換歌唱部分（人聲）嗎？**  
A：可以嘗試，但效果因歌曲而異。清晰、無修飾的人聲轉換效果相對較好；有大量 Auto-Tune 或和聲效果的人聲效果較差。

**Q：程式被防毒軟體偵測為威脅？**  
A：這是 PyInstaller 打包的 exe 常見的誤報（False Positive）。程式碼完全開放，可自行審查原始碼後重新打包。請將程式加入防毒軟體白名單即可正常使用。

---

## 專案結構

```
mp3_to_MIDI/
├── gui.py                # 圖形介面主程式（tkinter + tkinterdnd2）
├── cli.py                # 命令列介面（argparse）
├── convert.py            # 核心轉換引擎（basic-pitch + post-processing）
├── ff14_postprocess.py   # FF14 MIDI 後處理模組
├── install.py            # 一鍵安裝腳本（處理 TF/Python 版本衝突）
├── requirements.txt      # 套件清單
├── FF14轉換工具.spec     # PyInstaller 打包設定
└── dist/
    └── FF14轉換工具/     # 打包好的獨立執行版本
        ├── FF14轉換工具.exe
        ├── _internal/
        └── 使用說明.txt
```

**核心轉換流程：**

```
MP3 / WAV / FLAC
      │
      ▼
Spotify basic-pitch ML 模型（ONNX Runtime）
      │ 音符起始、音高、力度辨識
      ▼
FF14 後處理
  ├─ 移除過短音符（< 50ms）
  ├─ 音域限制至 C3-C6（八度位移）
  ├─ 修正同音符重疊
  ├─ 力度正規化（40-100）
  ├─ 設定固定速度（BPM）
  └─ 合併為單一音軌
      │
      ▼
輸出 .mid 檔案 → Bard Music Player → FF14 演奏
```

---

## 授權

本工具使用以下開源套件：

- [basic-pitch](https://github.com/spotify/basic-pitch) — Spotify（Apache 2.0）
- [pretty_midi](https://github.com/craffel/pretty-midi) — MIT
- [librosa](https://librosa.org/) — ISC
- [ONNX Runtime](https://onnxruntime.ai/) — MIT
