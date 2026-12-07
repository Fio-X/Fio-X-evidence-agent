"""Self-test of the sankey leaf (runtime/leaves_py/sankey.py) and of the flow page (run.py MAIN: a column frame page whose main
layer is the sankey) on the archived Eurostat nrg_bal_s, Germany 2024, KTOE (scripts/fixtures/data_prepare/nrg_bal_s_DE_2024.tsv:
final energy consumption by fuel and by sector). Test-only ledger texts, names and merges (layer 1 writes the real ones: it picks
the nodes under min_share, sums them into the ledger and names them in other_<side>.members).
Checks: sector totals = the final-consumption total = the fuels' sum (the table's own conservation); the leaf draws the picture with
every digit inside a marked ledger run; the given members merge and are named under the picture; the unit is written once; every
label is at least 11 px; the refusals keep the leaf's rules (a node total that does not match its flows, a merged series that is
not the members' sum, an other node of fewer than two members, a member twice or unknown, a negative flow, a code on both sides, a
node with no text, a highlight that is no drawn code, a knob off its range); the flow page sizes its panel by the drawn sankey and
lays it out across the column page with the year line and the footer, and refuses leader notes. With LEAF_SVG_DIR set, the themed
svg is kept there. Run: python3 -I -B scripts/test_leaves_sankey.py"""
import copy
import csv
import json
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
LEAVES = os.path.join(HERE, "..", "runtime", "leaves_py")
sys.path.insert(0, LEAVES)
import prod  # noqa: E402
import run  # noqa: E402
import sankey  # noqa: E402
import wbkit as K  # noqa: E402
from wbkit import Refused  # noqa: E402

W = lambda t: [{"w": t}]
fmt = lambda v: f"{v:,.0f}"
SECTORS = ["FC_IND_E", "FC_TRA_E", "FC_OTH_CP_E", "FC_OTH_HH_E", "FC_OTH_AF_E", "FC_OTH_FISH_E", "FC_OTH_NSP_E"]
NAMES = {  # test-only names (the reviewed names come from the first layer's name rows)
    "O4000XBIO": "石油及石油产品", "G3000": "天然气", "E7000": "电力", "RA000": "可再生能源和生物燃料", "H8000": "区域供热",
    "C0000X0350-0370": "硬煤", "C0350-0370": "褐煤", "W6100_6220": "非可再生废物", "P1000": "泥炭", "S2000": "油页岩", "N900H": "核热",
    "FC_IND_E": "工业", "FC_TRA_E": "交通运输", "FC_OTH_CP_E": "商业和公共服务", "FC_OTH_HH_E": "居民家庭",
    "FC_OTH_AF_E": "农林业", "FC_OTH_FISH_E": "渔业", "FC_OTH_NSP_E": "其他未列明"}


def load():
    tab = {}
    path = os.path.join(HERE, "fixtures", "data_prepare", "nrg_bal_s_DE_2024.tsv")
    for r in csv.DictReader((l for l in open(path, encoding="utf-8") if not l.startswith("#")), delimiter="\t"):
        tab[(r["nrg_bal"], r["siec"])] = float(r["value"])
    return tab


TAB = load()
FUELS = sorted({s for (b, s) in TAB if b == "FC_E" and s != "TOTAL"})
SHARE = prod.KNOBS["sankey"]["min_share"][0]


def series(key, v):
    return {"src": f"series:T/{key}:2024:OBS_VALUE", "table": "T", "dims": {"k": key}, "time": "2024", "value": v}


def build():
    """rows (series cells and test ledger texts) and the spec for the picture as the first layer would write them: the nodes
    under min_share merged when two or more of a column qualify, their sum a series and a ledger text, their codes the members."""
    rows, flows, node_text, totals = [], [], {}, {"source": {}, "target": {}}
    for b in SECTORS:
        for s in FUELS:
            v = TAB.get((b, s), 0.0)
            if v > 0:
                key = f"{s}.{b}"; rows.append(series(key, v)); flows.append(dict(source=s, target=b, value=f"series:T/{key}:2024:OBS_VALUE"))
    by_s, by_t = {}, {}
    for r in flows:
        v = [x for x in rows if x["src"] == r["value"]][0]["value"]; by_s[r["source"]] = by_s.get(r["source"], 0) + v; by_t[r["target"]] = by_t.get(r["target"], 0) + v
    for code, v in {**by_s, **by_t}.items(): rows.append({"src": f"fact:n.{code}", "text": fmt(v)}); node_text[code] = f"fact:n.{code}"
    for s in by_s:  # the reported total of a fuel: the table's FC_E row of that fuel
        rows.append(series(f"tot.{s}", TAB[("FC_E", s)])); totals["source"][s] = f"series:T/tot.{s}:2024:OBS_VALUE"
    for b in by_t:  # the reported total of a sector: its TOTAL row
        rows.append(series(f"tot.{b}", TAB[(b, "TOTAL")])); totals["target"][b] = f"series:T/tot.{b}:2024:OBS_VALUE"
    rows.append(series("all", TAB[("FC_E", "TOTAL")])); totals["all"] = "series:T/all:2024:OBS_VALUE"
    grand = sum(by_s.values())
    small_s = sorted(c for c, v in by_s.items() if v / grand < SHARE); small_t = sorted(c for c, v in by_t.items() if v / grand < SHARE)
    data = dict(title=W("德国最终能源消费：从燃料到部门"), unit=W("千吨油当量"), flows=flows, node_text=node_text, totals=totals,
                footnote=W("各项之和与合计的差来自四舍五入。"))
    for side, small, col in (("source", small_s, by_s), ("target", small_t, by_t)):
        if len(small) >= 2:
            sv = sum(col[c] for c in small); rows += [series(f"other.{side}", sv), {"src": f"fact:o.{side}", "text": fmt(sv)}]
            data[f"other_{side}"] = dict(name=W("其他燃料" if side == "source" else "其他部门"), members=list(small),
                                         value=f"series:T/other.{side}:2024:OBS_VALUE", value_text=f"fact:o.{side}",
                                         members_head=W("其他燃料包括：" if side == "source" else "其他部门包括："))
    return rows, data, by_s, by_t, small_s, small_t


ROWS, DATA, BY_S, BY_T, SMALL_S, SMALL_T = build()


def small_shape(merge=False):
    """(rows, data, names) of a test-only flow picture: three sources into three uses (merge: four uses, the two smallest merged into an
    other node with no amount, its share of the uses as share_text), every band's share of its source a test fact (fact:fs.<s>.<t>)."""
    vals = {("A", "U"): 50.0, ("A", "V"): 30.0, ("A", "W"): 20.0, ("B", "U"): 20.0, ("B", "V"): 25.0, ("B", "W"): 15.0,
            ("C", "U"): 10.0, ("C", "V"): 12.0, ("C", "W"): 8.0}
    if merge: vals.update({("A", "X"): 6.0, ("B", "X"): 4.0, ("C", "X"): 2.0})
    names = {"A": "煤炭", "B": "天然气", "C": "风电", "U": "工业", "V": "交通", "W": "居民", "X": "农业"}
    rows, flows, by_s, by_t = [], [], {}, {}
    for (sc, tc), v in vals.items():
        rows.append(series(f"s.{sc}.{tc}", v)); flows.append(dict(source=sc, target=tc, value=f"series:T/s.{sc}.{tc}:2024:OBS_VALUE"))
        by_s[sc] = by_s.get(sc, 0) + v; by_t[tc] = by_t.get(tc, 0) + v
    small = ["W", "X"] if merge else []
    data = dict(title=W("测试：从来源到用途"), unit=W("万吨"), flows=flows, node_text={}, flow_share={})
    for c, v in {**by_s, **by_t}.items():
        if c in small: continue
        rows.append({"src": f"fact:n.{c}", "text": fmt(v)}); data["node_text"][c] = f"fact:n.{c}"
    for (sc, tc), v in vals.items():
        if tc in small: continue
        rows.append({"src": f"fact:fs.{sc}.{tc}", "text": f"{round(100 * v / by_s[sc])}%"}); data["flow_share"][f"{sc}>{tc}"] = f"fact:fs.{sc}.{tc}"
    if merge:
        rows.append({"src": "fact:osh.target", "text": f"{round(100 * sum(by_t[c] for c in small) / sum(by_t.values()))}%"})
        data["other_target"] = dict(name=W("其他用途"), members=small, share_text="fact:osh.target", members_head=W("其他用途包括："))
    return rows, data, names


def hero(data, **style):
    return {"data": data, "style": {"sankey": style}}


def draw(h, rows=ROWS):
    K.setup(rows, NAMES, run.tables)
    return sankey.draw(h)


def check_svg(svg):
    got, bad = run.drawn(svg)
    errs = [f"bad={bad}"] * bool(bad) + ["no texts"] * (not got)
    errs += [f"text {g['text']!r} holds a digit and names no src" for g in got if not g["src"] and re.search(r"[0-9０-９]", g["text"])]
    words = re.sub(r"<[^>]+>", "", re.sub(r'<tspan data-src="[^"]*">[^<]*</tspan>', "", svg))
    errs += [f"a digit outside a marked ledger run: {words[:80]!r}"] * bool(re.search(r"[0-9０-９]", words))
    return errs


def self_small(svg):
    """[(flow key, '')] of the bands drawn faint in the svg (FAINT_FILL)."""
    return [(m, "") for m in re.findall(rf'fill="{sankey.FAINT_FILL}"[^>]*data-flow="([^"]*)"', svg)]


def themed(svg, w, h):
    css = ("<style>svg{--accent:#c93f2b;--t-title:#292928;--t-dark:#1f1e1d;--t-body:#4d4d4d;--t-sec:#707070;--bar:#c9c9c9;--empty:#e5e5e5;--bg:#fff;"
           + K.page_vars("#c93f2b") + "}</style>")
    return svg.replace(">", f">{css}<rect width='{w}' height='{h}' fill='#fff'/>", 1)


class TableConservation(unittest.TestCase):
    """The archived table's own identity, independent of the leaf: sectors = FC_E = fuels (rounding 0.001 per cell)."""
    def test_sector_sum_equals_final_consumption_equals_fuel_sum(self):
        fc = TAB[("FC_E", "TOTAL")]
        sectors = sum(TAB[(b, "TOTAL")] for b in SECTORS); fuels = sum(TAB[("FC_E", s)] for s in FUELS)
        cells = sum(v for (b, s), v in TAB.items() if b in SECTORS and s != "TOTAL")
        for name, v in (("sectors", sectors), ("fuels", fuels), ("cells", cells)):
            self.assertLess(abs(v - fc), 1e-5 * fc, f"{name} {v} vs FC_E {fc}")


class Picture(unittest.TestCase):
    def setUp(self):
        self.svg, self.w, self.h = draw(hero(DATA))

    def test_draws_and_every_digit_is_a_marked_ledger_run(self):
        self.assertEqual(check_svg(self.svg), [])
        if os.environ.get("LEAF_SVG_DIR"):
            os.makedirs(os.environ["LEAF_SVG_DIR"], exist_ok=True)
            with open(os.path.join(os.environ["LEAF_SVG_DIR"], "sankey-nrg_bal_s-DE-2024.svg"), "w", encoding="utf-8") as f:
                f.write(themed(self.svg, self.w, self.h))

    def test_the_given_members_merge_and_are_named_under_the_picture(self):
        self.assertTrue(len(SMALL_S) >= 2 and len(SMALL_T) >= 2, (SMALL_S, SMALL_T))
        got, _ = run.drawn(self.svg)
        texts = " ".join(g["text"] for g in got)
        for c in SMALL_S + SMALL_T: self.assertIn(NAMES[c], texts, f"the merged member {c} is not named")
        self.assertIn("其他燃料", texts); self.assertIn("其他部门", texts)
        self.assertEqual(self.svg.count('data-flow="'), len(set((("_other" if s in SMALL_S else s), ("_other" if t in SMALL_T else t))
                                                                  for s, t in [(r["source"], r["target"]) for r in DATA["flows"]])))
        self.assertEqual(self.svg.count("<rect"), len(BY_S) - len(SMALL_S) + 1 + len(BY_T) - len(SMALL_T) + 1)

    def test_the_leaf_merges_nothing_itself_whatever_min_share_says(self):
        for share in (0, 0.2):
            self.assertEqual(draw(hero(DATA, min_share=share))[0], self.svg, share)
        sources = {k: v for k, v in DATA.items() if k != "other_source"}  # the fuels unmerged (the tiny sectors' labels would overlap)
        for share in (0, 0.2):
            svg, _, _ = draw(hero(sources, min_share=share, height=900))
            self.assertEqual(check_svg(svg), [])
            self.assertEqual(svg.count("<rect"), len(BY_S) + len(BY_T) - len(SMALL_T) + 1, share)
            self.assertNotIn("其他燃料", " ".join(g["text"] for g in run.drawn(svg)[0]))

    def test_the_unit_is_written_once_and_every_label_is_at_least_11px(self):
        got, _ = run.drawn(self.svg)
        self.assertEqual(sum(g["text"].count("千吨油当量") for g in got), 1)
        sizes = [float(x) for x in re.findall(r'font-size="([\d.]+)"', self.svg)]
        self.assertTrue(sizes and min(sizes) >= 11, sizes)

    def test_highlight_draws_one_codes_bands_in_the_accent(self):
        # with no finding (knob finding=none) layer 1's highlight is the accent, as before the finding came in
        svg, _, _ = draw(hero(DATA, highlight="G3000", finding="none"))
        self.assertEqual(check_svg(svg), [])
        n = len(re.findall(r'data-flow="G3000>[^"]*"', svg))
        small = [k for k, v in self_small(svg) if k.startswith("G3000>")]
        self.assertGreater(n - len(small), 0)
        self.assertEqual(len(re.findall(rf'<path [^>]*fill="{re.escape(sankey.ACCENT_BAND)}"[^>]*data-flow="G3000>', svg)), n - len(small))
        self.assertNotIn("data-notes", svg)
        # with a finding the accent is its subject: a highlight naming another node refuses, naming the subject draws alike
        with self.assertRaisesRegex(Refused, "is not the finding's subject"):
            draw(hero(DATA, highlight="G3000"))
        self.assertEqual(draw(hero(DATA, highlight="O4000XBIO"))[0], self.svg)

    def test_the_accents_small_bands_are_faint_unlabelled_and_named_under_the_picture(self):
        # B1 (q2 1128, stand-in: thin red ribbons crossing the page): a band of the accent's node under SMALL_BAND of that node
        # is faint grey, not the accent, and its other ends are named under the picture after sankey.small.<side>; the nodes
        # keep their heights (the geometry, so every checked total, is unchanged). Two shapes: a source's outgoing bands
        # (gas into sectors) and a target's incoming bands (transport from fuels)
        for code, side, far in (("G3000", "source", "target"), ("FC_TRA_E", "target", "source")):
            keep = sankey.SMALL_BAND; sankey.SMALL_BAND = 0  # the picture with no small band, for the node bars below
            try: plain, _, _ = draw(hero(DATA, highlight=code, finding="none"))
            finally: sankey.SMALL_BAND = keep
            self.assertNotEqual(plain, draw(hero(DATA, highlight=code, finding="none"))[0])
            svg, _, _ = draw(hero(DATA, highlight=code, finding="none"))
            self.assertEqual(check_svg(svg), [])
            f = sankey.Frame(hero(DATA, highlight=code, finding="none"))
            whole = dict(f.src_nodes + f.tgt_nodes)[code]
            want = sorted(k for k, v in f.cells.items() if code in k and v < sankey.SMALL_BAND * whole)
            self.assertTrue(want, code)
            self.assertEqual(sorted(k for k, _ in f.small), want)
            for sc, tc in want:
                band = re.search(rf'<path [^>]*data-flow="{re.escape(sc)}>{re.escape(tc)}"/>', svg).group(0)
                self.assertIn(f'fill="{sankey.FAINT_FILL}"', band)
                self.assertNotIn("--accent", band)
            got, _ = run.drawn(svg)
            line = [g["text"] for g in got if g["text"].startswith(NAMES[code] + K.WD.WORDS[f"sankey.small.{side}"].split("}", 1)[1])]
            self.assertEqual(len(line), 1, [g["text"] for g in got])
            ends = [(tc if far == "target" else sc) for sc, tc in want]
            for e in ends:
                nm = NAMES.get(e) or {"_other": "其他燃料" if far == "source" else "其他部门"}[e]
                self.assertIn(nm, line[0])
            # the node bars stand where they stood: only the bands' colour changed
            rects = lambda s_: re.findall(r'<rect x="[^"]*" y="[^"]*" width="[^"]*" height="[^"]*"', s_)
            self.assertEqual(rects(svg), rects(plain))

    def test_a_catch_all_source_s_bands_say_the_other_sources_never_of_the_others(self):
        # q2 1129 ("29% of Other": a band of the source named Other read as a share of nothing in particular): the sources the data names
        # in rest_source label their bands with sankey.share.of_rest, every other source as before; a rest_source that is no source
        # refuses. Two shapes: the fuels into sectors and the small test-only shape
        rows = list(ROWS); fs = {}
        for (sc, tc), v in sankey.Frame(hero(DATA)).cells.items():
            if "_other" in (sc, tc): continue
            rows.append({"src": f"fact:fs.{sc}.{tc}", "text": f"{round(100 * v / BY_S[sc])}%"}); fs[f"{sc}>{tc}"] = f"fact:fs.{sc}.{tc}"
        srows, sdata, snames = small_shape()
        rest_w = K.WD.WORDS["sankey.share.of_rest"].split("{")[0]
        for data, rws, names in (({**DATA, "flow_share": fs}, rows, NAMES), (sdata, srows, snames)):
            K.setup(rws, names, run.tables)
            labelled = lambda svg: {m for m in re.findall(r'data-src="fact:fs\.([^".]+)\.', svg)}
            plain = sankey.draw(hero(data, finding="none"))[0]
            rest = sorted(labelled(plain))[0]   # a source whose bands carry labels
            svg = sankey.draw(hero({**data, "rest_source": [rest]}, finding="none"))[0]
            self.assertEqual(check_svg(svg), [])
            texts = [re.sub(r"<[^>]+>", "", t) for t in re.findall(r'<text [^>]*>((?:(?!</text>).)*data-src="fact:fs\.(?:(?!</text>).)*)</text>', svg)]
            ours = [t for t, src in zip(texts, re.findall(r'<text [^>]*>(?:(?!</text>).)*data-src="fact:fs\.([^".]+)\.', svg)) if src == rest]
            self.assertTrue(ours and all(t.startswith(rest_w) for t in ours), texts)
            self.assertTrue(all(not t.startswith(rest_w) for t, src in zip(texts, re.findall(r'<text [^>]*>(?:(?!</text>).)*data-src="fact:fs\.([^".]+)\.', svg)) if src != rest), texts)
            with self.assertRaises(sankey.Refused): sankey.draw(hero({**data, "rest_source": ["NOPE"]}, finding="none"))

    def test_every_share_label_names_its_source_and_stands_at_its_destination(self):
        # q2 1129 (image review: "crossing pale grey ribbons carry bare percentages (43%, 37%, 18%) with no destination"): every
        # band label reads "N% of <source>" and stands inside its band at the destination end, right-aligned 4 px off the node it
        # reaches, within that node's span; none is bare, none at the source end. Two shapes: the fuels into sectors (no accent,
        # and with an accent) and a small test-only shape of three sources and three uses
        rows = list(ROWS); fs = {}
        for (sc, tc), v in sankey.Frame(hero(DATA)).cells.items():
            if "_other" in (sc, tc): continue
            whole = BY_S[sc]
            rows.append({"src": f"fact:fs.{sc}.{tc}", "text": f"{round(100 * v / whole)}%"}); fs[f"{sc}>{tc}"] = f"fact:fs.{sc}.{tc}"
        srows, sdata, snames = small_shape()
        for data, rws, names, style in (({**DATA, "flow_share": fs}, rows, NAMES, dict(finding="none")), ({**DATA, "flow_share": fs}, rows, NAMES, dict()),
                                         (sdata, srows, snames, dict(finding="none"))):
            K.setup(rws, names, run.tables); svg, _, _ = sankey.draw(hero(data, **style))
            self.assertEqual(check_svg(svg), [])
            nodes = [(float(m[0]), float(m[1]), float(m[1]) + float(m[2])) for m in re.findall(r'<rect x="([\d.]+)" y="([\d.]+)" width="\d+" height="([\d.]+)"', svg)]
            x_tgt = max(x for x, _, _ in nodes)
            spans = [(y0, y1) for x, y0, y1 in nodes if x == x_tgt]
            labels = re.findall(r'<text x="([\d.]+)" y="([\d.]+)" font-size="[\d.]+" text-anchor="(\w+)"[^>]*>((?:(?!</text>).)*data-src="(fact:fs\.[^"]+)"(?:(?!</text>).)*)</text>', svg)
            self.assertGreaterEqual(len(labels), 3, style)
            for x, y, anchor, inner, src in labels:
                text = re.sub(r"<[^>]+>", "", inner)
                self.assertTrue(any(y0 <= float(y) - 12 * 0.9 and float(y) + 12 * 0.25 <= y1 + 0.01 for y0, y1 in spans), text)   # within a node's span
                self.assertRegex(text, r"^占\S+的 \d+%$", text)                                  # never a bare share
                self.assertEqual((anchor, float(x)), ("end", x_tgt - 4), text)                   # at the destination end

    def test_a_merged_node_with_no_value_text_prints_its_share_when_given_one(self):
        # q2 1129 ("one right node (Commercial and public services etc.) has no value label"): an other node whose amount prints elsewhere carries its share of
        # its side instead (share_text, sankey.node.share), so every drawn node carries a value; two shapes (the sectors' other node,
        # the test-only shape's merged uses)
        data, rows = copy.deepcopy(DATA), list(ROWS) + [{"src": "fact:osh.target", "text": "3%"}]
        data["other_target"].pop("value_text"); data["other_target"]["share_text"] = "fact:osh.target"
        srows, sdata, snames = small_shape(merge=True)
        for d, rws, names, name in ((data, rows, NAMES, "其他部门"), (sdata, srows, snames, "其他用途")):
            K.setup(rws, names, run.tables); svg, _, _ = sankey.draw(hero(d, finding="none"))
            self.assertEqual(check_svg(svg), [])
            self.assertRegex(svg, rf'<tspan font-weight="700">{name}</tspan> 占 <tspan data-src="fact:osh\.target">\d+%</tspan></text>')
            labels = [re.sub(r"<[^>]+>", "", m) for m in re.findall(r'<text [^>]*text-anchor="start"[^>]*>(<tspan font-weight="700">.*?)</text>', svg)]
            self.assertTrue(labels and all(re.search(r"\d", t) for t in labels), labels)   # every destination node carries a number

    def test_the_other_nodes_of_a_side_whose_merged_node_prints_its_share_end_on_their_share_too(self):
        # q2 1129 ("Commercial and public services etc. share 15%" under amounts in kilotonnes): each named node of that side with a node_share prints its share
        # after its value (sankey.node.and_share), so the column reads alike; a node with no node_share prints its value alone; the
        # other side is untouched; two shapes (the sectors' other node, the test-only shape's merged uses)
        srows, sdata, snames = small_shape(merge=True)
        for base, rws, names in ((DATA, ROWS, NAMES), (sdata, srows, snames)):
            d = copy.deepcopy(base); d["other_target"].pop("value_text", None); d["other_target"]["share_text"] = "fact:osh.target"
            tg = sorted({r["target"] for r in d["flows"]} - set(d["other_target"]["members"]))
            d["node_share"] = {c: f"fact:ns.{c}" for c in tg[1:]}
            rows = list(rws) + [{"src": "fact:osh.target", "text": "3%"}] + [{"src": f"fact:ns.{c}", "text": "21%"} for c in tg[1:]]
            K.setup(rows, names, run.tables); svg, _, _ = sankey.draw(hero(d, finding="none"))
            self.assertEqual(check_svg(svg), [])
            for c in tg[1:]: self.assertIn(f'，占 <tspan data-src="fact:ns.{c}">21%</tspan>', svg)
            self.assertEqual(svg.count("，占 <tspan"), len(tg) - 1)   # the node with none, and no source, prints its share
            # with the merged node's value printed instead, the named nodes print their value alone
            d["other_target"]["value_text"] = base["other_target"].get("value_text") or "fact:osh.target"
            svg, _, _ = sankey.draw(hero(d, finding="none"))
            self.assertNotIn("，占 <tspan", svg)

    def test_a_caption_says_what_a_band_s_width_and_tone_mean(self):
        # q2 1129: one line under the picture says what the widths mean (the words alone, no number), on both shapes
        # on a story page, where words alone go to the page's overlay (run.py); the flow page has no overlay, and a line of words alone in its
        # panel has no src for layer 1 (q2 1129 replay: "has no src" stopped the flow page), so it draws none
        srows, sdata, snames = small_shape()
        cap = K.WD.WORDS["sankey.caption"]
        for d, rws, names in ((DATA, ROWS, NAMES), (sdata, srows, snames)):
            K.setup(rws, names, run.tables)
            K.OVERLAY = []
            try: svg, _, _ = sankey.draw(hero(d)); over = [o["text"] for o in K.OVERLAY]
            finally: K.OVERLAY = None
            self.assertEqual(over.count(cap), 1); self.assertNotIn(cap, svg)
            svg, _, _ = sankey.draw(hero(d))
            self.assertNotIn(cap, svg)

    def test_a_sides_note_ends_on_its_largest_nodes_share_of_the_side_when_layer_1_gives_one(self):
        # B1 (11-04: five of six stand-ins found the notes said no why): a side's note at its largest node ends on how much of
        # the side it holds, a share fact layer 1 declares over the rows (node_share); with no share for a node the note is as
        # before. Two data shapes: fuels into sectors (a merged node), groups into countries (none)
        def sides(*cols, share=True):
            rows = [{"src": f"fact:t.{c}", "text": t} for col in cols for c, _, t in col]
            rows += [{"src": f"fact:s.{c}", "text": f"{round(100 * v / sum(x for _, x, _ in col))}%"} for col in cols for c, v, _ in col]
            rows += [{"src": f"fact:whole.{j}", "text": f"{sum(x for _, x, _ in col):.0f}"} for j, col in enumerate(cols)]
            K.setup(rows, {}, run.tables)
            return [("k", [(c, v, f"fact:t.{c}", f"fact:s.{c}" if share and c != "_other" else None) for c, v, _ in col], sum(v for _, v, _ in col)) for col in cols]
        words = sankey.SHARE_WORDS
        txt = lambda segs: "".join(s["w"] if "w" in s else K.FX.text(s["src"]) if "src" in s else "" for s in segs)  # names aside
        fuels = [("A", 60.0, "60"), ("B", 30.0, "30"), ("C", 5.0, "5"), ("_other", 5.0, "5")]
        sectors = [("H", 52.0, "52"), ("T", 30.0, "30"), ("I", 18.0, "18")]
        whole = ["fact:whole.0", "fact:whole.1"]
        f = K.two_sided(sides(fuels, sectors), [], words, whole)
        for n, j in zip(f["notes"], (0, 1)):
            last = n["segs"][-1]
            self.assertEqual((last.get("src"), last.get("bold")), (f"fact:s.{n['code']}", True))
            self.assertTrue(txt(n["segs"]).endswith("%"))  # the share with its sign, as the page's other shares print
            self.assertFalse(any(s.get("src", "").startswith("fact:whole.") for s in n["segs"]))  # the whole is not in the note
            self.assertIn(K.WD.WORDS[words[j]].split("{p}")[0], txt(n["segs"]))
        self.assertEqual(txt(f["notes"][0]["segs"]).rsplit("，", 1)[1], "占全部来源的60%")
        # no share for a node, or no whole for its side (layer 1 found the side not whole): the note is as before
        for plain in (K.two_sided(sides(fuels, sectors, share=False), [], words, whole), K.two_sided(sides(fuels, sectors), [], words, [None, None])):
            self.assertTrue(all(not s.get("src", "").startswith(("fact:s.", "fact:whole.")) for n in plain["notes"] for s in n["segs"]))
        groups = [("REN", 912.0, "912"), ("FOS", 700.0, "700"), ("NUC", 388.0, "388")]
        geos = [("DE", 600.0, "600"), ("FR", 480.0, "480"), ("ES", 420.0, "420")]
        f = K.two_sided(sides(groups, geos), [], words, whole)
        self.assertEqual([txt(n["segs"]).rsplit("，", 1)[1] for n in f["notes"]], ["占全部来源的46%", "占全部去向的40%"])
        # the headline is untouched: the share is the notes' alone
        self.assertFalse(any(s.get("src", "").startswith("fact:s.") for s in f["headline"]))

    def test_a_side_claims_only_what_the_page_check_holds_over_its_whole_set(self):
        # the page check derives each side's set from the fact definitions, the merged node in it: a side claims (headline
        # max, note next) only when its first is above every node and its second above every node after it, both printing
        # differently; two data shapes, each side failing either way and the finding moving or going
        def sides(*cols):
            rows = [{"src": f"fact:t.{c}", "text": t} for col in cols for c, _, t in col]
            K.setup(rows, {}, run.tables)
            return [("k", [(c, v, f"fact:t.{c}") for c, v, _ in col], sum(v for _, v, _ in col)) for col in cols]
        fuels = [("A", 60.0, "60"), ("B", 6.0, "6"), ("C", 5.0, "5"), ("_other", 8.7, "8.7")]  # three merged at 2.9% above B
        sectors = [("H", 52.0, "52"), ("T", 49.0, "49"), ("I", 48.0, "48"), ("_other", 3.0, "3")]
        self.assertIsNone(K.finding_side_top(sides(fuels)[0][1]))
        f = K.two_sided(sides(fuels, sectors), [])
        self.assertEqual((f["side"], f["subject"], [n["code"] for n in f["notes"]]), (1, "H", ["H"]))
        alike = [("H", 52.0, "52"), ("T", 49.01, "49.0"), ("I", 49.0, "49.0"), ("_other", 3.0, "3")]  # second prints as third
        self.assertIsNone(K.finding_side_top(sides(alike)[0][1]))
        self.assertIsNone(K.two_sided(sides(fuels, alike), []))
        # a second shape, no merged node: groups into countries
        groups = [("REN", 912.0, "912"), ("FOS", 700.0, "700"), ("NUC", 690.0, "690")]  # second above third, printing apart
        geos = [("DE", 500.0, "500"), ("FR", 480.0, "480"), ("ES", 480.0, "480")]  # second prints as third
        self.assertEqual([n[0] for n in K.finding_side_top(sides(groups)[0][1])], ["REN", "FOS"])
        self.assertIsNone(K.finding_side_top(sides(geos)[0][1]))
        f = K.two_sided(sides(groups, geos), [])
        self.assertEqual((f["subject"], [n["code"] for n in f["notes"]]), ("REN", ["REN"]))
        self.assertIsNone(K.finding_side_top(sides([("A", 5.0, "5"), ("_other", 9.0, "9"), ("B", 1.0, "1")])[0][1]))
        # the drawn finding over this file's data holds over each side's whole set
        K.setup(ROWS, NAMES, run.tables)
        fr = sankey.Frame(hero(DATA))
        for side, nodes in (("source", fr.src_nodes), ("target", fr.tgt_nodes)):
            got = K.finding_side_top([(c, v, fr.other[side]["value_text"] if c == "_other" else DATA["node_text"][c]) for c, v in nodes])
            if got and any(n["code"] == got[0][0] for n in fr.finding["notes"]):
                self.assertTrue(all(got[1][1] > v for c, v in nodes if c not in (got[0][0], got[1][0])))

    def test_the_finding_marks_its_subject_and_notes_each_side(self):
        f = sankey.Frame(hero(DATA))
        self.assertEqual(f.finding["subject"], "O4000XBIO")
        self.assertEqual(re.findall(r'fill="var\(--accent\)" data-code="([^"]+)"', self.svg), ["O4000XBIO"])
        notes = re.search(r'<g data-notes="finding">.*?</g>', self.svg, re.S).group(0)
        marks = re.findall(r'data-cmp="next" data-a="([^"]+)" data-b="([^"]+)"', notes)
        self.assertEqual(len(marks), len(f.finding["notes"]))
        self.assertEqual(len(re.findall(r"<text\b", notes)), len(marks))
        for a, b in marks:
            self.assertIn(f'data-src="{a}"', notes); self.assertIn(f'data-src="{b}"', notes)
        self.assertEqual(draw(hero(DATA, finding="none"))[0].count("data-code="), 0)


class Measure(unittest.TestCase):
    """The head names what the flows add up to (data measure: layer 1's name row of the target dimension's total, where the
    targets are its whole) before the title; a name row the ledger lacks prints none; two data shapes."""
    FC_E = "name:zh_names:nrg_bal:FC_E"

    def head(self, svg):
        return re.sub(r"<[^>]+>", "", re.search(r"<text[^>]*>.*?</text>", svg, re.S).group(0))

    def shapes(self):
        # q2's fuels into sectors (DATA) and a toy of two sources into two sectors, each with its rows
        a, b, x, y = "G3000", "E7000", "FC_IND_E", "FC_TRA_E"
        rows = [series("a.x", 6.0), series("a.y", 3.0), series("b.x", 2.0)] + [{"src": f"fact:t.{c}", "text": t} for c, t in ((a, "9"), (b, "2"), (x, "8"), (y, "3"))]
        toy = dict(title=W("从来源到去向"), unit=W("吨"), node_text={c: f"fact:t.{c}" for c in (a, b, x, y)},
                   flows=[dict(source=a, target=x, value="series:T/a.x:2024:OBS_VALUE"), dict(source=a, target=y, value="series:T/a.y:2024:OBS_VALUE"),
                          dict(source=b, target=x, value="series:T/b.x:2024:OBS_VALUE")])
        return [(DATA, ROWS, self.FC_E, "能源消费"), (toy, rows, "name:zh_names:k:ALL", "全部")]

    def test_the_measure_and_its_word_stand_before_the_title(self):
        for data, rows, src, text in self.shapes():
            title = sankey.K.plain(data["title"], "title")
            m = dict(data, measure=[{"src": src}])
            svg = draw(hero(m), rows + [{"src": src, "text": text}])[0]
            self.assertTrue(self.head(svg).startswith(text + K.WD.WORDS["sankey.measure.sep"] + title), self.head(svg))
            self.assertIn(f'data-src="{src}"', svg)
            self.assertEqual(check_svg(svg), [])
            # the name table names none (no ledger row): the title alone, no code printed
            bare = draw(hero(m), rows)[0]
            self.assertTrue(self.head(bare).startswith(title), self.head(bare))
            self.assertNotIn(src, bare)
            self.assertEqual(self.head(bare), self.head(draw(hero(data), rows)[0]))
        with self.assertRaises(Refused):
            draw(hero(dict(DATA, measure="name:zh_names:nrg_bal:FC_E")))
        draw(hero(DATA))  # the module's rows back


class ChartNote(unittest.TestCase):
    """(11-29) A line that opens on line.note is the sankey's own note: drawn first under the columns, in ink, marked data-part="note"
    (the page's annotation rule counts no grey line under the marks); with note_at (one or two drawn nodes of one side) it stands at that
    side's outer edge with a leader from each node's middle down to it, beside it towards the bands; every text clear of every other."""
    NOTE = [{"word": "line.note"}, {"w": "最大的两个部门合计超过其余部门之和"}]

    def big2(self):
        return [c for c, _ in sorted(BY_T.items(), key=lambda kv: -kv[1]) if c not in SMALL_T][:2]

    def test_the_note_is_in_ink_first_with_a_leader_from_each_named_node(self):
        for side, codes in (("target", self.big2()), ("source", [c for c, _ in sorted(BY_S.items(), key=lambda kv: -kv[1])][:1])):
            data = {**copy.deepcopy(DATA), "lines": [W("一条脚注"), self.NOTE], "note_at": codes}
            svg, w, h = draw(hero(data))
            self.assertEqual(check_svg(svg), [], side)
            g = re.search(r'<g data-part="note"><path d="([^"]+)" fill="none" stroke="var\(--t-title\)"[^>]*/>(<text [^>]*>.*?</text>)</g>', svg)
            self.assertTrue(g, side)
            self.assertIn('fill="var(--t-title)"', g[2]); self.assertIn("最大的两个部门", g[2])
            self.assertIn('text-anchor="%s"' % ("end" if side == "target" else "start"), g[2], side)
            # each node's middle starts a tick of the leader
            nodes = {float(y) + float(hh) / 2 for y, hh in re.findall(r'<rect x="[0-9.]+" y="([0-9.]+)" width="14" height="([0-9.]+)"', svg)}
            starts = [float(m) for m in re.findall(r"M[0-9.]+,([0-9.]+) L[0-9.]+,\1 ", g[1])]
            self.assertEqual(len(starts), len(codes), side)
            for y in starts: self.assertTrue(any(abs(y - n) < 0.02 for n in nodes), (side, y))
            # the note first, the footnote after it, in grey
            self.assertLess(svg.index("最大的两个部门"), svg.index("一条脚注"))
            self.assertRegex(svg, r'fill="var\(--t-sec\)"[^>]*>(<tspan[^>]*>)?一条脚注')

    def test_without_note_at_the_note_starts_at_the_left_edge(self):
        svg, _, _ = draw(hero({**copy.deepcopy(DATA), "lines": [self.NOTE]}))
        self.assertRegex(svg, r'<g data-part="note"><text x="8.0" [^>]*fill="var\(--t-title\)"')
        self.assertNotIn('<g data-part="note"><path', svg)

    def test_note_at_naming_no_drawn_node_two_sides_or_three_refuses(self):
        src = next(iter(BY_S)); a, b = self.big2()
        for at in (["XX"], [SMALL_T[0], a], [src, a], [a, b, src]):
            with self.assertRaisesRegex(Refused, "note_at"):
                draw(hero({**copy.deepcopy(DATA), "lines": [self.NOTE], "note_at": at}))


class Refusals(unittest.TestCase):
    def one(self, mutate, regex, **style):
        data, rows = copy.deepcopy(DATA), copy.deepcopy(ROWS); mutate(data, rows)
        with self.assertRaisesRegex(Refused, regex): draw(hero(data, **style), rows)

    def test_a_node_total_that_does_not_match_its_flows(self):
        def m(d, rows):
            for r in rows:
                if r["src"] == "series:T/tot.G3000:2024:OBS_VALUE": r["value"] += 5000
        self.one(m, "reported total of source G3000")

    def test_the_grand_total_that_does_not_match(self):
        def m(d, rows):
            for r in rows:
                if r["src"] == "series:T/all:2024:OBS_VALUE": r["value"] += 5000
        self.one(m, "grand total")

    def test_a_merged_series_that_is_not_the_members_sum(self):
        def m(d, rows):
            for r in rows:
                if r["src"] == "series:T/other.source:2024:OBS_VALUE": r["value"] += 500
        self.one(m, "other_source's series")
        self.one(lambda d, rows: d["other_source"]["members"].pop(), "other_source's series")  # a member left out

    def test_a_merged_node_without_a_series_takes_its_members_flows(self):
        # layer 1 fetched no row of the merged node's sum: without a series, the members' flows are its value, as every
        # node's, and the picture is the one drawn with the series; its printed value is still a ledger entry
        data = copy.deepcopy(DATA)
        for side in ("source", "target"): del data[f"other_{side}"]["value"]
        self.assertEqual(draw(hero(data))[0], draw(hero(DATA))[0])
        data["other_source"]["value_text"] = "fact:none"
        with self.assertRaises(Refused): draw(hero(data))

    def test_an_other_node_of_fewer_than_two_members_twice_or_unknown(self):
        self.one(lambda d, rows: d["other_target"].update(members=SMALL_T[:1]), "two or more codes")
        self.one(lambda d, rows: d["other_target"].pop("members"), "two or more codes")
        self.one(lambda d, rows: d["other_target"]["members"].append(SMALL_T[0]), "twice")
        self.one(lambda d, rows: d["other_target"]["members"].append("G3000"), "no flow has as its target")

    def test_a_merged_member_still_needs_no_text_and_a_drawn_node_does(self):
        def m(d, rows):
            for c in SMALL_S: d["node_text"].pop(c)
        data, rows = copy.deepcopy(DATA), copy.deepcopy(ROWS); m(data, rows)
        self.assertEqual(check_svg(draw(hero(data), rows)[0]), [])
        self.one(lambda d, rows: d["node_text"].pop("G3000"), "node G3000 has no node_text")

    def test_a_merged_node_with_no_value_text_prints_its_name_alone_and_a_finding_needs_one(self):
        data = copy.deepcopy(DATA); data["other_target"].pop("value_text")
        svg, _, _ = draw(hero(data, finding="none"))
        self.assertEqual(check_svg(svg), [])
        self.assertRegex(svg, r'<tspan font-weight="700">其他部门</tspan></text>')
        self.assertNotIn("fact:o.target", svg)
        with self.assertRaisesRegex(Refused, "other_target has no value_text"): draw(hero(data, finding="auto"))

    def test_a_negative_flow(self):
        def m(d, rows):
            for r in rows:
                if r["src"] == d["flows"][0]["value"]: r["value"] = -1.0
        self.one(m, "negative")

    def test_a_code_on_both_sides(self):
        self.one(lambda d, rows: d["flows"].append(dict(source="FC_IND_E", target="E7000", value=d["flows"][0]["value"])), "both a source and a target")

    def test_a_highlight_that_is_no_drawn_code(self):
        self.one(lambda d, rows: None, "NOPE.*codes the request does not hold", highlight="NOPE")
        self.one(lambda d, rows: None, "merged into the other node", highlight=SMALL_S[0])

    def test_a_literal_with_a_digit(self):
        self.one(lambda d, rows: d.update(title=W("德国 2024 年")), "digit")

    def test_knobs_off_range_or_unknown(self):
        self.one(lambda d, rows: None, "off its range", size=10)
        self.one(lambda d, rows: None, "no knob", colour="red")

    def test_a_flow_whose_series_the_request_lacks(self):
        self.one(lambda d, rows: d["flows"][0].update(value="series:T/none:2024:OBS_VALUE"), "not a series of the request")

    def test_too_small_a_picture_refuses_rather_than_overlapping(self):
        self.one(lambda d, rows: None, "too narrow|overlap|leaves|too small", width=480, height=240)


def flow_request(leaves=None, style=None, base=None, names=None):
    """A flow page's lines as layer 1 sends them: the column frame with the sankey its main (run.MAIN), the sankey's data the
    hero's leaves.sankey, the year line's table and year hero.data."""
    spec = {"title": "标题", "dek": "导语", "kicker": "栏目", "source": "T", "refs": ["T"], "tables": {"T": {"id": "nrg_bal_s"}},
            "facts": {}, "fmts": {"time": {}},
            "hero": {"data": {"table": "T", "year": "2024"}, "leaves": leaves or {"sankey": DATA}, "style": style or {}}}
    rows = (base or ROWS) + [{"src": "period:T:2024", "text": "2024"}]
    knobs = {"spec": spec, "labels": names or NAMES}
    line = lambda **kv: json.dumps({"node": "flow", "panel": {"w": 1140, "h": 0, "frame": None}, "rows": rows, "knobs": knobs, **kv},
                                   ensure_ascii=False)
    return [line(phase="size"), line(layer="sankey")]


def scmp_css():
    import scmp
    return scmp.CSS


def child(lines):
    """run.py as layer 1 runs it: one reply per line."""
    out = subprocess.run([sys.executable, "-I", "-B", os.path.join(LEAVES, "run.py")], input="\n".join(lines) + "\n",
                         capture_output=True, text=True, check=True).stdout
    return [json.loads(l) for l in out.splitlines()]


class FlowPage(unittest.TestCase):
    def test_the_flow_page_sizes_its_panel_by_the_sankey_and_lays_it_out_across_the_column_page(self):
        lines = flow_request()
        size, pic = child(lines)
        _, w, h = draw(hero(DATA))
        self.assertEqual((size["w"], size["h"]), (1140, h))
        self.assertEqual(check_svg(pic["svg"]), [])
        self.assertTrue(all(0 <= t["x"] <= w and 0 <= t["y"] <= h for t in pic["texts"]))
        html = child(lines + [json.dumps({"phase": "page", "layers": {"sankey": pic["svg"]}})])[-1]["html"]
        self.assertIn(f'<svg class="sankey pub-chart" role="img" aria-label="', html)
        self.assertIn(f'viewBox="0 0 {w} {h}" width="{w}" height="{h}"><g data-layer="sankey">{pic["svg"]}</g></svg>', html)
        self.assertIn('data-module-id="column"', html)
        self.assertIn('<div class="cu"><span data-src="period:T:2024">2024</span> 年</div>', html)  # no hero unit: the year only
        self.assertIn("<footer", html)
        self.assertNotIn('data-layer="bars"', html)
        self.assertEqual(run.placeholders(html), [])

    def test_the_finding_s_headline_is_the_page_title_and_the_text_step_s_title_its_kicker(self):
        # the page's title and the text step's recorded title part here: the text step's title stays on the page as the
        # kicker (kept as the kicker only when it holds no digit or placeholder), the h1 the finding's marked headline
        def page(lines):
            pic = child(lines)[1]
            return child(lines + [json.dumps({"phase": "page", "layers": {"sankey": pic["svg"]}})])[-1]["html"]
        lines = flow_request()
        spec = json.loads(lines[0])["knobs"]["spec"]
        html = page(lines)
        head = re.search(r'<div class="kicker">(.*?)</div><h1>(.*?)</h1>', html, re.S)
        self.assertEqual(head.group(1), spec["title"])
        # 11-04: the headline names the second it is above, with its value (data-cmp next, the page check's relation)
        self.assertTrue(head.group(2).startswith('<span data-cmp="next" data-a="fact:n.O4000XBIO" data-b="fact:n.G3000">'), head.group(2))
        self.assertRegex(head.group(2), r'data-src="name:[^"]*:O4000XBIO"')
        self.assertIn(K.WD.WORDS["column.note.vs_next"], head.group(2))
        # single focus (scmp.focus_numbers): the subject's number keeps the accent, the second's is ink
        self.assertRegex(head.group(2), r'（<span data-src="name:[^"]*:G3000">[^<]+</span> <b class="n" data-tone="ink"><span data-src="fact:n.G3000">')
        self.assertIn('<b class="n"><span data-src="fact:n.O4000XBIO">', head.group(2))
        self.assertFalse(re.sub(r"<[^>]+>", "", head.group(2)).endswith(K.WD.WORDS["column.note.vs_next"]))
        # no finding: the text step's title is the h1 and its kicker stays, as before
        plain = page(flow_request(style={"sankey": {"finding": "none"}}))
        self.assertIn(f'<div class="kicker">{spec["kicker"]}</div><h1>{spec["title"]}</h1>', plain)
        self.assertNotIn("data-cmp", plain)
        # the chart's long description (aria-describedby) and label stay the text step's words, plain text, as without a
        # finding: the gate reads the described-by text up to its first tag
        desc = lambda h: re.search(r'<p id="desc-column" hidden>(.*?)</p>', h, re.S).group(1)
        label = lambda h: re.search(r'aria-label="([^"]*)" aria-describedby="desc-column"', h).group(1)
        self.assertEqual(desc(html), desc(plain))
        self.assertEqual(desc(html), spec["title"])
        self.assertNotIn("<", desc(html))
        self.assertTrue(desc(html).split("<")[0].strip())
        self.assertEqual(label(html), label(plain))
        # a title holding a placeholder is no kicker: the kicker is kept
        found = sankey.Frame(hero(DATA)).finding
        held, why = run.headline(dict(spec, title="{lead} T"), found, draw(hero(DATA))[0])
        self.assertIsNone(why)
        self.assertEqual(held["kicker"], spec["kicker"])

    def test_the_headline_says_how_many_times_the_second_it_is_where_layer_1_gives_the_ratio(self):
        # 11-28: never the above word alone (half a comparison). Layer 1's node_times for the subject's side (its first over its
        # second): "<subject> <value> <unit>, higher than the second (<second> <its value>), <ratio> times it", a next over the two, its
        # above word and both values printed as the page check reads a next; a ratio of another pair, one
        # that prints 1.0, or none: the long headline with the second's value in its paren
        a, b = "O4000XBIO", "G3000"
        def h1(times, text):
            data = dict(DATA, node_times={"source": times}) if times else DATA
            rows = ROWS + [{"src": "fact:t.source", "text": text}]
            lines = flow_request(leaves={"sankey": data}, base=rows, names=dict(NAMES, O4000XBIO="石油"))
            pic = child(lines)[1]
            html = child(lines + [json.dumps({"phase": "page", "layers": {"sankey": pic["svg"]}})])[-1]["html"]
            return re.search(r"<h1>(.*?)</h1>", html, re.S).group(1)
        ratio = f"{BY_S[a] / BY_S[b]:.1f}"
        self.assertGreater(float(ratio), 1.0)
        got = h1({"a": a, "b": b, "src": "fact:t.source"}, ratio)
        self.assertTrue(got.startswith(f'<span data-cmp="next" data-a="fact:n.{a}" data-b="fact:n.{b}">'), got)
        self.assertIn('data-src="fact:t.source"', got)
        plain = re.sub(r"<[^>]+>", "", got)
        self.assertTrue(plain.endswith(f"，比第二名高（{NAMES[b]} {fmt(BY_S[b])}），是它的 {ratio} 倍"), plain)
        long_ = f"，比第二名高（{NAMES[b]} "
        for times, text in (({"a": a, "b": "E7000", "src": "fact:t.source"}, ratio), ({"a": a, "b": b, "src": "fact:t.source"}, "1.0"), (None, ratio)):
            got = h1(times, text)
            self.assertTrue(got.startswith(f'<span data-cmp="next" data-a="fact:n.{a}" data-b="fact:n.{b}">'), (times, got))
            self.assertIn(long_, re.sub(r"<[^>]+>", "", got), (times, text))
            self.assertNotIn("fact:t.source", got)

    def test_the_subject_s_note_that_repeats_the_headline_is_left_out_where_another_note_stays(self):
        # 11-28 (the headline and the note under it said one sentence): the subject's note with no share of its side goes where
        # the other side's note stays; one with its share (it says more) stays; a lone note stays. Two data shapes: the subject
        # on the first side and on the second
        rows = [{"src": f"fact:{k}", "text": t} for k, t in (("a", "10"), ("b", "5"), ("c", "1"), ("x", "30"), ("y", "2"), ("sa", "60%"), ("sx", "90%"), ("wa", "16"), ("wx", "32"))]
        K.setup(rows, {"A": "甲", "B": "乙", "C": "丙", "X": "戊", "Y": "己"}, run.tables)
        first = [("A", 10.0, "fact:a", "fact:sa"), ("B", 5.0, "fact:b"), ("C", 1.0, "fact:c")]
        second = [("X", 30.0, "fact:x", "fact:sx"), ("Y", 2.0, "fact:y")]
        words = list(sankey.SHARE_WORDS)
        for sums, subject in (((11.0, 300.0), "A"), ((300.0, 32.0), "X")):
            sides = [("place", first, sums[0]), ("place", second, sums[1])]
            other = "X" if subject == "A" else "A"
            for whole, kept in (([None, None], [other]), (["fact:wa", "fact:wx"], ["A", "X"])):
                got = K.two_sided(sides, [], words, whole)
                self.assertEqual(got["subject"], subject)
                self.assertEqual(sorted(n["code"] for n in got["notes"]), sorted(kept), (sums, whole))
        lone = K.two_sided([("place", first, 11.0), ("place", [("X", 30.0, "fact:x")], 30.0)], [])
        self.assertEqual([n["code"] for n in lone["notes"]], ["A"])
        K.setup(ROWS, NAMES, run.tables)

    def test_the_times_headline_on_either_side(self):
        # a second data shape: the subject on the destinations' side takes that side's ratio, never the other side's
        rows = [{"src": f"fact:{k}", "text": t} for k, t in (("a", "10"), ("b", "5"), ("c", "1"), ("x", "30"), ("y", "2"), ("tx", "15.0"), ("ta", "2.0"))]
        K.setup(rows, {"A": "甲", "B": "乙", "C": "丙", "X": "戊", "Y": "己"}, run.tables)
        first = [("A", 10.0, "fact:a"), ("B", 5.0, "fact:b"), ("C", 1.0, "fact:c")]
        second = [("X", 30.0, "fact:x"), ("Y", 2.0, "fact:y")]
        times = [{"a": "A", "b": "B", "src": "fact:ta"}, {"a": "X", "b": "Y", "src": "fact:tx"}]
        got = K.two_sided([("place", first, 11.0), ("place", second, 32.0)], [], times=times)
        self.assertEqual(got["subject"], "X")
        self.assertEqual([s.get("src") for s in got["headline"] if "src" in s], ["fact:x", "fact:y", "fact:tx"])
        self.assertEqual([s["name"] for s in got["headline"] if "name" in s], ["X", "Y"])
        got = K.two_sided([("place", first, 11.0), ("place", second, 32.0)], [], times=[times[0], None])
        self.assertNotIn("fact:ta", [s.get("src") for s in got["headline"]])
        self.assertEqual(got["headline"], got["dek"])
        K.setup(ROWS, NAMES, run.tables)

    def test_the_headline_names_the_second_on_either_side(self):
        # two data shapes: the subject on the first side (sources) and on the second (destinations); either way the
        # headline is the subject, its value, the above word and the second of its own side with its value (next a, b)
        rows = [{"src": f"fact:{k}", "text": t} for k, t in (("a", "10"), ("b", "5"), ("c", "1"), ("x", "30"), ("y", "2"))]
        K.setup(rows, {"A": "甲", "B": "乙", "C": "丙", "X": "戊", "Y": "己"}, run.tables)
        first = [("A", 10.0, "fact:a"), ("B", 5.0, "fact:b"), ("C", 1.0, "fact:c")]
        second = [("X", 30.0, "fact:x"), ("Y", 2.0, "fact:y")]
        for sums, subject, other in (((11.0, 300.0), ("A", "fact:a"), ("B", "fact:b")), ((300.0, 32.0), ("X", "fact:x"), ("Y", "fact:y"))):
            got = K.two_sided([("place", first, sums[0]), ("place", second, sums[1])], [])
            self.assertEqual((got["subject"], got["cmp"]), (subject[0], ("next", subject[1], other[1])), sums)
            names = [s["name"] for s in got["headline"] if "name" in s]
            srcs = [s["src"] for s in got["headline"] if "src" in s]
            self.assertEqual((names, srcs), ([subject[0], other[0]], [subject[1], other[1]]), sums)
            self.assertEqual(got["headline"], got["dek"])
        K.setup(ROWS, NAMES, run.tables)

    def test_a_zero_flow_is_drawn_as_no_band_and_goes_back_to_layer_1_as_dropped(self):
        # the reported totals hold the zeroed flow's old value, so they are left out here (conservation has its own tests)
        data = {k: v for k, v in DATA.items() if k != "totals"}
        flow = next(r for r in data["flows"] if r["source"] not in SMALL_S and r["target"] not in SMALL_T)
        rows = copy.deepcopy(ROWS)
        for r in rows:
            if r["src"] == flow["value"]: r["value"] = 0.0
        K.setup(ROWS, NAMES, run.tables)
        self.assertEqual(sankey.Frame(hero(data)).dropped, [])
        K.setup(rows, NAMES, run.tables)
        self.assertEqual(sankey.Frame(hero(data)).dropped, [(f"{flow['source']}>{flow['target']}", "zero")])
        size, pic = child(flow_request(leaves={"sankey": data}, base=rows))
        self.assertEqual(pic["dropped"], [{"id": f"{flow['source']}>{flow['target']}", "why": "zero"}])
        self.assertNotIn("dropped", child(flow_request())[1])

    def test_layer_1_s_lines_print_under_the_picture_one_line_each_every_digit_a_ledger_entry(self):
        rows = ROWS + [{"src": "fact:z.n", "text": "37"}, {"src": "fact:u.n", "text": "1"}]
        lines = [[{"w": "另有 "}, {"src": "fact:z.n"}, {"w": " 个组合为零"}], [{"w": "另有 "}, {"src": "fact:u.n"}, {"w": " 个组合在数据中没有记录"}]]
        svg, _, h = draw(hero(dict(DATA, lines=lines)), rows)
        self.assertEqual(check_svg(svg), [])
        self.assertIn('<tspan data-src="fact:z.n">37</tspan> 个组合为零', svg)
        self.assertGreater(h, draw(hero(DATA))[2])
        for bad, regex in (("x", "lines is"), ([[{"w": "2 个"}]], "digit"), ([[{"w": "长" * 200}]], "line 1 takes")):
            with self.assertRaisesRegex(Refused, regex): draw(hero(dict(DATA, lines=bad)), rows)

    def test_a_code_with_no_row_is_no_node_and_goes_back_to_layer_1_as_dropped(self):
        # nuclear heat has no final-use row in the archived table: layer 1 names it empty, the leaf draws no node for it
        self.assertNotIn("N900H", {r["source"] for r in DATA["flows"]})
        data = dict(DATA, empty={"source": ["N900H"]})
        K.setup(ROWS, NAMES, run.tables)
        self.assertEqual(sankey.Frame(hero(data)).dropped, [("N900H", "no row")])
        svg, _, _ = draw(hero(data))
        self.assertEqual(svg, draw(hero(DATA))[0])  # nothing drawn for it
        size, pic = child(flow_request(leaves={"sankey": data}))
        self.assertEqual(pic["dropped"], [{"id": "N900H", "why": "no row"}])
        # a code of a flow is no empty code; a side or a list that is none refuses
        for empty, regex in (({"source": ["G3000"]}, "which a flow has"), ({"middle": ["N900H"]}, "empty.middle"),
                             ({"target": "N900H"}, "empty.target")):
            with self.assertRaisesRegex(Refused, regex): sankey.Frame(hero(dict(DATA, empty=empty)))

    def test_the_flow_page_refuses_notes_a_layer_it_lacks_and_a_picture_wider_than_the_page(self):
        lines = flow_request()
        self.assertEqual(child(lines[:1] + [json.dumps({"phase": "page", "layers": {}})])[1]["refused"], ["page: no layer sankey"])
        self.assertEqual(child(lines[:1] + [json.dumps({"phase": "page", "layers": {"sankey": "", "bars": ""}})])[1]["refused"],
                         ["page: bars is no layer the page places"])
        notes = child(flow_request({"sankey": DATA, "leader_notes": {"notes": []}})[:1])[0]
        self.assertEqual(notes["refused"], ["size: column: the leader notes point at the bars or the map, and a sankey page has neither"])
        wide = child(flow_request(style={"sankey": {"width": 1400}})[:1])[0]
        self.assertEqual(wide["refused"], ["size: column: the sankey picture is 1400 px wide, the page 1140"])
        bad = child(flow_request({"sankey": {**DATA, "flows": []}})[:1])[0]
        self.assertEqual(bad["refused"], ["size: sankey: the spec holds no flows"])


def with_shares(data=DATA, rows=ROWS):
    """The data and rows with a test share fact for every drawn band of an unmerged source and target (layer 1 declares the real
    ones): the band's value over its source's, printed as a whole percent."""
    vals = {r["src"]: r["value"] for r in rows if "value" in r}
    rows, shares = list(rows), {}
    for r in data["flows"]:
        s, t = r["source"], r["target"]
        if s in SMALL_S or t in SMALL_T: continue
        key = f"fact:fs.{s}.{t}"; rows.append({"src": key, "text": f"{vals[r['value']] / BY_S[s] * 100:.0f}%"}); shares[f"{s}>{t}"] = key
    return {**data, "flow_share": shares}, rows


# OFFLINE_CHECKS names the folder holding offline_checks.py (the first layer's panel checks, ported); unset, not run here.
OC = None
if os.environ.get("OFFLINE_CHECKS"):
    sys.path.insert(0, os.environ["OFFLINE_CHECKS"])
    import offline_checks as OC  # noqa: E402


class FaintBandsAndShares(unittest.TestCase):
    """q2 1127: the thin grey ribbons piled and crossed at the bottom right with no value on any band."""
    def bands(self, svg):
        return re.findall(r'<path d="[^"]*" fill="([^"]+)"[^>]*data-flow="([^"]+)"', svg)

    def test_every_band_is_opaque_in_its_source_s_tone_thin_ones_first_the_accent_s_last(self):
        # q2 1129 ("overlapping translucent grey ribbons"; "which grey ribbon goes where"): every band is opaque (no fill-opacity:
        # two crossing bands never mix into a tone of no node) and takes its source node's fill (the accent's bands ACCENT_BAND,
        # its node --accent; the accent's small bands FAINT_FILL), two neighbouring sources never one grey; the thin bands are
        # painted first, the accent's last. Two shapes: the fuels into sectors and the test-only three sources
        srows, sdata, snames = small_shape()
        for data, rows, names in ((DATA, ROWS, NAMES), (sdata, srows, snames)):
            K.setup(rows, names, run.tables); svg, _, _ = sankey.draw(hero(data))
            f = sankey.Frame(hero(data))
            self.assertNotIn("fill-opacity", svg)
            got = self.bands(svg)
            self.assertEqual(len(got), len(f.cells))
            src_fill = {m[1]: m[0] for m in re.findall(r'<rect x="[\d.]+" y="[\d.]+" width="\d+" height="[\d.]+" fill="([^"]+)" data-code="([^"]+)"', svg)}
            order = [c for c, _ in f.src_nodes]
            col = [src_fill.get(c) for c in order if c in src_fill]
            self.assertTrue(all(a != b for a, b in zip(col, col[1:])), col)
            grand = sum(f.cells.values()); small = {k for k, _ in f.small}; tone = []
            for fill, flow in got:
                sc, tc = flow.replace("&gt;", ">").split(">")
                hot = fill == sankey.ACCENT_BAND
                if (sc, tc) in small: self.assertEqual(fill, sankey.FAINT_FILL, flow)
                elif hot: self.assertEqual(src_fill.get(sc, src_fill.get(tc)), "var(--accent)", flow)
                else: self.assertEqual(fill, sankey.source_tones(f)[sc], flow)
                if sc in src_fill and not hot and (sc, tc) not in small: self.assertEqual(fill, src_fill[sc], flow)   # the node bar's tone
                tone.append(0 if (sc, tc) in small or (not hot and f.cells[(sc, tc)] < sankey.FAINT_SHARE * grand) else 2 if hot else 1)
            self.assertEqual(tone, sorted(tone))
        # an ink label (the band's share) on any band tone keeps WCAG AA's 4.5:1 (the page check's floor), in the ink sankey.LABEL_INK
        # gives that fill (--t-title elsewhere; 11-30: on the middle grey --t-title is 4.33:1, so --t-dark there)
        INKS = {"var(--t-title)": "#292928", "var(--t-dark)": "#1f1e1d"}
        def lum(c):
            m = re.fullmatch(r"color-mix\(in srgb, var\(--accent\) (\d+)%, #ffffff\)", c)
            rgb = [round(int(m[1]) / 100 * x + (1 - int(m[1]) / 100) * 255) for x in (0xc9, 0x3f, 0x2b)] if m else [int(c[i:i + 2], 16) for i in (1, 3, 5)]
            lin = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
            return sum(w * lin(v / 255) for w, v in zip((0.2126, 0.7152, 0.0722), rgb))
        for c in sankey.SOURCE_GREYS + (sankey.ACCENT_BAND, sankey.FAINT_FILL):
            ink = INKS[sankey.LABEL_INK.get(c, "var(--t-title)")]
            self.assertGreaterEqual((lum(c) + 0.05) / (lum(ink) + 0.05), 4.5, (c, ink))
        self.assertLess((lum(sankey.SOURCE_GREYS[1]) + 0.05) / (lum("#292928") + 0.05), 4.5)   # why the middle grey's labels take --t-dark
        # the share labels drawn: each in its band's ink
        data, rows = with_shares()
        K.setup(rows, NAMES, run.tables); svg, _, _ = sankey.draw(hero(data)); f = sankey.Frame(hero(data))
        fills = {flow.replace("&gt;", ">"): fill for fill, flow in self.bands(svg)}
        got = re.findall(r'<text [^>]*fill="([^"]+)"[^>]*>(?:(?!</text>).)*?data-src="fact:fs\.([^".]+)\.([^"]+)"', svg)
        self.assertTrue(got, "no share label drawn")
        self.assertIn("var(--t-dark)", {ink for ink, _, _ in got})   # a label on the middle grey drawn (this shape has one)
        for ink, s_, t_ in got:
            self.assertEqual(ink, sankey.LABEL_INK.get(fills[f"{s_}>{t_}"], "var(--t-title)"), (s_, t_))

    def test_thick_bands_carry_their_share_and_thin_ones_none_no_two_texts_meet(self):
        data, rows = with_shares()
        svg, w, h = draw(hero(data), rows)
        self.assertEqual(check_svg(svg), [])
        labelled = re.findall(r'<tspan data-src="(fact:fs\.[^"]+)">', svg)
        self.assertGreaterEqual(len(labelled), 3, labelled)
        self.assertLess(len(labelled), len(data["flow_share"]))   # the thin bands have none
        # the layout is the plain picture's: the bands and nodes are drawn the same, only the labels are added
        plain, _, h0 = draw(hero(DATA))
        self.assertEqual(h, h0)
        self.assertEqual(re.findall(r"<path [^>]*>", svg), re.findall(r"<path [^>]*>", plain))
        if OC is not None:   # the first layer's box rule over every text of the picture
            texts = [OC.Text(src, text, "sankey", OC.text_box(x, y, sz, a, "", text), 0.0, (x, y))
                     for src, text, x, y, sz, a in [(g["src"], g["text"], g["x"], g["y"], g["size"], g["anchor"]) for g in run.drawn(svg)[0]]]
            got = OC.faults(OC.Panel(), w, h, "sankey", texts, [])   # a literal word's src is the reply's, not the svg's: only places
            self.assertEqual([x for x in got if "overlaps" in x or "outside" in x], [])
            self.assertTrue(texts and all(t.src for t in texts if t.src.startswith("fact:fs.")))
        if os.environ.get("LEAF_SVG_DIR"):
            with open(os.path.join(os.environ["LEAF_SVG_DIR"], "sankey-shares.svg"), "w", encoding="utf-8") as f:
                f.write(themed(svg, w, h))

    def test_a_share_key_naming_no_drawn_band_refuses(self):
        data, rows = with_shares()
        m = SMALL_S[0]
        bad = {**data, "flow_share": {**data["flow_share"], f"{m}>{SECTORS[0]}": data["flow_share"][next(iter(data["flow_share"]))]}}
        with self.assertRaisesRegex(Refused, "no drawn band"):
            draw(hero(bad), rows)


class FlowHeadlineStatesItsConclusion(unittest.TestCase):
    """(12-05, user: a flow page's h1 states its conclusion again; a question stays only for pages with no single conclusion) run.headline on a flow page whose
    kicker holds flow words: the finding's headline is the h1 (no question), with no separate dek; 12-04's run.flow_question is gone. The questions of the
    other page types are held by test_story_h1_question (a composition flow page still asks where the measure comes from and goes; the label and the
    question kinds of the column pages)."""
    def held(self, title):
        found = sankey.Frame(hero(DATA)).finding
        return run.headline({"title": title, "kicker": "栏目", "facts": {}}, found, draw(hero(DATA))[0])

    def test_a_flow_page_with_flow_words_in_its_kicker_gets_the_finding_as_h1(self):
        for title in ("德国能源来源与去向", "欧盟电力去向和来源", "能源来源"):
            with self.subTest(title=title):
                held, why = self.held(title)
                self.assertIsNone(why)
                self.assertTrue(held["title"].startswith('<span data-cmp='), held["title"])
                self.assertNotIn("？", held["title"])
                self.assertNotIn("从哪来、到哪去", held["title"])
                self.assertEqual(held["kicker"], title)
                self.assertNotIn("_dek", held)

    def test_the_question_function_and_its_word_are_not_used_by_a_flow_page_any_more(self):
        self.assertFalse(hasattr(run, "flow_question"))
        held, _ = self.held("德国发电结构")   # no flow words: the same conclusion h1 as before 12-04
        self.assertTrue(held["title"].startswith('<span data-cmp='), held["title"])
        self.assertNotIn("_dek", held)


if __name__ == "__main__":
    unittest.main()
