"""Test bake for src/next_leaf.rs: drops every script but the ready one like runtime/leaves_py/bake.py, without a browser;
a page holding "<!--tamper-->" comes back with its first 4 changed to 5 or, holding "<!--fail-->", as an error. Its "type" is
what bake.py's type check gives a plain page, every text at or above the floors (one text counted per text between tags).
Its "layout" is what bake.py's layout measure (LAYOUT_JS) reads, read off the markup without a browser: the story root's
data-layout (an "arc" root for a page holding "<!--story-root-->"), the opening, the sections by their style top."""
import json, re, sys

def typed(page):
    texts = len([t for t in re.findall(r">([^<]*)<", re.sub(r"<script\b[^>]*>.*?</script>", "", page, flags=re.S)) if t.strip()])
    return {"min_font_px": 12 if texts else None, "min_contrast_body": 12.63 if texts else None, "min_contrast_large": None,
            "texts": texts, "unmeasured": 0, "below": []}

def laid(page):
    attr = lambda tag, k: (re.search(rf' {k}="([^"]*)"', tag) or [None, None])[1]
    root = next((t for t in re.findall(r"<div [^>]*>", page) if re.search(r'class="story[ "]', t)), None)
    opening = next((t for t in re.findall(r"<div [^>]*>", page) if 'class="opening"' in t), None)
    secs = [t for t in re.findall(r"<section [^>]*>", page) if attr(t, "data-id") and attr(t, "data-aside") is None]
    tops = [round(float((re.search(r"top:([\d.]+)px", t) or [0, 0])[1])) for t in secs]
    return {"layout": attr(root, "data-layout") if root else ("arc" if "<!--story-root-->" in page else None),
            "opening": f"picture:{attr(opening, 'data-drawn') or ''}" if opening else "strip" if 'data-layer="illus_strip"' in page else "none",
            "sections": [attr(t, "data-id") for t in secs], "asides": len(re.findall(r"<section [^>]*data-aside=", page)), "tops": tops,
            "in_order": tops == sorted(tops), "columns": max((tops.count(t) for t in tops), default=0)}

for line in sys.stdin:
    req = json.loads(line)
    page = re.sub(r"<script\b[^>]*>(.*?)</script>", lambda m: m.group(0) if m.group(1) == req["ready"] else "", req["html"], flags=re.S)
    if "<!--tamper-->" in page: page = page.replace("4", "5", 1)
    out = {"error": "the page asked for http://x/"} if "<!--fail-->" in page else {"html": page.replace("<g>", '<g><path d="M0 0"/>'), "ms": 1, "type": typed(page), "layout": laid(page)}
    print(json.dumps(out, ensure_ascii=False), flush=True)
