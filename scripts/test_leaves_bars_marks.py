"""Self-test of the optional marks over a column page's placed bars (runtime/leaves_py/column.py bar_extras,
cl_bar_extras): reference lines at ledger-given values (hero.data.refs) and per-row projection ticks (hero.data.proj),
through run.py as layer 1 runs it, the bars bound external and placed by the bars node (test_leaf_placed.placed_lines).
Two data shapes, test-only values, ledger texts and names:
  - a Eurostat share shape: 27 members' renewable share at one year (a level page), the whole's level as a dashed line
    and a target as a solid one, a projection tick on the rows the ledger gives one;
  - a World Bank change shape: five economies' change in a per-capita value between two years (a change page, signed
    bars), the world's change as one dashed line.
Checks: every digit drawn is inside a marked ledger run; a line stands at its value on the bars' own scale; no line runs
through a name or a value (each line breaks where one stands across it); the labels stand under the bars inside the
picture, which grows by the label line only; a page that names neither mark is drawn as before (test_leaf_placed and
test_leaves_ledger hold it byte for byte); the refusals keep the marks' rules. A reference line and its label stand where
the core placed them (knobs.placed.bars.refs, as test_leaf_placed.placed_of issues them to the bars node): every piece
tagged data-line="ref-<k>", no line with a data-src or a data-ref (11-29: a line holds no text), the label at its placed x,
y and anchor; one placed and not named, named and not placed, or placed with
another label refuses. B2 (11-28, q6): a level page whose leader notes name the mean of the places drawn draws that mean.
With LEAF_SVG_DIR set, the themed svg of each shape is kept there.
Run: python3 -I -B scripts/test_leaves_bars_marks.py"""
import json
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
LEAVES = os.path.join(HERE, "..", "runtime", "leaves_py")
sys.path.insert(0, LEAVES)
sys.path.insert(0, HERE)
import wbkit as K  # noqa: E402
from wbkit import Refused  # noqa: E402
from test_leaf_placed import placed_lines  # noqa: E402
import column  # noqa: E402,F401  (registers the bars leaf's knobs)

BARS_SIZE = K.prod.KNOBS["bars"]["size"][0]   # the bars' label size (the knob's default), the size a reference line's label is set at

W = lambda t: [{"w": t}]
EU = ["SE", "FI", "DK", "LV", "EE", "PT", "AT", "LT", "HR", "RO", "SI", "EL", "ES", "FR", "DE", "BG", "IT", "CZ", "PL", "SK",
      "HU", "NL", "CY", "LU", "IE", "BE", "MT"]
EU_VALS = [62.8, 52.1, 44.9, 43.2, 41.5, 35.2, 34.1, 32.3, 29.3, 25.8, 25.0, 24.7, 24.6, 22.3, 21.9, 21.5, 19.6, 18.6, 17.0,
           16.8, 16.1, 16.6, 15.4, 14.4, 15.3, 14.3, 15.1]
EU_NAMES = dict(zip(EU, ["瑞典", "芬兰", "丹麦", "拉脱维亚", "爱沙尼亚", "葡萄牙", "奥地利", "立陶宛", "克罗地亚", "罗马尼亚", "斯洛文尼亚",
                         "希腊", "西班牙", "法国", "德国", "保加利亚", "意大利", "捷克", "波兰", "斯洛伐克", "匈牙利", "荷兰", "塞浦路斯",
                         "卢森堡", "爱尔兰", "比利时", "马耳他"]))  # test-only names
EU_PROJ = {"FR": 27.9, "DE": 30.5, "PL": 21.4, "BE": 19.8, "IE": 20.9}  # test-only projected levels, each off its row's texts


def eu_lines(refs=None, proj=None, extra_ledger=None, leaves=None):
    rows = [{"src": f"series:nrg_ind_ren/REN.{g}:2024:OBS_VALUE", "table": "nrg_ind_ren", "dims": {"nrg_bal": "REN", "geo": g},
             "time": "2024", "value": v} for g, v in zip(EU, EU_VALS)]
    ledger = {f"fact:val.{g}.n": f"{v:.1f}" for g, v in zip(EU, EU_VALS)}
    ledger.update({"period:nrg_ind_ren:2024": "2024", "fact:eu.n": "24.5", "fact:target_2030.n": "42.5"})
    ledger.update({f"fact:proj_{g.lower()}_2030.n": f"{v:.1f}" for g, v in EU_PROJ.items()})
    ledger.update(extra_ledger or {})
    data = {"chart": "bars", "by": "geo", "year": "2024", "family": "val", "ranked": EU, "marks": []}
    if refs is not None: data["refs"] = refs
    if proj is not None: data["proj"] = proj
    spec = {"title": "标题", "dek": "导语", "kicker": "栏目", "source": "nrg_ind_ren", "refs": ["nrg_ind_ren"],
            "tables": {"nrg_ind_ren": {"id": "nrg_ind_ren"}}, "facts": {"val": {"each": "geo", "table": "nrg_ind_ren", "time": "2024", "fmt": "pc"}},
            "fmts": {"pc": {"scale": 1, "dec": 1}, "time": {}}, "hero": {"unit": "单位：%", "data": data}}
    if leaves is not None: spec["hero"]["leaves"] = leaves
    return lines("ranked_bars", spec, rows, ledger, EU_NAMES)


def notes_naming(code, words):
    """The hero's leaves with one leader note at `code` saying `words` (word-table keys), as layer 1 gives them."""
    return {"leader_notes": {"notes": [{"name": code, "text": [{"word": w} for w in words]}]}}


def placed_refs(ls, fn):
    """The lines with the bars' placed refs passed through fn (the core's placed geometry, changed for a refusal)."""
    out = []
    for ln in ls:
        r = json.loads(ln)
        g = ((r.get("knobs") or {}).get("placed") or {}).get("bars")
        if g is not None:
            refs = fn(g.pop("refs", []))
            if refs: g["refs"] = refs
        out.append(json.dumps(r, ensure_ascii=False))
    return out


EU_REFS = [{"src": "fact:eu.n", "label": W("欧盟整体")}, {"src": "fact:target_2030.n", "label": W("目标"), "solid": True}]
EU_PROJ_DATA = {"of": {g: f"fact:proj_{g.lower()}_2030.n" for g in EU_PROJ}, "label": W("按近五年速度推到目标年（情景）")}

WB = ["IND", "CHN", "VNM", "IDN", "BRA"]
WB_ENDS = {"IND": (1.6, 2.7), "CHN": (8.0, 12.6), "VNM": (2.6, 4.3), "IDN": (3.3, 4.9), "BRA": (8.8, 8.6)}  # thousand USD, test-only
WB_NAMES = {"IND": "印度", "CHN": "中国", "VNM": "越南", "IDN": "印度尼西亚", "BRA": "巴西"}


def wb_lines(refs=None):
    rows = [{"src": f"series:NY.GDP.PCAP.KD@2/{g}:{t}:OBS_VALUE", "table": "NY.GDP.PCAP.KD@2", "dims": {"economy": g}, "time": t, "value": v}
            for g, (a, b) in WB_ENDS.items() for t, v in (("2015", a), ("2025", b))]
    by = sorted(WB, key=lambda g: WB_ENDS[g][0] - WB_ENDS[g][1])
    ledger = {f"fact:val.{g}": f"{b - a:+.1f} 千美元" for g, (a, b) in WB_ENDS.items()}
    ledger.update({"period:NY.GDP.PCAP.KD@2:2015": "2015", "period:NY.GDP.PCAP.KD@2:2025": "2025", "fact:wld_change.n": "1.9"})
    data = {"chart": "bars", "by": "economy", "t0": "2015", "year": "2025", "family": "val", "ranked": by, "marks": []}
    if refs is not None: data["refs"] = refs
    spec = {"title": "标题", "dek": "导语", "kicker": "栏目", "source": "wb", "refs": ["wb"], "tables": {"NY.GDP.PCAP.KD@2": {"id": "x"}},
            "facts": {"val": {"each": "economy", "table": "NY.GDP.PCAP.KD@2", "time": "2025", "fmt": "k"}},
            "fmts": {"k": {"scale": 1, "dec": 1}, "time": {}},
            "hero": {"unit": "单位：千美元", "style": {"bars": {"measure": "change"}}, "data": data}}
    return lines("change", spec, rows, ledger, WB_NAMES)


def lines(node, spec, rows, ledger, names):
    rows = rows + [{"src": k, "text": v} for k, v in ledger.items()]
    knobs = {"spec": spec, "labels": names}
    line = lambda **kv: json.dumps({"node": node, "panel": {"w": 1140, "h": 0, "frame": None}, "rows": rows, "knobs": knobs, **kv},
                                   ensure_ascii=False)
    raw = [line(phase="size"), line(layer="bars")]
    try: out = placed_lines(raw)
    except Refused: return raw  # a frame that refuses: the child says so on the bars' line
    if node != "change": return out
    fixed = []  # a change page's placed bars carry the core's axis, the zero line: a rise's left edge, a fall's right edge
    for ln in out:
        r = json.loads(ln); g = r["knobs"]["placed"]["bars"]
        m = next(it["mark"] for it in g["items"] if WB_ENDS[it["code"]][1] >= WB_ENDS[it["code"]][0])
        g["axis"] = {"x": m["x"]}
        for it in g["items"]: it["texts"][1]["src"] = f"fact:val.{it['code']}"  # a change prints with its unit (column.val_src)
        fixed.append(json.dumps(r, ensure_ascii=False))
    return fixed


def child(ls):
    out = subprocess.run([sys.executable, "-I", "-B", os.path.join(LEAVES, "run.py")], input="\n".join(ls) + "\n",
                         capture_output=True, text=True, check=True).stdout
    return [json.loads(l) for l in out.splitlines()]


def themed(svg, w, h):
    css = ("<style>svg{--accent:#c93f2b;--accent2:#5b6b73;--t-title:#292928;--t-dark:#1f1e1d;--t-body:#4d4d4d;--t-sec:#707070;--bar:#c9c9c9;--empty:#e5e5e5;--bg:#fff;--rule:#ececec;"
           + K.page_vars("#c93f2b") + "}</style>")
    return (f'<svg viewBox="0 0 {w} {h:.0f}" width="{w}" height="{h:.0f}" xmlns="http://www.w3.org/2000/svg">{css}'
            f"<rect width='{w}' height='{h}' fill='#fff'/><g font-family='PingFang SC,sans-serif'>{svg}</g></svg>")


def keep(name, svg, w, h):
    if os.environ.get("LEAF_SVG_DIR"):
        with open(os.path.join(os.environ["LEAF_SVG_DIR"], name), "w", encoding="utf-8") as fh:
            fh.write(themed(svg, w, h))


def digits_marked(svg):
    return not re.search(r"\d", re.sub(r"<(\w+)[^>]*data-src[^>]*>[^<]*</\1>|<[^>]*>", "", svg))


def ref_lines(svg, tag):
    """[(x, y1, y2)] of the line pieces drawn tagged data-line=tag (ref-<k>: the k-th reference line; proj-<code>: a row's
    projection tick)."""
    return [(float(m[1]), float(m[2]), float(m[3])) for m in
            re.finditer(r'<line x1="([^"]+)" x2="[^"]+" y1="([^"]+)" y2="([^"]+)"[^>]*data-line="' + re.escape(tag) + '"', svg)]


def no_marked_line(svg):
    """No line carries data-src or data-ref (11-29): the browser writes a self-closed line back as an open element, whose empty
    text the page check reads as a ledger entry or a table id it does not print."""
    return not re.search(r"<line [^>]*data-(src|ref)=", svg)


def bars_of(svg):
    """{x, w} of the bars in drawing order."""
    return [(float(m[1]), float(m[2])) for m in re.finditer(r'<rect x="([^"]+)" y="[^"]+" width="([^"]+)"', svg)]


class Marks(unittest.TestCase):
    def assert_off_texts(self, svg, texts, tag, size=None):
        size = size or BARS_SIZE
        for x, a, b in ref_lines(svg, tag):
            for t in texts:
                if t["y"] is None: continue
                w = len(t["text"]) * size  # a generous box: every char as wide as a CJK one
                x0, x1 = (t["x"] - w, t["x"]) if t["anchor"] == "end" else (t["x"], t["x"] + w)
                if t["anchor"] == "start" and x0 - 2 <= x <= x0 + K.tw(t["text"], size) * 1.06 + 4 or \
                        t["anchor"] == "end" and t["x"] - K.tw(t["text"], size) * 1.06 - 4 <= x <= t["x"] + 2:
                    self.assertFalse(a < t["y"] + size * 0.5 and t["y"] - size * 0.5 < b, f"{tag} runs through {t['text']!r}")

    def test_eu_level_page_with_two_references_and_projections(self):
        size, bars = child(eu_lines(EU_REFS, EU_PROJ_DATA))
        psize, plain = child(eu_lines())
        self.assertNotIn("refused", bars, bars.get("refused"))
        keep("bars_marks_eu.svg", bars["svg"], size["w"], size["h"])
        self.assertEqual(size["h"], psize["h"] + BARS_SIZE * 2)  # the label line only
        svg = bars["svg"]
        self.assertTrue(digits_marked(svg))
        self.assertTrue(no_marked_line(svg))
        self.assertTrue(svg.startswith(plain["svg"]))  # the bars themselves as before; the marks after them
        # a line at its value on the bars' scale: (x - zero) / value is a bar's width over its value
        (x0, w0) = bars_of(svg)[0]
        for tag, v in (("ref-0", 24.5), ("ref-1", 42.5)):   # fact:eu.n, fact:target_2030.n
            xs = {round(x, 1) for x, _, _ in ref_lines(svg, tag)}
            self.assertEqual(len(xs), 1)
            self.assertAlmostEqual((xs.pop() - x0) / v, w0 / EU_VALS[0], places=1)
        self.assertGreater(len(ref_lines(svg, "ref-0")), 1)  # broken where a value stands across it
        for tag in ("ref-0", "ref-1"): self.assert_off_texts(svg, bars["texts"], tag)
        self.assertIn('stroke-dasharray="4 3" data-line="ref-0"', svg)
        self.assertNotIn('stroke-dasharray="4 3" data-line="ref-1"', svg)
        ticks = [t for g in EU_PROJ for t in ref_lines(svg, f"proj-{g}")]
        self.assertEqual(len(ticks), len(EU_PROJ))
        labels = [t for t in bars["texts"] if t["src"] in ("fact:eu.n", "fact:target_2030.n")]
        self.assertEqual(len(labels), 2)
        self.assertTrue(all(0 <= t["x"] <= 1140 and t["y"] <= size["h"] for t in bars["texts"]))

    def test_wb_change_page_with_one_reference(self):
        size, bars = child(wb_lines([{"src": "fact:wld_change.n", "label": W("世界平均")}]))
        self.assertNotIn("refused", bars, bars.get("refused"))
        keep("bars_marks_wb.svg", bars["svg"], size["w"], size["h"])
        svg = bars["svg"]
        self.assertTrue(digits_marked(svg))
        self.assertTrue(no_marked_line(svg))
        self.assertEqual(len({x for x, _, _ in ref_lines(svg, "ref-0")}), 1)
        self.assert_off_texts(svg, bars["texts"], "ref-0")

    def test_the_lines_stand_where_the_core_placed_them(self):
        ls = eu_lines(EU_REFS)
        placed = json.loads(ls[1])["knobs"]["placed"]["bars"]["refs"]
        _, bars = child(ls)
        self.assertNotIn("refused", bars, bars.get("refused"))
        svg = bars["svg"]
        self.assertTrue(no_marked_line(svg))
        for k, (r, src) in enumerate(zip(placed, ("fact:eu.n", "fact:target_2030.n"))):
            pieces = re.findall(r'<line x1="([^"]+)" x2="([^"]+)" y1="([^"]+)" y2="([^"]+)"[^>]*' + f'data-line="ref-{k}"', svg)
            self.assertTrue(pieces, src)
            lo, hi = sorted((r["mark"]["y1"], r["mark"]["y2"]))
            for x1, x2, y1, y2 in pieces:
                self.assertEqual((x1, x2), (f"{r['mark']['x1']:.1f}",) * 2)
                self.assertTrue(lo - 0.05 <= float(y1) <= float(y2) <= hi + 0.05)
            t = r["texts"][0]
            self.assertIn(f'<text x="{t["x"]:.1f}" y="{t["y"]:.1f}" font-size="{BARS_SIZE:g}" text-anchor="{t["anchor"]}"', svg)
        # the labels after every name and value, in the placed order
        self.assertEqual([t["src"] for t in bars["texts"][-2:]], ["fact:eu.n", "fact:target_2030.n"])

        def refused(ls):
            got = child(ls)[1]
            self.assertIn("refused", got, "drawn, not refused")
            return " ".join(got["refused"])
        self.assertIn("the core placed 0", refused(placed_refs(eu_lines(EU_REFS), lambda r: [])))
        self.assertIn("the core placed 1", refused(placed_refs(eu_lines(EU_REFS), lambda r: r[:1])))
        self.assertIn("hero.data names 0 reference lines and the core placed 2", refused(placed_refs(eu_lines(), lambda r: json.loads(ls[1])["knobs"]["placed"]["bars"]["refs"])))
        swapped = lambda r: [{**r[0], "texts": [{**r[0]["texts"][0], "src": W("别的") + [{"w": " "}, {"src": "fact:eu.n"}]}]}, r[1]]
        self.assertIn("is not the line hero.data names (fact:eu.n)", refused(placed_refs(eu_lines(EU_REFS), swapped)))

    def test_a_note_naming_the_mean_draws_the_mean_line(self):
        # B2 (11-28, q6): a level page whose leader notes set a place against the mean of the places drawn ("average of those shown") names that
        # mean as a dashed reference line labelled "average of those shown", placed by the core at its value on the bars' scale; notes that
        # name no mean, a page that names its own refs, or a change page name none. Two shapes: the EU share level page and
        # the WB change page
        mean = sum(EU_VALS) / len(EU_VALS)
        led = {"fact:mean.n": f"{mean:.1f}"}
        size, bars = child(eu_lines(extra_ledger=led, leaves=notes_naming(EU[0], ["column.note.x_mean"])))
        psize, plain = child(eu_lines(extra_ledger=led, leaves=notes_naming(EU[0], ["column.note.hi"])))
        self.assertNotIn("refused", bars, bars.get("refused"))
        keep("bars_mean_line.svg", bars["svg"], size["w"], size["h"])
        svg = bars["svg"]
        self.assertTrue(digits_marked(svg))
        self.assertTrue(svg.startswith(plain["svg"]))
        self.assertEqual(size["h"], psize["h"] + BARS_SIZE * 2)
        (x0, w0) = bars_of(svg)[0]
        xs = {round(x, 1) for x, _, _ in ref_lines(svg, "ref-0")}
        self.assertEqual(len(xs), 1)
        self.assertAlmostEqual((xs.pop() - x0) / float(f"{mean:.1f}"), w0 / EU_VALS[0], places=1)
        self.assertIn('stroke-dasharray="4 3" data-line="ref-0" data-role="ref"/>', svg)
        self.assertTrue(no_marked_line(svg))
        self.assertTrue(any(t["src"] == "fact:mean.n" for t in bars["texts"]))
        self.assertIn(K.WD.WORDS["column.ref.mean"], json.dumps(bars, ensure_ascii=False))
        # notes naming no mean; a page with its own refs (only those drawn); a change page: no mean line
        self.assertEqual(ref_lines(plain["svg"], "ref-0"), [])
        _, b3 = child(eu_lines(EU_REFS, extra_ledger=led, leaves=notes_naming(EU[0], ["column.note.x_mean"])))
        self.assertNotIn("refused", b3, b3.get("refused"))
        self.assertEqual(ref_lines(b3["svg"], "ref-2"), [])   # its two lines (fact:eu.n, fact:target_2030.n), no third
        self.assertFalse(any(t["src"] == "fact:mean.n" for t in b3["texts"]))
        self.assertTrue(ref_lines(b3["svg"], "ref-0"))
        wb = []
        for ln in wb_lines():
            r = json.loads(ln); r["rows"].append({"src": "fact:mean.n", "text": "1.9"})
            r["knobs"]["spec"]["hero"]["leaves"] = notes_naming("CHN", ["column.note.x_mean"])
            wb.append(json.dumps(r, ensure_ascii=False))
        _, b4 = child(wb)
        self.assertNotIn("refused", b4, b4.get("refused"))
        self.assertEqual(ref_lines(b4["svg"], "ref-0"), [])

    def test_its_rules(self):
        def refused(ls):
            got = child(ls)[1]
            self.assertIn("refused", got, "drawn, not refused")
            return " ".join(got["refused"])
        self.assertIn("one to 2", refused(eu_lines(EU_REFS + EU_REFS[:1])))
        self.assertIn("no ledger entry", refused(eu_lines([{"label": W("欧盟整体")}])))
        self.assertIn("not in the request's ledger", refused(eu_lines([{"src": "fact:none.n", "label": W("欧盟整体")}])))
        self.assertIn("no bare number", refused(eu_lines(EU_REFS, extra_ledger={"fact:eu.n": "24.5%"})))
        self.assertIn("off the bars' span", refused(eu_lines([{"src": "fact:big.n", "label": W("上限")}], extra_ledger={"fact:big.n": "99"})))
        self.assertIn("digit", refused(eu_lines([{"src": "fact:eu.n", "label": W("欧盟27国")}])))
        self.assertIn("scale", refused(eu_lines([{"src": "fact:eu.n", "label": W("欧盟整体"), "scale": 0}])))
        self.assertIn("no place the page ranks", refused(eu_lines(proj={"of": {"XX": "fact:eu.n"}, "label": W("推算")})))
        self.assertIn("no row's projection", refused(eu_lines(proj={"of": {}, "label": W("推算")})))
        self.assertIn("falls on its row's name or value",
                      refused(eu_lines(proj={"of": {"SE": "fact:p.n"}, "label": W("推算")}, extra_ledger={"fact:p.n": "64.0"})))
        # two reference lines whose labels would meet are no longer refused (9d0c2ff9): the node splits the labels
        # to the two sides of their lines (the lower value's label ends at its line, the other starts at its line)
        _, two = child(eu_lines([{"src": "fact:eu.n", "label": W("欧盟整体")},
                                 {"src": "fact:e2.n", "label": W("另一条")}], extra_ledger={"fact:e2.n": "25.5"}))
        self.assertNotIn("refused", two, two.get("refused"))
        a, b = [t for t in two["texts"] if t["src"] in ("fact:eu.n", "fact:e2.n") and t["baseline"] == ""]
        self.assertEqual((a["anchor"], b["anchor"]), ("end", "start"))
        self.assertLess(a["x"], b["x"])


# The next_run column shape (src/next_run.rs SDG_CSV: four places, the highest's note naming the mean), test-only names.
SDG = ["SE", "DE", "FR", "BE"]
SDG_VALS = [65.4, 30.25, 20.0, 14.9]
SDG_NAMES = dict(zip(SDG, ["瑞典", "德国", "法国", "比利时"]))


def sdg_lines(leaves):
    rows = [{"src": f"series:sdg/PC.{g}:2025:OBS_VALUE", "table": "sdg", "dims": {"unit": "PC", "geo": g}, "time": "2025", "value": v}
            for g, v in zip(SDG, SDG_VALS)]
    ledger = {f"fact:val.{g}.n": f"{v:.1f}" for g, v in zip(SDG, SDG_VALS)}
    ledger.update({"period:sdg:2025": "2025", "fact:mean.n": f"{sum(SDG_VALS) / len(SDG_VALS):.1f}"})
    data = {"chart": "bars", "by": "geo", "year": "2025", "family": "val", "ranked": SDG, "marks": []}
    spec = {"title": "标题", "dek": "导语", "kicker": "栏目", "source": "sdg", "refs": ["sdg"], "tables": {"sdg": {"id": "sdg"}},
            "facts": {"val": {"each": "geo", "table": "sdg", "time": "2025", "fmt": "pc"}},
            "fmts": {"pc": {"scale": 1, "dec": 1}, "time": {}}, "hero": {"unit": "单位：%", "data": data, "leaves": leaves}}
    return lines("ranked_bars", spec, rows, ledger, SDG_NAMES)


def tag_attr(tag, name):
    m = re.search(f' {name}="([^"]*)"', tag)
    return m.group(1) if m else None


def drawn_check(page, placed):
    """src/next_visual.rs drawn_checked on a bars layer, ported: in the layer's group (no group nested) one rect per placed
    item at its mark, one text per placed text (the items' texts, then the placed refs' labels) at its x, y with its anchor,
    each number as printed (one decimal); each line tagged data-line="ref-<k>" on its placed line (x1, x2 at its x, y within its span),
    every placed line drawn; the counts strict. The failures, in the check's order."""
    body = page[page.index('data-layer="bars"'):]
    body = body[:body.index("</g>")]
    if "<g" in body: return ["a group nested in it"]
    tags = lambda el: [body[m.start():body.index(">", m.start())] for m in re.finditer(f"<{el} ", body)]
    pr = lambda v: None if v is None else f"{float(v):.1f}"
    rects, texts, refs = tags("rect"), tags("text"), placed.get("refs") or []
    want = [t for it in placed["items"] + refs for t in it["texts"]]
    fails = []
    for i, it in enumerate(placed["items"]):
        r = rects[i] if i < len(rects) else ""
        for a, k in (("x", "x"), ("y", "y"), ("width", "w"), ("height", "h")):
            if tag_attr(r, a) is None or pr(tag_attr(r, a)) != pr(it["mark"][k]): fails.append(f"item {i} rect {a}")
    for j, t in enumerate(want):
        x = texts[j] if j < len(texts) else ""
        for a in ("x", "y"):
            got = tag_attr(x, a) if x else None
            if got is None or pr(got) != pr(t[a]): fails.append(f"text {j} {a}: drawn {got}, placed {pr(t[a])}")
        if not x or (tag_attr(x, "text-anchor") or "start") != t["anchor"]: fails.append(f"text {j} anchor")
    drawn = [False] * len(refs)
    for j, ln in enumerate(tags("line")):
        k = tag_attr(ln, "data-line")
        if k is None or not k.startswith("ref-"): continue
        k = k[len("ref-"):]
        if not k.isdigit() or int(k) >= len(refs): fails.append(f"line {j}: data-line ref-{k} names no placed line"); continue
        k = int(k); drawn[k] = True; m = refs[k]["mark"]; lo, hi = sorted((m["y1"], m["y2"]))
        fails += [f"reference {k} line {j} {a}" for a in ("x1", "x2") if pr(tag_attr(ln, a)) != pr(m[a])]
        fails += [f"reference {k} line {j} {a}" for a in ("y1", "y2") if not lo - 0.05 <= float(tag_attr(ln, a)) <= hi + 0.05]
    fails += [f"reference {k}: no line drawn" for k, d in enumerate(drawn) if not d]
    if len(rects) != len(placed["items"]): fails.append(f"{len(rects)} rects drawn, {len(placed['items'])} placed")
    if len(texts) != len(want): fails.append(f"{len(texts)} texts drawn, {len(want)} placed")
    return fails


def drawn_texts(svg):
    """src/next_leaf.rs drawn_texts, ported: each <text> as (its data-src, or its inner elements' joined by "+"; its words)."""
    import html as h
    return sorted((tag_attr(m.group(1), "data-src") if tag_attr(m.group(1), "data-src") is not None
                   else "+".join(re.findall(r'data-src="([^"]*)"', m.group(2))), h.unescape(re.sub(r"<[^>]*>", "", m.group(2))))
                  for m in re.finditer(r"<text([^>]*)>(.*?)</text>", svg, re.S))


class DrawnAsPlaced(unittest.TestCase):
    """11-28 (refl): the bars layer the leaf draws with the core's placed reference lines passes the core's two checks on it,
    ported: the drawn check (every placed text, the reference labels after the items' texts, at the placed x, y and anchor;
    every placed line drawn tagged data-line="ref-<k>" on it) and next_leaf take's (the texts drawn are the texts reported). Three
    shapes: the EU level page whose note names the mean (one dashed line), the EU page naming two lines (one solid), and the
    next_run column shape (four places, the highest's note naming the mean: the shape whose label went undrawn by the twin)."""

    def held(self, ls, n_refs):
        placed = json.loads(ls[1])["knobs"]["placed"]["bars"]
        self.assertEqual(len(placed.get("refs") or []), n_refs)
        _, bars = child(ls)
        self.assertNotIn("refused", bars, bars.get("refused"))
        page = f'<svg><g data-layer="bars">{bars["svg"]}</g></svg>'
        self.assertEqual(drawn_check(page, placed), [])
        self.assertTrue(no_marked_line(bars["svg"]))
        self.assertEqual(drawn_texts(bars["svg"]), sorted((t["src"], t["text"]) for t in bars["texts"]))
        return page, placed, bars

    def test_each_shape_draws_its_placed_lines_and_labels(self):
        mean = {"fact:mean.n": f"{sum(EU_VALS) / len(EU_VALS):.1f}"}
        self.held(eu_lines(extra_ledger=mean, leaves=notes_naming(EU[0], ["column.note.x_mean"])), 1)
        self.held(eu_lines(EU_REFS), 2)
        page, placed, bars = self.held(sdg_lines(notes_naming("SE", ["column.note.x_mean"])), 1)
        t = placed["refs"][0]["texts"][0]
        self.assertEqual(bars["texts"][-1]["src"], "fact:mean.n")
        self.assertEqual((round(bars["texts"][-1]["x"], 1), bars["texts"][-1]["anchor"]), (round(t["x"], 1), t["anchor"]))
        # with no mean note there is no line on either side, and the page as before
        self.held(sdg_lines(notes_naming("SE", ["column.note.hi"])), 0)

    def test_the_port_refuses_a_label_or_a_line_left_undrawn(self):
        page, placed, _ = self.held(sdg_lines(notes_naming("SE", ["column.note.x_mean"])), 1)
        n = sum(len(it["texts"]) for it in placed["items"])
        unlabelled = re.sub(r'<text [^>]*><tspan [^>]*>图中平均.*?</text>', "", page)
        self.assertNotEqual(unlabelled, page)
        self.assertEqual(drawn_check(unlabelled, placed)[0], f"text {n} x: drawn None, placed {placed['refs'][0]['texts'][0]['x']:.1f}")
        self.assertIn("reference 0: no line drawn", drawn_check(re.sub(r'<line [^>]*data-line="ref-0"[^>]*/>', "", page), placed))
        # the old piece (data-src, data-ref on the line) is no reference line to the check
        old = re.sub(r'data-line="ref-0"[^>]*/>', 'data-src="fact:mean.n" data-ref="0"/>', page)
        self.assertNotEqual(old, page)
        self.assertIn("reference 0: no line drawn", drawn_check(old, placed))
        moved = page.replace(f'x="{placed["refs"][0]["texts"][0]["x"]:.1f}"', 'x="1.0"', 1)
        self.assertTrue(any(f.startswith(f"text {n} x") for f in drawn_check(moved, placed)))


if __name__ == "__main__":
    unittest.main()
