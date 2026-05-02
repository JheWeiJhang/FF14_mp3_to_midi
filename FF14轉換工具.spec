# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec for FF14 MP3→MIDI Converter
Build: python -m PyInstaller "FF14轉換工具.spec"
"""

import pathlib
import sys

# ── 動態找出套件路徑 ──────────────────────────────────────────────────────────
import basic_pitch
import onnxruntime

BASIC_PITCH_DIR = pathlib.Path(basic_pitch.__file__).parent
ONNX_CAPI_DIR   = pathlib.Path(onnxruntime.__file__).parent / "capi"

# 只包含 ONNX 模型（跳過 TFLite / CoreML，節省空間）
ICASSP_DIR = BASIC_PITCH_DIR / "saved_models" / "icassp_2022"

# 注意：FFmpeg 不打包進 exe，改為首次啟動時由使用者的電腦從 GitHub 下載。
# 這樣可以避免在自己的散布版本中包含第三方執行檔（法律上更乾淨）。

datas = [
    # basic-pitch ONNX 模型
    (str(ICASSP_DIR / "nmp.onnx"), "basic_pitch/saved_models/icassp_2022"),
]

binaries = [
    # onnxruntime 核心 DLL
    (str(ONNX_CAPI_DIR / "onnxruntime.dll"),              "onnxruntime/capi"),
    (str(ONNX_CAPI_DIR / "onnxruntime_providers_shared.dll"), "onnxruntime/capi"),
]

hidden_imports = [
    # basic-pitch
    "basic_pitch",
    "basic_pitch.inference",
    "basic_pitch.note_creation",
    "basic_pitch.postprocessing",
    # onnxruntime
    "onnxruntime",
    "onnxruntime.backend",
    "onnxruntime.capi",
    "onnxruntime.capi.onnxruntime_pybind11_state",
    # scipy / sklearn hidden deps
    "scipy.special._cython_special",
    "scipy.special.cython_special",
    "sklearn.utils._cython_blas",
    "sklearn.neighbors.typedefs",
    "sklearn.neighbors.quad_tree",
    "sklearn.tree._utils",
    "sklearn.utils._weight_vector",
    # librosa
    "librosa.core.audio",
    "librosa.core.spectrum",
    "librosa.util.utils",
    "librosa.filters",
    # audioread
    "audioread",
    "audioread.ffdec",
    "audioread.maddec",
    "audioread.mediafoundation",
    # numba (required by resampy/librosa)
    "numba",
    "numba.core",
    # tkinterdnd2
    "tkinterdnd2",
    # downloader module (runtime ffmpeg download)
    "downloader",
    "urllib.request",
    "zipfile",
]

block_cipher = None

a = Analysis(
    ["gui.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hidden_imports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # 排除不需要的大型套件（節省空間）
        "tensorflow",
        "torch",
        "matplotlib",
        "IPython",
        "jupyter",
        "PIL",
        "cv2",
        "pandas",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="FF14轉換工具",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,       # 不顯示黑色終端機視窗
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="FF14轉換工具",
)
