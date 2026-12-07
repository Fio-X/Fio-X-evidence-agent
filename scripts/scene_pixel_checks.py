"""Pixel self-checks of the lead scene (runtime/illus_hero/lead_scene.py), moved from the prototype's check.py (12-03). Test support only, standard library.
The pure checks work on decoded images (w, h, ch, rows) and need no browser: painted_bbox, painted_px_in_box (check9 and check10, the flags' checks, went
with the flags: user 12-03 22:40, no flag is drawn any more). render(svg, path) draws one picture in an installed Chrome (None when
there is none: the callers skip), load_png reads it back. Not run in a page run; no fact is read here."""
import os
import struct
import subprocess
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, "..", "runtime", "leaves_py"))
import bake  # noqa: E402  (Chrome finder, sandbox test)

DIFF = 24                                       # per-pixel Manhattan RGB distance that counts as "painted"


def render(svg, path, w, h):
    """svg (a whole <svg> document) -> path.png via headless Chrome; None when no Chrome is installed."""
    exe = bake.chrome()
    if not exe: return None
    open(path + ".svg", "w", encoding="utf8").write(svg)
    cmd = [exe, "--headless", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1", "--no-first-run", "--no-default-browser-check", "--use-mock-keychain", f"--user-data-dir={path}-profile", f"--screenshot={path}.png",
           f"--window-size={w},{h}", "file://" + os.path.abspath(path + ".svg")]
    if bake.sandboxed(): cmd.insert(1, "--no-sandbox")
    subprocess.run(cmd, check=True, capture_output=True, timeout=120)
    return path + ".png"


def load_png(p):
    d = open(p, "rb").read(); pos = 8; idat = b""
    while pos < len(d):
        n, t = struct.unpack(">I4s", d[pos:pos + 8]); c = d[pos + 8:pos + 8 + n]; pos += 12 + n
        if t == b"IHDR": w, h, bd, ct = struct.unpack(">IIBB", c[:10]); assert bd == 8 and ct in (2, 6)
        elif t == b"IDAT": idat += c
    ch = 3 if ct == 2 else 4; raw = zlib.decompress(idat); stride = w * ch; rows = []; prev = bytearray(stride); i = 0
    for _ in range(h):
        f = raw[i]; line = bytearray(raw[i + 1:i + 1 + stride]); i += 1 + stride
        if f == 1:
            for x in range(ch, stride): line[x] = (line[x] + line[x - ch]) & 255
        elif f == 2:
            for x in range(stride): line[x] = (line[x] + prev[x]) & 255
        elif f == 3:
            for x in range(stride): line[x] = (line[x] + ((line[x - ch] if x >= ch else 0) + prev[x]) // 2) & 255
        elif f == 4:
            for x in range(stride):
                a = line[x - ch] if x >= ch else 0; b = prev[x]; c2 = prev[x - ch] if x >= ch else 0; pa = abs(b - c2); pb = abs(a - c2); pc = abs(a + b - 2 * c2)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c2)) & 255
        rows.append(line); prev = line
    return w, h, ch, rows


def diff_bbox(A, B, thr=24):
    w, h, ch, ra = A; rb = B[3]; x0, y0, x1, y1, n = w, h, -1, -1, 0
    for y in range(h):
        a, b = ra[y], rb[y]
        if a == b: continue
        for x in range(w):
            i = x * ch
            if abs(a[i] - b[i]) + abs(a[i + 1] - b[i + 1]) + abs(a[i + 2] - b[i + 2]) > thr:
                n += 1; x0 = min(x0, x); x1 = max(x1, x); y0 = min(y0, y); y1 = max(y1, y)
    return (x0, y0, x1, y1, n)


def mean_abs_diff(A, B):
    """mean per-channel absolute difference (0..255) of two images of one size."""
    w, h, ch, ra = A; rb = B[3]; tot = 0
    for y in range(h):
        if ra[y] != rb[y]: tot += sum(abs(p - q) for p, q in zip(ra[y], rb[y]))
    return tot / (w * h * ch)


def red_pixels(A, heroes):
    w, h, ch, rows = A; out = []
    for y in range(h):
        r = rows[y]
        for x in range(w):
            i = x * ch
            if any(abs(r[i] - c[0]) + abs(r[i + 1] - c[1]) + abs(r[i + 2] - c[2]) < 40 for c in heroes): out.append((x, y))
    return out


def overlap_frac(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1])); area = (a[2] - a[0]) * (a[3] - a[1])
    return ix * iy / area if area > 0 else 0


def _d(ra, rb, i): return abs(ra[i] - rb[i]) + abs(ra[i + 1] - rb[i + 1]) + abs(ra[i + 2] - rb[i + 2])


def painted_bbox(A, B, x_lo=0, x_hi=None):
    """bbox (x0,y0,x1,y1) of pixels that differ between A and B inside columns [x_lo,x_hi); None if nothing differs."""
    w, h, ch, ra = A; rb = B[3]; x_hi = w if x_hi is None else x_hi; x0 = y0 = 10 ** 9; x1 = y1 = -1
    for y in range(h):
        if ra[y] == rb[y]: continue
        for x in range(x_lo, x_hi):
            if _d(ra[y], rb[y], x * ch) > DIFF: x0 = min(x0, x); x1 = max(x1, x); y0 = min(y0, y); y1 = max(y1, y)
    return (x0, y0, x1, y1) if x1 >= 0 else None


def painted_px_in_box(A, B, box, pad=3):
    """count of pixels that differ between A and B inside box grown by pad."""
    w, h, ch, ra = A; rb = B[3]; n = 0
    for y in range(max(0, box[1] - pad), min(h, box[3] + pad + 1)):
        for x in range(max(0, box[0] - pad), min(w, box[2] + pad + 1)):
            if _d(ra[y], rb[y], x * ch) > DIFF: n += 1
    return n


# ---- a port of src/next_leaf.rs hero_faults (the hero gate): [] when the markup passes. Kept equal by reading, as test_illus_hero_etch's GATE is.
import math  # noqa: E402
import re  # noqa: E402

HERO_MAX_BYTES = 4 * 1024 * 1024
_STROKE = ["fill", "stroke", "stroke-width", "stroke-linejoin", "opacity", "transform", "mask"]
ALLOWED = {("g", False): _STROKE, ("path", True): ["d"] + _STROKE, ("image", True): ["href", "width", "height", "preserveAspectRatio"], ("defs", False): [],
           ("linearGradient", False): ["id", "x1", "y1", "x2", "y2"], ("stop", True): ["offset", "stop-color", "stop-opacity"],
           ("mask", False): ["id", "maskUnits", "x", "y", "width", "height"]}


def hero_faults(svg):
    def num(s):
        try: return math.isfinite(float(s))
        except ValueError: return False
    hexc = lambda s: len(s) == 7 and s[0] == "#" and all(c in "0123456789abcdefABCDEF" for c in s[1:])
    idok = lambda s: bool(s) and all(c.isalnum() and c.isascii() or c in "_-" for c in s)
    def transform(v):
        rest, ok = v, False
        if rest.startswith("translate("):
            if ")" not in rest: return False
            xy, rest = rest[len("translate("):].split(")", 1); at = xy.split(",")
            if len(at) != 2 or not all(num(x) for x in at): return False
            rest = rest.lstrip(); ok = True
        if rest.startswith("scale("):
            if ")" not in rest: return False
            k, r = rest[len("scale("):].split(")", 1); return num(k) and r == ""
        return ok and rest == ""
    off = []
    if len(svg) > HERO_MAX_BYTES: return [f"hero: {len(svg)} bytes"]
    stack, defined, used = [], [], []; rest = svg
    while rest and not off:
        lt = rest.find("<"); lt = len(rest) if lt < 0 else lt
        if rest[:lt].strip(): off.append("text between the tags"); break
        rest = rest[lt:]
        if not rest: break
        gt = rest.find(">")
        if gt < 0: off.append("a tag is not closed"); break
        tag = rest[1:gt]; rest = rest[gt + 1:]
        if tag.startswith("/"):
            if not stack or stack.pop() != tag[1:]: off.append(f"</{tag[1:]}> closes nothing open"); break
            continue
        closed = tag.endswith("/"); body = tag[:-1] if closed else tag; name = body.split(" ")[0]
        if (name, closed) not in ALLOWED: off.append(f"<{name}{'/' if closed else ''}> is no element a hero draws"); break
        allowed = ALLOWED[(name, closed)]; a = body[len(name):].strip()
        while a:
            if '="' not in a: off.append(f"<{name}> attribute not key=value: {a[:40]!r}"); break
            key, after = a.split('="', 1)
            if '"' not in after: off.append(f"<{name}> {key} is not closed"); break
            value, after = after.split('"', 1)
            def paint(v):
                if v == "none" or hexc(v): return True
                m = re.fullmatch(r"url\(#(.*)\)", v)
                if m and idok(m.group(1)): used.append(m.group(1)); return True
                return False
            ok = key in allowed
            if ok:
                if key == "d": ok = all(c.isdigit() or c in " ,.-eEMCLQTZHVmclqtzhv" for c in value)
                elif key in ("fill", "stroke", "stop-color"): ok = paint(value)
                elif key == "mask": ok = value.startswith("url(#") and paint(value)
                elif key in ("stroke-width", "x1", "y1", "x2", "y2", "x", "y", "width", "height", "offset", "opacity", "stop-opacity"): ok = num(value)
                elif key == "stroke-linejoin": ok = value == "round"
                elif key == "transform": ok = transform(value)
                elif key == "id": defined.append(value); ok = idok(value)
                elif key == "maskUnits": ok = value == "userSpaceOnUse"
                elif key == "preserveAspectRatio": ok = value == "none"
                elif key == "href": ok = False
                else: ok = False
            if not ok: off.append(f"<{name} {key}={value[:40]!r}> is not drawn by a hero"); break
            a = after.lstrip()
        if not closed: stack.append(name)
    if not off and stack: off.append(f"{len(stack)} element(s) not closed")
    if not off:
        bad = next((i for i in used if i not in defined), None)
        if bad: off.append(f"url(#{bad}) names an id the picture does not define")
    return off
