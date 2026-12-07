#!/usr/bin/env python3
"""Acceptance reading for the opening picture (svg group data-layer="illus_hero") of published story pages.

usage: accept_scene_pages.py RUN_DIR [RUN_DIR ...]   (each holds T/out/*/publications/*/index.html)
Per page: scene name (data-drawn on the opening div), hash of the hero svg bytes, strong chromatic colours (<= 1 family),
<image>/data: URIs (0), digits inside <text> (0). Exit 1 on any hard failure or a hash shared by two pages.
"""
import glob, hashlib, html as _html, json, os, re, sys

HERO_RE = re.compile(r'<g\b[^>]*data-layer="illus_hero"[^>]*>')
TAG_RE = re.compile(r'<(/?)g\b[^>]*?(/?)>')
DRAWN_RE = re.compile(r'<div\b[^>]*class="opening"[^>]*\bdata-drawn="([^"]*)"|<div\b[^>]*\bdata-drawn="([^"]*)"[^>]*class="opening"')
HEX_RE = re.compile(r'#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b')
RGB_RE = re.compile(r'rgba?\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+)')
TEXT_RE = re.compile(r'<text\b[^>]*>(.*?)</text>', re.S)
CHROMA_MIN = 0.25      # (max-min)/max of an rgb colour at or above this is "strong chromatic"; below it is grey
FAMILY_DEG = 30        # hues within this many degrees are one family


def hero_layer(page):
    """The hero group's inner svg text, or None when the page has no such layer."""
    m = HERO_RE.search(page)
    if not m: return None
    depth, pos = 1, m.end()
    for t in TAG_RE.finditer(page, pos):
        if t.group(2): continue            # self-closing <g/>
        depth += -1 if t.group(1) else 1
        if depth == 0: return page[pos:t.start()]
    return page[pos:]


def scene_name(page):
    m = DRAWN_RE.search(page)
    return (_html.unescape(m.group(1) or m.group(2) or "") if m else "") or None


def hero_hash(hero):
    return hashlib.sha256(hero.encode("utf-8")).hexdigest() if hero is not None else None


def _rgbs(hero):
    for h in HEX_RE.findall(hero):
        if len(h) == 3: h = "".join(c * 2 for c in h)
        yield tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    for m in RGB_RE.finditer(hero):
        yield tuple(min(255, int(x)) for x in m.groups())


def _hue(r, g, b):
    mx, mn = max(r, g, b), min(r, g, b)
    d = mx - mn
    if d == 0: return 0.0
    h = ((g - b) / d) % 6 if mx == r else ((b - r) / d + 2 if mx == g else (r - g) / d + 4)
    return h * 60


def chromatic_families(hero):
    """Hue families (list of representative hues) of the strong chromatic colours; greys are ignored."""
    colours = {c for c in _rgbs(hero) if max(c) and (max(c) - min(c)) / max(c) >= CHROMA_MIN and max(c) - min(c) >= 40}
    fams = []
    for c in sorted(colours, key=lambda c: _hue(*c)):
        h = _hue(*c)
        if not any(min(abs(h - f), 360 - abs(h - f)) <= FAMILY_DEG for f in fams): fams.append(h)
    return len(colours), len(fams)


def _families_of(rgbs):
    fams = []
    for c in sorted(set(rgbs), key=lambda c: _hue(*c)):
        h = _hue(*c)
        if not any(min(abs(h - f), 360 - abs(h - f)) <= FAMILY_DEG for f in fams): fams.append(h)
    return len(fams)


def chromatic_opening(page, plan):
    """(colours, families) of the opening's chromatic paint, read by scripts/colour_meaning.py with the page's own colours (every paint counts: no flag is
    drawn and none is left out, user 12-03 22:40). None when colour_meaning cannot be used. `plan` is kept for the callers (not read)."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import colour_meaning as CM
        pg = CM.ColourPage(page)
        hexes = {m.hex for m in pg.marks if m.picture == "opening" and m.kind in ("hue", "accent") and isinstance(m.hex, str) and m.hex.startswith("#")}
    except Exception:
        return None
    rgbs = [tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) for h in hexes if len(h) == 7]
    return len(rgbs), _families_of(rgbs)


def load_plan(pub_dir):
    """The plan the judge uses: publications/<page>/request.json knobs.spec; None when missing."""
    try:
        with open(os.path.join(pub_dir, "request.json"), encoding="utf-8") as f: return json.load(f)["knobs"]["spec"]
    except (OSError, ValueError, KeyError, TypeError): return None


def opening_event(run_dir):
    """The last events.jsonl line of the run for request illus_hero, or None (no opening was asked for)."""
    last = None
    for p in sorted(glob.glob(os.path.join(run_dir, "T", "out", "*", "events.jsonl"))):
        try:
            with open(p, encoding="utf-8") as f:
                for line in f:
                    if '"illus_hero"' not in line: continue
                    try: e = json.loads(line)
                    except ValueError: continue
                    if e.get("request") == "illus_hero": last = e
        except OSError: pass
    return last


def check_page(page, plan=None, event=None, before_had_hero=False):
    """dict: hero (bool), scene, hash, colours, families, images, digits, status, fails (hard), warns."""
    hero = hero_layer(page)
    r = dict(hero=hero is not None, scene=scene_name(page), hash=hero_hash(hero), colours=0, families=0, images=0, digits=0, status="drawn", fails=[], warns=[])
    if hero is None:
        if event and event.get("fell_back"):
            r["status"] = "fell back: " + str(event.get("reason") or event.get("note") or "?")
            (r["fails"] if before_had_hero else r["warns"]).append(r["status"] + (" (regression: the before run had a picture)" if before_had_hero else ""))
        elif event is None and before_had_hero:
            r["status"] = "no opening"; r["fails"].append("no opening now, a picture before (regression)")
        else:
            r["status"] = "no opening" if event is None else "no hero layer"
            if event is not None: r["fails"].append("no hero layer")
        return r
    r["colours"], r["families"] = chromatic_families(hero)
    got = chromatic_opening(page, plan)
    if got is not None: r["colours"], r["families"] = got
    r["images"] = len(re.findall(r'<image\b', hero)) + len(re.findall(r'data:[a-z]+/[^\s"\')]*[;,]', hero))
    r["digits"] = sum(len(re.findall(r'\d', re.sub(r'<[^>]+>', '', t))) for t in TEXT_RE.findall(hero))
    if r["families"] > 1: r["fails"].append(f"{r['families']} chromatic families")
    if r["images"]: r["fails"].append(f"{r['images']} image/data uri")
    if r["digits"]: r["fails"].append(f"{r['digits']} digits in text")
    return r


def find_pages(run_dir):
    return sorted(glob.glob(os.path.join(run_dir, "T", "out", "*", "publications", "*", "index.html")))


def check_set(pages):
    """pages: list of (label, html) or (label, html, extra) with extra a dict of plan, event, before_had_hero. Returns (rows, dup_notes, ok)."""
    rows = [(p[0], check_page(p[1], **(p[2] if len(p) > 2 else {}))) for p in pages]
    notes = []
    for key, what in (("hash", "same hero hash"), ("scene", "same scene name")):
        seen = {}
        for label, r in rows:
            if r[key]: seen.setdefault(r[key], []).append(label)
        for k, labels in seen.items():
            if len(labels) > 1:
                notes.append((key == "hash", f"{what} ({k[:10]}): {', '.join(labels)}"))
    ok = not any(r["fails"] for _, r in rows) and not any(hard for hard, _ in notes)
    return rows, [n for _, n in notes], ok


def format_report(rows, notes, ok):
    out = []
    for label, r in rows:
        status = ("FAIL " + "; ".join(r["fails"])) if r["fails"] else ("WARN " + "; ".join(r["warns"]) if r["warns"] else "ok")
        if not r["hero"] and not r["fails"] and not r["warns"]: status = "ok (" + r["status"] + ")"
        out.append(f"{label}: hash={(r['hash'] or '-')[:10]} scene={r['scene'] or '-'} colours={r['colours']} families={r['families']} "
                   f"images={r['images']} digits={r['digits']} {status}")
    out += [f"DUPLICATE {n}" for n in notes]
    out.append("OK" if ok else "FAIL")
    return "\n".join(out)


def collect(run_dirs, before_dirs=()):
    """[(label, html, extra)] for each page of each run dir; before_dirs gives the pages' earlier state (matched by question, e.g. run-q3, and page dir name)."""
    def qkey(d): return (re.search(r"run-(q\d+)", d) or re.search(r"(.*)", os.path.basename(d.rstrip("/")))).group(1)
    had = {}
    for d in before_dirs:
        for p in find_pages(d):
            with open(p, encoding="utf-8") as f: had[(qkey(d), os.path.basename(os.path.dirname(p)))] = hero_layer(f.read()) is not None
    pages = []
    for d in run_dirs:
        label = os.path.basename(d.rstrip("/"))
        found = find_pages(d)
        if not found: pages.append((label + " (no page)", "", dict(event={})))
        ev = opening_event(d)
        for p in found:
            with open(p, encoding="utf-8") as f: html = f.read()
            pub = os.path.dirname(p)
            pages.append((label, html, dict(plan=load_plan(pub), event=ev, before_had_hero=had.get((qkey(d), os.path.basename(pub)), False))))
    return pages


def main(argv):
    argv = list(argv)
    before = []
    while "--before" in argv:
        i = argv.index("--before")
        if i + 1 >= len(argv): print("--before needs a run dir", file=sys.stderr); return 2
        before.append(argv[i + 1]); del argv[i:i + 2]
    if not argv:
        print("usage: accept_scene_pages.py [--before RUN_DIR ...] RUN_DIR [RUN_DIR ...]", file=sys.stderr)
        return 2
    rows, notes, ok = check_set(collect(argv, before))
    print(format_report(rows, notes, ok))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
