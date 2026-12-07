"""The scene drawing's last step: any SVG markup the scene drawing builds (rect, polygon, circle, ellipse, line, arcs, clip paths, dashes, rgb() colours,
CSS variables, rotations) is rewritten into the only markup a hero may hold (src/next_leaf.rs hero_faults): g (opacity, mask), path (d of M L C Z, fill,
stroke, stroke-width, stroke-linejoin round, opacity), defs and mask. Every transform is applied to the coordinates, a clip path becomes a mask, a dash
is cut into sub-paths, fill and stroke opacity are split into two paths when they differ, an even-odd fill is made by the winding of its sub-paths, and
every colour is written as #rrggbb. Anything it cannot say in that markup (text, image, an unknown element or style property) raises ValueError: the
picture is not sent. Standard library only. flatten(svg_markup, w, h) -> the inner markup (no outer svg)."""
import math
import re
import xml.etree.ElementTree as ET

NS = "{http://www.w3.org/2000/svg}"
NAMED = {"white": "#ffffff", "black": "#000000"}
PRESENTATION = ("fill", "stroke", "stroke-width", "fill-opacity", "stroke-opacity", "stroke-linejoin", "stroke-linecap", "stroke-dasharray", "fill-rule")
SKIP_PROPS = ("stroke-linecap",)      # round caps are not in the hero's markup: butt ends (a hairline of difference)


def num(v): return float(v)


def f1(v):
    s = f"{v:.1f}"
    return "0" if s in ("-0.0", "0.0") else (s[:-2] if s.endswith(".0") else s)


# ------------------------------------------------------------------ colours
def colour(c):
    c = c.strip().lower()
    if c == "none": return "none"
    if c in NAMED: return NAMED[c]
    if re.fullmatch(r"#[0-9a-f]{6}", c): return c
    if re.fullmatch(r"#[0-9a-f]{3}", c): return "#" + "".join(ch * 2 for ch in c[1:])
    m = re.fullmatch(r"rgb\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)", c)
    if m: return "#%02x%02x%02x" % tuple(min(255, int(g)) for g in m.groups())
    raise ValueError(f"scene_gate: colour {c!r} is none of #rrggbb, #rgb, rgb(), white, black, none")


# ------------------------------------------------------------------ matrices
def mul(m, n):
    a, b, c, d, e, f = m; A, B, C, D, E, F = n
    return (a * A + c * B, b * A + d * B, a * C + c * D, b * C + d * D, a * E + c * F + e, b * E + d * F + f)


def parse_transform(t):
    m = (1, 0, 0, 1, 0, 0)
    for name, args in re.findall(r"([a-zA-Z]+)\s*\(([^)]*)\)", t or ""):
        v = [num(x) for x in re.split(r"[\s,]+", args.strip()) if x]
        if name == "translate": n = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif name == "scale": n = (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0)
        elif name == "rotate":
            r = math.radians(v[0]); co, si = math.cos(r), math.sin(r); n = (co, si, -si, co, 0, 0)
            if len(v) == 3: n = mul(mul((1, 0, 0, 1, v[1], v[2]), n), (1, 0, 0, 1, -v[1], -v[2]))
        elif name == "matrix": n = tuple(v)
        else: raise ValueError(f"scene_gate: transform {name}")
        m = mul(m, n)
    return m


def apply(m, x, y): return (m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5])


# ------------------------------------------------------------------ geometry: list of subpaths, each [("M",x,y),("L",x,y),("C",x1,y1,x2,y2,x,y),("Z",)]
def arc_to_curves(x1, y1, rx, ry, phi, fa, fs, x2, y2):
    if rx == 0 or ry == 0 or (x1 == x2 and y1 == y2): return [("L", x2, y2)]
    rx, ry = abs(rx), abs(ry); ph = math.radians(phi); co, si = math.cos(ph), math.sin(ph)
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2; x1p, y1p = co * dx + si * dy, -si * dx + co * dy
    lam = x1p ** 2 / rx ** 2 + y1p ** 2 / ry ** 2
    if lam > 1: s = math.sqrt(lam); rx, ry = rx * s, ry * s
    num_ = rx ** 2 * ry ** 2 - rx ** 2 * y1p ** 2 - ry ** 2 * x1p ** 2; den = rx ** 2 * y1p ** 2 + ry ** 2 * x1p ** 2
    k = math.sqrt(max(0.0, num_ / den)) * (-1 if fa == fs else 1)
    cxp, cyp = k * rx * y1p / ry, -k * ry * x1p / rx
    cx, cy = co * cxp - si * cyp + (x1 + x2) / 2, si * cxp + co * cyp + (y1 + y2) / 2
    ang = lambda ux, uy, vx, vy: math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)
    t1 = ang(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry); dt = ang((x1p - cxp) / rx, (y1p - cyp) / ry, (-x1p - cxp) / rx, (-y1p - cyp) / ry)
    if not fs and dt > 0: dt -= 2 * math.pi
    if fs and dt < 0: dt += 2 * math.pi
    n = max(1, int(math.ceil(abs(dt) / (math.pi / 2) - 1e-9))); d = dt / n; out = []
    kk = 4 / 3 * math.tan(d / 4)
    for i in range(n):
        a0, a1 = t1 + i * d, t1 + (i + 1) * d
        p = lambda a: (cx + rx * math.cos(a) * co - ry * math.sin(a) * si, cy + rx * math.cos(a) * si + ry * math.sin(a) * co)
        dv = lambda a: (-rx * math.sin(a) * co - ry * math.cos(a) * si, -rx * math.sin(a) * si + ry * math.cos(a) * co)
        P0, P1 = p(a0), p(a1); D0, D1 = dv(a0), dv(a1)
        out.append(("C", P0[0] + kk * D0[0], P0[1] + kk * D0[1], P1[0] - kk * D1[0], P1[1] - kk * D1[1], P1[0], P1[1]))
    return out


def parse_path(d):
    toks = re.findall(r"[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", d)
    subs, cur, i = [], None, 0; x = y = sx = sy = 0.0; cmd = None; lastc = lastq = None
    def nums(n):
        nonlocal i
        if i + n > len(toks) or any(re.fullmatch(r"[A-Za-z]", t) for t in toks[i:i + n]): raise ValueError("scene_gate: path data")
        v = [float(t) for t in toks[i:i + n]]; i += n; return v
    while i < len(toks):
        if re.fullmatch(r"[A-Za-z]", toks[i]): cmd = toks[i]; i += 1
        elif cmd is None: raise ValueError("scene_gate: path data")
        up = cmd.upper(); rel = cmd.islower()
        if up == "Z":
            if cur is not None: cur.append(("Z",)); x, y = sx, sy
            lastc = lastq = None; continue
        if up == "M":
            a, b = nums(2); x, y = (x + a, y + b) if rel else (a, b); sx, sy = x, y; cur = [("M", x, y)]; subs.append(cur); cmd = "l" if rel else "L"; lastc = lastq = None; continue
        if cur is None: raise ValueError("scene_gate: path data")
        if up == "L": a, b = nums(2); x, y = (x + a, y + b) if rel else (a, b); cur.append(("L", x, y)); lastc = lastq = None
        elif up == "H": a, = nums(1); x = x + a if rel else a; cur.append(("L", x, y)); lastc = lastq = None
        elif up == "V": a, = nums(1); y = y + a if rel else a; cur.append(("L", x, y)); lastc = lastq = None
        elif up == "C":
            v = nums(6); v = [v[0] + x, v[1] + y, v[2] + x, v[3] + y, v[4] + x, v[5] + y] if rel else v
            cur.append(("C", *v)); lastc = (v[2], v[3]); lastq = None; x, y = v[4], v[5]
        elif up == "S":
            v = nums(4); v = [v[0] + x, v[1] + y, v[2] + x, v[3] + y] if rel else v
            c1 = (2 * x - lastc[0], 2 * y - lastc[1]) if lastc else (x, y)
            cur.append(("C", c1[0], c1[1], v[0], v[1], v[2], v[3])); lastc = (v[0], v[1]); lastq = None; x, y = v[2], v[3]
        elif up in ("Q", "T"):
            if up == "Q":
                v = nums(4); v = [v[0] + x, v[1] + y, v[2] + x, v[3] + y] if rel else v; q = (v[0], v[1]); ex, ey = v[2], v[3]
            else:
                v = nums(2); ex, ey = (v[0] + x, v[1] + y) if rel else (v[0], v[1]); q = (2 * x - lastq[0], 2 * y - lastq[1]) if lastq else (x, y)
            cur.append(("C", x + 2 / 3 * (q[0] - x), y + 2 / 3 * (q[1] - y), ex + 2 / 3 * (q[0] - ex), ey + 2 / 3 * (q[1] - ey), ex, ey)); lastq = q; lastc = None; x, y = ex, ey
        elif up == "A":
            rx, ry, ph, fa, fs, ex, ey = nums(7)
            if rel: ex, ey = x + ex, y + ey
            cur.extend(arc_to_curves(x, y, rx, ry, ph, int(fa), int(fs), ex, ey)); x, y = ex, ey; lastc = lastq = None
        else: raise ValueError(f"scene_gate: path command {cmd}")
    return subs


def ellipse_path(cx, cy, rx, ry):
    k = 0.5522847498
    return [[("M", cx + rx, cy), ("C", cx + rx, cy + k * ry, cx + k * rx, cy + ry, cx, cy + ry), ("C", cx - k * rx, cy + ry, cx - rx, cy + k * ry, cx - rx, cy),
             ("C", cx - rx, cy - k * ry, cx - k * rx, cy - ry, cx, cy - ry), ("C", cx + k * rx, cy - ry, cx + rx, cy - k * ry, cx + rx, cy), ("Z",)]]


def shape_geometry(tag, a):
    g = lambda k, dflt=0.0: num(a.get(k, dflt))
    if tag == "rect":
        x, y, w, h = g("x"), g("y"), g("width"), g("height"); rx = g("rx", 0) if "rx" in a else (g("ry") if "ry" in a else 0.0); ry = g("ry") if "ry" in a else rx
        if rx <= 0 and ry <= 0: return [[("M", x, y), ("L", x + w, y), ("L", x + w, y + h), ("L", x, y + h), ("Z",)]]
        rx, ry = min(rx, w / 2), min(ry, h / 2); k = 0.5522847498
        return [[("M", x + rx, y), ("L", x + w - rx, y), ("C", x + w - rx + k * rx, y, x + w, y + ry - k * ry, x + w, y + ry), ("L", x + w, y + h - ry),
                 ("C", x + w, y + h - ry + k * ry, x + w - rx + k * rx, y + h, x + w - rx, y + h), ("L", x + rx, y + h),
                 ("C", x + rx - k * rx, y + h, x, y + h - ry + k * ry, x, y + h - ry), ("L", x, y + ry), ("C", x, y + ry - k * ry, x + rx - k * rx, y, x + rx, y), ("Z",)]]
    if tag in ("polygon", "polyline"):
        v = [num(t) for t in re.split(r"[\s,]+", a["points"].strip()) if t]; pts = list(zip(v[0::2], v[1::2]))
        return [[("M", *pts[0])] + [("L", *p) for p in pts[1:]] + ([("Z",)] if tag == "polygon" else [])]
    if tag == "circle": return ellipse_path(g("cx"), g("cy"), g("r"), g("r"))
    if tag == "ellipse": return ellipse_path(g("cx"), g("cy"), g("rx"), g("ry"))
    if tag == "line": return [[("M", g("x1"), g("y1")), ("L", g("x2"), g("y2"))]]
    if tag == "path": return parse_path(a["d"])
    raise ValueError(f"scene_gate: shape {tag}")


def transform_geometry(subs, m):
    out = []
    for s in subs:
        o = []
        for seg in s:
            if seg[0] == "Z": o.append(seg); continue
            pts = [apply(m, seg[i], seg[i + 1]) for i in range(1, len(seg), 2)]
            o.append((seg[0], *[c for p in pts for c in p]))
        out.append(o)
    return out


def flatten_sub(sub, steps=14):
    """a sub-path as a polyline [(x,y)...] and whether it is closed (curves sampled)."""
    pts, closed = [], False
    for seg in sub:
        if seg[0] == "M": pts.append((seg[1], seg[2]))
        elif seg[0] == "L": pts.append((seg[1], seg[2]))
        elif seg[0] == "C":
            x0, y0 = pts[-1]
            for t in (i / steps for i in range(1, steps + 1)):
                u = 1 - t; pts.append((u ** 3 * x0 + 3 * u * u * t * seg[1] + 3 * u * t * t * seg[3] + t ** 3 * seg[5], u ** 3 * y0 + 3 * u * u * t * seg[2] + 3 * u * t * t * seg[4] + t ** 3 * seg[6]))
        else: closed = True
    if closed and pts and pts[0] != pts[-1]: pts.append(pts[0])
    return pts, closed


def dash(subs, pattern):
    pat = [max(float(p), 1e-6) for p in pattern] or [1.0]
    if len(pat) % 2: pat = pat * 2
    out = []
    for s in subs:
        pts, _ = flatten_sub(s); i, on, left, cur = 0, True, pat[0], None
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            seglen = math.hypot(x1 - x0, y1 - y0); pos = 0.0
            while seglen - pos > 1e-9:
                step = min(left, seglen - pos); t0, t1 = pos / seglen, (pos + step) / seglen
                p0 = (x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0); p1 = (x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1)
                if on:
                    if cur is None: cur = [("M", *p0)]; out.append(cur)
                    cur.append(("L", *p1))
                pos += step; left -= step
                if left <= 1e-9: i += 1; on = not on; left = pat[i % len(pat)]; cur = None
    return out


def signed_area(pts): return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1])) / 2


def inside(pt, poly):
    x, y = pt; c = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0: c = not c
    return c


def reverse_sub(sub):
    pts = [(s[1], s[2]) if s[0] in "ML" else (s[5], s[6]) for s in sub if s[0] != "Z"]; segs = [s for s in sub if s[0] != "Z"]
    out = [("M", *pts[-1])]
    for k in range(len(segs) - 1, 0, -1):
        s = segs[k]; prev = pts[k - 1]
        out.append(("L", *prev) if s[0] == "L" else ("C", s[3], s[4], s[1], s[2], *prev))
    return out + ([("Z",)] if any(s[0] == "Z" for s in sub) else [])


def evenodd(subs):
    """the same fill by the nonzero rule: a sub-path inside an odd number of others winds the other way."""
    polys = [flatten_sub(s)[0][:-1] if flatten_sub(s)[1] else flatten_sub(s)[0] for s in subs]; out = []
    for k, s in enumerate(subs):
        if len(polys[k]) < 3: out.append(s); continue
        depth = sum(1 for j, p in enumerate(polys) if j != k and len(p) >= 3 and inside(polys[k][0], p))
        want_pos = depth % 2 == 0; is_pos = signed_area(polys[k]) > 0
        out.append(s if want_pos == is_pos else reverse_sub(s))
    return out


def d_of(subs):
    parts = []
    for s in subs:
        for seg in s:
            if seg[0] == "Z": parts.append("Z")
            else: parts.append(seg[0] + " ".join(f1(v) for v in seg[1:]))
    return " ".join(parts)


# ------------------------------------------------------------------ the walk
def style_props(st):
    out = {}
    for item in (st or "").split(";"):
        if ":" in item:
            k, v = item.split(":", 1); out[k.strip()] = v.strip()
    return out


def saturate(h, s):
    if h == "none" or abs(s - 1) < 1e-9: return h
    r, g, b = (int(h[i:i + 2], 16) for i in (1, 3, 5))
    o = ((0.213 + 0.787 * s) * r + (0.715 - 0.715 * s) * g + (0.072 - 0.072 * s) * b, (0.213 - 0.213 * s) * r + (0.715 + 0.285 * s) * g + (0.072 - 0.072 * s) * b,
         (0.213 - 0.213 * s) * r + (0.715 - 0.715 * s) * g + (0.072 + 0.928 * s) * b)
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(c))) for c in o)


def raw_of(v, vars_):
    m = re.fullmatch(r"var\(\s*(--[\w-]+)\s*(?:,\s*([^)]+))?\)", v.strip())
    if m:
        v = vars_.get(m.group(1)) or m.group(2)
        if v is None: raise ValueError(f"scene_gate: variable {m.group(1)} has no value")
    return v


def paint_of(v, vars_, sat=1.0):
    return saturate(colour(raw_of(v, vars_)), sat)


class Flat:
    def __init__(self, w, h, snap=None): self.w, self.h = w, h; self.out = []; self.clips = {}; self.n = 0; self.snap = snap

    def mask_for(self, cid, m):
        if cid not in self.clips: raise ValueError(f"scene_gate: clip path {cid} is not defined")
        self.n += 1; mid = f"m{self.n}"; ps = ""
        for tag, a in self.clips[cid]:
            subs = transform_geometry(shape_geometry(tag, a), m); ps += f'<path d="{d_of(subs)}" fill="#ffffff"/>'
        return mid, f'<defs><mask id="{mid}" maskUnits="userSpaceOnUse" x="0" y="0" width="{self.w}" height="{self.h}">{ps}</mask></defs>'

    def walk(self, el, ctx):
        tag = el.tag.replace(NS, ""); a = dict(el.attrib); m, vars_, inh = ctx["m"], dict(ctx["vars"]), dict(ctx["inh"])
        sp = style_props(a.get("style"))
        for k, v in sp.items():
            if k.startswith("--"): vars_[k] = v
            elif k == "filter":      # saturate(s) only: the colours below are saturated here (the hero has no filter)
                mm = re.fullmatch(r"saturate\(\s*([\d.]+)\s*\)", v)
                if not mm: raise ValueError(f"scene_gate: filter {v}")
                inh["_sat"] = float(mm.group(1))
            elif k in PRESENTATION: a[k] = v
            else: raise ValueError(f"scene_gate: style property {k}")
        for k in PRESENTATION:
            if k in a and tag in ("g", "svg"): inh[k] = a[k]
        if tag in ("svg", "g"):
            m2 = mul(m, parse_transform(a.get("transform"))) if tag == "g" else m
            op = a.get("opacity"); ctx2 = {"m": m2, "vars": vars_, "inh": inh, "alpha": ctx.get("alpha", 1.0) * (num(op) if op is not None else 1.0)}
            clip = re.fullmatch(r"url\(#([^)]+)\)", a.get("clip-path", "")); pre = post = ""
            if clip: mid, defs = self.mask_for(clip.group(1), m2); pre += defs
            if op is not None or clip:
                attrs = (f' opacity="{op}"' if op is not None else "") + (f' mask="url(#{mid})"' if clip else "")
                self.out.append(pre + f"<g{attrs}>")
            for ch in el: self.walk(ch, ctx2)
            if op is not None or clip: self.out.append("</g>")
            return
        if tag == "clipPath":
            self.clips[a["id"]] = [(c.tag.replace(NS, ""), dict(c.attrib)) for c in el]; return
        if tag in ("text", "image", "foreignObject", "script", "use", "style"): raise ValueError(f"scene_gate: <{tag}> is no element of a hero")
        m2 = mul(m, parse_transform(a.get("transform"))); subs = transform_geometry(shape_geometry(tag, a), m2)
        get = lambda k, d=None: a[k] if k in a else inh.get(k, d)
        sat = inh.get("_sat", 1.0); fill = paint_of(get("fill", "#000000"), vars_, sat); stroke = paint_of(get("stroke", "none"), vars_, sat)
        rf, rs = raw_of(get("fill", "#000000"), vars_), raw_of(get("stroke", "none"), vars_); alpha = ctx.get("alpha", 1.0)
        sw = num(get("stroke-width", 1)) * math.sqrt(abs(m2[0] * m2[3] - m2[1] * m2[2]))
        fo, so, op = num(get("fill-opacity", 1)), num(get("stroke-opacity", 1)), num(a.get("opacity", 1))
        join = get("stroke-linejoin", "miter"); rule = get("fill-rule", "nonzero")
        if tag == "line": fill = "none"
        if "stroke-dasharray" in a or "stroke-dasharray" in inh:
            da = get("stroke-dasharray")
            if da and da != "none" and stroke != "none":
                k = math.sqrt(abs(m2[0] * m2[3] - m2[1] * m2[2])); dsubs = dash(subs, [num(x) * k for x in re.split(r"[\s,]+", da.strip()) if x])
            else: dsubs = subs
        else: dsubs = subs
        clip = re.fullmatch(r"url\(#([^)]+)\)", a.get("clip-path", "")); pre = ""
        if clip: mid, pre = self.mask_for(clip.group(1), m2); self.out.append(pre + f'<g mask="url(#{mid})">')
        paths = []
        if fill != "none":
            fs = evenodd(subs) if rule == "evenodd" else subs
            paths.append((d_of(fs), fill, "none", 0, fo * op))
        if stroke != "none" and sw > 0:
            paths.append((d_of(dsubs), "none", stroke, sw, so * op))
        if len(paths) == 2 and abs(paths[0][4] - paths[1][4]) < 1e-9 and rule != "evenodd" and dsubs is subs:
            d, _, _, _, o = paths[0]; paths = [(d, fill, stroke, sw, o)]
        for d, f, s, w, o in paths:
            if not d: continue
            if self.snap and alpha * o >= 0.9995:      # an opaque paint written as a hex is taken onto the set's declared colour; a faded one, and an rgb() one (a flag's), keeps its own
                if f != "none" and rf.strip().startswith("#"): f = self.snap(f)
                if s != "none" and rs.strip().startswith("#"): s = self.snap(s)
            at = f'd="{d}" fill="{f}"' + (f' stroke="{s}" stroke-width="{f1(w) if w >= 0.1 else "0.1"}"' + (' stroke-linejoin="round"' if join == "round" else "") if s != "none" else "")
            self.out.append(f"<path {at}" + (f' opacity="{o:.3g}"' if o < 0.9995 else "") + "/>")
        if clip: self.out.append("</g>")


def flatten(svg, w, h, snap=None):
    """the inner markup of `svg` (an <svg ...>...</svg> string) in the hero's markup, no outer svg. snap: hex -> hex, applied to every opaque hex paint (the colour set's
    declared classes: a faded paint would blend into a colour nobody declared, so it is left as it is)."""
    root = ET.fromstring(svg); fl = Flat(w, h, snap)
    fl.walk(root, {"m": (1, 0, 0, 1, 0, 0), "vars": {}, "inh": {}})
    return "".join(fl.out)
