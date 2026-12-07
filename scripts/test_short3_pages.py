"""The short-field story (recipe page_short3, 12-05): a question about two or three members over ten years (sm1: Japan, Korea and Singapore,
GDP per head, World Bank NY.GDP.PCAP.CD; sm10: China and India, internet use in percent, IT.NET.USER.ZS) comes out as a three-section page
built from the rows already fetched: who is highest (rankbar), the members' lines over the years (line: who passed whom, else who moved
most) and how the gap between the highest and the lowest changed (pair_bars by period). Second layer only: the recipe's own floor
(knobs.json page_short3.without: two members, three findings) and the short-field angles of findings.py (rank, lines, gap).
Fixtures: scripts/fixtures/short3/*.csv (World Bank rows of the two stand-in runs, public data, no secret).
Checked here (page built offline from the fixtures, drawn by the real page child):
  * three titled sections of three kinds of picture, in the order rank, lines, gap; the lead is the rank, a crossing is told only where two
    members really swapped (sm1: Korea passes Japan; sm10: nobody passes, the line section says who moved most);
  * every number the page prints is a ledger entry whose src is a fact: the page's fact declarations are recomputed here from the data rows
    with this file's own ops (value, minus, times, share, peak) and equal the ledger's text; no digit stands in a word outside an entry;
    every value the data rows do not hold is derived by an op over them, never typed;
  * one accent colour; the three section heads differ in kind (kicker, layer, head words);
  * the recipe's registry entry: its own `without` (members 2), after page_story and before the short fallbacks, page_story's untouched;
  * refusals: one member, a member with a missing year in the run, eight or more members (page_story's field: the short angles stand
    nowhere else), a target row (page_story's), a swap of the two ends (no gap section) all drop the short angles cleanly.
Run: python3 -I -B scripts/test_short3_pages.py"""
import csv
import json
import math
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
LEAVES = os.path.join(HERE, "..", "runtime", "leaves_py")
sys.path.insert(0, LEAVES)
sys.path.insert(0, HERE)
import findings as FN  # noqa: E402
import run  # noqa: E402
import colour_meaning as CM  # noqa: E402
import test_story_findings as TSF  # noqa: E402  (its request/ledger helpers; it also turns the single column off for arcs)

FIX = os.path.join(HERE, "fixtures", "short3")
FMT_DEFS = {"x0": {"scale": 1, "dec": 0, "suffix": ""}, "x1": {"scale": 1, "dec": 1, "suffix": ""}, "yr": {"scale": 1, "dec": 0, "suffix": ""},
            "times": {"scale": 1, "dec": 1, "suffix": ""}}
CASES = {
    "sm1": dict(file="sm1-gdp-pc.csv", table="NY.GDP.PCAP.CD@2", members=["JPN", "KOR", "SGP"], measure="人均GDP", unit="美元/人", fmt="x0",
                names={"JPN": "日本", "KOR": "韩国", "SGP": "新加坡"}, kicker="三国人均GDP"),
    "sm10": dict(file="sm10-internet.csv", table="IT.NET.USER.ZS@2", members=["CHN", "IND"], measure="互联网使用率", unit="占人口百分比", fmt="x1",
                 names={"CHN": "中国", "IND": "印度"}, kicker="互联网使用率"),
}
_peak_original = TSF.compute


def compute_with_peak(facts, rows, members):
    """TSF.compute (the first layer's ops as the offline pages mirror them) with the op peak added (next_facts "peak": each period's total over the
    rows of the filter from..to, the first period holding the most)."""
    peaks = {k: v for k, v in facts.items() if v.get("op") == "peak"}
    out = _peak_original({k: v for k, v in facts.items() if k not in peaks}, rows, members)
    for k, q in peaks.items():
        per = {}
        for r in rows:
            if r.get("table") == q["table"] and q["from"] <= str(r["time"]) <= q["to"] and all(r["dims"].get(a) == b for a, b in q["filter"].items()):
                per[str(r["time"])] = per.get(str(r["time"]), 0.0) + float(r["value"])
        t = max(sorted(per), key=lambda y: per[y])
        out[k] = {"fmt": q["fmt"], "v": per[t], "t": t}
    return out


TSF.compute = compute_with_peak


def load_rows(name, drop=None):
    """The fixture's World Bank rows as the first layer hands them to the findings child (dims {country}, value as the source's text)."""
    c, rows = CASES[name], []
    with open(os.path.join(FIX, c["file"]), encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if drop and (r["country"], r["date"]) in drop: continue
            rows.append({"src": f"series:{c['table']}/{r['country']}:{r['date']}:value", "table": c["table"], "dims": {"country": r["country"]},
                         "time": r["date"], "value": r["value"]})
    return rows


def request(name, rows=None, members=None, extra=None):
    c = CASES[name]
    rows = load_rows(name) if rows is None else rows
    req = {"rows": rows, "main": {"table": c["table"], "by": "country", "members": members or c["members"]},
           "fmts": {"value": c["fmt"], "year": "yr", "times": "times"}, "fmt_defs": FMT_DEFS, "words": {"measure": c["measure"], "unit": c["unit"]}}
    req.update(extra or {})
    return req, dict(c["names"])


PICKS = ["rank", "lines", "gap"]


def candidates(req):
    q, cands, dropped = FN.candidates(req)
    return [c["id"] for c in cands], {d["angle"]: d["why"] for d in dropped}


def build(name, picks=None):
    """(request, names, composed page, the page's html) drawn by the real page child over the composed sections (the picks in PICKS' order, or the order given)."""
    req, names = request(name)
    composed = FN.compose({**req, "picks": picks or PICKS})
    rows, _ = TSF.ledger(req, composed, names)
    spec = {"title": composed["title"], "kicker": CASES[name]["kicker"], "dek": composed["dek"], "end": composed["end"], "source": "s", "refs": [],
            "facts": composed["facts"], "sections": composed["sections"], "tables": {t: {"id": t} for t in sorted({r["table"] for r in req["rows"]})},
            "fmts": {**TSF.FMT_DEFS, **FMT_DEFS, "n": {"scale": 1, "dec": 0, "suffix": ""}, "time": {}},
            "hero": {"data": {}, "leaves": composed["leaves"], "style": dict(composed.get("style", {}))}}
    members = req["main"]["members"]
    line = lambda **kv: json.dumps({"node": "page_short3", "panel": {"w": 1140, "h": 0, "frame": None}, "rows": rows,
                                    "knobs": {"spec": spec, "labels": names, "shapes": TSF.SHAPES, "members": members}, **kv}, ensure_ascii=False)
    go = lambda prog, text: subprocess.run([sys.executable, "-I", "-B", prog], input=text, capture_output=True, text=True, timeout=180, check=True).stdout
    layers = [x["layer"] for x in composed["sections"]]
    lines = [line(phase="size")] + [line(layer=n) for n in layers]
    got = [json.loads(x) for x in go(run.__file__, "\n".join(lines) + "\n").splitlines()]
    assert not [g for g in got if "refused" in g or "error" in g], got
    bodies = {n: g.get("svg") or g.get("html") for n, g in zip(layers, got[1:])}
    # the opening picture (illus_hero) and the strip are other children's work (the real-path replay draws them): this page is the sections alone
    ask = {"phase": "page", "layers": dict(bodies), "sizes": {}, "drawn_as": {}}
    last = json.loads(go(run.__file__, "\n".join(lines + [json.dumps(ask, ensure_ascii=False)]) + "\n").splitlines()[-1])
    assert not last.get("refused"), last
    return req, names, composed, last["html"]


# ---------------------------------------------------------------- an independent recomputation of the page's facts from the data rows

def recompute(composed, rows):
    """{fact key: value} of the page's fact declarations over `rows`, by this file's own reading of the ops (value, minus, times, share, peak)."""
    out = {}

    def one(q):
        hits = [float(r["value"]) for r in rows if r["table"] == q["table"] and r["time"] == q["time"] and all(r["dims"].get(a) == b for a, b in q["filter"].items())]
        assert len(hits) == 1, f"{q}: {len(hits)} rows"
        return hits[0]

    def get(k):
        if k in out: return out[k]
        q = composed["facts"][k]
        op = q.get("op", "value")
        if op == "value": v = one(q)
        elif op == "minus": v = get(q["a"]) - get(q["b"])
        elif op in ("times", "share"): v = get(q["a"]) / get(q["b"])
        elif op == "peak":
            v = max(float(r["value"]) for r in rows if r["table"] == q["table"] and q["from"] <= r["time"] <= q["to"] and all(r["dims"].get(a) == b for a, b in q["filter"].items()))
        else: raise AssertionError(f"{k}: this test does not know op {op}")
        out[k] = v
        return v
    for k in composed["facts"]: get(k)
    return out


def text_of(v, d):
    return f"{v * d['scale']:,.{d['dec']}f}{d['suffix']}"


def headline_apart(html):
    """(h1 numbers, first h2's numbers): the displayed text of the ledger numbers of the headline and of the first section's head (a year is none, nor is a number inside a picture)."""
    nums = lambda x: {re.sub(r"\s", "", t) for k, t in re.findall(r'data-src="(fact:[^"]*)"[^>]*>([^<]*)<', x) if not k.endswith((".y", ".t.y")) and re.search(r"\d", t)}
    return nums(re.search(r"<h1\b.*?</h1>", html, re.S).group(0)), nums(re.search(r"<h2\b.*?</h2>", html, re.S).group(0))


def entries(html):
    """[(src, text)] of every data-src run the page prints."""
    return re.findall(r'data-src="([^"]*)"[^>]*>([^<]*)<', html)


def visible_words(html):
    """The page's visible text with every ledger run, script and style taken out."""
    h = re.sub(r"<(script|style)\b.*?</\1>", "", html, flags=re.S)
    h = re.sub(r'<(tspan|span|b|text)\b[^>]*data-src="[^"]*"[^>]*>[^<]*</\1>', "", h)
    return re.sub(r"<[^>]+>", " ", h)


def accent_colours(html):
    """The distinct hues of the accent family the page paints (its own --accent and the colours of that hue)."""
    m = re.search(r"--accent:\s*(#[0-9a-fA-F]{6})", html)
    return m.group(1).lower() if m else None


class ShortPages(unittest.TestCase):
    pages = {}

    @classmethod
    def setUpClass(cls):
        for n in CASES: cls.pages[n] = build(n)

    def test_three_sections_of_three_kinds_in_order(self):
        for n, (req, names, composed, html) in self.pages.items():
            titled = [s for s in composed["sections"] if s.get("title")]
            self.assertEqual([s["id"] for s in titled], ["rank", "lines", "gap"], n)
            self.assertEqual([s["layer"] for s in titled], ["rankbar", "line", "pair_bars"], n)
            kinds = {s["kicker"] for s in titled}
            self.assertEqual(len(kinds), 3, f"{n}: the three kickers differ: {kinds}")
            heads = {re.sub(r"\{[^}]*\}", "", s["title"]) for s in titled}
            self.assertEqual(len(heads), 3, f"{n}: the three heads' words differ")
            for s in titled:
                self.assertIn(f'data-id="{s["id"]}"', html, f"{n}: {s['id']} is on the page")
            self.assertEqual(composed["arc"]["id"], "lagging", n)
            self.assertEqual(composed["arc"]["picks"], PICKS, n)

    def test_one_section_head_one_number(self):
        for n, (req, names, composed, html) in self.pages.items():
            for s in composed["sections"]:
                if not s.get("title"): continue
                nums = re.findall(r"\{(?!name\.)([a-z_0-9]+)(?:\.t)?\}", "".join(p if isinstance(p, str) else "" for p in [s["title"]]))
                facts_printed = [k for k in nums if not (k.endswith(".t") or k in ("ln_x", "ln_m0", "gp_hi0", "gp_hi1", "ln_jpn", "ln_chn", "ln_ind", "ln_kor", "ln_sgp"))]
                self.assertLessEqual(len(facts_printed), 1, f"{n} {s['id']}: {s['title']}")

    def test_sm1_tells_the_crossing_sm10_the_mover(self):
        t1 = {s["id"]: s["title"] for s in self.pages["sm1"][2]["sections"] if s.get("title")}
        self.assertIn("{name.KOR}在", t1["lines"]); self.assertIn("{name.JPN}", t1["lines"])    # Korea passes Japan (2016: 29k against 40k; 2025: 36.2k against 35.95k)
        t10 = {s["id"]: s["title"] for s in self.pages["sm10"][2]["sections"] if s.get("title")}
        self.assertIn("{name.IND}涨得最多", t10["lines"])   # nobody passes: India moved most
        self.assertIn("缩小", t10["gap"]); self.assertIn("拉大", t1["gap"])

    def test_every_printed_number_is_a_fact_that_recomputes(self):
        for n, (req, names, composed, html) in self.pages.items():
            vals = recompute(composed, req["rows"])
            defs = {**FMT_DEFS, "pct": {"scale": 100, "dec": 0, "suffix": "%"}}
            got = entries(html)
            self.assertTrue(got, n)
            facts_seen = set()
            for src, text in got:
                if not src.startswith("fact:"): continue
                key = src[len("fact:"):]
                base, _, part = key.partition(".")
                self.assertIn(base, composed["facts"], f"{n}: {src} is no fact the page declares")
                facts_seen.add(base)
                d = defs[composed["facts"][base]["fmt"]] if composed["facts"][base]["fmt"] in defs else {"scale": 1, "dec": 0, "suffix": ""}
                if part in ("", "n"):
                    want = text_of(vals[base], d if part == "" else {**d, "suffix": ""})
                    self.assertEqual(text.strip(), want.strip(), f"{n}: {src} prints {text!r}, the rows give {want!r}")
            self.assertGreaterEqual(len(facts_seen), 8, f"{n}: the page prints facts of every section: {sorted(facts_seen)}")

    def test_the_headline_and_the_first_section_head_state_no_common_number_whichever_finding_leads(self):
        """(12-06, handoff a) The headline is the lead finding's conclusion; the first section is that finding's too. Whichever of the three findings leads (rank, lines, gap) and on two
        shapes (sm1: Korea passes Japan; sm10: nobody passes, India moved most) the section's head says another number of the finding than the headline's, never the same sentence."""
        for n in CASES:
            for lead in PICKS:
                picks = [lead] + [p for p in PICKS if p != lead]
                req, names, composed, html = build(n, picks)
                h1, h2 = headline_apart(html)
                self.assertTrue(h1 and h2, f"{n} {lead}: a number in each")
                self.assertEqual(h1 & h2, set(), f"{n} {lead}: the headline {sorted(h1)} and the first head {sorted(h2)} print a number twice")
                first = next(s for s in composed["sections"] if s.get("title"))
                self.assertNotEqual(first["title"], composed["title"], f"{n} {lead}")
                self.assertEqual(first["id"], lead)

    def test_a_quantity_is_the_star_once(self):
        """(12-06) The headline prints the highest and the lowest value; no big-number block, no claim bar and no section head or note
        prints either again outside a picture; the first section says the lowest as a share of the highest; no empty legend band."""
        for n, (req, names, composed, html) in self.pages.items():
            self.assertNotIn("bignums", [s["layer"] for s in composed["sections"]], n)
            self.assertNotIn("thesis_claims", [s["layer"] for s in composed["sections"]], n)
            self.assertNotIn('data-layer="thesis_claims"', html, n)
            self.assertNotIn('data-aside="legend"', html, f"{n}: a legend band with no line in it")
            body = re.sub(r"<(script|style)\b.*?</\1>|<svg\b.*?</svg>", "", html, flags=re.S)   # words and numbers outside the pictures
            ends = [src for src, _ in re.findall(r'data-src="(fact:r_[a-z]+)"[^>]*>([^<]*)<', body)]
            from collections import Counter
            for k, c in Counter(ends).items():
                self.assertLessEqual(c, 2, f"{n}: {k} is printed {c} times outside the pictures (the headline and its dek's year)")
            first = next(s for s in composed["sections"] if s.get("title"))
            self.assertIn("{sh_lo}", first["title"], n)
            self.assertEqual(composed["facts"]["sh_lo"]["op"], "share", n)

    def test_a_date_and_its_word_do_not_break(self):
        """The date number and its word sit in one nowrap span (css .nw) and the page's text keeps the plain space: a no-break space there is
        read back as a plain one by the bake check and refused (12-06, the real path stopped on it)."""
        import story
        seen = 0
        for n, (req, names, composed, html) in self.pages.items():
            self.assertNotIn("\u00a0", html, n)
            for h2 in re.findall(r"<h2\b.*?</h2>", html, flags=re.S):
                self.assertIsNone(re.search(r"\d</span> [\u5e74\u6708\u65e5]", re.sub(r'<span class="nw">.*?</span>', "", h2)), f"{n}: a date and its word outside a nowrap span: {h2[:160]}")
                seen += len(re.findall(r'<span class="nw"><span [^>]*>\d+</span> \u5e74</span>', h2))
        self.assertGreaterEqual(seen, 2)
        css = story.CSS if hasattr(story, "CSS") else open(story.__file__, encoding="utf-8").read()
        # the rule that sets white-space:nowrap lists ".story h2 .nw" among its selectors (other selectors may share the rule)
        self.assertTrue(any(".story h2 .nw" in sel.split(",") for sel in re.findall(r"([^{}]+)\{white-space:nowrap\}", css)), "no rule lists .story h2 .nw with white-space:nowrap")
        # the unit as the page_story heads print it (any story page): wrapped, text unchanged, and counted as one run
        h = '<span data-src="fact:x.t.y">2023</span> 年超过日本，'
        w = story.keep_date_unit(h)
        self.assertEqual(re.sub(r"<[^>]+>", "", w), re.sub(r"<[^>]+>", "", h))
        self.assertEqual([r for r, _ in story.heading_units(w)], ["2023\u00a0年超过日本，"])
        self.assertEqual(story.keep_date_unit('<span data-src="fact:x">98,814</span> 万人'), '<span data-src="fact:x">98,814</span> 万人')

    def test_no_value_outside_the_data(self):
        for n, (req, names, composed, html) in self.pages.items():
            vals = recompute(composed, req["rows"])
            data = {float(r["value"]) for r in req["rows"]}
            # every declared fact is a data value or an op over data values (a value fact is a row, any other fact reads facts)
            for k, q in composed["facts"].items():
                if q.get("op", "value") == "value": self.assertTrue(any(math.isclose(vals[k], x, rel_tol=1e-12) for x in data), f"{n}: {k} is no row")
                else: self.assertIn(q["op"], ("minus", "times", "share", "peak"), f"{n}: {k}")
            for w in re.findall(r"\d+(?:\.\d+)?", visible_words(html)):
                # a digit outside an entry: only a year of a period axis or a 4-digit year is allowed
                self.assertRegex(w, r"^(19|20)\d\d$", f"{n}: a number {w!r} stands outside a ledger entry")

    def test_one_accent(self):
        # the page-good colour judgement (colour_meaning.judge: one accent, on the object the title names, each other colour one thing)
        for n, (req, names, composed, html) in self.pages.items():
            j = CM.judge(html, composed)
            self.assertTrue(j["ok"], f"{n}: {j['why']}")
            self.assertIsNotNone(accent_colours(html), n)


class Registry(unittest.TestCase):
    def test_recipe_has_its_own_floor_and_place(self):
        with open(os.path.join(LEAVES, "knobs.json"), encoding="utf-8") as f: rs = json.load(f)["recipes"]
        names = [r["name"] for r in rs]
        by = {r["name"]: r for r in rs}
        short, story = by["page_short3"], by["page_story"]
        self.assertEqual(short["without"]["members"], 2)
        self.assertEqual(short["without"]["findings"], 3)
        self.assertEqual(story["without"]["members"], 8)   # page_story's own gate is as it was
        self.assertEqual(story["without"]["findings"], 3)
        self.assertEqual(names.index("page_short3"), names.index("page_story") + 1)
        for fallback in ("one_line", "change", "column"): self.assertLess(names.index("page_short3"), names.index(fallback))
        self.assertEqual(sorted(short["eats"]), sorted([*story["eats"], "one_freq"]))   # page_story's shape plus the line leaf's one_freq
        self.assertFalse(short["opening"] or short["strip"])   # (12-06) no opening picture, no strip: a page of three sections
        self.assertEqual(FN.intent(build("sm1")[2])["opening"], False)
        self.assertTrue(story["opening"] and story["strip"])
        self.assertIn("line", short["layers"]); self.assertNotIn("line", story["layers"])

    def test_recipe_is_a_story_kind_the_page_child_draws(self):
        self.assertIn("page_short3", run.STORY_KINDS)
        self.assertEqual(set(run.KINDS["page_short3"][0]), set(run.KINDS["page_story"][0]))


class Refusals(unittest.TestCase):
    def test_both_shapes_stand_with_exactly_three_findings(self):
        for n in CASES:
            ids, why = candidates(request(n)[0])
            self.assertEqual(sorted(ids), ["gap", "lines", "rank"], f"{n}: {why}")

    def test_one_member_refused(self):
        req, _ = request("sm1", members=["SGP"])
        ids, why = candidates(req)
        self.assertEqual(ids, [], why)   # fewer than the recipe's three findings: the shape goes on to the next recipe

    def test_member_with_a_missing_year_refuses_cleanly(self):
        req, _ = request("sm1", rows=load_rows("sm1", drop={("KOR", "2022")}))
        ids, why = candidates(req)
        self.assertNotIn("lines", ids); self.assertNotIn("gap", ids)
        self.assertIn("fewer than 5 years in a row", why["lines"])
        self.assertLess(len(ids), 3)   # the findings minimum is not met: the recipe refuses with "not this shape", nothing is drawn

    def test_a_field_of_eight_or_a_target_is_page_storys(self):
        rows = load_rows("sm1")
        more = []
        for i in range(6):
            more += [{**r, "dims": {"country": f"X{i}"}, "src": r["src"].replace("/JPN:", f"/X{i}:")} for r in rows if r["dims"]["country"] == "JPN"]
        req, _ = request("sm1", rows=rows + more, members=["JPN", "KOR", "SGP"] + [f"X{i}" for i in range(6)])
        ids, why = candidates(req)
        for a in ("lines", "gap"): self.assertNotIn(a, ids); self.assertNotIn(a, why)   # silent: no candidate, no dropped line
        self.assertIn("rank", ids)   # the long page's own angles, not the short ones
        tgt = {"rows": rows + [{"src": "target:t", "table": "targets", "dims": {"country": "SGP"}, "time": "2030", "value": 120000}],
               "target": {"table": "targets", "filter": {"country": "SGP"}, "time": "2030"}}
        req, _ = request("sm1", rows=tgt["rows"], extra={"target": tgt["target"]})
        ids, why = candidates(req)
        for a in ("lines", "gap"): self.assertNotIn(a, ids); self.assertNotIn(a, why)   # silent: no candidate, no dropped line

    def test_gap_refused_where_the_two_ends_swap(self):
        rows = [r for r in load_rows("sm1") if r["dims"]["country"] in ("JPN", "KOR")]
        req, _ = request("sm1", rows=rows, members=["JPN", "KOR"])
        ids, why = candidates(req)
        self.assertIn("swap places", why["gap"])   # Korea ends above Japan after starting below it: no bar from 0
        self.assertIn("lines", ids)


if __name__ == "__main__":
    unittest.main()
