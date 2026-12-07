#!/usr/bin/env python3
"""Check the blank between the blocks of a rendered story page against story.SECTION_GAP_MAX (from SCMP's saved pages, by the same
measure): the page is drawn in Chrome at 1440 px, every pixel row of the page's ground (the column's most common colour, within 10 of it
on each channel) between x 60 and 1380 is blank, and each run of blank rows 8 px or more is a gap, named by the block whose ink stands
just over it and just under it:
  head  a section head (h2);  note  a note under a picture (p.how), the opening's caption, the sources line (footer);
  pic   a picture (.fig, .blk, .band, the opening);  text  any other paragraph.
The kinds held to a limit: note -> anything (note_next), pic -> head (pic_head), head -> anything (head_next). A gap over its limit is
printed and the check fails (exit 1).
Run: check_section_gaps.py page.html [page.html ...]    (python with playwright; Chrome, channel "chrome")
     check_section_gaps.py --self-test                  (two pages of its own: one within the limits, one over each)"""
import io
import os
import pathlib
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "runtime", "leaves_py"))
import story  # noqa: E402

LIMIT = story.SECTION_GAP_MAX
TOL, MIN_H, X0, X1, W = 10, 8, 60, 1380, 1440

BLOCKS_JS = r"""
() => {
  const out = [], vis = e => { const s = getComputedStyle(e); return s.display !== 'none' && s.visibility !== 'hidden'; };
  const add = (sel, kind) => document.querySelectorAll(sel).forEach(e => { if (!vis(e)) return; const r = e.getBoundingClientRect();
    if (r.width >= 4 && r.height >= 4) out.push({kind, x: r.left + scrollX, y: r.top + scrollY, w: r.width, h: r.height, t: (e.innerText || '').trim().slice(0, 24)}); });
  add('h2', 'head'); add('p.how, .opening-cap, footer', 'note'); add('.fig, .blk, .band, .opening svg', 'pic'); add('p', 'text');
  return out;
}
"""
PRI = {"head": 0, "note": 1, "pic": 2, "text": 3}


def label(blocks, x, y):
    hit = [b for b in blocks if b["x"] - 2 <= x <= b["x"] + b["w"] + 2 and b["y"] - 3 <= y <= b["y"] + b["h"] + 3]
    return min(hit, key=lambda b: (PRI[b["kind"]], b["w"] * b["h"])) if hit else None


def kind_of(up, dn):
    if up is None or dn is None: return None
    if up["kind"] == "note": return "note_next"
    if up["kind"] == "pic" and dn["kind"] == "head": return "pic_head"
    if up["kind"] == "head": return "head_next"
    return None


def gaps(png, blocks):
    """[(kind or None, y, height, above, below)] of the page's screenshot `png` (bytes) and its blocks."""
    import numpy as np
    from PIL import Image
    a = np.asarray(Image.open(io.BytesIO(png)).convert("RGB"), dtype=np.int16)[:, X0:X1]
    vals, counts = np.unique(a.reshape(-1, 3)[::97], axis=0, return_counts=True)
    bg = vals[counts.argmax()]
    ink = np.abs(a - bg).max(axis=2) > TOL
    blank = ~ink.any(axis=1)
    out, y = [], 0
    while y < len(blank):
        if not blank[y]: y += 1; continue
        s = y
        while y < len(blank) and blank[y]: y += 1
        if y - s < MIN_H or s == 0 or y >= len(blank): continue
        up = label(blocks, X0 + int(np.median(np.nonzero(ink[s - 1])[0])), s - 1)
        dn = label(blocks, X0 + int(np.median(np.nonzero(ink[y])[0])), y)
        out.append((kind_of(up, dn), s, y - s, up, dn))
    return out


def check(paths):
    from playwright.sync_api import sync_playwright
    bad = 0
    with sync_playwright() as pw:
        br = pw.chromium.launch(channel="chrome")
        for p in paths:
            pg = br.new_page(viewport={"width": W, "height": 900})
            pg.route("**/*", lambda r: r.abort() if r.request.url.startswith(("http:", "https:")) else r.continue_())
            pg.goto(pathlib.Path(p).resolve().as_uri(), wait_until="load")
            pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(300)
            found = gaps(pg.screenshot(full_page=True), pg.evaluate(BLOCKS_JS)); pg.close()
            for k, y, h, up, dn in found:
                if k is None: continue
                over = h > LIMIT[k]; bad += over
                print(f"{'OVER' if over else 'ok  '} {k:9s} {h:4d} px (max {LIMIT[k]}) at y {y}: {up['kind']} {up['t']!r} -> {dn['kind']} {dn['t']!r}  [{p[-60:]}]")
        br.close()
    return bad


def self_test():
    css = "body{margin:0;background:#f8f6f3;font:16px/1.8 sans-serif}.w{width:520px;margin:0 auto}h2{margin:0;font:700 24px/1.4 serif}.fig,.band{background:#555}p{margin:0}"
    def page(note_gap, band_gap, head_gap):
        return (f"<!doctype html><meta charset=utf-8><style>{css}</style><div class=w><h2>标题一</h2><div class=fig style='height:120px;margin-top:{head_gap}px'></div>"
                f"<p class=how>读法说明</p><div class=band style='height:200px;margin-top:{note_gap}px'></div><h2 style='margin-top:{band_gap}px'>标题二</h2>"
                f"<div class=fig style='height:80px;margin-top:20px'></div><footer>数据来源</footer></div>")
    d = tempfile.mkdtemp(prefix="gaps-", dir=os.environ.get("TMPDIR"))
    good, bad = os.path.join(d, "good.html"), os.path.join(d, "bad.html")
    open(good, "w").write(page(60, 90, 20)); open(bad, "w").write(page(LIMIT["note_next"] + 20, LIMIT["pic_head"] + 20, LIMIT["head_next"] + 20))
    g, b = check([good]), check([bad])
    for f in (good, bad): os.remove(f)
    os.rmdir(d)
    assert g == 0, f"the page within the limits failed {g} gap(s)"
    assert b == 3, f"the page over each limit failed {b} gap(s), not 3"
    print("self-test ok: within 0 over, over-limit page 3 over")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]: sys.exit(self_test())
    if not sys.argv[1:]: sys.exit("usage: check_section_gaps.py page.html [page.html ...] | --self-test")
    sys.exit(1 if check(sys.argv[1:]) else 0)
