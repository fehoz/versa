"""versa - compare two text files or pasted texts side by side with coloured differences."""
import difflib
import json
import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

APP = "versa"
COLOURS = {"added": "#d4f7d4", "removed": "#f9d6d6", "changed": "#fff2b8", "filler": "#ececec"}


def config_dir():
    """Return (and create) the per-user config directory for this app."""
    if os.name == "nt":
        base = os.environ.get("APPDATA", os.path.expanduser("~"))
    else:
        base = os.path.join(os.path.expanduser("~"), ".config")
    path = os.path.join(base, APP)
    os.makedirs(path, exist_ok=True)
    return path


def normalise(line, ignore_ws):
    return " ".join(line.split()) if ignore_ws else line


def diff_rows(left, right, ignore_ws=False):
    """Align two line lists. Returns rows of (tag, left_line, right_line); None marks a gap."""
    a = [normalise(x, ignore_ws) for x in left]
    b = [normalise(x, ignore_ws) for x in right]
    rows = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            rows += [("equal", left[i1 + k], right[j1 + k]) for k in range(i2 - i1)]
            continue
        size = max(i2 - i1, j2 - j1)
        for k in range(size):
            l = left[i1 + k] if i1 + k < i2 else None
            r = right[j1 + k] if j1 + k < j2 else None
            tag = "changed" if l is not None and r is not None else ("removed" if r is None else "added")
            rows.append((tag, l, r))
    return rows


def change_starts(rows):
    """Row numbers where a run of differing rows begins."""
    return [n for n, row in enumerate(rows)
            if row[0] != "equal" and (n == 0 or rows[n - 1][0] == "equal")]


def unified(left, right, name_a="A", name_b="B"):
    lines = difflib.unified_diff(left, right, name_a, name_b, lineterm="")
    return "\n".join(lines) + "\n"


class Versa(ttk.Frame):
    def __init__(self, root):
        super().__init__(root, padding=6)
        self.pack(fill="both", expand=True)
        self.root = root
        self.names = ["A", "B"]
        self.lines = [[], []]
        self.rows, self.starts, self.current = [], [], -1
        self.state_file = os.path.join(config_dir(), "state.json")
        state = self.load_state()
        self.last_dir = state.get("last_dir", os.path.expanduser("~"))
        self.ignore_ws = tk.BooleanVar(value=state.get("ignore_ws", False))
        self.status = tk.StringVar(value="Open two files, or paste text into each side.")
        self.build()
        self.ignore_ws.trace_add("write", lambda *_: self.compare())
        for key in ("<F3>", "<Control-g>"):
            root.bind(key, lambda e: self.jump(1))
        for key in ("<Shift-F3>", "<Control-G>"):
            root.bind(key, lambda e: self.jump(-1))
        root.bind("<Control-s>", lambda e: self.export())
        root.protocol("WM_DELETE_WINDOW", self.close)

    def build(self):
        bar = ttk.Frame(self)
        bar.pack(fill="x")
        for side, label in ((0, "Open A"), (1, "Open B")):
            ttk.Button(bar, text=label, command=lambda s=side: self.open_file(s)).pack(side="left")
            ttk.Button(bar, text="Paste", command=lambda s=side: self.paste(s)).pack(side="left", padx=(2, 10))
        ttk.Checkbutton(bar, text="Ignore whitespace", variable=self.ignore_ws).pack(side="left")
        ttk.Button(bar, text="Export unified diff", command=self.export).pack(side="right")
        ttk.Button(bar, text="Next change", command=lambda: self.jump(1)).pack(side="right", padx=4)
        ttk.Button(bar, text="Previous change", command=lambda: self.jump(-1)).pack(side="right")
        body = ttk.Frame(self)
        body.pack(fill="both", expand=True, pady=6)
        self.panes = []
        for _ in range(2):
            pane = tk.Text(body, width=50, height=24, wrap="none", state="disabled", font="TkFixedFont")
            for tag, colour in COLOURS.items():
                pane.tag_configure(tag, background=colour)
            pane.tag_configure("current", background="#9ec9ff")
            pane.config(yscrollcommand=self.on_scroll)
            pane.bind("<MouseWheel>", self.wheel)
            pane.bind("<Button-4>", self.wheel)
            pane.bind("<Button-5>", self.wheel)
            self.panes.append(pane)
        self.scroll = ttk.Scrollbar(body, command=self.yview)
        self.panes[0].pack(side="left", fill="both", expand=True)
        self.scroll.pack(side="left", fill="y")
        self.panes[1].pack(side="left", fill="both", expand=True)
        ttk.Label(self, textvariable=self.status).pack(fill="x")

    def yview(self, *args):
        for pane in self.panes:
            pane.yview(*args)

    def on_scroll(self, first, last):
        self.scroll.set(first, last)
        for pane in self.panes:
            pane.yview_moveto(first)

    def wheel(self, event):
        step = -1 if (event.num == 4 or getattr(event, "delta", 0) > 0) else 1
        self.yview("scroll", step * 3, "units")
        return "break"

    def open_file(self, side):
        path = filedialog.askopenfilename(initialdir=self.last_dir)
        if not path:
            return
        try:
            with open(path, encoding="utf-8", errors="replace") as handle:
                text = handle.read()
        except OSError as exc:
            messagebox.showerror("versa", "Cannot read file: %s" % exc)
            return
        self.last_dir = os.path.dirname(path)
        self.set_side(side, text, os.path.basename(path))

    def paste(self, side):
        try:
            self.set_side(side, self.root.clipboard_get(), "pasted %s" % "AB"[side])
        except tk.TclError:
            self.status.set("The clipboard has no text.")

    def set_side(self, side, text, name):
        self.lines[side] = text.splitlines()
        self.names[side] = name
        self.compare()

    def compare(self):
        self.rows = diff_rows(self.lines[0], self.lines[1], self.ignore_ws.get())
        self.starts, self.current = change_starts(self.rows), -1
        for side, pane in enumerate(self.panes):
            pane.config(state="normal")
            pane.delete("1.0", "end")
            for tag, l, r in self.rows:
                text = (l, r)[side]
                shown = "filler" if text is None else ("" if tag == "equal" else tag)
                pane.insert("end", "%s\n" % (text or ""), shown)
            pane.config(state="disabled")
        total = len(self.starts)
        self.status.set("%s vs %s: %d change%s" % (self.names[0], self.names[1], total, "" if total == 1 else "s"))

    def jump(self, step):
        if not self.starts:
            return
        self.current = (self.current + step) % len(self.starts)
        row = self.starts[self.current] + 1
        for pane in self.panes:
            pane.see("%d.0" % row)
            pane.yview_moveto(max(0, (row - 5) / max(1, len(self.rows))))
        self.status.set("Change %d of %d" % (self.current + 1, len(self.starts)))

    def export(self):
        path = filedialog.asksaveasfilename(defaultextension=".diff", initialdir=self.last_dir)
        if path:
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(unified(self.lines[0], self.lines[1], self.names[0], self.names[1]))
            self.status.set("Saved %s" % path)

    def load_state(self):
        try:
            with open(self.state_file, encoding="utf-8") as handle:
                return json.load(handle)
        except (OSError, ValueError):
            return {}

    def close(self):
        try:
            with open(self.state_file, "w", encoding="utf-8") as handle:
                json.dump({"last_dir": self.last_dir, "ignore_ws": self.ignore_ws.get()}, handle)
        except OSError:
            pass
        self.root.destroy()


def main():
    root = tk.Tk()
    root.title("versa")
    Versa(root)
    root.mainloop()


if __name__ == "__main__":
    main()
