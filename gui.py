#!/usr/bin/env python3
"""
FF14 MP3 → MIDI 轉換工具 - 圖形介面
執行方式：python gui.py
"""

import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from convert import convert_audio_to_ff14_midi, SUPPORTED_EXTENSIONS
from downloader import get_ffmpeg_path, download_ffmpeg, ensure_ffmpeg_on_path
from ff14_postprocess import verify_ff14_midi

DND_AVAILABLE = False
try:
    from tkinterdnd2 import TkinterDnD, DND_FILES
    DND_AVAILABLE = True
except ImportError:
    pass

ACCENT = "#5865F2"
BG = "#1e1e2e"
SURFACE = "#2a2a3e"
TEXT = "#cdd6f4"
TEXT_DIM = "#6c7086"
SUCCESS = "#a6e3a1"
ERROR = "#f38ba8"
BORDER = "#45475a"


class ConverterApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("FF14 MP3 → MIDI 轉換工具")
        self.root.geometry("500x600")
        self.root.resizable(False, False)
        self.root.configure(bg=BG)

        self._input_path: str = ""
        self._output_dir: str = ""
        self._converting = False
        self._queue: queue.Queue = queue.Queue()

        self._build_ui()

    # ── UI construction ──────────────────────────────────────────────────────

    def _build_ui(self):
        pad = {"padx": 16, "pady": 6}

        # Title
        tk.Label(self.root, text="FF14 MP3 → MIDI 轉換工具",
                 font=("Segoe UI", 14, "bold"), bg=BG, fg=TEXT).pack(pady=(18, 4))
        tk.Label(self.root, text="將音樂轉換為 Bard Music Player 可用的 MIDI 檔案",
                 font=("Segoe UI", 9), bg=BG, fg=TEXT_DIM).pack(pady=(0, 12))

        # Drop zone
        self._build_drop_zone()

        # File label
        self._file_label = tk.Label(self.root, text="未選擇檔案",
                                    font=("Segoe UI", 9), bg=BG, fg=TEXT_DIM,
                                    wraplength=460)
        self._file_label.pack(**pad)

        ttk.Separator(self.root, orient="horizontal").pack(fill="x", padx=16, pady=6)

        # Settings frame
        frame = tk.Frame(self.root, bg=BG)
        frame.pack(fill="x", padx=16)

        self._onset_var = tk.DoubleVar(value=0.5)
        self._frame_var = tk.DoubleVar(value=0.3)
        self._tempo_var = tk.IntVar(value=120)
        self._clamp_var = tk.StringVar(value="octave_shift")
        self._vel_min_var = tk.IntVar(value=40)
        self._vel_max_var = tk.IntVar(value=100)
        self._single_track_var = tk.BooleanVar(value=True)

        self._add_slider(frame, "音符靈敏度 (Onset)", self._onset_var, 0.1, 0.9, 0, row=0)
        self._add_slider(frame, "音符持續 (Frame)", self._frame_var, 0.1, 0.9, 1, row=1)
        self._add_int_entry(frame, "速度 BPM", self._tempo_var, row=2)
        self._add_dropdown(frame, "音域超界處理", self._clamp_var,
                           ["octave_shift", "clamp", "drop"], row=3)
        self._add_int_entry(frame, "最小力度", self._vel_min_var, row=4)
        self._add_int_entry(frame, "最大力度", self._vel_max_var, row=5)

        chk = tk.Checkbutton(frame, text="合併為單一音軌（BMP 推薦）",
                              variable=self._single_track_var,
                              bg=BG, fg=TEXT, selectcolor=SURFACE,
                              activebackground=BG, activeforeground=TEXT,
                              font=("Segoe UI", 9))
        chk.grid(row=6, column=0, columnspan=3, sticky="w", pady=4)

        ttk.Separator(self.root, orient="horizontal").pack(fill="x", padx=16, pady=6)

        # Output folder row
        out_frame = tk.Frame(self.root, bg=BG)
        out_frame.pack(fill="x", padx=16, pady=2)
        tk.Label(out_frame, text="輸出資料夾：", bg=BG, fg=TEXT,
                 font=("Segoe UI", 9)).pack(side="left")
        self._out_label = tk.Label(out_frame, text="（與輸入相同）",
                                   bg=BG, fg=TEXT_DIM, font=("Segoe UI", 9))
        self._out_label.pack(side="left", expand=True, anchor="w")
        tk.Button(out_frame, text="選擇...", command=self._browse_output_dir,
                  bg=SURFACE, fg=TEXT, relief="flat", padx=8,
                  font=("Segoe UI", 9)).pack(side="right")

        # Convert button
        self._convert_btn = tk.Button(
            self.root, text="開始轉換 MIDI",
            command=self._start_conversion,
            bg=ACCENT, fg="white", relief="flat",
            font=("Segoe UI", 11, "bold"),
            padx=20, pady=10, cursor="hand2",
        )
        self._convert_btn.pack(pady=(10, 6), padx=16, fill="x")

        # Progress bar
        self._progress_var = tk.DoubleVar(value=0)
        self._progress_bar = ttk.Progressbar(self.root, variable=self._progress_var,
                                              maximum=100, length=468)
        self._progress_bar.pack(padx=16, pady=(0, 4))

        # Status label
        self._status_label = tk.Label(self.root, text="拖放 MP3 或點擊上方區域選擇檔案",
                                      font=("Segoe UI", 9), bg=BG, fg=TEXT_DIM,
                                      wraplength=460)
        self._status_label.pack(pady=(0, 12))

    def _build_drop_zone(self):
        zone_bg = SURFACE
        self._drop_frame = tk.Frame(self.root, bg=zone_bg, bd=2, relief="groove",
                                    height=90, cursor="hand2")
        self._drop_frame.pack(fill="x", padx=16, pady=4)
        self._drop_frame.pack_propagate(False)

        lbl = tk.Label(self._drop_frame,
                       text="⬇  拖放 MP3 / WAV / FLAC 到這裡\n或點擊選擇檔案",
                       font=("Segoe UI", 10), bg=zone_bg, fg=TEXT_DIM,
                       justify="center", cursor="hand2")
        lbl.pack(expand=True)

        for widget in (self._drop_frame, lbl):
            widget.bind("<Button-1>", lambda e: self._browse_file())

        if DND_AVAILABLE:
            self._drop_frame.drop_target_register(DND_FILES)
            self._drop_frame.dnd_bind("<<Drop>>", self._on_drop)

    def _add_slider(self, parent, label, var, from_, to, col_offset, row):
        tk.Label(parent, text=label, bg=BG, fg=TEXT,
                 font=("Segoe UI", 9), width=18, anchor="w").grid(
            row=row, column=0, sticky="w", pady=2)
        s = ttk.Scale(parent, from_=from_, to=to, variable=var, orient="horizontal", length=180)
        s.grid(row=row, column=1, padx=6, pady=2)
        val_lbl = tk.Label(parent, textvariable=var, bg=BG, fg=TEXT,
                           font=("Segoe UI", 9), width=5)
        val_lbl.grid(row=row, column=2, pady=2)
        var.trace_add("write", lambda *_: val_lbl.config(text=f"{var.get():.2f}"))

    def _add_int_entry(self, parent, label, var, row):
        tk.Label(parent, text=label, bg=BG, fg=TEXT,
                 font=("Segoe UI", 9), width=18, anchor="w").grid(
            row=row, column=0, sticky="w", pady=2)
        e = tk.Entry(parent, textvariable=var, bg=SURFACE, fg=TEXT,
                     insertbackground=TEXT, relief="flat", width=8,
                     font=("Segoe UI", 9))
        e.grid(row=row, column=1, sticky="w", padx=6, pady=2)

    def _add_dropdown(self, parent, label, var, choices, row):
        tk.Label(parent, text=label, bg=BG, fg=TEXT,
                 font=("Segoe UI", 9), width=18, anchor="w").grid(
            row=row, column=0, sticky="w", pady=2)
        om = ttk.Combobox(parent, textvariable=var, values=choices,
                          state="readonly", width=16, font=("Segoe UI", 9))
        om.grid(row=row, column=1, sticky="w", padx=6, pady=2)

    # ── Event handlers ────────────────────────────────────────────────────────

    def _on_drop(self, event):
        path = event.data.strip().strip("{}")
        self._set_input_file(path)

    def _browse_file(self):
        exts = " ".join(f"*{e}" for e in SUPPORTED_EXTENSIONS)
        path = filedialog.askopenfilename(
            title="選擇音訊檔案",
            filetypes=[("音訊檔案", exts), ("所有檔案", "*.*")],
        )
        if path:
            self._set_input_file(path)

    def _browse_output_dir(self):
        d = filedialog.askdirectory(title="選擇輸出資料夾")
        if d:
            self._output_dir = d
            self._out_label.config(text=d, fg=TEXT)

    def _set_input_file(self, path: str):
        import pathlib
        p = pathlib.Path(path)
        if p.suffix.lower() not in SUPPORTED_EXTENSIONS:
            messagebox.showerror("格式錯誤",
                                 f"不支援的檔案格式：{p.suffix}\n"
                                 f"支援格式：{', '.join(SUPPORTED_EXTENSIONS)}")
            return
        self._input_path = path
        self._file_label.config(text=f"已選擇：{p.name}", fg=SUCCESS)
        self._status_label.config(text="準備就緒，點擊「開始轉換 MIDI」", fg=TEXT)
        self._drop_frame.config(bg="#2e3248")

    def _start_conversion(self):
        if self._converting:
            return
        if not self._input_path:
            messagebox.showwarning("未選擇檔案", "請先選擇或拖入 MP3 檔案。")
            return

        import pathlib
        input_p = pathlib.Path(self._input_path)
        if self._output_dir:
            output_p = pathlib.Path(self._output_dir) / input_p.with_suffix(".mid").name
        else:
            output_p = input_p.with_suffix(".mid")

        kwargs = dict(
            audio_path=self._input_path,
            output_path=str(output_p),
            onset_threshold=round(self._onset_var.get(), 3),
            frame_threshold=round(self._frame_var.get(), 3),
            minimum_note_length_ms=127.7,
            clamp_strategy=self._clamp_var.get(),
            velocity_min=self._vel_min_var.get(),
            velocity_max=self._vel_max_var.get(),
            tempo_bpm=float(self._tempo_var.get()),
            single_track=self._single_track_var.get(),
            progress_callback=self._progress_callback,
        )

        self._converting = True
        self._convert_btn.config(state="disabled", text="轉換中...")
        self._progress_var.set(0)
        self._status_label.config(text="啟動中...", fg=TEXT)

        t = threading.Thread(target=self._run_conversion_thread, args=(kwargs,), daemon=True)
        t.start()
        self.root.after(100, self._poll_queue)

    def _run_conversion_thread(self, kwargs: dict):
        try:
            output = convert_audio_to_ff14_midi(**kwargs)
            report = verify_ff14_midi(str(output))
            self._queue.put(("done", str(output), report))
        except Exception as e:
            self._queue.put(("error", str(e)))

    def _progress_callback(self, stage: str, pct: int):
        self._queue.put(("progress", stage, pct))

    def _poll_queue(self):
        try:
            while True:
                item = self._queue.get_nowait()
                if item[0] == "progress":
                    _, stage, pct = item
                    self._progress_var.set(pct)
                    self._status_label.config(text=stage, fg=TEXT)
                elif item[0] == "done":
                    _, output_path, report = item
                    self._on_conversion_done(output_path, report)
                    return
                elif item[0] == "error":
                    _, err = item
                    self._on_conversion_error(err)
                    return
        except queue.Empty:
            pass
        self.root.after(100, self._poll_queue)

    def _on_conversion_done(self, output_path: str, report: dict):
        self._converting = False
        self._convert_btn.config(state="normal", text="開始轉換 MIDI")
        self._progress_var.set(100)

        notes = report["total_notes"]
        dur = report["duration_sec"]
        passed = report["passed"]
        status_color = SUCCESS if passed else "#f9e2af"
        check_msg = "✓ FF14 相容性通過" if passed else "⚠ 有些音符可能需要調整"

        self._status_label.config(
            text=f"{check_msg}  |  {notes} 個音符  |  {dur} 秒",
            fg=status_color,
        )

        msg = (f"轉換完成！\n\n"
               f"輸出檔案：\n{output_path}\n\n"
               f"音符數量：{notes}\n"
               f"時長：{dur} 秒\n"
               f"{check_msg}\n\n"
               f"是否立即開啟輸出資料夾？")
        if messagebox.askyesno("轉換完成", msg):
            import pathlib
            folder = pathlib.Path(output_path).parent
            subprocess.Popen(f'explorer "{folder}"')

    def _on_conversion_error(self, error: str):
        self._converting = False
        self._convert_btn.config(state="normal", text="開始轉換 MIDI")
        self._progress_var.set(0)
        self._status_label.config(text=f"錯誤：{error[:80]}", fg=ERROR)
        messagebox.showerror("轉換失敗", f"發生錯誤：\n\n{error}\n\n"
                             "請確認：\n"
                             "1. 套件是否齊全（執行 安裝套件.bat）\n"
                             "2. 音訊檔案是否損毀或格式不支援")


def _check_ffmpeg_on_startup(root: tk.Tk) -> bool:
    """
    Check if ffmpeg is available. If not, offer to download it.
    Returns True if ffmpeg is ready, False if user declined or download failed.
    """
    if ensure_ffmpeg_on_path():
        return True

    answer = messagebox.askyesno(
        "需要下載 FFmpeg",
        "首次使用需要下載 FFmpeg（約 30～70 MB）。\n"
        "FFmpeg 是開源工具，將從 GitHub 官方來源下載。\n\n"
        "下載後會快取在本機，之後啟動不需重新下載。\n\n"
        "是否現在下載？",
        parent=root,
    )
    if not answer:
        messagebox.showinfo(
            "提示",
            "未下載 FFmpeg，MP3 格式可能無法轉換。\n"
            "WAV / FLAC / OGG 格式仍可正常使用。",
            parent=root,
        )
        return False

    # Show a download progress window
    dlg = tk.Toplevel(root)
    dlg.title("下載 FFmpeg")
    dlg.geometry("380x120")
    dlg.resizable(False, False)
    dlg.configure(bg=BG)
    dlg.grab_set()

    msg_var = tk.StringVar(value="準備下載...")
    pct_var = tk.DoubleVar(value=0)

    tk.Label(dlg, textvariable=msg_var, bg=BG, fg=TEXT,
             font=("Segoe UI", 9), wraplength=340).pack(pady=(18, 6), padx=20)
    bar = ttk.Progressbar(dlg, variable=pct_var, maximum=100, length=340)
    bar.pack(padx=20)

    result: dict = {"ok": False, "error": ""}

    def _do_download():
        try:
            def _cb(msg, pct):
                msg_var.set(msg)
                pct_var.set(pct)
                dlg.update_idletasks()
            download_ffmpeg(progress_callback=_cb)
            ensure_ffmpeg_on_path()
            result["ok"] = True
        except Exception as e:
            result["error"] = str(e)
        finally:
            dlg.destroy()

    t = threading.Thread(target=_do_download, daemon=True)
    t.start()
    root.wait_window(dlg)

    if result["ok"]:
        messagebox.showinfo("下載完成", "FFmpeg 下載完成，可以開始轉換 MP3 了！", parent=root)
        return True
    else:
        messagebox.showerror(
            "下載失敗",
            f"FFmpeg 下載失敗：\n{result['error']}\n\n"
            "請確認網路連線，或手動安裝 FFmpeg 後重試。",
            parent=root,
        )
        return False


def main():
    if DND_AVAILABLE:
        root = TkinterDnD.Tk()
    else:
        root = tk.Tk()

    # Apply ttk dark theme where possible
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:
        pass
    style.configure("TProgressbar", troughcolor=SURFACE, background=ACCENT, thickness=12)
    style.configure("TScale", background=BG, troughcolor=SURFACE)
    style.configure("TCombobox", fieldbackground=SURFACE, background=SURFACE,
                    foreground=TEXT, selectbackground=ACCENT)
    style.configure("TSeparator", background=BORDER)

    app = ConverterApp(root)

    # FFmpeg check happens after mainloop starts so the window is visible first
    root.after(200, lambda: _check_ffmpeg_on_startup(root))

    root.mainloop()


if __name__ == "__main__":
    main()
