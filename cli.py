#!/usr/bin/env python3
"""
FF14 MP3 → MIDI 轉換工具 - 命令列介面

用法：
  python cli.py input.mp3
  python cli.py input.mp3 -o output.mid
  python cli.py input.mp3 --onset 0.4 --tempo 100
  python cli.py input.mp3 --verify
"""

import argparse
import sys
import pathlib

from convert import convert_audio_to_ff14_midi
from ff14_postprocess import verify_ff14_midi


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ff14-convert",
        description="將 MP3/音訊轉換為 FF14 Bard Music Player 相容的 MIDI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    parser.add_argument("input", type=pathlib.Path, help="輸入音訊檔案 (.mp3, .wav, .flac, .ogg, .m4a)")
    parser.add_argument("-o", "--output", type=pathlib.Path, default=None,
                        help="輸出 .mid 路徑（預設與輸入同目錄）")
    parser.add_argument("--verify", action="store_true",
                        help="轉換後驗證 MIDI 是否符合 FF14 規格")

    trans = parser.add_argument_group("轉換精確度")
    trans.add_argument("--onset", type=float, default=0.5, metavar="0-1",
                       help="音符起始偵測靈敏度（預設 0.5，降低可偵測更多音符）")
    trans.add_argument("--frame", type=float, default=0.3, metavar="0-1",
                       help="音符持續偵測靈敏度（預設 0.3）")
    trans.add_argument("--min-note-ms", type=float, default=127.7, metavar="MS",
                       help="最短音符長度（毫秒，預設 127.7）")

    ff14 = parser.add_argument_group("FF14 設定")
    ff14.add_argument("--tempo", type=float, default=120.0, metavar="BPM",
                      help="輸出速度 BPM（預設 120）")
    ff14.add_argument("--clamp-strategy", choices=["octave_shift", "clamp", "drop"],
                      default="octave_shift",
                      help="超出 C3-C6 音域的處理方式（預設 octave_shift）")
    ff14.add_argument("--velocity-min", type=int, default=40, metavar="0-127",
                      help="最小力度（預設 40）")
    ff14.add_argument("--velocity-max", type=int, default=100, metavar="0-127",
                      help="最大力度（預設 100）")
    ff14.add_argument("--no-single-track", action="store_true",
                      help="保留多音軌（預設合併為單一音軌）")

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    def progress(stage: str, pct: int):
        print(f"[{pct:3d}%] {stage}")

    try:
        output = convert_audio_to_ff14_midi(
            audio_path=args.input,
            output_path=args.output,
            onset_threshold=args.onset,
            frame_threshold=args.frame,
            minimum_note_length_ms=args.min_note_ms,
            clamp_strategy=args.clamp_strategy,
            velocity_min=args.velocity_min,
            velocity_max=args.velocity_max,
            tempo_bpm=args.tempo,
            single_track=not args.no_single_track,
            progress_callback=progress,
        )
        print(f"\nMIDI 已儲存：{output}")

        if args.verify:
            report = verify_ff14_midi(str(output))
            print("\n--- FF14 相容性驗證 ---")
            for k, v in report.items():
                print(f"  {k}: {v}")
            if report["passed"]:
                print("✓ 通過所有檢查，可在 Bard Music Player 中使用！")
            else:
                print("✗ 發現問題，請嘗試調整 --onset 或 --clamp-strategy")

        print("\n使用方式：在 Bard Music Player 中載入此 .mid 檔案即可在 FF14 中演奏。")

    except FileNotFoundError as e:
        print(f"錯誤：{e}", file=sys.stderr)
        sys.exit(1)
    except ValueError as e:
        print(f"錯誤：{e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"未知錯誤：{e}", file=sys.stderr)
        raise


if __name__ == "__main__":
    main()
