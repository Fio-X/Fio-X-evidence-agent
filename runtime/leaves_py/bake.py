"""Bake: one page laid out once in headless Chrome, its layout scripts run and then dropped, so the page keeps only the
renderer's ready script. One JSON line in {"html", "ready", "width"}, one line out {"html", "ms", "type", "layout"} or {"error"}.
The page is opened from a local file with every host unresolvable and, while it bakes, a content policy that blocks every
request it would make; each blocked request is left on the page as a mark and any mark is an error, never let through.
Once laid out, the page's text is checked where Chrome put it (QA below: out of its svg, over another text, on a line, over a
box edge, past the page's width), html layers included; any finding is an error, but for the two the line rule lets through (LINE_RULE).
Every text's size and contrast are measured there too and returned as "type", for layer 1 to hold to its floors (TYPE below),
and what the page lays out as "layout", for layer 1 to hold to what its leaf declared (LAYOUT_JS below).
Layer 1 compares the texts before and after (next_leaf::bake)."""
import hashlib, json, os, re, shutil, subprocess, sys, tempfile, time
from html import unescape as html_unescape

D = os.path.dirname(os.path.abspath(__file__))
FLAGS = ["--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--disable-extensions",
         "--disable-background-networking", "--disable-component-update", "--disable-sync", "--disable-default-apps",
         "--disable-domain-reliability", "--disable-client-side-phishing-detection", "--no-pings", "--metrics-recording-only",
         "--host-resolver-rules=MAP * ~NOTFOUND", "--virtual-time-budget=2000",
         # no keychain: inside a sandbox the real one cannot be reached and Chrome's teardown hangs on it (exit 2 after the
         # page is out); the bake stores no password either way
         "--use-mock-keychain", "--password-store=basic"]
# Put first on the page while it bakes, taken off after: no request leaves the page, and each one it tried is marked.
GUARD = ('<meta data-bake="1" http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'unsafe-inline\'; '
         "style-src 'unsafe-inline'; img-src data:; font-src data:\">"
         '<script data-bake="1">document.addEventListener("securitypolicyviolation",function(e){var m=document.createElement("meta");'
         'm.setAttribute("data-bake-asked",e.blockedURI||"?");document.documentElement.appendChild(m);});</script>')
CHARSET = '<meta charset="utf-8">'
# The layout checks, run on the laid-out page before its scripts are dropped; each is the research prototype's own check,
# its criteria unchanged, pinned by sha256 so an edit to one is a bake error, not a quieter check:
#   qa.js: gas-1027 qa.js (226ea0d3...), byte for byte: svg text out of its svg, text over text in one svg, html notes over notes.
#   qa-layers.js: gas-1027 qa-layers.js (b4d7bb13...), only its "does not fit" message put in English: text over text across
#     layers, html texts too, text on a route or flow line, a layer's left-over names.
#   text-line-clash.js: lib-bakeoff-1028 text-line-clash.js (130b7d0f...), byte for byte: a text on a data line, or straddling
#     the edge of a filled box, in any svg (a grid line is not a finding).
#   text-line-hits.js: the same hit test kept per hit (which element, its layer and data-line, the text's data-on); its counts
#     must equal text-line-clash.js's, svg by svg, or the bake fails, so the rule below reads the checker's own hits. Then
#     qa-layers.js's line test kept per path, the same way: its findings must equal qa-layers.js's line findings one for one.
#   page-width.js: this repo's own (not the prototype's): a text laid out past the page's content box, left or right, html
#     and svg alike (a big number running past the page passed every check above).
#   type-contrast.js: this repo's own: every visible text's size as rendered and its contrast with what is drawn under it
#     (WCAG 2.x), measured and not judged here: its result is the bake's "type" (TYPE), which layer 1 holds to its floors
#     (next_run page_checks); a check that fails or leaves no result is a bake error, never a page let through unmeasured.
QA = {"qa.js": "226ea0d3d9c9897f9e51c113de2af2fdb95c40f99f01515dc3018c2e9becc218",
      "qa-layers.js": "3fa54e3d6cf17818d3042bb2b6e31dbbb7ed7d5f2a268547e6417aee24a2f26d",
      "text-line-clash.js": "130b7d0fa07d606b9115b587a89516a7b078a970735d7294227acae68f220ef4",
      "text-line-hits.js": "34a93b56c7ce40783bb7d904cfc99306cdabb8e6a67e97e0143aa881fa826563",
      "page-width.js": "157b1eb25ccbedf7a34c4b85d5af90089eba5da85d5b9b6b10f4c1ba70ebc641",
      "type-contrast.js": "bdcb55c0eb460f881755da9c9df7190e4c271ac43d45f58b19948bdb53bdc09e"}
# The words over a picture (this repo's own, 12-03, after q4's section 3: a paragraph drawn over the small multiples' title, which none of the
# checks above reads, as qa.js and the line checks read the texts of one svg and the notes of one layer): an html heading or paragraph whose
# box crosses a chart's svg box by more than 2 px each way, a finding ("page: text over a picture: ...") like the page-box check's.
BLOCK_JS = r"""() => { // page check: html words (headings, paragraphs) over a picture: a text block whose box crosses a chart's svg box
  const out = [], pics = [...document.querySelectorAll('svg')].filter((s) => !s.closest('defs,clipPath,mask') && s.getBoundingClientRect().width >= 40 && s.getBoundingClientRect().height >= 40);
  for (const t of document.querySelectorAll('h1, h2, h3, p, li, figcaption')) {
    if (t.closest('svg,script,style') || !t.textContent.trim() || getComputedStyle(t).display === 'none') continue;
    const a = t.getBoundingClientRect(); if (a.width < 4 || a.height < 4) continue;
    for (const s of pics) {
      if (s.contains(t) || t.contains(s)) continue;
      const b = s.getBoundingClientRect(), ox = Math.min(a.right, b.right) - Math.max(a.left, b.left), oy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
      if (ox > 2 && oy > 2) { out.push(`text over a picture: ${t.textContent.trim().slice(0, 16)}`); break; }
    }
  }
  return out.join('\n') || 'clean';
}"""
# The keys of type-contrast.js's result, each of which the bake's "type" must hold.
TYPE = ("min_font_px", "min_contrast_body", "min_contrast_large", "texts", "unmeasured", "below")
# What the laid-out page lays out, measured and not judged here (layer 1's layout_check holds it to the leaf's declared
# knobs.spec.intent): its story root's data-layout (none without one); its opening ("picture:" and the scene its div of class
# opening names in data-drawn, else "strip" when the strip layer is drawn, else "none"); each section with a data-id in
# document order, one with a data-aside set aside and counted; their tops on the page as Chrome put them, whether those never go
# up the page, and the most sections at one top (a row).
LAYOUT_JS = """() => {
  const root = document.querySelector('div.story'), open = document.querySelector('div.opening');
  const opening = open ? 'picture:' + (open.getAttribute('data-drawn') || '') : document.querySelector('[data-layer="illus_strip"]') ? 'strip' : 'none';
  const sections = [], tops = []; let asides = 0;
  for (const s of document.querySelectorAll('section[data-id]')) {
    if (s.hasAttribute('data-aside')) { asides += 1; continue; }
    sections.push(s.getAttribute('data-id')); tops.push(Math.round(s.getBoundingClientRect().top + scrollY));
  }
  return JSON.stringify({layout: root ? root.getAttribute('data-layout') : null, opening, sections, asides, tops,
    in_order: tops.every((t, i) => i === 0 || tops[i - 1] <= t), columns: Math.max(0, ...tops.map((t) => tops.filter((u) => u === t).length))});
}"""
# The keys of LAYOUT_JS's result, each of which the bake's "layout" must hold.
LAYOUT = ("layout", "opening", "sections", "asides", "tops", "in_order", "columns")
BASE = "map.base"  # the base map's layer: its borders and coastlines are background (the sea box's edge is not)

def own(h):
    """The text is on its own line: the text's data-on names the line's data-line."""
    return h["on"] != "" and h["on"] == h["line"]

def let_through(h):
    """LINE_RULE: a line hit is let through when the line is drawn in the base map's layer, or is the text's own line; every
    other text on a data line, and every text on a box edge, the base map's included, stays a finding."""
    return h["kind"] == "line" and (h["el_layer"] == BASE or own(h))

def line_findings(clash, hits, layers):
    """The line findings left after LINE_RULE: the checker's counts and the per-hit counts must agree svg by svg; then each
    text with a hit the rule does not let through; then qa-layers.js's findings, its per-path line hits matched one for one, a
    line finding dropped only when every path it stands for is the text's own line."""
    paths, hits = hits["paths"], hits["svgs"]
    if [(c["svg"], c["text_on_data_line"], c["text_straddles_rect_edge"]) for c in clash] != \
       [(h["svg"], h["text_on_data_line"], h["text_straddles_rect_edge"]) for h in hits]:
        raise ValueError("the per-hit line check does not count as text-line-clash.js does")
    out = []
    for h in hits:
        bad = [x for x in h["hits"] if not let_through(x)]
        for t in dict.fromkeys(x["text"] for x in bad):
            what = sorted({x["el"] + " (" + x["el_layer"] + (" edge" if x["kind"] == "edge" else "") + ")" for x in bad if x["text"] == t})
            out.append(f"line: svg{h['svg']}: {t} x " + ", ".join(what))
    keys = {}
    for x in paths: keys.setdefault((x["text_layer"], x["text"], x["el_layer"]), []).append(x)
    owned = {}
    for (tl, t, pl), xs in keys.items(): owned.setdefault(f"{tl} × {pl} line: {t[:14]}", []).append(all(own(x) for x in xs))
    said = [s for s in layers if re.fullmatch(r"\S+ × \S+ line: .*", s, re.S)]
    if sorted(said) != sorted(s for s, v in owned.items() for _ in v):
        raise ValueError("the per-path line check does not find what qa-layers.js finds")
    for s in layers:
        if s in owned and owned[s].pop(0): continue
        out.append("layers: " + s)
    return out

def checks():
    """The checks as one script put on the page with the guard: after load and the page's own timers, each finding is left
    as a mark, and a last mark says the checks ran."""
    src = {}
    for name, sha in QA.items():
        with open(os.path.join(D, name), "rb") as f: b = f.read()
        if hashlib.sha256(b).hexdigest() != sha: raise ValueError(f"the layout check {name} is not the pinned one")
        src[name] = b.decode("utf-8").strip()
    put = 'var m=document.createElement("meta");m.setAttribute(k,v);document.documentElement.appendChild(m)'
    return ('<script data-bake="1">addEventListener("load",function(){setTimeout(function(){var f=[],add=function(s){f.push(s)};'
            f'var mark=function(k,v){{{put}}};'
            f'try{{var r=({src["qa.js"]})();if(r!=="clean")r.split("\\n").forEach(function(s){{add("qa: "+s)}})}}catch(e){{add("qa: failed: "+e)}}'
            f'try{{var r=({src["qa-layers.js"]})();if(r!=="clean")r.split("\\n").forEach(function(s){{mark("data-bake-layers",s)}})}}catch(e){{add("layers: failed: "+e)}}'
            f'try{{mark("data-bake-lines",({src["text-line-clash.js"]})())}}catch(e){{add("line: failed: "+e)}}'
            f'try{{mark("data-bake-hits",({src["text-line-hits.js"]})())}}catch(e){{add("line hits: failed: "+e)}}'
            f'try{{var r=({src["page-width.js"]})();if(r!=="clean")r.split("\\n").forEach(function(s){{add("page: "+s)}})}}catch(e){{add("page: failed: "+e)}}'
            f'try{{var r=({BLOCK_JS})();if(r!=="clean")r.split("\\n").forEach(function(s){{add("page: "+s)}})}}catch(e){{add("page: failed: "+e)}}'
            f'try{{mark("data-bake-type",({src["type-contrast.js"]})())}}catch(e){{add("type: failed: "+e)}}'
            f'try{{mark("data-bake-layout",({LAYOUT_JS})())}}catch(e){{add("layout: failed: "+e)}}'
            'f.forEach(function(s){mark("data-bake-qa",s)});mark("data-bake-qa-ran","1")},1500)})</script>')

def chrome(env=None):
    """An installed Chrome or Chromium: CHROMIUM_BIN, then PATH, then the usual install places. Copied from the old route's
    runtime/browser/browser_qa.py resolve_chromium_executable (frozen, to be removed), so the bake does not import it."""
    env = os.environ if env is None else env
    explicit = str(env.get("CHROMIUM_BIN", "")).strip()
    if explicit:
        p = os.path.expanduser(explicit)
        return p if os.path.isfile(p) and os.access(p, os.X_OK) else None
    for name in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "chrome"):
        found = shutil.which(name, path=env.get("PATH"))
        if found: return found
    for p in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Chromium.app/Contents/MacOS/Chromium",
              "/usr/bin/chromium", "/usr/bin/chromium-browser", "/usr/bin/google-chrome", "/usr/bin/google-chrome-stable",
              "/opt/google/chrome/google-chrome", "/snap/bin/chromium"):
        if os.path.isfile(p) and os.access(p, os.X_OK): return p
    return None

def sandboxed(check=None):
    """Whether this process already runs inside an OS sandbox (macOS: sandbox_check on its own pid). Chrome's own sandbox cannot
    start inside one (it exits 133 there), so only then does the bake start Chrome without it: the outer sandbox still holds
    Chrome, and the guard (no host resolves, every request blocked) and the layout checks are the same. Not macOS, or the
    check not found or failing (-1): False, so Chrome keeps its sandbox and, inside one, fails to start (an error, never a
    quieter bake). `check` stands in for sandbox_check in the self-test."""
    if sys.platform != "darwin": return False
    if check is None:
        try:
            import ctypes
            check = ctypes.CDLL("/usr/lib/libSystem.B.dylib").sandbox_check
            check.restype, check.argtypes = ctypes.c_int, [ctypes.c_int, ctypes.c_char_p, ctypes.c_int]
        except (OSError, AttributeError): return False
    return check(os.getpid(), None, 0) == 1  # SANDBOX_FILTER_NONE: 1 sandboxed, 0 not, -1 the check failed

def command(exe, tmp, page, width, inside=None):
    """Chrome's command line for one bake: FLAGS, a fresh profile in the bake's folder, the window, the page; with
    --no-sandbox only when this process is already inside an OS sandbox (`inside`, sandboxed() when not given)."""
    inside = sandboxed() if inside is None else inside
    return [exe, *FLAGS, *(["--no-sandbox"] if inside else []), f"--user-data-dir={os.path.join(tmp, 'profile')}",
            f"--window-size={int(width)},900", "--dump-dom", "file://" + page]

def bake(req):
    exe = chrome()
    if not exe: return {"error": "no Chrome or Chromium to lay the page out in"}
    with tempfile.TemporaryDirectory(prefix="bake-") as tmp:
        page, html = os.path.join(tmp, "page.html"), req["html"]
        at = html.find(CHARSET) + len(CHARSET) if CHARSET in html else (15 if html[:15].lower() == "<!doctype html>" else 0)
        with open(page, "w", encoding="utf-8") as f: f.write(html[:at] + GUARD + checks() + html[at:])
        t0 = time.perf_counter()
        run = subprocess.run(command(exe, tmp, page, req.get("width", 1440)), capture_output=True, timeout=30)
        ms = round((time.perf_counter() - t0) * 1000)
        if run.returncode != 0 or not run.stdout.strip(): return {"error": f"Chrome exited {run.returncode} with no page"}
    dom = run.stdout.decode("utf-8")
    asked = re.findall(r'data-bake-asked="([^"]*)"', dom)
    if asked: return {"error": "the page asked for " + ", ".join(sorted(set(asked))[:5])}
    if not re.search(r'<meta data-bake="1"[^>]*>', dom): return {"error": "the bake guard is not on the laid-out page"}
    if 'data-bake-qa-ran="1"' not in dom: return {"error": "the layout checks did not run on the laid-out page"}
    got = lambda k: [html_unescape(x) for x in re.findall(f'<meta {k}="([^"]*)">', dom)]
    found, lines, hits = got("data-bake-qa"), got("data-bake-lines"), got("data-bake-hits")
    if len(lines) == 1 and len(hits) == 1:
        try: found += line_findings(json.loads(lines[0]), json.loads(hits[0]), got("data-bake-layers"))
        except ValueError as e: return {"error": str(e)}
    elif not found: return {"error": "the line checks left no result on the laid-out page"}
    if found: return {"error": f"the laid-out page has {len(found)} layout finding(s): " + "; ".join(found[:6])}
    typed = got("data-bake-type")
    try: measured = json.loads(typed[0]) if len(typed) == 1 else None
    except ValueError: measured = None
    if not isinstance(measured, dict) or any(k not in measured for k in TYPE):
        return {"error": "the type check left no result on the laid-out page"}
    laid = got("data-bake-layout")
    try: layout = json.loads(laid[0]) if len(laid) == 1 else None
    except ValueError: layout = None
    if not isinstance(layout, dict) or any(k not in layout for k in LAYOUT):
        return {"error": "the layout measure left no result on the laid-out page"}
    dom = re.sub(r'<meta data-bake-(?:qa-ran|lines|hits|layers|type|layout)="[^"]*">', "", dom)
    dom = re.sub(r'<meta data-bake="1"[^>]*>', "", dom, count=1)
    kept = re.sub(r"<script\b[^>]*>(.*?)</script>", lambda m: m.group(0) if m.group(1) == req["ready"] else "", dom, flags=re.S | re.I)
    lead = "<!doctype html>" if req["html"].lstrip()[:15].lower() == "<!doctype html>" else ""
    return {"html": lead + kept, "ms": ms, "type": measured, "layout": layout}

if __name__ == "__main__":
    for line in sys.stdin:
        try: out = bake(json.loads(line))
        except Exception as e: out = {"error": f"{type(e).__name__}: {e}"}
        print(json.dumps(out, ensure_ascii=False), flush=True)
