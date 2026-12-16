from __future__ import annotations

import argparse
import ctypes
import os
import shutil
import sys
import tempfile
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk
from typing import Sequence

try:
    import ximu3
except ImportError as exc:  # pragma: no cover - exercised at runtime
    raise SystemExit(
        "The official 'ximu3' package is required to convert .ximu3 files. "
        "Install it with 'pip install ximu3' and try again."
    ) from exc

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
except ImportError:  # pragma: no cover - drag and drop is optional; browsing still works
    DND_FILES = None
    TkinterDnD = None

BACKGROUND = "#16171b"
PANEL = "#1f2127"
FIELD = "#2a2d35"
BORDER = "#3a3e49"
TEXT = "#e8eaf0"
MUTED = "#8b91a1"
ACCENT = "#2dd4bf"
ACCENT_HOVER = "#5eead4"
DANGER = "#f87171"
SUCCESS = "#4ade80"

FONT = "Segoe UI"
FONT_BOLD = "Segoe UI Semibold"


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert x-IMU3 .ximu3 files into CSV output. Run without files to open the graphical converter.",
    )
    parser.add_argument(
        "files",
        nargs="*",
        help="One or more .ximu3 files to convert. Omit to open the graphical converter.",
    )
    parser.add_argument(
        "-d",
        "--destination",
        help="Directory where the converted CSV output will be written. Defaults to the input file directory for a single file, otherwise the current working directory.",
    )
    parser.add_argument(
        "-n",
        "--name",
        help="Name of the output folder created for a single input file. Defaults to the input filename stem. Cannot be used with multiple files.",
    )
    return parser.parse_args(argv)


def validate_files(file_paths: Sequence[str]) -> list[Path]:
    files = [Path(file_path).expanduser().resolve() for file_path in file_paths]

    missing_files = [str(file_path) for file_path in files if not file_path.is_file()]
    if missing_files:
        missing_text = "\n".join(missing_files)
        raise SystemExit(f"These input files do not exist:\n{missing_text}")

    return files


def default_destination(files: Sequence[Path], destination: str | None) -> Path:
    if destination:
        return Path(destination).expanduser().resolve()
    if len(files) == 1:
        return files[0].parent
    return Path.cwd().resolve()


def default_output_folder() -> Path:
    downloads = Path.home() / "Downloads"
    return downloads if downloads.is_dir() else Path.home()


def output_name(file_path: Path, name: str | None) -> str:
    return name or file_path.stem


def format_progress(progress: ximu3.FileConverterProgress) -> str:
    status = ximu3.file_converter_status_to_string(progress.status)
    return ", ".join(
        [
            status,
            f"{progress.percentage:.1f}%",
            f"{progress.bytes_processed} of {progress.bytes_total} bytes",
        ]
    )


def convert(files: Sequence[Path], destination: Path, name: str) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    ximu3.FileConverter.convert(
        str(destination),
        name,
        [str(file_path) for file_path in files],
    )


class ConverterApp:
    def __init__(self, root: tk.Tk, initial_files: Sequence[Path] = ()) -> None:
        self.root = root
        self.files: list[Path] = []
        self.destination = default_output_folder()
        self.last_output: Path | None = None
        self.pending_files: list[Path] = []
        self.completed_count = 0
        self.file_converter: ximu3.FileConverter | None = None
        self.latest_progress: ximu3.FileConverterProgress | None = None
        self.converting = False
        self.staging_dir: Path | None = None  # temporary folder on C: where files are converted first
        self.current_output: Path | None = None
        self.converted_paths: list[Path] = []
        self.move_thread: threading.Thread | None = None
        self.move_error: Exception | None = None

        root.title("x-IMU3 CSV Converter")
        root.geometry("560x640")
        root.minsize(520, 600)
        root.configure(bg=BACKGROUND)

        self._configure_styles()
        self._build()
        self.add_files([str(path) for path in initial_files])
        self._refresh()

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(
            "Dark.Horizontal.TProgressbar",
            background=ACCENT,
            troughcolor=FIELD,
            bordercolor=FIELD,
            lightcolor=ACCENT,
            darkcolor=ACCENT,
        )
        style.configure(
            "Dark.Vertical.TScrollbar",
            background=FIELD,
            troughcolor=PANEL,
            bordercolor=PANEL,
            arrowcolor=MUTED,
        )

    def _button(self, parent: tk.Misc, text: str, command, primary: bool = False) -> tk.Button:
        background = ACCENT if primary else FIELD
        foreground = BACKGROUND if primary else TEXT
        hover = ACCENT_HOVER if primary else BORDER
        button = tk.Button(
            parent,
            text=text,
            command=command,
            bg=background,
            fg=foreground,
            activebackground=hover,
            activeforeground=foreground,
            relief="flat",
            bd=0,
            padx=16,
            pady=6,
            cursor="hand2",
            font=(FONT_BOLD, 10),
        )
        button.bind("<Enter>", lambda _e: button.configure(bg=hover) if button["state"] == "normal" else None)
        button.bind("<Leave>", lambda _e: button.configure(bg=background) if button["state"] == "normal" else None)
        return button

    def _build(self) -> None:
        outer = tk.Frame(self.root, bg=BACKGROUND, padx=24, pady=20)
        outer.pack(fill="both", expand=True)

        tk.Label(outer, text="x-IMU3 CSV Converter", bg=BACKGROUND, fg=TEXT, font=(FONT_BOLD, 18), anchor="w").pack(fill="x")
        tk.Label(outer, text="Convert .ximu3 recordings to CSV", bg=BACKGROUND, fg=MUTED, font=(FONT, 10), anchor="w").pack(fill="x", pady=(0, 16))

        self.drop_zone = tk.Frame(
            outer,
            bg=PANEL,
            highlightthickness=2,
            highlightbackground=BORDER,
            highlightcolor=ACCENT,
            height=120,
        )
        self.drop_zone.pack(fill="x")
        self.drop_zone.pack_propagate(False)
        tk.Label(self.drop_zone, text="Drop .ximu3 files here", bg=PANEL, fg=TEXT, font=(FONT, 12)).pack(pady=(20, 6))
        self.browse_button = self._button(self.drop_zone, "Browse files…", self.browse_files)
        self.browse_button.pack()

        header = tk.Frame(outer, bg=BACKGROUND)
        header.pack(fill="x", pady=(18, 6))
        tk.Label(header, text="Selected files", bg=BACKGROUND, fg=TEXT, font=(FONT_BOLD, 11)).pack(side="left")
        self.count_label = tk.Label(header, text="", bg=BACKGROUND, fg=MUTED, font=(FONT, 10))
        self.count_label.pack(side="left", padx=8)
        self.clear_button = self._button(header, "Clear", self.clear_files)
        self.clear_button.pack(side="right")

        list_frame = tk.Frame(outer, bg=PANEL)
        list_frame.pack(fill="both", expand=True)
        self.listbox = tk.Listbox(
            list_frame,
            bg=PANEL,
            fg=TEXT,
            selectbackground=ACCENT,
            selectforeground=BACKGROUND,
            highlightthickness=0,
            bd=0,
            relief="flat",
            activestyle="none",
            font=(FONT, 10),
            selectmode="extended",
        )
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.listbox.yview, style="Dark.Vertical.TScrollbar")
        self.listbox.configure(yscrollcommand=scrollbar.set)
        self.listbox.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        scrollbar.pack(side="right", fill="y", pady=8, padx=(0, 8))
        self.listbox.bind("<Delete>", lambda _e: self.remove_selected())

        tk.Label(outer, text="Output folder", bg=BACKGROUND, fg=TEXT, font=(FONT_BOLD, 11), anchor="w").pack(fill="x", pady=(18, 6))
        row = tk.Frame(outer, bg=BACKGROUND)
        row.pack(fill="x")
        self.destination_var = tk.StringVar()
        tk.Entry(
            row,
            textvariable=self.destination_var,
            state="readonly",
            readonlybackground=FIELD,
            fg=TEXT,
            relief="flat",
            bd=0,
            font=(FONT, 10),
            highlightthickness=1,
            highlightbackground=BORDER,
        ).pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 8))
        self.change_button = self._button(row, "Change…", self.choose_destination)
        self.change_button.pack(side="right")

        self.progress = ttk.Progressbar(outer, style="Dark.Horizontal.TProgressbar", mode="determinate", maximum=100)
        self.progress.pack(fill="x", pady=(22, 8), ipady=2)

        bottom = tk.Frame(outer, bg=BACKGROUND)
        bottom.pack(fill="x")
        self.status_label = tk.Label(bottom, text="", bg=BACKGROUND, fg=MUTED, font=(FONT, 10), anchor="w", justify="left", wraplength=300)
        self.status_label.pack(side="left", fill="x", expand=True)
        self.convert_button = self._button(bottom, "Convert", self.start_conversion, primary=True)
        self.convert_button.pack(side="right")
        self.open_button = self._button(bottom, "Open folder", self.open_output)

        if DND_FILES is not None:
            self._register_drop_targets(self.drop_zone)
            self._register_drop_targets(self.listbox)

    def _register_drop_targets(self, widget: tk.Misc) -> None:
        widget.drop_target_register(DND_FILES)
        widget.dnd_bind("<<Drop>>", self.on_drop)
        widget.dnd_bind("<<DropEnter>>", self.on_drop_enter)
        widget.dnd_bind("<<DropLeave>>", self.on_drop_leave)
        if widget is self.drop_zone:
            for child in widget.winfo_children():
                self._register_drop_targets(child)

    def on_drop_enter(self, event):
        self.drop_zone.configure(highlightbackground=ACCENT)
        return event.action

    def on_drop_leave(self, event):
        self.drop_zone.configure(highlightbackground=BORDER)
        return event.action

    def on_drop(self, event):
        self.drop_zone.configure(highlightbackground=BORDER)
        self.add_files(self.root.tk.splitlist(event.data))
        return event.action

    def add_files(self, raw_paths: Sequence[str]) -> None:
        if self.converting:
            return

        candidates: list[Path] = []
        for raw in raw_paths:
            path = Path(raw).expanduser().resolve()
            if path.is_dir():
                candidates.extend(sorted(path.glob("*.ximu3")))
            else:
                candidates.append(path)

        new_files = [path for path in candidates if path.suffix.lower() == ".ximu3" and path.is_file()]
        skipped = len(candidates) - len(new_files)

        for path in new_files:
            if path not in self.files:
                self.files.append(path)

        self._refresh()
        if skipped:
            self._set_status(f"Ignored {skipped} item(s) that are not .ximu3 files.", DANGER)

    def browse_files(self) -> None:
        if self.converting:
            return
        paths = filedialog.askopenfilenames(
            title="Select x-IMU3 files",
            filetypes=[("x-IMU3 data", "*.ximu3"), ("All files", "*.*")],
        )
        self.add_files(paths)

    def choose_destination(self) -> None:
        if self.converting:
            return
        folder = filedialog.askdirectory(title="Select output folder", initialdir=str(self.destination))
        if folder:
            self.destination = Path(folder)
            self._refresh()

    def clear_files(self) -> None:
        if self.converting:
            return
        self.files.clear()
        self._refresh()

    def remove_selected(self) -> None:
        if self.converting:
            return
        for index in reversed(self.listbox.curselection()):
            del self.files[index]
        self._refresh()

    def open_output(self) -> None:
        target = self.last_output or self.destination
        if sys.platform == "win32":
            os.startfile(target)  # type: ignore[attr-defined]

    def start_conversion(self) -> None:
        if self.converting:
            return
        if not self.files:
            self._set_status("Add at least one .ximu3 file to convert.", DANGER)
            return

        self.converting = True
        self.open_button.pack_forget()
        self.convert_button.configure(state="disabled", text="Converting…", bg=FIELD, fg=MUTED, cursor="arrow")
        self.progress["value"] = 0
        self._refresh()
        self._set_status("Converting…", MUTED)

        self.pending_files = list(self.files)
        self.completed_count = 0
        self.converted_paths = []
        # Network and external drives can be slow to write to, so convert locally first and move the results at the end.
        self.staging_dir = Path(tempfile.mkdtemp(prefix="x-IMU3 CSV "))
        self._start_next()

    def _start_next(self) -> None:
        file_path = self.pending_files.pop(0)
        self.latest_progress = None
        name = output_name(file_path, None)
        self.current_output = self.staging_dir / name
        try:
            self.file_converter = ximu3.FileConverter(
                str(self.staging_dir),
                name,
                [str(file_path)],
                self._on_progress,
            )
        except Exception as exc:  # surface any converter failure in the UI
            self._finish("error", str(exc), None)
            return

        self.root.after(100, self._poll)

    def _on_progress(self, progress: ximu3.FileConverterProgress) -> None:
        # Runs on the converter's native thread, so only store the value; the Tk loop reads it in _poll.
        self.latest_progress = progress

    def _poll(self) -> None:
        progress = self.latest_progress
        if progress is None or progress.status == ximu3.FILE_CONVERTER_STATUS_IN_PROGRESS:
            if progress is not None:
                total = self.completed_count + len(self.pending_files) + 1
                self.progress["value"] = (self.completed_count + progress.percentage / 100) / total * 100
                if progress.percentage >= 100:
                    self._set_status(f"Finishing {self.completed_count + 1} of {total}… writing CSV files", MUTED)
                else:
                    self._set_status(f"File {self.completed_count + 1} of {total}: {format_progress(progress)}", MUTED)
            self.root.after(100, self._poll)
            return

        if progress.status != ximu3.FILE_CONVERTER_STATUS_COMPLETE:
            self._finish("done", progress, None)
            return

        self.completed_count += 1
        self.converted_paths.append(self.current_output)  # type: ignore[arg-type]
        if self.pending_files:
            self._start_next()
        else:
            self._start_move()

    def _start_move(self) -> None:
        self._set_status(f"Moving converted files to {self.destination}…", MUTED)
        self.move_error = None
        self.move_thread = threading.Thread(target=self._move_outputs, daemon=True)
        self.move_thread.start()
        self.root.after(100, self._poll_move)

    def _move_outputs(self) -> None:
        # Runs off the Tk thread so a slow copy to the destination does not freeze the window.
        try:
            self.destination.mkdir(parents=True, exist_ok=True)
            for source in self.converted_paths:
                target = self.destination / source.name
                if target.exists():
                    raise FileExistsError(f"'{target}' already exists")
                shutil.move(str(source), str(target))
            shutil.rmtree(self.staging_dir, ignore_errors=True)
        except Exception as exc:
            self.move_error = exc

    def _poll_move(self) -> None:
        if self.move_thread is not None and self.move_thread.is_alive():
            self.root.after(100, self._poll_move)
            return

        if self.move_error is not None:
            self._finish("error", f"{self.move_error}. Converted files remain in {self.staging_dir}", None)
        else:
            self._finish("done", self.latest_progress, self.destination)

    def _finish(self, kind: str, payload: object, output: Path | None) -> None:
        self.converting = False
        self.file_converter = None
        self.convert_button.configure(state="normal", text="Convert", bg=ACCENT, fg=BACKGROUND, cursor="hand2")
        self._refresh()

        if kind == "done" and isinstance(payload, ximu3.FileConverterProgress) and payload.status == ximu3.FILE_CONVERTER_STATUS_COMPLETE:
            self.progress["value"] = 100
            self.last_output = output
            self._set_status(f"Done. Saved to {output}", SUCCESS)
            self.open_button.pack(side="right", padx=(0, 8), before=self.convert_button)
        else:
            self.progress["value"] = 0
            message = payload if kind == "error" else format_progress(payload)  # type: ignore[arg-type]
            self._set_status(f"Conversion failed: {message}", DANGER)

    def _set_status(self, text: str, color: str) -> None:
        self.status_label.configure(text=text, fg=color)

    def _refresh(self) -> None:
        self.listbox.delete(0, tk.END)
        for path in self.files:
            self.listbox.insert(tk.END, path.name)
        count = len(self.files)
        self.count_label.configure(text=f"({count})" if count else "")
        self.destination_var.set(str(self.destination))

        state = "disabled" if self.converting else "normal"
        self.browse_button.configure(state=state)
        self.clear_button.configure(state=state)
        self.change_button.configure(state=state)
        if not self.converting:
            self._set_status(
                f"Ready to convert {count} file(s)." if count else "Add .ximu3 files to get started.",
                MUTED,
            )
            self.convert_button.configure(state="normal" if count else "disabled", bg=ACCENT if count else FIELD, fg=BACKGROUND if count else MUTED)


def launch_gui(initial_files: Sequence[Path] = ()) -> int:
    if sys.platform == "win32":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)  # type: ignore[attr-defined]
        except (AttributeError, OSError):
            pass

    root = TkinterDnD.Tk() if TkinterDnD is not None else tk.Tk()
    ConverterApp(root, initial_files)
    root.mainloop()
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)

    if not args.files:
        return launch_gui()

    files = validate_files(args.files)
    if args.name and len(files) > 1:
        raise SystemExit("--name can only be used with a single file; each output folder is named after its input file.")
    destination = default_destination(files, args.destination)

    for file_path in files:
        name = output_name(file_path, args.name)
        convert([file_path], destination, name)
        print(f"CSV output written under: {destination / name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())