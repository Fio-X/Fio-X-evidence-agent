"""Line-break check for a page's heads and words (12-07, works/critic-1201/level7-round3-1207.md R1): a number and its unit ("33,797 [dollars]",
"51.4 [percentage points]", "2.8 [times]", "43rd [rank]", "2024 [year]") and the words for "percentage points" and "simple average" never stand split over two lines in the page's h1, h2,
dek and body paragraphs (GB/T 15835-2011 5.1.7.2: a number stays on one line).

How: the page is loaded in headless Chrome; a script finds each such fragment in the text of the h1, h2, dek and paragraph text nodes, makes
a Range over it and asks getClientRects(); a fragment whose rects sit on more than one line is split. Offline (a local file, no network).

Run: python3 -I -B scripts/check_wrap_pages.py PAGE.html [PAGE.html ...]   (exit 1 when any fragment is split; prints one line a page)
Chrome: /Applications/Google Chrome.app, or $CHROME; the profile folder is made under $TMPDIR and removed after.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
# the fragments: a number (or a rank) and its unit word, and the two words; the same list the story's keep_runs wraps (story.py)
FRAGMENT = r"第\s*[\d,.]+\s*[名位]|[\d,.]+\s*(?:个百分点|百分点|倍|美元|个|年|月|日|名|位|%)|个?百分点|简单平均"
SCRIPT = r"""
window.addEventListener("load", function () {
  var RE = new RegExp(%(re)r, "g"), out = {split: [], total: 0};
  var blocks = document.querySelectorAll(".hh h1, .hh .dek, .story h2, .story .col p, .story .sec > p, .story p.so, .story p.an");
  blocks.forEach(function (b) {
    if (b.closest("[hidden]")) return;
    var nodes = [], text = "", w = document.createTreeWalker(b, NodeFilter.SHOW_TEXT), n;
    while ((n = w.nextNode())) { nodes.push([n, text.length]); text += n.nodeValue; }
    var m; RE.lastIndex = 0;
    while ((m = RE.exec(text))) {
      var s = m.index, e = s + m[0].length, r = document.createRange(), a = null, z = null;
      for (var i = 0; i < nodes.length; i++) {
        var o = nodes[i][1], len = nodes[i][0].nodeValue.length;
        if (!a && s < o + len) a = [nodes[i][0], s - o];
        if (e <= o + len) { z = [nodes[i][0], e - o]; break; }
      }
      if (!a || !z) continue;
      r.setStart(a[0], a[1]); r.setEnd(z[0], z[1]);
      var rects = Array.prototype.filter.call(r.getClientRects(), function (q) { return q.width > 0.5; });
      if (!rects.length) continue;
      out.total++;
      var lo = Math.min.apply(null, rects.map(function (q) { return q.top; })), hi = Math.max.apply(null, rects.map(function (q) { return q.top; }));
      if (hi - lo > 4) out.split.push({frag: m[0], in: b.tagName.toLowerCase() + ":" + (b.textContent || "").slice(0, 40)});
    }
  });
  document.getElementById("wrapres").textContent = "R=" + JSON.stringify(out) + "=R";
});
"""


def check(path, ud, width=1200):
    """(fragments seen, [split fragment dicts]) of the page at `path`."""
    path = os.path.abspath(path)
    html = open(path, encoding="utf-8").read()
    probe = path + ".wrap.html"
    inject = '<pre id="wrapres"></pre><script>' + SCRIPT % {"re": FRAGMENT} + "</script></body>"
    open(probe, "w", encoding="utf-8").write(html.replace("</body>", inject))
    try:
        out = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--user-data-dir=" + ud, "--virtual-time-budget=4000",
                              f"--window-size={width},900", "--dump-dom", "file://" + probe], capture_output=True, text=True, timeout=120).stdout
    finally:
        os.remove(probe)
    m = re.search(r"R=(\{.*?\})=R", out, re.S)
    if not m: raise SystemExit(f"{path}: the page gave no result (does it have a </body>?)")
    d = json.loads(m[1].replace("&quot;", '"').replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&"))
    return d["total"], d["split"]


def main(argv):
    if not argv: raise SystemExit(__doc__)
    ud = tempfile.mkdtemp(prefix="wrapchk-")
    bad = 0
    try:
        for p in argv:
            total, split = check(p, ud)
            bad += len(split)
            print(f"{os.path.basename(p)}: {len(split)} split of {total} fragments" + "".join(f"\n   {s['frag']!r} in {s['in']!r}" for s in split))
    finally:
        shutil.rmtree(ud, ignore_errors=True)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
