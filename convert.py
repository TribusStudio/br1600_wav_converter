"""Boss BR-1600 .VR8 to .WAV converter (macOS GUI).

Pick a .VR8 file (File…) or a whole folder of them (Folder…), press OK, and .wav files are
written next to the originals. The window stays open so you can convert more; press Cancel
(or Esc) to exit.
"""

import os
import queue
import threading
import tkinter as tk
import wave
from tkinter import filedialog, messagebox, ttk

APP_TITLE = "BR-1600 VR8 → WAV"

# BR-1600 VR8 tracks are raw 16-bit mono PCM at 44.1 kHz.
CHANNELS = 1
SAMPLE_WIDTH = 2  # bytes
FRAME_RATE = 44100
CHUNK_SIZE = 4 * 1024 * 1024  # stream in 4 MB chunks so large takes don't load fully into memory


def output_path_for(src):
    """TAKE001.VR8 -> TAKE001.wav (same folder)."""
    base, _ = os.path.splitext(src)
    return base + ".wav"


def find_vr8_files(folder, recursive=False):
    """Return sorted paths of .VR8 files (any case) in `folder`, optionally including subfolders."""
    found = []
    if recursive:
        for dirpath, dirnames, filenames in os.walk(folder):
            dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
            found.extend(os.path.join(dirpath, f) for f in filenames if f.lower().endswith(".vr8"))
    else:
        for f in os.listdir(folder):
            path = os.path.join(folder, f)
            if f.lower().endswith(".vr8") and os.path.isfile(path):
                found.append(path)
    return sorted(found)


def convert_vr8(src, dst, progress=None):
    """Wrap the raw PCM in `src` with a WAV header and write it to `dst`.

    `progress`, if given, is called with the number of bytes copied so far.
    """
    done = 0
    with open(src, "rb") as inp, wave.open(dst, "wb") as out:
        out.setnchannels(CHANNELS)
        out.setsampwidth(SAMPLE_WIDTH)
        out.setframerate(FRAME_RATE)
        while True:
            chunk = inp.read(CHUNK_SIZE)
            if not chunk:
                break
            out.writeframesraw(chunk)
            done += len(chunk)
            if progress:
                progress(done)


class ConverterApp:
    def __init__(self, root):
        self.root = root
        self.events = queue.Queue()
        self.last_dir = os.path.expanduser("~")
        self.busy = False

        root.title(APP_TITLE)
        root.resizable(False, False)

        frame = ttk.Frame(root, padding=16)
        frame.grid(sticky="nsew")

        ttk.Label(frame, text="VR8 file or folder to convert:").grid(row=0, column=0, columnspan=3, sticky="w")

        self.path_var = tk.StringVar()
        self.path_var.trace_add("write", lambda *_: self._update_buttons())
        self.entry = ttk.Entry(frame, textvariable=self.path_var, width=50)
        self.entry.grid(row=1, column=0, sticky="ew", pady=(4, 0))
        self.file_btn = ttk.Button(frame, text="File…", command=self.browse_file)
        self.file_btn.grid(row=1, column=1, padx=(8, 0), pady=(4, 0))
        self.folder_btn = ttk.Button(frame, text="Folder…", command=self.browse_folder)
        self.folder_btn.grid(row=1, column=2, padx=(4, 0), pady=(4, 0))

        self.recursive_var = tk.BooleanVar(value=False)
        self.recursive_chk = ttk.Checkbutton(
            frame, text="Include subfolders (when converting a folder)", variable=self.recursive_var
        )
        self.recursive_chk.grid(row=2, column=0, columnspan=3, sticky="w", pady=(8, 0))

        self.progress = ttk.Progressbar(frame, mode="determinate", maximum=1.0)
        self.progress.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(12, 0))

        self.status_var = tk.StringVar(value="Choose a .VR8 file or a folder.")
        ttk.Label(frame, textvariable=self.status_var, foreground="gray").grid(
            row=4, column=0, columnspan=3, sticky="w", pady=(4, 0)
        )

        buttons = ttk.Frame(frame)
        buttons.grid(row=5, column=0, columnspan=3, sticky="e", pady=(16, 0))
        self.quit_btn = ttk.Button(buttons, text="Cancel", command=self.quit)
        self.quit_btn.grid(row=0, column=0)
        self.convert_btn = ttk.Button(buttons, text="OK", command=self.convert, default="active")
        self.convert_btn.grid(row=0, column=1, padx=(8, 0))

        root.bind("<Return>", lambda _e: self.convert())
        root.bind("<Escape>", lambda _e: self.quit())
        root.protocol("WM_DELETE_WINDOW", self.quit)

        self._update_buttons()
        self.root.after(100, self._poll_events)

    # --- UI actions -------------------------------------------------------

    def browse_file(self):
        path = filedialog.askopenfilename(
            parent=self.root,
            title="Select a BR-1600 .VR8 file",
            initialdir=self.last_dir,
            filetypes=[("BR-1600 VR8 files", "*.VR8 *.vr8"), ("All files", "*")],
        )
        if path:  # empty string means the dialog was cancelled
            self._set_path(path, os.path.dirname(path))

    def browse_folder(self):
        path = filedialog.askdirectory(
            parent=self.root, title="Select a folder containing .VR8 files", initialdir=self.last_dir, mustexist=True
        )
        if path:
            self._set_path(path, path)

    def _set_path(self, path, last_dir):
        self.path_var.set(path)
        self.last_dir = last_dir
        self.status_var.set("Ready to convert.")
        self.progress["value"] = 0

    def convert(self):
        if self.busy:
            return
        target = self.path_var.get().strip()
        if not target:
            return

        if os.path.isdir(target):
            sources = find_vr8_files(target, self.recursive_var.get())
            if not sources:
                where = "this folder or its subfolders" if self.recursive_var.get() else "this folder"
                messagebox.showinfo(APP_TITLE, f"No .VR8 files found in {where}:\n{target}", parent=self.root)
                return
        elif os.path.isfile(target):
            if not target.lower().endswith(".vr8") and not messagebox.askyesno(
                APP_TITLE, "This file doesn't have a .VR8 extension.\nConvert it anyway?", parent=self.root
            ):
                return
            sources = [target]
        else:
            messagebox.showerror(APP_TITLE, f"File or folder not found:\n{target}", parent=self.root)
            return

        jobs = [(src, output_path_for(src)) for src in sources]
        existing = [dst for _, dst in jobs if os.path.exists(dst)]
        skipped = 0
        if existing:
            if len(jobs) == 1:
                if not messagebox.askyesno(
                    APP_TITLE, f"{os.path.basename(existing[0])} already exists.\nOverwrite it?", parent=self.root
                ):
                    return
            else:
                answer = messagebox.askyesnocancel(
                    APP_TITLE,
                    f"{len(existing)} of {len(jobs)} WAV files already exist.\n\n"
                    "Yes: overwrite them\nNo: skip them and convert the rest\nCancel: stop",
                    parent=self.root,
                )
                if answer is None:
                    return
                if answer is False:
                    jobs = [(s, d) for s, d in jobs if not os.path.exists(d)]
                    skipped = len(existing)
                    if not jobs:
                        messagebox.showinfo(APP_TITLE, "Nothing to convert — all WAV files already exist.", parent=self.root)
                        return

        self._set_busy(True)
        self.progress["value"] = 0
        threading.Thread(target=self._worker, args=(jobs, skipped), daemon=True).start()

    def quit(self):
        if self.busy and not messagebox.askyesno(
            APP_TITLE, "A conversion is in progress. Quit anyway?", parent=self.root
        ):
            return
        self.root.destroy()

    # --- background work --------------------------------------------------

    def _worker(self, jobs, skipped):
        sizes = [os.path.getsize(src) for src, _ in jobs]
        total = sum(sizes) or 1
        before = 0
        saved, failed = [], []
        for i, ((src, dst), size) in enumerate(zip(jobs, sizes), start=1):
            self.events.put(("status", f"Converting {i} of {len(jobs)}: {os.path.basename(src)}"))
            try:
                convert_vr8(src, dst, progress=lambda n, b=before: self.events.put(("progress", (b + n) / total)))
            except Exception as exc:  # keep going; report failures at the end
                try:
                    os.remove(dst)  # don't leave a half-written WAV behind
                except OSError:
                    pass
                failed.append((src, str(exc)))
            else:
                saved.append(dst)
            before += size
            self.events.put(("progress", before / total))
        self.events.put(("done", (saved, failed, skipped)))

    def _poll_events(self):
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "progress":
                    self.progress["value"] = value
                elif kind == "status":
                    self.status_var.set(value)
                elif kind == "done":
                    self._finish(*value)
        except queue.Empty:
            pass
        self.root.after(100, self._poll_events)

    def _finish(self, saved, failed, skipped):
        self._set_busy(False)
        if not failed:
            if len(saved) == 1:
                msg = f"Conversion successful!\n\nSaved:\n{saved[0]}"
            else:
                msg = f"Conversion successful!\n\nConverted {len(saved)} files."
            if skipped:
                msg += f"\nSkipped {skipped} existing WAV file{'s' if skipped != 1 else ''}."
            messagebox.showinfo(APP_TITLE, msg, parent=self.root)
        else:
            lines = "\n".join(f"• {os.path.basename(src)}: {err}" for src, err in failed[:10])
            if len(failed) > 10:
                lines += f"\n…and {len(failed) - 10} more"
            msg = f"Converted {len(saved)} file{'s' if len(saved) != 1 else ''}, {len(failed)} failed:\n\n{lines}"
            messagebox.showerror(APP_TITLE, msg, parent=self.root)
        self.path_var.set("")
        self.progress["value"] = 0
        self.status_var.set("Choose another .VR8 file or folder.")

    def _set_busy(self, busy):
        self.busy = busy
        for widget in (self.file_btn, self.folder_btn, self.entry, self.recursive_chk):
            widget.state(["disabled"] if busy else ["!disabled"])
        self._update_buttons()

    def _update_buttons(self):
        ready = bool(self.path_var.get().strip()) and not self.busy
        self.convert_btn.state(["!disabled"] if ready else ["disabled"])


def main():
    root = tk.Tk()
    ConverterApp(root)
    root.lift()
    root.attributes("-topmost", True)
    root.after(200, lambda: root.attributes("-topmost", False))
    root.mainloop()


if __name__ == "__main__":
    main()
