"""The named field (12-06, recipe wants all_places): a question about one named place (sm2: Indonesia's population over ten years, sm5:
Poland's GDP) gets the table's other places fetched beside it, and the page tells the named place set in the whole field:
  * section 1, where it stands among all the members and how it compares with their average (rank bars of the top three, the place and the
    bottom two, the place in the accent); the head says a number the headline does not (the place as a multiple or a share of the average);
  * section 2, its own line over the years (rose or fell by how much);
  * section 3, its gap to the average at the first and the last year, bars from zero and the bracket between them;
  * the focus, the heads and the subjects stay the named place, never "who is highest of all"; no claim bar and no big numbers;
  * every number printed is a ledger entry whose fact is recomputed here from the data rows with this file's own reading (value, minus, times,
    share, mean, position, n, peak); no digit stands in a word outside an entry;
  * refusals: no named place, a field of fewer than eight members, a target row, a place that crosses the average between its ends.
Fixture: the World Bank GDP (current US$) rows of scripts/fixtures/data_prepare/worldbank/gdp.json (public data), twelve economies of them.
Run: python3 -I -B scripts/test_named_field_pages.py"""
import json
import math
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)
import findings as FN  # noqa: E402
import run  # noqa: E402
import test_short3_pages as T3  # noqa: E402
import test_story_findings as TSF  # noqa: E402

TABLE = "NY.GDP.MKTP.CD@2"
CODES = ["JPN", "KOR", "SGP", "IDN", "CHN", "IND", "DEU", "FRA", "BRA", "USA", "GBR", "ITA"]
NAMES = {"JPN": "日本", "KOR": "韩国", "SGP": "新加坡", "IDN": "印度尼西亚", "CHN": "中国", "IND": "印度", "DEU": "德国", "FRA": "法国", "BRA": "巴西", "USA": "美国", "GBR": "英国", "ITA": "意大利"}
FMT = {"x0": {"scale": 1e-9, "dec": 0, "suffix": " 十亿美元"}}


def load_rows(codes=CODES):
    with open(os.path.join(HERE, "fixtures", "data_prepare", "worldbank", "gdp.json"), encoding="utf-8") as fh: d = json.load(fh)[1]
    rows = []
    for r in d:
        c = r["countryiso3code"]
        if c in codes and r["value"] is not None:
            rows.append({"src": f"series:{TABLE}/{c}:{r['date']}:value", "table": TABLE, "dims": {"country": c}, "time": r["date"], "value": str(r["value"])})
    return rows


def request(named=("IDN",), rows=None, extra=None, members=None):
    rows = load_rows() if rows is None else rows
    main = {"table": TABLE, "by": "country", "named": list(named)}
    if members is not None: main["members"] = members
    req = {"rows": rows, "main": main, "fmts": {"value": "x0", "year": "yr", "times": "times"}, "fmt_defs": {**T3.FMT_DEFS, **FMT},
           "words": {"measure": "GDP", "unit": "现价美元"}}
    req.update(extra or {})
    return req


PICKS = ["rank", "lines", "gap"]


def build(named=("IDN",), req=None, names=None, picks=None):
    req = request(named) if req is None else req
    composed = FN.compose({**req, "picks": picks or PICKS})
    names = dict(NAMES if names is None else names)
    rows, _ = TSF.ledger(req, composed, names)
    spec = {"title": composed["title"], "kicker": "GDP", "dek": composed["dek"], "end": composed["end"], "source": "s", "refs": [],
            "facts": composed["facts"], "sections": composed["sections"], "tables": {req["main"]["table"]: {"id": req["main"]["table"]}},
            "fmts": {**TSF.FMT_DEFS, **T3.FMT_DEFS, **FMT, "n": {"scale": 1, "dec": 0, "suffix": ""}, "time": {}},
            "hero": {"data": {}, "leaves": composed["leaves"], "style": dict(composed.get("style", {}))}}
    members = sorted({r["dims"][req["main"]["by"]] for r in req["rows"]})
    line = lambda **kv: json.dumps({"node": "page_short3", "panel": {"w": 1140, "h": 0, "frame": None}, "rows": rows,
                                    "knobs": {"spec": spec, "labels": names, "shapes": TSF.SHAPES, "members": members}, **kv}, ensure_ascii=False)
    go = lambda text: subprocess.run([sys.executable, "-I", "-B", run.__file__], input=text, capture_output=True, text=True, timeout=180, check=True).stdout
    layers = [x["layer"] for x in composed["sections"]]
    got = [json.loads(x) for x in go("\n".join([line(phase="size")] + [line(layer=n) for n in layers]) + "\n").splitlines()]
    assert not [g for g in got if "refused" in g or "error" in g], got
    bodies = {n: g.get("svg") or g.get("html") for n, g in zip(layers, got[1:])}
    ask = {"phase": "page", "layers": dict(bodies), "sizes": {}, "drawn_as": {}}
    last = json.loads(go("\n".join([line(phase="size")] + [line(layer=n) for n in layers] + [json.dumps(ask, ensure_ascii=False)]) + "\n").splitlines()[-1])
    assert not last.get("refused"), last
    return req, composed, last["html"]


def recompute(composed, rows):
    """{fact key: value} of the page's fact declarations over `rows`, by this file's own reading of the ops."""
    out = {}

    def sel(q):
        f = q.get("filter") or {}
        return [r for r in rows if r["table"] == q["table"] and all((r["dims"].get(a) == b if not isinstance(b, list) else r["dims"].get(a) in b) for a, b in f.items())]

    def get(k):
        if k in out: return out[k]
        q = composed["facts"][k]
        op = q.get("op", "value")
        if op == "value":
            hits = [float(r["value"]) for r in sel(q) if r["time"] == q["time"]]
            assert len(hits) == 1, f"{k}: {len(hits)} rows"
            v = hits[0]
        elif op == "minus": v = get(q["a"]) - get(q["b"])
        elif op == "times": v = get(q["a"]) / get(q["b"])
        elif op == "share": v = get(q["a"]) / get(q["b"])
        elif op == "mean":
            vals = [float(r["value"]) for r in sel(q) if r["time"] == q["within"]]
            v = sum(vals) / len(vals)
        elif op == "position":
            at = {r["dims"][q["by"]]: float(r["value"]) for r in sel(q) if r["time"] == q["time"]}
            v = 1 + sum(1 for x in at.values() if x > at[q["code"]])
        elif op == "n": v = len({r["dims"][q["by"]] for r in sel(q) if r["time"] == q["time"]})
        elif op == "peak": v = max(float(r["value"]) for r in sel(q) if q["from"] <= r["time"] <= q["to"])
        else: raise AssertionError(f"{k}: this test does not know op {op}")
        out[k] = v
        return v
    for k in composed["facts"]: get(k)
    return out


def text_of(v, d): return f"{v * d['scale']:,.{d['dec']}f}{d['suffix']}"


class NamedField(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = {"IDN": build(("IDN",)), "KOR_JPN": build(("KOR", "JPN"))}

    def test_a_named_field_is_told_by_three_angles_of_the_named_places(self):
        req = request()
        q, cands, dropped = FN.candidates(req)
        self.assertEqual(sorted(c["id"] for c in cands), ["gap", "lines", "rank"])
        self.assertEqual(dropped, [])   # the other angles of a wide field say nothing here: no dropped line
        for c in cands: self.assertEqual(c["about"][0], "IDN" if c["id"] != "gap" else "IDN")

    def test_three_sections_and_the_headline_prints_the_rank_once(self):
        for n, (req, composed, html) in self.pages.items():
            layers = [s["layer"] for s in composed["sections"]]
            self.assertEqual(layers, ["rankbar", "line", "pair_bars", "risk_notes"], n)
            self.assertNotIn("thesis_claims", html); self.assertNotIn("bignums", [s["layer"] for s in composed["sections"]])
            self.assertIn("{pl_pos}", composed["title"]); self.assertIn("{pl_n}", composed["title"])
            first = composed["sections"][0]["title"]
            self.assertNotIn("{pl_pos}", first)   # the section head says another thing: the place against the field's average
            self.assertRegex(first, r"\{pl_x\}")
            self.assertIn("全体平均的", first)
            self.assertIs(composed["opening"], False)

    def test_the_headline_and_the_first_section_head_state_no_common_number_whichever_finding_leads(self):
        """(12-06, handoff a) sm2's page led by its gap (the real path's pick) said the headline's sentence and number again as its first head: whichever of rank, lines, gap leads, on one named
        place and on two, the first section's head states another number than the headline's."""
        for named in (("IDN",), ("KOR", "JPN")):
            for lead in PICKS:
                req, composed, html = build(named, picks=[lead] + [p for p in PICKS if p != lead])
                h1, h2 = T3.headline_apart(html)
                self.assertTrue(h1 and h2, f"{named} {lead}")
                self.assertEqual(h1 & h2, set(), f"{named} {lead}: the headline {sorted(h1)} and the first head {sorted(h2)} print a number twice")
                self.assertEqual(next(s for s in composed["sections"] if s.get("title"))["id"], lead)

    def test_the_subject_of_every_section_is_the_named_place(self):
        req, composed, html = self.pages["IDN"]
        for s in composed["sections"]:
            if s.get("title"): self.assertIn("name.IDN", s["title"] + (s.get("text") or ""), s["id"])
        rank = composed["leaves"]["rankbar"]
        self.assertEqual(rank["highlight"], "IDN")
        self.assertIn("IDN", [r["code"] for r in rank["rows"]])
        self.assertEqual(len(rank["rows"]), 12)   # a field of up to RANK_ALL members: every member is a bar
        self.assertEqual([x["code"] for x in composed["leaves"]["line"]["series"]], ["IDN"])
        req2, composed2, html2 = self.pages["KOR_JPN"]
        self.assertEqual(sorted(x["code"] for x in composed2["leaves"]["line"]["series"]), ["JPN", "KOR"])

    def test_every_printed_number_is_a_fact_that_recomputes(self):
        for n, (req, composed, html) in self.pages.items():
            vals = recompute(composed, req["rows"])
            defs = {**T3.FMT_DEFS, **FMT, "pct": {"scale": 100, "dec": 0, "suffix": "%"}, "n": {"scale": 1, "dec": 0, "suffix": ""}}
            seen = set()
            for src, text in re.findall(r'data-src="([^"]*)"[^>]*>([^<]*)<', html):
                if not src.startswith("fact:"): continue
                base, _, part = src[len("fact:"):].partition(".")
                self.assertIn(base, composed["facts"], f"{n}: {src}")
                seen.add(base)
                d = defs.get(composed["facts"][base]["fmt"], {"scale": 1, "dec": 0, "suffix": ""})
                if part in ("", "n"):
                    want = text_of(vals[base], d if part == "" else {**d, "suffix": ""})
                    self.assertEqual(text.strip(), want.strip(), f"{n}: {src}")
            for must in ("pl_pos", "pl_n", "pl_x", "gp_d"): self.assertIn(must, seen, f"{n}: {must} is printed")
            self.assertEqual(vals["pl_n"], len({r["dims"]["country"] for r in req["rows"] if r["time"] == "2025"}))

    def test_the_rank_is_the_places_rank_among_the_field_at_its_last_year(self):
        req, composed, html = self.pages["IDN"]
        at = {r["dims"]["country"]: float(r["value"]) for r in req["rows"] if r["time"] == "2025"}
        want = 1 + sum(1 for v in at.values() if v > at["IDN"])
        self.assertEqual(recompute(composed, req["rows"])["pl_pos"], want)

    def test_refusals(self):
        # no named place: a wide field is the plain pages' (the named angles stand nowhere else)
        q, cands, dropped = FN.candidates(request(named=()))
        self.assertNotIn("lines", [c["id"] for c in cands]); self.assertNotIn("lines", [d["angle"] for d in dropped])
        # fewer than eight members: no named field
        small = [r for r in load_rows() if r["dims"]["country"] in ("IDN", "JPN", "KOR", "SGP", "CHN")]
        q, cands, dropped = FN.candidates(request(rows=small))
        self.assertFalse(FN.named_field(q))
        # a place that crosses the average between its two ends: no gap bars (they start at 0), the ribbon of the two lines is its gap section
        rows = load_rows()
        for r in rows:
            if r["dims"]["country"] == "IDN" and r["time"] == "2016": r["value"] = "9e13"
        q, cands, dropped = FN.candidates(request(rows=rows))
        self.assertEqual({c["id"]: c["layer"] for c in cands}["gap"], "gap_ribbon")
        self.assertEqual({c["id"]: c["layer"] for c in FN.candidates(request())[1]}["gap"], "pair_bars")   # a place that keeps its side keeps the bars

    def test_the_recipe_declares_its_wants_after_page_short3_and_draws_no_opening_or_strip(self):
        import knobs
        names = [r["name"] for r in knobs.RECIPES]
        r = next(r for r in knobs.RECIPES if r["name"] == "page_named")
        self.assertEqual(names.index("page_named"), names.index("page_short3") + 1)
        self.assertEqual(r["wants"], ["all_places"])
        self.assertEqual((r["without"]["members"], r["without"]["findings"]), (8, 3))
        self.assertNotIn("members_max", r["without"])   # the field after the fetch is wide: only its minimum is held
        self.assertFalse(r["opening"] or r["strip"])
        self.assertIn("page_named", run.STORY_KINDS)
        self.assertNotIn("page_named", run.OPENING_SLOT); self.assertNotIn("page_named", run.STRIP_SLOT)
        # the only recipes that want rows: page_short3 (12-06, the field beside its two or three named places, its main capped by
        # members_max so it is never widened) and this one (its main widened to the whole field)
        self.assertEqual([x["name"] for x in knobs.RECIPES if x.get("wants")], ["page_short3", "page_named"])
        self.assertEqual([x["name"] for x in knobs.RECIPES if x.get("wants") and "members_max" not in x["without"]], ["page_named"])   # no other recipe widens its field

    def test_the_line_reading_line_counts_the_lines_drawn(self):
        """One named place draws one line: the reading line must not say 'each line is one member' (it said so on sm2's page)."""
        req, composed, html = self.pages["IDN"]
        text = next(s["text"] for s in composed["sections"] if s["id"] == "lines")
        self.assertNotIn("每条线", text)
        self.assertIn("这条线", text)
        req2, composed2, html2 = self.pages["KOR_JPN"]
        self.assertIn("每条线", next(s["text"] for s in composed2["sections"] if s["id"] == "lines"))

    def test_a_second_shape_an_index_over_five_years_says_the_difference_not_a_multiple(self):
        """sm5's shape: a chain-linked index (2020 = 100) of nine members over five years (Eurostat nama_10_gdp): every member lies near the
        average, so section 1 says how many points above the average and a gap that crosses the average is refused."""
        tab, geos, rows = "nama_10_gdp@1", ["PL", "DE", "FR", "IT", "ES", "NL", "SE", "AT", "BE"], []
        for i, g in enumerate(geos):
            for j, y in enumerate(range(2021, 2026)):
                v = 100 + (j + 1) * (1.0 + 0.35 * ((i * 7) % 5)) + (2 if g == "PL" else 0) * j
                rows.append({"src": f"series:{tab}/{g}:{y}:value", "table": tab, "dims": {"geo": g}, "time": str(y), "value": str(round(v, 1))})
        req = {"rows": rows, "main": {"table": tab, "by": "geo", "named": ["PL"]}, "fmts": {"value": "x1", "year": "yr", "times": "times"},
               "fmt_defs": dict(T3.FMT_DEFS), "words": {"measure": "实际GDP指数", "unit": "指数"}}
        q, cands, dropped = FN.candidates(req)
        self.assertTrue(FN.named_field(q))
        self.assertEqual(sorted(c["id"] for c in cands), ["gap", "lines", "rank"])   # PL crosses the average: no gap bar from 0, the gap ribbon in its place
        self.assertEqual(dropped, [])
        composed = FN.compose({**req, "picks": ["rank", "lines"]})
        self.assertEqual(composed["facts"]["pl_x"]["op"], "minus")
        self.assertIn("比全体平均", composed["sections"][0]["title"])
        self.assertEqual(recompute(composed, rows)["pl_n"], 9)

    # ---- (12-06) the gap ribbon: the named place's line against the field's simple average, the gap filled, the crossing year (else the widest) marked
    @staticmethod
    def index_rows(tab, geos, named_vals, years, field=lambda i, j: 100 + (j + 1) * (1.0 + 0.35 * ((i * 7) % 5))):
        rows = []
        for i, g in enumerate(geos):
            for j, y in enumerate(years):
                v = named_vals[j] if g == "PL" else field(i, j)
                rows.append({"src": f"series:{tab}/{g}:{y}:value", "table": tab, "dims": {"geo": g}, "time": str(y), "value": str(round(v, 1))})
        return rows

    @staticmethod
    def index_request(rows, tab="nama_10_gdp@1"):
        return {"rows": rows, "main": {"table": tab, "by": "geo", "named": ["PL"]}, "fmts": {"value": "x1", "year": "yr", "times": "times"},
                "fmt_defs": dict(T3.FMT_DEFS), "words": {"measure": "实际GDP指数", "unit": "指数"}}

    GEOS = ["PL", "DE", "FR", "IT", "ES", "NL", "SE", "AT", "BE"]

    def ribbon_page(self, named_vals, years=range(2021, 2026), field=None):
        tab = "nama_10_gdp@1"
        rows = self.index_rows(tab, self.GEOS, named_vals, years, **({"field": field} if field else {}))
        req = self.index_request(rows)
        q, cands, dropped = FN.candidates(req)
        by = {c["id"]: c for c in cands}
        return req, rows, by, dropped

    def check_ribbon(self, rows, c, years, kind, at_year):
        """The finding's picture and facts against this file's own reading of the rows."""
        ys = [str(y) for y in years]
        member = lambda g, y: float(next(r["value"] for r in rows if r["dims"]["geo"] == g and r["time"] == y))
        sv = [member("PL", y) for y in ys]
        av = [sum(member(g, y) for g in self.GEOS) / len(self.GEOS) for y in ys]
        d = [a - b for a, b in zip(sv, av)]
        self.assertEqual(c["layer"], "gap_ribbon")
        mark = c["data"]["mark"]
        self.assertEqual((mark["kind"], ys[mark["at"]]), (kind, at_year))
        if kind == "cross":   # the first year from which the place is on its last side for good, by brute force
            want = next(i for i in range(len(d)) if all((x > 0) == (d[-1] > 0) and x != 0 for x in d[i:]))
            self.assertEqual(ys[want], at_year)
        else:
            self.assertEqual(max(range(len(d)), key=lambda i: (abs(d[i]), -i)), mark["at"])
        avg = c["data"]["series"][1]
        self.assertEqual((avg["code"], sorted(avg["mean_of"]["codes"])), ("avg", sorted(self.GEOS)))   # the simple mean of every member, the place among them
        self.assertEqual(c["data"]["focus"], "PL")
        self.assertEqual(c["data"]["series"][0]["code"], "PL")
        # every fact recomputes from the rows
        vals = recompute({"facts": c["facts"]}, rows)
        self.assertAlmostEqual(vals["gr_a1"], av[-1]); self.assertAlmostEqual(vals["gr_s1"], sv[-1])
        self.assertAlmostEqual(vals["gr1"], abs(d[-1])); self.assertAlmostEqual(vals["gr0"], abs(d[0]))
        self.assertAlmostEqual(vals["gr_m"], abs(d[mark["at"]]))
        self.assertGreaterEqual(vals["gr_ax"], max(max(sv), max(av)))   # the axis covers both lines
        self.assertEqual(c["facts"]["gr_m"]["op"], "minus")
        self.assertEqual(c["facts"]["gr_a0"]["op"], "mean")
        self.assertEqual(c["risks"][0], FN.ST("story.risk.simple_mean"))   # the average is said to be the simple mean, not weighted
        return d

    def test_the_ribbon_marks_the_year_the_place_crosses_the_average(self):
        years = range(2021, 2026)
        req, rows, by, dropped = self.ribbon_page([102.0, 103.0, 104.0, 105.0, 106.0])   # the field's mean rises faster: above at the first years, below at the end
        self.assertEqual(dropped, [])
        mark_year = by["gap"]["data"]["periods"][by["gap"]["data"]["mark"]["at"]].rsplit(":", 1)[1]
        d = self.check_ribbon(rows, by["gap"], years, "cross", mark_year)
        self.assertGreater(d[0], 0); self.assertLess(d[-1], 0)
        self.assertEqual(mark_year, "2022")   # the place is 0.2 above the mean at 2021 (102.0 against 101.8), under it from 2022 (103.0 against 103.4) to the end
        composed = FN.compose({**req, "picks": ["rank", "lines", "gap"]})
        self.assertEqual([s["layer"] for s in composed["sections"]], ["rankbar", "line", "gap_ribbon", "risk_notes"])
        gap = next(s for s in composed["sections"] if s["id"] == "gap")
        self.assertIn("低于全体平均", gap["title"]); self.assertRegex(gap["title"], r"\{gr_sm\.t\}")
        self.assertIn("{gr1}", gap["title"])   # the gap at the last year, a points fact (the index's difference, not a percent)
        self.assertNotIn("%", gap["title"] + gap["text"])
        self.assertEqual(composed["facts"]["gr1"]["fmt"], "x1")
        self.assertEqual(recompute(composed, rows)["pl_n"], 9)

    def test_a_place_that_stays_on_one_side_gets_the_widest_year(self):
        # a level series (billions, no crossing): the place stays above the average, the gap is widest at the last year
        years = range(2018, 2026)
        req, rows, by, dropped = self.ribbon_page([300 + 40 * j for j in range(8)], years=years, field=lambda i, j: 100 + 5 * (i + 1) * (j + 1))
        gap = by["gap"]
        self.assertEqual(gap["layer"], "pair_bars")   # it keeps its side: the bars are still its gap section
        # the ribbon itself is the fallback of the same id; where the bars are refused (the gap's change prints as 0) it is built too
        r, why = FN.avg_gap_ribbon(FN.Req(req))
        self.assertIsNotNone(r, why)
        d = self.check_ribbon(rows, r, years, "widest", "2025")
        self.assertTrue(all(x > 0 for x in d))
        self.assertEqual(r["title"][0], ("n", "PL"))
        self.assertIn(("w", "与全体平均相差最多的是 "), r["title"])   # widest_above: the year is the one the headline names, the gap above the average
        # a place that dips below in between and ends above the way it began is no crossing: the widest year is marked, never a "cross"
        req, rows, by, dropped = self.ribbon_page([105.0, 96.0, 90.0, 99.0, 112.0], field=lambda i, j: 100 + (j + 1) * 0.5)
        r, why = FN.avg_gap_ribbon(FN.Req(req))
        self.assertEqual(r["data"]["mark"]["kind"], "widest")
        self.assertEqual(r["data"]["periods"][r["data"]["mark"]["at"]].rsplit(":", 1)[1], "2023")

    def test_the_ribbon_refuses_a_series_too_short_a_thin_field_and_a_negative_value(self):
        # three years: no named field angle tells (the place needs SM_YEARS years in a row)
        req, rows, by, dropped = self.ribbon_page([100.0, 101.0, 102.0], years=range(2023, 2026))
        r, why = FN.avg_gap_ribbon(FN.Req(req))
        self.assertIsNone(r); self.assertIn("fewer than", why)
        self.assertNotIn("gap", by)
        self.assertIn("gap", [x["angle"] for x in dropped])
        # a place level with the average at every year
        req, rows, by, dropped = self.ribbon_page([100 + (j + 1) * 1.0 for j in range(5)], field=lambda i, j: 100 + (j + 1) * 1.0)
        r, why = FN.avg_gap_ribbon(FN.Req(req))
        self.assertIsNone(r); self.assertIn("level", why)
        # a member below 0: the axis starts at 0
        req, rows, by, dropped = self.ribbon_page([102.0, 103.0, 104.0, 105.0, 99.0], field=lambda i, j: (-1.0 if (i, j) == (3, 2) else 100 + (j + 1) * 1.0))
        r, why = FN.avg_gap_ribbon(FN.Req(req))
        self.assertIsNone(r); self.assertIn("below 0", why)

    def test_the_ribbon_page_is_drawn_whole_with_its_three_sections(self):
        req, rows, by, dropped = self.ribbon_page([102.0, 103.0, 104.0, 105.0, 106.0])
        req, composed, html = build(("PL",), req, {g: "国" + g.lower() for g in self.GEOS} | {"PL": "波兰"}, ["rank", "lines", "gap"])
        self.assertEqual(html.count('data-layer="gap_ribbon"'), 1)
        self.assertIn("成员国简单平均", html)
        self.assertEqual(html.count('data-layer="line"'), 1)

    # ---- (12-06) a long rank: the first ten bars, a line of the rest, every member a dot, the named member marked
    @staticmethod
    def long_page(kind, named=None):
        if kind == "wb":   # the World Bank's 217 economies of the fixture
            with open(os.path.join(HERE, "fixtures", "data_prepare", "worldbank", "gdp.json"), encoding="utf-8") as fh: d = json.load(fh)[1]
            codes = sorted({r["countryiso3code"] for r in d if r["countryiso3code"]})
            req = request(rows=load_rows(codes))
            names = {**{c: c.upper() + "国" for c in codes}, **NAMES}
            names = {c: n.replace("USA国", "美国") for c, n in names.items()}
            return build((named or "IDN",), req, names)
        tab, geos, rows = "nama_10_gdp@1", [f"G{i:02d}" for i in range(27)], []
        for i, g in enumerate(geos):
            for j, y in enumerate(range(2021, 2026)):
                v = 100 + (j + 1) * (1.0 + 0.3 * ((i * 7) % 11)) + i * 0.1
                rows.append({"src": f"series:{tab}/{g}:{y}:value", "table": tab, "dims": {"geo": g}, "time": str(y), "value": str(round(v, 1))})
        req = {"rows": rows, "main": {"table": tab, "by": "geo", "named": [named or "G05"]}, "fmts": {"value": "x1", "year": "yr", "times": "times"},
               "fmt_defs": dict(T3.FMT_DEFS), "words": {"measure": "实际GDP指数", "unit": "指数"}}
        return build((named or "G05",), req, {g: "国" + g.lower() for g in geos}, ["rank", "lines"])

    @staticmethod
    def top_member(kind):
        """The member standing first in the long page's last year (a named place among the bars)."""
        req, _, _ = NamedField.long_page(kind)
        y = max(r["time"] for r in req["rows"]); by = req["main"]["by"]
        return max((r for r in req["rows"] if r["time"] == y), key=lambda r: float(r["value"]))["dims"][by]

    def test_the_omit_words_and_named_lines_stand_clear_of_every_line_in_the_browser(self):
        # (12-06) the omit words stood a hair under the rule and the bake refused the page ("line: ... x line (rankbar)")
        import bake
        if not (sys.platform == "darwin" and bake.chrome()): self.skipTest("Chrome on macOS")
        for kind, named in (("wb", "IDN"), ("eu", "G05")):
            for who in (named, self.top_member(kind)):
                _, composed, html = self.long_page(kind, who)
                got = bake.bake({"html": html, "ready": "", "width": 1440})
                self.assertNotIn("error", got, (kind, who, got.get("error")))
                self.assertIn("omit_tail", composed["leaves"]["rankbar"])

    def check_long(self, kind, named):
        req, composed, html = self.long_page(kind)
        layers = [s["layer"] for s in composed["sections"]]
        self.assertEqual(layers[:2], ["rankbar", "dot_strip"], kind)   # the strip is the rank's part, right under it
        by = req["main"]["by"]; y = max(r["time"] for r in req["rows"])
        at = {r["dims"][by]: float(r["value"]) for r in req["rows"] if r["time"] == y}
        n = len(at); self.assertGreater(n, 24)
        order = sorted(at, key=lambda c: (-at[c], c))
        rank, strip = composed["leaves"]["rankbar"], composed["leaves"]["dot_strip"]
        self.assertEqual([r["code"] for r in rank["rows"]], order[:10])   # ten bars, not the named place and the ends
        self.assertEqual(rank["highlight"], named if named in order[:10] else order[0])
        bars = re.findall(r"<svg.*?</svg>", html, flags=re.S)[0]
        accent_bars = re.findall(r'<rect[^>]*fill="var\(--accent\)"', bars)
        self.assertEqual(len(accent_bars), 1 if named in order[:10] else 0)   # one accent bar for a named place among the bars, none where it is past them
        vals = recompute(composed, req["rows"])
        self.assertEqual(vals["pl_n"], n); self.assertEqual(vals["pl_top"], 10); self.assertEqual(vals["pl_rest"], n - 10)
        self.assertIn("fact:pl_rest", json.dumps(rank["omit_tail"]["omit"]))
        self.assertIn("另有", html); self.assertIn("见下图", html)
        self.assertEqual(sorted(r["code"] for r in strip["rows"]), sorted(at))   # one dot a member
        self.assertEqual(strip["lead"], [named]); self.assertEqual(html.count('data-leader="lead'), 1)
        self.assertGreaterEqual(len(re.findall(r"<circle", re.findall(r"<svg.*?</svg>", html, flags=re.S)[1])), n)   # a dot a member in the strip
        out = [c for c in [named] if c not in order[:10]]
        self.assertEqual(len(rank["omit_tail"]["lines"]), len(out))
        for c in out:
            self.assertEqual(vals["pl_pos"], 1 + sum(1 for v in at.values() if v > at[c]))
            self.assertIn("第", html)
        # every printed number recomputes
        defs = {**T3.FMT_DEFS, **FMT, "pct": {"scale": 100, "dec": 0, "suffix": "%"}, "n": {"scale": 1, "dec": 0, "suffix": ""}}
        seen = set()
        for src, text in re.findall(r'data-src="([^"]*)"[^>]*>([^<]*)<', html):
            if not src.startswith("fact:"): continue
            base, _, part = src[len("fact:"):].partition(".")
            self.assertIn(base, composed["facts"], src); seen.add(base)
            d = defs.get(composed["facts"][base]["fmt"], {"scale": 1, "dec": 0, "suffix": ""})
            if part in ("", "n"):
                want = text_of(vals[base], d if part == "" else {**d, "suffix": ""})
                self.assertEqual(text.strip(), want.strip(), f"{kind}: {src}")
        for must in ("pl_rest", "pl_top", "pl_n", "pl_pos"): self.assertIn(must, seen, f"{kind}: {must} is printed")

    def test_a_long_rank_of_217_economies_draws_ten_bars_and_a_dot_a_member(self):
        self.check_long("wb", "IDN")

    def test_a_long_rank_of_27_members_draws_ten_bars_and_a_dot_a_member(self):
        self.check_long("eu", "G05")

    def test_a_field_of_24_members_draws_every_member_as_a_bar(self):
        tab, geos, rows = "nama_10_gdp@1", [f"G{i:02d}" for i in range(24)], []
        for i, g in enumerate(geos):
            for j, y in enumerate(range(2021, 2026)):
                rows.append({"src": f"series:{tab}/{g}:{y}:value", "table": tab, "dims": {"geo": g}, "time": str(y), "value": str(round(100 + (j + 1) * (1.0 + 0.3 * ((i * 7) % 11)) + i * 0.1, 1))})
        req = {"rows": rows, "main": {"table": tab, "by": "geo", "named": ["G05"]}, "fmts": {"value": "x1", "year": "yr", "times": "times"},
               "fmt_defs": dict(T3.FMT_DEFS), "words": {"measure": "实际GDP指数", "unit": "指数"}}
        req, composed, html = build(("G05",), req, {g: "国" + g.lower() for g in geos}, ["rank", "lines"])
        self.assertEqual([s["layer"] for s in composed["sections"]][0], "rankbar")
        self.assertNotIn("dot_strip", [s["layer"] for s in composed["sections"]])
        rank = composed["leaves"]["rankbar"]
        self.assertEqual(sorted(r["code"] for r in rank["rows"]), sorted(geos))
        self.assertNotIn("omit_tail", rank); self.assertNotIn("omit", rank)
        self.assertEqual(len(re.findall(r'<rect[^>]*fill="var\(--accent\)"', re.findall(r"<svg.*?</svg>", html, flags=re.S)[0])), 1)   # the named place's bar alone is the accent's
        self.assertEqual(composed["facts"]["pl_n"]["op"], "n")
        self.assertNotIn("pl_top", composed["facts"])

    def test_a_target_row_is_page_storys(self):
        req = request(extra={"target": {"table": TABLE, "filter": {"country": "IDN"}, "time": "2030", "value": "9e12"}})
        q, cands, dropped = FN.candidates(req)
        self.assertFalse(FN.named_field(q))


if __name__ == "__main__":
    unittest.main()
