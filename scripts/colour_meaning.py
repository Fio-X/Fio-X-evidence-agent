"""The page-good colour judgement (12-03, replacing "single accent colour"): each colour means one thing only, and the one accent colour is
given only to the object the page title names. A program judge over a rendered story page (its html as the page child writes it), with the
plan (the composed page: its title and the opening's subject) as an optional second input.

What is counted. A mark is a painted shape (rect, path, circle, ellipse, polygon, polyline, line) of an svg, a legend swatch
(data-part "legend...") and what sits in <defs>, <clipPath>, <mask>, a pattern or a hidden element aside. Its paint (fill, stroke) is
resolved from the page's custom properties (var(), color-mix(in srgb)) and laid over the paper by its opacity. Paper (white, the page
background) is no colour. A colour is of one of four kinds:
  - accent: chroma CHROMA_MIN or more within HUE_TOL degrees of the page's --accent (its tints and shades: one colour, the accent family);
  - accent2: on a page that declares --accent2 (12-04: its title names two objects, each given its own colour; palette.accent2), chroma
    CHROMA_MIN or more within HUE_TOL degrees of it and not of the accent (its type variant --accent2-text included: one colour);
  - hue: any other chromatic colour (chroma CHROMA_MIN or more);
  - ink: an achromatic colour of lightness INK_MAX or less (near-black: the page headline's contrast);
  - grey: any other achromatic colour.
The object a mark stands for: its data-code (a "key-" code is a key, no object), else the source of its data-flow ("a>b"), else, for a bar
(rect) with neither, the one name label (a tspan data-src "name:...:CODE") whose text line lies on the bar's band of the same svg. A legend
entry is a swatch and the text after it: its meaning is the codes its name labels give, else its words.

The rule (every refusal is a line of `why`; the page passes when there is none):
  (a) each colour means one thing across the whole page: a colour keyed by two legend entries of different meanings is refused; a colour
      keyed to named objects is drawn for those objects only; an unkeyed hue or ink colour is drawn for one object only. A grey that no
      legend keys is the rest (context, one class: any number of objects), and so is a grey keyed by words (a value class, "under 20");
  (b) exactly one accent colour: accent marks stand for exactly one object, which the page title (h1) names (an h1 that names none, a
      question or a label (12-03): the lead paragraph, p.dek, and the plan's dek), and there is at least one
      such mark outside the pictures; an accent mark whose object cannot be read is refused; no other strong colour of the accent's warm
      side (hue within RIVAL_TOL, chroma STRONG or more) stands beside it; a legend that keys the accent to anything else is refused;
  (b2) the second colour (accent2) stands for exactly one object, the second object the title names (after the accent's), and
      a legend that keys it keys that object alone; an accent2 mark whose object cannot be read is refused;
  (c) the key covers every colour: in each chart svg every accent, hue, ink and keyed grey colour its marks use has a legend swatch of
      that colour in the same svg, or every object it is drawn for there has its name printed in that svg (a direct label); a chromatic
      text colour other than the accent that no mark uses is refused (a colour with no key);
  (e) one named object, one colour (12-04): each object the title names is drawn in one colour across every chart of the page (its
      marks of any kind but grey: the accent family, the second colour, the ink or a hue), so the second named object is not the ink in
      one chart and the second colour in another (named_colours gives each object's colours by section);
  (d) the pictures' red is the title's object: an accent-family paint in the opening or a band names its object by a data-code, else
      the plan's opening subject (its lit units, lit_tone "tint", by its rule), else a band's data-drawn "by_CODE"; that object is the
      chart accent's object; any other chromatic paint in a picture is refused (a picture has no key). Nothing in a picture is left out: the
      flag exception (12-03: role="flag" elements and the lead scene's declared flag zones kept their real colours) is gone with the flags
      (user 12-03 22:40: no flag is drawn any more; a country is its name, its landmark and one colour), so a flag's colours in a picture are
      chromatic paint like any other. The picture's other colours are only those the page set declares (--cls-*, --bar, the accent, greys,
      the ink); the judge knows them by exact equality, as ever.
Usage: python3 -I scripts/colour_meaning.py page.html [plan.json] -> JSON {"ok", "why", "accent_object", "colours"}; exit 0 when ok."""
import colorsys
import html.parser
import json
import math
import re
import sys

CHROMA_MIN, HUE_TOL, STRONG = 0.08, 15.0, 0.30       # the page accent rule's lines (test_story_single_focus, one_accent)
RIVAL_TOL = 45.0                                     # a strong colour this close to the accent's hue reads as a second red
INK_MAX = 0.20                                       # an achromatic colour this dark or darker is ink (near-black), not the rest
PAPER_MIN = 0.97                                     # an achromatic colour this light or lighter is paper
SHAPES = {"rect", "path", "circle", "ellipse", "polygon", "polyline", "line"}
TEXTS = {"text", "tspan"}
SKIP_TAGS = {"defs", "clippath", "mask", "pattern", "symbol", "marker", "style", "script", "head", "title"}
VOID = {"meta", "img", "br", "input", "link", "hr", "source", "area", "base", "col", "embed", "param", "track", "wbr"}


class Node:
    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.parent, self.kids, self.text = tag, attrs, parent, [], ""

    def cls(self): return set(self.attrs.get("class", "").split())

    def walk(self):
        yield self
        for k in self.kids: yield from k.walk()


class Tree(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = self.cur = Node("#root", {}, None)
        self.css = []

    def handle_starttag(self, tag, attrs):
        n = Node(tag, {k: v or "" for k, v in attrs}, self.cur); self.cur.kids.append(n)
        if tag not in VOID: self.cur = n

    def handle_startendtag(self, tag, attrs): self.cur.kids.append(Node(tag, {k: v or "" for k, v in attrs}, self.cur))

    def handle_endtag(self, tag):
        n = self.cur
        while n is not None and n.tag != tag: n = n.parent
        if n is not None and n.parent is not None: self.cur = n.parent

    def handle_data(self, data):
        if self.cur.tag == "style": self.css.append(data)
        elif data.strip(): self.cur.text += data


def decls(body):
    return [(k.strip().lower(), v.strip()) for k, v in (p.split(":", 1) for p in body.split(";") if ":" in p)]


def split_args(s):
    out, depth, cur = [], 0, ""
    for ch in s:
        depth += (ch == "(") - (ch == ")")
        if ch == "," and depth == 0: out.append(cur.strip()); cur = ""
        else: cur += ch
    return out + [cur.strip()]


def resolve(e, props, depth=0):
    """(r, g, b) of a colour expression, "skip" for none or transparent, None when it cannot be read (the page rule's resolve, in short)."""
    e = e.strip(); low = e.lower()
    if depth > 20 or not e: return None
    if low in ("none", "transparent", "currentcolor", "inherit") or low.startswith("url("): return "skip"
    m = re.fullmatch(r"#([0-9a-f]{3}|[0-9a-f]{6})", low)
    if m:
        h = m[1] if len(m[1]) == 6 else "".join(c * 2 for c in m[1])
        return tuple(float(int(h[i:i + 2], 16)) for i in (0, 2, 4))
    m = re.fullmatch(r"var\((.*)\)", e, re.S)
    if m:
        a = split_args(m[1])
        return resolve(props[a[0]], props, depth + 1) if a[0] in props else resolve(a[1], props, depth + 1) if len(a) > 1 else None
    m = re.fullmatch(r"rgba?\((.*)\)", low)
    if m:
        n = re.findall(r"[\d.]+", m[1])[:3]
        return tuple(float(x) for x in n) if len(n) == 3 else None
    m = re.fullmatch(r"color-mix\((.*)\)", e, re.S)
    if m:
        a = split_args(m[1])
        if len(a) != 3 or "srgb" not in a[0]: return None
        parts = []
        for x in a[1:]:
            pm = re.search(r"\s([\d.]+)%\s*$", " " + x)
            parts.append((resolve(x[:pm.start() - 1] if pm else x, props, depth + 1), float(pm[1]) / 100 if pm else None))
        (c1, p1), (c2, p2) = parts
        if not isinstance(c1, tuple) or not isinstance(c2, tuple): return c2 if c1 == "skip" else c1 if c2 == "skip" else None
        p1 = 1 - p2 if p1 is None and p2 is not None else 0.5 if p1 is None else p1
        p2 = 1 - p1 if p2 is None else p2
        return tuple((c1[i] * p1 + c2[i] * p2) / (p1 + p2) for i in range(3))
    return {"white": (255.0, 255.0, 255.0), "black": (0.0, 0.0, 0.0)}.get(low)


def simple_match(comp, n):
    """A compound selector (tag, .classes, [attr] and [attr=value]) against one element."""
    tag = re.match(r"^[a-zA-Z][\w-]*", comp)
    if tag and n.tag != tag[0].lower(): return False
    if not set(re.findall(r"\.([\w-]+)", comp)) <= n.cls(): return False
    for a, v in re.findall(r"\[([\w-]+)(?:=\"?([^\]\"]*)\"?)?\]", comp):
        if a not in n.attrs or (v and n.attrs[a] != v): return False
    return True


def matches(sel, n):
    """A selector of descendant compounds only (no pseudo class, no other combinator: such a rule is left out) against an element."""
    if re.search(r"[:>+~*]", sel): return False
    comps = sel.split()
    if not comps or not simple_match(comps[-1], n): return False
    p, rest = n.parent, comps[:-1]
    while rest and p is not None:
        if simple_match(rest[-1], p): rest = rest[:-1]
        p = p.parent
    return not rest


def specificity(sel):
    return (len(re.findall(r"[.\[]", sel)), len(re.findall(r"(?:^|\s)[a-zA-Z]", sel)))


def hue_chroma(c):
    r, g, b = (x / 255 for x in c)
    return colorsys.rgb_to_hsv(r, g, b)[0] * 360, max(r, g, b) - min(r, g, b)


def hue_gap(a, b):
    d = abs(a - b) % 360
    return min(d, 360 - d)


def hexof(c): return "#" + "".join(f"{max(0, min(255, round(x))):02x}" for x in c)


def num(s, default=0.0):
    try: return float(s)
    except (TypeError, ValueError): return default


NAME_SRC = re.compile(r"^name:.*:([^:]+)$")


def names_in(n):
    """The codes of the name labels (tspan/span data-src "name:...:CODE") under n, in order."""
    out = []
    for x in n.walk():
        m = NAME_SRC.match(x.attrs.get("data-src", ""))
        if m: out.append(m[1])
    return out


def text_y(n):
    """The baseline of a name label: its own y, else the nearest ancestor text's."""
    while n is not None:
        if "y" in n.attrs and n.tag in TEXTS: return num(n.attrs["y"], None)
        n = n.parent
    return None


def path_box(d):
    """(x0, y0, x1, y1) of a path's absolute coordinates (every number pair of M L C Q S T and H/V), None when it has none."""
    xs, ys, x, y = [], [], 0.0, 0.0
    for cmd, args in re.findall(r"([MLHVCSQTAZmlhvcsqtaz])([^MLHVCSQTAZmlhvcsqtaz]*)", d):
        a = [float(v) for v in re.findall(r"-?\d*\.?\d+(?:e-?\d+)?", args)]
        rel = cmd.islower(); c = cmd.upper()
        if c == "H":
            for v in a: x = x + v if rel else v; xs.append(x); ys.append(y)
        elif c == "V":
            for v in a: y = y + v if rel else v; xs.append(x); ys.append(y)
        elif c == "A":
            for i in range(0, len(a) - 6, 7):
                x, y = (x + a[i + 5], y + a[i + 6]) if rel else (a[i + 5], a[i + 6]); xs.append(x); ys.append(y)
        elif c != "Z":
            for i in range(0, len(a) - 1, 2):
                px, py = (x + a[i], y + a[i + 1]) if rel else (a[i], a[i + 1]); xs.append(px); ys.append(py)
            if len(a) >= 2: x, y = xs[-1], ys[-1]
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def shape_box(n):
    a = n.attrs
    if n.tag == "rect": return (num(a.get("x")), num(a.get("y")), num(a.get("x")) + num(a.get("width")), num(a.get("y")) + num(a.get("height")))
    if n.tag == "circle":
        r = num(a.get("r")); return (num(a.get("cx")) - r, num(a.get("cy")) - r, num(a.get("cx")) + r, num(a.get("cy")) + r)
    if n.tag == "ellipse":
        rx, ry = num(a.get("rx")), num(a.get("ry")); return (num(a.get("cx")) - rx, num(a.get("cy")) - ry, num(a.get("cx")) + rx, num(a.get("cy")) + ry)
    if n.tag in ("polygon", "polyline"):
        p = [float(v) for v in re.findall(r"-?\d*\.?\d+", a.get("points", ""))]
        xs, ys = p[0::2], p[1::2]
        return (min(xs), min(ys), max(xs), max(ys)) if xs and ys else None
    if n.tag == "line": return (min(num(a.get("x1")), num(a.get("x2"))), min(num(a.get("y1")), num(a.get("y2"))), max(num(a.get("x1")), num(a.get("x2"))), max(num(a.get("y1")), num(a.get("y2"))))
    if n.tag == "path": return path_box(a.get("d", ""))
    return None


def lit_codes(subject):
    """The members an opening subject lights (its rule over its members' values), None when the rule is not one of top/bottom k, ge/le ref."""
    ms = [m for m in subject.get("members") or [] if isinstance(m, dict) and "code" in m and isinstance(m.get("value"), (int, float))]
    r = subject.get("rule") or {}
    op = r.get("op")
    if op in ("top", "bottom"):
        s = sorted(ms, key=lambda m: m["value"], reverse=op == "top")
        return {m["code"] for m in s[:int(r.get("k", 1))]}
    if op == "ge": return {m["code"] for m in ms if m["value"] >= r.get("ref", math.inf)}
    if op == "le": return {m["code"] for m in ms if m["value"] <= r.get("ref", -math.inf)}
    return None


class Mark:
    __slots__ = ("node", "kind", "hex", "place", "svg", "obj", "picture", "strong")

    def __init__(self, **kv):
        for k, v in kv.items(): setattr(self, k, v)


class ColourPage:
    """A rendered page's painted marks, legend entries and name labels, read with the page's own colours."""

    def __init__(self, page_html):
        t = Tree(); t.feed(page_html)
        css = re.sub(r"/\*.*?\*/", "", "\n".join(t.css), flags=re.S)
        rules = [(s.strip(), b) for s, b in re.findall(r"([^{}@]+)\{([^{}]*)\}", css)]
        self.props = {}
        for s, b in rules:
            if ":root" in s: self.props.update({k: v for k, v in decls(b) if k.startswith("--")})
        acc = resolve(self.props.get("--accent", "#c93f2b"), self.props)
        self.acc_hue = hue_chroma(acc)[0]
        acc2 = resolve(self.props["--accent2"], self.props) if "--accent2" in self.props else None
        self.acc2_hue = hue_chroma(acc2)[0] if isinstance(acc2, tuple) and hue_chroma(acc2)[1] >= CHROMA_MIN else None   # the second named object's colour
        bg = resolve(self.props.get("--bg", "#ffffff"), self.props)
        self.paper = bg if isinstance(bg, tuple) else (255.0, 255.0, 255.0)
        # the value classes the page's colour set declares (--cls-1..3, --cls-empty, --bar; palette.root_css): a ramp of one hue whose lightness is
        # the value (porcelain's blues). Each is a class of marks, as a grey is, though it has a hue; only a colour that IS one of these exactly (the
        # declared hex, over the paper at full opacity) is one, any other colour of the accent's hue is still the accent family
        self.ramp = {hexof(r) for k in ("--cls-1", "--cls-2", "--cls-3", "--cls-empty", "--bar") if isinstance(r := resolve(self.props.get(k, "none"), self.props), tuple)
                     and hexof(r) != hexof(acc if isinstance(acc, tuple) else (0, 0, 0))}
        self.colour_rules = [(sel.strip(), i, v) for i, (s, b) in enumerate(rules) for k, v in decls(b) if k == "color" for sel in s.split(",")]
        self.root = t.root
        self.marks, self.legend, self.texts, self.pictures = [], [], [], {}
        self.svg_names = {}
        h1 = next((n for n in self.root.walk() if n.tag == "h1"), None)
        self.title_names = names_in(h1) if h1 is not None else []
        if not self.title_names:      # (12-03) an h1 that is a question or a label names none: the thesis, and the accent's object, is the lead paragraph's
            dek = next((n for n in self.root.walk() if n.tag == "p" and "dek" in n.cls()), None)
            self.title_names = names_in(dek) if dek is not None else []
        self._read()

    def colour(self, expr, alpha):
        """(kind, hex) of a paint laid over the paper at alpha, None for none or paper."""
        c = resolve(expr, self.props)
        if not isinstance(c, tuple) or alpha <= 0.01: return None
        c = tuple(c[i] * alpha + self.paper[i] * (1 - alpha) for i in range(3))
        h, ch = hue_chroma(c)
        light = max(c) / 255
        if ch >= CHROMA_MIN and hexof(c) in self.ramp: kind = "grey"
        elif ch >= CHROMA_MIN:
            kind = "accent" if hue_gap(h, self.acc_hue) <= HUE_TOL else "accent2" if self.acc2_hue is not None and hue_gap(h, self.acc2_hue) <= HUE_TOL else "hue"
        elif light >= PAPER_MIN: return None
        else: kind = "ink" if light <= INK_MAX else "grey"
        return kind, hexof(c), ch

    def text_colour(self, n):
        best = None
        for sel, i, v in self.colour_rules:
            if matches(sel, n):
                key = (specificity(sel), i)
                if best is None or key > best[0]: best = (key, v)
        if best: return best[1]
        return self.text_colour(n.parent) if n.parent is not None and n.parent.tag != "#root" else None

    def _read(self):
        def rec(n, place, svg, picture, alpha, in_key):
            if n.tag in SKIP_TAGS or "hidden" in n.attrs: return
            a = n.attrs; cls = n.cls()
            if n.tag == "section" and "sec" in cls: place = a.get("data-id") or place
            elif "opening" in cls: place, picture = "opening", "opening"
            elif "band" in cls and a.get("data-band"): place = picture = a["data-band"]
            elif n.tag == "header" and "hh" in cls: place = "head"
            if n.tag == "svg":
                svg = n; self.svg_names[id(n)] = []
                if picture and picture not in self.pictures:
                    vb = [num(v) for v in a.get("viewBox", "").split()]
                    w, h = num(a.get("width"), vb[2] if len(vb) == 4 else 0), num(a.get("height"), vb[3] if len(vb) == 4 else 0)
                    self.pictures[picture] = {"area": w * h, "drawn": a.get("data-drawn") or (n.parent.attrs.get("data-drawn") if n.parent else "")}
            style = dict(decls(a.get("style", "")))
            alpha *= num(a.get("opacity", style.get("opacity", 1)), 1.0)
            if svg is not None and NAME_SRC.match(a.get("data-src", "")):
                self.svg_names[id(svg)].append((NAME_SRC.match(a["data-src"])[1], text_y(n)))
            legend = in_key or a.get("data-part", "").startswith("legend")
            if n.tag in SHAPES and svg is not None:
                filled = False
                for k in ("fill", "stroke"):
                    v = style.get(k, a.get(k))
                    sw = num(a.get("stroke-width", style.get("stroke-width", 1)), 1)
                    if v is None or (k == "stroke" and sw <= 0): continue
                    op = num(a.get(f"{k}-opacity", style.get(f"{k}-opacity", 1)), 1.0)
                    got = self.colour(v, alpha * op)
                    if not got: continue
                    kind, hx, ch = got
                    if legend and a.get("data-part", "").startswith("legend"): self.legend.append((svg, n, kind, hx)); continue
                    if legend: continue
                    if k == "fill": filled = True
                    # structure, not a mark of an object: an achromatic rule, axis, tick or bracket that stands for no object (an uncoded
                    # line, an uncoded stroke-only path), and the thin achromatic outline (1 px or less) of a filled mark
                    if kind in ("grey", "ink") and not picture:
                        coded = bool(a.get("data-code") or a.get("data-flow"))
                        if k == "stroke" and filled and sw <= 1: continue
                        if not coded and (n.tag == "line" or (k == "stroke" and not filled and n.tag in ("path", "polyline"))): continue
                    self.marks.append(Mark(node=n, kind=kind, hex=hx, place=place, svg=svg, obj=None, picture=picture, strong=ch >= STRONG))
            elif n.tag in TEXTS and n.text.strip() and not picture:
                v = style.get("fill", a.get("fill"))
                got = self.colour(v, alpha) if v else None
                if got: self.texts.append((n, got[0], got[1], place))
            elif n.text.strip() and svg is None and place is not None and not picture:
                v = self.text_colour(n)
                got = self.colour(v, alpha) if v else None
                if got: self.texts.append((n, got[0], got[1], place))
            for c in n.kids: rec(c, place, svg, picture, alpha, legend)
        rec(self.root, None, None, None, 1.0, False)
        for m in self.marks: m.obj = self.object_of(m)

    def object_of(self, m):
        a = m.node.attrs
        code = a.get("data-code")
        if code: return None if code.startswith("key-") else code
        if a.get("data-flow"): return a["data-flow"].split(">")[0]
        # a call-out's leader line and its end ring are marks of the member they lead to (data-role="leader" since the mark contract, 36fe5898,
        # which took their data-code away); the member is named by data-leader / data-leader-end
        if a.get("data-role") == "leader": return a.get("data-leader") or a.get("data-leader-end") or None
        if m.node.tag == "rect" and not m.picture:
            y0, y1 = num(a.get("y")), num(a.get("y")) + num(a.get("height"))
            on = {c for c, y in self.svg_names.get(id(m.svg), []) if y is not None and y0 - 1 <= y <= y1 + 1}
            if len(on) == 1: return on.pop()
        return None

    def legend_entries(self):
        """[(svg, kind, hex, meaning)]: a swatch and the text after it (its name labels' codes, else its words; "" for none)."""
        out = []
        for svg, sw, kind, hx in self.legend:
            sib = sw.parent.kids; i = sib.index(sw)
            nxt = next((x for x in sib[i + 1:] if x.tag in TEXTS or x.tag in SHAPES), None)
            if nxt is not None and nxt.tag in TEXTS:
                codes = names_in(nxt)
                words = "".join(x.text for x in nxt.walk()).strip()
                out.append((svg, kind, hx, frozenset(codes) if codes else words))
            else: out.append((svg, kind, hx, ""))
        return out


def path_box(d):      # (this later definition is the one in force, as before 12-03 22:40: kept so that the judge reads every box as it did)
    v = [float(x) for x in re.findall(r"-?\d+\.?\d*(?:e-?\d+)?", d)]
    xs, ys = v[0::2], v[1::2]
    return (min(xs), min(ys), max(xs), max(ys)) if xs and ys and len(xs) == len(ys) else None


def judge(page_html, plan=None):
    """{"ok", "why": [refusals], "accent_object", "colours": {hex: {"kind", "objects", "keys"}}} of a rendered page (see the module doc)."""
    pg = ColourPage(page_html)
    why = []
    title = list(pg.title_names)
    if plan and isinstance(plan.get("title"), str):
        named = re.findall(r"\{name\.([A-Za-z0-9_]+)\}", plan["title"])
        if not named and plan.get("dek") is not None:      # a label or question h1: the lead's names
            dek = plan["dek"] if isinstance(plan["dek"], str) else json.dumps(plan["dek"], ensure_ascii=False)
            named = re.findall(r"\{name\.([A-Za-z0-9_]+)\}", dek)
        title = list(dict.fromkeys(title + named))
    chart = [m for m in pg.marks if not m.picture]
    pics = [m for m in pg.marks if m.picture]
    entries = pg.legend_entries()
    keys = {}
    for svg, kind, hx, meaning in entries:
        if kind in ("accent", "accent2"): hx = kind
        keys.setdefault(hx, set()).add(meaning)
    colours = {}
    for m in chart:
        k = m.kind if m.kind in ("accent", "accent2") else m.hex
        c = colours.setdefault(k, {"kind": m.kind, "objects": set(), "unread": 0, "svgs": {}})
        if m.obj is None: c["unread"] += 1
        else: c["objects"].add(m.obj)
        c["svgs"].setdefault(id(m.svg), (m.svg, set()))[1].add(m.obj)
    # (a) one meaning a colour
    for k, ms in keys.items():
        named = {x for x in ms if isinstance(x, frozenset)}
        if len(ms - {""}) > 1:
            why.append(f"(a) {k}: the legends key it as {sorted(str(sorted(x)) if isinstance(x, frozenset) else x for x in ms - {''})}: two meanings")
        if k in colours and named:
            allowed = set().union(*named)
            extra = colours[k]["objects"] - allowed
            if extra: why.append(f"(a) {k}: keyed as {sorted(allowed)} but drawn for {sorted(extra)} too")
    for k, c in colours.items():
        if k in ("accent", "accent2") or k in keys: continue
        if c["kind"] in ("hue", "ink") and len(c["objects"]) > 1:
            why.append(f"(a) {k} ({c['kind']}): drawn for {sorted(c['objects'])}, more than one object, and no legend keys it")
        if c["kind"] == "hue" and c["unread"]:
            why.append(f"(a) {k} (hue): {c['unread']} mark(s) of it stand for no object a reader can tell")
    # (b) the one accent: the object the title names
    acc = colours.get("accent")
    acc_obj = None
    if acc is None or not acc["objects"]:
        why.append("(b) no chart mark stands for an object in the accent: the page has no focus")
    else:
        if len(acc["objects"]) > 1: why.append(f"(b) the accent stands for {sorted(acc['objects'])}: more than one object")
        not_named = acc["objects"] - set(title)
        if not_named: why.append(f"(b) the accent stands for {sorted(not_named)}, which the title does not name (it names {title})")
        if acc["unread"]: why.append(f"(b) {acc['unread']} accent mark(s) stand for no object a reader can tell")
        if len(acc["objects"]) == 1: acc_obj = next(iter(acc["objects"]))
    for meaning in keys.get("accent", set()) - {""}:
        if not (isinstance(meaning, frozenset) and acc_obj is not None and meaning == {acc_obj}):
            why.append(f"(b) a legend keys the accent as {sorted(meaning) if isinstance(meaning, frozenset) else meaning!r}, not the title's object alone")
    # (b2) the second colour: the title's second named object alone
    acc2 = colours.get("accent2")
    second = next((c for c in title if c != acc_obj), None) if acc_obj is not None else (title[1] if len(title) > 1 else None)
    if acc2 is not None:
        if len(acc2["objects"]) > 1: why.append(f"(b2) the second colour stands for {sorted(acc2['objects'])}: more than one object")
        if second is None or acc2["objects"] - {second}: why.append(f"(b2) the second colour stands for {sorted(acc2['objects'] - ({second} if second else set()))}, not the title's second named object ({second!r})")
        if acc2["unread"]: why.append(f"(b2) {acc2['unread']} second-colour mark(s) stand for no object a reader can tell")
    for meaning in keys.get("accent2", set()) - {""}:
        if not (isinstance(meaning, frozenset) and second is not None and meaning == {second}):
            why.append(f"(b2) a legend keys the second colour as {sorted(meaning) if isinstance(meaning, frozenset) else meaning!r}, not the title's second object alone")
    rivals = sorted({m.hex for m in pg.marks if m.kind == "hue" and m.strong and hue_gap(hue_chroma(resolve(m.hex, {}))[0], pg.acc_hue) <= RIVAL_TOL})
    if rivals: why.append(f"(b) a second strong red beside the accent: {rivals}")
    # (c) the key covers every colour a chart uses
    for k, c in colours.items():
        if c["kind"] == "grey" and k not in keys: continue
        for svg, objs in c["svgs"].values():
            swatch = any(e[0] is svg and (e[1] == k if k in ("accent", "accent2") else e[2] == k) for e in entries)
            named = {code for code, _ in pg.svg_names.get(id(svg), [])}
            if swatch: continue
            if None in objs or not objs <= named:
                layer = next((p.attrs.get("data-layer") for p in _up(svg) if p.attrs.get("data-layer")), None) or "svg"
                why.append(f"(c) {k} ({c['kind']}) in {layer}: no legend swatch and no printed name for {sorted(str(o) for o in objs - named) or ['an unnamed mark']}")
    mark_hex = {m.hex for m in pg.marks}
    for n, kind, hx, place in pg.texts:
        if kind == "hue" and hx not in mark_hex:
            why.append(f"(c) text in {hx} ({place}): a colour no mark uses and no key explains")
        if kind == "accent2" and "accent2" not in colours:
            why.append(f"(c) text in {hx} ({place}): the second colour, which no mark uses")
    # (e) one named object, one colour across the page's charts
    for obj, by in named_colours(pg, title).items():
        cols = sorted({k for ks in by.values() for k in ks})
        if len(cols) > 1:
            why.append(f"(e) {obj}: drawn in {cols} across the page's charts ({', '.join(f'{s}: {sorted(ks)}' for s, ks in sorted(by.items(), key=str))}): one object, one colour")
    # (d) the pictures' red is the title's object
    sub = None
    if plan:
        lead = next((s for s in plan.get("sections") or [] if s.get("picture")), None)
        sub = lead and lead["picture"].get("subject")
    for pic in sorted({m.picture for m in pics}):
        ms = [m for m in pics if m.picture == pic]
        others = sorted({m.hex for m in ms if m.kind in ("hue", "accent2")})
        if others: why.append(f"(d) {pic}: chromatic paint {others} beside the accent; a picture has no key for it")
        reds = [m for m in ms if m.kind == "accent"]
        if not reds: continue
        objs = {m.node.attrs["data-code"] for m in reds if m.node.attrs.get("data-code")}
        if not all(m.node.attrs.get("data-code") for m in reds):
            told = None
            if pic == "opening" and sub is not None and sub.get("look") == "scene": told = set(sub.get("lit") or [])
            elif pic == "opening" and sub is not None and sub.get("lit_tone") == "tint": told = lit_codes(sub)
            elif pic != "opening":
                bm = re.search(r"\.by_([A-Za-z0-9_]+)\.", pg.pictures.get(pic, {}).get("drawn") or "")
                told = {bm[1]} if bm else None
            if not told:
                why.append(f"(d) {pic}: its red names no object a reader or the plan can tell"); continue
            objs |= told
        if acc_obj is None or objs != {acc_obj}:
            why.append(f"(d) {pic}: its red names {sorted(objs)}, the charts' red names {acc_obj!r}")
    out_cols = {k: {"kind": c["kind"], "objects": sorted(c["objects"]), "keys": sorted(str(sorted(x)) if isinstance(x, frozenset) else x for x in keys.get(k, set()))}
                for k, c in colours.items()}
    return {"ok": not why, "why": why, "accent_object": acc_obj, "title_names": title, "colours": out_cols}


def named_colours(pg, names):
    """{object: {section: {colour}}} of the chart marks (no picture, no grey) standing for each of `names`: a colour is "accent" (the
    accent family, its tints included), "accent2" (the second colour and its type variant) or a hex (the ink, a hue)."""
    out = {}
    for m in pg.marks:
        if m.picture or m.kind == "grey" or m.obj not in names: continue
        out.setdefault(m.obj, {}).setdefault(m.place, set()).add(m.kind if m.kind in ("accent", "accent2") else m.hex)
    return out


def _up(n):
    while n is not None:
        yield n; n = n.parent


if __name__ == "__main__":
    if len(sys.argv) < 2: raise SystemExit("usage: colour_meaning.py page.html [plan.json]")
    page = open(sys.argv[1], encoding="utf-8").read()
    plan = json.load(open(sys.argv[2], encoding="utf-8")) if len(sys.argv) > 2 else None
    r = judge(page, plan)
    print(json.dumps(r, ensure_ascii=False, indent=1)); sys.exit(0 if r["ok"] else 1)
