"""Core MP3 → FF14 MIDI conversion pipeline."""

import logging
import os
import pathlib
import sys
from typing import Callable, Optional

import pretty_midi

# Suppress misleading warnings about TF/CoreML/TFLite backends we don't use
logging.getLogger("root").setLevel(logging.ERROR)

# Ensure ffmpeg is on PATH (uses downloader.py which checks cache, system PATH,
# or imageio-ffmpeg — but does NOT bundle or distribute ffmpeg itself).
from downloader import ensure_ffmpeg_on_path
ensure_ffmpeg_on_path()

from ff14_postprocess import apply_ff14_postprocessing, verify_ff14_midi

FF14_MIN_HZ = 130.81   # C3
FF14_MAX_HZ = 1046.50  # C6

SUPPORTED_EXTENSIONS = {".mp3", ".wav", ".flac", ".ogg", ".m4a", ".aac"}


def validate_audio_file(path: pathlib.Path) -> None:
    if not path.exists():
        raise FileNotFoundError(f"找不到音訊檔案：{path}")
    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"不支援的格式 '{path.suffix}'。\n支援格式：{', '.join(SUPPORTED_EXTENSIONS)}"
        )


def convert_audio_to_ff14_midi(
    audio_path,
    output_path=None,
    onset_threshold: float = 0.5,
    frame_threshold: float = 0.3,
    minimum_note_length_ms: float = 127.7,
    clamp_strategy: str = "octave_shift",
    velocity_min: int = 40,
    velocity_max: int = 100,
    tempo_bpm: float = 120.0,
    single_track: bool = True,
    progress_callback: Optional[Callable[[str, int], None]] = None,
) -> pathlib.Path:
    """
    Convert an audio file to a FF14-compatible MIDI file.

    Returns the path to the saved .mid file.
    """
    audio_path = pathlib.Path(audio_path)
    validate_audio_file(audio_path)

    if progress_callback:
        progress_callback("載入 ML 模型中...", 5)

    # Import here so startup is fast if user just imports the module
    from basic_pitch.inference import predict
    from basic_pitch import ICASSP_2022_MODEL_PATH

    if progress_callback:
        progress_callback("執行 ML 音符辨識（可能需要 1-2 分鐘）...", 10)

    _, raw_midi, _ = predict(
        audio_path=str(audio_path),
        model_or_model_path=ICASSP_2022_MODEL_PATH,
        onset_threshold=onset_threshold,
        frame_threshold=frame_threshold,
        minimum_note_length=minimum_note_length_ms,
        minimum_frequency=FF14_MIN_HZ,
        maximum_frequency=FF14_MAX_HZ,
        multiple_pitch_bends=False,
        melodia_trick=True,
        midi_tempo=tempo_bpm,
    )

    if progress_callback:
        progress_callback("套用 FF14 後處理（音域修正、去除卡音）...", 70)

    processed_midi = apply_ff14_postprocessing(
        raw_midi,
        clamp_strategy=clamp_strategy,
        velocity_min=velocity_min,
        velocity_max=velocity_max,
        min_note_ms=minimum_note_length_ms,
        single_track=single_track,
        tempo_bpm=tempo_bpm,
    )

    if progress_callback:
        progress_callback("寫入 MIDI 檔案...", 90)

    if output_path is None:
        output_path = audio_path.with_suffix(".mid")
    output_path = pathlib.Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    processed_midi.write(str(output_path))

    if progress_callback:
        progress_callback("完成！", 100)

    return output_path
