"""Tkinter front-end - no third-party UI deps, still ships as a 12 MB exe."""
from __future__ import annotations

import csv
import os
import queue
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import APP_NAME, TAGLINE, __version__
from .recycle import permanent, recycle
from .rules import STRATEGIES, plan
from .scanner import Group, Options, Result, fmt_speed, human, scan

BG = "#f6f7f9"
CARD = "#ffffff"
INK = "#0f172a"
MUTED = "#64748b"
ACCENT = "#0e7490"
ACCENT_HOVER = "#155e75"
DANGER = "#b91c1c"
CHECK = "\u2611"
UNCHECK = "\u2610"


class DupeScopeApp(tk.Tk):
    def __init__(self, initial_path: str | None = None, autoscan: bool = False,
                 demo: bool = False):
        super().__init__()
        self.title(f"{APP_NAME} {__version__} - {TAGLINE}")
        self.geometry("1140x740")
        self.minsize(920, 560)
        self.configure(bg=BG)

        self.result: Result = Result()
        self.groups: list[Group] = []
        self.selected: set[int] = set()
        self.queue: queue.Queue = queue.Queue()
        self.cancel = threading.Event()
        self.worker: threading.Thread | None = None
        self._last_progress = 0.0

        self._style()
        self._build()
        if demo:
            self._seed_demo()
        elif initial_path:
            self.path_var.set(initial_path)
            if autoscan:
                self.after(300, self.start_scan)
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(120, self._drain)

    # ------------------------------------------------------------------ ui
    def _style(self) -> None:
        st = ttk.Style(self)
        try:
            st.theme_use("clam")
        except tk.TclError:
            pass
        st.configure("TFrame", background=BG)
        st.configure("Card.TFrame", background=CARD)
        st.configure("TLabel", background=BG, foreground=INK, font=("Segoe UI", 9))
        st.configure("Card.TLabel", background=CARD, foreground=INK, font=("Segoe UI", 9))
        st.configure("H1.TLabel", background=INK, foreground="#ffffff",
                     font=("Segoe UI Semibold", 15))
        st.configure("Sub.TLabel", background=INK, foreground="#94a3b8",
                     font=("Segoe UI", 9))
        st.configure("Waste.TLabel", background=CARD, foreground=DANGER,
                     font=("Segoe UI Semibold", 11))
        st.configure("Muted.TLabel", background=CARD, foreground=MUTED,
                     font=("Segoe UI", 8))
        st.configure("TCheckbutton", background=BG, font=("Segoe UI", 9))
        st.configure("TButton", font=("Segoe UI", 9), padding=(10, 4))
        st.configure("Accent.TButton", font=("Segoe UI Semibold", 9),
                     background=ACCENT, foreground="#ffffff", padding=(14, 6), borderwidth=0)
        st.map("Accent.TButton", background=[("active", ACCENT_HOVER), ("disabled", "#94a3b8")])
        st.configure("Danger.TButton", font=("Segoe UI Semibold", 9),
                     background=DANGER, foreground="#ffffff", padding=(14, 6), borderwidth=0)
        st.map("Danger.TButton", background=[("active", "#991b1b"), ("disabled", "#cbd5e1")])
        st.configure("Treeview", font=("Segoe UI", 9), rowheight=23,
                     background=CARD, fieldbackground=CARD, borderwidth=0)
        st.configure("Treeview.Heading", font=("Segoe UI Semibold", 9),
                     background="#eef2f7", foreground=INK, relief="flat")
        st.map("Treeview", background=[("selected", "#dbeafe")])
        st.configure("TEntry", padding=3)
        st.configure("Horizontal.TProgressbar", background=ACCENT, troughcolor="#e2e8f0",
                     borderwidth=0, thickness=6)

    def _build(self) -> None:
        head = tk.Frame(self, bg=INK, height=64)
        head.pack(fill="x")
        head.pack_propagate(False)
        left = tk.Frame(head, bg=INK)
        left.pack(side="left", padx=18, pady=10)
        ttk.Label(left, text="DupeScope", style="H1.TLabel").pack(anchor="w")
        ttk.Label(left, text=TAGLINE, style="Sub.TLabel").pack(anchor="w")
        ttk.Label(head, text=f"v{__version__}  ·  100% offline  ·  MIT",
                  style="Sub.TLabel").pack(side="right", padx=18)

        body = ttk.Frame(self, padding=(16, 12, 16, 8))
        body.pack(fill="both", expand=True)

        # path row
        row = ttk.Frame(body)
        row.pack(fill="x")
        ttk.Label(row, text="Folder").pack(side="left", padx=(0, 8))
        self.path_var = tk.StringVar()
        entry = ttk.Entry(row, textvariable=self.path_var)
        entry.pack(side="left", fill="x", expand=True)
        entry.bind("<Return>", lambda e: self.start_scan())
        ttk.Button(row, text="Browse…", command=self.browse).pack(side="left", padx=6)
        self.scan_btn = ttk.Button(row, text="Scan", style="Accent.TButton", command=self.start_scan)
        self.scan_btn.pack(side="left")
        self.cancel_btn = ttk.Button(row, text="Cancel", command=self.cancel_scan, state="disabled")
        self.cancel_btn.pack(side="left", padx=6)

        # options
        opt = ttk.Frame(body, style="Card.TFrame", padding=(12, 8))
        opt.pack(fill="x", pady=(10, 8))
        ttk.Label(opt, text="Min size", style="Card.TLabel").pack(side="left")
        self.minsize_var = tk.StringVar(value="4 KB")
        ttk.Combobox(opt, textvariable=self.minsize_var, width=7, state="readonly",
                     values=["0 B", "1 KB", "4 KB", "64 KB", "1 MB", "10 MB"]).pack(side="left", padx=(6, 14))
        self.hidden_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(opt, text="Include hidden/system", variable=self.hidden_var).pack(side="left", padx=(0, 12))
        self.follow_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(opt, text="Follow links", variable=self.follow_var).pack(side="left", padx=(0, 14))
        ttk.Label(opt, text="Only", style="Card.TLabel").pack(side="left")
        self.ext_var = tk.StringVar()
        ttk.Entry(opt, textvariable=self.ext_var, width=18).pack(side="left", padx=(6, 6))
        ttk.Label(opt, text="e.g. .jpg,.png", style="Muted.TLabel").pack(side="left")
        self.progress = ttk.Progressbar(opt, mode="indeterminate", length=140)
        self.progress.pack(side="right", padx=(8, 0))

        # table
        wrap = ttk.Frame(body, style="Card.TFrame")
        wrap.pack(fill="both", expand=True)
        cols = ("size", "count", "wasted", "action")
        self.tree = ttk.Treeview(wrap, columns=cols, show="tree headings", selectmode="browse")
        self.tree.heading("#0", text="Duplicate set")
        self.tree.column("#0", width=520, minwidth=280)
        for key, label, w, anchor in (("size", "File size", 100, "e"),
                                      ("count", "Copies", 70, "center"),
                                      ("wasted", "Reclaimable", 110, "e"),
                                      ("action", "On delete", 100, "center")):
            self.tree.heading(key, text=label)
            self.tree.column(key, width=w, anchor=anchor, stretch=False)
        self.tree.tag_configure("group", font=("Segoe UI Semibold", 9))
        self.tree.tag_configure("keep", foreground="#15803d")
        self.tree.tag_configure("drop", foreground=DANGER)
        vs = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vs.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vs.pack(side="right", fill="y")
        self.tree.bind("<Button-1>", self._on_click)
        self.tree.bind("<Double-1>", self._open_row)

        # footer
        foot = ttk.Frame(body)
        foot.pack(fill="x", pady=(10, 0))
        self.summary = ttk.Label(foot, text="No scan yet.", style="Waste.TLabel")
        self.summary.pack(side="left")
        ttk.Button(foot, text="Export CSV", command=self.export_csv).pack(side="right")
        self.del_btn = ttk.Button(foot, text="Delete selected", style="Danger.TButton",
                                  command=self.delete_selected, state="disabled")
        self.del_btn.pack(side="right", padx=8)

        pick = ttk.Frame(foot)
        pick.pack(side="right", padx=(0, 12))
        ttk.Label(pick, text="Auto-select").pack(side="left", padx=(0, 6))
        self.strategy = tk.StringVar(value="keep-shortest")
        ttk.Combobox(pick, textvariable=self.strategy, state="readonly", width=14,
                     values=list(STRATEGIES)).pack(side="left")
        ttk.Button(pick, text="Apply", command=self.auto_select).pack(side="left", padx=6)
        self.status = ttk.Label(body, text="Pick a folder and hit Scan.", style="TLabel")
        self.status.pack(fill="x", pady=(6, 0))

    # ------------------------------------------------------------- helpers
    def _min_bytes(self) -> int:
        raw = self.minsize_var.get().replace(",", "")
        num, unit = raw.split(" ")
        return int(float(num) * {"B": 1, "KB": 1024, "MB": 1024 ** 2}[unit])

    def browse(self) -> None:
        p = filedialog.askdirectory(title="Choose a folder to scan")
        if p:
            self.path_var.set(p)

    def _on_close(self) -> None:
        self.cancel.set()
        self.destroy()

    # ---------------------------------------------------------------- scan
    def start_scan(self) -> None:
        if self.worker and self.worker.is_alive():
            return
        root = self.path_var.get().strip().strip('"')
        if not root or not os.path.isdir(root):
            messagebox.showwarning("DupeScope", "Pick an existing folder first.")
            return
        exts = tuple(e.strip().lower() if e.strip().startswith(".") else "." + e.strip().lower()
                     for e in self.ext_var.get().split(",") if e.strip())
        opts = Options(root=root, min_size=self._min_bytes(),
                       include_hidden=self.hidden_var.get(),
                       follow_symlinks=self.follow_var.get(), extensions=exts)
        self.cancel.clear()
        self.tree.delete(*self.tree.get_children())
        self.selected.clear()
        self.del_btn.configure(state="disabled")
        self.scan_btn.configure(state="disabled")
        self.cancel_btn.configure(state="normal")
        self.progress.start(12)
        self.summary.configure(text="Scanning…")
        self.status.configure(text=f"Walking {root}")

        def work():
            try:
                res = scan(opts, progress=self._progress_cb, cancel=self.cancel)
                self.queue.put(("done", res))
            except Exception as e:  # noqa: BLE001 - surfaced in the UI
                self.queue.put(("error", e))

        self.worker = threading.Thread(target=work, name="scan", daemon=True)
        self.worker.start()

    def _progress_cb(self, stage, done, total, path) -> None:
        now = time.time()
        if now - self._last_progress < 0.18 and stage not in ("done",):
            return
        self._last_progress = now
        self.queue.put(("progress", (stage, done, total, path)))

    def cancel_scan(self) -> None:
        self.cancel.set()
        self.status.configure(text="Cancelling…")

    def _drain(self) -> None:
        try:
            while True:
                kind, payload = self.queue.get_nowait()
                if kind == "progress":
                    stage, done, total, path = payload
                    label = {"walk": "Indexing", "quick": "Quick-hashing",
                             "hash": "Verifying", "done": "Done"}.get(stage, stage)
                    tail = f"{done:,}" + (f" / {total:,}" if total else "")
                    self.status.configure(text=f"{label}: {tail} files   {path[:90]}")
                elif kind == "done":
                    self._finish(payload)
                elif kind == "deleted":
                    self._after_delete(*payload)
                elif kind == "error":
                    self._reset_buttons()
                    self.progress.stop()
                    self.status.configure(text=f"Scan failed: {payload}")
                    messagebox.showerror("DupeScope", f"Scan failed:\n{payload}")
        except queue.Empty:
            pass
        self.after(120, self._drain)

    def _reset_buttons(self) -> None:
        self.scan_btn.configure(state="normal")
        self.cancel_btn.configure(state="disabled")

    def _finish(self, res: Result) -> None:
        self.progress.stop()
        self._reset_buttons()
        self.result = res
        self.groups = res.groups
        self.selected.clear()
        self._render()
        note = f"  ·  {len(res.errors)} unreadable" if res.errors else ""
        self.status.configure(
            text=f"{res.files_seen:,} files scanned in {res.seconds:.2f}s ({fmt_speed(res)})"
                 f"  ·  {res.hashed:,} hash groups{note}")

    # --------------------------------------------------------------- table
    def _render(self) -> None:
        self.tree.delete(*self.tree.get_children())
        for i, g in enumerate(self.groups):
            iid = f"g{i}"
            box = CHECK if i in self.selected else UNCHECK
            label = f"{box}  {human(g.size)} file  ·  {g.count} copies"
            self.tree.insert("", "end", iid=iid, text=label, tags=("group",),
                             values=(human(g.size), g.count, human(g.wasted), ""))
            losers = set(plan(g.paths, self.strategy.get()))
            for j, p in enumerate(g.paths):
                drop = p in losers
                self.tree.insert(iid, "end", iid=f"{iid}-{j}", text="  " + p,
                                 tags=("drop" if drop else "keep",),
                                 values=("", "", "", "delete" if drop else "keep"))
        if self.groups:
            self.tree.item("g0", open=True)
        self._update_summary()

    def _update_summary(self) -> None:
        if not self.groups:
            self.summary.configure(text="No duplicates found. That disk is already tidy.")
            return
        sel = [self.groups[i] for i in sorted(self.selected)]
        reclaim = sum(g.wasted for g in sel)
        self.summary.configure(
            text=f"{len(self.groups):,} duplicate sets  ·  {human(self.result.wasted)} reclaimable"
                 f"   |   selected: {len(sel)} sets, {human(reclaim)}")
        self.del_btn.configure(state="normal" if sel else "disabled")

    def _on_click(self, event) -> None:
        iid = self.tree.identify_row(event.y)
        if not iid or not iid.startswith("g") or "-" in iid:
            return
        idx = int(iid[1:])
        self._toggle(idx)

    def _toggle(self, idx: int) -> None:
        if idx in self.selected:
            self.selected.discard(idx)
        else:
            self.selected.add(idx)
        self.tree.item(f"g{idx}", text=f"{CHECK if idx in self.selected else UNCHECK}"
                                       f"  {human(self.groups[idx].size)} file  ·  "
                                       f"{self.groups[idx].count} copies")
        self._update_summary()

    def _open_row(self, _event) -> None:
        iid = self.tree.focus()
        if not iid:
            return
        if "-" in iid:
            path = self.groups[int(iid[1:].split("-")[0])].paths[int(iid.split("-")[1])]
        else:
            path = self.groups[int(iid[1:])].paths[0]
        try:
            os.startfile(os.path.dirname(path))  # noqa: S606 - intended
        except OSError:
            pass

    # ------------------------------------------------------------- actions
    def auto_select(self) -> None:
        if not self.groups:
            return
        self.selected = set(range(len(self.groups)))
        self._render()
        self.status.configure(text=f"Selected every set, keeping one copy per set "
                                   f"({STRATEGIES[self.strategy.get()]})")

    def delete_selected(self) -> None:
        if not self.selected:
            return
        targets: list[str] = []
        for i in sorted(self.selected):
            targets += plan(self.groups[i].paths, self.strategy.get())
        if not targets:
            return
        reclaim = sum(self.groups[i].wasted for i in self.selected)
        if not messagebox.askyesno(
                "Move to Recycle Bin?",
                f"{len(targets):,} files will go to the Recycle Bin "
                f"(~{human(reclaim)} reclaimable).\n\nYou can undo this from Explorer.",
                icon="warning"):
            return
        self.del_btn.configure(state="disabled")
        self.status.configure(text=f"Deleting {len(targets):,} files…")
        self.update_idletasks()

        def work():
            deleted, errors = recycle(targets)
            self.queue.put(("deleted", (deleted, errors, reclaim)))

        threading.Thread(target=work, daemon=True).start()
        self.after(200, self._drain)

    def export_csv(self) -> None:
        if not self.groups:
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv",
                                            initialfile="dupescope-report.csv",
                                            filetypes=[("CSV", "*.csv")])
        if not path:
            return
        with open(path, "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["set", "size_bytes", "blake2b", "action", "path"])
            for i, g in enumerate(self.groups):
                losers = set(plan(g.paths, self.strategy.get()))
                for p in g.paths:
                    w.writerow([i, g.size, g.digest, "delete" if p in losers else "keep", p])
        self.status.configure(text=f"Report saved to {path}")

    # ---------------------------------------------------------------- demo
    def _after_delete(self, deleted: list[str], errors, reclaim: int) -> None:
        gone = set(deleted)
        survivors = []
        for g in self.groups:
            rest = [p for p in g.paths if p not in gone]
            if len(rest) > 1:
                survivors.append(Group(size=g.size, digest=g.digest, paths=rest))
        removed = sum(1 for g in self.groups if len([p for p in g.paths if p not in gone]) < 2)
        self.groups = survivors
        self.result.groups = survivors
        self.selected.clear()
        self._render()
        freed = reclaim
        msg = (f"Moved {len(deleted):,} files to the Recycle Bin (~{human(freed)}).\n"
               f"{removed:,} duplicate sets resolved.")
        if errors:
            msg += f"\n\n{len(errors):,} files were skipped (in use or protected).\n" \
                   + "\n".join(f"· {p}" for p, _ in errors[:5])
        self.status.configure(text=msg.splitlines()[0])
        messagebox.showinfo("DupeScope", msg)

    def _seed_demo(self) -> None:
        """Deterministic sample data for screenshots/docs - touches no disk."""
        rows = [
            (411_647_376, "9f1c3d0a", ["C:\\Users\\you\\Videos\\Holiday-2024.mp4",
                                       "C:\\Users\\you\\Downloads\\Holiday-2024 (1).mp4",
                                       "D:\\Backup\\Holiday-2024.mp4"]),
            (2_147_483_648, "77aa02f1", ["C:\\Games\\installer.exe",
                                         "C:\\Users\\you\\Downloads\\installer.exe",
                                         "E:\\Archive\\installer.exe"]),
            (12_582_912, "3ab9c771", ["C:\\Users\\you\\Pictures\\IMG_4021.jpg",
                                      "C:\\Users\\you\\Pictures\\2023\\IMG_4021.jpg",
                                      "C:\\Users\\you\\OneDrive\\Camera Roll\\IMG_4021.jpg",
                                      "C:\\Users\\you\\Downloads\\IMG_4021.jpg"]),
            (5_242_880, "c0ffee12", ["C:\\Users\\you\\Documents\\tax-2023.pdf",
                                     "C:\\Users\\you\\Desktop\\tax-2023 copy.pdf"]),
            (1_048_576, "decafbad", ["C:\\Users\\you\\Music\\track.mp3",
                                     "C:\\Users\\you\\Music\\old\\track.mp3"]),
        ]
        self.result = Result(groups=[Group(size=s, digest=d, paths=list(p)) for s, d, p in rows],
                             files_seen=214_338, bytes_seen=1_284_000_000_000,
                             hashed=1_204, candidates=8_931, seconds=95.6)
        self.groups = self.result.groups
        self.path_var.set("C:\\Users\\you")
        self._render()
        self.selected = {0, 2}
        self._render()
        self.status.configure(text="214,338 files scanned in 95.60s (2,242 files/s)")


def run(initial_path: str | None = None, autoscan: bool = False, demo: bool = False) -> int:
    app = DupeScopeApp(initial_path=initial_path, autoscan=autoscan, demo=demo)
    app.mainloop()
    return 0
