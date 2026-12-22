"""Window of the migration assistant (FhReport_to_Foothold.exe). The work is in migrate_to_foothold.py.

`--check <file>` is the self-test of the built exe: it starts Tk, writes OK to <file> and ends.
"""
from __future__ import annotations

import contextlib
import io
import os
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

import migrate_to_foothold as core

TITLE = "Fh_Report to Foothold"


def detect() -> str:
    """The first usual place that holds a DCSServerBot, or nothing."""
    home = Path(os.path.expanduser("~"))
    places = [Path(f"{d}:\\DCSServerBot") for d in "CDEFGL"] + [home / "DCSServerBot", home / "Documents" / "DCSServerBot"]
    return next((str(p) for p in places if (p / "config" / "main.yaml").is_file()), "")


def run(folder: str, confirm, show) -> int:
    """Migrate `folder`. `confirm(plan) -> bool` asks before changing anything; `show(text, ok)` reports."""
    out = io.StringIO()
    asked = []

    def ask(_prompt):
        asked.append(len(out.getvalue()))
        return "y" if confirm(f"{folder}\n{out.getvalue()}\nContinue?") else "n"

    try:
        with contextlib.redirect_stdout(out):
            code = core.migrate(Path(folder), ask=ask)
    except Exception as e:                              # a locked or unreadable file
        show(f"{out.getvalue()}\nERROR: {e}", False)
        return 1
    show(out.getvalue()[asked[0] if asked else 0:].strip(), code == 0)
    return code


def main() -> None:
    root = tk.Tk()
    root.title(TITLE)
    root.resizable(False, False)
    folder = tk.StringVar(value=detect())

    def browse():
        chosen = filedialog.askdirectory(title="DCSServerBot folder", initialdir=folder.get() or None)
        if chosen:
            folder.set(os.path.normpath(chosen))

    def migrate():
        if not folder.get().strip():
            messagebox.showwarning(TITLE, "Choose your DCSServerBot folder first.")
            return
        run(folder.get().strip().strip('"'),
            lambda plan: messagebox.askyesno(TITLE, plan),
            lambda text, ok: (messagebox.showinfo if ok else messagebox.showwarning)(TITLE, text))

    tk.Label(root, justify="left", text="Move your Fh_Report configuration to the Foothold plugin of DCSServerBot.\n"
             "Stop DCSServerBot first. Copies of your files are kept.").grid(columnspan=2, padx=12, pady=10, sticky="w")
    tk.Label(root, text="DCSServerBot folder:").grid(row=1, padx=12, sticky="w")
    tk.Entry(root, textvariable=folder, width=60).grid(row=2, padx=12, sticky="we")
    tk.Button(root, text="Browse...", command=browse).grid(row=2, column=1, padx=(0, 12))
    tk.Button(root, text="Migrate", width=16, command=migrate).grid(row=3, columnspan=2, pady=12)
    root.mainloop()


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--check":
        tk.Tk().destroy()
        Path(sys.argv[2]).write_text("OK", encoding="ascii")
    else:
        main()
