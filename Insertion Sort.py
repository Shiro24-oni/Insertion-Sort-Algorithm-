"""
Insertion Sort Lab  (minimalist edition)
----------------------------------------
1. Opens on a plain EXAMPLE of insertion sort (bars) that plays by itself.
2. Pick Cards / Books / Playlist, choose a CSV file, and it starts playing right away.

Keys:  Space = play/pause   Left/Right = step back/forward   R = restart
Click any item to see its details.

Run:  python insertion_sort_lab.py      (standard library only, Python 3.8+)

On first run the three CSV files (deck_of_cards.csv, library_bookshelf.csv,
playlist_queue.csv) are created next to this script if they don't exist yet.
"""

import csv
import os
import random
import tkinter as tk
from tkinter import filedialog, messagebox

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- Theme (minimal, light)
BG = "#fafaf9"
CARD = "#ffffff"
CANVAS_BG = "#f4f4f5"
TEXT = "#18181b"
MUTED = "#a1a1aa"
LINE = "#e4e4e7"
UNSORTED = "#d4d4d8"
COMPARE = "#f59e0b"
KEY = "#ec4899"
SORTED = "#22c55e"
FONT = "Segoe UI"

STATE_COLOR = {"unsorted": UNSORTED, "compare": COMPARE, "sorted": SORTED}
CW, CH = 900, 370   # canvas size


# ---------------------------------------------------------------- Default CSV files
def _deck():
    ranks = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]
    deck = [(r, s, i + 1) for s in ("Hearts", "Diamonds", "Spades", "Clubs")
            for i, r in enumerate(ranks)]
    random.Random(7).shuffle(deck)
    return deck


DEFAULT_FILES = {
    "deck_of_cards.csv": (["rank", "suit", "value"], _deck()),
    "library_bookshelf.csv": (
        ["title", "author", "pages", "year", "genre"],
        [("Dune", "Frank Herbert", 612, 1965, "Sci-Fi"),
         ("Emma", "Jane Austen", 474, 1815, "Classic"),
         ("Hamlet", "William Shakespeare", 342, 1603, "Drama"),
         ("Walden", "Henry David Thoreau", 352, 1854, "Nonfiction"),
         ("Ulysses", "James Joyce", 730, 1922, "Classic"),
         ("The Hobbit", "J. R. R. Tolkien", 310, 1937, "Fantasy"),
         ("Dracula", "Bram Stoker", 418, 1897, "Horror"),
         ("Beloved", "Toni Morrison", 324, 1987, "Literary"),
         ("Matilda", "Roald Dahl", 240, 1988, "Children"),
         ("Frankenstein", "Mary Shelley", 280, 1818, "Horror"),
         ("Moby-Dick", "Herman Melville", 635, 1851, "Classic"),
         ("The Alchemist", "Paulo Coelho", 208, 1988, "Fiction"),
         ("1984", "George Orwell", 328, 1949, "Dystopian"),
         ("Little Women", "Louisa May Alcott", 449, 1868, "Classic"),
         ("Jane Eyre", "Charlotte Bronte", 507, 1847, "Classic"),
         ("The Great Gatsby", "F. Scott Fitzgerald", 180, 1925, "Classic")]),
    "playlist_queue.csv": (
        ["title", "artist", "duration", "bpm"],
        [("Midnight Drive", "Neon Harbor", "3:42", 118),
         ("Paper Planes", "The Lanterns", "2:58", 132),
         ("Slow Burn", "Ada Vale", "4:21", 84),
         ("Static Bloom", "Echo Fields", "3:05", 126),
         ("Golden Hour", "Sunday Club", "3:33", 98),
         ("Low Tide", "Marlow", "5:02", 72),
         ("Wildfire", "Kite & Key", "2:41", 140),
         ("Afterglow", "Ada Vale", "3:50", 104),
         ("City Lights", "Neon Harbor", "3:18", 122),
         ("Velvet Rain", "Marlow", "4:45", 78),
         ("Sunday Morning", "Sunday Club", "2:35", 110),
         ("Ghost Signal", "Echo Fields", "3:59", 128)]),
}


def ensure_default_csvs():
    try:
        for fname, (header, rows) in DEFAULT_FILES.items():
            path = os.path.join(BASE_DIR, fname)
            if not os.path.exists(path):
                with open(path, "w", newline="", encoding="utf-8") as f:
                    w = csv.writer(f)
                    w.writerow(header)
                    w.writerows(rows)
    except OSError:
        pass   # read-only folder: you can still load your own files


# ---------------------------------------------------------------- Value parsing / CSV
RANK_WORDS = {"A": 1, "ACE": 1, "J": 11, "JACK": 11, "Q": 12, "QUEEN": 12,
              "K": 13, "KING": 13}
SUITS = {"hearts": "♥", "heart": "♥", "h": "♥", "♥": "♥",
         "diamonds": "♦", "diamond": "♦", "d": "♦", "♦": "♦",
         "spades": "♠", "spade": "♠", "s": "♠", "♠": "♠",
         "clubs": "♣", "club": "♣", "c": "♣", "♣": "♣"}


def parse_value(v):
    """Cell -> number if it looks like one (3, 3.5, 3:42, K, Ace), else None."""
    v = str(v).strip()
    try:
        return float(v)
    except ValueError:
        pass
    if ":" in v:
        try:
            total = 0.0
            for part in v.split(":"):
                total = total * 60 + float(part)
            return total
        except ValueError:
            pass
    return RANK_WORDS.get(v.upper())


def is_numeric_col(rows, col):
    return bool(rows) and col is not None and all(
        parse_value(r.get(col, "")) is not None for r in rows)


def make_keyfn(rows, col):
    if is_numeric_col(rows, col):
        return lambda r: parse_value(r.get(col, ""))
    return lambda r: str(r.get(col, "")).strip().lower()


def find_col(cols, names):
    lowered = {c.lower().strip(): c for c in cols}
    for n in names:
        if n in lowered:
            return lowered[n]
    for n in names:
        for low, orig in lowered.items():
            if n in low:
                return orig
    return None


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        sample = f.read(4096)
        f.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        except csv.Error:
            dialect = csv.excel
        rows = []
        for r in csv.DictReader(f, dialect=dialect):
            clean = {k.strip(): (v or "").strip() for k, v in r.items()
                     if k and isinstance(v, (str, type(None)))}
            if any(clean.values()):
                rows.append(clean)
    if len(rows) < 2:
        raise ValueError("The file needs a header row and at least 2 data rows.")
    return rows


def parse_numbers(text):
    parts = text.replace(",", " ").split()
    if len(parts) < 2:
        raise ValueError("Type at least two numbers.")
    if len(parts) > 15:
        raise ValueError("Please use at most 15 numbers.")
    for p in parts:
        if not p.isdigit() or int(p) > 999:
            raise ValueError(f"'{p}' isn't a whole number from 0 to 999.")
    return [int(p) for p in parts]


# ---------------------------------------------------------------- The algorithm (no GUI code)
def insertion_sort_steps(rows, keyfn, ascending=True, name=str, val=lambda r: ""):
    """Sorts a copy of rows. Yields a full snapshot after every meaningful step."""
    arr = rows[:]
    comparisons = 0
    shifts = 0

    def out_of_order(a, b):
        ka, kb = keyfn(a), keyfn(b)
        return ka > kb if ascending else ka < kb

    def snap(pass_no, sorted_until, hole, key, compare, msg, done=False):
        return {"arr": arr[:], "pass": pass_no, "sorted_until": sorted_until,
                "hole": hole, "key": key, "compare": compare, "msg": msg,
                "comparisons": comparisons, "shifts": shifts, "done": done}

    yield snap(0, 0, -1, None, None, "The first item is already 'sorted'.")

    for i in range(1, len(arr)):
        key = arr[i]
        hole = i
        yield snap(i, i, hole, key, None, f"Pick {name(key)} as the key.")

        j = i - 1
        while j >= 0:
            comparisons += 1
            sym = ">" if ascending else "<"
            yield snap(i, i, hole, key, j,
                       f"Is {name(arr[j])} ({val(arr[j])}) {sym} "
                       f"{name(key)} ({val(key)})?")
            if not out_of_order(arr[j], key):
                break
            arr[hole] = arr[j]
            hole = j
            shifts += 1
            yield snap(i, i, hole, key, None,
                       f"Yes, shift {name(arr[hole + 1])} one place right.")
            j -= 1

        arr[hole] = key
        yield snap(i, i, -1, None, None, f"Insert {name(key)} at position {hole}.")

    n = len(arr)
    yield snap(max(n - 1, 0), n - 1, -1, None, None,
               f"Sorted!  {comparisons} comparisons, {shifts} shifts.", done=True)


# ---------------------------------------------------------------- Modes
class Mode:
    def __init__(self, kind, tab, cap, prefer_sort, caption, default_file=None):
        self.kind, self.tab, self.cap = kind, tab, cap
        self.prefer_sort, self.caption, self.default_file = prefer_sort, caption, default_file
        self.history, self.idx = [], 0
        self.loaded = kind == "bars"
        self.source = ""
        if kind == "bars":
            self.set_numbers([45, 20, 35, 10, 60, 25, 50])

    def set_numbers(self, values):
        self.set_rows([{"value": str(v)} for v in values], "Example")

    def set_rows(self, rows, source):
        self.rows = rows
        self.cols = list(rows[0].keys())
        self.source = source
        self.loaded = True
        self.detect()
        self.sort_col = find_col(self.cols, self.prefer_sort) or self.cols[0]
        self.history, self.idx = [], 0

    def detect(self):
        c = self.cols
        if self.kind == "cards":
            self.rank_col = find_col(c, ["rank", "card", "face", "number", "value"]) or c[0]
            self.suit_col = find_col(c, ["suit", "symbol"])
        elif self.kind == "books":
            self.title_col = find_col(c, ["title", "book", "name"]) or c[0]
            self.size_col = find_col(c, ["pages", "page", "height", "thickness"])
        elif self.kind == "songs":
            self.title_col = find_col(c, ["title", "song", "track", "name"]) or c[0]
            self.artist_col = find_col(c, ["artist", "singer", "band"])

    def card_parts(self, row):
        rank = row.get(self.rank_col, "").strip()
        suit_raw = row.get(self.suit_col, "").strip() if self.suit_col else ""
        if " of " in rank.lower() and not suit_raw:
            rank, suit_raw = [p.strip() for p in rank.lower().split(" of ", 1)]
            rank = rank.title()
        suit = SUITS.get(suit_raw.lower(), suit_raw[:1].upper())
        if len(rank) > 2 and not rank.isdigit():
            rank = rank[0].upper()
        return rank, suit

    def name(self, row):
        if self.kind == "bars":
            return row["value"]
        if self.kind == "cards":
            r, s = self.card_parts(row)
            return f"{r}{s}"
        return row.get(self.title_col, "?")

    def val(self, row):
        return row.get(self.sort_col, "")

    def measure_col(self):
        if is_numeric_col(self.rows, self.sort_col):
            return self.sort_col
        return self.size_col if self.kind == "books" else None

    def shown_cols(self):
        base = [c for c in (self.title_col, getattr(self, "artist_col", None)) if c]
        cols = (base + [c for c in self.cols if c not in base])[:5]
        if self.sort_col not in cols:
            if len(cols) < 5:
                cols.append(self.sort_col)
            else:
                cols[-1] = self.sort_col
        return cols


# ---------------------------------------------------------------- Drawing
def rr(c, x1, y1, x2, y2, r=10, **kw):
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
           x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return c.create_polygon(pts, smooth=True, **kw)


def cstate(s, i):
    if s["done"]:
        return "sorted"
    if i == s["compare"]:
        return "compare"
    return "sorted" if i <= s["sorted_until"] else "unsorted"


def trim(text, max_chars):
    text = str(text)
    return text if len(text) <= max_chars else text[:max(1, max_chars - 1)] + "…"


def key_label(c, x, y, text):
    c.create_text(x, y, text=text, fill=KEY, font=(FONT, 10, "bold"))


# ---- Example bars
def draw_bars(c, s, m, hits):
    arr, n = s["arr"], len(s["arr"])
    vals = [parse_value(r["value"]) for r in m.rows]
    peak = max(max(vals), 1)
    slot = (CW - 80) / n
    bw = min(72, slot * 0.72)
    base = CH - 56
    max_h = base - 80

    def h(row):
        return max(10, parse_value(row["value"]) / peak * max_h)

    def bx(i):
        return 40 + i * slot + (slot - bw) / 2

    c.create_line(30, base, CW - 30, base, fill=LINE, width=2)
    for i, row in enumerate(arr):
        x = bx(i)
        c.create_text(x + bw / 2, base + 18, text=str(i), fill=MUTED, font=(FONT, 9))
        if i == s["hole"]:
            rr(c, x, base - h(s["key"]), x + bw, base, 6, fill="", outline=KEY,
               dash=(5, 4), width=2)
            continue
        top = base - h(row)
        rr(c, x, top, x + bw, base, 6, fill=STATE_COLOR[cstate(s, i)], outline="")
        c.create_text(x + bw / 2, top - 12, text=row["value"], fill=TEXT,
                      font=(FONT, 12 if bw >= 35 else 9, "bold"))
        hits.append((x, top, x + bw, base, row))

    if s["key"] is not None:
        x = bx(s["hole"])
        top = base - h(s["key"]) - 36
        rr(c, x, top, x + bw, top + h(s["key"]), 6, fill=KEY, outline="")
        c.create_text(x + bw / 2, top + 14, text=s["key"]["value"], fill="white",
                      font=(FONT, 12 if bw >= 35 else 9, "bold"))
        key_label(c, x + bw / 2, top - 12, "key")
        hits.append((x, top, x + bw, top + h(s["key"]), s["key"]))


# ---- Cards
def card_face(c, x, y, w, h, row, m, outline, hits):
    rank, suit = m.card_parts(row)
    ink = "#dc2626" if suit in ("♥", "♦") else "#18181b"
    rr(c, x + 2, y + 3, x + w + 2, y + h + 3, 10, fill="#e4e4e7", outline="")
    rr(c, x, y, x + w, y + h, 10, fill="white", outline=outline, width=3)
    c.create_text(x + 9, y + 6, text=rank, anchor="nw", fill=ink, font=(FONT, 16, "bold"))
    c.create_text(x + 9, y + 28, text=suit, anchor="nw", fill=ink, font=(FONT, 14))
    c.create_text(x + w / 2 + 4, y + h / 2 + 10, text=suit, fill=ink, font=(FONT, 34))
    hits.append((x, y, x + w, y + h, row))


def draw_cards(c, s, m, hits):
    arr, n = s["arr"], len(s["arr"])
    cw, ch = 88, 126
    step = min(cw + 14, (CW - 80 - cw) / (n - 1)) if n > 1 else 0
    x0 = (CW - (step * (n - 1) + cw)) / 2
    y0 = 185

    for i, row in enumerate(arr):
        x = x0 + i * step
        if i == s["hole"]:
            rr(c, x, y0, x + cw, y0 + ch, 10, fill="", outline=KEY, dash=(5, 4), width=2)
            continue
        st = cstate(s, i)
        card_face(c, x, y0 - (16 if st == "compare" else 0), cw, ch, row, m,
                  STATE_COLOR[st], hits)

    if s["key"] is not None:
        x = x0 + s["hole"] * step
        card_face(c, x, y0 - 90, cw, ch, s["key"], m, KEY, hits)
        key_label(c, x + cw / 2, y0 - 104, "key")

    yb = y0 + ch + 22
    end = n - 1 if s["done"] else s["sorted_until"]
    c.create_line(x0, yb, x0 + end * step + cw, yb, fill=SORTED, width=3)
    if step >= 30:
        for i in range(n):
            c.create_text(x0 + i * step + cw / 2, yb + 16, text=str(i), fill=MUTED,
                          font=(FONT, 9))


# ---- Books
SPINES = ["#e11d48", "#2563eb", "#059669", "#d97706", "#7c3aed", "#0891b2",
          "#be185d", "#4d7c0f", "#c2410c", "#4338ca"]


def book(c, x, top, w, h, row, m, outline, hits):
    fill = SPINES[sum(map(ord, m.name(row))) % len(SPINES)]
    rr(c, x, top, x + w, top + h, 6, fill=fill, outline=outline, width=3)
    for yy in (top + 14, top + h - 14):
        c.create_line(x + 5, yy, x + w - 5, yy, fill="white", width=2)
    c.create_text(x + w / 2, top + h / 2, text=trim(m.name(row), max(4, int(h / 8.5))),
                  angle=90, fill="white", font=(FONT, 10 if w >= 36 else 8, "bold"))
    hits.append((x, top, x + w, top + h, row))


def draw_books(c, s, m, hits):
    arr, n = s["arr"], len(s["arr"])
    base = 305
    slot = (CW - 100) / n
    bw = min(70, slot * 0.8)

    mcol = m.measure_col()
    nums = [parse_value(r.get(mcol, "")) for r in m.rows] if mcol else []
    lo, hi = (min(nums), max(nums)) if nums else (0, 0)

    def height(row):
        if not mcol:
            return 170
        return 100 + (parse_value(row.get(mcol, "")) - lo) / ((hi - lo) or 1) * 100

    def bx(i):
        return 50 + i * slot + (slot - bw) / 2

    c.create_line(30, base, CW - 30, base, fill="#a1a1aa", width=4)

    for i, row in enumerate(arr):
        if i == s["hole"]:
            rr(c, bx(i), base - height(s["key"]), bx(i) + bw, base, 6, fill="",
               outline=KEY, dash=(5, 4), width=2)
            continue
        h = height(row)
        book(c, bx(i), base - h, bw, h, row, m, STATE_COLOR[cstate(s, i)], hits)
        if mcol:
            c.create_text(bx(i) + bw / 2, base - h - 10, text=row.get(mcol, ""),
                          fill=MUTED, font=(FONT, 9))

    if s["key"] is not None:
        h = height(s["key"])
        top = base - h - 60
        book(c, bx(s["hole"]), top, bw, h, s["key"], m, KEY, hits)
        key_label(c, bx(s["hole"]) + bw / 2, top - 12, "key")

    last = n - 1 if s["done"] else s["sorted_until"]
    for i in range(n):
        if i <= last:
            c.create_line(bx(i), base + 14, bx(i) + bw, base + 14, fill=SORTED, width=3)
        c.create_text(bx(i) + bw / 2, base + 30, text=str(i), fill=MUTED, font=(FONT, 9))
    c.create_text(30, base + 54, anchor="w", font=(FONT, 9), fill=MUTED,
                  text=f"height = {mcol}" if mcol else "no numeric column: equal heights")


# ---- Playlist
def draw_songs(c, s, m, hits):
    arr, n = s["arr"], len(s["arr"])
    top = 58
    row_h = min(46, (CH - top - 14) / n)
    x1, x2 = 50, CW - 50
    cols = m.shown_cols()

    inner = x2 - x1 - 70
    fr = ([0.34, 0.26] + [0.40 / max(len(cols) - 2, 1)] * (len(cols) - 2))[:len(cols)]
    xs, acc = [], x1 + 50
    for f in fr:
        xs.append(acc)
        acc += inner * f
    widths = [inner * f for f in fr]

    for col, x, w in zip(cols, xs, widths):
        c.create_text(x, 34, text=trim(col.upper(), int(w / 8)), anchor="w", fill=MUTED,
                      font=(FONT, 9, "bold"))

    def song_row(xa, xb, y, row, label, outline):
        mid = y + (row_h - 6) / 2
        rr(c, xa, y, xb, y + row_h - 6, 8, fill="white", outline=outline, width=2)
        c.create_text(xa + 22, mid, text=str(label), fill=MUTED, font=(FONT, 10, "bold"))
        for col, x, w in zip(cols, xs, widths):
            is_sort = col == m.sort_col
            c.create_text(x + (xa - x1), mid, anchor="w",
                          text=trim(row.get(col, ""), max(4, int(w / 7.5))),
                          fill=TEXT, font=(FONT, 11, "bold" if is_sort else "normal"))
        hits.append((xa, y, xb, y + row_h - 6, row))

    for i, row in enumerate(arr):
        y = top + i * row_h
        if i == s["hole"]:
            rr(c, x1, y, x2, y + row_h - 6, 8, fill="", outline=KEY, dash=(5, 4), width=2)
            continue
        song_row(x1, x2, y, row, i, STATE_COLOR[cstate(s, i)])

    if s["key"] is not None:
        y = top + s["hole"] * row_h
        song_row(x1 + 34, x2 + 34, y - 4, s["key"], "♪", KEY)


DRAWERS = {"bars": draw_bars, "cards": draw_cards, "books": draw_books, "songs": draw_songs}


# ---------------------------------------------------------------- Application
class App:
    def __init__(self, root):
        self.root = root
        root.title("Insertion Sort")
        root.geometry("980x760")
        root.configure(bg=BG)
        root.resizable(False, False)

        self.modes = [
            Mode("bars", "Example", 15, ["value"],
                 "Insertion sort builds a sorted list one item at a time: take the next "
                 "item (the key), shift every larger item on its left one step right, "
                 "then drop the key into the gap."),
            Mode("cards", "Cards", 20, ["value", "rank"],
                 "A hand of cards: lift each card out, slide bigger ones over, tuck it in.",
                 "deck_of_cards.csv"),
            Mode("books", "Books", 16, ["pages", "height", "title"],
                 "A bookshelf: pull each book out and slot it where it belongs.",
                 "library_bookshelf.csv"),
            Mode("songs", "Playlist", 12, ["duration", "bpm", "title"],
                 "A playlist queue: each song slides up the queue to its right spot.",
                 "playlist_queue.csv"),
        ]
        self.mode = self.modes[0]
        self.playing = False
        self.after_id = None
        self.hits = []
        self._sync = False
        self.order = tk.StringVar(value="ascending")
        self.sort_var = tk.StringVar()

        self.build_ui()
        root.bind("<space>", lambda e: self.hotkey(self.toggle_play))
        root.bind("<Left>", lambda e: self.hotkey(self.step_back))
        root.bind("<Right>", lambda e: self.hotkey(self.step_fwd))
        root.bind("<r>", lambda e: self.hotkey(self.restart))
        self.enter_mode(0)

    # ---- widgets
    def button(self, parent, text, command, primary=False, padx=16):
        base, fg, hover = (TEXT, "white", "#3f3f46") if primary else (CARD, TEXT, "#f4f4f5")
        b = tk.Button(parent, text=text, command=command, bg=base, fg=fg,
                      activebackground=hover, activeforeground=fg, relief="flat", bd=0,
                      padx=padx, pady=7, font=(FONT, 10), cursor="hand2",
                      highlightthickness=0 if primary else 1, highlightbackground=LINE,
                      disabledforeground="#d4d4d8")
        b.bind("<Enter>", lambda e: b["state"] == tk.NORMAL and b.config(bg=hover))
        b.bind("<Leave>", lambda e: b.config(bg=base))
        return b

    def build_ui(self):
        # top bar: title + tabs
        top = tk.Frame(self.root, bg=BG)
        top.pack(fill="x", padx=40, pady=(24, 0))
        tk.Label(top, text="Insertion sort", bg=BG, fg=TEXT,
                 font=(FONT, 20, "bold")).pack(side="left")
        tabs = tk.Frame(top, bg=BG)
        tabs.pack(side="right")
        self.tabs = []
        for i, m in enumerate(self.modes):
            f = tk.Frame(tabs, bg=BG, cursor="hand2")
            f.pack(side="left", padx=(24, 0))
            lbl = tk.Label(f, text=m.tab, bg=BG, fg=MUTED, font=(FONT, 11), cursor="hand2")
            lbl.pack()
            ul = tk.Frame(f, bg=BG, height=2)
            ul.pack(fill="x", pady=(4, 0))
            for w in (f, lbl):
                w.bind("<Button-1>", lambda e, i=i: self.select_mode(i))
            self.tabs.append((lbl, ul))

        self.caption = tk.Label(self.root, bg=BG, fg=MUTED, font=(FONT, 10),
                                wraplength=880, justify="left", anchor="w")
        self.caption.pack(fill="x", padx=40, pady=(14, 10))

        self.canvas = tk.Canvas(self.root, width=CW, height=CH, bg=CANVAS_BG,
                                highlightthickness=1, highlightbackground=LINE)
        self.canvas.pack(padx=40)
        self.canvas.bind("<Button-1>", self.on_click)

        self.status = tk.Label(self.root, bg=BG, fg=TEXT, font=(FONT, 13, "bold"))
        self.status.pack(pady=(12, 2))
        self.stats = tk.Label(self.root, bg=BG, fg=MUTED, font=(FONT, 9))
        self.stats.pack()

        # transport
        ctrl = tk.Frame(self.root, bg=BG)
        ctrl.pack(fill="x", padx=40, pady=(12, 0))
        self.restart_btn = self.button(ctrl, "Restart", self.restart)
        self.back_btn = self.button(ctrl, "‹ Back", self.step_back)
        self.play_btn = self.button(ctrl, "Play", self.toggle_play, primary=True, padx=28)
        self.next_btn = self.button(ctrl, "Step ›", self.step_fwd)
        for b in (self.restart_btn, self.back_btn, self.play_btn, self.next_btn):
            b.pack(side="left", padx=(0, 6))
        self.scale = tk.Scale(ctrl, from_=0, to=1, orient="horizontal", showvalue=False,
                              bg=BG, troughcolor=LINE, highlightthickness=0, bd=0,
                              sliderrelief="flat", activebackground=TEXT,
                              command=self.on_scrub)
        self.scale.pack(side="left", fill="x", expand=True, padx=(12, 12))
        tk.Label(ctrl, text="Speed", bg=BG, fg=MUTED, font=(FONT, 9)).pack(side="left")
        self.speed = tk.Scale(ctrl, from_=1200, to=100, orient="horizontal",
                              showvalue=False, length=110, bg=BG, troughcolor=LINE,
                              highlightthickness=0, bd=0, sliderrelief="flat",
                              activebackground=TEXT)
        self.speed.set(500)
        self.speed.pack(side="left", padx=(6, 0))

        # options row (content changes with the mode)
        self.opts = tk.Frame(self.root, bg=BG)
        self.opts.pack(fill="x", padx=40, pady=(14, 0))

        self.ex_opts = tk.Frame(self.opts, bg=BG)
        tk.Label(self.ex_opts, text="Numbers", bg=BG, fg=MUTED,
                 font=(FONT, 9)).pack(side="left", padx=(0, 8))
        self.entry = tk.Entry(self.ex_opts, width=34, bg=CARD, fg=TEXT, relief="flat",
                              insertbackground=TEXT, font=(FONT, 11),
                              highlightthickness=1, highlightbackground=LINE,
                              highlightcolor=TEXT)
        self.entry.pack(side="left", ipady=5, padx=(0, 8))
        self.entry.bind("<Return>", lambda e: self.apply_numbers())
        self.button(self.ex_opts, "Apply", self.apply_numbers, primary=True,
                    padx=14).pack(side="left", padx=(0, 6))
        self.button(self.ex_opts, "Random", self.random_numbers,
                    padx=14).pack(side="left")

        self.csv_opts = tk.Frame(self.opts, bg=BG)
        tk.Label(self.csv_opts, text="Sort by", bg=BG, fg=MUTED,
                 font=(FONT, 9)).pack(side="left", padx=(0, 8))
        self.sort_menu = tk.OptionMenu(self.csv_opts, self.sort_var, "")
        self.sort_menu.config(bg=CARD, fg=TEXT, activebackground="#f4f4f5",
                              activeforeground=TEXT, relief="flat", bd=0,
                              highlightthickness=1, highlightbackground=LINE,
                              font=(FONT, 10), cursor="hand2", width=10)
        self.sort_menu["menu"].config(bg=CARD, fg=TEXT, font=(FONT, 10), bd=0)
        self.sort_menu.pack(side="left", padx=(0, 6))
        self.order_btn = self.button(self.csv_opts, "Ascending ↑", self.toggle_order,
                                     padx=12)
        self.order_btn.pack(side="left", padx=(0, 6))
        self.button(self.csv_opts, "Shuffle", self.shuffle, padx=12).pack(side="left",
                                                                         padx=(0, 6))
        self.button(self.csv_opts, "Open CSV…", self.reopen_csv, padx=12).pack(side="left")
        self.file_lbl = tk.Label(self.csv_opts, bg=BG, fg=MUTED, font=(FONT, 9))
        self.file_lbl.pack(side="left", padx=(12, 0))

        self.details = tk.Label(self.root, bg=BG, fg=MUTED, font=(FONT, 10),
                                text="Click any item for details.", anchor="w",
                                justify="left", wraplength=880)
        self.details.pack(fill="x", padx=40, pady=(14, 0))

    # ---- mode handling
    def select_mode(self, i):
        m = self.modes[i]
        if not m.loaded and not self.choose_file(m):
            return                      # cancelled / failed: stay where we are
        self.enter_mode(i)

    def enter_mode(self, i):
        self.stop()
        self.mode = self.modes[i]
        m = self.mode
        for j, (lbl, ul) in enumerate(self.tabs):
            on = j == i
            lbl.config(fg=TEXT if on else MUTED, font=(FONT, 11, "bold" if on else "normal"))
            ul.config(bg=TEXT if on else BG)
        cap = m.caption
        if m.kind == "bars":
            cap += "\n\nPick Cards, Books or Playlist above, choose a CSV, and it starts playing."
        self.caption.config(text=cap)
        self.details.config(text="Click any item for details.")

        self.ex_opts.pack_forget()
        self.csv_opts.pack_forget()
        if m.kind == "bars":
            self.entry.delete(0, tk.END)
            self.entry.insert(0, ", ".join(r["value"] for r in m.rows))
            self.ex_opts.pack(anchor="w")
        else:
            self.refresh_csv_opts()
            self.csv_opts.pack(anchor="w")
        self.prepare()

    def refresh_csv_opts(self):
        m = self.mode
        self.sort_var.set(m.sort_col)
        menu = self.sort_menu["menu"]
        menu.delete(0, "end")
        for col in m.cols:
            menu.add_command(label=col, command=lambda c=col: self.set_sort(c))
        self.file_lbl.config(text=f"{m.source}  ·  {len(m.rows)} items")
        self.order_btn.config(text="Ascending ↑" if self.order.get() == "ascending"
                              else "Descending ↓")

    def choose_file(self, m):
        ensure_default_csvs()
        path = filedialog.askopenfilename(
            title=f"Choose a CSV for {m.tab}", initialdir=BASE_DIR,
            initialfile=m.default_file,
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")])
        if not path:
            return False
        try:
            rows = read_csv(path)
        except Exception as err:
            messagebox.showerror("Could not load CSV", str(err))
            return False
        total = len(rows)
        label = os.path.basename(path)
        if total > m.cap:
            label += f" (first {m.cap} of {total})"
        m.set_rows(rows[:m.cap], label)
        return True

    def reopen_csv(self):
        if self.choose_file(self.mode):
            self.refresh_csv_opts()
            self.prepare()

    def set_sort(self, col):
        self.mode.sort_col = col
        self.sort_var.set(col)
        self.prepare()

    def toggle_order(self):
        self.order.set("descending" if self.order.get() == "ascending" else "ascending")
        self.refresh_csv_opts()
        self.prepare()

    def shuffle(self):
        random.shuffle(self.mode.rows)
        self.prepare()

    def apply_numbers(self):
        try:
            values = parse_numbers(self.entry.get())
        except ValueError as err:
            self.status.config(text=str(err), fg=COMPARE)
            return
        self.mode.set_numbers(values)
        self.root.focus_set()
        self.prepare()

    def random_numbers(self):
        values = [random.randint(5, 99) for _ in range(random.randint(6, 10))]
        self.entry.delete(0, tk.END)
        self.entry.insert(0, ", ".join(map(str, values)))
        self.apply_numbers()

    def prepare(self):
        """Compute all steps for the current data, then start playing."""
        self.stop()
        m = self.mode
        m.history = list(insertion_sort_steps(
            m.rows, make_keyfn(m.rows, m.sort_col),
            self.order.get() == "ascending", m.name, m.val))
        m.idx = 0
        self.scale.config(to=len(m.history) - 1)
        self.render()
        self.play(delay=600)

    # ---- playback
    def stop(self):
        self.playing = False
        if self.after_id:
            self.root.after_cancel(self.after_id)
            self.after_id = None
        if hasattr(self, "play_btn") and self.mode.history:
            self.update_transport()

    def play(self, delay=None):
        m = self.mode
        if m.idx >= len(m.history) - 1:
            m.idx = 0
            self.render()
        self.playing = True
        self.update_transport()
        self.after_id = self.root.after(self.speed.get() if delay is None else delay,
                                        self.tick)

    def tick(self):
        self.after_id = None
        if not self.playing:
            return
        m = self.mode
        if m.idx < len(m.history) - 1:
            m.idx += 1
            self.render()
        if m.idx >= len(m.history) - 1:
            self.stop()
            return
        self.after_id = self.root.after(self.speed.get(), self.tick)

    def toggle_play(self):
        if self.playing:
            self.stop()
        else:
            self.play(delay=0)

    def step_fwd(self):
        self.stop()
        m = self.mode
        if m.idx < len(m.history) - 1:
            m.idx += 1
            self.render()

    def step_back(self):
        self.stop()
        m = self.mode
        if m.idx > 0:
            m.idx -= 1
            self.render()

    def restart(self):
        self.stop()
        self.mode.idx = 0
        self.render()
        self.play(delay=300)

    def on_scrub(self, value):
        if self._sync or not self.mode.history:
            return
        self.stop()
        self.mode.idx = int(float(value))
        self.render()

    def hotkey(self, fn):
        if isinstance(self.root.focus_get(), tk.Entry):
            return
        fn()

    def update_transport(self):
        m = self.mode
        at_end = m.idx >= len(m.history) - 1
        self.play_btn.config(text="Pause" if self.playing else ("Replay" if at_end else "Play"))
        self.back_btn.config(state=tk.NORMAL if m.idx > 0 else tk.DISABLED)
        self.next_btn.config(state=tk.DISABLED if at_end else tk.NORMAL)

    # ---- rendering
    def render(self):
        m = self.mode
        s = m.history[m.idx]
        self.canvas.delete("all")
        self.hits = []
        DRAWERS[m.kind](self.canvas, s, m, self.hits)

        self.status.config(text=s["msg"], fg=SORTED if s["done"] else TEXT)
        self.stats.config(text=f"Pass {s['pass']}   ·   Comparisons {s['comparisons']}   ·   "
                               f"Shifts {s['shifts']}   ·   Step {m.idx}/{len(m.history) - 1}")
        self._sync = True
        self.scale.set(m.idx)
        self._sync = False
        self.update_transport()

    def on_click(self, event):
        self.root.focus_set()
        for x1, y1, x2, y2, row in reversed(self.hits):
            if x1 <= event.x <= x2 and y1 <= event.y <= y2:
                self.details.config(
                    fg=TEXT, text="   ·   ".join(f"{k}: {v}" for k, v in row.items()))
                return


if __name__ == "__main__":
    ensure_default_csvs()
    root = tk.Tk()
    App(root)
    root.mainloop()
