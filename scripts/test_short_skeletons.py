"""The short skeletons (12-06, works/critic-1201/short-skeletons-1206.md): a question that names two or three objects is told by a skeleton, and
skeletons A "Ratio" (class SkeletonA: four or five sections, one period is enough) and B "Overtake" are built; B: five sections in a fixed order, each one question another picture answers (findings.py pick_skeleton,
skeleton_page, compose_skeleton):
  1. sk_field    where the asked stand among all the field's members: rank_slope of the field, first year against last, the asked marked
                 (a field wider than 30 is cut to the members ranked around the asked); no declared field: the asked's own lines
  2. sk_ribbon   gap_ribbon between the pair that crossed (else the pair furthest apart now), one marked year, the gap there a fact
  3. sk_movers   change_dots of the field's change, the asked bold and named, the average change in the words
  4. sk_strip    dot_strip of the field at the last year, the field's simple average as a rule, a bracket between the asked furthest apart (their ratio)
  5. sk_context  small_multiples of the asked and the field's highest three on one axis
Heads wear the patterns P2, P3, P1 (then P2, P3), never one twice in a row, none more than twice; a head's numbers are none of the headline's and a
number never ends alone on a line; each text prints a number its head does not. Every rank, count and average of the field reads main.members as
layer 1 declared them (the Eurostat rows hold EU27_2020 and EA21: with the members listed they are no members; with no list no section counts).
Fixtures: scripts/fixtures/skel/*.csv (World Bank and Eurostat rows, public data, see SOURCE.json there).
Run: python3 -I -B scripts/test_short_skeletons.py"""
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
import story  # noqa: E402
import run  # noqa: E402
import test_short3_pages as T3  # noqa: E402  (its fact recomputation reads the same ops; it also adds the op peak to the ledger helper)
import test_story_findings as TSF  # noqa: E402

FIX = os.path.join(HERE, "fixtures", "skel")
from words import WORDS  # noqa: E402
WORDS_LOG = WORDS["dot.log_axis"]   # the strip's word about a log axis
CASES = {
    "sm1": dict(file="wb-gdp-pc.csv", table="NY.GDP.PCAP.CD@2", named=["JPN", "KOR", "SGP"], measure="人均GDP", unit="美元/人", fmt="x0",
                names={"JPN": "日本", "KOR": "韩国", "SGP": "新加坡"}, kicker="三国人均GDP"),
    "sm10": dict(file="wb-internet.csv", table="IT.NET.USER.ZS@2", named=["CHN", "IND"], measure="互联网使用率", unit="占人口百分比", fmt="x1",
                 names={"CHN": "中国", "IND": "印度"}, kicker="互联网使用率"),
}
CASES_ALL = {**CASES, "sm3": dict(file="wb-unemployment.csv", table="SL.UEM.TOTL.ZS@2", named=["BRA", "MEX"], measure="失业率", unit="占劳动力的百分比", fmt="x1",
                                   names={"BRA": "巴西", "MEX": "墨西哥"}, kicker="失业率")}   # (skeleton A's third shape: two asked of a field of 187)
# a synthetic field for the crowding rules (scripts/fixtures/skel/synthetic-skewed-field.csv: 36 made-up members, one 50 times the median; no real source)
CASES_ALL["syn"] = dict(file="synthetic-skewed-field.csv", table="SYN.POP@2", named=["SYN10", "SYN20", "SYN36"], measure="人口", unit="百万人", fmt="m1",
                        names={f"SYN{i:02d}": f"样本{i:02d}" for i in range(1, 37)}, kicker="合成样本")
FMT_DEFS = {**T3.FMT_DEFS, "m1": {"scale": 1, "dec": 1, "suffix": " 百万"}, "x0": {"scale": 1, "dec": 0, "suffix": " 美元"}, "x1": {"scale": 1, "dec": 1, "suffix": "%"},   # as layer 1 prints a per-head amount and a percent
            "pp": {"scale": 1, "dec": 1, "suffix": " 个百分点"}}   # and a difference of a percent (next_run.rs story_delta: percentage points)


def delta_of(fmt):
    """The format layer 1 hands as fmts.delta: a percent's difference is in percentage points, any other measure's in its own unit."""
    return "pp" if FMT_DEFS[fmt]["suffix"].strip() == "%" else fmt


def reviewed_names(codes):
    """{code: Chinese name} of the codes the repo's name table holds, as the knowledge group answers zh_names (runtime/pi/assets/economy-names.json: iso2 for two
    letters, iso3 otherwise, the table's aliases and its one except place); a code with no entry is left out, as next_run.rs leaf_labels leaves it out."""
    with open(os.path.join(HERE, "..", "runtime", "pi", "assets", "economy-names.json"), encoding="utf-8") as fh: d = json.load(fh)
    places = d["economies"] + d["territories"]
    t = {"iso2": {e["iso2"]: e["zh"] for e in places if e.get("iso2")}, "iso3": {e["iso3"]: e["zh"] for e in places + d["aggregates"] if e.get("iso3")}}
    for a in d["aliases"]: t[a["mode"]][a["alias"]] = t[a["mode"]][a["target"]]
    for p in d["except_places"]: t["iso2"][p["code"]] = p["zh"]
    return {c: t["iso2" if len(c) == 2 else "iso3"][c] for c in codes if c in t["iso2" if len(c) == 2 else "iso3"]}


def zh_names():
    """{code: Chinese name} of the vendored name table (iso3 for a World Bank code, iso2 for a Eurostat one), as the knowledge group's name table gives them."""
    with open(os.path.join(HERE, "..", "runtime", "pi", "assets", "economy-names.json"), encoding="utf-8") as fh: d = json.load(fh)
    out = {}
    for e in d["economies"] + d["territories"]:
        out[e["iso3"]] = e["zh"]; out[e["iso2"]] = e["zh"]
    return out


def lacking(rows, by):
    """The codes of `rows` the name table has no Chinese name for."""
    zh = zh_names()
    return sorted({r["dims"][by] for r in rows} - set(zh))


def load(name):
    """(rows as layer 1 hands them over, {code: name}) of a World Bank fixture: every economy, as the CSV holds them."""
    c, rows, names = CASES_ALL[name], [], {}
    with open(os.path.join(FIX, c["file"]), encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["value"] == "": continue
            rows.append({"src": f"series:{c['table']}/{r['country']}:{r['date']}:value", "table": c["table"], "dims": {"country": r["country"]}, "time": r["date"], "value": r["value"]})
            names.setdefault(r["country"], None)
    names = {**reviewed_names(list(names)), **(c["names"] if name == "syn" else {})}   # the name table's reviewed Chinese names, as layer 1 labels them (the synthetic field's are its own)
    return rows, names


def request(name, rows=None, members=True, named=None, extra=None):
    """The request layer 1 would hand the findings child: the rows, main.named the asked codes, main.members the economies of the CSV (members=False: no list)."""
    c = CASES_ALL[name]
    rows0, names = load(name)
    rows = rows0 if rows is None else rows
    main = {"table": c["table"], "by": "country", "named": list(named or c["named"])}
    if members is True: main["members"] = sorted({r["dims"]["country"] for r in rows})
    elif members: main["members"] = list(members)
    req = {"rows": rows, "main": main, "fmts": {"value": c["fmt"], "delta": delta_of(c["fmt"]), "year": "yr", "times": "times"}, "fmt_defs": FMT_DEFS, "words": {"measure": c["measure"], "unit": c["unit"]}}
    req.update(extra or {})
    return req, names


def page_of(req):
    """(candidate ids, the composed page) of a request, the picks the candidates make."""
    q, cands, dropped = FN.candidates(req)
    ids = [c["id"] for c in cands]
    return ids, FN.compose({**req, "picks": ids}), cands, dropped


def draw(req, names, composed, size=None, plot_h=None, pages=True, source="世界银行世界发展指标"):
    """The page's html drawn by the real page child over the composed sections (as test_short3_pages.build); size and plot_h set the label size and the ribbon's
    and the context cells' plot height (the grid test)."""
    rows, _ = TSF.ledger(req, composed, names)
    style = {k: dict(v) for k, v in composed.get("style", {}).items()}
    spec = {"title": composed["title"], "kicker": req["words"]["measure"], "dek": composed["dek"], "end": composed["end"], "source": source, "refs": [],
            "facts": composed["facts"], "sections": composed["sections"], "tables": {t: {"id": t} for t in sorted({r["table"] for r in req["rows"]})},
            "fmts": {**TSF.FMT_DEFS, **FMT_DEFS, "n": {"scale": 1, "dec": 0, "suffix": ""}, "time": {}},
            "hero": {"data": {}, "leaves": composed["leaves"], "style": style}}
    members = sorted(req["main"].get("members") or {r["dims"]["country"] for r in req["rows"]})
    line = lambda **kv: json.dumps({"node": "page_short3", "panel": {"w": 1140, "h": 0, "frame": None}, "rows": rows,
                                    "knobs": {"spec": spec, "labels": names, "shapes": TSF.SHAPES, "members": members}, **kv}, ensure_ascii=False)
    go = lambda text: subprocess.run([sys.executable, "-I", "-B", run.__file__], input=text, capture_output=True, text=True, timeout=300, check=True).stdout
    layers = [x["layer"] for x in composed["sections"]]
    got = [json.loads(x) for x in go("\n".join([line(phase="size")] + [line(layer=n) for n in layers]) + "\n").splitlines()]
    bad = [g for g in got if "refused" in g or "error" in g]
    assert not bad, bad
    bodies = {n: g.get("svg") or g.get("html") for n, g in zip(layers, got[1:])}
    ask = {"phase": "page", "layers": dict(bodies), "sizes": {}, "drawn_as": {}}
    last = json.loads(go("\n".join([line(phase="size")] + [line(layer=n) for n in layers] + [json.dumps(ask, ensure_ascii=False)]) + "\n").splitlines()[-1])
    assert not last.get("refused"), last
    return last["html"], bodies


SEC = re.compile(r'<section class="sec" data-id="(\w+)".*?</section>', re.S)
FACT_SPAN = re.compile(r'<span[^>]*data-src="(fact:[^"]*)"[^>]*>([^<]*)</span>')


def section_values(html):
    """[(section id, [values its head prints], [values the text under it prints])] of a page: the ledger numbers (a year is none) of its h2 and of its paragraphs (not the hidden
    description of its picture, not the reading line)."""
    out = []
    for m in SEC.finditer(html):
        sec = m.group(0)
        h2 = re.search(r"<h2\b.*?</h2>", sec, re.S)
        ps = [p for p in re.findall(r"<p[ >].*?</p>", sec, re.S) if " hidden" not in p[:60] and 'class="how"' not in p[:60]]
        vals = lambda x: [t for k, t in FACT_SPAN.findall(x) if not k.endswith((".y", ".t.y"))]
        out.append((m.group(1), vals(h2.group(0)) if h2 else [], [t for p in ps for t in vals(p)]))
    return out


def check_no_repeat(tc, html, tag):
    """(12-06, N1) no value is printed in both the head and the text under it in one section (the head names the finding, the text adds what the head did not, the exact values
    live in the picture), and a text prints something."""
    for sid, head, body in section_values(html):
        tc.assertEqual(sorted(set(head) & set(body)), [], f"{tag} {sid}: head {head}, text {body}")
    tc.assertTrue(any(b for _, _, b in section_values(html)), tag)


def check_no_value_twice_on_the_page(tc, html, tag):
    """(12-07) no value (a displayed number that is no bare count or rank) is printed twice among the page's bodies: the sentences a body adds (how many members lie between the
    two asked, a share, how many times the average) say something none of the others says."""
    seen = {}
    for sid, head, body in section_values(html):
        for t in body: seen.setdefault(t, []).append(sid)
    twice = {t: w for t, w in seen.items() if len(w) > 1 and not re.fullmatch(r"[0-9]{1,3}", t)}
    tc.assertEqual(twice, {}, tag)


def check_forms(tc, composed, cands, tag):
    """(12-07) the heads of a page wear at least SKEL_FORMS_MIN forms (qa, topic, claim, two), at most SKEL_TWO_MAX print two numbers or more, no form stands on two heads in a row, every head
    is tagged with its form (the tag is the form of its own wording) and prints at least one number."""
    forms = [c["form"] for c in cands]
    tc.assertEqual(forms, [s_["form"] for s_ in composed["sections"] if s_["id"] != "notes"], tag)
    tc.assertGreaterEqual(len(set(forms)), min(FN.SKEL_FORMS_MIN, len(forms)), f"{tag}: {forms}")
    tc.assertLessEqual(forms.count("two"), FN.SKEL_TWO_MAX, f"{tag}: {forms}")
    tc.assertTrue(all(a != b for a, b in zip(forms, forms[1:])), f"{tag}: {forms}")
    tc.assertTrue(set(forms) <= {"two", "qa", "topic", "claim"}, tag)
    for c in cands:
        nums = {k for k in re.findall(r"\{([a-z0-9_]+)\}", composed["sections"][cands.index(c)]["title"])}
        tc.assertEqual(len(nums) >= 2, c["form"] == "two", f"{tag} {c['id']}")
        tc.assertGreaterEqual(len(nums), 1, f"{tag} {c['id']}: the head prints a number")


RISK_WORDS = "不按规模加权"   # the simple mean's caveat (word key story.risk.simple_mean)


def page_blocks(html):
    """[(section id, text)] of every visible text block of a page: heads, paragraphs, the reading lines and notes the pictures print as overlay spans, the footer (a chart's
    own labels in its svg are no block)."""
    html = re.sub(r"<script.*?</script>|<style.*?</style>", "", html, flags=re.S | re.I)
    out = []
    for m in SEC.finditer(html):
        sec = re.sub(r"<svg.*?</svg>", "", m.group(0), flags=re.S)
        for b in re.finditer(r"<(h2|p|li)\b([^>]*)>(.*?)</\1>|<span style=\"left[^>]*>([^<]*)</span>", sec, re.S):
            if " hidden" in (b.group(2) or ""): continue
            t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", b.group(3) if b.group(3) is not None else b.group(4))).strip()
            if t: out.append((m.group(1), t))
    out += [("footer", re.sub(r"<[^>]+>", "", f).strip()) for f in re.findall(r"<footer>(.*?)</footer>", html, re.S)]
    return out


def check_no_duplicate_block(tc, html, unit, tag):
    """(12-06, N3) no text block stands twice on a page (a chart's unit beside its name is no block), and the simple mean's caveat is printed once, in the page's notes only."""
    blocks = [(sid, t) for sid, t in page_blocks(html) if t != unit and len(t) >= 10]   # (a chart's name, a key entry or a unit is a label, not a block)
    texts = [t for _, t in blocks]
    tc.assertEqual(sorted({t for t in texts if texts.count(t) > 1}), [], tag)
    risk = [sid for sid, t in blocks if RISK_WORDS in t]
    tc.assertEqual(risk, ["notes"], tag)


def check_lead(tc, html, composed, tag):
    """(12-06, R8) the first section's picture is the page's lead: it is the widest graphic on the page and is the content box (1140 px) wide, the words over it
    in the first section's own block; no other picture is wider."""
    mods = story.module_readings(html)["modules"]
    tc.assertEqual(len(mods), len(composed["sections"]) - 1, tag)   # (the notes block has no picture)
    widest = max(m["w"] for m in mods)
    tc.assertEqual(widest, story.PAGE_W, tag)
    tc.assertEqual((mods[0]["id"], mods[0]["w"]), (composed["sections"][0]["id"], widest), tag)
    tc.assertTrue(composed["sections"][0].get("lead") is True and not any(x.get("lead") for x in composed["sections"][1:]), tag)
    if composed["sections"][0]["layer"] == "glyph_row":   # (12-06, N6) a row of circles is grown to fill the content box (three or more) or is centred (two): no blank right half
        sec = next(m.group(0) for m in SEC.finditer(html) if m.group(1) == composed["sections"][0]["id"])
        cs = [(float(cx), float(r)) for cx, r in re.findall(r'<circle cx="([0-9.]+)" cy="[0-9.]+" r="([0-9.]+)"[^>]*data-glyph="circle"', sec)]
        tc.assertGreaterEqual(len(cs), 2, tag)
        left, right = min(c - r for c, r in cs), max(c + r for c, r in cs)
        mod = story.module_readings(html)["modules"][0]
        tc.assertLessEqual(mod["h"], 480, tag)                                     # the lead is no taller than the cap
        tc.assertAlmostEqual(left, story.PAGE_W - right, delta=60, msg=tag)         # centred
        if len(cs) >= 3:   # three or more: grown to the width (0.6 where the height cap stops it short), the gaps no wider than half the smallest glyph, areas the values'
            tc.assertGreaterEqual(right - left, (0.85 if mod["h"] < 470 else 0.6) * story.PAGE_W, tag)
            cs.sort(); small = min(r for _, r in cs)
            for (c0, r0), (c1, r1) in zip(cs, cs[1:]): tc.assertLessEqual((c1 - r1) - (c0 + r0), 0.5 * 2 * small + 1, tag)


def check_headline_apart(tc, html, tag):
    """(12-06, handoff a) the headline and the first section's head state no number in common (the displayed text of the ledger numbers, a year none)."""
    h1, h2 = T3.headline_apart(html)
    tc.assertTrue(h1 and h2, f"{tag}: a number in the headline and in the first head")
    tc.assertEqual(h1 & h2, set(), f"{tag}: the headline {sorted(h1)} and the first head {sorted(h2)} print a number twice")


def check_kicker(tc, html, req, tag):
    """(12-06, N4) the small line over the page's headline names the measure in Chinese: more than one character, a Chinese character in it, and no fact or series key (the test
    page once printed the stand-in "k")."""
    m = re.search(r'<div class="kicker">([^<]*)</div>', html)
    tc.assertTrue(m, tag)
    kick = m.group(1).strip()
    tc.assertGreater(len(kick), 1, tag)
    tc.assertTrue(any("\u4e00" <= ch <= "\u9fff" for ch in kick), f"{tag}: {kick!r}")
    keys = set(re.findall(r'data-src="fact:([^"]*)"', html)) | {r["src"] for r in req["rows"][:2000]} | {r["dims"].get("country", "") for r in req["rows"]}
    tc.assertNotIn(kick, keys, tag)
    tc.assertEqual(kick, req["words"]["measure"], tag)


# ---------------------------------------------------------------- Eurostat: the aggregates counter-example

EU_TABLE = "une_rt_a@1"
EU_AGG = ("EU27_2020", "EA21")


def eu_request(named=("PL", "SE"), members=True):
    """Eurostat unemployment rows, 37 geos of which EU27_2020 and EA21 are aggregates; members True lists the 35 real members (as layer 1's knowledge group would)."""
    rows, names = [], {}
    with open(os.path.join(FIX, "une_rt_a.csv"), encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["value"] == "": continue
            rows.append({"src": f"series:{EU_TABLE}/{r['geo']}:{r['time']}:value", "table": EU_TABLE, "dims": {"geo": r["geo"]}, "time": r["time"], "value": r["value"]})
            names.setdefault(r["geo"], None)
    names = reviewed_names(list(names))   # (EA21, an aggregate and no member, has no entry)
    main = {"table": EU_TABLE, "by": "geo", "named": list(named)}
    if members: main["members"] = sorted(g for g in {r["dims"]["geo"] for r in rows} if g not in EU_AGG)
    return {"rows": rows, "main": main, "fmts": {"value": "x1", "delta": "pp", "year": "yr", "times": "times"}, "fmt_defs": FMT_DEFS, "words": {"measure": "失业率", "unit": "占劳动力的百分比"}}, names


# ---------------------------------------------------------------- an independent recomputation of the page's facts from the data rows

def recompute(composed, rows):
    """{fact key: value} of the page's fact declarations over `rows`, by this file's own reading of the ops (value, minus, times, share, mean, position, n, peak)."""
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
        elif op in ("times", "share"): v = get(q["a"]) / get(q["b"])
        elif op == "mean":
            vals = [float(r["value"]) for r in sel(q) if r["time"].startswith(q["within"])]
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


DEFS = {**FMT_DEFS, "pct": {"scale": 100, "dec": 0, "suffix": "%"}, "n": {"scale": 1, "dec": 0, "suffix": ""}}


def entries(html):
    return re.findall(r'data-src="([^"]*)"[^>]*>([^<]*)<', html)


def text_of(v, d):
    return f"{v * d['scale']:,.{d['dec']}f}{d['suffix']}"


def box_overlaps(svg, size):
    """The pairs of texts of an svg whose boxes overlap (the gap_ribbon test's reading of a <text>)."""
    import wbkit as K
    boxes = []
    for m in re.finditer(r'<text x="([^"]+)" y="([^"]+)" font-size="([^"]+)" text-anchor="([^"]+)"[^>]*>(.*?)</text>', svg):
        x, y, sz, anchor = float(m.group(1)), float(m.group(2)), float(m.group(3)), m.group(4)
        t = re.sub(r"<[^>]+>", "", m.group(5))
        w = K.tw(t, sz)
        x0 = x if anchor == "start" else x - w if anchor == "end" else x - w / 2
        boxes.append((t, (x0, y - sz * 0.8, x0 + w, y + sz * 0.25)))
    bad = []
    for i, (t1, a) in enumerate(boxes):
        for t2, b in boxes[i + 1:]:
            if a[0] < b[2] - 0.5 and b[0] < a[2] - 0.5 and a[1] < b[3] - 0.5 and b[1] < a[3] - 0.5: bad.append((t1, t2))
    return bad


class Picker(unittest.TestCase):
    base = dict(n=2, field_n=2, has_series=True, cross=False, gap_move=0.5, geo=False, measure_kind="ratio", domain=None, last=None, period=None)

    def pick(self, **kv):
        return FN.pick_skeleton({**self.base, **kv})

    def test_b_with_a_crossing_scores_three_and_wins_over_a_complete_geo_field(self):
        l, w = self.pick(cross=True, geo=True, field_n=20, measure_kind="total")
        self.assertEqual((l, w["score"]["B"], w["score"]["C"], w["order"]), ("B", 3, 3, ["B", "C", "A"]))   # a tie of 3 and 3 with no period and no last: B, it tells the years
        self.assertEqual(self.pick(cross=False)[1]["score"]["B"], 2)

    def test_eligibility(self):
        self.assertFalse(self.pick(cross=False, gap_move=0.24)[1]["eligible"]["B"])          # the gap moved under a quarter and no crossing
        self.assertTrue(self.pick(cross=False, gap_move=0.25)[1]["eligible"]["B"])
        self.assertTrue(self.pick(cross=True, gap_move=0.0)[1]["eligible"]["B"])
        self.assertFalse(self.pick(has_series=False, cross=True)[1]["eligible"]["B"])        # no series of six years: no B
        self.assertFalse(self.pick(geo=True, field_n=11)[1]["eligible"]["C"])                # a field of fewer than twelve is no field
        self.assertTrue(self.pick(geo=True, field_n=12)[1]["eligible"]["C"])
        self.assertFalse(self.pick(geo=False, field_n=40)[1]["eligible"]["C"])
        self.assertEqual(self.pick(has_series=False)[0], "A")                                # A is always eligible and alone

    def test_scores_and_ties(self):
        self.assertEqual(self.pick(geo=True, field_n=12, measure_kind="ratio", cross=False)[0], "B")   # B 2 and C 2 tie, no period, no last: B
        self.assertEqual(self.pick(geo=True, field_n=12, measure_kind="total", cross=False)[0], "C")   # a total lifts C to 3
        self.assertEqual(self.pick(has_series=False, geo=True, field_n=12, measure_kind="ratio")[0], "C")   # C 2 over A 1
        self.assertEqual(self.pick(cross=True, geo=True, field_n=12, measure_kind="total")[0], "B")

    def test_a_tie_and_a_single_period_question_picks_c(self):
        l, w = self.pick(geo=True, field_n=20, measure_kind="ratio", cross=False, period="single")   # B 2, C 2: the question asks one year
        self.assertEqual((l, w["tie"], w["rotated"]), ("C", "period", False))
        self.assertEqual(self.pick(cross=True, geo=True, field_n=20, measure_kind="total", period="single")[0], "C")   # 3 and 3 likewise

    def test_a_crossing_and_a_span_question_picks_b(self):
        l, w = self.pick(cross=True, geo=True, field_n=20, measure_kind="total", period="span")
        self.assertEqual((l, w["tie"]), ("B", "period"))
        l, w = self.pick(cross=True, geo=True, field_n=20, measure_kind="ratio", period="single")   # B 3 over C 2: no tie, the period is not read
        self.assertEqual((l, w["tie"]), ("B", None))

    def test_a_tie_with_no_period_follows_the_domain_rotation_not_the_letter(self):
        l, w = self.pick(geo=True, field_n=20, measure_kind="ratio", cross=False, last="B")
        self.assertEqual((l, w["tie"], w["rotated"]), ("C", "rotation", False))
        l, w = self.pick(geo=True, field_n=20, measure_kind="ratio", cross=False, last="C")
        self.assertEqual((l, w["tie"]), ("B", "rotation"))
        self.assertEqual(self.pick(geo=True, field_n=20, measure_kind="ratio", cross=False, period="bogus")[1]["inputs"]["period"], "bogus")   # the picker reads only single / span

    def test_the_request_hands_the_period_and_a_real_tie_follows_it(self):
        req, names = request("sm10")
        pts = {c: [float(i % 40), float(i % 30)] for i, c in enumerate(req["main"]["members"])}
        got = {}
        for period in ("single", "span", None):
            words = {**req["words"], **({"period": period} if period else {})}
            r2, _ = request("sm10", extra={"points": pts, "words": words})
            ctx, built, why = FN.skeleton_choice(FN.Req(r2), r2)
            got[period] = (why["wanted"], why["tie"], why["inputs"]["period"])
        self.assertEqual(got["single"], ("C", "period", "single"))   # sm10: no crossing, the gap moved (B 2), a ratio over a complete field (C 2): a tie
        self.assertEqual(got["span"], ("B", "period", "span"))
        self.assertEqual(got[None], ("B", "B first", None))

    def test_rotation_takes_the_next_eligible(self):
        l, w = self.pick(cross=True, geo=True, field_n=12, measure_kind="ratio", last="B")
        self.assertEqual((l, w["rotated"], w["wanted_first"] if "wanted_first" in w else w["order"][0]), ("C", True, "B"))
        self.assertEqual(self.pick(cross=True, last="B")[0], "A")                        # B then A: the last was B, A is next
        self.assertEqual(self.pick(cross=True, last="A")[0], "B")                        # the last was not the pick: no rotation
        self.assertFalse(self.pick(cross=True, last="A")[1]["rotated"])
        self.assertEqual(self.pick(cross=True)[1]["rotated"], False)                     # no last_skeleton: no rotation

    def test_only_a_and_last_a_takes_the_variant_flag(self):
        l, w = self.pick(has_series=False, last="A")
        self.assertEqual((l, w["variant"], w["rotated"]), ("A", True, False))
        self.assertFalse(self.pick(has_series=False, last="B")[1]["variant"])
        self.assertFalse(self.pick(cross=True, last="A")[1]["variant"])


class Skeleton(unittest.TestCase):
    pages = {}

    @classmethod
    def setUpClass(cls):
        for n in CASES:
            req, names = request(n)
            ids, composed, cands, dropped = page_of(req)
            html, bodies = draw(req, names, composed)
            cls.pages[n] = (req, names, ids, composed, cands, dropped, html, bodies)

    def test_the_first_section_s_picture_is_the_lead_graphic_the_content_box_wide(self):
        for n, (req, names, ids, composed, cands, dropped, html, bodies) in self.pages.items(): check_lead(self, html, composed, "B " + n)

    def test_the_page_s_kicker_names_the_measure_in_chinese_never_a_letter_or_a_key(self):
        for n, (req, names, ids, composed, cands, dropped, html, bodies) in self.pages.items(): check_kicker(self, html, req, "B " + n)

    def test_no_value_is_printed_in_both_the_head_and_the_text_of_one_section(self):
        for n, (req, names, ids, composed, cands, dropped, html, bodies) in self.pages.items(): check_no_repeat(self, html, "B " + n); check_no_value_twice_on_the_page(self, html, "B " + n)

    def test_the_headline_and_the_first_section_head_state_no_common_number(self):
        for n, (req, names, ids, composed, cands, dropped, html, bodies) in self.pages.items(): check_headline_apart(self, html, "B " + n)

    def test_no_text_block_stands_twice_and_the_simple_mean_s_caveat_only_in_the_notes(self):
        for n, (req, names, ids, composed, cands, dropped, html, bodies) in self.pages.items(): check_no_duplicate_block(self, html, req['words']['unit'], "B " + n)

    def test_the_page_is_skeleton_b_with_five_sections_of_five_layers_in_order(self):
        for n, (req, names, ids, composed, cands, dropped, html, bodies) in self.pages.items():
            self.assertEqual(ids, list(FN.SKEL_SECTIONS), n)
            self.assertEqual(dropped, [], n)
            self.assertEqual([s["layer"] for s in composed["sections"]], ["rank_slope", "gap_ribbon", "change_dots", "dot_strip", "small_multiples", "risk_notes"], n)
            self.assertEqual(composed["arc"]["skeleton"], "B", n)
            self.assertEqual(composed["arc"]["picks"], ids)
            self.assertEqual(cands[0]["skeleton"]["why"]["wanted"], "B")
            self.assertEqual(len({s["layer"] for s in composed["sections"]}), 6, f"{n}: no device twice")
            for s in composed["sections"][:5]: self.assertIn(f'data-id="{s["id"]}"', html, f"{n}: {s['id']} is on the page")
            self.assertIs(composed["opening"], False)
            self.assertNotIn("thesis_claims", [s["layer"] for s in composed["sections"]])

    def test_picks_must_be_the_skeleton_in_its_order(self):
        for picks in (["sk_ribbon", "sk_field", "sk_movers", "sk_strip", "sk_context"], ["sk_field", "sk_ribbon", "sk_movers"], ["rank", "lines", "gap"]):
            with self.assertRaises(FN.Refused): FN.compose({**self.pages["sm1"][0], "picks": picks})

    def test_the_first_section_draws_a_field_of_twelve_or_more(self):
        for n, (req, names, ids, composed, *_r) in self.pages.items():
            rows = composed["leaves"]["rank_slope"]["rows"]
            self.assertGreaterEqual(len(rows), 12, n)
            self.assertLessEqual(len(rows), FN.SKEL_SLOPE_MAX)
            codes = {r["code"] for r in rows}
            self.assertTrue(set(CASES[n]["named"]) <= codes)
            self.assertEqual(composed["leaves"]["rank_slope"]["accent"], CASES[n]["named"])
            self.assertTrue(codes <= set(req["main"]["members"]))

    def test_heads_wear_the_planned_patterns_and_none_repeats_next_to_itself(self):
        for n, (req, names, ids, composed, cands, *_r) in self.pages.items():
            check_forms(self, composed, cands, f"B {n}")
            self.assertFalse([c["id"] for c in cands if c["why"]["orphan"]], f"{n}: a head ends with a number alone")

    def test_head_numbers_are_facts_and_none_is_the_headlines(self):
        for n, (req, names, ids, composed, *_r) in self.pages.items():
            nums = lambda w: ({k for k in re.findall(r"\{([a-z0-9_]+)\}", w)}, {composed["facts"][k]["time"] for k in re.findall(r"\{([a-z0-9_]+)\.t\}", w)})   # (the values, the years) a wording prints
            head = nums(composed["title"])
            self.assertTrue(head[0] and head[1], f"{n}: the headline prints a number and a year")
            for s in composed["sections"][:5]:
                got = nums(s["title"])
                self.assertTrue(got[0] or got[1], f"{n} {s['id']}: the head prints a number")
                self.assertFalse(got[0] & head[0] or got[1] & head[1], f"{n} {s['id']}: {got} {head}")
                got = {k for k in re.findall(r"\{([a-z0-9_]+)(?:\.t)?\}", s["title"])}
                self.assertFalse(re.search(r"[0-9]", re.sub(r"\{[^}]*\}", "", s["title"] + s["text"])), f"{n} {s['id']}: a digit in the words")
                text = set(re.findall(r"\{([a-z0-9_]+)(?:\.t)?\}", s["text"]))
                self.assertTrue(text - got, f"{n} {s['id']}: the text prints a number its head does not")
                self.assertTrue(all(k in composed["facts"] for k in got | text), f"{n} {s['id']}")

    def test_no_head_ends_on_a_line_with_a_number_alone_at_the_page_s_head_width(self):
        """Each head set in the page's head type (40 px serif, the words' column) with the page's own names and the numbers the ledger prints: measured here, not by the picker."""
        import story
        import wbkit
        for n, (req, names, ids, composed, cands, dropped, html, bodies) in self.pages.items():
            vals = recompute(composed, req["rows"])
            for s in composed["sections"][:5]:   # (the headline stands over the whole page width, not in the words' column)
                def fill(m):
                    kind, key = m.group(1), m.group(2)
                    if kind == "name.": return names[key]
                    d = DEFS.get(composed["facts"][key.split(".")[0]]["fmt"], {"scale": 1, "dec": 0, "suffix": ""})
                    if key.endswith(".t"): return composed["facts"][key[:-2]]["time"] + "\u00a0年"
                    return text_of(vals[key], d).replace(" ", "\u00a0")
                text = re.sub(r"\{(name\.)?([A-Za-z0-9_.]+)\}", fill, s["title"]).replace("{", "")
                w = round(story.PAGE_W * FN.SHORT_TEXT_SHARE)
                sg = [(t, None) if story.serif_tw(t, 40) > w * story.SERIF_SPARE else (t, k) for t, k in story.heading_units(text)]
                lines = wbkit.lay(sg, 40, w * story.SERIF_SPARE, measure=story.serif_tw)
                last = "".join(t for t, _ in lines[-1]).replace(" ", "").replace("\u00a0", "")
                self.assertFalse(len(lines) > 1 and (len(last) <= 1 or (len(last) <= 3 and any(c.isdigit() for c in last)) or re.fullmatch(r"[0-9][0-9,.]*%?", last)),
                                 f"{n} {s['id']}: {[''.join(t for t, _ in l) for l in lines]}")

    def test_every_printed_number_is_a_fact_that_recomputes_from_the_rows(self):
        for n, (req, names, ids, composed, cands, dropped, html, bodies) in self.pages.items():
            vals = recompute(composed, req["rows"])
            seen = set()
            for src, text in entries(html):
                if not src.startswith("fact:"): continue
                base, _, part = src[len("fact:"):].partition(".")
                self.assertIn(base, composed["facts"], f"{n}: {src}")
                seen.add(base)
                d = DEFS.get(composed["facts"][base]["fmt"], {"scale": 1, "dec": 0, "suffix": ""})
                if part == "": self.assertEqual(text.strip().replace(" ", " "), text_of(vals[base], d).strip(), f"{n}: {src}")
                elif part == "n": self.assertEqual(text.strip(), text_of(vals[base], {**d, "suffix": ""}).strip(), f"{n}: {src}")
                elif part == "t.y": self.assertEqual(text.strip(), composed["facts"][base]["time"], f"{n}: {src}")
            self.assertTrue({"sk_d", "sk_fn", "sk_gm", "sk_da", "sk_db", "sk_k", "sk_sav", "sk_mad"} <= seen | set(), f"{n}: printed {sorted(seen)[:12]}")
            # every digit on the page stands in a ledger entry (the page's own chrome holds none outside one)
            words = re.sub(r"<(script|style)\b.*?</\1>", "", html, flags=re.S)
            words = re.sub(r'<(tspan|span|b|text)\b[^>]*data-src="[^"]*"[^>]*>[^<]*</\1>', "", words)
            words = re.sub(r"<[^>]+>", " ", words)
            self.assertFalse(re.search(r"[0-9]", re.sub(r"数据来源.*", "", words)), f"{n}: a digit outside an entry: {re.findall(r'.{0,12}[0-9].{0,12}', words)[:3]}")

    def test_the_facts_the_sections_say_are_what_the_rows_hold(self):
        for n, (req, names, ids, composed, cands, *_r) in self.pages.items():
            vals = recompute(composed, req["rows"])
            a = composed["leaves"]["rank_slope"]["accent_only"][0]
            by = {r["dims"]["country"]: {} for r in req["rows"]}
            for r in req["rows"]: by[r["dims"]["country"]][r["time"]] = float(r["value"])
            ys = sorted(set.intersection(*(set(by[c]) for c in CASES[n]["named"])))
            f = composed["facts"]
            y0, y1 = f[f"sk_{a.lower()}0"]["time"], f[f"sk_{a.lower()}1"]["time"]
            members = req["main"]["members"]
            # the rank slope's rows: ranks among the drawn rows, counted here
            rows = composed["leaves"]["rank_slope"]["rows"]
            codes = [r["code"] for r in rows]
            for y, key in ((y0, "p0"), (y1, "p1")):
                at = {c: by[c][y] for c in codes}
                for c in codes: self.assertEqual(vals[f"sk_{key}_{c.lower()}"], 1 + sum(1 for v in at.values() if v > at[c]), f"{n} {c} {y}")
            self.assertEqual(vals["sk_fn"], len(codes))
            # the mean the movers' words say: the members' own mean at both years
            have = [c for c in members if y0 in by[c] and y1 in by[c]]
            want = abs(sum(by[c][y1] for c in have) / len(have) - sum(by[c][y0] for c in have) / len(have))
            self.assertAlmostEqual(vals["sk_mad"], want, places=6)
            # the strip's dots: every member that holds the last year, and its mean
            strip = composed["leaves"]["dot_strip"]
            held = sorted(c for c in members if y1 in by[c])
            self.assertEqual(sorted(r["code"] for r in strip["rows"]), held)
            self.assertAlmostEqual(vals["sk_sav"], sum(by[c][y1] for c in held) / len(held), places=6)
            # the ribbon's marked year is the data's (the last flip of the order, else the widest gap), found here by brute force
            rb = composed["leaves"]["gap_ribbon"]
            sa, sb = (s["code"] for s in rb["series"])
            d = [by[sa][y] - by[sb][y] for y in ys if y0 <= y <= y1]
            yy = [y for y in ys if y0 <= y <= y1]
            m = rb["mark"]
            if m["kind"] == "cross":
                i = len(d) - 1
                while i > 0 and (d[i - 1] > 0) == (d[-1] > 0) and d[i - 1] != 0: i -= 1
            else: i = d.index(max(d, key=abs)) if abs(d[d.index(max(d, key=abs))]) == max(abs(x) for x in d) else [j for j, x in enumerate(d) if abs(x) == max(abs(z) for z in d)][0]
            self.assertEqual(m["at"], i, n)
            self.assertAlmostEqual(vals["sk_gm"], abs(d[i]), places=6)

    def test_sm1_crosses_and_sm10_does_not(self):
        self.assertEqual(self.pages["sm1"][3]["leaves"]["gap_ribbon"]["mark"]["kind"], "cross")
        self.assertEqual(self.pages["sm10"][3]["leaves"]["gap_ribbon"]["mark"]["kind"], "widest")
        self.assertIn("sk_x", self.pages["sm1"][3]["facts"]); self.assertNotIn("sk_x", self.pages["sm10"][3]["facts"])
        self.assertEqual(self.pages["sm1"][3]["leaves"]["gap_ribbon"]["mark"]["label"][-1], {"word": "ribbon.cross"})

    def test_the_ribbon_is_taller_and_the_page_keeps_the_skeletons_order(self):
        composed = self.pages["sm1"][3]
        self.assertGreaterEqual(composed["style"]["gap_ribbon"]["plot_h"], 420)
        self.assertEqual([s["id"] for s in composed["sections"]][:5], list(FN.SKEL_SECTIONS))
        self.assertEqual(composed["style"]["story_layout"]["text_share"], FN.SHORT_TEXT_SHARE)

    def test_a_field_without_series_or_members_keeps_today_s_page(self):
        # the short3 fixtures (two or three members, no declared field): no skeleton, the old three-section page
        import test_short3_pages as T
        req, names = T.request("sm1")
        q, cands, dropped = FN.candidates(req)
        self.assertEqual(sorted(c["id"] for c in cands), ["gap", "lines", "rank"])
        self.assertFalse(any(c.get("skeleton") for c in cands))
        # one asked place is the named field's, not a skeleton's
        req1, _ = request("sm1", named=["JPN"])
        q, cands, dropped = FN.candidates(req1)
        self.assertFalse(any(c["id"].startswith("sk_") for c in cands))

    def test_a_series_of_fewer_than_six_years_is_no_b_but_skeleton_a(self):
        req, names = request("sm1")
        req["rows"] = [r for r in req["rows"] if r["time"] >= "2021"]
        q, cands, dropped = FN.candidates(req)
        self.assertEqual([c["id"] for c in cands][:5], list(FN.SKELA_SECTIONS[:5]))   # no series of six years: B is not eligible, A is built
        ctx, built, why = FN.skeleton_choice(FN.Req(req), req)
        self.assertEqual((built, why["wanted"], why["eligible"]["B"]), ("A", "A", False))

    def test_where_the_rule_wants_a_a_is_built_and_where_it_wants_c_c_is_built(self):
        req, names = request("sm1", extra={"last_skeleton": "B", "domain": "economy"})
        q = FN.Req(req)
        ctx, built, why = FN.skeleton_choice(q, req)
        self.assertEqual((built, why["wanted"], why["rotated"], why["last"]), ("A", "A", True, "B"))   # rotated off B to the next eligible, A: built
        self.assertEqual(why["inputs"]["domain"], "economy")
        pts = {c: [float(i % 40), float(i % 30)] for i, c in enumerate(req["main"]["members"])}   # a complete field of points: C is the rule's pick and is built
        req2, _ = request("sm1", extra={"points": pts, "last_skeleton": "B", "domain": "economy"})
        ctx, built, why = FN.skeleton_choice(FN.Req(req2), req2)
        self.assertEqual((why["wanted"], built), ("C", "C"))


# ---------------------------------------------------------------- skeleton A "ratio": one period is enough

A_CASES = {   # name -> (case, the years kept): one year (no earlier year: five sections) and two years (an earlier year the field holds: six)
    "sm1-one": ("sm1", ["2024"]), "sm10-one": ("sm10", ["2024"]), "sm3-one": ("sm3", ["2024"]),
    "sm1-two": ("sm1", ["2018", "2024"]), "sm10-two": ("sm10", ["2019", "2024"]), "sm3-two": ("sm3", ["2018", "2024"]),
}
A_LAYERS = ["glyph_row", "dot_strip", "rankbar", "nest_area", "unit_grid"]


def a_request(name, last=None):
    case, years = A_CASES[name]
    req, names = request(case)
    req["rows"] = [r for r in req["rows"] if r["time"] in years]
    if last: req["last_skeleton"] = last
    return req, names


class SkeletonA(unittest.TestCase):
    pages = {}

    @classmethod
    def setUpClass(cls):
        for n in A_CASES:
            for tag, last in ((n, None), (n + "/variant", "A")):
                req, names = a_request(n, last)
                ids, composed, cands, dropped = page_of(req)
                html, bodies = draw(req, names, composed)
                cls.pages[tag] = (req, names, ids, composed, cands, dropped, html, bodies)

    def plain(self):
        return {t: v for t, v in self.pages.items() if not t.endswith("/variant")}

    def test_the_first_section_s_picture_is_the_lead_graphic_the_content_box_wide(self):
        for n, (req, names, ids, composed, cands, dropped, html, bodies) in self.pages.items(): check_lead(self, html, composed, "A " + n)

    def test_the_page_s_kicker_names_the_measure_in_chinese_never_a_letter_or_a_key(self):
        for n, (req, names, ids, composed, cands, dropped, html, bodies) in self.pages.items(): check_kicker(self, html, req, "A " + n)

    def test_the_headline_and_the_first_section_head_state_no_common_number(self):
        for n, (req, names, ids, composed, cands, dropped, html, bodies) in self.pages.items(): check_headline_apart(self, html, "A " + n)

    def test_the_count_section_names_the_asked_against_the_average_and_the_grid_lights_the_members_above_it(self):
        """(12-06) one period gives five sections: the fifth is the count above the simple average (one cell a member, 182 to 200 of them, the lit ones above the printed average); its head
        says how many are above and which of the asked are among them, its text how many are below; it holds on three shapes (sm1: 200 economies, sm10 and sm3: 182)."""
        seen = set()
        for n, (req, names, ids, composed, cands, dropped, html, bodies) in self.pages.items():
            c = next(c for c in cands if c["id"] == "sk_count")
            self.assertEqual(c["layer"], "unit_grid")
            self.assertIn("{ska_nu}", composed["sections"][4]["title"], n)
            self.assertIn("{ska_nl}", composed["sections"][4]["text"], n)
            self.assertNotIn("{ska_nl}", composed["sections"][4]["title"], n)
            self.assertEqual(c["why"]["members"], len(composed["leaves"]["unit_grid"]["members"]))
            seen.add(c["why"]["asked_above"])
        self.assertGreaterEqual(len(seen), 1)

    def test_no_value_is_printed_in_both_the_head_and_the_text_of_one_section(self):
        for n, (req, names, ids, composed, cands, dropped, html, bodies) in self.pages.items(): check_no_repeat(self, html, "A " + n); check_no_value_twice_on_the_page(self, html, "A " + n)

    def test_no_text_block_stands_twice_and_the_simple_mean_s_caveat_only_in_the_notes(self):
        for n, (req, names, ids, composed, cands, dropped, html, bodies) in self.pages.items(): check_no_duplicate_block(self, html, req['words']['unit'], "A " + n)

    def test_the_rank_section_names_every_bar_s_rank_and_breaks_the_list_where_the_ranks_are_not_next_to_each_other(self):
        """(12-06, N5) every bar of the rank section has its rank (a position fact of the ledger, printed in the column left of the names), and between two bars whose ranks
        are not consecutive a gap line stands: as many gap lines as jumps in the ranks, so the list never reads as consecutive ranks; on 200, 187 and 200 economies."""
        seen = 0
        for n, (req, names, ids, composed, cands, dropped, html, bodies) in self.pages.items():
            sec = next(m.group(0) for m in SEC.finditer(html) if m.group(1) == "sk_rank")
            svg = re.search(r"<svg.*?</svg>", sec, re.S).group(0)
            ranks = [int(t) for k, t in re.findall(r'<tspan[^>]*data-src="(fact:ska_pos_[^"]*)"[^>]*>([^<]*)</tspan>', svg)]
            bars = len(re.findall(r"<rect ", svg))
            self.assertEqual(len(ranks), bars, f"{n}: every bar has a rank")
            import rankbar
            jumps = len(rankbar.rank_gaps(ranks))   # (a tie is no jump: three places at 100% are 1, 1, 1, then the next rank is 4)
            self.assertEqual(ranks, sorted(ranks), n)
            self.assertEqual(len(re.findall(r"中间的[^<]*未画出", sec)), jumps, f"{n}: one gap line per jump in {ranks}")
            seen += jumps
        self.assertGreaterEqual(seen, 2)   # (the fixtures' fields are long: their ranks do jump)

    def test_the_picker_chooses_a_where_the_rows_hold_no_series(self):
        for n, (req, names, ids, composed, cands, dropped, html, bodies) in self.plain().items():
            why = cands[0]["skeleton"]["why"]
            self.assertEqual((why["wanted"], why["built"], why["variant"], why["inputs"]["has_series"]), ("A", "A", False, False), n)
            self.assertEqual(composed["arc"]["skeleton"], "A")

    def test_sections_and_devices_one_picture_each_five_with_one_period_six_with_an_earlier_year(self):
        for n, (req, names, ids, composed, cands, dropped, html, bodies) in self.plain().items():
            two = n.endswith("two")
            self.assertEqual(ids, list(FN.SKELA_SECTIONS) if two else list(FN.SKELA_SECTIONS[:5]), n)
            layers = [s["layer"] for s in composed["sections"]]
            self.assertEqual(layers, A_LAYERS + (["change_dots"] if two else []) + ["risk_notes"], n)
            self.assertEqual(len(set(layers)), len(layers), f"{n}: no device twice")
            for s in composed["sections"][:-1]: self.assertIn(f'data-id="{s["id"]}"', html, f"{n}: {s['id']} is on the page")
            if not two: self.assertEqual([d["angle"] for d in dropped], ["ska_movers"], n)
            self.assertNotIn("thesis_claims", layers)

    def test_heads_wear_the_planned_patterns_and_differ_next_to_each_other(self):
        for tag, (req, names, ids, composed, cands, *_r) in self.pages.items():
            check_forms(self, composed, cands, f"A {tag}")
            self.assertFalse([c["id"] for c in cands if c["why"]["orphan"]], f"{tag}: a head ends with a number alone")

    def test_head_numbers_are_facts_none_is_the_headlines_and_each_text_adds_one(self):
        for tag, (req, names, ids, composed, *_r) in self.pages.items():
            nums = lambda w: ({k for k in re.findall(r"\{([a-z0-9_]+)\}", w)}, {composed["facts"][k]["time"] for k in re.findall(r"\{([a-z0-9_]+)\.t\}", w)})
            head = nums(composed["title"])
            self.assertTrue(head[0] and head[1], tag)
            for s in composed["sections"][:-1]:
                got = nums(s["title"])
                self.assertTrue(got[0] or got[1], f"{tag} {s['id']}")
                self.assertFalse(got[0] & head[0] or got[1] & head[1], f"{tag} {s['id']}: {got} {head}")
                self.assertFalse(re.search(r"[0-9]", re.sub(r"\{[^}]*\}", "", s["title"] + s["text"])), f"{tag} {s['id']}: a digit in the words")
                allk = {k for k in re.findall(r"\{([a-z0-9_]+)(?:\.t)?\}", s["title"] + s["text"])}
                self.assertTrue(allk <= set(composed["facts"]), f"{tag} {s['id']}")
                self.assertTrue(set(re.findall(r"\{([a-z0-9_]+)(?:\.t)?\}", s["text"])) - set(re.findall(r"\{([a-z0-9_]+)(?:\.t)?\}", s["title"])), f"{tag} {s['id']}")

    def test_every_printed_number_is_a_fact_that_recomputes_from_the_rows(self):
        for tag, (req, names, ids, composed, cands, dropped, html, bodies) in self.pages.items():
            vals = recompute(composed, req["rows"])
            seen = set()
            for src, text in entries(html):
                if not src.startswith("fact:"): continue
                base, _, part = src[len("fact:"):].partition(".")
                self.assertIn(base, composed["facts"], f"{tag}: {src}")
                seen.add(base)
                d = DEFS.get(composed["facts"][base]["fmt"], {"scale": 1, "dec": 0, "suffix": ""})
                if part == "": self.assertEqual(text.strip().replace(" ", " "), text_of(vals[base], d).strip(), f"{tag}: {src}")
                elif part == "n": self.assertEqual(text.strip(), text_of(vals[base], {**d, "suffix": ""}).strip(), f"{tag}: {src}")
                elif part == "t.y": self.assertEqual(text.strip(), composed["facts"][base]["time"], f"{tag}: {src}")
            # (12-07) the bracket between the two asked prints how many members lie between them, on either axis; with none between them there is no bracket
            self.assertTrue({"sk_d", "ska_k", "ska_g", "ska_kt", "ska_n", "sk_sav", "ska_nu", "ska_nl"} <= seen and ("ska_nb" in seen) == ("data-bracket" in html), f"{tag}: printed {sorted(seen)[:14]}")
            words = re.sub(r"<(script|style)\b.*?</\1>", "", html, flags=re.S)
            words = re.sub(r'<(tspan|span|b|text)\b[^>]*data-src="[^"]*"[^>]*>[^<]*</\1>', "", words)
            words = re.sub(r"<[^>]+>", " ", words)
            self.assertFalse(re.search(r"[0-9]", re.sub(r"数据来源.*", "", words)), f"{tag}: a digit outside an entry: {re.findall(r'.{0,12}[0-9].{0,12}', words)[:3]}")

    def test_the_facts_are_what_the_rows_hold_counted_here_by_brute_force(self):
        for tag, (req, names, ids, composed, cands, *_r) in self.pages.items():
            vals, f = recompute(composed, req["rows"]), composed["facts"]
            case = A_CASES[tag.split("/")[0]][0]
            asked = CASES_ALL[case]["named"]
            by = {}
            for r in req["rows"]: by.setdefault(r["dims"]["country"], {})[r["time"]] = float(r["value"])
            y1 = max(set.intersection(*(set(by[c]) for c in asked)))
            self.assertEqual(f[f"sk_{asked[0].lower()}1"]["time"], y1)
            members = [c for c in req["main"]["members"] if y1 in by.get(c, {})]
            at = {c: by[c][y1] for c in members}
            hi, lo = max(asked, key=lambda c: at[c]), min(asked, key=lambda c: at[c])
            self.assertAlmostEqual(vals["ska_k"], at[hi] / at[lo], places=6, msg=tag)
            self.assertEqual(vals["ska_n"], len(members))
            for c in (hi, lo): self.assertEqual(vals[f"ska_pos_{c.lower()}"], 1 + sum(1 for v in at.values() if v > at[c]), f"{tag} {c}")
            self.assertAlmostEqual(vals["sk_sav"], sum(at.values()) / len(at), places=6)
            self.assertAlmostEqual(vals["ska_g"], abs(at[hi] - sum(at.values()) / len(at)), places=6)
            between = sum(1 for v in at.values() if at[lo] < v < at[hi])
            self.assertEqual(vals.get("ska_nb", 0), between, tag)
            self.assertEqual("ska_nb" in f, between > 0, tag)
            top = min(members, key=lambda c: (-at[c], c))
            self.assertAlmostEqual(vals["ska_kt"], at[top] / at[lo], places=6)
            self.assertAlmostEqual(vals["ska_td"], at[top] - at[lo], places=6)
            # (12-06) the count section: members above and below the average as it is printed, counted here from the rows
            d_ = DEFS.get(f["sk_sav"]["fmt"], {"scale": 1, "dec": 0, "suffix": ""})
            shown = round(sum(at.values()) / len(at) * d_["scale"], d_["dec"]) / d_["scale"]
            self.assertEqual(vals["ska_nu"], sum(1 for v in at.values() if v > shown), tag)
            self.assertEqual(vals["ska_nl"], sum(1 for v in at.values() if v < shown), tag)
            grid = composed["leaves"]["unit_grid"]
            self.assertEqual(sorted(m["code"] for m in grid["members"] if m["flag"]), sorted(c for c in members if at[c] > shown), tag)
            self.assertEqual(len(grid["members"]), len(members), tag)
            # the drawn shape rows hold the asked, and the highest with the two ends
            leaves = composed["leaves"]
            variant = tag.endswith("/variant")
            self.assertEqual(sorted(i["code"] for i in leaves["nest_area" if not variant else "glyph_row"]["items"]), sorted({top, hi, lo}))
            self.assertEqual(sorted(i["code"] for i in leaves["glyph_row" if not variant else "nest_area"]["items"]), sorted(asked))
            if between: self.assertEqual(leaves["dot_strip"]["bracket"], {"from": lo, "to": hi, "text": leaves["dot_strip"]["bracket"]["text"]})
            else: self.assertNotIn("bracket", leaves["dot_strip"])
            self.assertEqual(sorted(r["code"] for r in leaves["dot_strip"]["rows"]), sorted(members))
            self.assertEqual(leaves["rankbar"]["highlight"], hi)
            if tag.split("/")[0].endswith("two"):
                y0 = f[next(k for k in f if k.startswith("sk_") and k.endswith("0") and "time" in f[k])]["time"]
                both = [c for c in members if y0 in by[c]]
                self.assertTrue({r["code"] for r in leaves["change_dots"]["rows"]} <= set(both))
                self.assertAlmostEqual(vals["sk_mad"], abs(sum(by[c][y1] for c in both) / len(both) - sum(by[c][y0] for c in both) / len(both)), places=6)

    def test_names_are_only_the_name_tables_a_member_without_one_is_drawn_and_not_named(self):
        # the real path's labels hold the reviewed Chinese names only (leaf_labels leaves a code the table lacks out): the marks of such a member stay, its name does not print
        req, names, ids, composed, cands, dropped, html, bodies = self.pages["sm1-two"]
        zh = zh_names()
        for code in names: self.assertEqual(names[code], zh[code]) if code not in CASES_ALL["sm1"]["names"] else None   # no English, no cut-short name
        leaves = composed["leaves"]
        asked = set(CASES_ALL["sm1"]["named"])
        top = leaves["rankbar"]["rows"][0]["code"]
        unnamed = {r["code"] for r in leaves["rankbar"]["rows"]} - asked - {top}
        unnamed |= {r["code"] for r in leaves["change_dots"]["rows"] if r["code"] not in asked}
        unnamed |= {r["code"] for r in leaves["dot_strip"]["rows"] if r["code"] not in asked and r["code"] != top}
        unnamed -= {top} | {c for sec in composed["sections"] for c in re.findall(r"\{name\.([A-Za-z0-9_]+)\}", sec.get("title", "") + sec.get("text", ""))}   # (a member the words name has its reviewed name: the field is the labelled members)
        self.assertGreaterEqual(len(unnamed), 8)
        labels = {c: n for c, n in names.items() if c not in unnamed}
        page, _ = draw(req, labels, composed)
        for c in unnamed:
            self.assertNotIn(f"name:zh_names:iso3:{c}", page, c)
        for c in sorted(unnamed & {r["code"] for r in leaves["rankbar"]["rows"]}): self.assertIn(f'data-code="{c}"', page, f"{c}: its bar stays")
        for c in sorted(unnamed & {r["code"] for r in leaves["change_dots"]["rows"]}): self.assertIn(f'data-code="{c}"', page, f"{c}: its dots stay")
        # a lead (a place the page names on a leader) must have its name: the strip refuses
        with self.assertRaises(AssertionError): draw(req, {c: n for c, n in names.items() if c != "SGP"}, composed)

    def test_the_variant_swaps_the_first_and_the_fourth_picture(self):
        for n in A_CASES:
            plain, var = self.pages[n], self.pages[n + "/variant"]
            self.assertTrue(var[4][0]["skeleton"]["why"]["variant"] and not plain[4][0]["skeleton"]["why"]["variant"], n)
            self.assertEqual(var[2], plain[2], f"{n}: the same sections")
            lp, lv = [s["layer"] for s in plain[3]["sections"]], [s["layer"] for s in var[3]["sections"]]
            self.assertEqual((lv[0], lv[3]), (lp[3], lp[0]), n)
            self.assertEqual(lv[1:3], lp[1:3], n)
            self.assertEqual(len(set(lv)), len(lv), f"{n}: no device twice")

    def test_a_without_the_declared_field_is_today_s_page(self):
        req, names = a_request("sm1-one")
        req["main"].pop("members")
        q, cands, dropped = FN.candidates(req)
        self.assertFalse(any(c["id"].startswith("sk_") for c in cands))   # the sizes and the stretch alone are two sections, under the three a page needs

    def test_compose_refuses_picks_out_of_the_order(self):
        req, names = a_request("sm3-one")
        with self.assertRaises(FN.Refused): FN.compose({**req, "picks": ["sk_sit", "sk_sizes", "sk_rank", "sk_stretch"]})


# ---------------------------------------------------------------- skeleton C "Place": a complete field with points, one period or a few years

C_YEARS = {"sm3": ["2023", "2024", "2025"], "sm4": ["2022", "2023", "2024", "2025"]}
C_NAMED = {"sm3": ["BRA", "MEX"], "sm4": ["DE", "FR", "ES"]}
C_QUESTION = {"sm3": "巴西和墨西哥最近一年的失业率，谁更高？", "sm4": "德国、法国、西班牙最近一年的失业率，谁最低？"}
C_MAP = {"sm3": "member_map", "sm4": "tile_map"}   # the World Bank field's Chinese names are too long for a tile (e.g. the Caribbean's), Eurostat's fit
C_SOURCE = {"sm3": "世界银行「失业率」", "sm4": "欧盟统计局「失业率」"}


def c_request(name, years=None, members=True, points=True):
    """The request for a C case: sm3 the World Bank unemployment rows of Latin America and the Caribbean (BRA, MEX asked), sm4 the Eurostat rows of the 35 members
    (DE, FR, ES asked; points only for the EU's 27, as geo.PT holds them); `years` cuts the rows, members False gives no list, points False no points."""
    import geo
    import test_leaves_tile_map as TM
    years = years or C_YEARS[name]
    if name == "sm3":
        c = {"file": "wb-unemployment.csv", "table": "SL.UEM.TOTL.ZS@2"}
        rows, names = [], {}
        with open(os.path.join(FIX, c["file"]), encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if r["value"] == "" or r["date"] not in years or r["region"] != "Latin America & Caribbean": continue
                rows.append({"src": f"series:{c['table']}/{r['country']}:{r['date']}:value", "table": c["table"], "dims": {"country": r["country"]}, "time": r["date"], "value": r["value"]})
                names.setdefault(r["country"], None)
        names = reviewed_names(list(names))
        codes = sorted({r["dims"]["country"] for r in rows})
        req = {"rows": rows, "main": {"table": c["table"], "by": "country", "named": C_NAMED[name]}, "fmts": {"value": "x1", "delta": "pp", "year": "yr", "times": "times"}, "fmt_defs": FMT_DEFS,
               "words": {"measure": "失业率", "unit": "占劳动力的百分比"}}
        pts = outline_points(TM, codes)
    else:
        req, names = eu_request(named=tuple(C_NAMED[name]))
        req["rows"] = [r for r in req["rows"] if r["time"] in years]
        codes = sorted(g for g in names if g not in EU_AGG)
        pts = {c: list(geo.PT[c]) for c in codes if c in geo.PT}
    if members: req["main"]["members"] = codes
    else: req["main"].pop("members", None)
    if points: req["points"] = pts
    req["question"] = C_QUESTION[name]
    req["labels"] = dict(names)   # layer 1's leaf labels (next_run.rs leaf_labels): the reviewed Chinese name of each code the table holds
    return req, names


def outline_points(TM, codes):
    """The points of the codes the outline map can hold: a point that lies inside one country of the 50 m outlines (the small islands' label points often do not;
    layer 1 hands the points the attribute table gives, and the map leaf refuses a cell whose point lies in no country)."""
    import member_map as MMAP
    fs = MMAP.features()
    out, owned = {}, set()
    for c in codes:
        if not _has_point(TM, c): continue
        at = TM.attribute_points([c])[c]
        i = MMAP.owner(tuple(at), fs)
        if i is None or i in owned: continue
        owned.add(i); out[c] = at
    return out


def _has_point(TM, code):
    try: TM.attribute_points([code]); return True
    except KeyError: return False


def c_gdp_request():
    """A C case over a per-head amount (World Bank GDP per head, Latin America and the Caribbean, BRA and MEX asked): its differences are in the amount's own unit."""
    import test_leaves_tile_map as TM
    req, names = c_request("sm3")
    table = "NY.GDP.PCAP.CD@2"
    with open(os.path.join(FIX, "wb-gdp-pc.csv"), encoding="utf-8") as fh:
        rows = [{"src": f"series:{table}/{r['country']}:{r['date']}:value", "table": table, "dims": {"country": r["country"]}, "time": r["date"], "value": r["value"]}
                for r in csv.DictReader(fh) if r["value"] != "" and r["date"] in ("2021", "2022", "2023") and r["region"] == "Latin America & Caribbean"]
    codes = sorted({r["dims"]["country"] for r in rows})
    req.update(rows=rows, main={"table": table, "by": "country", "named": ["BRA", "MEX"], "members": codes}, fmts={"value": "x0", "delta": delta_of("x0"), "year": "yr", "times": "times"},
               words={"measure": "人均GDP", "unit": "美元/人"}, question="巴西和墨西哥最近一年的人均GDP，谁更高？", points=outline_points(TM, codes), labels=reviewed_names(codes))
    return req, dict(req["labels"])


class SkeletonC(unittest.TestCase):
    pages = {}

    @classmethod
    def setUpClass(cls):
        for n in C_NAMED:
            req, names = c_request(n)
            ids, composed, cands, dropped = page_of(req)
            html, bodies = draw(req, names, composed, source=C_SOURCE[n])
            cls.pages[n] = (req, names, ids, composed, cands, dropped, html, bodies)

    def test_the_first_section_s_picture_is_the_lead_graphic_the_content_box_wide(self):
        for n, (req, names, ids, composed, cands, dropped, html, bodies) in self.pages.items(): check_lead(self, html, composed, "C " + n)

    def test_the_page_s_kicker_names_the_measure_in_chinese_never_a_letter_or_a_key(self):
        for n, (req, names, ids, composed, cands, dropped, html, bodies) in self.pages.items(): check_kicker(self, html, req, "C " + n)

    def test_no_value_is_printed_in_both_the_head_and_the_text_of_one_section(self):
        for n, (req, names, ids, composed, cands, dropped, html, bodies) in self.pages.items(): check_no_repeat(self, html, "C " + n); check_no_value_twice_on_the_page(self, html, "C " + n)

    def test_the_headline_and_the_first_section_head_state_no_common_number(self):
        for n, (req, names, ids, composed, cands, dropped, html, bodies) in self.pages.items(): check_headline_apart(self, html, "C " + n)

    def test_an_asked_place_that_is_an_end_of_the_map_is_not_told_again_by_the_text_under_the_map(self):
        """(N1) the map's head names the field's highest and lowest; where an asked place is one of them (or is level with one) its text names the other only, and where both are
        the ends it says the span between them: two data shapes, the Eurostat members and the World Bank's Latin America and the Caribbean."""
        for name, asked, span in (("sm4", ["ES", "DE"], False), ("sm4", ["ES", "CZ"], True), ("sm3", ["HTI", "CUB"], True), ("sm3", ["HTI", "MEX"], False)):
            old = C_NAMED[name]
            C_NAMED[name] = asked
            try: req, names = c_request(name)
            finally: C_NAMED[name] = old
            ids, composed, cands, dropped = page_of(req)
            self.assertEqual(ids[:2], ["sc_place", "sc_rank"], (name, asked, dropped))
            html, bodies = draw(req, names, composed, source=C_SOURCE[name])
            check_no_repeat(self, html, f"C {name} {asked}"); check_no_value_twice_on_the_page(self, html, f"C {name} {asked}")
            place = next(s_ for s_ in composed["sections"] if s_["id"] == "sc_place")
            self.assertEqual("sk_sp" in place["text"], span, (name, asked, place["text"]))

    def test_the_headline_over_three_asked_puts_its_scope_in_front_of_the_name_it_ranks(self):
        """"of the 3 members asked, Germany is lowest, below the highest, Spain ...": the scope (the asked set and its count, a ledger fact) before the member the direction names, nothing after the
        gap. Two data shapes and both directions (the Eurostat question asks lower, the World Bank's higher)."""
        for name, asked, way in (("sm4", ["DE", "FR", "ES"], "最低"), ("sm3", ["BRA", "MEX", "CHL"], "最高")):
            old = C_NAMED[name]
            C_NAMED[name] = asked
            try: req, names = c_request(name)
            finally: C_NAMED[name] = old
            ids, composed, cands, dropped = page_of(req)
            t = composed["title"]
            self.assertIn("所问的 {sk_nk} 个", t, (name, t))
            self.assertLess(t.index("{sk_nk}"), t.index("{name."), (name, t))
            self.assertIn(way, t, (name, t))
            self.assertTrue(t.rstrip().endswith("{sk_d}"), (name, t))
            self.assertNotIn("在所问", t)
            # the page's one accent is the gap's number, not the scope's count
            html, bodies = draw(req, names, composed, source=C_SOURCE[name])
            h1 = re.search(r"<h1>.*?</h1>", html, re.S)[0]
            self.assertRegex(h1, r'<b class="n" data-tone="ink"><span data-src="fact:sk_nk\.n">')
            self.assertRegex(h1, r'<b class="n"><span data-src="fact:sk_d\.n">')

    def test_the_sizes_head_leads_with_an_asked_member_never_an_unasked_top_one(self):
        """The circles' head names an asked member first: the ratio where the asked one is the larger of the pair it compares (sk_k), else the asked one's gap below the
        field's highest (sk_sg); the unasked top member only follows. Two data shapes, each both ways: the field as it stands (its highest is no asked place, and has no
        point on the map), and with that highest left out of the field (the highest left is asked, or the field's)."""
        for name, asked, drop, kind in (("sm4", ["DE", "FR", "ES"], False, "gap"), ("sm3", ["BRA", "MEX"], False, "gap"), ("sm3", ["HTI", "MEX"], True, "ratio"), ("sm4", ["DE", "FR", "ES"], True, "ratio")):
            old = C_NAMED[name]
            C_NAMED[name] = asked
            try: req, names = c_request(name)
            finally: C_NAMED[name] = old
            if drop:   # the members no map holds (and so no section draws on it) leave the field: what stands above the asked is then another member
                y = max(r["time"] for r in req["rows"]); by_ = req["main"]["by"]
                out = {r["dims"][by_] for r in req["rows"] if r["time"] == y and r["dims"][by_] not in req["points"]}
                req["rows"] = [r for r in req["rows"] if r["dims"][by_] not in out]; req["main"]["members"] = [c for c in req["main"]["members"] if c not in out]
            ids, composed, cands, dropped = page_of(req)
            self.assertIn("sc_sizes", ids, (name, asked, drop, dropped))
            sizes = next(s_ for s_ in composed["sections"] if s_["id"] == "sc_sizes")
            first = re.findall(r"\{name\.([A-Za-z0-9_]+)\}", sizes["title"])[0]
            self.assertIn(first, asked, (name, asked, sizes["title"]))
            self.assertEqual(("sk_k" in sizes["title"], "sk_sg" in sizes["title"]), (True, False) if kind == "ratio" else (False, True), (name, asked, sizes["title"]))
            html, bodies = draw(req, names, composed, source=C_SOURCE[name])
            check_no_repeat(self, html, f"C {name} {asked}"); check_no_value_twice_on_the_page(self, html, f"C {name} {asked}")

    def test_no_text_block_stands_twice_and_the_simple_mean_s_caveat_only_in_the_notes(self):
        for n, (req, names, ids, composed, cands, dropped, html, bodies) in self.pages.items(): check_no_duplicate_block(self, html, req['words']['unit'], "C " + n)

    def test_the_picker_picks_c_and_the_page_is_c_with_five_sections_of_five_different_devices(self):
        for n, (req, names, ids, composed, cands, dropped, html, bodies) in self.pages.items():
            ctx, built, why = FN.skeleton_choice(FN.Req(req), req)
            self.assertEqual((built, why["wanted"], why["built"]), ("C", "C", "C"), n)
            self.assertTrue(why["eligible"]["C"] and not why["eligible"]["B"], n)
            self.assertEqual(ids, ["sc_place", "sc_rank", "sc_sizes", "sc_count", "sk_movers"], n)
            self.assertEqual(dropped, [], n)
            self.assertEqual([s["layer"] for s in composed["sections"]], [C_MAP[n], "dot_strip", "glyph_row", "unit_grid", "change_dots", "risk_notes"], n)
            self.assertEqual(len({s["layer"] for s in composed["sections"]}), 6, f"{n}: no device twice")
            self.assertEqual((composed["arc"]["skeleton"], composed["arc"]["picks"]), ("C", ids), n)
            for s in composed["sections"][:5]: self.assertIn(f'data-id="{s["id"]}"', html, f"{n}: {s['id']} is on the page")
            self.assertIs(composed["opening"], False)
            self.assertGreaterEqual(len(composed["leaves"][C_MAP[n]]["cells"]), 12, n)

    def test_heads_wear_different_patterns_next_to_each_other_and_end_on_no_lone_number(self):
        for n, (req, names, ids, composed, cands, *_r) in self.pages.items():
            check_forms(self, composed, cands, f"C {n}")
            self.assertFalse([c["id"] for c in cands if c["why"]["orphan"]], n)
            by = {s["id"]: s for s in composed["sections"]}
            self.assertIn("{sk_na}", by["sc_count"]["title"]); self.assertIn("{sk_nb}", by["sc_count"]["title"])
            self.assertIn("{sk_pa}", by["sc_rank"]["title"])

    def test_head_numbers_are_facts_none_is_the_headlines_and_no_digit_is_typed(self):
        for n, (req, names, ids, composed, *_r) in self.pages.items():
            nums = lambda w: ({k for k in re.findall(r"\{([a-z0-9_]+)\}", w)}, {composed["facts"][k]["time"] for k in re.findall(r"\{([a-z0-9_]+)\.t\}", w)})
            head = nums(composed["title"])
            for s in composed["sections"][:5]:
                got = nums(s["title"])
                self.assertTrue(got[0] or got[1], f"{n} {s['id']}")
                self.assertFalse(got[0] & head[0] or got[1] & head[1], f"{n} {s['id']}")
                self.assertFalse(re.search(r"[0-9]", re.sub(r"\{[^}]*\}", "", s["title"] + s["text"])), f"{n} {s['id']}: a digit in the words")
                kinds = lambda w: set(re.findall(r"\{([a-z0-9_]+)(\.t)?\}", w))   # (key, ".t" for a year): a value and a year of one fact are two numbers
                tk, xk = kinds(s["title"]), kinds(s["text"])
                self.assertTrue(all(k in composed["facts"] for k, _ in tk | xk), f"{n} {s['id']}")
                self.assertTrue(xk - tk, f"{n} {s['id']}: the text prints a number its head does not")

    def test_every_printed_number_is_a_fact_that_recomputes_from_the_rows(self):
        for n, (req, names, ids, composed, cands, dropped, html, bodies) in self.pages.items():
            vals = recompute(composed, req["rows"])
            seen = set()
            for src, text in entries(html):
                if not src.startswith("fact:"): continue
                base, _, part = src[len("fact:"):].partition(".")
                self.assertIn(base, composed["facts"], f"{n}: {src}")
                seen.add(base)
                d = DEFS.get(composed["facts"][base]["fmt"], {"scale": 1, "dec": 0, "suffix": ""})
                if part == "": self.assertEqual(text.strip().replace(" ", " "), text_of(vals[base], d).strip(), f"{n}: {src}")
                elif part == "n": self.assertEqual(text.strip(), text_of(vals[base], {**d, "suffix": ""}).strip(), f"{n}: {src}")
                elif part == "t.y": self.assertEqual(text.strip(), composed["facts"][base]["time"], f"{n}: {src}")
            self.assertTrue({"sk_d", "sk_pa", "sk_pb", "sk_nm", "sk_sav", "sk_na", "sk_nb"} <= seen and ("sk_k" in seen or "sk_sg" in seen), f"{n}: printed {sorted(seen)[:14]}")
            words = re.sub(r"<(script|style)\b.*?</\1>", "", html, flags=re.S)
            words = re.sub(r'<(tspan|span|b|text)\b[^>]*data-src="[^"]*"[^>]*>[^<]*</\1>', "", words)
            words = re.sub(r"<[^>]+>", " ", words)
            self.assertFalse(re.search(r"[0-9]", re.sub(r"数据来源.*", "", words)), f"{n}: a digit outside an entry: {re.findall(r'.{0,12}[0-9].{0,12}', words)[:3]}")

    def test_the_facts_the_sections_say_are_what_the_rows_hold(self):
        for n, (req, names, ids, composed, cands, *_r) in self.pages.items():
            vals = recompute(composed, req["rows"])
            f = composed["facts"]
            by = {}
            for r in req["rows"]: by.setdefault(r["dims"][req["main"]["by"]], {})[r["time"]] = float(r["value"])
            members = req["main"]["members"]
            asked = C_NAMED[n]
            y1 = max(set.intersection(*(set(by[c]) for c in asked)))
            held = sorted(c for c in members if y1 in by.get(c, {}))
            a, b = max(asked, key=lambda c: (by[c][y1], c)), min(asked, key=lambda c: (by[c][y1], c))
            self.assertAlmostEqual(vals["sk_d"], by[a][y1] - by[b][y1], places=6)
            self.assertEqual(vals["sk_nm"], len(held))
            self.assertEqual(vals["sk_pa"], 1 + sum(1 for c in held if by[c][y1] > by[a][y1]), n)   # highest first among the members that hold the last year
            self.assertEqual(vals["sk_pb"], 1 + sum(1 for c in held if by[c][y1] > by[b][y1]), n)
            self.assertAlmostEqual(vals["sk_sav"], sum(by[c][y1] for c in held) / len(held), places=6)
            # the strip draws every member of the field, the map every one with a point, the circles the asked and the highest three of the others
            self.assertEqual(sorted(r["code"] for r in composed["leaves"]["dot_strip"]["rows"]), held)
            self.assertEqual(sorted(c["code"] for c in composed["leaves"][C_MAP[n]]["cells"]), sorted(c for c in held if c in req["points"]))
            others = sorted((c for c in held if c not in asked), key=lambda c: (-by[c][y1], c))[:3]
            self.assertEqual(sorted(i["code"] for i in composed["leaves"]["glyph_row"]["items"]), sorted(list(asked) + others))
            big, small = sorted([a, others[0]], key=lambda c: -by[c][y1])
            # the sizes head leads with an asked member: the ratio where the asked is the larger (sk_k), else its gap below the field's highest (sk_sg)
            if big == a: self.assertAlmostEqual(vals["sk_k"], by[big][y1] / by[small][y1], places=6)
            else: self.assertAlmostEqual(vals["sk_sg"], by[big][y1] - by[a][y1], places=6); self.assertNotIn("sk_k", vals)
            # the pair of grids: the members above (or below) the printed line of each of the pair, counted here
            pair = composed["leaves"]["unit_grid"]["pair"]
            dec = DEFS[req["fmts"]["value"]]["dec"]
            for g, (code, key) in zip(pair, ((a, "sk_na"), (b, "sk_nb"))):
                op = g["rule"]["op"]
                line = round(by[code][y1], dec)
                lit = sorted(c for c in held if (by[c][y1] > line if op == "gt" else by[c][y1] < line))
                self.assertEqual(vals[key], len(lit), f"{n} {code}")
                self.assertEqual(sorted(m["code"] for m in g["members"] if m["flag"]), lit)
                self.assertEqual(sorted(m["code"] for m in g["members"]), held)
                self.assertNotIn(code, lit)
            self.assertEqual(pair[0]["rule"]["op"], pair[1]["rule"]["op"])
            # the movers: the field's own mean change between the first and the last year of the run
            y0 = f[f"sk_{a.lower()}0"]["time"]
            have = [c for c in members if y0 in by.get(c, {}) and y1 in by.get(c, {})]
            want = abs(sum(by[c][y1] for c in have) / len(have) - sum(by[c][y0] for c in have) / len(have))
            self.assertAlmostEqual(vals["sk_mad"], want, places=6)

    def test_two_data_shapes_the_world_bank_and_eurostat(self):
        a, b = self.pages["sm3"], self.pages["sm4"]
        self.assertEqual((a[0]["main"]["by"], b[0]["main"]["by"]), ("country", "geo"))
        self.assertEqual((len(C_NAMED["sm3"]), len(C_NAMED["sm4"])), (2, 3))
        self.assertNotEqual(a[3]["leaves"]["member_map"]["cells"][0]["at"], b[3]["leaves"]["tile_map"]["cells"][0]["at"])
        for page in (a, b):
            self.assertIn(page[3]["leaves"]["glyph_row"]["accent"], [i["code"] for i in page[3]["leaves"]["glyph_row"]["items"]])

    def test_the_eurostat_field_holds_no_aggregate_and_the_map_only_the_members_with_a_point(self):
        req, names, ids, composed, *_r = self.pages["sm4"]
        for k, q in composed["facts"].items():
            flt = (q.get("filter") or {}).get("geo")
            if isinstance(flt, list): self.assertFalse(set(flt) & set(EU_AGG), k)
        cells = {c["code"] for c in composed["leaves"]["tile_map"]["cells"]}
        self.assertFalse(cells & set(EU_AGG))
        self.assertTrue(cells < set(req["main"]["members"]))           # the members of the table that are not the EU's 27 have no point here: on the strip, not on the map
        self.assertEqual(len(cells), 27)

    def test_the_grids_light_the_members_below_where_nothing_stands_above_the_higher_one(self):
        req, names = c_request("sm3")
        top = max((r for r in req["rows"] if r["time"] == "2025" and r["dims"]["country"] in req["points"]), key=lambda r: float(r["value"]))["dims"]["country"]
        for other in ("MEX", "COL", "PER", "CHL", "ARG", "BOL"):   # (a pair whose lower line does not print level with a member that would light itself: the grid refuses that)
            req["main"]["named"] = [top, other]
            q, cands, dropped = FN.candidates(req)
            if any(c["id"] == "sc_count" for c in cands): break
        ids, composed, cands, dropped = page_of(req)
        self.assertIn("sc_count", ids)
        self.assertEqual(composed["leaves"]["unit_grid"]["pair"][0]["rule"]["op"], "lt")
        self.assertEqual(composed["leaves"]["unit_grid"]["pair"][0]["key"]["lit"][-1], {"w": "低的"})

    def test_one_year_of_rows_leaves_the_movers_out_and_four_sections_stand(self):
        req, names = c_request("sm4", years=["2025"])
        ids, composed, cands, dropped = page_of(req)
        self.assertEqual(ids, ["sc_place", "sc_rank", "sc_sizes", "sc_count"])
        self.assertEqual([d["angle"] for d in dropped], ["sk_movers"])
        draw(req, names, composed)

    def test_no_declared_members_or_no_points_give_no_c_page(self):
        for kw in ({"members": False}, {"points": False}):
            req, names = c_request("sm4", **kw)
            ctx, built, why = FN.skeleton_choice(FN.Req(req), req)
            self.assertNotEqual(built, "C", kw)
            q, cands, dropped = FN.candidates(req)
            self.assertFalse(any(c["id"].startswith("sc_") for c in cands), (kw, [c["id"] for c in cands]))
        req, names = c_request("sm3", points=False)
        ctx, built, why = FN.skeleton_choice(FN.Req(req), req)
        self.assertFalse(why["eligible"]["C"])

    def test_a_field_wider_than_a_tile_map_takes_the_outline_map_and_no_grid(self):
        import test_leaves_tile_map as TM
        req, names = c_request("sm3", points=False)
        with open(os.path.join(FIX, "wb-unemployment.csv"), encoding="utf-8") as fh:
            rows = [r for r in csv.DictReader(fh) if r["value"] != "" and r["date"] in C_YEARS["sm3"]]
        table = req["main"]["table"]
        req["rows"] = [{"src": f"series:{table}/{r['country']}:{r['date']}:value", "table": table, "dims": {"country": r["country"]}, "time": r["date"], "value": r["value"]} for r in rows]
        has_point = {c for c in {r["country"] for r in rows} if _has_point(TM, c)}
        rows = [r for r in rows if r["country"] in has_point]               # (the economies the outline file has no entry for are no members of this field)
        req["rows"] = [x for x in req["rows"] if x["dims"]["country"] in has_point]
        codes = sorted({r["country"] for r in rows})
        for r in rows: names.setdefault(r["country"], r["country_name"][:8])
        req["main"]["members"] = codes
        req["points"] = outline_points(TM, codes)
        req["labels"] = reviewed_names(codes)
        ids, composed, cands, dropped = page_of(req)
        self.assertGreater(len(codes), FN.TILE_MAX)
        self.assertEqual(ids[0], "sc_place")
        self.assertEqual(composed["sections"][0]["layer"], "member_map")
        called = [c["code"] for c in composed["leaves"]["member_map"]["cells"] if "text" in c]
        self.assertTrue({"BRA", "MEX"} <= set(called) and len(called) <= 4)                # the asked and the two ends are called out, no more
        self.assertNotIn("sc_count", ids)                                                  # a grid pair draws up to SKEL_GRID_MAX members
        self.assertIn("sc_count", [d["angle"] for d in dropped])

    def test_a_rate_s_differences_are_percentage_points_and_a_per_head_amount_s_are_its_own_unit(self):
        # the pages' changes and gaps print in the format layer 1 hands as fmts.delta: percentage points for a percent, the unit itself otherwise
        for n, (req, names, ids, composed, cands, dropped, html, bodies) in self.pages.items():
            minus = {k for k, v in composed["facts"].items() if v.get("op") == "minus" and v["fmt"] != "n"}   # (a count of members left over is a plain number)
            self.assertTrue({"sk_d", "sk_mad"} <= minus, n)
            self.assertEqual({composed["facts"][k]["fmt"] for k in minus}, {"pp"}, n)
            head = re.sub(r"<[^>]+>", "", re.search(r"<h1.*?</h1>", html, re.S).group(0))
            self.assertIn("个百分点", head, n)
            self.assertNotRegex(head, r"[0-9]%", n)
            body = re.sub(r"<[^>]+>", "", html)
            for k in ("sk_da", "sk_db"):
                if k in composed["facts"]: self.assertEqual(composed["facts"][k]["fmt"], "pp")
            self.assertNotRegex(re.sub(r"数据来源.*", "", body), r"(涨|降)了 ?[0-9.]+%", n)
        req, names = c_gdp_request()
        ids, composed, cands, dropped = page_of(req)
        self.assertEqual(ids, list(FN.SKEL_C_SECTIONS))
        self.assertEqual({v["fmt"] for k, v in composed["facts"].items() if v.get("op") == "minus" and v["fmt"] != "n"}, {"x0"})   # a per-head amount: its own unit, no percentage points
        html, bodies = draw(req, names, composed, source="世界银行「人均GDP」")
        self.assertNotIn("个百分点", html)
        self.assertIn("美元", re.sub(r"<[^>]+>", "", re.search(r"<h1.*?</h1>", html, re.S).group(0)))
        # skeleton B's own pages follow the same convention (sm10 a percent, sm1 a per-head amount)
        for n, unit in (("sm10", "个百分点"), ("sm1", "美元")):
            req, names = request(n)
            ids, composed, cands, dropped = page_of(req)
            fmts = {v["fmt"] for k, v in composed["facts"].items() if v.get("op") == "minus"}
            self.assertEqual(fmts, {"pp"} if n == "sm10" else {"x0"}, n)
            self.assertIn(unit, FMT_DEFS[next(iter(fmts))]["suffix"])

    def test_names_are_the_name_table_s_only_and_a_place_with_none_is_never_named(self):
        for n, (req, names, ids, composed, cands, dropped, html, bodies) in self.pages.items():
            table = reviewed_names(list(req["main"]["members"]))
            self.assertEqual({c: names[c] for c in req["main"]["members"]}, table, n)                                   # the page's labels are the name table's reviewed Chinese names, none cut or English
            self.assertFalse(re.search(r"[A-Za-z]{3}", re.sub(r"<(script|style)\b.*?</\1>|<[^>]+>", "", html, flags=re.S)), n)
        req, names, *_r = self.pages["sm4"]
        self.assertEqual(req["labels"]["EL"], "希腊")                                  # Eurostat's EL resolves through the table's alias (EL is GR), as the real path does
        self.assertFalse({"EA21", "EU27_2020"} & set(req["main"]["members"]))          # the aggregates are no members: not in the field
        self.assertNotIn("EA21", names)                                                # (no entry for EA21)
        # a member the table has no name for (here HU, left out of the labels) is out of the skeleton's field: no leaf draws it, counts and ranks skip it
        req, names = c_request("sm4")
        req["labels"] = {c: z for c, z in req["labels"].items() if c != "HU"}
        ids, composed, cands, dropped = page_of(req)
        dumped = json.dumps(composed["leaves"], ensure_ascii=False)
        self.assertNotIn('"HU"', dumped)
        self.assertNotIn('"HU"', json.dumps(composed["facts"]))
        self.assertEqual(composed["facts"]["sk_nm"]["filter"]["geo"].count("HU"), 0)
        # an asked place with no name: no C page
        req["labels"] = {c: z for c, z in req["labels"].items() if c != "FR"}
        ctx, why = FN.skel_context(FN.Req(req), req)
        self.assertIsNone(ctx)
        self.assertIn("reviewed Chinese name", why)
        # no heads names a member beyond the asked and the highest three and the ends the sections choose among the named
        for n, (req, names, ids, composed, cands, *_r) in self.pages.items():
            for s_ in composed["sections"][:5]:
                for code in re.findall(r"\{name\.([A-Za-z0-9_]+)\}", s_["title"] + s_["text"]): self.assertIn(code, names, (n, s_["id"], code))

    def test_the_headline_answers_the_direction_the_question_asks(self):
        words = lambda composed: re.sub(r"\{[^}]*\}", "·", composed["title"])
        name1 = lambda composed: re.findall(r"\{name\.([A-Za-z0-9_]+)\}", composed["title"])[0]
        a, b = self.pages["sm3"], self.pages["sm4"]
        self.assertIn("更高", words(a[3])); self.assertEqual(name1(a[3]), "BRA")            # "who is higher": the higher of the two first
        self.assertIn("最低", words(b[3])); self.assertEqual(name1(b[3]), "DE")             # "who is lowest": the lowest of the three first, its gap to the highest after it
        self.assertIn("{name.ES}", b[3]["title"])
        self.assertEqual(b[3]["leaves"]["glyph_row"]["accent"], "DE")                         # the one accent is the answer's
        # no direction in the question: the gap, the higher first
        req, names = c_request("sm4")
        req["question"] = "德国、法国、西班牙最近一年的失业率"
        ids, composed, cands, dropped = page_of(req)
        self.assertNotIn("最低", words(composed)); self.assertEqual(name1(composed), "ES")
        # a question holding both directions asks neither
        req["question"] = "谁最高，谁最低？"
        self.assertEqual(page_of(req)[1]["title"], composed["title"])

    def test_each_section_has_one_small_line_under_its_picture_and_the_body_does_not_repeat_it(self):
        reading = ("每个点", "每块", "每格", "圆的面积", "空心点", "颜色越深", "线越长")
        for n, (req, names, ids, composed, cands, dropped, html, bodies) in self.pages.items():
            for s_ in composed["sections"][:5]:
                self.assertFalse([w for w in reading if w in s_["title"] + s_["text"]], f"{n} {s_['id']}: the reading is in the head or the body")
                data = composed["leaves"][s_["layer"]]
                # (12-07, gap 6) a how-to-read line stays only where the picture does not explain itself (findings.READ_KEPT): the beeswarm
                self.assertEqual(bool(data.get("footnote")), s_["id"] == "sc_rank", f"{n} {s_['id']}: a line under the picture where the picture explains itself, or none under the beeswarm")
            self.assertEqual(len(re.findall(r"每个点是一个|每格是一个|圆的面积就是|空心点是", re.sub(r"<[^>]+>", "", html))), 1, n)

    def test_the_footer_names_the_table_source_the_request_gives(self):
        for n, (req, names, ids, composed, cands, dropped, html, bodies) in self.pages.items():
            self.assertIn(f"数据来源：{C_SOURCE[n]}。", re.sub(r"<[^>]+>", "", html), n)
            self.assertNotIn("数据来源：s。", re.sub(r"<[^>]+>", "", html))

    def test_every_section_that_says_highest_lowest_ends_or_rank_computes_over_the_set_its_picture_draws(self):
        """The set a sentence ranks over is the set of a count fact (op n over exactly those places) and is the set the section's picture draws; a section that cannot draw
        the whole field (the map holds the members with a point) says its own count; the headline over the asked says it compares the asked."""
        for n, (req, names, ids, composed, cands, dropped, html, bodies) in self.pages.items():
            f, leaves, by = composed["facts"], composed["leaves"], req["main"]["by"]
            vals = recompute(composed, req["rows"])
            members = set(req["main"]["members"])
            rows = {}
            for r in req["rows"]: rows.setdefault(r["dims"][by], {})[r["time"]] = float(r["value"])
            y1 = f["sk_" + C_NAMED[n][0].lower() + "1"]["time"]
            fset = lambda k: set(f[k]["filter"][by])
            title = {s_["id"]: s_["title"] for s_ in composed["sections"] if "title" in s_}
            names_in = lambda t: re.findall(r"\{name\.([A-Za-z0-9_]+)\}", t)
            asked = set(C_NAMED[n])
            for k in ("sk_nk", "sk_nc", "sk_nm", "sk_nv"):
                if k in f: self.assertEqual(vals[k], len(fset(k)), f"{n} {k}: the count is the size of its set")
                if k in f: self.assertLessEqual(fset(k), members, f"{n} {k}")
            # the headline over the asked: its count is the asked set, and (a direction asked) the name it opens on is that set's lowest or highest
            self.assertEqual(fset("sk_nk"), asked, n)
            if len(asked) > 2: self.assertIn("{sk_nk}", composed["title"], n)
            else: self.assertNotIn("{sk_nk}", composed["title"], n)
            first = names_in(composed["title"])[0]
            pick = min if n == "sm4" else max
            self.assertEqual(first, pick(asked, key=lambda c: (rows[c][y1], c)), n)
            # the map: the ends the head names are the highest and the lowest of the cells it draws, and its count is that set's
            cells = {c["code"] for c in leaves[C_MAP[n]]["cells"]}
            self.assertEqual(fset("sk_nc"), cells, n)
            place_words = title["sc_place"] + next(s_["text"] for s_ in composed["sections"] if s_["id"] == "sc_place")   # (the head, or the head and the sentence under it, names the count and the two ends)
            self.assertIn("{sk_nc}", place_words, n)
            hi, lo = names_in(place_words)[:2]
            self.assertEqual((hi, lo), (max(cells, key=lambda c: (rows[c][y1], c)), min(cells, key=lambda c: (rows[c][y1], c))), n)
            self.assertEqual(f["sk_nm"]["filter"][by] != f["sk_nc"]["filter"][by], len(cells) < len(fset("sk_nm")), n)
            if len(cells) < len(fset("sk_nm")): self.assertEqual(vals["sk_nr"], len(fset("sk_nm")) - len(cells), n)   # the members it cannot draw are counted in its words
            self.assertTrue(cells <= fset("sk_nm"), n)
            # the strip: ranks, count and average over the members it draws
            strip = {r["code"] for r in leaves["dot_strip"]["rows"]}
            self.assertEqual((fset("sk_nm"), fset("sk_pa"), fset("sk_pb"), fset("sk_sav")), (strip,) * 4, n)
            # the circles: the asked and the highest three of the same field
            items = {i["code"] for i in leaves["glyph_row"]["items"]}
            self.assertEqual(items - asked, set(sorted(strip - asked, key=lambda c: (-rows[c][y1], c))[:3]), n)
            # the grids: every member of the field, counts over the same set
            for g in leaves["unit_grid"]["pair"]: self.assertEqual({m["code"] for m in g["members"]}, strip, n)
            self.assertTrue(fset("sk_na") <= strip and fset("sk_nb") <= strip, n)
            # the movers' average: over the members that hold both years, counted, and every drawn row among them
            self.assertEqual(fset("sk_mav0"), fset("sk_nv"), n)
            self.assertTrue({r["code"] for r in leaves["change_dots"]["rows"]} <= fset("sk_nv"), n)

    def test_the_map_legend_says_which_members_are_coloured(self):
        for n, (req, names, ids, composed, cands, dropped, html, bodies) in self.pages.items():
            text = re.sub(r"<[^>]+>", "", html)
            self.assertNotIn("页标题说的成员", text, n)                              # no fixed phrase about the headline
        # the tile map of sm4: the accent is the headline's subject (DE, the lowest) and the line names it; ES, named in the headline too, is no accent and is not in the line
        text = re.sub(r"<[^>]+>", "", self.pages["sm4"][6])
        self.assertIn("色是德国", text)
        self.assertNotRegex(text, r"色是德国[、，]?西班牙")

    def test_skeleton_b_is_still_built_where_the_rule_wants_b_and_the_field_has_points(self):
        req, names = request("sm1")
        req["points"] = {c: [0.0, 0.0] for c in req["main"]["members"]}
        ids, composed, cands, dropped = page_of(req)
        self.assertEqual(ids, list(FN.SKEL_SECTIONS))

    def test_the_candidates_reply_names_the_skeleton_layer_1_keeps_as_the_domain_s_last(self):
        req, names = request("sm1", extra={"mode": "candidates", "domain": "gdp_pc"})
        self.assertEqual(FN.answer(req).get("skeleton"), "B")
        req1, _ = request("sm1", named=["JPN"], extra={"mode": "candidates"})
        self.assertNotIn("skeleton", FN.answer(req1))


class RealPath(unittest.TestCase):
    """The requests the stand-in runs sm1 and sm10 handed the findings child (12-06 10:57): the table step fetched the asked places alone (World
    Bank filter country = the asked, years 2016 to 2025), so main.members held the asked only and no field stood; the skeleton's field sections
    refused and the page fell back to today's three findings (gap, rank, lines), the model picking among them. With the field fetched beside the
    asked (every economy, main.members declared), the reply is skeleton B, its five sections in order, and declares that order fixed: layer 1
    passes every candidate as the picks and asks the model nothing (src/next_run.rs fixed_picks)."""

    @staticmethod
    def as_run(name):
        c = CASES[name]
        rows, _ = load(name)
        rows = [r for r in rows if r["dims"]["country"] in c["named"] and "2016" <= r["time"] <= "2025"]
        req, _ = request(name, rows=rows, members=list(c["named"]), extra={"mode": "candidates", "domain": name})
        return req

    def test_the_run_s_request_holds_no_field_so_no_skeleton_and_no_fixed_order(self):
        for n in CASES:
            got = FN.answer(self.as_run(n))
            self.assertEqual(sorted(c["id"] for c in got["candidates"]), ["gap", "lines", "rank"], n)
            self.assertNotIn("skeleton", got, n)
            self.assertNotIn("fixed_order", got, n)
            ctx, built, why = FN.skeleton_choice(FN.Req(self.as_run(n)), self.as_run(n))
            self.assertEqual(built, "B", f"{n}: the rule builds B; only the field is missing")
            self.assertIsNone(FN.skeleton_page(FN.Req(self.as_run(n)), self.as_run(n)), n)

    def test_with_the_field_the_reply_is_the_five_sections_in_a_fixed_order_and_every_one_is_the_picks(self):
        for n in CASES:
            req, _ = request(n, extra={"mode": "candidates", "domain": n})
            got = FN.answer(req)
            ids = [c["id"] for c in got["candidates"]]
            self.assertEqual((ids, got.get("skeleton"), got.get("fixed_order")), (list(FN.SKEL_SECTIONS), "B", True), n)
            composed = FN.compose({**req, "mode": "compose", "picks": ids})
            self.assertEqual([s["id"] for s in composed["sections"]][:5], ids, n)
            for picks in (ids[:3], ids[1:] + ids[:1]):
                with self.assertRaises(FN.Refused): FN.compose({**req, "mode": "compose", "picks": picks})
            self.assertIn("refused", FN.answer({**req, "mode": "compose", "picks": ids[:4]}), n)

    def test_the_field_beside_a_main_of_named_places_feeds_only_the_whole_sections_and_the_main_stays_theirs(self):
        """(12-06) page_short3 wants all_places beside its main (src/next_run.rs field_input): main.members stay the asked, the whole table's members
        come as the request's field (the main's first). The main stays the asked places; the skeleton's sections read the field and the page is the
        very page the main widened to the field gives (the same candidates, facts, sections and leaves); with no field (a failed fetch) the page is
        today's three findings over the asked alone."""
        for n in CASES:
            c = CASES[n]
            rows, _ = load(n)
            rows = [r for r in rows if "2016" <= r["time"] <= "2025"]
            field = list(c["named"]) + sorted({r["dims"]["country"] for r in rows} - set(c["named"]))
            beside, _ = request(n, rows=rows, members=list(c["named"]), extra={"mode": "candidates", "domain": n, "field": {"members": field}})
            wide, _ = request(n, rows=rows, extra={"mode": "candidates", "domain": n})
            q = FN.Req(beside)
            self.assertEqual((q.members, sorted(q.panel)), (list(c["named"]), sorted(c["named"])), f"{n}: the main stays the asked")
            self.assertEqual(len(q.fpanel), len(field), n)
            got = FN.answer(beside)
            ids = [x["id"] for x in got["candidates"]]
            self.assertEqual((ids, got.get("skeleton"), got.get("fixed_order")), (list(FN.SKEL_SECTIONS), "B", True), n)
            self.assertEqual(got, FN.answer(wide), n)
            self.assertEqual(FN.compose({**beside, "mode": "compose", "picks": ids}), FN.compose({**wide, "mode": "compose", "picks": ids}), n)
            # the failed fetch: no field, the asked's rows alone, today's page
            alone = {**beside, "rows": [r for r in rows if r["dims"]["country"] in c["named"]]}
            alone.pop("field")
            got = FN.answer(alone)
            self.assertEqual((sorted(x["id"] for x in got["candidates"]), got.get("skeleton")), (["gap", "lines", "rank"], None), n)
            # a field that holds no asked place, or too few members for a wide field, is no field
            self.assertIsNone(FN.field_view(FN.Req({**beside, "field": {"members": field[len(c["named"]):]}})), n)
            self.assertIsNone(FN.field_view(FN.Req({**beside, "field": {"members": field[:FN.NAMED_MIN - 1]}})), n)


class Aggregates(unittest.TestCase):
    def test_counts_and_means_use_only_the_declared_members(self):
        req, names = eu_request()
        ids, composed, cands, dropped = page_of(req)
        self.assertEqual(ids, list(FN.SKEL_SECTIONS))
        vals = recompute(composed, req["rows"])
        members = set(req["main"]["members"])
        self.assertEqual(len(members), 35)
        self.assertFalse(members & set(EU_AGG))
        for k, q in composed["facts"].items():
            flt = (q.get("filter") or {}).get("geo")
            if isinstance(flt, list):
                self.assertFalse(set(flt) & set(EU_AGG), f"{k} counts an aggregate")
                self.assertTrue(set(flt) <= members, k)
        rows = composed["leaves"]["dot_strip"]["rows"]
        self.assertFalse({r["code"] for r in rows} & set(EU_AGG))
        self.assertEqual(sorted(r["code"] for r in rows), sorted(g for g in members if any(r_["dims"]["geo"] == g and r_["time"] == composed["facts"]["sk_pl1"]["time"] for r_ in req["rows"])))
        # the rank slope's count is the drawn members (a window of the field), none of them an aggregate
        self.assertFalse({r["code"] for r in composed["leaves"]["rank_slope"]["rows"]} & set(EU_AGG))
        self.assertEqual(vals["sk_fn"], len(composed["leaves"]["rank_slope"]["rows"]))
        # the aggregates' own rows differ from the members' mean: counting them would have changed the number
        y1 = composed["facts"]["sk_pl1"]["time"]
        held = [g for g in members if any(r["dims"]["geo"] == g and r["time"] == y1 for r in req["rows"])]
        with_agg = held + list(EU_AGG)
        mean = lambda gs: sum(float(r["value"]) for r in req["rows"] if r["dims"]["geo"] in gs and r["time"] == y1) / len(gs)
        self.assertNotAlmostEqual(mean(held), mean(with_agg), places=3)
        self.assertAlmostEqual(vals["sk_sav"], mean(held), places=6)

    def test_with_no_declared_members_the_field_sections_refuse(self):
        req, names = eu_request(members=False)
        q = FN.Req(req)
        self.assertFalse(q.members_given)
        self.assertTrue({"EU27_2020", "EA21"} <= set(q.members))     # without the list the aggregates are members as far as the rows say
        ctx, built, why = FN.skeleton_choice(q, req)
        self.assertEqual(built, "B")                                  # the asked's own series still make the skeleton's sections that need no field
        for fn in (FN.sk_movers, FN.sk_strip, FN.sk_context):
            c, w = fn(ctx)
            self.assertIsNone(c, fn.__name__)
        c, w = FN.sk_field(ctx)                                       # the first section falls back to the asked's own lines: no rank, no count
        self.assertEqual(c["layer"], "line")
        self.assertFalse([k for k, v in c["facts"].items() if v.get("op") in ("position", "n", "mean")])
        ids, composed, cands, dropped = page_of(req)                  # two sections stand: no skeleton page, today's named-field page
        self.assertFalse(any(i.startswith("sk_") for i in ids), ids)


class SaidAboutTheField(unittest.TestCase):
    """What a line says about "the highest" is true of the whole field, not only of the others (12-07, found on the real page): the background's added three are
    the highest of the others, so where an asked member stands above them the line says "besides X" (words story.skel.context.text_x); and a dek's "has led all
    along" names who it led (words story.skel.dek_*_vs) unless the member led every member of the field at every year drawn."""

    DEFAULT = {"eu": ("PL", "SE"), "sm1": ("JPN", "KOR"), "sm3": ("BRA", "MEX")}

    @staticmethod
    def build(shape, named):
        req, names = eu_request(named=named) if shape == "eu" else request(shape, named=named)
        q = FN.Req(req)
        ctx, built, why = FN.skeleton_choice(q, req)
        return req, names, q, ctx, built

    @staticmethod
    def plain(parts, names):
        out = ""
        for kind, v in parts:
            out += v if kind == "w" else names[v] if kind == "n" else "<%s>" % v
        return out

    def test_the_background_line_excludes_the_asked_members_that_stand_above_the_added_three_and_is_plain_where_none_does(self):
        seen = {}
        for shape in self.DEFAULT:
            req, names, q, ctx, built = self.build(shape, self.DEFAULT[shape])
            y1 = ctx["y1"]
            rank = sorted(ctx["mem1"], key=lambda c: (-q.panel[c][y1][0], c))
            for named in ((rank[0], rank[8]), (rank[1], rank[2]), (rank[7], rank[8]), (rank[10], rank[3]), (rank[-3], rank[-9])):
                req, names, q, ctx, built = self.build(shape, named)
                if "a" not in ctx: continue
                c, why = FN.sk_context(ctx)
                self.assertIsNotNone(c, (shape, named, why))
                pool = sorted((x for x in ctx["mem1"] if x not in named and all(y in q.panel[x] for y in ctx["ys"])), key=lambda x: (-q.panel[x][y1][0], x))
                t = pool[0]
                want = [x for x in named if q.panel[x][y1][0] > q.panel[t][y1][0]]
                text = self.plain(c["text"], names)
                if want:
                    seen[shape, "excl"] = seen.get((shape, "excl"), 0) + 1
                    self.assertIn("除" + WORDS["story.join"].join(names[x] for x in want) + "外最高的三个", text, (shape, named))   # (every asked member above them, none else)
                    self.assertIn("其余" + WORDS[FN.NOUN["one"]] + "里最高的是" + names[t], text, (shape, named)); self.assertNotIn("。最高的是", text)
                else:
                    seen[shape, "plain"] = seen.get((shape, "plain"), 0) + 1
                    self.assertNotIn("除", text, (shape, named)); self.assertIn("。最高的是" + names[t], text)
        for shape in self.DEFAULT:   # (each table shows both: an asked member at the top, and none above the added three)
            self.assertGreaterEqual(seen.get((shape, "excl"), 0), 1, shape); self.assertGreaterEqual(seen.get((shape, "plain"), 0), 1, shape)

    def test_a_dek_that_says_led_all_along_names_the_other_unless_the_whole_field_was_led(self):
        seen = {"field": 0, "pair": 0}
        for shape, named in (("sm1", ("LUX", "IRL")), ("sm1", ("IRL", "ISL")), ("sm1", ("CHE", "SGP")), ("sm10", ("ARE", "KWT")), ("sm10", ("DNK", "KWT")),
                             ("eu", ("ES", "FI")), ("eu", ("MK", "FI")), ("eu", ("FI", "SE"))):
            req, names, q, ctx, built = self.build(shape, named)
            self.assertEqual(built, "B"); self.assertFalse(ctx["cross"], (shape, named))
            f, title, dek = FN.sk_headline(ctx)
            a, b = ctx["a"], ctx["b"]
            led = all(q.panel[a][y][0] > q.panel[c][y][0] for c in ctx["mem1"] if c not in (a, b) for y in ctx["ys"] if y in q.panel[c])   # (the field the page draws: the members that hold the last year)
            text = self.plain(dek, names)
            self.assertIn("一直领先", text)
            self.assertEqual([v for k, v in dek if k == "n"], [a] if led else [a, b], (shape, named, text))   # (the other is named exactly where the field was not led)
            seen["field" if led else "pair"] += 1
        self.assertGreaterEqual(seen["pair"], 4); self.assertGreaterEqual(seen["field"], 1)


    def test_a_section_body_prints_at_most_four_numbers_and_two_extra_sentences_and_no_head_says_the_rest_highest(self):
        seen = {"mv": 0}
        for shape, named in (("eu", ("PL", "SE")), ("sm1", ("JPN", "KOR")), ("sm3", ("BRA", "MEX")), ("sm10", ("CHN", "IND")), ("sm1", ("SGP", "JPN"))):
            req, names, q, ctx, built = self.build(shape, named)
            ids, composed, cands, dropped = page_of(req)
            for c in cands:
                self.assertLessEqual(sum(1 for kind, _ in c["text"] if kind == "f"), FN.SKEL_BODY_NUMS, (shape, named, c["id"]))
                if c["id"] == "sk_movers": seen["mv"] += 1
                head = self.plain(c["title"], names)
                self.assertNotIn("其余最高的", head, (shape, named))
        self.assertGreaterEqual(seen["mv"], 3)


class Grid(unittest.TestCase):
    """The page's multi-line leaves (the ribbon and the context cells) drawn at label sizes 12 and 14 and plot heights min, default and max: nothing refused, no two texts over each other."""

    def test_label_size_by_plot_height(self):
        import prod
        import wbkit as K
        for n in CASES:
            req, names = request(n)
            ids, composed, cands, dropped = page_of(req)
            rows, _ = TSF.ledger(req, composed, names)
            K.setup(rows, names, run.tables)
            cases = {"gap_ribbon": "draw_gap_ribbon", "small_multiples": None}
            for layer in ("gap_ribbon", "small_multiples"):
                lo, mid, hi = prod.KNOBS[layer]["plot_h"][1][0], composed["style"][layer]["plot_h"], prod.KNOBS[layer]["plot_h"][1][1]
                for size in (12, 14):
                    for h in (lo, mid, hi):
                        mod = __import__("line" if layer == "gap_ribbon" else layer)
                        hero = {"data": composed["leaves"][layer], "style": {layer: {**composed["style"][layer], "size": size, "plot_h": h}}}
                        svg = (mod.draw_gap_ribbon if layer == "gap_ribbon" else mod.draw)(hero)
                        svg = svg[0] if isinstance(svg, tuple) else svg
                        self.assertEqual(box_overlaps(svg, size), [], f"{n} {layer} size {size} plot_h {h}")
                        self.assertFalse(re.search(r"[0-9]", re.sub(r"<[^>]+>", "", re.sub(r'<tspan data-src="[^"]*">[^<]*</tspan>', "", svg))), f"{n} {layer}: a digit outside an entry")

    def test_the_recipe_floor_is_three_and_nothing_caps_a_short_page_at_three_sections(self):
        import knobs
        r = next(r for r in knobs.RECIPES if r["name"] == "page_short3")
        self.assertEqual(r["without"]["findings"], 3)
        import story
        for layer in ("rank_slope", "gap_ribbon", "change_dots", "dot_strip", "small_multiples"): self.assertIn(layer, story.SHORT3_LAYERS)


class Crowding(unittest.TestCase):
    """The dot strip of a crowded field on a skeleton A page (the leaf's rules: tests in test_leaves_dot_strip.py): the World Bank's 200 economies' GDP per head
    (max / median 36, dots touching) are a beeswarm on a log axis, a made-up field of 36 members with one 50 times the median (synthetic-skewed-field.csv; no real source)
    is on a log axis with its dots on one line; the fields of internet use and of unemployment rates keep the straight strip."""
    pages = {}

    @classmethod
    def setUpClass(cls):
        for n in ("sm1-one", "syn"):
            req, names = a_request(n) if n != "syn" else request("syn")
            ids, composed, cands, dropped = page_of(req)
            cls.pages[n] = (req, composed, draw(req, names, composed)[0])

    @staticmethod
    def strip_dots(html):
        svg = re.search(r'<svg class="dot_strip.*?</svg>', html, re.S).group(0)
        return svg, [(float(a), float(b)) for a, b in re.findall(r'<circle cx="([0-9.]+)" cy="([0-9.]+)" r="[0-9.]+"[^>]*data-code=', svg)]

    def test_the_gdp_field_is_a_beeswarm_on_a_log_axis_and_no_dots_touch(self):
        req, composed, html = self.pages["sm1-one"]
        svg, pts = self.strip_dots(html)
        import dot_strip
        self.assertGreaterEqual(len(pts), 150)
        self.assertEqual([s["layer"] for s in composed["sections"]][:2], ["glyph_row", "dot_strip"])
        self.assertIn(WORDS_LOG, html)
        self.assertLess(dot_strip.overlap_share(pts, 4.5), dot_strip.OVERLAP_MAX)
        self.assertGreaterEqual(min(math.dist(a, b) for i, a in enumerate(pts) for b in pts[i + 1:]), 9.0 - 1e-6)
        ys = [y for _, y in pts]
        self.assertLessEqual(max(ys) - min(ys), 2 * dot_strip.SWARM_CAP)
        self.assertEqual(len(re.findall(r"[0-9]", re.sub(r"<[^>]+>", "", re.sub(r'<tspan data-src="[^"]*">[^<]*</tspan>', "", svg)))), 0)

    def test_the_synthetic_skewed_field_is_on_a_log_axis_on_one_line(self):
        req, composed, html = self.pages["syn"]
        svg, pts = self.strip_dots(html)
        self.assertEqual(len(pts), 36)
        self.assertIn(WORDS_LOG, html)
        self.assertEqual(len({y for _, y in pts}), 1)
        xs = sorted(x for x, _ in pts)
        self.assertGreater(xs[-2] - xs[0], 0.5 * (xs[-1] - xs[0]))   # the bulk fills the line; on a straight axis it would stand in its first tenth

    def test_the_straight_fields_keep_the_straight_strip(self):
        for n in ("sm10-one", "sm3-one"):
            req, names = a_request(n)
            html = draw(req, names, page_of(req)[1])[0]
            self.assertNotIn(WORDS_LOG, html, n)


class NearLevel(unittest.TestCase):
    """(12-07) A gap no bigger than one step of what it prints in, or SKEL_NEAR_IQR of the field's interquartile range, is told as "about level" (the head says "about the same", the gap small beside it),
    never as how much one is above the other: the page's headline over the pair, A's average head, B's strip head. The rule reads the data (the step of the gap's format, the field's spread), so
    one constant holds on a percent measure (sm3, sm10) and on a dollar amount (sm1); the clear pairs of the same data keep the head they had."""
    WAY = {"sm3": "SL.UEM", "sm1": "NY.GDP", "sm10": "IT.NET"}

    def pair(self, case, near):
        """(a, b) of the fixture's named places at its last year: the pair with the widest gap that is still about level (near), else the first and the last of the case's named places (a clear gap)."""
        rows, names = load(case)
        held = {}
        for r in rows: held[r["time"]] = held.get(r["time"], 0) + 1
        y1 = max(y for y in held if held[y] >= FN.SKEL_FIELD_MIN)   # (the year the page tells: the latest the field holds)
        at = {r["dims"]["country"]: float(r["value"]) for r in rows if r["time"] == y1 and names.get(r["dims"]["country"]) and float(r["value"]) > 0}
        if not near: return [CASES_ALL[case]["named"][0], CASES_ALL[case]["named"][-1]]
        d = FMT_DEFS[CASES_ALL[case]["fmt"]]
        step = 10 ** -int(d.get("dec", 0))
        thr = max(step, FN.SKEL_NEAR_IQR * FN.sk_iqr(list(at.values())))
        cs = sorted(at)
        ok = [(abs(at[a] - at[b]), a, b) for i, a in enumerate(cs) for b in cs[i + 1:] if step * 1.2 <= abs(at[a] - at[b]) <= thr * 0.9]
        self.assertTrue(ok, f"{case}: no pair about level")
        _, a, b = max(ok)
        return [a, b]

    def test_the_headline_over_a_pair_about_level_says_so_and_a_clear_pair_keeps_its_wording(self):
        for case in ("sm3", "sm1", "sm10"):
            near = page_of(request(case, named=self.pair(case, True))[0])[1]
            clear = page_of(request(case, named=self.pair(case, False))[0])[1]
            self.assertIn("差不多", near["title"], case)
            self.assertNotIn("差不多", clear["title"], case)
            self.assertTrue(re.search(r"\{sk_d\}", near["title"]), f"{case}: the small gap is still a ledger number")

    def test_a_pair_about_level_makes_a_page_whose_sections_still_state_no_value_twice(self):
        for case in ("sm3", "sm10"):
            req, names = request(case, named=self.pair(case, True))
            ids, composed, cands, dropped = page_of(req)
            html, bodies = draw(req, names, composed)
            check_no_repeat(self, html, f"near {case}")
            check_no_value_twice_on_the_page(self, html, f"near {case}")
            self.assertGreaterEqual(len(ids), FN.SKEL_MIN_SECTIONS, case)

    def test_the_average_head_of_skeleton_a_says_about_level_only_where_the_asked_stands_there(self):
        # sm3: Brazil 6.8% against a mean of 6.7% (a step); sm1 and sm10: a clear gap to the mean
        seen = {}
        for n in ("sm3-one", "sm1-one", "sm10-one"):
            req, names = a_request(n)
            ids, composed, cands, dropped = page_of(req)
            sit = next(c for c in composed["sections"] if c["id"] == "sk_sit")
            seen[n] = "差不多" in sit["title"]
            self.assertEqual(("{ska_g}" in sit["title"]), True, n)   # (the small gap or the large one: a ledger number either way)
        self.assertEqual(seen, {"sm3-one": True, "sm1-one": False, "sm10-one": False})

    def test_the_threshold_is_the_larger_of_one_step_and_a_share_of_the_spread(self):
        class Q: defs = {"pp": {"scale": 1, "dec": 1}, "usd": {"scale": 1, "dec": 0}}; panel = {}; change = "pp"
        ctx = {"q": Q, "y1": "2024", "mem1": []}
        wide, narrow = [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100], [0.0, 0.1, 0.2, 0.3, 0.4]
        self.assertAlmostEqual(FN.sk_iqr(wide), 50), self.assertAlmostEqual(FN.sk_iqr(narrow), 0.2)
        self.assertTrue(FN.sk_near(ctx, 6.8, 6.7, wide))        # one step (and 5% of a range of 50 is 2.5)
        self.assertTrue(FN.sk_near(ctx, 6.8, 9.0, wide))        # 2.2 <= 5% of the spread
        self.assertFalse(FN.sk_near(ctx, 6.8, 9.4, wide))
        self.assertTrue(FN.sk_near(ctx, 6.8, 6.7, narrow))      # the spread is tiny: still one step
        self.assertFalse(FN.sk_near(ctx, 6.8, 6.6, narrow))
        self.assertFalse(FN.sk_near(ctx, 6.8, 6.7, []) is False)  # no field: one step alone


import test_leaves_dot_strip as TDS  # noqa: E402  (its leader and text-box readers)
LEADERS, BOXES = TDS.leaders, TDS.text_boxes


class BracketClear(unittest.TestCase):
    """(12-07, the real path stopped at the page gate on sm1, sm4 and sm10: `svg3: 2.8 <times> x line (dot_strip)`.) The strip's bracket label, drawn centred on
    its stem, had the stem end inside the label's box, which the bake's text-on-a-line check reads as a finding. Each page is laid out in the bake
    (headless Chrome, the layout checks unchanged: bake.bake) on four data shapes: dollars on a log axis with a swarm (sm1), a percent of a field of
    100 (sm10), the Eurostat percent with three asked (sm4: DE, ES, FR), and a synthetic skewed field of 36; the bake must find no text on a line
    in any strip, and where the strip draws its bracket the label's stem stops short of the label's box."""

    def pages(self):
        import bake
        if not bake.chrome(): self.skipTest("no Chrome or Chromium to lay the page out in")
        for n in ("sm1", "sm10", "syn", "sm4"):
            if n == "sm4":
                req, names = eu_request(named=("DE", "ES", "FR"))
                req["labels"] = dict(names)
            else:
                req, names = request(n)
            ids, composed, cands, dropped = page_of(req)
            html, bodies = draw(req, names, composed, source="Eurostat" if n == "sm4" else "世界银行世界发展指标")
            yield n, ids, html, bodies

    def test_the_laid_out_page_has_no_text_on_a_line_in_any_strip_and_the_bracket_stem_ends_short_of_its_words(self):
        import bake
        seen = 0
        for n, ids, html, bodies in self.pages():
            for w in (1140, 1440):
                got = bake.bake({"html": html, "ready": "", "width": w})
                self.assertNotIn("error", got, (n, w, got.get("error")))
            for layer, svg in bodies.items():
                if layer != "dot_strip" or 'data-leader="bracket"' not in svg: continue
                seen += 1
                _, x, y0, y1 = next(l for l in LEADERS(svg) if l[0] == "bracket")
                for b in BOXES(svg):
                    self.assertFalse(b[0] + 2 < x + 0.4 and x - 0.4 < b[2] - 2 and y0 < b[3] - 2 and b[1] + 2 < y1, (n, b[4]))
        self.assertGreaterEqual(seen, 2)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "explore":
        req, names = request(sys.argv[2])
        ids, composed, cands, dropped = page_of(req)
        print(ids, dropped)
        html, bodies = draw(req, names, composed)
        print(len(html))
    else:
        unittest.main()
