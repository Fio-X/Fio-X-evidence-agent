"""Export the canonical colour presets (skills/lieflat-charts/color-presets.js) as the JSON layer 2 loads
(runtime/leaves_py/color_presets.json). The JS file is the one source: node evaluates it and prints its three presets, nothing is typed here.
Usage: python3 -I scripts/gen_color_presets.py [--check] [path-to-color-presets.js]
  default source: $COLOR_PRESETS_JS, else <repo>/skills/lieflat-charts/color-presets.js.
  --check: exit 1 when the checked-in JSON differs from what the source gives."""
import colorsys
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "runtime", "leaves_py", "color_presets.json")
NAMES = ("porcelain", "palm", "wire")

def source(arg=None):
    for p in (arg, os.environ.get("COLOR_PRESETS_JS"), os.path.join(HERE, "..", "skills", "lieflat-charts", "color-presets.js")):
        if p and os.path.isfile(p): return p
    raise SystemExit("color-presets.js not found")


PAPER = "#f8f6f3"   # the story page's ground (the paper the text colours are checked on); each set's own BG is checked too
TEXT_MIN = 4.5      # WCAG AA for small text; the display numbers aim at it as well (3 is the large-text floor)


def _rgb(h): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
def _hex(c): return "#" + "".join(f"{round(max(0, min(1, x)) * 255):02x}" for x in c)
def _lum(c):
    f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (f(x / 255) for x in c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b
def contrast(a, b):
    x, y = sorted((_lum(a), _lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def text_variant(colour, grounds=(PAPER,), need=TEXT_MIN):
    """The colour as TEXT: the same hue and saturation, lightness lowered until it reaches `need`:1 on every ground (a colour that
    already does is kept). Fills, marks and bars keep the preset's own colour; only type uses this."""
    h, l, s = colorsys.rgb_to_hls(*(x / 255 for x in _rgb(colour)))
    gs = [_rgb(g) for g in grounds]
    k = 0
    while True:
        c = tuple(round(x * 255) for x in colorsys.hls_to_rgb(h, max(0.0, l - k * 0.005), s))
        if min(contrast(c, g) for g in gs) >= need or l - k * 0.005 <= 0: return _hex(tuple(x / 255 for x in c))
        k += 1


def presets(path):
    code = "const vm=require('vm'),fs=require('fs');const ctx={};ctx.globalThis=ctx;vm.createContext(ctx);vm.runInContext(fs.readFileSync(process.argv[1],'utf8'),ctx);" \
           "console.log(JSON.stringify(Object.fromEntries(" + json.dumps(list(NAMES)) + ".map(n=>[n,ctx.PRESETS.get(n)]))))"
    out = subprocess.run(["node", "-e", code, path], capture_output=True, text=True, check=True).stdout
    got = json.loads(out)
    for v in got.values():
        v.pop("cn", None)   # the display name is Chinese; the repository's files are English
        v["HERO_TEXT"] = text_variant(v["HERO"], (PAPER, v["BG"]))   # the highlight as type (display numbers, labels): same hue, darker until 4.5:1
    return got


def main(argv):
    check = "--check" in argv
    args = [a for a in argv if not a.startswith("--")]
    text = json.dumps(presets(source(args[0] if args else None)), indent=1, ensure_ascii=False, sort_keys=True) + "\n"
    if check:
        have = open(OUT, encoding="utf-8").read()
        if have != text: print("color_presets.json differs from color-presets.js"); return 1
        return 0
    with open(OUT, "w", encoding="utf-8") as f: f.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
