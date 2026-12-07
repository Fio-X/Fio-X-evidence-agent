"""Self-test of the single column's both-ends subset, its ranks over the years and its shares (findings.py ends_subset, column_steps,
column_shares, steps_dek, movers_more, top_pulled; 12-04, the q6-v2 sample) on two data shapes with test-only values and names:
  - counts that add up (ten members and the table's total row, 2016-2025; two members have no 2016 value): the subset is the eight with
    both ends, its n a fact the page prints; each share is a share fact over the subset's total (a value fact over the subset's codes),
    so the shares recompute from the total; the leader changed, so the steps stand, ranked among the subset; the lead says the leader's
    change and the riser's climb; the movers' analysis says the next riser's difference (a minus fact);
  - a percent with no total row (eight members, the q5 shape): no shares (it does not add up); ranks that never turn at the top: no steps.
And: the words these sections print are placeholders only (no digit in any of their templates); the steps' second named row is the
page's second colour (accent2) on a page whose headline names two members, and the colour judge holds it to that member alone;
each named member keeps one colour in every chart of the page (story.contrast_paint, the one source: the steps, the rank's bars and
its key alike), and a page that paints the second named member in the ink in one chart and in the second colour in another is
refused (colour_meaning (e)). With Q6_REAL_REQUEST naming a stored stand-in page_story request.json (outside the repo, read only), the
real q6 rows are composed and drawn the same way and held to the same rule.
Run: python3 -I -B scripts/test_story_steps_shares.py"""
import json
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)
import findings as FN  # noqa: E402
import test_story_findings as TSF  # noqa: E402
import run  # noqa: E402
import words as WD  # noqa: E402
import palette as PAL  # noqa: E402
import colour_meaning as CM  # noqa: E402

T, BY = "asy_test", "citizen"
YEARS = list(range(2016, 2026))
# test-only series: start, end (straight line between, a small wobble); X falls from first to third, R climbs from near the bottom to second
COUNTS = {"XA": (300.0, 40.0), "AA": (180.0, 110.0), "RR": (5.0, 90.0), "BB": (15.0, 35.0), "CC": (10.0, 30.0), "DD": (12.0, 22.0),
          "EE": (40.0, 20.0), "FF": (110.0, 12.0), "JJ": (8.0, 16.0), "KK": (30.0, 9.0), "LL": (20.0, 14.0), "MM": (6.0, 7.0),
          "GG": (None, 21.0), "HH": (None, 18.0)}   # fourteen members: the column keeps its dumbbell (zoom_ends) beside the multiples
NAMES = {"XA": "甲国", "AA": "乙国", "RR": "丙国", "BB": "丁国", "CC": "戊国", "DD": "己国", "EE": "庚国", "FF": "辛国", "GG": "壬国", "HH": "癸国",
         "JJ": "子国", "KK": "丑国", "LL": "寅国", "MM": "卯国"}
FMT_DEFS = {"per": {"scale": 1, "dec": 0, "suffix": " 人"}, "story_delta": {"scale": 1, "dec": 0, "suffix": " 人"},
            "story_year": {"scale": 1, "dec": 0, "suffix": ""}, "story_times": {"scale": 1, "dec": 1, "suffix": ""},
            "story_share1": {"scale": 100, "dec": 1, "suffix": "%"}}
FMTS = {"value": "per", "delta": "story_delta", "year": "story_year", "times": "story_times", "share1": "story_share1"}
NEW_WORDS = ("story.steps.", "story.sh.", "story.column.dek_head_", "story.column.dek_riser", "story.column.dek_end", "story.mv.an_next", "story.rank.top_pulled")


def counts_request():
    rows = []
    for c, (a, b) in COUNTS.items():
        for i, y in enumerate(YEARS):
            if a is None and i < 3: continue   # no value before 2019: no first end
            a_ = a if a is not None else b * 0.8
            v = a_ + (b - a_) * i / (len(YEARS) - 1) + (1.5 if (i + len(c)) % 2 else -1.5)
            rows.append(TSF.row(T, {"unit": "PER"}, BY, c, y, round(v * 1000)))
    for y in YEARS:   # the table's total: every place, more than the members together
        tot = sum(r["value"] for r in rows if r["time"] == str(y)) * 1.4
        rows.append(TSF.row(T, {"unit": "PER"}, BY, "TOTAL", y, round(tot)))
    return {"rows": rows, "main": {"table": T, "by": BY, "members": list(COUNTS), "filter": {"unit": "PER"}}, "fmts": FMTS,
            "fmt_defs": FMT_DEFS, "words": {"measure": "申请人数", "unit": "人"}}


def percent_request():
    """The q5 shape: eight economies' share of the old in percent, rising together in one order, no total row."""
    t = "SP.TEST.ZS"
    rows = [{**TSF.row(t, {}, "country", c, y, base + 0.3 * i), "value": f"{base + 0.3 * i:.2f}"}
            for c, base in (("USA", 15.0), ("CHN", 11.0), ("BRA", 9.0), ("IDN", 7.0), ("IND", 6.5), ("BGD", 5.5), ("PAK", 4.5), ("NGA", 3.0))
            for i, y in enumerate(YEARS)]
    defs = {"pc": {"scale": 1, "dec": 1, "suffix": "%"}, "story_delta": {"scale": 1, "dec": 1, "suffix": " 个百分点"},
            "story_year": FMT_DEFS["story_year"], "story_times": FMT_DEFS["story_times"], "story_share1": FMT_DEFS["story_share1"]}
    return {"rows": rows, "main": {"table": t, "by": "country"}, "fmts": {**FMTS, "value": "pc"}, "fmt_defs": defs,
            "words": {"measure": "老年人口占比", "unit": "占总人口的百分比"}}


def compose(req, picks=("rank", "movers", "level")):
    FN.COLUMN_MEMBERS = TSF.COLUMN_MEMBERS_ON
    try:
        ids = [c["id"] for c in FN.candidates(req)[1]]
        return FN.compose({**req, "picks": [p for p in picks if p in ids] or ids[:3]}, scene=False)
    finally:
        FN.COLUMN_MEMBERS = 10 ** 6


def page_html(req, composed, names):
    """The column page drawn by the real page child (every layer, then the page), no opening picture."""
    TSF.FMT_DEFS.update(req["fmt_defs"])
    rows, facts = TSF.ledger(req, composed, names)
    spec = {"title": composed["title"], "kicker": req["words"]["measure"], "dek": composed["dek"], "end": composed.get("end"), "source": "s", "refs": [],
            "facts": composed["facts"], "sections": composed["sections"], "tables": {req["main"]["table"]: {"id": req["main"]["table"]}},
            "fmts": {**req["fmt_defs"], "n": {"scale": 1, "dec": 0, "suffix": ""}, "time": {}},
            "hero": {"data": {}, "leaves": composed["leaves"], "style": dict(composed.get("style", {}))}}
    members = req["main"].get("members") or sorted({r["dims"][req["main"]["by"]] for r in req["rows"]})
    line = lambda **kv: json.dumps({"node": "page_story", "panel": {"w": 1140, "h": 0, "frame": None}, "rows": rows,
                                    "knobs": {"spec": spec, "labels": names, "shapes": TSF.SHAPES, "members": members}, **kv}, ensure_ascii=False)
    layers = [x["layer"] for x in composed["sections"]]
    lines = [line(phase="size")] + [line(layer=n) for n in layers]
    go = lambda text: subprocess.run([sys.executable, "-I", "-B", run.__file__], input=text, capture_output=True, text=True, timeout=300, check=True).stdout
    got = [json.loads(x) for x in go("\n".join(lines) + "\n").splitlines()]
    bad = [g for g in got if "refused" in g or "error" in g]
    assert not bad, bad
    bodies = {n: g.get("svg") or g.get("html") for n, g in zip(layers, got[1:])}
    last = json.loads(go("\n".join(lines + [json.dumps({"phase": "page", "layers": bodies, "sizes": {}}, ensure_ascii=False)]) + "\n").splitlines()[-1])
    assert "html" in last, last
    return last["html"], facts


class Counts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.req = counts_request()
        cls.c = compose(cls.req)
        TSF.FMT_DEFS.update(cls.req["fmt_defs"])
        cls.rows, cls.facts = TSF.ledger(cls.req, cls.c, NAMES)

    def test_the_subset_is_the_members_with_both_ends_and_its_n_is_a_fact(self):
        q = FN.Req(self.req)
        y0, y1, codes = FN.ends_subset(q)
        self.assertEqual((y0, y1), ("2016", "2025"))
        self.assertEqual(codes, sorted(c for c, (a, _) in COUNTS.items() if a is not None))   # GG and HH have no 2016 value: left out
        n = self.c["facts"]["sub_n"]
        self.assertEqual((n["op"], sorted(n["filter"][BY])), ("n", codes))
        self.assertEqual(self.facts["sub_n"]["v"], len(codes))
        # the steps draw the subset alone, ranked among it; their line and the shares' print its n
        st = self.c["leaves"]["rank_steps"]
        self.assertEqual(sorted(r["code"] for r in st["rows"]), codes)
        for k, q_ in self.c["facts"].items():
            if k.startswith("st_") and q_.get("op") == "position": self.assertEqual(sorted(q_["filter"][BY]), codes, k)
        secs = {s["id"]: s for s in self.c["sections"]}
        self.assertIn("{sub_n}", secs["steps"]["so"])
        self.assertIn("{sub_n}", secs["shares"]["so"])

    def test_the_n_is_printed_on_the_page(self):
        html, facts = page_html(self.req, self.c, NAMES)
        printed = re.findall(r'data-src="fact:sub_n(?:\.n)?">([^<]*)<', html)
        self.assertTrue(printed and all(p == str(facts["sub_n"]["v"]) for p in printed), printed)
        # the steps' second named row is the page's second colour, declared on the page; the judge holds each colour to one member
        self.assertIn("--accent2:", html)
        got = CM.judge(html, {"title": self.c["title"], "dek": self.c["dek"], "sections": self.c["sections"]})
        self.assertEqual(got["why"], [], got["why"])
        self.assertEqual(got["colours"].get("accent2", {}).get("objects"), [got["title_names"][1]])

    def test_each_share_recomputes_from_the_subsets_total(self):
        f, codes = self.c["facts"], FN.ends_subset(FN.Req(self.req))[2]
        for i, y in enumerate(("2016", "2025")):
            t = f[f"sh_t{i}"]
            self.assertEqual((t.get("op", "value"), sorted(t["filter"][BY]), t["time"]), ("value", codes, y))
            self.assertAlmostEqual(self.facts[f"sh_t{i}"]["v"], sum(r["value"] for r in self.req["rows"] if r["dims"][BY] in codes and r["time"] == y))
        shares = [k for k in f if re.fullmatch(r"sh[01]_[a-z]+", k)]
        self.assertTrue(len(shares) >= 4)
        for k in shares:
            q = f[k]
            self.assertEqual((q["op"], q["b"]), ("share", f"sh_t{k[2]}"), k)
            self.assertAlmostEqual(self.facts[k]["v"], self.facts[q["a"]]["v"] / self.facts[q["b"]]["v"], places=12)
        # the circles draw each share's bare number and print its text: both entries of the share fact
        for it in self.c["leaves"]["nested_circles"]["items"]:
            self.assertEqual((it["a"], it["a_text"]), (f"fact:sh0_{it['code'].lower()}.n", f"fact:sh0_{it['code'].lower()}"))
        # with the shares the members' simple mean is no section (its facts stay for the lead), the page draws no pair bars
        self.assertNotIn("level", [s["id"] for s in self.c["sections"]])
        self.assertNotIn("pair_bars", self.c["leaves"])

    def test_difference_facts_are_minus_facts_of_two_value_facts(self):
        f = self.c["facts"]
        for k, a, b in (("mx_d", "mx_b", "mx_a"),):
            self.assertEqual((f[k]["op"], f[k]["a"], f[k]["b"]), ("minus", a, b))
            self.assertAlmostEqual(self.facts[k]["v"], self.facts[a]["v"] - self.facts[b]["v"])
            self.assertGreater(self.facts[k]["v"], 0)   # "more": the next riser rose
        d = f["dk_hd"]
        self.assertEqual(d["op"], "minus")
        self.assertGreater(self.facts["dk_hd"]["v"], 0)   # the larger end less the smaller: the words say which way
        self.assertIn("{dk_hd}", self.c["dek"])
        self.assertIn("{mx_d}", next(s for s in self.c["sections"] if s["id"] == "movers")["analysis"])

    def test_the_steps_open_on_the_leader_that_fell_and_the_lead_names_the_riser(self):
        secs = [s["id"] for s in self.c["sections"]]
        self.assertIn("steps", secs)
        self.assertNotIn("members", secs)   # one yearly chart a page
        st = next(s for s in self.c["sections"] if s["id"] == "steps")
        self.assertIn("{name.XA}", st["title"])   # first in 2016, third in 2025
        self.assertIn("{name.RR}", st["so"])      # the riser into the top three
        self.assertIn("{name.RR}", self.c["dek"])


def one_colour_each(html, names):
    """{object: {section: {colour}}} of the named objects' chart marks (colour_meaning.named_colours) on a rendered page."""
    return CM.named_colours(CM.ColourPage(html), names)


def stored_request(path, picks=("rank", "ends", "members")):
    """(findings request, names) rebuilt from a stored page_story request (its rows, members, formats and measure words)."""
    real = json.load(open(path, encoding="utf-8"))
    k, sp = real["knobs"], real["knobs"]["spec"]
    rows = [r for r in real["rows"] if "table" in r]
    t = rows[0]["table"]
    dims = {}
    for r in rows:
        for dd, c in r["dims"].items(): dims.setdefault(dd, set()).add(c)
    by = next(dd for dd, cs in dims.items() if set(k["members"]) <= cs)
    fd = {f: v for f, v in real["spec"]["fmts"].items() if f != "time"}
    value = next(f for f in fd if not f.startswith("story_"))
    req = {"rows": rows, "main": {"table": t, "by": by, "members": k["members"], "filter": {dd: next(iter(cs)) for dd, cs in dims.items() if dd != by and len(cs) == 1}},
           "fmts": {**FMTS, "value": value}, "fmt_defs": fd, "words": {"measure": sp["kicker"], "unit": fd[value]["suffix"].strip() or sp["kicker"]}}
    return req, dict(k["labels"])


class OneObjectOneColour(unittest.TestCase):
    def check(self, req, names, picks=("rank", "movers", "level")):
        c = compose(req, picks)
        html, _ = page_html(req, c, names)
        title = list(dict.fromkeys(re.findall(r"\{name\.([A-Za-z0-9_]+)\}", c["title"] if "{name." in c["title"] else c["dek"].split("。")[0])))   # a question or a label h1 names none: the lead's first sentence holds the thesis
        by = one_colour_each(html, title)
        self.assertEqual(len(title), 2, (c["title"], c["dek"]))
        for obj in title:
            cols = {k for ks in by.get(obj, {}).values() for k in ks}
            self.assertEqual(len(cols), 1, (obj, by.get(obj)))          # one colour in every section that marks it
        self.assertEqual({k for ks in by[title[0]].values() for k in ks}, {"accent"})
        self.assertEqual({k for ks in by[title[1]].values() for k in ks}, {"accent2"})
        self.assertGreaterEqual(len(by[title[1]]), 2, by)              # drawn named in two charts at least (the steps and the rank's bars)
        got = CM.judge(html, {"title": c["title"], "dek": c["dek"], "sections": c["sections"]})
        self.assertEqual(got["why"], [])
        return c, html, title

    def test_each_named_member_keeps_one_colour_in_every_chart(self):
        self.check(counts_request(), NAMES)

    def test_a_page_painting_the_second_member_in_two_colours_is_refused(self):
        c, html, (_, second) = self.check(counts_request(), NAMES)
        # the counter-example: the rank's bar of the second member back in the ink (as before 12-04) while the steps keep the second colour
        rank = re.search(r'data-layer="rankbar".*?</svg>', html, re.S)
        bar = re.compile(r'(<rect[^>]*fill=")var\(--accent2\)("[^>]*>)')
        doctored = html[:rank.start()] + bar.sub(r"\1var(--t-title)\2", rank.group(0)) + html[rank.end():]
        self.assertNotEqual(doctored, html)
        by = one_colour_each(doctored, [second])
        self.assertEqual(len({k for ks in by[second].values() for k in ks}), 2, by)
        got = CM.judge(doctored, {"title": c["title"], "dek": c["dek"], "sections": c["sections"]})
        self.assertTrue([w for w in got["why"] if w.startswith(f"(e) {second}")], got["why"])

    @unittest.skipUnless(os.environ.get("Q6_REAL_REQUEST"), "Q6_REAL_REQUEST names no stored page_story request")
    def test_the_real_q6_page_keeps_one_colour_an_object(self):
        req, names = stored_request(os.environ["Q6_REAL_REQUEST"])
        c, _, title = self.check(req, names, ("rank", "ends", "members"))
        self.assertIn("rank_steps", c["leaves"])


class Percent(unittest.TestCase):
    def test_a_percent_with_no_total_and_steady_ranks_has_neither_section(self):
        req = percent_request()
        q = FN.Req(req)
        sub = FN.ends_subset(q)
        self.assertIsNotNone(sub)
        self.assertFalse(FN.summable(q, *sub))
        self.assertIsNone(FN.column_shares(q, sub))
        self.assertIsNone(FN.column_steps(q, sub))
        c = compose(req)
        self.assertFalse({"steps", "shares"} & {s["id"] for s in c["sections"]})

    def test_a_rate_beside_an_aggregate_row_does_not_add_up(self):
        req = percent_request()
        req["fmt_defs"] = {**req["fmt_defs"], "pc": {"scale": 1, "dec": 1, "suffix": ""}, "story_delta": {"scale": 1, "dec": 1, "suffix": ""}}
        req["rows"] += [TSF.row("SP.TEST.ZS", {}, "country", "WLD", y, 10.0) for y in YEARS]   # the world's rate: far under the members' sum
        q = FN.Req({**req, "main": {**req["main"], "members": ["USA", "CHN", "BRA", "IDN", "IND", "BGD", "PAK", "NGA"]}})
        self.assertFalse(FN.summable(q, *FN.ends_subset(q)))


class Words(unittest.TestCase):
    def test_the_new_templates_hold_placeholders_and_no_digit(self):
        keys = [k for k in WD.WORDS if k.startswith(NEW_WORDS)]
        self.assertGreaterEqual(len(keys), 15)
        for k in keys:
            self.assertFalse(re.search(r"[0-9０-９]", re.sub(r"\{[^}]*\}", "", WD.WORDS[k])), k)   # every number a slot (a slot's name may hold one: y0)
            for slot in re.findall(r"\{([^}]*)\}", WD.WORDS[k]): self.assertRegex(slot, r"^[fynlgm]:\w+$", k)

    def test_the_second_colour_is_declared_only_where_a_picture_draws_it(self):
        for n in PAL.NAMES:
            self.assertNotIn("--accent2", PAL.root_css(n))
            self.assertIn("--accent2:" + PAL.accent2(n), PAL.root_css(n, two=True))

    def test_the_judge_refuses_the_second_colour_on_another_member(self):
        css = "<style>:root{--accent:#081F5C;--accent2:#D4A017}</style>"
        svg = lambda code2: ('<section class="sec" data-id="s"><svg width="100" height="40"><rect data-code="AA" x="0" y="0" width="10" height="10" fill="var(--accent)"/>'
                             f'<rect data-code="{code2}" x="0" y="20" width="10" height="10" fill="var(--accent2)"/>'
                             '<text><tspan data-src="name:place:AA">A</tspan></text><text><tspan data-src="name:place:BB">B</tspan></text><text><tspan data-src="name:place:CC">C</tspan></text></svg></section>')
        head = '<header class="hh"><h1><span data-src="name:place:AA">A</span> <b>1</b> <span data-src="name:place:BB">B</span></h1></header>'
        ok = CM.judge(css + head + '<p class="x"><span data-src="name:place:AA">A</span></p>' + svg("BB"))
        self.assertFalse([w for w in ok["why"] if w.startswith("(b2)")], ok["why"])
        bad = CM.judge(css + head + svg("CC"))
        self.assertTrue([w for w in bad["why"] if w.startswith("(b2)")], bad["why"])


if __name__ == "__main__":
    unittest.main()
