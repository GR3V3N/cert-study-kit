"""Slide engine for question-walkthrough videos: platform-style drawings that build step by step,
measured spacing, one voice clip per slide state, exact sync. Used by build_video.py.

Needs: Python 3, cairocffi (and the cairo library), edge-tts, ffmpeg and ffprobe on PATH.
The look comes from the exam's brand colour (palette.py), the wording from exam.json.
"""
import asyncio, hashlib, json, math, os, re, subprocess
from concurrent.futures import ThreadPoolExecutor
import cairocffi as cairo
from palette import HEX, palette
from voices import full_name

HERE = os.path.dirname(os.path.abspath(__file__))
EXAM = json.load(open(os.environ["KIT_EXAM"], encoding="utf-8")); WORK = os.path.dirname(os.path.abspath(os.environ["KIT_EXAM"]))


def _theme():
    """The neutral look, with the palette of this exam's brand colour on top. `theme` in exam.json is
    {"brand": "#RRGGBB", "second": "#RRGGBB" (optional), any single key to override}, only "#RRGGBB", or the name of such a file in the work folder."""
    t = json.load(open(os.path.join(HERE, "..", "assets", "themes", "default.json"), encoding="utf-8")); own = EXAM.get("theme") or {}
    if isinstance(own, str) and own in ("default", "neutral"): own = {}
    if isinstance(own, str) and HEX.match(own): own = {"brand": own}
    if isinstance(own, str):
        f = next((p for p in (os.path.join(WORK, own), os.path.join(WORK, own + ".json")) if os.path.isfile(p)), None)
        if not f: raise SystemExit(f"No theme '{own}'. No company's colours are built in: give this exam its own, such as \"theme\": {{\"brand\": \"#5B2A86\"}} (references/video.md, Theme)")
        own = json.load(open(f, encoding="utf-8"))
    if own.get("brand"): t.update(palette(own["brand"], own.get("second")))
    t.update(own); return t


THEME = _theme()
hexc = lambda h: tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
K = {k: hexc(v) for k, v in THEME.items() if isinstance(v, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", v)}
TXT = dict(walkthrough="Question walkthrough", question="QUESTION", number="Question {n} of {total}  ·  Guess first", concept="Concept {n} of {total}", domain="Domain {n} of {total}", domain_long="Domain {n}: {name}",
           card="{weight} of the exam  ·  {count} questions to guess", pause_one="Pause and pick one before the answer appears", pause_two="Pause and pick {count} before the answer appears",
           doc="In the document", sources="Sources", filter="Filter", count_words=["zero", "one", "two", "three", "four"])
TXT.update(EXAM.get("strings", {}))


def _font(wanted, fallbacks):
    """First installed family, so the measured spacing is measured on the font that is drawn."""
    try:
        have = subprocess.run(["fc-list", ":", "family"], capture_output=True, text=True).stdout
    except FileNotFoundError:
        return wanted
    names = {n.strip() for l in have.splitlines() for n in l.split(",")}
    return next((f for f in [wanted] + fallbacks if f in names), wanted)


SANS = _font(THEME["font"], ["Inter", "Noto Sans", "Open Sans", "Liberation Sans", "Arial", "DejaVu Sans"]); DISPLAY = _font(THEME["font"] + " Display", [SANS]); MONO = _font("DejaVu Sans Mono", ["Liberation Mono", "Noto Sans Mono", "Menlo", "Courier New"])
W, H, FPS, MX = 1920, 1080, 30, 120
BG, INK, MUTED, FAINT, CARD, ACC, WHITE = K["bg"], K["ink"], K["muted"], K["faint"], K["card"], K["accent"], (1, 1, 1)
STRIPE, ON_DARK, SUBTXT, HEAD, LINE, HL_BG, HL = K["stripe"], K["on_dark"], K["subtext"], K["head"], K["line"], K["highlight_bg"], K["highlight"]
GUIDE = EXAM.get("header") or f"{EXAM['code']}  ·  {TXT['walkthrough']}"
GOOD, GOOD_BG = K["good"], K["good_bg"]; BAD, BAD_BG = K["bad"], K["bad_bg"]; BLUE, BLUE_BG = K["info"], K["info_bg"]

SIDE = 120      # left and right page margin
PADX, PADY = 24, 12   # text to the edge of its container: sides, top/bottom
GAP = 24        # between two neighbouring containers in a drawing
ROW = 16        # between two answer options
SEC = 32        # between blocks: question / options / caption, title / drawing / caption
FLOOR = 984     # nothing below this except the progress bar
MINZ = 20       # smallest text
CAP_Y, CAP_H = 880, 96
AX, AY, AW, AH = 144, 296, 1632, 528   # diagram area: 24 px inside the canvas card
UX, UY = AW / 24.0, AH / 12.0



# ---------------------------------------------------------------- text in any script
# Latin, Greek and Cyrillic are drawn by cairo itself. Everything else (Japanese, Chinese, Korean, Arabic, Hebrew, Hindi, Thai ...)
# needs shaping, reading direction and other fonts, which Pango does.
_PLAIN = re.compile(r"^[\u0000-\u052f\u1e00-\u20cf\u2100-\u2bff\ufb00-\ufb06\ufffd]*$")
_NO_SPACES = re.compile(r"[\u0e00-\u0eff\u1000-\u109f\u1780-\u17ff\u3040-\u30ff\u3400-\u9fff]")
_MISSING = set()


def _layout(c, t, size, bold=False, mono=False, width=None):
    try:
        import pangocffi, pangocairocffi
    except (ImportError, OSError):
        raise SystemExit(f"'{t[:20]}' needs Pango to be drawn. Install it with: pip install pangocairocffi (and the Pango library: apt install libpangocairo-1.0-0, or brew install pango)")
    l = pangocairocffi.create_layout(c); f = pangocffi.FontDescription(); f.family = MONO if mono else SANS; f.set_absolute_size(int(size * 1024))
    f.weight = pangocffi.Weight.BOLD if bold else pangocffi.Weight.NORMAL; l.font_description = f; l.text = t
    if width:
        l.width = int(width * 1024); l.wrap = pangocffi.WrapMode.WORD_CHAR
    n = pangocffi.pango.pango_layout_get_unknown_glyphs_count(l.pointer)
    if n: _MISSING.update(ch for ch in t if not _PLAIN.match(ch))
    return l


def extents(c, t, size, bold=False, mono=False):
    """(x bearing, y bearing, width, height, advance), as cairo gives it. The font of c must be set already."""
    if _PLAIN.match(t): return c.text_extents(t)[:5]
    l = _layout(c, t, size, bold, mono); ink, log = l.get_extents(); b = l.get_baseline() / 1024
    return ink.x / 1024, ink.y / 1024 - b, ink.width / 1024, ink.height / 1024, log.width / 1024


def show(c, t, x, y, size, bold=False, mono=False):
    if _PLAIN.match(t):
        c.move_to(x, y); c.show_text(t); return
    import pangocairocffi
    l = _layout(c, t, size, bold, mono); c.move_to(x, y - l.get_baseline() / 1024); pangocairocffi.show_layout(c, l)


def missing_letters():
    """Letters that no installed font can draw; they would show as empty boxes."""
    return "".join(sorted(_MISSING))[:30]


def spoken_words(t):
    """Length of a text in words, also for scripts that do not put spaces between words."""
    dense = len(re.findall(r"[\u3040-\u30ff\u3400-\u9fff]", t)) / 2 + len(re.findall(r"[\u0e00-\u0eff\u1000-\u109f\u1780-\u17ff]", t)) / 5
    return len(re.sub(r"[\u0e00-\u0eff\u1000-\u109f\u1780-\u17ff\u3040-\u30ff\u3400-\u9fff]+", " ", t).split()) + dense


class Slide:
    def __init__(self, part_label="", progress=0.0, guide=""):
        self.s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
        self.c = cairo.Context(self.s)
        self.c.set_source_rgb(*BG); self.c.paint()
        # header
        self.rect(0, 0, W, 84, K["header"]); self.rect(0, 84, W, 4, STRIPE)
        self.text(guide, MX, 52, 26, WHITE, bold=True)
        if part_label:
            w = self.width(part_label, 26)
            self.text(part_label, W - MX - w, 52, 26, K["on_dark_muted"])
        # progress bar
        self.rect(0, H - 10, W, 10, FAINT)
        self.rect(0, H - 10, W * max(0.0, min(1.0, progress)), 10, K["progress"])

    # --- primitives
    def font(self, size, bold=False, display=False):
        self.c.select_font_face(DISPLAY if display else SANS, cairo.FONT_SLANT_NORMAL,
                                cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
        self.c.set_font_size(size)

    def width(self, t, size, bold=False, display=False):
        self.font(size, bold, display)
        return extents(self.c, t, size, bold)[4]

    def text(self, t, x, y, size, col=INK, bold=False, display=False):
        self.font(size, bold, display)
        self.c.set_source_rgb(*col); show(self.c, t, x, y, size, bold)

    def wrap(self, t, maxw, size, bold=False):
        self.font(size, bold)
        if _NO_SPACES.search(t):   # Pango knows where a line may break when there are no spaces
            l = _layout(self.c, t, size, bold, width=maxw); raw = t.encode("utf-8"); it = l.get_iter(); at = [it.get_index()]
            while it.next_line(): at.append(it.get_index())
            at = sorted(set(at + [0, len(raw)]))
            return [x for x in (raw[a:b].decode("utf-8").strip() for a, b in zip(at, at[1:])) if x]
        lines, cur = [], ""
        for w in t.split():
            trial = (cur + " " + w).strip()
            if extents(self.c, trial, size, bold)[4] <= maxw or not cur:
                cur = trial
            else:
                lines.append(cur); cur = w
        if cur:
            lines.append(cur)
        return lines

    def para(self, t, x, y, maxw, size, col=INK, bold=False, lh=1.35):
        for ln in self.wrap(t, maxw, size, bold):
            self.text(ln, x, y, size, col, bold); y += size * lh
        return y

    def rect(self, x, y, w, h, col):
        self.c.set_source_rgb(*col); self.c.rectangle(x, y, w, h); self.c.fill()

    def rrect(self, x, y, w, h, r, fill=None, stroke=None, lw=3):
        c = self.c
        c.new_sub_path()
        c.arc(x + w - r, y + r, r, -1.5708, 0); c.arc(x + w - r, y + h - r, r, 0, 1.5708)
        c.arc(x + r, y + h - r, r, 1.5708, 3.1416); c.arc(x + r, y + r, r, 3.1416, 4.7124)
        c.close_path()
        if fill:
            c.set_source_rgb(*fill); c.fill_preserve() if stroke else c.fill()
        if stroke:
            c.set_source_rgb(*stroke); c.set_line_width(lw); c.stroke()

    def save(self, path):
        self.s.write_to_png(path)


def fit_text(s, t, maxw, sizes, bold=False, display=False):
    for z in sizes:
        if s.width(t, z, bold, display) <= maxw:
            return z
    return sizes[-1]


def fit_para(s, t, maxw, maxh, sizes, bold=False, lh=1.32):
    for z in sizes:
        lines = s.wrap(t, maxw, z, bold)
        if len(lines) * z * lh <= maxh:
            return z, lines
    return sizes[-1], s.wrap(t, maxw, sizes[-1], bold)


def px(x, y):
    return AX + x * UX, AY + y * UY


_Slide = Slide


class Slide(_Slide):
    """Slide that remembers where every text and container landed, so audit() can measure real distances."""
    def __init__(self, *a, **k):
        self.T, self.C = [], []; super().__init__(*a, **k)

    def text(self, t, x, y, size, col=INK, bold=False, display=False):
        super().text(t, x, y, size, col, bold, display)
        xb, yb, w, h = extents(self.c, t, size, bold)[:4]; self.T.append((x + xb, y + yb, x + xb + w, y + yb + h, size, t))

    def mono(self, t, x, y, size, col):
        self.c.select_font_face(MONO, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL); self.c.set_font_size(size)
        self.c.set_source_rgb(*col); show(self.c, t, x, y, size, mono=True)
        xb, yb, w, h = extents(self.c, t, size, mono=True)[:4]
        if t.strip():
            self.T.append((x + xb, y + yb, x + xb + w, y + yb + h, size, t))

    def reg(self, x, y, w, h, kind, padx=PADX, pady=PADY, gap=GAP):
        self.C.append((x, y, x + w, y + h, kind, padx, pady, gap))


def balanced(s, t, maxw, z, bold=False):
    """Wrap without leaving a lonely word on the last line: narrow the column while the line count stays the same."""
    best = s.wrap(t, maxw, z, bold); n = len(best)
    if n < 2 or s.width(best[-1], z, bold) > 0.35 * maxw:
        return best
    w = maxw
    while w > maxw * 0.55:
        w -= 12; cand = s.wrap(t, w, z, bold)
        if len(cand) != n: break
        best = cand
        if s.width(best[-1], z, bold) > 0.5 * w: break
    return best


def centred(cy, n, z, lh):
    """First baseline so that n lines of size z sit optically centred on cy (cap height of Inter = 0.727)."""
    return cy - ((n - 1) * z * lh + 0.727 * z) / 2 + 0.727 * z


def audit(s, name):
    """Measure the finished slide against the spacing rules. Returns a list of violations."""
    out = []; E = 1.0
    for a in s.T:
        if a[4] < MINZ - 0.01: out.append(f"text {a[4]:.0f}px < {MINZ}: '{a[5][:30]}'")
        if a[0] < SIDE - 3 or a[2] > W - SIDE + 3: out.append(f"outside side margin: '{a[5][:30]}'")
        if a[3] > FLOOR and not (a[1] > 1000 and a[3] < 1046): out.append(f"below floor: '{a[5][:30]}'")
        mx, my = (a[0] + a[2]) / 2, (a[1] + a[3]) / 2
        inside = [c for c in s.C if c[0] <= mx <= c[2] and c[1] <= my <= c[3]]
        if inside:
            c = min(inside, key=lambda c: (c[2] - c[0]) * (c[3] - c[1]))
            l, r, t, b = a[0] - c[0], c[2] - a[2], a[1] - c[1], c[3] - a[3]
            if min(l, r) < c[5] - E: out.append(f"{c[4]}: side padding {min(l, r):.0f} < {c[5]}: '{a[5][:34]}'")
            if min(t, b) < c[6] - E: out.append(f"{c[4]}: top/bottom padding {min(t, b):.0f} < {c[6]}: '{a[5][:34]}'")
        for c in s.C:
            if c not in inside and a[0] < c[2] - E and c[0] < a[2] - E and a[1] < c[3] - E and c[1] < a[3] - E:
                out.append(f"text crosses edge of {c[4]}: '{a[5][:30]}'")
    for i, a in enumerate(s.T):
        for b in s.T[i + 1:]:
            if a[5] != b[5] and a[0] < b[2] - E and b[0] < a[2] - E and a[1] < b[3] - E and b[1] < a[3] - E:
                out.append(f"text on text: '{a[5][:20]}' / '{b[5][:20]}'")
    for i, a in enumerate(s.C):
        for b in s.C[i + 1:]:
            if "pill" in (a[4], b[4]): continue
            ov = a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
            if ov:
                nest = (a[0] <= b[0] + E and a[1] <= b[1] + E and a[2] >= b[2] - E and a[3] >= b[3] - E) or (b[0] <= a[0] + E and b[1] <= a[1] + E and b[2] >= a[2] - E and b[3] >= a[3] - E)
                if not nest: out.append(f"containers overlap: {a[4]} / {b[4]}")
                continue
            gx = max(a[0], b[0]) - min(a[2], b[2]); gy = max(a[1], b[1]) - min(a[3], b[3]); need = max(a[7], b[7]) if "caption" in (a[4], b[4]) else min(a[7], b[7])
            if gy < 0 and gx < need - E: out.append(f"gap {gx:.0f} < {need} between {a[4]} and {b[4]}")
            if gx < 0 and gy < need - E: out.append(f"gap {gy:.0f} < {need} between {a[4]} and {b[4]}")
    return [f"{name}: {o}" for o in dict.fromkeys(out)]


# ---------------------------------------------------------------- diagram
class G:
    """Collects diagram elements; each has `at` (first step shown)."""
    def __init__(self):
        self.el, self.boxes = [], {}

    def box(self, id, x, y, w, h, label, sub="", at=1, style="box"):
        self.boxes[id] = (x, y, w, h); self.el.append(("box", id, at, dict(x=x, y=y, w=w, h=h, label=label, sub=sub, style=style)))

    def arrow(self, a, b, label="", at=1, via=None, dash=False, color=None, id=None):
        self.el.append(("arrow", id or f"{a}>{b}", at, dict(a=a, b=b, label=label, via=via, dash=dash, color=color)))

    def group(self, x, y, w, h, title, at=1, id=None):
        self.el.append(("group", id or "grp" + title, at, dict(x=x, y=y, w=w, h=h, title=title)))

    def label(self, x, y, text, at=1, size=26, color=None, bold=False, id=None):
        self.el.append(("label", id or "lab" + text[:12], at, dict(x=x, y=y, text=text, size=size, color=color, bold=bold)))

    def code(self, id, x, y, w, h, lines, at=1, title="", light=False):
        """lines: str or (str, at) or (str, at, 'hl'|'good'|'bad'). light=True draws it as a paper document."""
        self.boxes[id] = (x, y, w, h); self.el.append(("code", id, at, dict(x=x, y=y, w=w, h=h, lines=lines, title=title, light=light)))

    def chat(self, id, x, y, w, h, msgs, at=1):
        self.boxes[id] = (x, y, w, h); self.el.append(("chat", id, at, dict(x=x, y=y, w=w, h=h, msgs=msgs)))

    def dialog(self, id, x, y, w, h, title, lines, at=1):
        self.boxes[id] = (x, y, w, h); self.el.append(("dialog", id, at, dict(x=x, y=y, w=w, h=h, title=title, lines=lines)))

    def table(self, id, x, y, w, h, cols, rows, at=1):
        """cols: [(title, fraction)]; rows: [(cells, at, style)] with style None|'good'|'bad'|'hl'."""
        self.boxes[id] = (x, y, w, h); self.el.append(("table", id, at, dict(x=x, y=y, w=w, h=h, cols=cols, rows=rows)))

    def bars(self, id, x, y, w, h, items, at=1, title=""):
        """items: [(label, fraction 0..1, value text, at, style)]."""
        self.boxes[id] = (x, y, w, h); self.el.append(("bars", id, at, dict(x=x, y=y, w=w, h=h, items=items, title=title)))

    def tree(self, id, x, y, w, h, lines, at=1, title=""):
        """lines: [(indent, name, 'dir'|'file', at, tag, note)] with tag ''|'hl'|'good'|'bad'|'dim'."""
        self.boxes[id] = (x, y, w, h); self.el.append(("tree", id, at, dict(x=x, y=y, w=w, h=h, lines=lines, title=title)))

    def _sn(self, kind, id, x, y, w, h, at, **k):
        self.boxes[id] = (x, y, w, h); self.el.append((kind, id, at, dict(x=x, y=y, w=w, h=h, **k)))

    def form(self, id, x, y, w, h, table, record, fields, at=1, buttons=("Update",), cols=1):
        """Record form. fields: (label, value, at, flags) flags = words from: req ref ro hl good bad"""
        self._sn("form", id, x, y, w, h, at, table=table, record=record, fields=fields, buttons=buttons, cols=cols)

    def list(self, id, x, y, w, h, table, filt, cols, rows, at=1, button=None):
        """List view. filt: breadcrumb text; cols: [(title, fraction)]; rows: [([cells], at, None|good|bad|hl)]; button="" hides it"""
        self._sn("list", id, x, y, w, h, at, table=table, filt=filt, cols=cols, rows=rows, button=button)

    def nav(self, id, x, y, w, h, query, items, at=1):
        """Navigator. query: text typed in the filter; items: [(indent, label, at, ''|hl|good|bad|dim)]"""
        self._sn("nav", id, x, y, w, h, at, query=query, items=items)

    def flow(self, id, x, y, w, h, name, steps, at=1):
        """Flow in Workflow Studio. steps: [(trigger|action|logic|subflow|end, label, note, at, ''|hl|good|bad, indent)]"""
        self._sn("flow", id, x, y, w, h, at, name=name, steps=steps)

    def entity(self, id, x, y, w, h, name, fields, at=1):
        """Table on a schema map. fields: [(text, at, ''|hl|good|bad|dim)]. Join with g.arrow(a, b, 'extends' or 'references')"""
        self._sn("entity", id, x, y, w, h, at, name=name, fields=fields)

    def script(self, id, x, y, w, h, title, lines, at=1):
        """Script field on a record: light editor, e.g. title='Business Rule: Set total cost'"""
        self.code(id, x, y, w, h, lines, at=at, title=title, light=True)

    def fit(self):
        """Stretch and centre the drawing so it fills the canvas evenly."""
        xs, ys = [], []
        for kind, id, at, d in self.el:
            if kind == "arrow":
                if d["via"] in ("top", "bottom"):
                    a, b = self.boxes[d["a"]], self.boxes[d["b"]]
                    ys.append(min(a[1], b[1]) - 1.2 if d["via"] == "top" else max(a[1] + a[3], b[1] + b[3]) + 1.2)
                continue
            if kind == "label":
                xs += [d["x"], d["x"] + len(d["text"]) * d["size"] * 0.50 / UX]; ys += [d["y"] - 0.55, d["y"] + 0.2]; continue
            xs += [d["x"], d["x"] + d["w"]]; ys += [d["y"] - (0.35 if kind == "group" else 0), d["y"] + d["h"]]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        sx = min(1.3, 24.0 / (x1 - x0)); sy = min(1.3, 12.0 / (y1 - y0))
        ox = (24 - (x1 - x0) * sx) / 2 - x0 * sx; oy = (12 - (y1 - y0) * sy) / 2 - y0 * sy
        for kind, id, at, d in self.el:
            if kind == "arrow":
                continue
            d["x"] = d["x"] * sx + ox; d["y"] = d["y"] * sy + oy
            if kind != "label":
                d["w"] *= sx; d["h"] *= sy; 
                if id in self.boxes:
                    self.boxes[id] = (d["x"], d["y"], d["w"], d["h"])
        return self

    def at_of(self, id):
        for kind, i, at, d in self.el:
            if i == id and kind != "arrow":
                return at
        return 1


PANEL = (1.0, 1.0, 1.0)
EDGE = K["edge"]
ICON_RULES = [
    ("doc", r"\.md\b|\bpdf\b|contract|wiki|\bpolicy\b|document|prompt file|\bskill\b|golden set|held-out"),
    ("tool", r"^(search|update|book|refund|get|lookup|check|approve)_|\(order_id|tool_result|mcp server|tool executor"),
    ("code", r"your code|executor|backend|\bhook\b|worker|harness|post /|rank fusion|business rules|\bproxy\b|\bci\b|canusetool|agent sdk"),
    ("user", r"\buser\b|employee|human|person|release manager|developer laptop|teams?\b.*apps?|browser|mobile app|sessions"),
    ("data", r"store|memory file|tickets|batch results|collection service|file_id|repositor|update record|bm25|embeddings|files api|\bpay\b"),
    ("model", r"claude|haiku|agent|judge|\btier\b|orchestrator|review:|classify|messages api|managed agents"),
]


def icon_for(label):
    t = label.lower()
    if len(t) > 34:
        return None
    for name, pat in ICON_RULES:
        if re.search(pat, t):
            return name
    return None


def draw_icon(s, kind, cx, cy, ink, dark):
    c = s.c; c.save()
    c.set_source_rgba(*((1, 1, 1, 0.18) if dark else (0, 0, 0, 0.065))); c.arc(cx, cy, 27, 0, 6.2832); c.fill()
    c.set_source_rgb(*ink); c.set_line_width(3.2); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    if kind == "model":
        for k in range(8):
            a = k * 0.7854 - 1.5708; r = 15 if k % 2 == 0 else 5
            (c.move_to if k == 0 else c.line_to)(cx + r * math.cos(a), cy + r * math.sin(a))
        c.close_path(); c.fill()
    elif kind == "user":
        c.arc(cx, cy - 6, 6, 0, 6.2832); c.stroke(); c.arc(cx, cy + 16, 12, 3.4, 6.02); c.stroke()
    elif kind == "code":
        c.move_to(cx - 6, cy - 9); c.line_to(cx - 14, cy); c.line_to(cx - 6, cy + 9); c.stroke()
        c.move_to(cx + 6, cy - 9); c.line_to(cx + 14, cy); c.line_to(cx + 6, cy + 9); c.stroke()
        c.move_to(cx + 3, cy - 11); c.line_to(cx - 3, cy + 11); c.stroke()
    elif kind == "data":
        for dy in (-9, 9):
            c.save(); c.translate(cx, cy + dy); c.scale(1, 0.42); c.arc(0, 0, 12, 0, 6.2832 if dy < 0 else 3.1416); c.restore(); c.stroke()
        c.move_to(cx - 12, cy - 9); c.line_to(cx - 12, cy + 9); c.stroke(); c.move_to(cx + 12, cy - 9); c.line_to(cx + 12, cy + 9); c.stroke()
        c.save(); c.translate(cx, cy); c.scale(1, 0.42); c.arc(0, 0, 12, 0, 3.1416); c.restore(); c.stroke()
    elif kind == "doc":
        c.move_to(cx - 10, cy - 14); c.line_to(cx + 4, cy - 14); c.line_to(cx + 10, cy - 8); c.line_to(cx + 10, cy + 14); c.line_to(cx - 10, cy + 14); c.close_path(); c.stroke()
        c.set_line_width(2.6)
        for dy in (-2, 5):
            c.move_to(cx - 5, cy + dy); c.line_to(cx + 5, cy + dy); c.stroke()
    elif kind == "tool":
        for k in range(6):
            a = k * 1.0472
            (c.move_to if k == 0 else c.line_to)(cx + 14 * math.cos(a), cy + 14 * math.sin(a))
        c.close_path(); c.stroke(); c.arc(cx, cy, 5, 0, 6.2832); c.stroke()
    c.restore()


def shadow(s, x, y, w, h, r):
    c = s.c
    for k, a in ((10, 0.030), (6, 0.045), (3, 0.06)):
        c.save(); c.set_source_rgba(0.25, 0.20, 0.15, a); _rr(c, x - k * 0.3, y + k * 0.7, w + k * 0.6, h + k * 0.5, r + 2); c.fill(); c.restore()


def _rr(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -1.5708, 0); c.arc(x + w - r, y + h - r, r, 0, 1.5708)
    c.arc(x + r, y + h - r, r, 1.5708, 3.1416); c.arc(x + r, y + r, r, 3.1416, 4.7124); c.close_path()


def panel(s):
    x, y, w, h = MX, 272, W - 2 * MX, 576
    s.reg(x, y, w, h, "canvas", 16, 8, SEC)
    shadow(s, x, y, w, h, 26); s.rrect(x, y, w, h, 26, fill=PANEL, stroke=LINE, lw=2)
    c = s.c; c.set_source_rgb(*K["dots"])
    yy = y + 32
    while yy < y + h - 12:
        xx = x + 32
        while xx < x + w - 12:
            c.arc(xx, yy, 1.6, 0, 6.2832); c.fill(); xx += 32
        yy += 32


STY = {"box": (CARD, INK, EDGE), "white": (WHITE, INK, EDGE), "dark": (INK, WHITE, None), "accent": (ACC, WHITE, None),
       "good": (GOOD_BG, INK, GOOD), "bad": (BAD_BG, INK, BAD), "blue": (BLUE_BG, INK, BLUE), "ghost": (None, MUTED, FAINT)}


def _draw_box(s, d, cur):
    x, y = px(d["x"], d["y"]); w, h = d["w"] * UX, d["h"] * UY
    fill, ink, stroke = STY[d["style"]]
    if fill:
        shadow(s, x, y, w, h, 18)
    s.rrect(x, y, w, h, 18, fill=fill, stroke=(ACC if cur else stroke), lw=6 if cur else 2.5); s.reg(x, y, w, h, "box")
    lab, sub = d["label"], d["sub"]
    sizes = [34, 32, 30, 28, 26, 24, 22, 20]; P = PADX + 1
    ic = icon_for(lab) if (w >= (400 if sub else 320) and h >= 84 and d["style"] != "ghost") else None
    x0, tw = (x + 88, w - 88 - P) if ic else (x + P, w - 2 * P)
    if ic and s.width(lab, 26, True) > tw:
        ic = None; x0, tw = x + P, w - 2 * P
    cx = x0 + tw / 2; maxh = h - 2 * (PADY + 2)
    if ic:
        draw_icon(s, ic, x + 50, y + h / 2, ink, d["style"] in ("dark", "accent"))
    best = None
    for z in sizes:                       # label may take two lines before it gets small
        ll = balanced(s, lab, tw, z, True)
        if len(ll) > (1 if z > 26 else 2) or max(s.width(l, z, True) for l in ll) > tw:
            continue
        if not sub:
            if len(ll) * z * 1.22 <= maxh: best = (z, ll, 0, []); break
            continue
        for dz in [q for q in (26, 24, 22, 20) if q <= z]:
            dl = balanced(s, sub, tw, dz)
            if max(s.width(l, dz) for l in dl) <= tw and len(ll) * z * 1.22 + 8 + len(dl) * dz * 1.28 <= maxh:
                best = (z, ll, dz, dl); break
        if best: break
    if not best:                          # does not fit: audit() will report it
        best = (20, s.wrap(lab, tw, 20, True), 20 if sub else 0, s.wrap(sub, tw, 20) if sub else [])
    z, ll, dz, dl = best
    block = (len(ll) - 1) * z * 1.22 + 0.727 * z + ((10 + 0.95 * dz + (len(dl) - 1) * dz * 1.28) if dl else 0)
    yy = y + (h - block) / 2 + 0.727 * z
    for k, ln in enumerate(ll):
        s.text(ln, cx - s.width(ln, z, True) / 2, yy + k * z * 1.22, z, ink, bold=True)
    yy += (len(ll) - 1) * z * 1.22 + 10 + 0.95 * dz
    subcol = K["on_dark_muted"] if d["style"] in ("dark", "accent") else SUBTXT
    for ln in dl:
        s.text(ln, cx - s.width(ln, dz) / 2, yy, dz, subcol); yy += dz * 1.28


def _anchors(g, a, b, via):
    ax, ay, aw, ah = g.boxes[a]; bx, by, bw, bh = g.boxes[b]
    acx, acy, bcx, bcy = ax + aw / 2, ay + ah / 2, bx + bw / 2, by + bh / 2
    if via in ("top", "bottom"):
        if via == "top":
            yy = min(ay, by) - 1.1
            return [(acx, ay), (acx, yy), (bcx, yy), (bcx, by)]
        yy = max(ay + ah, by + bh) + 1.1
        return [(acx, ay + ah), (acx, yy), (bcx, yy), (bcx, by + bh)]
    yo = min(ay + ah, by + bh) - max(ay, by); xo = min(ax + aw, bx + bw) - max(ax, bx)
    if yo > 0.3:  # side by side
        ym = max(ay, by) + yo / 2
        return [(ax + aw, ym), (bx, ym)] if bcx > acx else [(ax, ym), (bx + bw, ym)]
    if xo > 0.3:  # stacked
        xm = max(ax, bx) + xo / 2
        return [(xm, ay + ah), (xm, by)] if bcy > acy else [(xm, ay), (xm, by + bh)]
    if bx - (ax + aw) > 1.2 or ax - (bx + bw) > 1.2:  # clear horizontal gap: out, across, in
        if bx > ax:
            xm = (ax + aw + bx) / 2; return [(ax + aw, acy), (xm, acy), (xm, bcy), (bx, bcy)]
        xm = (bx + bw + ax) / 2; return [(ax, acy), (xm, acy), (xm, bcy), (bx + bw, bcy)]
    # elbow: horizontal out of a, vertical into b
    sx = ax + aw if bcx > acx else ax
    ty = by if bcy > acy else by + bh
    return [(sx, acy), (bcx, acy), (bcx, ty)]


def _draw_arrow(s, g, d, cur):
    pts = [px(*p) for p in _anchors(g, d["a"], d["b"], d["via"])]
    col = d["color"] or (ACC if cur else SUBTXT)
    c = s.c; c.save(); c.set_source_rgb(*col); c.set_line_width(5 if cur else 4)
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    if d["dash"]:
        c.set_dash([14, 12])
    # stop short of the tip so the head is crisp
    (x1, y1), (x2, y2) = pts[-2], pts[-1]
    L = math.hypot(x2 - x1, y2 - y1) or 1; ux, uy = (x2 - x1) / L, (y2 - y1) / L
    tip = (x2 - ux * 4, y2 - uy * 4); base = (x2 - ux * 24, y2 - uy * 24)
    c.move_to(*pts[0])
    for i in range(1, len(pts) - 1):
        a, p, b = pts[i - 1], pts[i], (pts[i + 1] if i + 1 < len(pts) - 1 else base)
        la = math.hypot(p[0] - a[0], p[1] - a[1]) or 1; lb = math.hypot(b[0] - p[0], b[1] - p[1]) or 1
        r = min(16, la / 2, lb / 2)
        c.line_to(p[0] - (p[0] - a[0]) / la * r, p[1] - (p[1] - a[1]) / la * r)
        c.curve_to(p[0], p[1], p[0], p[1], p[0] + (b[0] - p[0]) / lb * r, p[1] + (b[1] - p[1]) / lb * r)
    c.line_to(*base); c.stroke(); c.set_dash([])
    c.move_to(*tip); c.line_to(base[0] - uy * 12, base[1] + ux * 12); c.line_to(base[0] + uy * 12, base[1] - ux * 12)
    c.close_path(); c.fill(); c.restore()
    if d["label"]:
        seg = max(range(len(pts) - 1), key=lambda i: math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]))
        mx, my = (pts[seg][0] + pts[seg + 1][0]) / 2, (pts[seg][1] + pts[seg + 1][1]) / 2
        z = 23; w = s.width(d["label"], z, True)
        s.rrect(mx - w / 2 - 16, my - 20, w + 32, 40, 20, fill=PANEL, stroke=col, lw=2); s.reg(mx - w / 2 - 16, my - 20, w + 32, 40, "pill", 12, 6, 8)
        s.text(d["label"], mx - w / 2, my + z * 0.36, z, col, bold=True)


def _draw_group(s, d, cur):
    x, y = px(d["x"], d["y"]); w, h = d["w"] * UX, d["h"] * UY
    c = s.c; c.save(); c.set_dash([10, 10]); s.rrect(x, y, w, h, 20, stroke=ACC if cur else MUTED, lw=3); c.restore()
    z = 22; tw = s.width(d["title"], z, True)
    s.rect(x + 24, y - 16, tw + 24, 32, PANEL); s.text(d["title"], x + 36, y + 8, z, ACC if cur else MUTED, bold=True)


def _draw_code(s, d, step, cur):
    x, y = px(d["x"], d["y"]); w, h = d["w"] * UX, d["h"] * UY
    light = d.get("light")
    shadow(s, x, y, w, h, 16)
    s.rrect(x, y, w, h, 16, fill=(1, 1, 1) if light else K["code_bg"], stroke=(EDGE if light else None), lw=2.5); s.reg(x, y, w, h, "code")
    top = y + 16
    if d["title"]:
        s.c.save(); _rr(s.c, x, y, w, h, 16); s.c.clip(); s.rect(x, y, w, 48, HEAD if light else K["code_bar"]); s.c.restore()
        if light:
            s.text(d["title"], x + 24, y + 32, 22, SUBTXT, bold=True)
        else:
            for k, colr in enumerate(((0.93, 0.42, 0.37), (0.96, 0.75, 0.31), (0.38, 0.78, 0.42))):
                s.c.set_source_rgb(*colr); s.c.arc(x + 31 + k * 22, y + 24, 6.5, 0, 6.2832); s.c.fill()
            s.text(d["title"], x + 104, y + 32, 22, (0.78, 0.76, 0.72), bold=True)
        top = y + 48 + 12
    if cur:
        s.rrect(x, y, w, h, 16, stroke=ACC, lw=5)
    lines = [(l, 1, "") if isinstance(l, str) else (tuple(l) + ("",))[:3] for l in d["lines"]]
    n = len(lines); lh = min(46, (y + h - 12 - top) / max(n, 1)); z = min(28, lh * 0.70)
    s.c.select_font_face(MONO, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL); s.c.set_font_size(z)
    maxw = max(extents(s.c, l[0], z, mono=True)[4] for l in lines) if lines else 0
    if maxw > w - 50:
        z *= (w - 50) / maxw
        for _ in range(12):                # hinting makes widths jump, so step down until it really fits
            s.c.set_font_size(z)
            if max(extents(s.c, l[0], z, mono=True)[4] for l in lines) <= w - 50: break
            z -= 0.25
        lh = min(lh, z * 1.75)
    for i, (txt, at, tag) in enumerate(lines):
        if at > step:
            continue
        yy = top + i * lh
        col = INK if light else (0.92, 0.91, 0.88)
        if tag == "dim":
            col = (0.55, 0.53, 0.50) if light else (0.58, 0.57, 0.55)
        if tag == "hl" or (at == step and at > 1 and not tag):
            s.rect(x + 10, yy + 1, w - 20, lh, HL_BG if light else (0.24, 0.24, 0.12)); col = HL if light else (1.0, 0.90, 0.62)
        if tag == "good":
            s.rect(x + 10, yy + 1, w - 20, lh, GOOD_BG if light else (0.13, 0.27, 0.22)); col = GOOD if light else (0.72, 0.95, 0.84)
        if tag == "bad":
            s.rect(x + 10, yy + 1, w - 20, lh, BAD_BG if light else (0.33, 0.14, 0.13)); col = BAD if light else (1.0, 0.76, 0.72)
        s.mono(txt, x + 25, yy + lh / 2 + z * 0.36, z, col)


def _avatar(s, who, cx, cy):
    c = s.c; col = {"assistant": ACC, "code": BLUE}.get(who, INK)
    c.set_source_rgb(*col); c.arc(cx, cy, 28, 0, 6.2832); c.fill()
    draw_icon(s, {"assistant": "model", "code": "code"}.get(who, "user"), cx, cy, WHITE, True)


def _draw_chat(s, d, step, cur):
    """Chat bubbles. msgs: [(who, name, text, at, style)]; who = user | assistant | person | code. Users right, the rest left."""
    x, y = px(d["x"], d["y"]); w, h = d["w"] * UX, d["h"] * UY
    n = len(d["msgs"]); bw = w * 0.80 - 72
    wrap = lambda t, z: [l for part in t.split("\n") for l in s.wrap(part, bw - 56, z)]   # keeps the line breaks of a prompt
    for z in (34, 31, 28, 26, 24, 22, 20):
        hs = [len(wrap(m[2], z)) * z * 1.3 + 64 for m in d["msgs"]]
        if sum(hs) + 24 * (n - 1) <= h: break
    yy = y + (h - sum(hs) - 24 * (n - 1)) / 2
    for (who, name, text, at, sty), bh in zip(d["msgs"], hs):
        if at <= step:
            right = who == "user"; lines = wrap(text, z)
            bw2 = min(bw, max([s.width(l, z) for l in lines] + [s.width(name, 21, True)]) + 60)
            bx = x + w - 72 - bw2 if right else x + 72
            fill = {"good": GOOD_BG, "bad": BAD_BG, "blue": BLUE_BG}.get(sty, K["head"] if right else BLUE_BG)
            col = {"good": GOOD, "bad": BAD}.get(sty, INK)
            s.rrect(bx, yy, bw2, bh, 22, fill=fill, stroke=ACC if (at == step and step > 1) else {"good": GOOD, "bad": BAD}.get(sty, EDGE), lw=5 if (at == step and step > 1) else 2.5); s.reg(bx, yy, bw2, bh, "bubble")
            _avatar(s, who, x + w - 28 if right else x + 28, yy + 30)
            s.text(name, bx + 28, yy + 34, 21, MUTED, bold=True)
            for k, ln in enumerate(lines):
                s.text(ln, bx + 28, yy + 34 + z * 1.3 * (k + 1), z, col)
        yy += bh + 24


def _draw_dialog(s, d, step, cur):
    """An approval card, as the person sees it: title, lines, two buttons."""
    x, y = px(d["x"], d["y"]); w, h = d["w"] * UX, d["h"] * UY
    shadow(s, x, y, w, h, 20); s.rrect(x, y, w, h, 20, fill=WHITE, stroke=ACC if cur else EDGE, lw=5 if cur else 2.5); s.reg(x, y, w, h, "dialog")
    _avatar(s, "user", x + 56, y + 56)
    z = fit_text(s, d["title"], w - 128, [30, 28, 26, 24, 22], bold=True); s.text(d["title"], x + 100, y + 56 + z * 0.36, z, INK, bold=True)
    top, bot = y + 100, y + h - 24 - 60 - 16; n = len(d["lines"]); lh = min(44, (bot - top) / n); z2 = min(26, lh * 0.66)
    z2 = min([z2] + [z2 * (w - 60) / max(1, s.width(l, z2)) for l in d["lines"]])
    for i, l in enumerate(d["lines"]):
        s.text(l, x + 28, top + i * lh + lh / 2 + z2 * 0.36, z2, SUBTXT)
    bw = (w - 48 - 24) / 2
    for k, (t, f, ink) in enumerate((("Approve", GOOD, WHITE), ("Deny", WHITE, BAD))):
        bx, by = x + 24 + k * (bw + 24), y + h - 84
        s.rrect(bx, by, bw, 60, 14, fill=f, stroke=GOOD if k == 0 else BAD, lw=3); s.reg(bx, by, bw, 60, "button")
        s.text(t, bx + bw / 2 - s.width(t, 26, True) / 2, by + 30 + 26 * 0.36, 26, ink, bold=True)


TINT = {"good": (GOOD_BG, GOOD), "bad": (BAD_BG, BAD), "hl": (HL_BG, HL), "blue": (BLUE_BG, BLUE)}


def _draw_table(s, d, step, cur):
    x, y = px(d["x"], d["y"]); w, h = d["w"] * UX, d["h"] * UY
    rows = d["rows"]; hh = min(58, h / (len(rows) + 1)); rh = (h - hh) / len(rows)
    shadow(s, x, y, w, h, 16); s.rrect(x, y, w, h, 16, fill=WHITE, stroke=EDGE, lw=2.5); s.reg(x, y, w, h, "table")
    s.c.save(); _rr(s.c, x, y, w, h, 16); s.c.clip()
    s.rect(x, y, w, hh, INK)
    cx = x
    for title, fr in d["cols"]:
        tz = fit_text(s, title, fr * w - 50, [26, 24, 22, 20], bold=True); s.text(title, cx + 25, y + hh / 2 + tz * 0.36, tz, WHITE, bold=True); cx += fr * w
    for i, (cells, at, sty) in enumerate(rows):
        if at > step:
            continue
        ry = y + hh + i * rh
        if sty in TINT:
            s.rect(x, ry, w, rh, TINT[sty][0])
        elif i % 2:
            s.rect(x, ry, w, rh, K["zebra"])
        s.rect(x, ry, w, 2, LINE)
        cx = x
        for j, ((title, fr), cell) in enumerate(zip(d["cols"], cells)):
            cw = fr * w - 50
            z, lines = fit_para(s, cell, cw, rh - 20, [32, 30, 28, 26, 24, 22, 20], bold=True)
            yy = centred(ry + rh / 2, len(lines), z, 1.25)
            col = TINT[sty][1] if (sty in ("good", "bad") and j == len(cells) - 1) else INK
            for ln in lines:
                s.text(ln, cx + 25, yy, z, col, bold=(j == 0 or col != INK)); yy += z * 1.25
            cx += fr * w
    s.c.restore()
    for i, (cells, at, sty) in enumerate(rows):
        if at == step and step > 1:
            s.rrect(x + 3, y + hh + i * rh + 3, w - 6, rh - 6, 10, stroke=ACC, lw=5)


BARCOL = {"good": GOOD, "bad": BAD, "accent": ACC, "blue": BLUE, "dark": INK, "muted": (0.62, 0.60, 0.56)}


def _draw_bars(s, d, step, cur):
    x, y = px(d["x"], d["y"]); w, h = d["w"] * UX, d["h"] * UY
    shadow(s, x, y, w, h, 16); s.rrect(x, y, w, h, 16, fill=WHITE, stroke=EDGE, lw=2.5); s.reg(x, y, w, h, "bars")
    top = y + 20
    if d["title"]:
        s.text(d["title"], x + 28, y + 46, 24, SUBTXT, bold=True); top = y + 66
    items = d["items"]; rh = (y + h - 16 - top) / len(items)
    lw_ = max(s.width(it[0], 26, True) for it in items) + 28; lw_ = min(lw_, w * 0.42)
    vw = max(s.width(it[2], 30, True) for it in items) + 24
    bx = x + 28 + lw_; bw = w - 56 - lw_ - vw; bh = min(54, rh * 0.56)
    for i, (lab, fr, val, at, sty) in enumerate(items):
        if at > step:
            continue
        cy = top + i * rh + rh / 2
        z, lines = fit_para(s, lab, lw_ - 16, rh - 8, [26, 24, 22, 20], bold=True)
        yy = centred(cy, len(lines), z, 1.2)
        for ln in lines:
            s.text(ln, x + 28, yy, z, INK, bold=True); yy += z * 1.2
        s.rrect(bx, cy - bh / 2, bw, bh, bh / 2, fill=HEAD)
        ww = max(bh, bw * fr) if fr > 0 else 0
        if ww:
            s.rrect(bx, cy - bh / 2, ww, bh, bh / 2, fill=BARCOL[sty])
        s.text(val, bx + ww + 16, cy + 11, 30, BARCOL[sty], bold=True)
        if at == step and step > 1:
            s.rrect(x + 10, cy - rh / 2 + 4, w - 20, rh - 8, 12, stroke=ACC, lw=4)


def _draw_tree(s, d, step, cur):
    x, y = px(d["x"], d["y"]); w, h = d["w"] * UX, d["h"] * UY
    shadow(s, x, y, w, h, 16); s.rrect(x, y, w, h, 16, fill=WHITE, stroke=EDGE, lw=2.5); s.reg(x, y, w, h, "tree")
    top = y + 18
    if d["title"]:
        s.c.save(); _rr(s.c, x, y, w, h, 16); s.c.clip(); s.rect(x, y, w, 46, HEAD); s.c.restore()
        s.text(d["title"], x + 24, y + 31, 22, SUBTXT, bold=True); top = y + 58
    lines = d["lines"]; lh = min(54, (y + h - 12 - top) / len(lines)); z = min(26, lh * 0.56)
    c = s.c
    for i, (ind, name, kind, at, tag, note) in enumerate(lines):
        if at > step:
            continue
        yy = top + i * lh; ix = x + 30 + ind * 40
        if tag in TINT:
            s.rrect(x + 10, yy + 3, w - 20, lh - 6, 8, fill=TINT[tag][0])
        if at == step and step > 1:
            s.rrect(x + 10, yy + 3, w - 20, lh - 6, 8, stroke=ACC, lw=4)
        col = (0.62, 0.60, 0.56) if tag == "dim" else INK
        cy = yy + lh / 2
        c.save(); c.set_line_width(2.6); c.set_line_join(cairo.LINE_JOIN_ROUND)
        if kind == "dir":
            c.set_source_rgb(*(ACC if tag != "dim" else col)); c.move_to(ix, cy - 9); c.line_to(ix + 9, cy - 9); c.line_to(ix + 13, cy - 5); c.line_to(ix + 26, cy - 5)
            c.line_to(ix + 26, cy + 10); c.line_to(ix, cy + 10); c.close_path(); c.fill()
        else:
            c.set_source_rgb(*col); c.move_to(ix + 4, cy - 12); c.line_to(ix + 15, cy - 12); c.line_to(ix + 21, cy - 6); c.line_to(ix + 21, cy + 12); c.line_to(ix + 4, cy + 12); c.close_path(); c.stroke()
        c.restore()
        c.select_font_face(MONO, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if kind == "dir" else cairo.FONT_WEIGHT_NORMAL); c.set_font_size(z)
        c.set_source_rgb(*col); show(c, name, ix + 40, cy + z * 0.35, z, mono=True); s.T.append((ix + 40, cy - z * 0.4, ix + 40 + extents(c, name, z, mono=True)[4], cy + z * 0.4, z, name))
        if note:
            nx = x + w * 0.50
            zz = fit_text(s, note, x + w - 24 - nx, [22, 21, 20])
            s.text(note, nx, cy + zz * 0.36, zz, TINT[tag][1] if tag in ("good", "bad") else SUBTXT, bold=tag in ("good", "bad", "hl"))


# ---------------------------------------------------------------- platform-style parts (simplified, no logos or copied icons)
NAVY = K["header"]; SOFT = HEAD; LINK = K["link"]


def _pane(s, d, kind, cur, head):
    x, y = px(d["x"], d["y"]); w, h = d["w"] * UX, d["h"] * UY
    shadow(s, x, y, w, h, 12); s.rrect(x, y, w, h, 12, fill=WHITE, stroke=LINE, lw=2.5); s.reg(x, y, w, h, kind)
    if head:
        s.c.save(); _rr(s.c, x, y, w, h, 12); s.c.clip(); s.rect(x, y, w, 52, head); s.c.restore()
    if cur: s.rrect(x, y, w, h, 12, stroke=ACC, lw=5)
    return x, y, w, h


def _btn(s, right, cy, t, solid):
    z = 20; bw = s.width(t, z, True) + 32
    s.rrect(right - bw, cy - 17, bw, 34, 6, fill=ACC if solid else WHITE, stroke=None if solid else FAINT, lw=2)
    s.text(t, right - bw + 16, cy + z * 0.3635, z, WHITE if solid else INK, bold=True)
    return right - bw - 10


def _draw_form(s, d, step, cur):
    x, y, w, h = _pane(s, d, "form", cur, SOFT); cy = y + 26; r = x + w - 24
    for i, b in enumerate(d["buttons"]): r = _btn(s, r, cy, b, i == 0)
    room = r - x - 24 - 10; t, rec = d["table"], d["record"]
    z = fit_text(s, t + "   " + rec, room, [24, 22, 21, 20], bold=True)
    s.text(t, x + 24, cy + z * 0.3635, z, MUTED); s.text(rec, x + 24 + s.width(t + "   ", z), cy + z * 0.3635, z, INK, bold=True)
    F, nc = d["fields"], d["cols"]; rows = -(-len(F) // nc); top = y + 52 + 10; rh = min(62, (y + h - 12 - top) / rows); cw = (w - 48 - 28 * (nc - 1)) / nc
    lw = min(cw * 0.46, max(s.width(f[0], 22) for f in F) + 34)
    for i, (lab, val, at, fl) in enumerate(F):
        if at > step: continue
        fx = x + 24 + (i // rows) * (cw + 28); fy = top + (i % rows) * rh; m = fy + rh / 2; bh = min(44, rh - 7); fl = fl.split()
        tag = next((k for k in ("hl", "good", "bad") if k in fl), None); vx, vw = fx + lw, cw - lw
        lz = fit_text(s, lab, lw - 30, [22, 21, 20])
        if "req" in fl: s.text("*", fx, m + lz * 0.44, 26, BAD, bold=True)
        s.text(lab, fx + 16, m + lz * 0.3635, lz, INK)
        s.rrect(vx, m - bh / 2, vw, bh, 5, fill=TINT[tag][0] if tag else (SOFT if "ro" in fl else WHITE), stroke=TINT[tag][1] if tag else FAINT, lw=3 if tag and at == step and step > 1 else 2)
        vz = fit_text(s, val, vw - 28 - (30 if "ref" in fl else 0), [23, 22, 21, 20])
        s.text(val, vx + 14, m + vz * 0.3635, vz, TINT[tag][1] if tag in ("good", "bad") else (MUTED if "ro" in fl else INK), bold=bool(tag))
        if "ref" in fl:
            c = s.c; c.set_source_rgb(*ACC); c.set_line_width(3); c.new_path(); c.arc(vx + vw - 22, m - 2, 7, 0, 6.2832); c.stroke(); c.move_to(vx + vw - 17, m + 3); c.line_to(vx + vw - 11, m + 9); c.stroke()



def _draw_list(s, d, step, cur):
    x, y, w, h = _pane(s, d, "list", cur, SOFT); cy = y + 26; b = THEME["list_button"] if d["button"] is None else d["button"]; r = _btn(s, x + w - 24, cy, b, True) if b else x + w - 24
    z = fit_text(s, d["table"], r - x - 40, [24, 22, 21, 20], bold=True); s.text(d["table"], x + 24, cy + z * 0.3635, z, INK, bold=True)
    top = y + 52
    if d["filt"]:
        fz = fit_text(s, d["filt"], w - 48, [22, 21, 20]); s.text(d["filt"], x + 24, top + 20 + fz * 0.3635, fz, LINK); top += 40
    n = len(d["rows"]); hh = 40; rh = min(58, (y + h - 6 - top - hh) / n)
    s.rect(x + 2, top, w - 4, hh, K["list_head"]); cx = x
    for t, fr in d["cols"]:
        tz = fit_text(s, t, fr * w - 34, [22, 21, 20], bold=True); s.text(t, cx + 24, top + hh / 2 + tz * 0.3635, tz, INK, bold=True); cx += fr * w
    for i, (cells, at, sty) in enumerate(d["rows"]):
        ry = top + hh + i * rh
        if at > step: continue
        if sty in TINT: s.rect(x + 2, ry + 1, w - 4, rh - 1, TINT[sty][0])
        s.rect(x + 2, ry + rh - 1, w - 4, 1.5, LINE); cx = x
        for j, ((t, fr), v) in enumerate(zip(d["cols"], cells)):
            vz = fit_text(s, v, fr * w - 34, [24, 23, 22, 21, 20]); col = TINT[sty][1] if sty in ("good", "bad") and j else (LINK if j == 0 else INK)
            s.text(v, cx + 24, ry + rh / 2 + vz * 0.3635, vz, col, bold=(j == 0 or sty in ("good", "bad"))); cx += fr * w
        if at == step and step > 1: s.rrect(x + 4, ry + 3, w - 8, rh - 6, 6, stroke=ACC, lw=4)


def _draw_nav(s, d, step, cur):
    x, y = px(d["x"], d["y"]); w, h = d["w"] * UX, d["h"] * UY
    shadow(s, x, y, w, h, 12); s.rrect(x, y, w, h, 12, fill=NAVY, stroke=ACC if cur else None, lw=5); s.reg(x, y, w, h, "nav")
    t = THEME["nav_title"]; s.text(t, x + 24, y + 38, 24, WHITE, bold=True); s.rect(x + 24, y + 47, s.width(t, 24, True), 4, STRIPE)
    s.rrect(x + 24, y + 62, w - 48, 44, 22, fill=K["nav_chip"], stroke=K["nav_line"], lw=2)
    q = d["query"] or TXT["filter"]; qz = fit_text(s, q, w - 96, [22, 21, 20]); s.text(q, x + 44, y + 84 + qz * 0.3635, qz, WHITE if d["query"] else K["on_dark_muted"])
    I = d["items"]; top = y + 116; lh = min(48, (y + h - 12 - top) / max(1, len(I)))
    for i, (ind, lab, at, tag) in enumerate(I):
        if at > step: continue
        yy = top + i * lh; col = {"hl": (1.0, 0.85, 0.55), "good": (0.62, 0.92, 0.60), "bad": (1.0, 0.68, 0.64), "dim": K["nav_dim"]}.get(tag, WHITE)
        if tag in ("hl", "good", "bad"): s.rrect(x + 12, yy + 2, w - 24, lh - 4, 6, fill=K["nav_chip"])
        z = fit_text(s, lab, w - 60 - ind * 28, [23, 22, 21, 20], bold=ind == 0); s.text(lab, x + 28 + ind * 28, yy + lh / 2 + z * 0.3635, z, col, bold=ind == 0)


STEPC = {"trigger": (0.36, 0.25, 0.62), "action": ACC, "logic": (0.55, 0.40, 0.05), "subflow": (0.16, 0.45, 0.30), "end": (0.35, 0.42, 0.46)}


def _draw_flow(s, d, step, cur):
    x, y, w, h = _pane(s, d, "flow", cur, SOFT); z = fit_text(s, d["name"], w - 48, [24, 22, 21, 20], bold=True); s.text(d["name"], x + 24, y + 26 + z * 0.3635, z, INK, bold=True)
    S = [tuple(t) + ("", 0)[len(t) - 4:] if len(t) < 6 else t for t in d["steps"]]; top = y + 60; rh = min(74, (y + h - 12 - top) / len(S)); n = 0; pos = []
    for i, (kind, lab, note, at, tag, ind) in enumerate(S):
        num = kind == "trigger"; n += 0 if num else 1
        if at > step: continue
        bx = x + 24 + ind * 44; yy = top + i * rh; bh = rh - 12; bw = x + w - 24 - bx; m = yy + rh / 2
        if i: s.rect(bx + 22, m - bh / 2 - 12, 4, 12, FAINT)
        s.rrect(bx, m - bh / 2, bw, bh, 8, fill=TINT[tag][0] if tag in TINT else WHITE, stroke=ACC if (at == step and step > 1) else (TINT[tag][1] if tag in TINT else LINE), lw=4 if at == step and step > 1 else 2)
        sq = min(34, bh - 8); s.rrect(bx + 8, m - sq / 2, sq, sq, 6, fill=STEPC[kind])
        if num:
            c = s.c; c.set_source_rgb(1, 1, 1); q = sq * 0.24; cx = bx + 8 + sq / 2; c.move_to(cx - q * 0.7, m - q); c.line_to(cx + q, m); c.line_to(cx - q * 0.7, m + q); c.close_path(); c.fill()
        else:
            t = str(n); s.text(t, bx + 8 + sq / 2 - s.width(t, 20, True) / 2, m + 20 * 0.3635, 20, WHITE, bold=True)
        tx = bx + sq + 24; tw = bx + bw - 14 - tx
        full = lab + ("    " + note if note else ""); fz = fit_text(s, full, tw, [24, 23, 22, 21, 20], bold=True)
        s.text(lab, tx, m + fz * 0.3635, fz, INK, bold=True)
        if note: s.text(note, tx + s.width(lab + "    ", fz, True), m + fz * 0.3635, fz, TINT[tag][1] if tag in ("good", "bad") else MUTED)


def _draw_entity(s, d, step, cur):
    x, y, w, h = _pane(s, d, "entity", cur, NAVY); z = fit_text(s, d["name"], w - 48, [24, 22, 21, 20], bold=True); s.text(d["name"], x + 24, y + 26 + z * 0.3635, z, WHITE, bold=True)
    F = d["fields"]; top = y + 58; rh = min(48, (y + h - 8 - top) / max(1, len(F)))
    for i, (t, at, tag) in enumerate(F):
        if at > step: continue
        yy = top + i * rh
        if tag in TINT: s.rrect(x + 10, yy + 2, w - 20, rh - 4, 5, fill=TINT[tag][0], stroke=ACC if at == step and step > 1 else None, lw=3)
        fz = fit_text(s, t, w - 52, [23, 22, 21, 20]); s.text(t, x + 26, yy + rh / 2 + fz * 0.3635, fz, TINT[tag][1] if tag in ("good", "bad") else ((0.55, 0.62, 0.66) if tag == "dim" else INK), bold=tag in ("hl", "good", "bad"))


SN = {"form": _draw_form, "list": _draw_list, "nav": _draw_nav, "flow": _draw_flow, "entity": _draw_entity}


def draw_diagram(s, g, step, hi=None):
    order = {"group": 0, "arrow": 1, "box": 2, "code": 2, "table": 2, "bars": 2, "tree": 2, "chat": 2, "dialog": 2, "form": 2, "list": 2, "nav": 2, "flow": 2, "entity": 2, "label": 3}
    panel(s)
    for kind, id, at, d in sorted(g.el, key=lambda e: order[e[0]]):
        if kind == "arrow":
            at = max(at, g.at_of(d["a"]), g.at_of(d["b"]))   # never draw an arrow before both ends exist
        if at > step:
            continue
        cur = (id in hi) if hi is not None else (at == step and step > 1)
        if kind == "box":
            _draw_box(s, d, cur)
        elif kind == "arrow":
            _draw_arrow(s, g, d, cur)
        elif kind == "group":
            _draw_group(s, d, cur)
        elif kind == "code":
            _draw_code(s, d, step, cur)
        elif kind == "table":
            _draw_table(s, d, step, cur)
        elif kind == "bars":
            _draw_bars(s, d, step, cur)
        elif kind == "tree":
            _draw_tree(s, d, step, cur)
        elif kind == "chat":
            _draw_chat(s, d, step, cur)
        elif kind == "dialog":
            _draw_dialog(s, d, step, cur)
        elif kind in SN:
            SN[kind](s, d, step, cur)
        elif kind == "label":
            x, y = px(d["x"], d["y"]); s.text(d["text"], x, y, d["size"], d["color"] or (ACC if cur else MUTED), bold=d["bold"])


def lint(g, name):
    """Report overlaps: element on element, label on element, arrow through or arrow label on an unrelated element."""
    s = Slide("", 0, GUIDE); out = []
    R = {id: (d["x"], d["y"], d["x"] + d["w"], d["y"] + d["h"]) for kind, id, at, d in g.el if kind in ("box", "code", "table", "bars", "tree", "chat", "dialog", "form", "list", "nav", "flow", "entity")}
    def hit(a, b, pad=0.0):
        return a[0] < b[2] - pad and b[0] < a[2] - pad and a[1] < b[3] - pad and b[1] < a[3] - pad
    ids = list(R)
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            if hit(R[ids[i]], R[ids[j]], 0.02):
                out.append(f"overlap {ids[i]} / {ids[j]}")
            else:
                a, b = R[ids[i]], R[ids[j]]
                gx = max(a[0], b[0]) - min(a[2], b[2]); gy = max(a[1], b[1]) - min(a[3], b[3])
                if (gy < 0 and 0 <= gx < 0.34) or (gx < 0 and 0 <= gy < 0.53):
                    out.append(f"tight gap {ids[i]} / {ids[j]}")
    pills = []
    for kind, id, at, d in g.el:
        if kind == "label":
            w = s.width(d["text"], d["size"], d["bold"]) / UX; r = (d["x"], d["y"] - d["size"] * 0.8 / UY, d["x"] + w, d["y"] + d["size"] * 0.25 / UY)
            if r[2] > 24.1 or r[0] < -0.1:
                out.append(f"label off canvas '{d['text'][:20]}'")
            for k, rr in R.items():
                if hit(r, rr, 0.02):
                    out.append(f"label '{d['text'][:20]}' on {k}")
        if kind == "arrow":
            pts = _anchors(g, d["a"], d["b"], d["via"])
            for k, rr in R.items():
                if k in (d["a"], d["b"]):
                    continue
                for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                    seg = (min(x1, x2) - 0.01, min(y1, y2) - 0.01, max(x1, x2) + 0.01, max(y1, y2) + 0.01)
                    if hit(seg, rr, 0.05):
                        out.append(f"arrow {id} crosses {k}")
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                pass
            if min(p[1] for p in pts) < -0.2 or max(p[1] for p in pts) > 12.2:
                out.append(f"arrow {id} off canvas")
            if d["label"]:
                seg = max(range(len(pts) - 1), key=lambda i: math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]))
                mx, my = (pts[seg][0] + pts[seg + 1][0]) / 2, (pts[seg][1] + pts[seg + 1][1]) / 2
                w = (s.width(d["label"], 23, True) + 24) / UX; hh = 23 * 1.7 / UY
                r = (mx - w / 2, my - hh / 2, mx + w / 2, my + hh / 2)
                for k, rr in R.items():
                    if hit(r, rr, 0.02):
                        out.append(f"arrow label '{d['label']}' on {k}")
                for pr, pl in pills:
                    if hit(r, pr):
                        out.append(f"arrow labels collide '{d['label']}' / '{pl}'")
                pills.append((r, d["label"]))
                L = math.hypot(pts[seg + 1][0] - pts[seg][0], (pts[seg + 1][1] - pts[seg][1]) * UY / UX)
                if pts[seg][1] == pts[seg + 1][1] and w > L - 0.5:
                    out.append(f"arrow label '{d['label']}' longer than its arrow")
    return [f"{name}: {o}" for o in dict.fromkeys(out)]


def caption(s, text):
    if not text:
        return
    y, h = CAP_Y, CAP_H
    s.rrect(MX, y, W - 2 * MX, h, 18, fill=INK); s.rect(MX + 24, y + 24, 8, h - 48, STRIPE); s.reg(MX, y, W - 2 * MX, h, "caption", 24, 12, SEC)
    z, lines = fit_para(s, text, W - 2 * MX - 56 - 32, h - 24, [32, 30, 28, 26, 24, 22], bold=True)
    yy = centred(y + h / 2, len(lines), z, 1.3)
    for ln in lines:
        s.text(ln, MX + 56, yy, z, WHITE, bold=True); yy += z * 1.3


def source_line(s, dom, sec):
    """The section of the questions and sources document that belongs to this slide, worded as its headings."""
    z, y = 22, 1026; lab = TXT["doc"]; s.text(lab, MX, y, z, ACC, bold=True); x = MX + s.width(lab, z, True) + 20
    t = f"{dom}  \u203a  {sec}  \u203a  {TXT['sources']}"; assert x + s.width(t, z) <= W - MX, t
    s.text(t, x, y, z, MUTED)


def base(part, prog, title, sub):
    s = Slide(part, prog, GUIDE)
    z = fit_text(s, title, W - 2 * MX, [62, 56, 50, 46, 42], bold=True, display=True)
    s.text(title, MX, 174, z, INK, bold=True, display=True)
    if sub:
        s.text(sub, MX, 224, 28, MUTED)
    return s


# ---------------------------------------------------------------- question slide
def question_slide(part, prog, q, state, num):
    """state: 0 scenario, 1 options, 2 think, 3 reveal, 4 trap."""
    s = Slide(part, prog, GUIDE)
    pw = s.width(TXT["question"], 26, True) + 2 * PADX
    s.rrect(MX, 120, pw, 48, 24, fill=ACC); s.reg(MX, 120, pw, 48, "pill", PADX - 2, 6, 8)   # 6: room for accents such as Å
    s.text(TXT["question"], MX + PADX, 144 + 26 * 0.3635, 26, WHITE, bold=True)
    s.text(num, MX + pw + 24, 144 + 26 * 0.3635, 26, MUTED)
    n = len(q["opts"]); IW = W - 2 * MX - 96 - 104          # option text width: letter column left, mark column right
    bot = CAP_Y - SEC
    for z in (36, 34, 32, 30, 28):
        lines = balanced(s, q["scen"], W - 2 * MX, z)
        end = 168 + SEC + 0.727 * z + (len(lines) - 1) * z * 1.32 + 0.22 * z
        rh = min(96, (bot - (end + SEC) - ROW * (n - 1)) / n)
        # every option must fit with its padding at a readable size
        for oz in (30, 28, 26, 24):
            wr = [s.wrap(o, IW, oz, True) for o in q["opts"]]
            need = max((len(w) - 1) * oz * 1.28 + oz * 0.98 for w in wr) + 2 * PADY + 6
            if need <= rh: break
        else:
            continue
        # prefer one-line options over a big font
        for o1 in (28, 26):
            if o1 < oz and max(len(w) for w in wr) > 1 and all(len(s.wrap(o, IW, o1, True)) == 1 for o in q["opts"]):
                oz = o1; wr = [s.wrap(o, IW, oz, True) for o in q["opts"]]; break
        break
    yy = 168 + SEC + 0.727 * z
    for ln in lines:
        s.text(ln, MX, yy, z, INK); yy += z * 1.32
    top = bot - n * rh - ROW * (n - 1)
    if top - end > 72: top = end + 72
    correct = q["ans"] if isinstance(q["ans"], (list, tuple)) else [q["ans"]]
    for i, ol in enumerate(wr):
        if state < 1:
            break
        y = top + i * (rh + ROW); cy = y + rh / 2
        fill, stroke, ink = CARD, None, INK
        bad = state == 4 and q.get("trap") and i == q["trap"][0]
        if state >= 3:
            if i in correct:
                fill, stroke = GOOD_BG, GOOD
            elif bad:
                fill, stroke = BAD_BG, BAD
            else:
                fill, ink = BG, MUTED; stroke = FAINT
        s.rrect(MX, y, W - 2 * MX, rh, 12, fill=fill, stroke=stroke or LINE, lw=4 if stroke else 2.5); s.reg(MX, y, W - 2 * MX, rh, "option", PADX, PADY, ROW)
        s.text("ABCDE"[i], MX + 32, cy + 38 * 0.3635, 38, ACC if state < 3 else (GOOD if i in correct else ink), bold=True, display=True)
        oy = centred(cy, len(ol), oz, 1.28)
        for ln in ol:
            s.text(ln, MX + 96, oy, oz, ink, bold=(state >= 3 and i in correct)); oy += oz * 1.28
        c = s.c; cx = W - MX - 52; c.set_line_width(7); c.set_line_cap(cairo.LINE_CAP_ROUND)
        if state >= 3 and i in correct:
            c.set_source_rgb(*GOOD); c.move_to(cx - 16, cy + 1); c.line_to(cx - 4, cy + 13); c.line_to(cx + 18, cy - 13); c.stroke()
        elif bad:
            c.set_source_rgb(*BAD); c.move_to(cx - 13, cy - 13); c.line_to(cx + 13, cy + 13); c.move_to(cx + 13, cy - 13); c.line_to(cx - 13, cy + 13); c.stroke()
    if state == 2:
        caption(s, TXT["pause_one"] if len(correct) == 1 else TXT["pause_two"].format(count=TXT["count_words"][len(correct)]))
    if state == 3:
        caption(s, q["why_cap"])
    if state == 4:
        caption(s, q["trap"][2])
    return s


def section_card(n, total, title, weight, nconcepts, prog):
    s = Slide("", prog, GUIDE)
    s.rect(0, 0, W, H - 10, INK)
    s.text(GUIDE, MX, 78, 26, FAINT, bold=True)
    s.text(TXT["domain"].format(n=n, total=total), MX, 430, 54, ON_DARK, bold=True, display=True)
    z = fit_text(s, title, W - 2 * MX, [104, 92, 80, 70, 62], bold=True, display=True)
    s.text(title, MX, 560, z, WHITE, bold=True, display=True)
    s.text(TXT["card"].format(weight=weight, count=nconcepts), MX, 640, 36, FAINT)
    return s


# ---------------------------------------------------------------- speech
# Spoken form of written terms. exam.json can add its own under "say": {"IAM": "I A M", ...}; those run first.
REPL = [(r"\b" + re.escape(k) + r"\b" if re.match(r"\w", k) and re.search(r"\w$", k) else re.escape(k), v) for k, v in EXAM.get("say", {}).items()] + [
    (r"_", " "), (r"\b(API|SDK|MCP|CI|ID|URL|PDF|TTL|LLM|SQL|CLI|CRM|OIDC|UI|SSE|CSV|XML|ACL|DNS|VPN|VPC|VM|SSH|CPU|EC2|S3|IP|AI|HTTP|HTTPS)(s?)\b", lambda m: " ".join(m[1]) + m[2]),
    (r"`", "")] + ([(r"\.json\b", " dot JSON"), (r"->|→", " then ")] if EXAM.get("lang", "en").startswith("en") else [(r"->|→", ", ")])


def speak(t):
    for a, b in REPL:
        t = re.sub(a, b, t)
    return t


VOICE, RATE = full_name(os.environ.get("KIT_VOICE") or EXAM.get("voice") or "jenny"), "+4%"
TTS = os.path.join(WORK, "voice")


def _dur(f):
    try:
        return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                                    capture_output=True, text=True).stdout.strip())
    except Exception:
        return 0.0


def tts_path(text):
    return f"{TTS}/{hashlib.sha1((VOICE + RATE + text).encode()).hexdigest()[:16]}.wav"


async def _one(text, sem):
    import edge_tts
    out = tts_path(text)
    if os.path.exists(out) and _dur(out) > 0.3:
        return
    mp3 = out[:-4] + ".mp3"
    async with sem:
        for attempt in range(5):
            try:
                await asyncio.wait_for(edge_tts.Communicate(text, VOICE, rate=RATE).save(mp3), 90)
                if _dur(mp3) >= max(0.4, spoken_words(text) / 3.0 * 0.6):
                    break
            except Exception as e:
                print("retry", attempt, type(e).__name__, flush=True); await asyncio.sleep(2 + attempt * 2)
        else:
            raise RuntimeError("tts failed: " + text[:60])
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp3, "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", out], check=True)
    os.remove(mp3)


def synth(texts):
    os.makedirs(TTS, exist_ok=True)
    todo = [t for t in dict.fromkeys(texts) if not (os.path.exists(tts_path(t)) and _dur(tts_path(t)) > 0.3)]
    print(f"voice: {len(texts)} beats, {len(todo)} to render", flush=True)

    async def run():
        sem = asyncio.Semaphore(4)
        for k in range(0, len(todo), 40):
            await asyncio.gather(*(_one(t, sem) for t in todo[k:k + 40]))
            print(f"voice {min(k + 40, len(todo))}/{len(todo)}", flush=True)
    if todo:
        asyncio.run(run())


def silence(sec):
    f = f"{TTS}/sil_{int(sec * 1000)}.wav"
    if not os.path.exists(f):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", str(sec),
                        "-c:a", "pcm_s16le", f], check=True)
    return f


def _clip(job):
    prev, cur, frames, tr, clip = job
    if os.path.exists(clip):
        return clip
    tmp = clip + ".tmp.mp4"; D = frames / FPS
    enc = ["-frames:v", str(frames), "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-tune", "stillimage",
           "-pix_fmt", "yuv420p", "-r", str(FPS), tmp]
    if prev is None:
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", cur, "-vf",
               f"format=yuv420p,loop=-1:1,trim=duration={D + 1}"] + enc
    else:
        name, F = {"fade": ("fade", 0.35), "slide": ("fade", 0.5), "smoothleft": ("smoothleft", 0.6)}[tr]
        F = round(min(F, D * 0.7) * FPS) / FPS or 1 / FPS
        fc = (f"[0]format=yuv420p,loop=-1:1,trim=duration={F},setpts=PTS-STARTPTS[a];"
              f"[1]format=yuv420p,loop=-1:1,trim=duration={D + 1},setpts=PTS-STARTPTS[b];"
              f"[a][b]xfade=transition={name}:duration={F}:offset=0,format=yuv420p[v]")
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", prev, "-framerate", str(FPS),
               "-i", cur, "-filter_complex", fc, "-map", "[v]"] + enc
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(clip + ": " + r.stderr[-400:])
    os.replace(tmp, clip)
    return clip


# ---------------------------------------------------------------- assemble
def _key(a, b, fr, tr):
    h = hashlib.sha1(f"{fr}|{tr}|".encode())
    for p in (a, b): h.update(open(p, "rb").read() if p else b"-")
    return h.hexdigest()[:20]


def assemble(beats, out, work, only=None):
    """beats: [dict(say=str|None, pause=float, png=str, tr=str)] → MP4 with exact sync."""
    os.makedirs(work, exist_ok=True)
    if only:
        beats = beats[only[0]:only[1]]
    synth([b["say"] for b in beats if b.get("say")])
    GAP = 0.28
    wavs, stills, t = [], [], 0.0
    for b in beats:
        d = 0.0
        if b.get("say"):
            f = tts_path(b["say"]); wavs.append(f); d += _dur(f)
            wavs.append(silence(GAP)); d += GAP
        if b.get("pause"):
            wavs.append(silence(b["pause"])); d += b["pause"]
        stills.append((t, b["png"], b["tr"])); t += d
    total = t
    starts = [round(x[0] * FPS) for x in stills] + [round(total * FPS)]
    jobs = []
    for i, (tt, png, tr) in enumerate(stills):
        fr = starts[i + 1] - starts[i]
        if fr < 2:
            continue
        jobs.append((stills[i - 1][1] if i else None, png, fr, tr, f"{work}/clip_{_key(stills[i - 1][1] if i else None, png, fr, tr)}.mp4"))
    done = 0
    with ThreadPoolExecutor(2) as ex:
        clips = []
        for c in ex.map(_clip, jobs):
            clips.append(c); done += 1
            if done % 40 == 0:
                print(f"clips {done}/{len(jobs)}", flush=True)
    with open(f"{work}/v.txt", "w") as f:
        f.writelines(f"file '{os.path.abspath(c)}'\n" for c in clips)
    with open(f"{work}/a.txt", "w") as f:
        f.writelines(f"file '{os.path.abspath(a)}'\n" for a in wavs)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{work}/v.txt", "-c", "copy", f"{work}/video.mp4"], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{work}/a.txt", "-c:a", "aac", "-b:a", "128k", f"{work}/audio.m4a"], check=True)
    tmp = out + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{work}/video.mp4", "-i", f"{work}/audio.m4a", "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "copy", "-movflags", "+faststart", tmp], check=True)
    os.replace(tmp, out)
    print("DONE %s %.1f min" % (out, total / 60), flush=True)
    return total
