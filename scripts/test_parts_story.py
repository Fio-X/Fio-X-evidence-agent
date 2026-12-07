#!/usr/bin/env python3
"""Self-test of the composition's story (runtime/leaves_py/parts_story.py through findings.py, the page recipe composition_story) on four
data shapes with test-only values and names:
  - q3-like: twenty places x four parts at one year (the parts' leaf rows summed per part), one place whose parts do not add up;
  - three parts over eight places, and six parts over twelve places (also with their totals over the years: three_years and six_years,
    whose pages add the series section over the totals, who moved most);
  - q2-like: one place's four sources (one of them 0 at every row) and its four uses (the "to" table); and q2's real rows (a run's
    stored request cut to a fixture): the sources drawn as the level's bar, the uses as the flow's own bar, one dimension a layer.
Each is composed and drawn by the real leaf child (run.py, node composition_story) over a ledger this test works out the way next_facts
does for the ops the page declares (value over a list filter, share, times, n, position), then laid out as a page with the opening picture and the
band the etching child (runtime/illus_hero/run_hero.py) draws from the lead section's subject. Checked: the pooled share is the parts'
sums over the totals' sum (not a mean of the places' shares), the bars run from the highest share of the title's part down, the title's
part is the one accent, each section's headline prints a ledger number and its "so what" line a times fact above 1 that its headline does
not print, the page holds the opening and the band, and no text of a layer overlaps another (the leaf's own check).
With PARTS_DIR set each page's html is kept there (for a screenshot).
Run: python3 -I -B scripts/test_parts_story.py"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LEAVES = os.path.join(ROOT, "runtime", "leaves_py")
HERO = os.path.join(ROOT, "runtime", "illus_hero", "run_hero.py")
sys.path.insert(0, LEAVES)
import findings as FN  # noqa: E402
import parts_story as PS  # noqa: E402
import run  # noqa: E402
import story  # noqa: E402
import wbkit as K  # noqa: E402
sys.path.insert(0, HERE)  # a sibling test (python -I leaves the script's folder off the path)
from test_story_findings import GROUP_SIDES, no_false_precision, printed_widths, sides_kept, sums_kept, tick_texts, units_bound, width_rows  # noqa: E402  (next_facts width_parts, next_ledger units_bound)

SHAPES = os.path.join(ROOT, "runtime", "pi", "assets", "naturalearth-admin0-50m.geojson")
# the page rules (four editorial rules counted from the page's DOM), outside the repo: PAGE_RULES names the script; unset, not run here
RULES = os.environ.get("PAGE_RULES", "")
FMT_DEFS = {"gwh": {"scale": 1, "dec": 0, "suffix": " 吉瓦时"}, "story_delta": {"scale": 1, "dec": 0, "suffix": " 吉瓦时"},
            "story_year": {"scale": 1, "dec": 0, "suffix": ""}, "story_times": {"scale": 1, "dec": 1, "suffix": ""},
            "ktoe": {"scale": 1, "dec": 1, "suffix": " 千吨油当量"}}   # q2_real's unit, as its stored request formats it
FMTS = {"value": "gwh", "delta": "story_delta", "year": "story_year", "times": "story_times"}
TABLE, FIXED = "nrg_bal_peh", {"freq": "A", "nrg_bal": "GEP", "unit": "GWH"}
PART_KIND = "siec_group"
PART_NAMES = {"fossil": "化石能源", "nuclear": "核能", "renewable": "可再生能源", "other": "其他", "hydro": "水电", "wind": "风电", "solar": "太阳能",
              "coal": "煤", "gas": "天然气", "oil": "石油"}
PLACES = {"FR": "法国", "DE": "德国", "ES": "西班牙", "IT": "意大利", "PL": "波兰", "SE": "瑞典", "NL": "荷兰", "FI": "芬兰", "AT": "奥地利", "BE": "比利时",
          "CZ": "捷克", "EL": "希腊", "RO": "罗马尼亚", "BG": "保加利亚", "HU": "匈牙利", "DK": "丹麦", "IE": "爱尔兰", "SK": "斯洛伐克", "SI": "斯洛文尼亚", "HR": "克罗地亚"}
USE_NAMES = {"ind": "工业", "tra": "交通运输", "hh": "家庭", "srv": "商业公服", "agr": "农林业", "fish": "渔业", "nsp": "其他未列明"}


def row(table, dims, code, y, v):
    key = ".".join(str(dims[k]) for k in sorted(dims))
    return {"src": f"series:{table}/{key}:{y}:OBS_VALUE", "table": table, "dims": dict(dims), "time": str(y), "value": round(v, 3)}


def request(groups, shares, totals, year=2024, broken=()):
    """A composition request: each place's total row and its parts' leaf rows (a part's value split over its input codes, 60/40 where it has
    two), at `year`; a place in `broken` has one leaf row 5% short of its total."""
    rows = []
    for c, t in totals.items():
        rows.append(row(TABLE, {**FIXED, "geo": c, "siec": "TOTAL"}, c, year, t))
        rest = t
        for i, (p, ins) in enumerate(groups):
            v = t * shares[c][i]
            parts = [v] if len(ins) == 1 else [v * 0.6, v * 0.4] + [0.0] * (len(ins) - 2)
            for code, x in zip(ins, parts):
                if c in broken and i == 0 and code == ins[0]: x *= 0.95
                rows.append(row(TABLE, {**FIXED, "geo": c, "siec": code}, c, year, x))
            rest -= v
    members = list(totals)
    return {"rows": rows, "main": {"table": TABLE, "by": "geo", "filter": {**FIXED, "siec": "TOTAL"}, "members": members},
            "parts": {"dim": "siec", "total": "TOTAL", "kind": PART_KIND, "groups": [[p, list(ins)] for p, ins in groups]},
            "fmts": FMTS, "fmt_defs": FMT_DEFS, "words": {"measure": "发电结构", "unit": "吉瓦时"}}


def with_years(req, totals, factor, years=range(2015, 2024)):
    """req with each member's total row at each of `years` (before the page's year): its last total times factor(i, y), i the
    member's index (the trend section's rows: every member's total over the years in a row that end at the page's year)."""
    for i, (c, t) in enumerate(totals.items()):
        for y in years:
            req["rows"].append(row(TABLE, {**FIXED, "geo": c, "siec": "TOTAL"}, c, y, t * factor(i, y)))
    return req


def norm(xs):
    s = sum(xs)
    return [x / s for x in xs]


def q3():
    groups = [("fossil", ["C0000X0350-0370", "G3000"]), ("nuclear", ["N900H"]), ("renewable", ["RA000", "W6100_6220"]), ("other", ["X9900"])]
    codes = list(PLACES)
    totals = {c: 600000 / (1 + 0.35 * i) * (2.5 if c in ("DE", "IT", "PL") else 1) for i, c in enumerate(codes)}
    fos = [0.08, 0.41, 0.23, 0.49, 0.68, 0.01, 0.45, 0.04, 0.12, 0.21, 0.41, 0.51, 0.33, 0.29, 0.25, 0.08, 0.52, 0.14, 0.27, 0.23]
    nuc = [0.65, 0.0, 0.2, 0.0, 0.0, 0.3, 0.03, 0.4, 0.0, 0.41, 0.4, 0.0, 0.2, 0.4, 0.45, 0.0, 0.0, 0.6, 0.35, 0.0]
    shares = {c: norm([fos[i], nuc[i], max(0.0, 1 - fos[i] - nuc[i] - 0.02), 0.02]) for i, c in enumerate(codes)}
    # the members' totals over 2015-2023: most a little higher than at 2024 (the whole fell), a few rising, the whole's peak at 2018
    fall = lambda i, y: (1.0 + 0.012 * (2024 - y) * (1 if i % 5 else -0.5)) * (1.02 if y == 2018 else 1.0)
    return with_years(request(groups, shares, totals, broken=("HR",)), totals, fall), {**PLACES, **PART_NAMES}


def three():
    groups = [("coal", ["C0100", "C0200"]), ("gas", ["G3000"]), ("oil", ["O4000"])]
    codes = list(PLACES)[:8]
    totals = {c: 90000 - 7000 * i for i, c in enumerate(codes)}
    shares = {c: norm([0.2 + 0.08 * i, 0.5 - 0.03 * i, 0.3]) for i, c in enumerate(codes)}
    return request(groups, shares, totals, year=2023), {**PLACES, **PART_NAMES}


def six():
    groups = [("coal", ["C0100"]), ("gas", ["G3000"]), ("nuclear", ["N900H"]), ("hydro", ["RA100"]), ("wind", ["RA300"]), ("solar", ["RA400"])]
    codes = list(PLACES)[:12]
    totals = {c: 300000 - 20000 * i for i, c in enumerate(codes)}
    shares = {c: norm([0.05 + 0.04 * (i % 6), 0.2, 0.1 + 0.05 * (i % 3), 0.15, 0.1 + 0.03 * i, 0.08]) for i, c in enumerate(codes)}
    return request(groups, shares, totals), {**PLACES, **PART_NAMES}


def six_years():
    """six's twelve places with their totals over 2015-2023 as well: four of them (every third) higher before (they fell), the rest lower
    (they rose), the largest place the largest mover and against the pooled total, which rose (the change section's other case)."""
    req, names = six()
    totals = {c: 300000 - 20000 * i for i, c in enumerate(list(PLACES)[:12])}
    return with_years(req, totals, lambda i, y: 1 - 0.02 * (2024 - y) * (1 if i % 3 else -1.5)), names


def three_years():
    """three's eight places with their totals over 2015-2022 as well (its page's year is 2023): the three largest moved a few percent a
    year, the five others hardly (the change section draws the movers and counts the rest under its picture)."""
    req, names = three()
    totals = {c: 90000 - 7000 * i for i, c in enumerate(list(PLACES)[:8])}
    return with_years(req, totals, lambda i, y: 1 + (0.03 if i < 3 else 0.002) * (2023 - y) * (1 if i % 2 else -1), years=range(2015, 2023)), names


def steady_req():
    """six's twelve places of like size (100,000 up by 1,000), each a third higher or lower over 2015-2024: every small chart moves well
    over a tenth of the shared scale (no index)."""
    totals = {c: 100000 + 1000 * i for i, c in enumerate(list(PLACES)[:12])}
    shares = {c: norm([0.05 + 0.04 * (i % 6), 0.2, 0.1 + 0.05 * (i % 3), 0.15, 0.1 + 0.03 * i, 0.08]) for i, c in enumerate(totals)}
    groups = [("coal", ["C0100"]), ("gas", ["G3000"]), ("nuclear", ["N900H"]), ("hydro", ["RA100"]), ("wind", ["RA300"]), ("solar", ["RA400"])]
    req = request(groups, shares, totals)
    return with_years(req, totals, lambda i, y: 1 + 0.04 * (2024 - y) * (1 if i % 2 else -1))


def six_fall(rest=0.004):
    """six's twelve places, every one lower in 2024 than before (one way only: the change section's dots, not its diverging bars); `rest`:
    the yearly rate the eight smaller places fell by."""
    req, names = six()
    totals = {c: 300000 - 20000 * i for i, c in enumerate(list(PLACES)[:12])}
    return with_years(req, totals, lambda i, y: 1 + (0.03 if i < 4 else rest) * (2024 - y)), names


def q2(us=(0.36, 0.26, 0.22, 0.1, 0.03, 0.01, 0.02)):
    """`us`: the seven uses' shares of the uses' whole."""
    groups = [("fossil", ["C0000X0350-0370", "G3000", "O4000XBIO"]), ("nuclear", ["N900H"]), ("renewable", ["RA000"]), ("other", ["X9900"])]
    # its total over 2015-2023 as well (q2's run holds NRGSUP's total over 2015-2024): the highest at 2017, lower since
    req = with_years(request(groups, {"DE": [0.77, 0.0, 0.2, 0.03]}, {"DE": 2500000}), {"DE": 2500000},
                     lambda i, y: [1.12, 1.13, 1.15, 1.13, 1.08, 1.0, 1.04, 1.01, 0.97][y - 2015])
    uses = [("ind", ["FC_IND_E"]), ("tra", ["FC_TRA_E"]), ("hh", ["FC_OTH_HH_E"]), ("srv", ["FC_OTH_CP_E"]), ("agr", ["FC_OTH_AF_E"]),
            ("fish", ["FC_OTH_FISH_E"]), ("nsp", ["FC_OTH_NSP_E"])]
    ut, us = 2000000, list(us)
    fx = {"freq": "A", "siec": "TOTAL", "unit": "GWH"}
    req["rows"].append(row("nrg_bal_c", {**fx, "geo": "DE", "nrg_bal": "FC_E"}, "DE", 2024, ut))
    for (p, ins), s in zip(uses, us):
        req["rows"].append(row("nrg_bal_c", {**fx, "geo": "DE", "nrg_bal": ins[0]}, "DE", 2024, ut * s))
    req["to"] = {"table": "nrg_bal_c", "dim": "nrg_bal", "total": "FC_E", "kind": "nrg_bal_group", "groups": [[p, ins] for p, ins in uses], "filter": fx}
    return req, {**PLACES, **PART_NAMES, **USE_NAMES}


def q2_flow():
    """q2's uses as layer 1 gives them (next_run story_uses_input): each use a group of its own code under the target dimension's kind, no
    total code (the uses' sum is the whole), the source side held to its leaves by a list filter; a row of the source's total code is
    in the file and must not be read."""
    req, names = q2()
    req["rows"] = [r for r in req["rows"] if r["table"] != "nrg_bal_c"]
    uses = ["FC_IND_E", "FC_TRA_E", "FC_OTH_HH_E", "FC_OTH_CP_E", "FC_OTH_AF_E", "FC_OTH_FISH_E", "FC_OTH_NSP_E"]
    us, leaves = [0.36, 0.26, 0.22, 0.1, 0.03, 0.01, 0.02], ["E7000", "H8000"]
    for u, x in zip(uses, us):
        for leaf, part in zip(leaves, (0.7, 0.3)):
            req["rows"].append(row("nrg_bal_c", {"freq": "A", "unit": "GWH", "siec": leaf, "geo": "DE", "nrg_bal": u}, "DE", 2024, 2000000 * x * part))
        req["rows"].append(row("nrg_bal_c", {"freq": "A", "unit": "GWH", "siec": "TOTAL", "geo": "DE", "nrg_bal": u}, "DE", 2024, 9e6))
    req["to"] = {"table": "nrg_bal_c", "dim": "nrg_bal", "total": None, "kind": "nrg_bal", "groups": [[u, [u]] for u in uses],
                 "filter": {"siec": leaves}}
    by_code = dict(zip(uses, USE_NAMES.values()))
    return req, {**{k: v for k, v in names.items() if k not in USE_NAMES}, **by_code}


def five():
    groups = [("coal", ["C0100"]), ("gas", ["G3000"]), ("nuclear", ["N900H"]), ("wind", ["RA300"]), ("solar", ["RA400"])]
    codes = list(PLACES)[:10]
    totals = {c: 200000 - 15000 * i for i, c in enumerate(codes)}
    shares = {c: norm([0.3 - 0.02 * i, 0.25, 0.2 + 0.01 * (i % 4), 0.15 + 0.02 * i, 0.1]) for i, c in enumerate(codes)}
    return request(groups, shares, totals), {**PLACES, **PART_NAMES}


def q3_members():
    """A q3 run's real rows of 2024 (scripts/fixtures/data_prepare/nrg_bal_peh_GEP_2024_members.tsv, cut from its stored leaf request)
    and the parts as the registry groups them (next_params group_inputs, as that request's facts filter them): no place has a row of
    E7000, so a place whose other is 0 on every row it has holds a code of no row; nuclear is 0 in twelve places and above 0 in the rest."""
    groups = [("fossil", ["C0000X0350-0370", "C0350-0370", "P1000", "S2000", "G3000", "O4000XBIO"]), ("nuclear", ["N900H"]),
              ("renewable", ["RA000"]), ("other", ["RA130", "W6100_6220", "E7000", "H8000", "X9900", "BA100"])]
    path = os.path.join(HERE, "fixtures", "data_prepare", "nrg_bal_peh_GEP_2024_members.tsv")
    with open(path, encoding="utf-8") as fh:
        cut = [l.rstrip("\n").split("\t") for l in fh if not l.startswith("#")][1:]
    rows = [row(TABLE, {**FIXED, "geo": g, "siec": c}, g, 2024, float(v)) for g, c, v in cut]
    members = sorted({g for g, c, _ in cut if c == "TOTAL"})
    return {"rows": rows, "main": {"table": TABLE, "by": "geo", "filter": {**FIXED, "siec": "TOTAL"}, "members": members},
            "parts": {"dim": "siec", "total": "TOTAL", "kind": PART_KIND, "groups": [[p, list(ins)] for p, ins in groups]},
            "fmts": FMTS, "fmt_defs": FMT_DEFS, "words": {"measure": "发电结构", "unit": "吉瓦时"}}


def q2_real():
    """A q2 run's real rows of 2024 (scripts/fixtures/data_prepare/nrg_bal_c_DE_2024_flow.tsv, cut from its stored leaf request): Germany's
    gross available energy (NRGSUP) by fuel and its final uses by sector, with the sources and the uses grouped as that request's facts
    filter them (the sources' groups of the fuel codes, each use its own code with no total code, held to the sources' leaves); nuclear
    is 0, and no use has a row of every fuel code (none has N900H, FC_TRA_E has no H8000)."""
    srcs = [("fossil", ["C0000X0350-0370", "C0350-0370", "P1000", "S2000", "G3000", "O4000XBIO"]), ("nuclear", ["N900H"]), ("renewable", ["RA000"]),
            ("other", ["W6100_6220", "E7000", "H8000"])]
    uses = ["FC_IND_E", "FC_TRA_E", "FC_OTH_CP_E", "FC_OTH_HH_E", "FC_OTH_AF_E", "FC_OTH_FISH_E", "FC_OTH_NSP_E"]
    leaves = ["C0000X0350-0370", "C0350-0370", "P1000", "S2000", "G3000", "O4000XBIO", "RA000", "W6100_6220", "N900H", "E7000", "H8000"]
    path = os.path.join(HERE, "fixtures", "data_prepare", "nrg_bal_c_DE_2024_flow.tsv")
    with open(path, encoding="utf-8") as fh:
        cut = [l.rstrip("\n").split("\t") for l in fh if not l.startswith("#")][1:]
    # each row under its series key as the run fetched it (the table's own dimension order: freq, nrg_bal, siec, unit, geo)
    rows = [{**row("nrg_bal_c", {"freq": "A", "geo": "DE", "nrg_bal": b, "siec": c, "unit": "KTOE"}, "DE", 2024, float(v)),
             "src": f"series:nrg_bal_c/A.{b}.{c}.KTOE.DE:2024:OBS_VALUE"} for b, c, v in cut]
    fixed = {"freq": "A", "nrg_bal": "NRGSUP", "unit": "KTOE"}
    req = {"rows": rows, "main": {"table": "nrg_bal_c", "by": "geo", "filter": {**fixed, "siec": "TOTAL"}, "members": ["DE"]},
           "parts": {"dim": "siec", "total": "TOTAL", "kind": PART_KIND, "groups": [[p, list(ins)] for p, ins in srcs]},
           "to": {"table": "nrg_bal_c", "dim": "nrg_bal", "total": None, "kind": "nrg_bal", "groups": [[u, [u]] for u in uses], "filter": {"siec": leaves}},
           "fmts": {**FMTS, "value": "ktoe"}, "fmt_defs": FMT_DEFS, "words": {"measure": "能源来源与去向", "unit": "千吨油当量"}}
    names = {"DE": "德国", **{k: PART_NAMES[k] for k, _ in srcs}, "FC_IND_E": "工业", "FC_OTH_AF_E": "农林业", "FC_OTH_CP_E": "商业公服",
             "FC_OTH_FISH_E": "渔业", "FC_OTH_HH_E": "家庭", "FC_OTH_NSP_E": "其他未列明", "FC_TRA_E": "交通运输"}
    return req, names


CODE_NAMES = os.path.join(ROOT, "runtime", "pi", "assets", "code-names-zh.json")
# the real q3 run's groups (its next_composition_fetch event, 11-27 stand-in): E7000 left out of other at GEP (estat-parts.tsv excluded_from)
Q3_RUN_GROUPS = [("fossil", ["C0000X0350-0370", "C0350-0370", "P1000", "S2000", "G3000", "O4000XBIO"]), ("renewable", ["RA000"]),
                 ("other", ["RA130", "W6100_6220", "H8000", "X9900", "BA100"]), ("nuclear", ["N900H"])]


def reviewed(dim, extra=None):
    """The reviewed short names of a dimension's codes (code-names-zh.json, zh_source reviewed), with `extra` added for a test only."""
    with open(CODE_NAMES, encoding="utf-8") as fh:
        codes = json.load(fh)["codes"]
    return {**{c["code"]: c["zh"] for c in codes if c["dim"] == dim and c.get("zh_source") == "reviewed"}, **(extra or {})}


def named_as_layer1(req, names, extra=None):
    """(req, names) with the parts' input codes named as layer 1 names them (next_run story_parts_input): a group whose every input code
    the name table names gets its codes' names (name rows under the parts' dimension), any other is listed in parts.unnamed with the
    codes it names none; and each code the main holds its dimension at (but the parts' and the places') that the name table names, under
    its own dimension (parts.held_named, its name row; next_run story_held_names)."""
    table = reviewed(req["parts"]["dim"], extra)
    unnamed, got = {}, {}
    for g, ins in req["parts"]["groups"]:
        missing = [c for c in ins if c not in table]
        if missing: unnamed[g] = missing
        else: got.update({c: table[c] for c in ins})
    held = {}
    for d, c in req["main"]["filter"].items():
        zh = reviewed(d, extra).get(c) if d not in (req["parts"]["dim"], req["main"]["by"]) and isinstance(c, str) else None
        if zh: held[d] = c; got[c] = zh
    return {**req, "parts": {**req["parts"], "unnamed": unnamed, "held_named": held}}, {**names, **got}


def q3_run(extra=None):
    """q3's real rows (q3_members) with the real run's groups, named as layer 1 names them."""
    req = q3_members()
    req["parts"]["groups"] = [[g, list(ins)] for g, ins in Q3_RUN_GROUPS]
    names = {**PLACES, **PART_NAMES, **{c: c for c in req["main"]["members"] if c not in PLACES}}
    return named_as_layer1(req, names, extra)


def skewed():
    """Three members far larger than the five others (test-only values): the three hold more than the rest together."""
    groups = [("coal", ["C0100", "C0200"]), ("gas", ["G3000"]), ("oil", ["O4000"])]
    codes = list(PLACES)[:8]
    totals = dict(zip(codes, [500000, 300000, 200000, 60000, 50000, 40000, 30000, 20000]))
    shares = {c: norm([0.2 + 0.05 * i, 0.5 - 0.03 * i, 0.3]) for i, c in enumerate(codes)}
    return request(groups, shares, totals), {**PLACES, **PART_NAMES}


PARTS_TSV = os.path.join(ROOT, "runtime", "pi", "assets", "estat-parts.tsv")


def uses_named(req, names, extra=None):
    """(req, names) with the whole the uses split named as layer 1 names it (next_run story_uses_whole): where the uses' input codes
    hold every registered leaf under the total of the uses' dimension (estat-parts.tsv, next_tree total_code: nrg_bal's FC_E), that
    total's code under to.held_named and its name row, when the name table names it; else no held code."""
    to = req["to"]
    with open(PARTS_TSV, encoding="utf-8") as fh:
        head, *body = [l.rstrip("\n").split("\t") for l in fh]
    reg = [dict(zip(head, r)) for r in body if to["table"] in r[0].split() and r[1] == to["dim"]]
    total = next((r["code"] for r in reg if r["level"] == "total"), None)
    parent = {r["code"]: r["parent"] for r in reg}
    def under(c):
        for _ in reg:
            c = parent.get(c)
            if c == total: return True
        return False
    leaves = {r["code"] for r in reg if r["level"] == "leaf" and under(r["code"])}
    held = {c for _, ins in to["groups"] for c in ins}
    zh = reviewed(to["dim"], extra).get(total) if total and leaves and leaves <= held else None
    if not zh: return {**req, "to": {**to, "held_named": {}}}, names
    return {**req, "to": {**to, "held_named": {to["dim"]: total}}}, {**names, total: zh}


def q2_real_named():
    return uses_named(*named_as_layer1(*q2_real()))


def q2_named():
    return named_as_layer1(*q2())


def q3_named():
    return named_as_layer1(*q3())


SHAPE_OF = {"q3": q3, "three": three, "five": five, "six": six, "q2": q2, "q2_flow": q2_flow, "six_years": six_years, "three_years": three_years}
REAL_OF = {"skewed": skewed, "q2_real": q2_real, "q2_real_named": q2_real_named, "q3_run": q3_run, "q2_named": q2_named, "q3_named": q3_named}   # cut from a run's stored request: its measure is the main table's own (no "electricity mix" head)


def compute(facts, rows):
    """The page's facts as next_facts computes them for the ops it declares: value (the selected rows summed; a list filter is any of its
    codes), share and times (a over b), n (the codes of `by` the rows hold)."""
    out = {}

    def sel(q):
        return [r for r in rows if "table" in r and r["table"] == q["table"] and str(r["time"]) == q["time"]
                and all((r["dims"].get(k) in v) if isinstance(v, list) else r["dims"].get(k) == v for k, v in q["filter"].items())]

    def get(k):
        if k in out: return out[k]
        q = facts[k]; op = q.get("op", "value")
        if op == "value":
            at = sel(q); assert at, k; v = sum(float(r["value"]) for r in at)
        elif op in ("share", "times"):
            v = get(q["a"])[0] / get(q["b"])[0]
        elif op in ("peak", "low"):   # each period's rows summed from `from` to `to`; the first that holds the most (least) wins a tie
            per = {}
            for r in rows:
                if "table" in r and r["table"] == q["table"] and q["from"] <= str(r["time"]) <= q["to"] and all(
                        (r["dims"].get(k) in v_) if isinstance(v_, list) else r["dims"].get(k) == v_ for k, v_ in q["filter"].items()):
                    per[str(r["time"])] = per.get(str(r["time"]), 0.0) + float(r["value"])
            t = (max if op == "peak" else min)(sorted(per), key=lambda y: per[y])
            out[k] = (per[t], {**q, "time": t})
            return out[k]
        elif op == "minus":
            v = get(q["a"])[0] - get(q["b"])[0]
        elif op == "plus":
            v = get(q["a"])[0] + get(q["b"])[0]
        elif op == "n":
            v = float(len({r["dims"][q["by"]] for r in sel(q)}))
        elif op == "mean":   # the selected rows' simple mean (next_facts mean over a list of codes: one row a member)
            at = sel(q); assert at, k; v = sum(float(r["value"]) for r in at) / len(at)
        elif op == "position":   # 1 and the codes of `by` whose selected rows sum above the code's own (next_facts position)
            at = {}
            for r in sel(q): at[r["dims"][q["by"]]] = at.get(r["dims"][q["by"]], 0.0) + float(r["value"])
            v = float(1 + sum(1 for x in at.values() if x > at[q["code"]]))
        else:
            raise AssertionError(f"{k}: op {op}")
        out[k] = (v, q)
        return out[k]
    for k in facts: get(k)
    return out


def lines_held(leaves, facts):
    """Layer 1's hold on the leaves' conditioned lines (next_visual lines_held), for the leaf child run here: each line of a leaf's
    lines_when whose conditions (sign, prints_above over the computed facts, a format printing as FMT_DEFS says, pct as a whole percent) do not hold is
    taken out and kept as a dropped ledger entry; lines_when is taken out of the leaf's data. Returns the held entries."""
    held = []
    for layer, data in leaves.items():
        when = data.pop("lines_when", None)
        if when is None: continue
        assert len(when) == len(data.get("lines") or []), layer
        kept = []
        for i, (line, conds) in enumerate(zip(data["lines"], when)):
            ok = True
            for c in conds or []:
                v = facts[c["fact"]][0]
                if c["if"] == "sign": ok &= {"pos": v > 0, "neg": v < 0, "zero": v == 0}[c["is"]]
                elif c["if"] == "prints_above":
                    d = {**FMT_DEFS, "pct": {"scale": 100, "dec": 0}}[c["fmt"]]; ok &= float(f"{v * d['scale']:.{d['dec']}f}") > c["than"]
                else: raise AssertionError(c)
            if ok: kept.append(line)
            else: held.append((f"dropped:{layer}:line_{i}", f"its conditions do not hold: {json.dumps(conds)}"))
        data["lines"] = kept
    return held


def text_of(v, fmt):
    if fmt == "pct": return f"{v * 100:.0f}%", f"{v * 100:.0f}"
    if fmt == "n": return f"{v:.0f}", f"{v:.0f}"
    d = FMT_DEFS[fmt]
    n = f"{v * d['scale']:,.{d['dec']}f}"
    return n + d["suffix"], n


def ledger(req, composed, names):
    rows = list(req["rows"])
    facts = compute(composed["facts"], rows)
    rows += width_rows(composed["facts"], {k: {"v": v, "fmt": q["fmt"]} for k, (v, q) in facts.items()}, lambda fmt: FMT_DEFS[fmt])
    for k, (v, q) in facts.items():
        full, bare = text_of(v, q["fmt"])
        rows += [{"src": f"fact:{k}", "text": full}, {"src": f"fact:{k}.n", "text": bare}]
        if q.get("op", "value") in ("value", "peak", "low"): rows.append({"src": f"fact:{k}.t.y", "text": q["time"]})
        if composed["facts"][k].get("axis"):   # an axis fact's ticks (next_facts ticks)
            d = FMT_DEFS[q["fmt"]]
            rows += [{"src": f"fact:{k}.tick{i}", "text": t} for i, t in enumerate(tick_texts(v, d), 1)]
    for t in sorted({(r["table"], str(r["time"])) for r in req["rows"]}):   # the periods the request's tables cover
        rows.append({"src": f"period:{t[0]}:{t[1]}", "text": t[1]})
    kinds = member_kinds(req)
    for c, n in names.items():
        rows.append({"src": K.name_row(c, kinds.get(c, "place")), "text": n})
    return rows, facts


def member_kinds(req):
    """Each code's name kind: a part's and a use's their own kind, a part's input code the parts' dimension (layer 1 names them under it,
    next_run story_parts_input), the rest places."""
    kinds = {c: req["parts"]["dim"] for _, ins in req["parts"]["groups"] for c in ins}
    kinds.update({c: d for d, c in (req["parts"].get("held_named") or {}).items()})
    if req.get("to"): kinds.update({c: d for d, c in (req["to"].get("held_named") or {}).items()})
    kinds.update({p: req["parts"]["kind"] for p, _ in req["parts"]["groups"]})
    if req.get("to"): kinds.update({p: req["to"]["kind"] for p, _ in req["to"]["groups"]})
    return kinds


def knob_names(req, names):
    """The names as layer 1 hands them (next_run story_names): the places as labels, every other code (a part, a use) only as its name
    row in knobs.named, never a label."""
    kinds = member_kinds(req)
    return {"labels": {c: n for c, n in names.items() if c not in kinds},
            "named": {K.name_row(c, kinds[c]): n for c, n in names.items() if c in kinds}}


def hero(composed, family="electricity_mix"):
    """The opening picture and its band, as the etching child draws them from the lead section's subject (None when it gives none)."""
    pic = (composed["sections"][0].get("picture") or {}).get("subject")
    if not pic: return None
    ask = {"width": 1140, "family": family, "lead": composed["sections"][0]["id"], "subject": pic}
    out = subprocess.run([sys.executable, "-I", "-B", HERO], input=json.dumps(ask) + "\n", capture_output=True, text=True, timeout=120, check=True).stdout
    return json.loads(out)


def story_line(req, composed, names, kicker="发电结构"):
    """The composition_story request's line maker over the composed page, with the ledger's facts and the lines the page holds back."""
    rows, facts = ledger(req, composed, names)
    held = lines_held(composed["leaves"], facts)
    rows += [{"src": k, "text": v} for k, v in held]
    spec = {"title": composed["title"], "kicker": kicker, "dek": composed["dek"], "end": composed.get("end"), "source": "欧盟统计局", "refs": [],
            "facts": composed["facts"], "sections": composed["sections"], "tables": {t: {"id": t} for t in sorted({r["table"] for r in req["rows"]})},
            "fmts": {**FMT_DEFS, "n": {"scale": 1, "dec": 0, "suffix": ""}, "time": {}},
            "hero": {"data": {}, "leaves": composed["leaves"], "style": dict(composed["style"])}}
    line = lambda **kv: json.dumps({"node": "composition_story", "panel": {"w": 1140, "h": 0, "frame": None}, "rows": rows,
                                    "knobs": {"spec": spec, **knob_names(req, names), "shapes": SHAPES, "members": req["main"]["members"]}, **kv}, ensure_ascii=False)
    return line, facts, held


def compose_all(req, picks, **kw):
    """The composed page with every section the shape offers: findings.on_topic (12-04) leaves a total over the years off a composition page and says
    one largest part or use once, but these tests judge the sections' own machinery (their facts, notes, headlines, layout); the rule is tested on the
    composed and the drawn page in scripts/test_ontopic.py."""
    keep = FN.on_topic
    FN.on_topic = lambda shape, ids, lead, said=None: (list(ids), [])
    try: return FN.compose({**req, "picks": picks}, **kw)
    finally: FN.on_topic = keep


def page(test, shape, kicker="发电结构", make=None, on_topic=False):
    req, names = (make or {**SHAPE_OF, **REAL_OF}[shape])()
    ids = [c["id"] for c in FN.candidates(req)[1]][:4]   # layer 1 hands the model's first four (next_run STORY_TOLD); the page tells every section
    composed = FN.compose({**req, "picks": ids}) if on_topic else compose_all(req, ids)
    line, facts, test.held = story_line(req, composed, names, kicker)
    layers = [s["layer"] for s in composed["sections"]]
    lines = [line(phase="size")] + [line(layer=n) for n in layers]
    go = lambda ls: [json.loads(x) for x in subprocess.run([sys.executable, "-I", "-B", run.__file__], input="\n".join(ls) + "\n",
                                                           capture_output=True, text=True, timeout=120, check=True).stdout.splitlines()]
    got = go(lines)
    test.assertFalse([g for g in got if "refused" in g or "error" in g], (shape, got))
    test.dropped = {n: sorted((d["id"], d["why"]) for d in g.get("dropped") or []) for n, g in zip(layers, got[1:])}   # what each layer left out
    # layer 1 takes a text of a layer's svg only with a src (next_leaf faults): words alone go over the picture as the layer's words
    test.assertFalse([t["text"] for g in got[1:] for t in g.get("texts") or [] if not t.get("src")], shape)
    bodies = {n: g.get("svg") or g.get("html") for n, g in zip(layers, got[1:])}
    ask = {"phase": "page", "layers": dict(bodies), "sizes": {}, "anchors": {}, "drawn_as": {}}
    h = hero(composed)
    if h and "svg" in h:
        ask["layers"]["illus_hero"] = h["svg"]; ask["sizes"]["illus_hero"] = [h["w"], h["h"]]; ask["drawn_as"]["illus_hero"] = h["scene"]
        for i, b in enumerate(h.get("bands") or [], 1):
            ask["layers"][f"illus_band_{i}"] = b["svg"]; ask["sizes"][f"illus_band_{i}"] = [b["w"], b["h"]]; ask["anchors"][f"illus_band_{i}"] = b["anchor"]
            ask["drawn_as"][f"illus_band_{i}"] = b["scene"]      # layer 1 passes each piece's scene name on (next_leaf drawn_as)
    last = go(lines + [json.dumps(ask, ensure_ascii=False)])[-1]
    test.assertFalse(last.get("refused"), (shape, last))
    out = os.environ.get("PARTS_DIR")
    if out:
        os.makedirs(out, exist_ok=True)
        with open(os.path.join(out, f"{shape}.html"), "w", encoding="utf-8") as fh: fh.write(last["html"])
    return req, composed, facts, bodies, last["html"], h



def headline(html):
    """The page's finding as a sentence: the h1, or (a question or a label h1, 12-03) the lead's first sentence."""
    h1 = re.sub(r"<[^>]+>", "", re.search(r"<h1>(.*?)</h1>", html, re.S)[1])
    if re.search(r"\d", h1): return h1
    return re.sub(r"<[^>]+>", "", re.search(r'<p class="dek">(.*?)</p>', html, re.S)[1]).split("。")[0]

class PartsStory(unittest.TestCase):
    def test_the_page_prints_no_line_about_red_and_red_marks_only_what_the_title_names(self):
        # (12-02) the "red is what the page headline names" line is an editor's note and is no longer printed; the rule it stated is
        # judged from the rendered marks instead, as strictly: every red mark (fill var(--accent) with a data-code) of a chart is a
        # member or part the page title names (its first name, one focal point), in every picture
        for shape in ("q2_real", "q3_run"):
            with self.subTest(shape=shape):
                req, composed, facts, bodies, html, h = page(self, shape)
                self.assertNotIn('data-word="story.legend.accent"', html, shape)
                self.assertNotIn("红色只标", html, shape)
                named = set(re.findall(r"\{name\.([A-Za-z0-9_]+)\}", json.dumps(composed["title"] if "{name." in json.dumps(composed["title"]) else composed["dek"], ensure_ascii=False)))
                named |= {c for t in [composed["title"]] if isinstance(t, list) for k, c in (x[:2] for x in t if isinstance(x, (list, tuple)) and len(x) > 1) if k == "n"}
                red = set()
                for tag in re.findall(r'<(?:rect|path|circle)\b[^>]*>', html):
                    c, f = re.search(r'data-code="([^"]+)"', tag), re.search(r'fill="([^"]+)"', tag)
                    if c and f and f[1] == "var(--accent)" and 'data-part="legend' not in tag: red.add(c[1])
                self.assertTrue(red <= named, (shape, red, named))

    def test_each_chart_reads_its_reading_line_over_its_marks_and_the_page_prints_it_once(self):
        # the section's words (how to read the picture) stand in the chart's legend, under its name and over its marks (data "how",
        # wbkit.reading_line), as on the column page: a reader met them only after the chart, 31-110 px under it (11-30); the page
        # then prints no second copy under the picture. Two shapes: q2's real rows (the set-piece sankey, the level bar, the kinds'
        # bars) and q3's run rows (the places' bars, the level bar, the trend's cells, the movers, the kinds' bars)
        for shape in ("q2_real", "q3_run"):
            with self.subTest(shape=shape):
                req, composed, facts, bodies, html, h = page(self, shape)
                told = [s["layer"] for s in composed["sections"] if s["layer"] in PS.HOW_LEAVES]
                self.assertGreaterEqual(len(told), 3, shape)
                for layer in told:
                    self.assertTrue(composed["leaves"][layer].get("how"), (shape, layer))
                    body = bodies[layer]
                    self.assertIn('data-part="how_to_read"', body, (shape, layer))
                    # where the line prints in the svg (a line of words alone goes over the picture, wbkit OVERLAY), its baselines lie over
                    # every bar the chart draws (the legend's swatches aside)
                    i = body.index('data-part="how_to_read"'); j = body.find("</g>", i)
                    ys = [float(y) for y in re.findall(r'<text[^>]* y="([\d.]+)"', body[i:j])]
                    marks = [float(m) for m in re.findall(r'<rect(?![^>]*data-part="legend")[^>]* y="([\d.]+)"[^>]* height="(?:[3-9]|\d\d)', body[j:])]
                    if ys and marks: self.assertLess(max(ys), min(marks), (shape, layer))
                # one reading line a section: a section whose chart reads it prints none under its picture (story.py, the leaf's "how")
                self.assertLessEqual(html.count('<p class="how"'), len(composed["sections"]) - len(told), shape)

    def test_four_shapes_make_a_page_with_the_opening_and_the_band(self):
        for shape in SHAPE_OF:
            with self.subTest(shape=shape):
                req, composed, facts, bodies, html, h = page(self, shape)
                self.assertIsNotNone(h, shape)
                scene = h.get("scene", "")      # (12-03) the lead finding's opening is now the lead scene (findings.scene_pick): its name is the template's (identity_row, event_up_down/plant, ...); an etching keeps its energy.<form>
                bands = len(re.findall(r'data-layer="illus_band_1"|class="band"', html))
                sub = next(x["picture"]["subject"] for x in composed["sections"] if x.get("picture"))
                if sub.get("template") == FN.SCENE["quantity_template"]:      # (12-04) a quantity headline opens on its lead chart: no picture, the first section's chart first
                    self.assertEqual((h.get("code"), "svg" in h, bands), ("not_drawn", False, 0), shape)
                    self.assertNotIn('class="opening"', html, shape)
                    self.assertEqual(re.findall(r'<section class="sec" data-id="(\w+)"[^>]*data-opening="chart"', html), [composed["sections"][0]["id"]], shape)
                else:
                    self.assertTrue(scene.split(".")[0] == "energy" or scene.split("/")[0] in ("event_up_down", "island_plant", "refinery", "aerial_intake", "cooling_towers", "identity_row"), (shape, h))
                    self.assertIn('class="opening"', html)
                if not sub.get("template") == FN.SCENE["quantity_template"] and scene.split(".")[0] == "energy": self.assertGreaterEqual(bands, 1, shape)      # an etching's opening draws its band
                else: self.assertEqual((sub.get("look"), "band_after" in sub, bands, (h or {}).get("bands") or []), ("scene", False, 0, []), shape)      # (12-03) the lead scene draws no band and the page asks none
                self.assertEqual(composed["style"]["story_layout"]["layout"], "column")
                # every head names the measure as the kicker prints it (the slot filled), none a table family's name: the level's head
                # (the page's first section with one member, the second after the places with two members or more)
                self.assertNotIn("<measure|", html)
                self.assertIn("发电结构", re.search(r'data-id="level".*?<h2[^>]*>(.*?)</h2>', html, re.S)[1])
                ids = [s["id"] for s in composed["sections"]]   # the headline's proof right under it: the places with two members or more
                self.assertEqual(ids[:2], ["places", "level"] if len(req["main"]["members"]) > 1 else ["level"] + ids[1:2], shape)
                h1 = headline(html)
                if len(req["main"]["members"]) > 1:   # the headline says its set by the count of members drawn, then the one conclusion
                    # (12-01) the headline is the page's finding (findings.rank_findings): the largest category pooled where it stands over
                    # its line, else the old conclusion (the member with the highest share of the title's part)
                    took = composed["arc"]["findings"]["took"]
                    self.assertIn(took, ("ends", "largest"), shape)
                    self.assertRegex(h1, r"^(\d+) 个成员中，\S+的\S+占比最高，达 \d+%$" if took == "ends" else r"^(\d+) 个成员合计，\S+占 \d+%，居首$", shape)
                    self.assertEqual(int(re.match(r"\d+", h1)[0]), round(facts["parts_n"][0]), shape)
                    accent = re.findall(r'<b class="n">(.*?)</b>', re.search(r"<h1>(.*?)</h1>", html, re.S)[1] + re.search(r'<p class="dek">(.*?)</p>', html, re.S)[1])   # (12-03) the h1's, or the lead's with a question h1
                    self.assertEqual(len(accent), 1); self.assertIn("fact:sh_" if took == "ends" else "fact:psh_", accent[0])   # the one accent: the share, not the count
                for s in composed["sections"]:   # a headline with a ledger number; a chart note (the so-what, its first line, opening on line.note)
                    # that states a consequence (A1 11-28: two shares added, or the highest's share among the members beside the pooled one) or,
                    # with too few parts or members for one, a times fact above 1; none of its numbers in its headline
                    self.assertRegex(s["title"], r"\{(?!name\.)[a-z_0-9]+\}", (shape, s["id"]))
                    note = (composed["leaves"][s["layer"]].get("lines") or [[]])[0]
                    if s["layer"] in PS.NO_LINES:   # a leaf with no lines of its own (the rank bars): its section's line under the headline
                        note = [{"src": f"fact:{k}"} for k in re.findall(r"\{(?!name\.)([a-z_0-9]+)\}", s.get("so") or "")]
                    else: self.assertTrue(K.is_note(note), (shape, s["id"], note))
                    op = lambda x: composed["facts"].get(x["src"][len("fact:"):], {}).get("op") if "src" in x else None
                    ks = [x["src"][len("fact:"):] for x in note if op(x) in ("times", "plus", "share")]
                    # (11-29) or a turn: the whole's last year moved back from its extreme year, a minus fact under a contrast word
                    turn = "却" in "".join(x.get("w", "") for x in note) and any(op(x) == "minus" for x in note)
                    self.assertTrue(ks or turn, (shape, s["id"], note))
                    for k in (k for k in ks if composed["facts"][k].get("op") == "times"):
                        self.assertGreater(round(facts[k][0], 1), 1.0, (shape, k))
                        self.assertNotIn("{%s}" % k, s["title"])
                if not (RULES and os.environ.get("PARTS_DIR")): continue
                rules = subprocess.run([sys.executable, "-I", RULES, os.path.join(os.environ["PARTS_DIR"], f"{shape}.html")], capture_output=True, text=True)
                if rules.returncode == 0 and rules.stdout.strip():   # the four editorial rules, where the rule script is at hand (offline)
                    got = json.loads(rules.stdout)
                    self.assertEqual(got["pass"], "4/4", (shape, {k: got[k].get("result") for k in ("headline", "legend", "accent", "annotation")}))

    def test_the_band_stands_over_a_section_it_draws_the_motif_of_once_a_page(self):
        """11-29 (the pictures carry content): the band belongs to the section after it (data-for) and draws that section's motif. Where its
        title names no part with a piece, the categories its own chart draws give it (band_data, the chart's order, largest first): the
        composition's level draws the parts, so its band is the largest part's piece the opening does not draw already (the mix's turbines
        drawn: fossil's, coal's or gas's chimneys); the one-place page's uses (the 100% bar of the uses) give the households' houses. One line
        under it says what it shows and that category's name in brackets ("Illustration: chimney (coal)"), no number; no motif twice on the page (the
        opening's included); the page no taller than before. (A band of the topic's next shape, with no line: scripts/test_story_findings.py
        ColumnBand, scripts/test_illus_hero.py.)"""
        for shape, sid, unit, mark, name in (("three", "level", "stack", None, "coal"), ("six", "level", "stack", None, "gas"),
                                             ("q3", "level", "stack", None, "fossil"), ("q2", "flow", "house", None, "hh")):
            with self.subTest(shape=shape):
                req, composed, facts, bodies, html, h = page(self, shape)
                if (h or {}).get("scene", "").split(".")[0] != "energy":      # (12-03) the opening is a lead scene (findings.scene_pick replaces the etching): it draws no band, no band line and no band section anchor
                    sub = next(x["picture"]["subject"] for x in composed["sections"] if x.get("picture"))
                    self.assertEqual((sub.get("look"), "band_after" in sub, (h or {}).get("bands") or []), ("scene", False, []), shape)
                    self.assertNotIn('class="band"', html); self.assertNotIn('class="band-cap"', html)
                    etch = compose_all(req, [c["id"] for c in FN.candidates(req)[1]][:4], scene=False)      # the same page with the etching: it keeps its band
                    esub = next(x["picture"]["subject"] for x in etch["sections"] if x.get("picture"))
                    self.assertEqual((esub.get("look"), "band_after" in esub), ("etch", True), shape)
                    continue
                ids = [s["id"] for s in composed["sections"]]
                band = re.search(r'<div class="band" data-band="illus_band_1" data-drawn="([^"]+)" data-for="(\w+)"( data-omitted="band_motif:(\w+)")? aria-hidden="true"', html)
                self.assertTrue(band, shape)
                self.assertEqual((band[1].split(".")[1], band[2], band[4]), (unit, sid, mark))
                self.assertEqual(h["bands"][0]["anchor"], {"after": ids.index(sid) - 1})        # it stands right over its section
                order = [m[1] or "band" for m in re.finditer(r'<section class="sec" data-id="(\w+)"|<div class="band"', html)]
                self.assertEqual(order[order.index("band") + 1], sid)
                motifs = [re.search(r'<div class="opening"[^>]*data-drawn="([^"]+)"', html)[1].split(".")[1]] + [m.split(".")[1] for m in re.findall(r'<div class="band"[^>]*data-drawn="([^"]+)"', html)]
                self.assertEqual(len(motifs), len(set(motifs)), motifs)
                foot = sum(map(float, re.search(r'<div class="band" data-band="illus_band_1"[^>]*?top:([\d.]+)px;width:[\d.]+px;height:([\d.]+)px', html).groups()))
                cap = re.search(r'<p class="band-cap" data-for="(\w+)" data-band-cap="illus_band_1"[^>]*?top:([\d.]+)px[^>]*>(.*?)</p>', html)
                if mark: self.assertIsNone(cap, shape); self.assertNotIn('class="band-cap"', html)
                else:
                    self.assertTrue(cap); self.assertEqual(cap[1], sid)
                    self.assertRegex(cap[3], r'<span data-src="name:[^"]*:' + name + r'">')
                    self.assertEqual(re.sub(r"<[^>]+>", "", cap[3]), "插画：" + FN.WD.WORDS[f"story.band.motif.{unit}"] + "（" + {**PART_NAMES, **USE_NAMES}[name] + "）")   # Illustration: chimney (coal)
                    self.assertNotRegex(re.sub(r"<[^>]+>", "", cap[3]), r"\d")
                    self.assertAlmostEqual(float(cap[2]), foot + story.BAND_CAP_GAP, 1)      # the line stands inside the band's gap
                self.assertAlmostEqual(float(re.search(r'<section class="sec" data-id="' + sid + r'"[^>]*?top:([\d.]+)px', html)[1]) - foot, story.BAND_BELOW, 1)

    def test_the_pooled_share_is_the_sums_not_a_mean_of_shares(self):
        req, _ = q3()
        q = PS.Req(req, FN)
        composed = compose_all(req, ["level", "places"])
        facts = compute(composed["facts"], req["rows"])
        gaps = []
        for p in q.drawn:
            pooled = sum(q.val(c, p) for c in q.members) / sum(q.tot(c) for c in q.members)
            mean = sum(q.share(c, p) for c in q.members) / len(q.members)
            self.assertAlmostEqual(facts[f"psh_{p}"][0], pooled, places=9)
            gaps.append(abs(pooled - mean))
        self.assertGreater(max(gaps), 0.02)   # the fixture tells the two apart
        p = q.title_part
        self.assertEqual(composed["facts"][f"psh_{p}"], {"op": "share", "a": f"pool_{p}", "b": "pool_t", "fmt": "pct"})
        self.assertEqual(set(composed["facts"]["pool_t"]["filter"]["geo"]), set(q.members))
        self.assertNotIn("HR", q.members)   # its parts do not add up: left out and named under the bars
        self.assertEqual(q.dropped, ["HR"])

    def test_the_bars_run_by_the_title_part_and_it_is_the_one_accent(self):
        for mk in (q3, three, six):
            req, _ = mk()
            q = PS.Req(req, FN)
            composed = compose_all(req, ["level", "places"])
            d = composed["leaves"]["stacked100"]; p = q.title_part
            got = [b["code"] for b in d["bars"]]
            self.assertEqual(got, sorted(q.members, key=lambda c: (-q.share(c, p), c)), mk.__name__)
            self.assertEqual(d["parts"][0], p)
            self.assertEqual(composed["style"]["stacked100"]["highlight"], p)
            self.assertEqual(composed["style"]["part_whole"]["highlight"], p)   # the whole's accent is the same part
            # the title's part spreads most across the places
            spread = {x: max(q.share(c, x) for c in q.members) - min(q.share(c, x) for c in q.members) for x in q.parts.codes if x != PS.REST}
            self.assertEqual(p, max(spread, key=lambda x: (spread[x], q.pool[x], x)), mk.__name__)

    def test_a_part_zero_everywhere_is_not_drawn_and_one_place_tells_its_sources_and_uses(self):
        req, _ = q2()
        q = PS.Req(req, FN)
        self.assertNotIn("nuclear", q.drawn)
        ids = [c["id"] for c in FN.candidates(req)[1]]
        self.assertEqual(ids, ["level", "flow", "trend", "kinds"])   # the whole, its uses, the whole over the years, the uses ranked
        composed = compose_all(req, ids)
        self.assertEqual([s["layer"] for s in composed["sections"]], ["part_whole", "line", "stacked100", "rankbar"])
        self.assertEqual([b["code"] for b in composed["leaves"]["stacked100"]["bars"]], ["use"])   # the sources are the level's bar
        # without the uses table the one place has the whole, its trend and its parts ranked (three findings, the recipe's minimum)
        req.pop("to")
        self.assertEqual([c["id"] for c in FN.candidates(req)[1]], ["level", "trend", "kinds"])

    def test_each_layer_draws_one_dimension_s_parts_so_the_flow_drops_nothing(self):
        # a q2 run's real rows (Germany's sources by fuel and final uses by sector) and the two test-only one-place shapes: the level's
        # bar (part_whole) lists the sources' parts alone and the flow's (stacked100) the uses' alone, each its own legend, so no bar
        # lists a part of the other dimension as one it draws no segment of (the real run dropped 7 such, notes_dropped 7, as no row);
        # the flow's accent is the use its head names. The places' pages (one dimension) are composed as before (test_four_shapes).
        # q2's real rows draw the uses as the set-piece sankey instead (SetPiece): its sources the level's parts, its uses the flow's.
        req, composed, facts, bodies, html, h = page(self, "q2_real")
        self.assertEqual([s["layer"] for s in composed["sections"]][:2], ["part_whole", "sankey"])
        sk = composed["leaves"]["sankey"]
        self.assertTrue({r["source"] for r in sk["flows"]} <= set(dict(req["parts"]["groups"])), sk["flows"][:2])
        self.assertTrue({r["target"] for r in sk["flows"]} <= set(dict(req["to"]["groups"])), sk["flows"][:2])
        self.assertEqual({k: v for k, v in self.dropped.items() if v}, {})
        self.assertEqual((html.count('data-layer="sankey"'), html.count('data-layer="stacked100"')), (1, 0))
        for shape in ("q2", "q2_flow"):
            with self.subTest(shape=shape):
                req, composed, facts, bodies, html, h = page(self, shape)
                self.assertEqual([s["layer"] for s in composed["sections"] if s["layer"] in ("part_whole", "stacked100")], ["part_whole", "stacked100"])
                src, use = set(dict(req["parts"]["groups"])) | {PS.REST}, set(dict(req["to"]["groups"])) | {PS.REST}
                whole, flow = composed["leaves"]["part_whole"], composed["leaves"]["stacked100"]
                self.assertTrue(set(whole["parts"]) <= src and not set(whole["parts"]) & set(dict(req["to"]["groups"])), whole["parts"])
                self.assertTrue(set(flow["parts"]) <= use and not set(flow["parts"]) & set(dict(req["parts"]["groups"])), flow["parts"])
                self.assertEqual([b["code"] for b in flow["bars"]], ["use"])
                self.assertEqual(set(flow["bars"][0]["cells"]), set(flow["parts"]))   # every part listed is drawn: nothing to declare
                self.assertNotIn("empty", flow); self.assertNotIn("zero", flow)
                self.assertEqual(flow["part_kind"], req["to"]["kind"]); self.assertNotIn("part_kinds", flow)
                top = max((p for p in flow["parts"] if p != PS.REST), key=lambda p: facts[f"tsh_{p.lower()}"][0])
                self.assertEqual((composed["style"]["stacked100"]["highlight"], flow["parts"][0]), (top, top))
                self.assertIn("{name.%s}" % top, next(s for s in composed["sections"] if s["id"] == "flow")["title"])
                self.assertEqual({k: v for k, v in self.dropped.items() if v}, {})
                self.assertEqual(html.count('data-layer="stacked100"'), 1)
        req, _ = q2_real()   # the real rows' numbers: fossil 77% of the sources, households 30% of the final uses
        composed = compose_all(req, ["level", "flow"])
        facts = compute(composed["facts"], req["rows"])
        self.assertEqual((round(facts["sh_fossil_de"][0], 2), round(facts["tsh_fc_oth_hh_e"][0], 2)), (0.77, 0.3))

    def test_uses_with_no_total_code_sum_to_the_whole_from_their_leaf_rows(self):
        req, _ = q2_flow()
        composed = compose_all(req, [c["id"] for c in FN.candidates(req)[1]][:4])
        self.assertEqual([s["id"] for s in composed["sections"] if s["layer"] in ("part_whole", "stacked100")], ["level", "flow"])
        facts = compute(composed["facts"], req["rows"])
        own = sum(float(r["value"]) for r in req["rows"] if r["table"] == "nrg_bal_c" and r["dims"]["siec"] != "TOTAL")
        self.assertAlmostEqual(facts["to_t"][0], own, places=3)
        self.assertAlmostEqual(facts["tsh_fc_ind_e"][0], 0.36, places=6)
        use = composed["leaves"]["stacked100"]["bars"][0]
        self.assertIsInstance(use["total"], list)
        self.assertFalse(any(".TOTAL." in x or "TOTAL" in x.split("/")[1].split(":")[0].split(".") for x in use["total"]))

    def test_one_place_flow_head_says_its_own_bar_the_largest_use_and_its_share_of_the_uses(self):
        # the flow's head says what its own bar shows: the largest use by name and its share of the uses' total (one fact, a share
        # over to_t), never the sources' share of the title part, which the level's section says (a q2 run's head read "the fossil
        # share is 77%, used most by households": the 77% a share of the sources, the bar the uses of all energy)
        for mk, top in ((q2, "ind"), (q2_flow, "FC_IND_E"), (q2_real, "FC_OTH_HH_E")):
            req, _ = mk()
            composed = compose_all(req, [c["id"] for c in FN.candidates(req)[1]][:4])
            head = next(s for s in composed["sections"] if s["id"] == "flow")["title"]
            key = "tsh_" + top.lower()
            self.assertEqual(re.findall(r"\{([a-z0-9_]+)\}", head), [key], (mk.__name__, head))
            self.assertIn("{name.%s}" % top, head)
            self.assertNotIn("{name.fossil}", head)
            q = composed["facts"][key]
            self.assertEqual((q["op"], q["b"]), ("share", "to_t"), mk.__name__)
            if mk is q2_real:   # the set-piece sankey: red is the headline's part (a source), as on the level's bar; the use not red
                self.assertEqual((composed["style"]["sankey"]["highlight"], composed["leaves"]["part_whole"]["parts"][0]), ("fossil", "fossil"))
            else: self.assertEqual(composed["style"]["stacked100"]["highlight"], top, mk.__name__)

    @unittest.skipUnless(os.environ.get("PARTS_REAL_REQUEST"), "PARTS_REAL_REQUEST names no stored leaf request")
    def test_the_real_q3_leaf_request_draws_every_layer_from_its_name_rows(self):
        # a leaf request exactly as layer 1 built it on a real run (publications/composition_story/request.json, kept unchanged with
        # its checksum outside the repo; PARTS_REAL_REQUEST names it): the parts reach the leaves as name rows only, never labels,
        # and every layer draws, each part printed by its name row's own text
        real = json.load(open(os.environ["PARTS_REAL_REQUEST"], encoding="utf-8"))
        k = real["knobs"]
        parts = {r.rsplit(":", 1)[1]: t for r, t in k["named"].items() if r.startswith("name:zh_names:siec_group:")}
        self.assertTrue(parts)
        self.assertFalse(set(parts) & set(k.get("labels") or {}), "a part is handed as a label")
        rows = real["rows"] + [{"src": s_, "text": t} for s_, t in real["ledger"].items()]
        line = lambda **kv: json.dumps({"node": "composition_story", "panel": {"w": 1140, "h": 0, "frame": None}, "rows": rows,
                                        "knobs": k, **kv}, ensure_ascii=False)
        layers = [x["layer"] for x in k["spec"]["sections"]]
        out = subprocess.run([sys.executable, "-I", "-B", run.__file__], input="\n".join([line(phase="size")] + [line(layer=n) for n in layers]) + "\n",
                             capture_output=True, text=True, timeout=120, check=True).stdout.splitlines()
        got = [json.loads(x) for x in out]
        self.assertFalse([g for g in got if "refused" in g or "error" in g], got)
        self.assertFalse([t["text"] for g in got[1:] for t in g.get("texts") or [] if not t.get("src")])
        svg = "".join(g.get("svg") or "" for g in got[1:])
        for code, name in parts.items():
            for printed in re.findall(r'<tspan data-src="name:zh_names:siec_group:%s">([^<]*)</tspan>' % re.escape(code), svg):
                self.assertEqual(printed, name, code)
        self.assertIn("name:zh_names:siec_group:", svg)

    def test_a_part_with_no_segment_in_a_bar_is_declared_zero_or_empty_never_left_for_the_leaf_to_drop(self):
        # two shapes: q3's real rows (nuclear 0 in twelve places, other 0 on every row it has in two, whose E7000 has no row) and the
        # test-only q3 (nuclear 0 in eight places, every code of it with a row); each part a bar draws no segment of is declared, 0 on
        # every row of every code (zero, with its rows) or a code of no row (empty); the leaf drops only the empty ones, as no row
        for mk, zero, empty in ((q3_members, {"AT", "CY", "DE", "DK", "EE", "EL", "HR", "IE", "IT", "LT", "LV", "PL"}, {"CY", "LV"}),
                                (q3, {"DE", "IT", "PL", "AT", "EL", "DK", "IE", "HR"} - {"HR"}, set())):
            with self.subTest(shape=mk.__name__):
                req = mk()[0] if mk is q3 else mk()
                q = PS.Req(req, FN)
                composed = compose_all(req, ["level", "places"])
                d = composed["leaves"]["stacked100"]
                self.assertEqual({(z["bar"], z["part"]) for z in d.get("zero", [])}, {(c, "nuclear") for c in zero})
                self.assertEqual({(e["bar"], e["part"]) for e in d.get("empty", [])}, {(c, "other") for c in empty})
                vals = {r["src"]: r["value"] for r in req["rows"]}
                for z in d.get("zero", []):   # every row of the part at the bar, each 0
                    self.assertEqual(sorted(z["cells"]), sorted(r["src"] for r in q.cells[z["bar"]][z["part"]]))
                    self.assertTrue(z["cells"] and all(vals[c] == 0 for c in z["cells"]))
                for b in d["bars"]:   # what a bar holds as cells draws: no part of it is 0 on every row
                    for part, cells in b["cells"].items():
                        self.assertTrue(any(vals[c] != 0 for c in cells), (b["code"], part))
                    self.assertEqual(set(b["share_text"]), set(b["cells"]))
                    for part in set(q.drawn) - set(b["cells"]):   # a part with no segment has no share fact either
                        self.assertNotIn(f"sh_{part}_{b['code'].lower()}", composed["facts"])
                names = {**PLACES, **PART_NAMES, **{c: c for c in req["main"]["members"] if c not in PLACES}}
                rows, _ = ledger(req, composed, names)
                spec = {"title": composed["title"], "kicker": "发电结构", "dek": composed["dek"], "end": composed.get("end"), "source": "欧盟统计局",
                        "refs": [], "facts": composed["facts"], "sections": composed["sections"], "tables": {TABLE: {"id": TABLE}},
                        "fmts": {**FMT_DEFS, "n": {"scale": 1, "dec": 0, "suffix": ""}, "time": {}},
                        "hero": {"data": {}, "leaves": composed["leaves"], "style": dict(composed["style"])}}
                line = lambda **kv: json.dumps({"node": "composition_story", "panel": {"w": 1140, "h": 0, "frame": None}, "rows": rows,
                                                "knobs": {"spec": spec, **knob_names(req, names), "shapes": SHAPES, "members": q.members}, **kv},
                                               ensure_ascii=False)
                out = subprocess.run([sys.executable, "-I", "-B", run.__file__], input="\n".join([line(phase="size"), line(layer="stacked100")]) + "\n",
                                     capture_output=True, text=True, timeout=120, check=True).stdout.splitlines()
                got = json.loads(out[-1])
                self.assertFalse("refused" in got or "error" in got, got)
                self.assertEqual(sorted((x["id"], x["why"]) for x in got.get("dropped", [])), sorted((f"{c}:other", "no row") for c in empty))

    def test_the_heads_name_the_reviewed_measure_never_the_reworded_kicker(self):
        # the text step may reword the kicker ("total generation by country", a ranking's words on a composition): the heads keep the table's
        # reviewed short name (words.short_measure: nrg_bal_peh electricity mix)
        import story
        req, _ = q3()
        composed = compose_all(req, [c["id"] for c in FN.candidates(req)[1]][:4])
        spec = story.fill_measure({"kicker": "各国发电总量", "title": composed["title"], "sections": composed["sections"],
                                   "hero": {"leaves": composed["leaves"]}})
        heads = json.dumps([spec["sections"], spec["hero"]["leaves"]], ensure_ascii=False)
        self.assertNotIn("各国发电总量", heads)
        self.assertIn("发电结构", heads)

    def test_the_page_kicker_is_the_reviewed_measure_never_the_text_step_s_words(self):
        # the kickers and tables of two real runs' leaf requests (publications/composition_story/request.json, 11-27 stand-in q3 and
        # q2): the text step wrote a ranking's words on q3 and a sentence on q2; the page prints the main table's reviewed short name, as
        # the heads do. A table with no reviewed name, or two tables of two names, keep the text step's kicker
        import story
        real = (("各国发电量排名", {"nrg_bal_peh": {"id": "nrg_bal_peh"}}, "发电结构"),
                ("德国能源供应的品种构成", {"nrg_bal_c": {"id": "nrg_bal_c"}}, "能源来源与去向"),
                ("各国发电量排名", {"nrg_bal_peh": {"id": "nrg_bal_peh@2"}}, "发电结构"),
                ("某项指标", {"xyz_none": {"id": "xyz_none"}}, "某项指标"),
                ("某项指标", {}, "某项指标"),
                ("两个表", {"nrg_bal_peh": {"id": "nrg_bal_peh"}, "nrg_bal_c": {"id": "nrg_bal_c"}}, "两个表"))
        for kick, tables, want in real:
            self.assertEqual(story.reviewed_kicker({"kicker": kick, "tables": tables})["kicker"], want, (kick, tables))
        # drawn: q2's real rows and q3-like rows, the page's header prints the reviewed name over the model's kicker
        for shape, kick, want in (("q2_real", "德国能源供应的品种构成", "能源来源与去向"), ("q3", "各国发电量排名", "发电结构")):
            with self.subTest(shape=shape):
                html = page(self, shape, kicker=kick)[4]
                self.assertIn(f'<div class="kicker">{want}</div>', html)
                self.assertNotIn(kick, html)

    def test_the_catch_all_part_says_what_it_holds_only_by_reviewed_names(self):
        # q2's real rows (other = W6100_6220, E7000, H8000 at NRGSUP, every code reviewed): one line under the level bar names them;
        # q3's real rows and groups (other = RA130, W6100_6220, H8000, X9900, BA100 at GEP; RA130 and X9900 have no reviewed name):
        # no line, the candidates' reply says why, and the page still publishes; the test-only shapes likewise (their other is X9900)
        line = lambda html: [re.sub(r"<[^>]+>", "", m) for m in re.findall(r"<text[^>]*>((?:(?!</text>).)*含：(?:(?!</text>).)*)</text>", html)]
        for shape, want in (("q2_real_named", ["其他含：不可再生废物、电力、热力。"]), ("q3_run", []), ("q2_named", []), ("q3_named", [])):
            with self.subTest(shape=shape):
                req, composed, facts, bodies, html, h = page(self, shape)
                self.assertEqual(line(html), want)
                why = [d["why"] for d in FN.candidates(req)[2] if d["angle"] == "group_holds"]
                if want:
                    self.assertEqual(why, [])
                    for code in dict(req["parts"]["groups"])["other"]:   # each by its name row under the parts' dimension
                        self.assertIn(f'data-src="name:zh_names:siec:{code}"', bodies["part_whole"])
                else:
                    missing = req["parts"]["unnamed"]["other"]
                    self.assertEqual(why, [f"other: no reviewed name for {', '.join(missing)}"])
                    self.assertNotIn("name:zh_names:siec:", html)
        self.assertEqual(q3_run()[0]["parts"]["unnamed"], {"other": ["RA130", "X9900"]})
        # with no record of which codes layer 1 named, nothing is printed by them
        req, names = q2_real_named()
        del req["parts"]["unnamed"]
        self.assertEqual([d["why"] for d in FN.candidates(req)[2] if d["angle"] == "group_holds"],
                         ["other: layer 1 gave no record of the reviewed names of its codes"])
        lines = compose_all(req, ["level", "flow"])["leaves"]["part_whole"].get("lines") or []
        self.assertFalse([g for ln in lines for g in ln if g.get("kind") == "siec"], lines)   # the "so what" line alone

    def test_once_its_codes_are_reviewed_the_catch_all_line_appears_and_never_names_a_code_left_out_at_the_slice(self):
        # test-only names for RA130 and X9900 (the repo's name table is left as it is: their names await review): q3's line names all
        # five codes of its other, E7000 (left out of other at GEP) among none of them
        extra = {"RA130": "测试名甲", "X9900": "测试名乙"}
        req, composed, facts, bodies, html, h = page(self, "q3_run", make=lambda: q3_run(extra))
        self.assertEqual(req["parts"]["unnamed"], {})
        got = [re.sub(r"<[^>]+>", "", m) for m in re.findall(r"<text[^>]*>((?:(?!</text>).)*含：(?:(?!</text>).)*)</text>", html)]
        self.assertEqual(got, ["其他含：测试名甲、不可再生废物、热力、测试名乙、电池储能。"])
        self.assertNotIn("name:zh_names:siec:E7000", html)
        self.assertEqual([d for d in FN.candidates(req)[2] if d["angle"] == "group_holds"], [])

    def test_the_largest_members_share_of_the_whole_and_how_the_rest_compare_print_where_layer_1_finds_the_conditions_hold(self):
        # q3's real rows (24 members, France, Germany and Spain 49.5% of their total, the rest 50.5%: 1 point apart, both print 50%) and the test-only
        # skewed shape (three members four times the other five): the line under the level bar, its share the members' total's only
        line = lambda html: [re.sub(r"<[^>]+>", "", m) for m in re.findall(r"<text[^>]*>((?:(?!</text>).)*合计最大的(?:(?!</text>).)*)</text>", html)]
        for shape, want in (("q3_run", "合计最大的法国、德国、西班牙占全部 24 个成员合计的 50%，其余 21 个成员加起来与它们相当。"),
                            ("skewed", "合计最大的法国、德国、西班牙占全部 8 个成员合计的 83%，比其余 5 个成员加起来还多。")):
            with self.subTest(shape=shape):
                req, composed, facts, bodies, html, h = page(self, shape)
                self.assertEqual(line(html), [want])
                self.assertEqual(self.held, [])
                f = composed["facts"]
                self.assertEqual((f["top_sh"]["a"], f["top_sh"]["b"]), ("top_t", "pool_t"))   # the members' total, never a part's
                self.assertEqual(f["top_t"]["filter"]["siec"], f["pool_t"]["filter"]["siec"])
                self.assertTrue(set(f["top_t"]["filter"]["geo"]) | set(f["rest_t"]["filter"]["geo"]) == set(f["pool_t"]["filter"]["geo"]))
        # a shape whose largest three are neither about even with the rest nor more: no line, no condition
        req, _ = q3()
        self.assertNotIn("lines_when", compose_all(req, ["level", "places"])["leaves"]["part_whole"])

    def test_the_composition_blocks_carry_no_frame_word_and_their_charts_are_named_by_the_measure(self):
        # no "overall composition"/"composition by party"/"uses" over a head that names the measure: the sections have no kicker, each chart's screen-reader
        # name is the page's kicker (the measure's reviewed short name) and its description opens with it
        for shape in ("q3_run", "q2_real_named"):
            with self.subTest(shape=shape):
                req, composed, facts, bodies, html, h = page(self, shape)
                self.assertEqual([s for s in composed["sections"] if "kicker" in s], [])
                self.assertNotIn("整体构成", html); self.assertNotIn("各方构成", html)
                labels = re.findall(r'class="[a-z0-9_]+ pub-chart"[^>]*aria-label="([^"]*)"', html) or re.findall(r'aria-label="([^"]*)"[^>]*aria-describedby="desc-', html)
                self.assertTrue(labels, shape)
                kick = re.findall(r'<div class="kicker">([^<]*)</div>', html)
                self.assertEqual(len(set(kick)), 1, kick)   # the page's kicker: electricity mix (q3), energy sources and uses (q2), the reviewed short names
                self.assertEqual(set(labels), set(kick))

    def test_about_the_same_stands_only_where_the_two_shares_differ_by_one_point_or_less(self):
        # test-only totals: the largest three 50.3% against 49.7% (0.6 points: both print 50%, about the same), 50.6% against 49.4%
        # (1.2 points: 51% and 49%, more than the rest), 46% against 54% (neither: no line); each line's conditions read the shares as
        # the page prints them
        groups = [("coal", ["C0100", "C0200"]), ("gas", ["G3000"]), ("oil", ["O4000"])]
        def made(totals):
            codes = list(PLACES)[:len(totals)]
            shares = {c: norm([0.3, 0.4, 0.3]) for c in codes}
            req = request(groups, shares, dict(zip(codes, totals)))
            return compose_all(req, ["level", "places"])["leaves"]["part_whole"]
        even = made([85, 84, 84, 84, 83, 83])
        self.assertEqual(even["lines_when"][-1], [{"if": "prints_above", "fact": "top_sh", "fmt": "pct", "than": 49.5},
                                                  {"if": "prints_above", "fact": "rest_sh", "fmt": "pct", "than": 49.5}])
        self.assertIn("相当", json.dumps(even["lines"][-1], ensure_ascii=False))
        more = made([86, 85, 85, 84, 83, 83])
        self.assertEqual(more["lines_when"][-1][-1], {"if": "prints_above", "fact": "top_sh", "fmt": "pct", "than": 50})
        self.assertIn("还多", json.dumps(more["lines"][-1], ensure_ascii=False))
        self.assertNotIn("lines_when", made([60, 60, 60, 50, 50, 40, 40, 30]))

    def test_a_line_whose_conditions_layer_1_finds_false_is_held_back_and_kept_in_the_ledger(self):
        # the q3 line declared under the other word's conditions (more than the rest: top_gap above 0, false at 49.5%): layer 1's hold
        # (next_visual lines_held, as this test's lines_held does) takes it out, keeps it as a dropped ledger entry, the page publishes
        import parts_story
        real = parts_story.top_line
        def swapped(q):
            (segs, when), f = real(q)
            return (segs, [{"if": "sign", "fact": "top_gap", "is": "pos"}, {"if": "prints_above", "fact": "top_sh", "fmt": "pct", "than": 50}]), f
        parts_story.top_line = swapped
        try: req, composed, facts, bodies, html, h = page(self, "q3_run")
        finally: parts_story.top_line = real
        self.assertNotIn("合计最大的法国", re.sub(r"<[^>]+>", "", html))
        self.assertEqual([k for k, _ in self.held], ["dropped:part_whole:line_1"])   # line 0 the "so what" (no catch-all line: RA130, X9900 unnamed)
        self.assertIn("top_gap", self.held[0][1])

    def test_a_share_set_over_another_whole_is_refused(self):
        # same_whole (parts_story, the leaf's own check before it writes the line): a share of the largest members over a part's pooled
        # total, or a part's value over the members' total, or over a whole of other places, is no share of one whole
        req, _ = q3_run()
        q = PS.Req(req, FN)
        facts = {**q.facts(), **PS.top_line(q)[1]}
        PS.same_whole(facts, "top_sh", "geo")
        for a, b in (("top_t", "pool_other"), ("pool_fossil", "pool_t"), ("pool_t", "top_t")):
            with self.subTest(a=a, b=b):
                with self.assertRaises(PS.Refused):
                    PS.same_whole({**facts, "x": {"op": "share", "a": a, "b": b, "fmt": "pct"}}, "x", "geo")

    def test_a_sum_note_adds_up_as_printed_or_carries_a_rounding_footnote(self):
        # when the bar's whole percents of the two largest do not add up to the sum's whole percent (77% + 21% but 97%), the plain note and
        # a footnote that the parts are rounded, with share1 in the request or not: the note never prints a part's share with one decimal
        # (q2 1129: households 30% on the sankey and 29.5% in the note, one number two ways). Two shapes: the level bar and the uses bar
        S1 = {**FMTS, "share1": "story_share1"}, {**FMT_DEFS, "story_share1": {"scale": 100, "dec": 1, "suffix": "%"}}
        groups = [("fossil", ["C0000X0350-0370"]), ("renewable", ["RA000"]), ("nuclear", ["N900H"])]
        def level(shares, share1=True):
            req = request(groups, {"DE": shares}, {"DE": 2500000})
            if share1: req["fmts"], req["fmt_defs"] = S1
            q = PS.Req(req, FN)
            return q, PS.whole(q)
        def uses(us, share1=True):
            req, _ = q2()
            req["rows"] = [r for r in req["rows"] if r["table"] != "nrg_bal_c"]
            fx = {"freq": "A", "siec": "TOTAL", "unit": "GWH"}
            req["rows"].append(row("nrg_bal_c", {**fx, "geo": "DE", "nrg_bal": "FC_E"}, "DE", 2024, 2000000))
            for (p, ins), x in zip(req["to"]["groups"], us):
                req["rows"].append(row("nrg_bal_c", {**fx, "geo": "DE", "nrg_bal": ins[0]}, "DE", 2024, 2000000 * x))
            if share1: req["fmts"], req["fmt_defs"] = S1
            q = PS.Req(req, FN)
            return q, PS.flow(q)[0]
        foot = lambda q: PS.leaf_segs(FN.T("story.parts.rounded"), q)
        lines = lambda sec: sec["data"].get("lines") or []
        # (11-28) the largest above half takes its own note (so_whole_major, sum_note's contrasts: NotesSoWhat); the sums below keep the
        # largest under half and the third within ONLY_X of the second (47/30/23, as 77/20/3 was): adds up as printed (47% + 30% = 77%);
        # (sowhat2, 11-29) the sum above half is set against the rest (so_whole_more), the same rounding rule
        q, sec = level([0.47, 0.3, 0.23])
        self.assertEqual(sec["so"], FN.T("story.parts.so_whole_more", a="fossil", b="renewable", k="so_whole_k"))
        self.assertNotIn(foot(q), lines(sec))
        # 46.6% + 30.6%: 47 + 31 = 78, not 77: the plain note and the footnote, no one-decimal fact declared
        q, sec = level([0.466, 0.306, 0.228])
        self.assertEqual(sec["so"], FN.T("story.parts.so_whole_more", a="fossil", b="renewable", k="so_whole_k"))
        self.assertFalse({"so_whole_k_a1", "so_whole_k_b1", "so_whole_k_1", "so_whole_k_c1"} & set(sec["facts"]))
        self.assertEqual(lines(sec)[-1], foot(q))
        # no share1 in the request: the plain note and the footnote
        q, sec = level([0.466, 0.306, 0.228], share1=False)
        self.assertEqual(sec["so"], FN.T("story.parts.so_whole_more", a="fossil", b="renewable", k="so_whole_k"))
        self.assertEqual(lines(sec)[-1], foot(q))
        # 46.549% + 30.549%: one decimal does not add up either (46.5 + 30.5 = 77.0, the sum 77.1): the plain note and the footnote
        q, sec = level([0.46549, 0.30549, 0.22902])
        self.assertEqual(sec["so"], FN.T("story.parts.so_whole_more", a="fossil", b="renewable", k="so_whole_k"))
        self.assertEqual(lines(sec)[-1], foot(q))
        # the shapes this test held before 11-28 (77/20/3 and its 76.6/20.6 and 76.549/20.549 roundings), kept: the largest above half
        # now takes the major note, which prints its one share only, so nothing is added and no footnote is due; what is printed still
        # adds up to the claim: the largest's printed whole percent is above half, so it does outweigh the rest as the reader reads it
        for shares, share1 in (([0.77, 0.2, 0.03], True), ([0.766, 0.206, 0.028], True), ([0.766, 0.206, 0.028], False),
                               ([0.76549, 0.20549, 0.02902], True)):
            with self.subTest(shares=shares, share1=share1):
                q, sec = level(shares, share1=share1)
                self.assertEqual(sec["so"], FN.T("story.parts.so_whole_major_x", a="fossil", b="renewable", sa="sh_fossil_de", k="so_whole_k"))   # (12-05) with its multiple of the second
                self.assertNotIn(foot(q), lines(sec))
                self.assertGreater(PS.pct_printed(shares[0]), 100 - PS.pct_printed(shares[0]))
        # at the edge: 50.4% prints 50%, not above half as read, so the major note does not stand and the sum note does
        q, sec = level([0.504, 0.3, 0.196])
        self.assertEqual(PS.pct_printed(0.504), 50)
        self.assertNotEqual(sec["so"], FN.T("story.parts.so_whole_major", a="fossil", sa="sh_fossil_de"))
        # the uses bar: 30.4% + 28.4% (30 + 28 = 58, the sum 59): the plain note and the footnote
        q, sec = uses([0.304, 0.284, 0.252, 0.1, 0.03, 0.01, 0.02])
        self.assertEqual(sec["so"], FN.T("story.parts.so_flow_more", a="ind", b="tra", k="so_flow_k"))
        self.assertEqual(lines(sec)[-1], foot(q))
        q, sec = uses([0.304, 0.284, 0.252, 0.1, 0.03, 0.01, 0.02], share1=False)
        self.assertEqual(lines(sec)[-1], foot(q))
        q, sec = uses([0.36, 0.26, 0.22, 0.1, 0.03, 0.01, 0.02])
        self.assertEqual(sec["so"], FN.T("story.parts.so_flow_more", a="ind", b="tra", k="so_flow_k"))
        self.assertNotIn(foot(q), lines(sec))
        # the plain sum and the third stay where the sum prints exactly half (30.4% + 19.4% = 49.8%, whole percents 30 + 19 but 50): the
        # third's own share fact, the footnote
        q, sec = uses([0.304, 0.194, 0.18, 0.15, 0.1, 0.052, 0.02])
        self.assertEqual(sec["so"], FN.T("story.parts.so_flow_sum", a="ind", b="tra", k="so_flow_k", c="hh", sc=PS._key("tsh", "hh")))
        self.assertNotIn("so_flow_k_c1", sec["facts"])
        self.assertEqual(lines(sec)[-1], foot(q))

    def test_two_shares_add_only_over_one_whole_and_no_shared_code(self):
        # A1 (11-28): "A and B together take" adds two shares of one whole: the same denominator, parts of its table, year and filter, no code twice
        v = lambda siec, geo="DE", t="2024", tab="T": {"table": tab, "filter": {"geo": geo, "siec": siec}, "time": t}
        base = {"w": v("TOTAL"), "pa": v(["A", "B"]), "pb": v("C"), "sa": {"op": "share", "a": "pa", "b": "w"}, "sb": {"op": "share", "a": "pb", "b": "w"},
                "k": {"op": "plus", "a": "sa", "b": "sb"}}
        PS.shares_add(base, "k", "siec")
        for bad in ({"pb": v("B")}, {"pb": v("C", geo="FR")}, {"pb": v("C", t="2023")}, {"w2": v("TOTAL", geo="FR"), "sb": {"op": "share", "a": "pb", "b": "w2"}},
                    {"sb": {"op": "times", "a": "pb", "b": "w"}}, {"k": {"op": "minus", "a": "sa", "b": "sb"}}):
            with self.assertRaises(PS.Refused, msg=bad):
                PS.shares_add({**base, **bad}, "k", "siec")

    def test_a_multiple_of_shares_stands_only_over_shares_well_above_zero(self):
        # a top share over a near-0 bottom one (90% over 0.6%: 150 times) says nothing: the note sets the top against the pooled share,
        # and with that near 0 too, says the top is above the pooled share; every multiple's two shares are SHARE_FLOOR or more
        groups = [("fossil", ["C0000X0350-0370"]), ("renewable", ["RA000"]), ("nuclear", ["N900H"])]
        totals = {"CY": 5000, "DE": 500000, "FR": 500000, "SE": 150000}
        cases = [({"CY": [0.9, 0.1, 0.0], "DE": [0.5, 0.4, 0.1], "FR": [0.3, 0.3, 0.4], "SE": [0.006, 0.6, 0.394]}, "so_places_pool"),
                 ({"CY": [0.9, 0.1, 0.0], "DE": [0.5, 0.4, 0.1], "FR": [0.3, 0.3, 0.4], "SE": [0.2, 0.6, 0.2]}, "so_places"),
                 ({"CY": [0.45, 0.25, 0.3], "DE": [0.002, 0.5, 0.498], "FR": [0.001, 0.3, 0.699], "SE": [0.001, 0.6, 0.399]}, "so_places_above")]
        for shares, want in cases:
            # A1 (11-28): with three members or more the note is the highest's rank and its share beside the pooled one; the multiples
            # below stand where there are two members only (the first case's DE and SE, the second's CY and SE, the third's CY and DE)
            q4 = PS.Req(request(groups, shares, totals), FN)
            sec = PS.places(q4)
            # (11-28) the highest share at ONLY_X times the pooled one or more: the two shares as a contrast ("only"), else its rank
            only = q4.share(sec["hi"], "fossil") >= PS.ONLY_X * q4.pool["fossil"]
            hs = q4.share(sec["hi"], "fossil")
            # (12-05) a plain multiple of the pooled share (both above SHARE_FLOOR) makes the contrast a short note with its quotient
            plain_x = PS.times_says(q4, hs, q4.pool["fossil"])
            self.assertEqual(sec["so"], (FN.T("story.parts.so_places_only_x", hi=sec["hi"], p="fossil", s=PS._key("sh", "fossil", sec["hi"]), t=PS._key("psh", "fossil"), k="so_places_px") if plain_x else
                                         FN.T("story.parts.so_places_only", hi=sec["hi"], p="fossil", s=PS._key("sh", "fossil", sec["hi"]), t=PS._key("psh", "fossil"))) if only else
                             FN.T("story.parts.so_places_rank", hi=sec["hi"], p="fossil", s=PS._key("sh", "fossil", sec["hi"]), n="parts_n", t=PS._key("psh", "fossil")), want)
            two = {"so_places_pool": ("DE", "SE"), "so_places": ("CY", "SE"), "so_places_above": ("CY", "DE")}[want]
            shares = {c: shares[c] for c in two}
            req = request(groups, shares, {c: totals[c] for c in two})
            q = PS.Req(req, FN)
            self.assertEqual(q.title_part, "fossil", want)
            sec = PS.places(q)
            hi, lo, p = sec["hi"], sec["lo"], "fossil"
            said = {"so_places": FN.T("story.parts.so_places", hi=hi, lo=lo, p=p, k="so_places_k"),
                    "so_places_pool": FN.T("story.parts.so_places_pool", hi=hi, p=p, k="so_places_k"),
                    "so_places_above": FN.T("story.parts.so_places_above", hi=hi, p=p, s=PS._key("sh", p, hi), t=PS._key("psh", p))}
            self.assertEqual(sec["so"], said[want], want)
            facts = compute({**q.facts(), **sec["facts"]}, req["rows"])
            k = sec["facts"].get("so_places_k")
            for side in ("a", "b") if k else ():
                self.assertGreaterEqual(facts[k[side]][0], PS.SHARE_FLOOR, (want, side))
            self.assertEqual(q.share(lo, p) < PS.SHARE_FLOOR, want != "so_places", want)   # the bottom share near 0 is why no plain multiple stands

    def test_a_kicker_with_no_chinese_name_leaves_the_findings_head(self):
        import story
        spec = {"kicker": "Electricity production", "title": "x", "sections": [{"title": "<measure|能源>的构成"}], "hero": {"leaves": {"part_whole": {"title": [{"w": "<measure|能源>"}]}}}}
        story.fill_measure(spec)
        self.assertEqual((spec["sections"][0]["title"], spec["hero"]["leaves"]["part_whole"]["title"]), ("能源的构成", [{"w": "能源"}]))
        spec = {"kicker": "发电结构", "sections": [{"title": "<measure|能源>的构成"}], "hero": {}}
        self.assertEqual(story.fill_measure(spec)["sections"][0]["title"], "发电结构的构成")

    def test_a_bar_of_more_than_four_parts_merges_the_smallest_into_the_residual(self):
        for mk, layer in ((five, "stacked100"), (six, "stacked100"), (q2, "stacked100")):
            req, _ = mk()
            q = PS.Req(req, FN)
            composed = compose_all(req, [c["id"] for c in FN.candidates(req)[1]][:4])
            facts = compute(composed["facts"], req["rows"])
            d = composed["leaves"][layer]
            self.assertEqual(d["parts"][-1], PS.REST, mk.__name__)
            self.assertEqual(d["rest"]["code"], PS.REST)
            for b in d["bars"]:
                self.assertLessEqual(len(b["cells"]), PS.BAR_PARTS, (mk.__name__, b["code"]))
            self.assertEqual(d["footnote"][:len(d["rest"]["label"])], d["rest"]["label"], mk.__name__)   # it opens on the residual's own label
            names = [x["name"] for x in d["footnote"][len(d["rest"]["label"]):] if "name" in x]
            self.assertTrue(names, mk.__name__)
            # the residual's facts read the merged parts' own rows: its share is the merged parts' sum over the total
            if mk is q2:
                groups = dict(req["to"]["groups"]); t = [k for k in composed["facts"] if k == "tsh_rest"]
                self.assertEqual(t, ["tsh_rest"])
                merged = sum(facts[f"tp_{p}"][0] if f"tp_{p}" in facts else sum(float(r["value"]) for r in req["rows"] if r["dims"].get("nrg_bal") in groups[p])
                             for p in names)
                self.assertAlmostEqual(facts["tp_rest"][0], merged, places=3)
                self.assertEqual(sorted(names), ["agr", "fish", "nsp", "srv"])
            else:
                c = q.members[0]
                g = dict(req["parts"]["groups"])
                own = sum(float(r["value"]) for r in req["rows"] if r["dims"]["geo"] == c and r["dims"]["siec"] in [x for p in names for x in g[p]])
                self.assertAlmostEqual(facts[f"sh_rest_{c.lower()}"][0], own / q.tot(c), places=9)
                self.assertEqual(len(names), len(req["parts"]["groups"]) - (PS.BAR_PARTS - 1))
                self.assertIn(q.title_part, d["parts"])

    def test_the_closing_line_stands_only_on_a_page_of_members_whose_parts_have_a_total(self):
        # 12-05 (68's order, the review re-rating: q3's page lost 0:12 to the page that had the line): a page of two members or more with the parts' total
        # (q3's real rows, three, six parts) ends on how the pooled share weighs the members; a page of one member (q2's real rows, the q2 and q2_flow shapes)
        # pools nothing and a page with no total code names no pooled share: the band holds the source alone, no sentence is made up
        end = re.sub(r"\{[^}]*\}", "", FN.WD.WORDS["story.parts.end"])
        for shape, has in (("q3_run", True), ("three", True), ("six", True), ("q2_real", False), ("q2", False), ("q2_flow", False)):
            with self.subTest(shape=shape):
                req, composed, facts, bodies, html, h = page(self, shape)
                self.assertEqual("end" in composed, has)
                self.assertEqual("end" in FN.as_fill(composed)["knobs"]["spec"], has)
                self.assertEqual(end[:8] in re.sub(r"<[^>]+>", "", html), has)
        for shape in ("six", "q3_run"):   # the members held, the parts' total code not: no pooled share, no line
            with self.subTest(shape=shape, total="none"):
                with mock.patch.object(PS, "totals_series", lambda q: None):
                    req, composed, facts, bodies, html, h = page(self, shape)
                self.assertNotIn("end", composed)
                self.assertNotIn(end[:8], re.sub(r"<[^>]+>", "", html))

    def test_every_bar_lists_its_accent_then_the_named_parts_by_share_and_the_catch_alls_last(self):
        # one rule for the sources' bar, the members' bars and the uses' bar: the accent at the base, then the named parts by their
        # share of the bar's whole from the largest down, then the catch-alls (other, the residual). q2's real uses print households 30%,
        # transport 28%, industry 27%, then the residual commercial and public services etc. 15% (they ran in the registry's order: industry before transport)
        tail = lambda p: p in PS.GENERIC or p == PS.REST
        share = lambda layer, p, facts, req: (facts[f"tsh_{p.lower()}"] if layer == "flow" else
                                              facts[f"psh_{p}"] if len(req["main"]["members"]) > 1 else facts[f"sh_{p}_{req['main']['members'][0].lower()}"])[0]
        for shape in ("q2_real", "q3_run", "q2", "six", "five"):
            with self.subTest(shape=shape):
                req, composed, facts, bodies, html, h = page(self, shape)
                for s in (s for s in composed["sections"] if s["layer"] in ("part_whole", "stacked100")):
                    parts = composed["leaves"][s["layer"]]["parts"]
                    rest = parts[1:]
                    named = [p for p in rest if not tail(p)]
                    self.assertEqual(rest, named + [p for p in rest if tail(p)], (shape, s["id"], parts))   # the catch-alls last
                    sh = [share(s["id"], p, facts, req) for p in named]
                    self.assertEqual(sh, sorted(sh, reverse=True), (shape, s["id"], parts))
        # q2's real uses are the set-piece sankey's right column (SetPiece): households, transport, industry from the largest down, then their residual
        # commercial and public services etc. (the sankey's other node, the uses the bar merged; its name alone, its members' values in the kinds' bars), as the bar listed them
        req, composed, facts, bodies, html, h = page(self, "q2_real")
        names = [re.sub(r"<[^>]+>", "", m) for m in re.findall(r'<text [^>]*text-anchor="start"[^>]*><tspan font-weight="700">((?:<tspan[^>]*>[^<]*</tspan>|[^<])*)</tspan>', bodies["sankey"])]
        self.assertEqual(names[-4:], ["家庭", "交通运输", "工业", "商业公服等"])
        self.assertEqual(composed["leaves"]["sankey"]["other_target"]["members"], ["FC_OTH_CP_E", "FC_OTH_AF_E", "FC_OTH_NSP_E", "FC_OTH_FISH_E"])
        self.assertEqual(composed["leaves"]["part_whole"]["parts"], ["fossil", "renewable", "other"])

    def test_the_level_block_names_its_own_whole_by_the_reviewed_name_of_the_main_s_held_code(self):
        # q2's real rows split nrg_bal_c's total energy supply (nrg_bal NRGSUP), while the page's flow block splits final energy use
        # (FC_E), another balance item: the level block's headline, chart head and unit line name its own item by the name table's
        # reviewed short name (code-names-zh.json nrg_bal NRGSUP, printed by its name row), never the measure's name both blocks share.
        # The code is the request's own (main.filter): q2's and q3's test shapes hold nrg_bal at GEP, which the table names none, so
        # their heads keep the measure's name; with a test-only name for GEP, both the one-member and the members page print it
        want = reviewed("nrg_bal")["NRGSUP"]
        row = 'data-src="name:zh_names:nrg_bal:%s">%s<'
        req, composed, facts, bodies, html, h = page(self, "q2_real_named")
        self.assertEqual(req["parts"]["held_named"], {"nrg_bal": "NRGSUP"})
        h1 = headline(html)
        self.assertTrue(h1.startswith(f"德国的{want}中，"), h1)
        self.assertNotIn(req["words"]["measure"], h1)
        level = next(s for s in composed["sections"] if s["id"] == "level")
        self.assertIn("{name.NRGSUP}", level["title"])
        # the chart head, the unit line and the reading line (the section's words, in the chart's legend over the bar: data "how")
        self.assertEqual(bodies["part_whole"].count(row % ("NRGSUP", want)), 3, "the chart head, the unit line and the reading line")
        self.assertIn('data-part="how_to_read"', bodies["part_whole"])
        self.assertIn(f"占{want}的比例", re.sub(r"<[^>]+>", "", bodies["part_whole"]))
        self.assertNotIn("NRGSUP", bodies["sankey"])   # the uses' set-piece splits another whole: it does not take this name
        for shape, make in (("q2_named", None), ("q3_run", None)):
            with self.subTest(shape=shape):
                req, composed, facts, bodies, html, h = page(self, shape, make=make)
                self.assertEqual(req["parts"]["held_named"], {})
                self.assertNotIn("name:zh_names:nrg_bal:", html)
        for shape, make, head in (("q2_gep", lambda: named_as_layer1(*q2(), {"GEP": "测试名丙"}), "德国的测试名丙中，"),
                                  ("q3_gep", lambda: q3_run({"GEP": "测试名丙"}), None)):
            with self.subTest(shape=shape):
                req, composed, facts, bodies, html, h = page(self, shape, make=make)
                self.assertEqual(req["parts"]["held_named"], {"nrg_bal": "GEP"})
                self.assertIn(row % ("GEP", "测试名丙"), bodies["part_whole"])
                h1 = re.sub(r"<[^>]+>", "", re.search(r"<h1>(.*?)</h1>", html, re.S)[1])
                if head: self.assertTrue(h1.startswith(head), h1)
                else: self.assertIn(row % ("GEP", "测试名丙"), bodies["stacked100"])   # the members' bars share the unit line
        # no one code names the whole (two held codes named), or a named code the main does not hold: the measure's name as before
        req, _ = q2_real_named()
        for held in ({"nrg_bal": "NRGSUP", "unit": "KTOE"}, {"nrg_bal": "FC_E"}, {"siec": "TOTAL"}):
            q = PS.Req({**req, "parts": {**req["parts"], "held_named": held}}, FN)
            self.assertIsNone(q.item, held)
        with self.assertRaises(FN.Refused): FN.compose({**req, "parts": {**req["parts"], "held_named": ["NRGSUP"]}, "picks": ["level"]})

    def test_the_uses_block_names_the_whole_the_uses_split_by_its_reviewed_name(self):
        # q2's uses bar splits final energy use (nrg_bal FC_E), not the measure both blocks share: its chart head and unit line name
        # that whole by the name table's reviewed short name (code-names-zh.json nrg_bal FC_E, printed by its name row), the code
        # layer 1's (to.held_named: the registered total of the uses' dimension, every leaf use held). Three shapes: q2's real rows
        # (no total code), the test shape with FC_E as its total code, and the leaf-coded test shape; then where layer 1 names none
        # (a use not held), or a code the request's total is not, the measure's name and the share of the total as before
        want = reviewed("nrg_bal")["FC_E"]
        row = 'data-src="name:zh_names:nrg_bal:FC_E">%s<' % want
        for shape, make in (("q2_real_named", None), ("q2_uses", lambda: uses_named(*q2())), ("q2_flow_uses", lambda: uses_named(*q2_flow()))):
            with self.subTest(shape=shape):
                req, composed, facts, bodies, html, h = page(self, shape, make=make)
                self.assertEqual(req["to"]["held_named"], {"nrg_bal": "FC_E"})
                layer = "sankey" if shape == "q2_real_named" else "stacked100"   # q2's real rows: the set-piece (SetPiece)
                self.assertEqual(bodies[layer].count(row), 2, "the chart head and the unit line (12-04: the sankey's unit line names its basis, the uses' whole, beside its numbers)")
                text = re.sub(r"<[^>]+>", "", bodies[layer])
                if layer == "sankey": self.assertIn("千吨油当量", text)   # the sankey's unit is the value's: its bands are amounts, no share
                else: self.assertIn(f"占{want}的比例", text)
                self.assertNotIn("占合计的比例", text)
                self.assertNotIn(req["words"]["measure"], text)
                self.assertNotIn(row, bodies["part_whole"])   # the sources' bar splits another whole
        req, names = q2_flow()
        cut = {**req, "to": {**req["to"], "groups": req["to"]["groups"][:-1]}}   # FC_OTH_NSP_E not held: the uses are no longer FC_E
        self.assertEqual(uses_named(cut, names)[0]["to"]["held_named"], {})
        for to in ({**req["to"], "held_named": {}}, {**req["to"], "held_named": {"nrg_bal": "FC_E"}, "total": "FC_IND_E"},
                   {**req["to"], "held_named": {"siec": "TOTAL"}}, {**req["to"], "held_named": {"nrg_bal": "FC_IND_E"}}):
            q = PS.Req({**req, "to": to}, FN)
            self.assertIsNone(q.to_item, to)
        req, composed, facts, bodies, html, h = page(self, "q2_flow")
        self.assertNotIn("name:zh_names:nrg_bal:FC_E", bodies["stacked100"])
        self.assertEqual(composed["leaves"]["stacked100"]["unit"], FN.SW(FN.WD.WORDS["story.parts.unit_share"]))

    def test_refusals(self):
        req, _ = q3()
        for bad in ({**req, "parts": {**req["parts"], "groups": req["parts"]["groups"][:1]}},
                    {**req, "parts": {**req["parts"], "kind": ""}}):
            self.assertIn("refused", FN.answer({**bad, "mode": "candidates"}))
        self.assertIn("refused", FN.answer({**req, "mode": "compose", "picks": ["level", "rank"]}))

    def test_the_ref_tick_is_the_pooled_share_of_the_bars(self):
        import stacked100 as S
        req, names = three()
        composed = compose_all(req, ["level", "places"])
        rows, facts = ledger(req, composed, names)
        K.setup(rows, names, run.tables)
        d = composed["leaves"]["stacked100"]
        f = S.Frame({"data": d, "style": {"stacked100": composed["style"]["stacked100"]}})
        p = d["parts"][0]
        x = f.ref[0]
        self.assertAlmostEqual((x - f.x0) / (f.x1 - f.x0), facts[f"psh_{p}"][0], places=3)


def sentences(wording):
    """A section's analysis wording cut into its sentences, each with the ledger keys it prints (no name, no year)."""
    out = []
    for t in (x for x in re.split(r"(?<=。)", wording or "") if x.strip()):
        out.append((t, [k for k in re.findall(r"\{([a-z_0-9.]+)\}", t) if not k.startswith("name.") and not k.endswith(".t")]))
    return out


class MoreSections(unittest.TestCase):
    """The whole over the years (trend) and the categories ranked (kinds) on a q2-like page (one place, its sources and uses, its total
    over 2015-2024) and a q3-like one (twenty places, their totals over 2015-2024): each section's numbers are layer 1's facts of the
    request's rows, its analysis 2-3 sentences of two ledger numbers or more, a count of members said first, "the smallest" only
    where no drawn category is smaller."""

    def test_the_whole_over_the_years_on_one_place_and_on_many(self):
        for shape, layer in (("q2", "line"), ("q3", "small_multiples")):
            with self.subTest(shape=shape):
                req, composed, facts, bodies, html, h = page(self, shape)
                sec = next(s for s in composed["sections"] if s["id"] == "trend")
                self.assertEqual(sec["layer"], layer)
                q = PS.Req(req, FN)
                ys = [str(y) for y in range(2015, 2025)]
                whole = {y: sum(float(q.tot_rows[y][c]["value"]) for c in q.members) for y in ys}
                self.assertAlmostEqual(facts["tr_d"][0], abs(whole["2024"] - whole["2015"]), places=3)
                self.assertAlmostEqual(facts["tr_pc"][0], abs(whole["2024"] - whole["2015"]) / whole["2015"], places=9)
                self.assertEqual(facts["tr_pk"][1]["time"], max(ys, key=lambda y: (whole[y], -int(y))))
                self.assertEqual(facts["tr_lo"][1]["time"], min(ys, key=lambda y: (whole[y], int(y))))
                d = composed["leaves"][layer]
                if layer == "line":   # one line a member, every year a point, the axis an axis fact's ticks
                    self.assertEqual([len(x["points"]) for x in d["series"]], [10] * len(q.members))
                    self.assertTrue(composed["facts"]["tr_ax"]["axis"])
                    self.assertTrue(all(re.fullmatch(r"fact:tr_ax\.tick\d+", t) for t in d["axis"]["ticks"]))
                else:   # one small chart a member, the largest by the last total, at most SM_CELLS[1] (six, 12-05)
                    self.assertEqual(len(d["cells"]), min(PS.SM_CELLS[1], len(q.members)))
                    big = sorted(q.members, key=lambda c: -q.tot(c))[:PS.SM_CELLS[1]]
                    self.assertEqual([x["code"] for x in d["cells"]], big)
                said = sentences(sec["analysis"])
                self.assertTrue(2 <= len(said) <= 3, said)
                for t, ks in said: self.assertGreaterEqual(len(ks), 2, t)
                self.assertNotIn("{tr_0}", sec["analysis"])   # the two ends are the headline's: the paragraph says the change
                self.assertTrue(K.is_note(composed["leaves"][layer]["lines"][0]))   # its so-what: the lowest year as a share of the highest

    def test_the_trend_note_says_a_turn_or_the_largest_step_not_the_two_extremes(self):
        """(11-29, a judge read "the lowest year is N% of the highest" as a number restated) the whole over the years carries one note in the
        chart: where the whole's extreme against its own way (the lowest year of a fall, the highest of a rise) lies inside the run, how far
        the last year moved back from it (a minus of two value facts, the word for "yet"); where the two ends are the extremes (the headline's own pair), the
        largest one-year step the whole's way against the year before (a minus) and its share of the headline's change (a share, under 100%).
        One place falling with its low inside (q2), many places whose ends are the extremes (q3 falling, three_years rising)."""
        for shape, kind in (("q2", "turn"), ("q3", "step"), ("three_years", "step")):
            with self.subTest(shape=shape):
                req, composed, facts, bodies, html, h = page(self, shape)
                sec = next(s for s in composed["sections"] if s["id"] == "trend")
                (note,) = [ln for ln in composed["leaves"][sec["layer"]].get("lines") or [] if ln and ln[0] == {"word": "line.note"}]
                words = "".join(x.get("w", "") for x in note)
                f = composed["facts"]
                q = PS.Req(req, FN)
                ys = [y for y in sorted(q.tot_rows) if int(y) >= int(facts["tr_0"][1]["time"])]
                whole = {y: sum(float(q.tot_rows[y][c]["value"]) for c in q.members) for y in ys}
                up = whole[ys[-1]] > whole[ys[0]]
                self.assertNotIn("so_trend_k", f)                                           # no longer the two extremes' ratio
                self.assertEqual(f["so_trend_d"]["op"], "minus")
                if kind == "turn":
                    turn = facts["tr_pk" if up else "tr_lo"][1]["time"]
                    self.assertNotIn(turn, (ys[0], ys[-1]))
                    self.assertIn("却", words); self.assertIn("最高" if up else "最低", words)
                    self.assertAlmostEqual(facts["so_trend_d"][0], abs(whole[ys[-1]] - whole[turn]), places=3)
                else:
                    self.assertEqual({facts["tr_pk"][1]["time"], facts["tr_lo"][1]["time"]}, {ys[0], ys[-1]})   # the ends are the extremes
                    steps = {ys[i]: (whole[ys[i]] - whole[ys[i - 1]]) * (1 if up else -1) for i in range(1, len(ys))}
                    big = max(steps, key=lambda y: (steps[y], y))
                    self.assertEqual(facts["tr_s1"][1]["time"], big)
                    self.assertAlmostEqual(facts["so_trend_d"][0], steps[big], places=3)
                    self.assertAlmostEqual(facts["so_trend_s"][0], steps[big] / abs(whole[ys[-1]] - whole[ys[0]]), places=9)
                    self.assertLess(facts["so_trend_s"][0], 1)
                    self.assertIn("比上年", words); self.assertIn("最多", words)
                self.assertNotRegex(words, r"\d")                                            # every number a ledger entry
                self.assertNotIn("{so_trend_d}", sec["analysis"])                              # the paragraph does not say it again

    def test_cells_that_would_draw_flat_draw_an_index_of_the_first_year(self):
        """(11-29, a blind review: "sparklines on a shared axis are almost flat lines") the small multiples draw every member as its index
        (first year = 100) where one cell's own range is under a tenth of the shared scale's span (q3's 250x spread; six_years' and
        three_years' few movers): each cell's change since the first year a share of a minus fact of its two ends, the 100 the first
        the key line says the axis is an index from the first year in words alone (no number), the section's words say the index; members of like size that all move a lot keep the shared axis."""
        for shape, make, want in (("q3", None, True), ("six_years", None, True), ("three_years", None, True),
                                  ("steady", lambda: (steady_req(), {**PLACES, **PART_NAMES}), False)):
            with self.subTest(shape=shape):
                req, composed, facts, bodies, html, h = page(self, shape, make=make)
                sec = next(s for s in composed["sections"] if s["id"] == "trend")
                self.assertEqual(sec["layer"], "small_multiples")
                d, f = composed["leaves"]["small_multiples"], composed["facts"]
                q = PS.Req(req, FN)
                ys = [y for y in sorted(q.tot_rows) if int(y) >= int(facts["tr_0"][1]["time"])]
                words = sec["text"]
                if not want:
                    self.assertNotIn("index", d); self.assertNotIn("sm_ixb", f); self.assertFalse([k for k in f if k.startswith("ix")])
                    self.assertNotIn("指数", words); self.assertNotIn("以首年为基准", html)
                    continue
                self.assertIn("指数", words)
                self.assertNotIn("sm_ixb", f); self.assertIn("以首年为基准", html)
                for c in d["cells"]:
                    code = c["code"]; v0, v1 = (float(q.tot_rows[y][code]["value"]) for y in (ys[0], ys[-1]))
                    k = code.lower()
                    w = "".join(x.get("w", "") for x in c["change"])
                    if round(100 * abs(v1 - v0) / v0) == 0: self.assertNotRegex(w, r"[+−]"); continue
                    self.assertEqual(f[f"ixp_{k}"]["op"], "share"); self.assertEqual(f[f"ixd_{k}"]["op"], "minus")
                    self.assertAlmostEqual(facts[f"ixp_{k}"][0], abs(v1 - v0) / v0, places=9)
                    self.assertIn("+" if v1 > v0 else "−", w)
                    self.assertIn(f'data-src="fact:ixp_{k}"', bodies["small_multiples"])

    def test_the_categories_ranked_on_one_place_s_uses_and_on_many_places_parts(self):
        for shape, kinds in (("q2", "uses"), ("q3", "parts"), ("six", "parts")):
            with self.subTest(shape=shape):
                req, composed, facts, bodies, html, h = page(self, shape)
                sec = next(s for s in composed["sections"] if s["id"] == "kinds")
                d = composed["leaves"]["rankbar"]
                codes = [r["code"] for r in d["rows"]]
                want = set(dict(req["to" if kinds == "uses" else "parts"]["groups"]))
                self.assertTrue(set(codes) <= want, codes)   # every category its own row, none merged into a residual
                self.assertNotIn(PS.REST, codes)
                key = lambda r: r["share_text"][len("fact:"):]
                shares = [facts[key(r)][0] for r in d["rows"]]
                self.assertEqual(shares, sorted(shares, reverse=True))
                self.assertAlmostEqual(sum(shares), 1.0, places=9)   # every category above 0 is a row: their shares are the whole
                for r in d["rows"]:   # the bar is its rows' sum, which is its printed value fact
                    vk = r["value_text"].split(":", 1)[1].split(".")[0]
                    self.assertAlmostEqual(sum(float(x["value"]) for x in req["rows"] if x["src"] in r["value"]), facts[vk][0], places=3)
                self.assertEqual(d["highlight"], codes[0])
                said = sentences(sec["analysis"])
                self.assertTrue(2 <= len(said) <= 3, said)
                for t, ks in said:
                    self.assertGreaterEqual(len(ks), 2, t)
                    if " 个" in t: self.assertTrue(t.startswith("{parts_n} 个"), t)   # a count of members says first how many there are
                least = re.search(r"最小的\{name\.(\w+)\}", sec["analysis"])
                if least: self.assertEqual(least[1], codes[-1])   # "the smallest" only for the last row
                self.assertTrue(sec.get("so"))
                self.assertNotIn("{name.", re.sub(r"\{name\.\w+\}", "", sec["so"]))

    def test_red_is_the_headline_s_part_alone_on_every_chart(self):
        """One meaning of red a page (11-28): the page headline's subject, the part it names (fossil in "Germany's power: fossil leads", the
        place only frames it). On the page as drawn every shape or text painted in the accent belongs to that part (its data-code) or to
        none (a legend swatch, the share column's head); the trend's line, the flow's largest use, the movers' column and dots are not red (the mid grey: near-black is the headline's other end alone, 11-29), a ranked
        category in its colour on the page (test_story_category_colours). Four shapes: one member with its uses (q2, q2_flow), members with diverging bars (q3)
        and with the change dots (three_years)."""
        import story
        for shape in ("q2", "q2_flow", "q3", "three_years"):
            with self.subTest(shape=shape):
                req, composed, facts, bodies, html, h = page(self, shape)
                focus = story.page_focus({"title": composed["title"], "dek": composed["dek"]}, composed["leaves"])
                parts = {c for d in composed["leaves"].values() for c in (d.get("parts") or [])}
                self.assertEqual(len(focus), 1); self.assertIn(focus[0], parts)
                body = html.split('<section class="sec"', 1)[1]   # the sections (the head's number holds the accent by its css)
                painted = re.findall(r'<[a-z]+\b[^>]*\b(?:fill|stroke)="var\(--accent\)"[^>]*>', body)
                self.assertTrue(painted, shape)
                codes = {m for t in painted for m in re.findall(r'data-code="([^"]+)"', t)}
                self.assertEqual(codes, set(focus), (shape, codes))
                for sid in ("trend", "movers", "flow"):   # no chart of another thing holds the accent at all
                    sec = re.search(r'<section class="sec" data-id="%s".*?</section>' % sid, html, re.S)
                    if sec: self.assertNotRegex(sec[0], r'(?:fill|stroke)="var\(--accent\)"', (shape, sid))

    def test_the_ranked_bars_and_the_series_charts_carry_their_own_note_on_an_end(self):
        """The page's annotation rule reads a chart's own words: the categories ranked carry, over the first bar, the largest category's
        name and its share fact (a note of the highest row, under 25 characters); the whole over the years (one place's line, many places'
        small multiples) draws its so line in the chart as its note, in ink and marked a note, never as a grey line under the marks."""
        for shape, series in (("q2", "line"), ("q3", "small_multiples"), ("six_years", "small_multiples"), ("three", None)):
            with self.subTest(shape=shape):
                req, composed, facts, bodies, html, h = page(self, shape)
                d = composed["leaves"]["rankbar"]
                self.assertEqual(composed["style"]["rankbar"]["end_notes"], "on")
                (note,) = d["end_notes"]
                self.assertEqual(note["code"], d["rows"][0]["code"])
                srcs = [x for x in note["text"] if isinstance(x, dict) or (isinstance(x, str) and x.startswith(("fact:", "name:")))]
                # (11-29) the note no longer prints the largest one's share: the section's "so what" prints it, the note compares
                self.assertNotIn(d["rows"][0]["share_text"], [x if isinstance(x, str) else x.get("src") for x in srcs], note)
                kinds = re.search(r'<section class="sec" data-id="kinds".*?</section>', html, re.S)[0]
                so = re.search(r'<p class="so"[^>]*>(.*?)</p>', kinds, re.S)
                self.assertIn(d["rows"][0]["share_text"], [x.removesuffix(".n") for x in re.findall(r'data-src="([^"]+)"', so[1])], note)   # the share: the section's line says it
                body = re.sub(r"<[^>]+>", "", re.search(r'<section class="sec" data-id="kinds".*?</section>', html, re.S)[0])
                said = re.search(r"([^>\s]{1,12}最多，是第三位[^>\s]{1,12}的 [\d.]+ 倍)", body) or re.search(r"([^>\s]{1,12}是[^>\s]{1,12}的 [\d.]+ 倍)", body)   # (12-02) "A is N times B": both sides named directly, no "second place"
                self.assertTrue(said and len(said[1]) <= 36, body[:300])
                # the note compares (11-28): the largest as a multiple of the second, a times fact of the two share facts, where it prints
                # above 1; the two about even (three, three_years: 37% and 37%), a multiple of the third
                x = composed["facts"].get("kd_end_x")
                self.assertIsNotNone(x, said[0])
                k = 2 if "第三位" in said[0] else 1
                self.assertEqual((x["op"], x["a"], x["b"]), ("times", d["rows"][0]["share_text"][5:], d["rows"][k]["share_text"][5:]))
                self.assertEqual(shape.startswith("three"), k == 2, said[0])
                if series is None: continue
                sec = next(s for s in html.split('<section class="sec"') if s.startswith(' data-id="trend"'))
                g = re.search(r'<g data-part="note"><text[^>]*fill="var\(--t-title\)"[^>]*>(.*?)</text></g>', sec, re.S)
                self.assertIsNotNone(g, series)
                self.assertRegex(re.sub(r"<[^>]+>", "", g[1]), r"最(高|低|多)")   # (11-29) a turn at an extreme year, or the largest one-year step

    def test_a_share_that_prints_as_zero_is_not_said_the_amount_beside_the_whole_is(self):
        """A category whose share of the whole rounds to 0 as a whole percent: the ranked section's sentence says its amount and the whole's
        (both facts), never its share (no "share 0%"); a share that prints 1% or more keeps the share sentence."""
        tiny = lambda: q2((0.365, 0.26, 0.22, 0.1, 0.03, 0.003, 0.022))
        for make, small in ((tiny, True), (q2, False)):
            with self.subTest(small=small):
                req, composed, facts, bodies, html, h = page(self, "q2_tiny", make=make)
                sec = next(s for s in composed["sections"] if s["id"] == "kinds")
                said = sentences(sec["analysis"])
                last = next(t for t, ks in said if "最小的" in t or ("倍" in t and "但" in t))
                self.assertEqual("全部合计为" in last, small, last)
                self.assertEqual("占" in last, not small, last)
                for t, ks in said: self.assertGreaterEqual(len(ks), 2, t)
                self.assertNotIn("占 0%", re.sub(r"<[^>]+>", "", html))

    def test_many_members_over_the_years_tell_who_moved_most_as_a_series_section(self):
        """The mixed page: a composition of many members whose totals span two years or more adds a series angle over the totals after the
        whole over the years: diverging bars of the change (winners_losers with each row's cells; findings.angle_spread's columns, ROWS_MAX
        a column: the falling left of the zero, the rising right, every bar from 0, its length the row's change, its number the minus fact),
        the members no row draws counted under the bars by ledger facts; where every member moved one way, the change dots of the members
        whose move shows (a ring on a quarter of them at most). Its so-what a share of one change over another of the same rows (the
        member's of the pooled one the same way, else the smaller of the member's and the others' opposite change over the larger), each
        0 to 1; its analysis two sentences of two ledger numbers or more; never a member whose parts do not add up; the trend's analysis
        does not name the same mover again. One place, or one year, has no such section and says why."""
        for shape, so_ab, layer in (("q3", ("mv_dsz", "mv_pd"), "winners_losers"), ("six_years", ("mv_dsz", "mv_rd"), "winners_losers"),
                                    ("three_years", ("mv_rd", "mv_dbig"), "winners_losers"), ("fall", ("mv_dsz", "mv_pd"), "change_dots")):
            with self.subTest(shape=shape):
                req, composed, facts, bodies, html, h = page(self, shape, make=six_fall if shape == "fall" else None)
                q = PS.Req(req, FN)
                ids = [s["id"] for s in composed["sections"]]
                self.assertEqual(ids[ids.index("trend") + 1], "movers", ids)
                sec = composed["sections"][ids.index("movers")]
                self.assertEqual(sec["layer"], layer)
                d = composed["leaves"][layer]
                s_ = PS.totals_series(q); y0, y1 = FN.common_ends(s_)
                ch = {c: s_.panel[c][y1][0] - s_.panel[c][y0][0] for c in q.members}
                if layer == "winners_losers":
                    up = [r["label"][0]["name"] for r in d["up"]["rows"]]; down = [r["label"][0]["name"] for r in d["down"]["rows"]]
                    self.assertEqual(up, sorted((c for c in ch if ch[c] > 0), key=lambda c: -ch[c])[:FN.ROWS_MAX])
                    self.assertEqual(down, sorted((c for c in ch if ch[c] < 0), key=lambda c: ch[c])[:FN.ROWS_MAX])
                    drawn = up + down
                    for r in d["up"]["rows"] + d["down"]["rows"]:   # its cells (the bar's geometry) and its change, the minus fact of the same two values
                        c = r["label"][0]["name"]
                        self.assertEqual((r["a_cell"], r["b_cell"]), (s_.panel[c][y0][1], s_.panel[c][y1][1]))
                        k = r["change"][0]["src"][len("fact:"):]
                        self.assertEqual(composed["facts"][k]["op"], "minus")
                        self.assertAlmostEqual(facts[k][0], ch[c], places=3)
                    bars = re.findall(r'<rect x="([0-9.]+)" y="[0-9.]+" width="([0-9.]+)"[^>]*data-part="bar (up|down)"', bodies[layer])
                    self.assertEqual(len(bars), len(drawn))
                    zero_down = max(float(x) + float(w) for x, w, side in bars if side == "down")   # the falling bars end at one zero, the rising start at another
                    self.assertTrue(all(abs(float(x) + float(w) - zero_down) < 0.2 for x, w, side in bars if side == "down"))
                    zero_up = min(float(x) for x, w, side in bars if side == "up")
                    self.assertTrue(zero_up > zero_down and all(abs(float(x) - zero_up) < 0.2 for x, w, side in bars if side == "up"))
                    widths = {c: float(w) for c, (x, w, side) in zip(down[::1] + up, [b for b in bars if b[2] == "down"] + [b for b in bars if b[2] == "up"])}
                    big_c = max(drawn, key=lambda c: abs(ch[c]))
                    for c in drawn: self.assertAlmostEqual(widths[c] / widths[big_c], abs(ch[c]) / abs(ch[big_c]), places=2)   # the length is the change
                    note = (d.get("lines") or [None])[0]
                else:
                    # the members whose move shows (PS.MOVE_MIN of the dots' span), the largest movers first and PS.ROWS_MIN at least
                    drawn = [r["code"] for r in d["rows"]]
                    vals = [s_.panel[c][y][0] for c in q.members for y in (y0, y1)]
                    base, top = FN.nice_range(min(vals), max(vals))
                    by_size = sorted(q.members, key=lambda c: (-abs(ch[c]), c))
                    self.assertEqual(set(drawn), {c for i, c in enumerate(by_size) if i < PS.ROWS_MIN or abs(ch[c]) >= PS.MOVE_MIN * (top - base)})
                    self.assertNotIn("footnote", d)
                    self.assertTrue(set(d.get("accent") or []) <= set(drawn) and {n["code"] for n in d["end_notes"]} <= set(drawn))
                    note = d.get("omit")
                self.assertNotIn("HR", drawn)
                # a ring ("hardly changed") on a quarter of the rows at most; the rows left out counted under the picture by ledger facts
                self.assertLessEqual(html.count(FN.WD.WORDS["dots.same_label"]), len(drawn) / 4, shape)
                if len(drawn) < len(q.members):
                    self.assertEqual(round(facts["mv_on"][0]), len(q.members) - len(drawn))
                    self.assertTrue(all("src" in x or "w" in x or x.get("name") in q.members for x in note))   # (11-29) the largest mover's name
                    self.assertIn({"src": "fact:mv_on"}, note)
                    if "mv_od" in composed["facts"]:
                        out = [c for c in q.members if c not in drawn]
                        self.assertAlmostEqual(facts["mv_od"][0], abs(sum(ch[c] for c in out)), places=3)
                else: self.assertIsNone(note)
                ks = re.findall(r"\{(?!name\.)([a-z_0-9]+)\}", sec["so"])
                self.assertEqual([composed["facts"][k].get("op") for k in ks if composed["facts"][k].get("fmt") == "pct"], ["share"], sec["so"])
                self.assertTrue(0 < facts["so_mv_s"][0] <= 1, facts["so_mv_s"])
                # the member's change over the pooled one (q3: the pooled total fell, Germany most); six_years: the largest mover fell while
                # the pooled total rose, so its fall over the others' rise, which it offsets; three_years: it rose more than the pooled total,
                # so the others' fall over its rise
                self.assertEqual((composed["facts"]["so_mv_s"]["a"], composed["facts"]["so_mv_s"]["b"]), so_ab)
                said = sentences(sec["analysis"])
                self.assertEqual(len(said), 2, said)
                for t, k2 in said: self.assertGreaterEqual(len(k2), 2, t)
                big = max(q.members, key=lambda c: (abs(ch[c]), c))
                self.assertIn("{name.%s}" % big, sec["title"])
                tr = next(s for s in composed["sections"] if s["id"] == "trend")
                self.assertNotIn("{name.%s}" % big, tr["analysis"])
        for shape in ("q2", "three"):
            req, _ = SHAPE_OF[shape]()
            _, out, dropped = PS.candidates(req, FN)
            self.assertNotIn("movers", [c["id"] for c in out], shape)
            self.assertTrue(next(d["why"] for d in dropped if d["angle"] == "movers"), shape)

    def test_the_lead_and_the_movers_line_carry_a_second_sentence_of_a_comparison(self):
        """G1 (11-28): the lead of a page of many members says how many times the lowest member's share of the headline's part the highest
        member's is (a times fact of the two share facts, above 1), unless the places' line says it already; one member's lead, how many
        times the second part the largest is, unless the level's line or the categories' note says it; the movers' line, at most two
        sentences, ends with the far end of the change order and how far it moved (mv_do), a number neither its first sentence nor the
        section's headline prints."""
        for shape in ("q3", "three", "six", "five", "q2", "q2_flow", "six_years", "three_years"):
            with self.subTest(shape=shape):
                req, composed, facts, _, _, _ = page(self, shape)
                req_members = lambda r: PS.Req(r, FN).members
                f = composed["facts"]
                dek = [t for t, _ in sentences(composed["dek"])]
                if "{" not in composed["title"]: dek = dek[1:]   # (12-03) a question h1: the lead's first sentence is the finding's own
                if f.get("so_whole_k", {}).get("op") == "times":   # (12-05) the level's note says the largest as a multiple of the second: the lead keeps the year alone, no repeat
                    self.assertNotIn("dek_k", f, shape)
                    self.assertEqual(len(dek), 1, composed["dek"])
                    continue
                self.assertEqual(len(dek), 2, composed["dek"])
                d = f.get("dek_k")
                self.assertTrue(d and d["op"] == "times", composed["dek"])
                self.assertGreater(facts["dek_k"][0], 1)
                self.assertAlmostEqual(facts["dek_k"][0], facts[d["a"]][0] / facts[d["b"]][0])
                self.assertIn("{dek_k}", dek[0 if len(req_members(req)) > 1 else 1])   # many: the finding leads, the pooling note follows
                self.assertNotIn("so_places_k", f)   # where the places' line says the multiple the lead keeps its year and count alone
                ids = {s_["id"]: s_ for s_ in composed["sections"]}
                if "movers" not in ids: continue
                sec = ids["movers"]
                said = sentences(sec["so"])
                self.assertEqual(len(said), 2, sec["so"])
                self.assertEqual(said[1][1], ["mv_do"])
                self.assertNotIn("mv_do", said[0][1]); self.assertNotIn("{mv_do}", sec["title"])
                self.assertEqual(f["mv_do"]["op"], "minus"); self.assertGreater(facts["mv_do"][0], 0)

    def test_the_dots_scale_runs_over_the_values_own_range_out_to_whole_steps(self):
        """The change dots' scale (findings.nice_range, change_dots f.base and f.hi_v): the values' own lowest and highest taken out to a
        whole step of 1, 2, 2.5 or 5 times a power of ten, ten steps at most, never from 0 unless a whole step reaches it (Cleveland's dot
        charts); bars keep their own scale from 0."""
        cases = {(82192, 1231111): (0.0, 1400000.0), (10.2, 80.4): (10.0, 90.0), (352941, 1231111): (300000.0, 1300000.0),
                 (114800, 381000): (100000.0, 400000.0), (0.5, 0.9): (0.5, 0.9), (5, 5): (5.0, 5.5)}
        for (lo, hi), want in cases.items():
            got = FN.nice_range(lo, hi)
            self.assertEqual(tuple(round(x, 9) for x in got), want, (lo, hi))
            self.assertTrue(got[0] <= lo and got[1] >= hi)
        import change_dots
        req, _ = six_fall()   # every member fell: the change section draws its dots
        composed = compose_all(req, [c["id"] for c in FN.candidates(req)[1]][:4])
        d = composed["leaves"]["change_dots"]
        vals = [float(r["value"]) for r in req["rows"] if r["src"] in {x for row in d["rows"] for x in (row["a"], row["b"])}]
        base, top = change_dots.nice_range(min(vals), max(vals))
        self.assertTrue(0 < base <= min(vals) and top >= max(vals), (base, top))   # the drawn rows' own range, not from 0

    def test_a_shape_with_one_year_has_no_trend_and_says_why(self):
        req, _ = three()
        _, out, dropped = PS.candidates(req, FN)
        self.assertNotIn("trend", [c["id"] for c in out])
        self.assertIn("years in a row", next(d["why"] for d in dropped if d["angle"] == "trend"))
        self.assertEqual([c["id"] for c in out], ["level", "places", "kinds"])   # three findings: the recipe's minimum without a target


class NotesSoWhat(unittest.TestCase):
    """(11-28, a judge found the chart notes only restate values) a composition chart's note says what its numbers mean, from facts of its
    own section only: the places note sets the highest share against the pooled share as a contrast ("only") where the highest is ONLY_X
    times it or more (q3, three, three_years), else its rank (six_years); the members a movers chart leaves out, where they moved together
    against the largest mover, say so (the word for "yet", six_years), else the plain words (six_fall), each set against the whole or the largest mover
    where a sound partner stands (11-29); every number in them a ledger fact; no cause word."""
    def facts_said(self, segs, facts):
        return [x["src"][5:] for x in segs if isinstance(x, dict) and str(x.get("src", "")).startswith("fact:")]

    def test_the_places_note_is_a_contrast_where_the_highest_share_far_exceeds_the_pooled_one(self):
        for shape, only in (("q3", True), ("three", True), ("three_years", True), ("six_years", False)):
            with self.subTest(shape=shape):
                req, names = SHAPE_OF[shape]()
                composed = compose_all(req, [c["id"] for c in FN.candidates(req)[1]][:4])
                _, facts = ledger(req, composed, names)
                sec = next(x for x in composed["sections"] if x["id"] == "places")
                (note,) = [ln for ln in composed["leaves"][sec["layer"]].get("lines") or [] if ln and ln[0] == {"word": "line.note"}]   # the so line, drawn in the chart
                said = "".join(x.get("w", "") for x in note)
                self.assertEqual("最高，达" in said and "倍" in said, only, said)   # (12-05) the contrast is a short note: the highest share as a multiple of the pooled one
                self.assertNotRegex(said, r"因为|由于|导致|所以")
                ks = self.facts_said(note, facts)
                self.assertTrue(ks, said)
                for k in ks: self.assertIn(k, facts, (shape, k))
                if only:   # the highest member's share and the pooled share, as layer 1 works them out from the same rows, at least ONLY_X apart
                    (hi_k, pool_k, mult_k) = ks
                    self.assertEqual((composed["facts"][mult_k]["op"], mult_k), ("times", "so_places_px"))
                    self.assertEqual((composed["facts"][hi_k]["op"], composed["facts"][pool_k]["op"]), ("share", "share"))
                    self.assertGreaterEqual(facts[hi_k][0], PS.ONLY_X * facts[pool_k][0])

    def test_the_places_note_under_only_x_sets_the_highest_against_the_pooled_share_as_a_multiple(self):
        """(sowhat2, 11-29) where the highest share is above the pooled one but under ONLY_X times it, the headline already says it is the
        highest and its share: the note says the highest as a multiple of the pooled share (op times over the two share facts, its own key
        so_places_px, so the dek keeps its multiple of the lowest), never the rank again. Three shapes."""
        import re as _re
        for shape in ("six_years", "six", "five"):
            with self.subTest(shape=shape):
                req, names = SHAPE_OF[shape]()
                composed = compose_all(req, [c["id"] for c in FN.candidates(req)[1]][:4])
                _, facts = ledger(req, composed, names)
                sec = next(x for x in composed["sections"] if x["id"] == "places")
                (note,) = [ln for ln in composed["leaves"][sec["layer"]].get("lines") or [] if ln and ln[0] == {"word": "line.note"}]
                self.assertEqual(self.facts_said(note, facts), ["so_places_px"])
                spec = composed["facts"]["so_places_px"]
                self.assertEqual(spec["op"], "times")
                hi, pool = facts[spec["a"]][0], facts[spec["b"]][0]
                self.assertTrue(pool < hi < PS.ONLY_X * pool, (hi, pool))
                self.assertNotIn("parts_n", "".join(_re.findall(r"\{([^}]*)\}", str(composed["leaves"][sec["layer"]].get("lines")))))
                self.assertIn("dek_k", _re.findall(r"\{(\w+)\}", composed["dek"]))   # the dek still sets the highest against the lowest

    def test_the_places_and_whole_heads_are_judgements_with_a_fact_and_a_comparison_word(self):
        """(12-03) the places head and the level head of a page of members pooled (q3) are no label ("N members' share, high to low", "N
        members' total structure"): each is a sentence of its own section's finding, a fact of the ledger (not the member count alone) and a
        comparison word (the highest, the lowest, the largest, the smallest), and neither is the page headline again."""
        import re as _re
        compare = ("最高", "最低", "最大", "最小")
        for shape in ("q3", "three", "three_years", "six_years"):
            with self.subTest(shape=shape):
                req, _ = SHAPE_OF[shape]()
                composed = compose_all(req, [c["id"] for c in FN.candidates(req)[1]][:4])
                for sid in ("places", "level"):
                    sec = next(x for x in composed["sections"] if x["id"] == sid)
                    title = sec["title"]
                    facts = [k for k in _re.findall(r"\{(?!name\.)([a-z_0-9.]+)\}", title) if k.split(".")[0] != "parts_n"]
                    self.assertTrue(facts, (shape, sid, title))                              # a number of the ledger besides the count
                    self.assertTrue(any(w in title for w in compare), (shape, sid, title))    # and a comparison word
                    self.assertNotIn("由高到低", title); self.assertNotIn("构成", title)
                    self.assertNotEqual(title, composed["title"], (shape, sid))

    def test_the_dek_prints_no_number_the_headline_prints(self):
        """(sowhat2, 11-29) the dek says what the headline does not: no fact of the headline (the members' count, the highest share) is
        printed again in the dek. Pages of members pooled and of one member."""
        import re as _re
        key = lambda t: {x.split(".")[0] for x in _re.findall(r"\{([^}]*)\}", t) if not x.startswith("name.")}
        for shape in ("q3", "three", "five", "six_years", "q2", "q2_flow"):
            with self.subTest(shape=shape):
                req, _ = SHAPE_OF[shape]()
                composed = compose_all(req, [c["id"] for c in FN.candidates(req)[1]][:4])
                self.assertEqual(key(composed["title"]) & key(composed["dek"]), set(), (composed["title"], composed["dek"]))

    def test_the_two_largest_parts_note_contrasts_the_third_or_says_the_largest_outweighs_the_rest(self):
        """(11-28) The level bar's and the uses bar's sum note: the largest part above half (a whole percent) says it alone outweighs all the
        others (its share fact alone, story.parts.so_*_major); else the two largest added, and the third as a contrast ("only") where the second
        is ONLY_X times it or more (so_*_drop); else (sowhat2, 11-29) the sum against the rest of the whole: printed above half, more than
        the others together (so_*_more); below half, "only" and the others together more (so_*_less); at exactly half, the plain sum and the
        third (so_*_sum). Two shapes or more each, one member and members pooled."""
        groups = [("fossil", ["C0000X0350-0370"]), ("renewable", ["RA000"]), ("nuclear", ["N900H"])]
        t2 = {"DE": 2500000, "FR": 2000000}
        def uses(us):
            req, _ = q2()
            req["rows"] = [r for r in req["rows"] if r["table"] != "nrg_bal_c"]
            fx = {"freq": "A", "siec": "TOTAL", "unit": "GWH"}
            req["rows"].append(row("nrg_bal_c", {**fx, "geo": "DE", "nrg_bal": "FC_E"}, "DE", 2024, 2000000))
            for (p, ins), x in zip(req["to"]["groups"], us):
                req["rows"].append(row("nrg_bal_c", {**fx, "geo": "DE", "nrg_bal": ins[0]}, "DE", 2024, 2000000 * x))
            return req
        cases = [("one", lambda: request(groups, {"DE": [0.77, 0.2, 0.03]}, {"DE": 2500000}), "whole", "major"),
                 ("pooled", lambda: request(groups, {"DE": [0.6, 0.3, 0.1], "FR": [0.55, 0.3, 0.15]}, t2), "whole", "major"),
                 ("uses", lambda: uses([0.55, 0.2, 0.1, 0.1, 0.03, 0.01, 0.01]), "flow", "major"),
                 ("one", lambda: request(groups, {"DE": [0.47, 0.4, 0.13]}, {"DE": 2500000}), "whole", "drop"),
                 ("q3", lambda: q3()[0], "whole", "drop"),
                 ("uses", lambda: uses([0.4, 0.3, 0.1, 0.1, 0.05, 0.03, 0.02]), "flow", "drop"),
                 ("one", lambda: request(groups, {"DE": [0.47, 0.3, 0.23]}, {"DE": 2500000}), "whole", "more"),
                 ("three", lambda: SHAPE_OF["three"]()[0], "whole", "more"),
                 ("uses", lambda: uses([0.36, 0.26, 0.22, 0.1, 0.03, 0.01, 0.02]), "flow", "more"),
                 ("six", lambda: SHAPE_OF["six"]()[0], "whole", "less"),
                 ("five", lambda: SHAPE_OF["five"]()[0], "whole", "less"),
                 ("uses", lambda: uses([0.25, 0.2, 0.18, 0.15, 0.1, 0.07, 0.05]), "flow", "less"),
                 ("uses", lambda: uses([0.3, 0.2, 0.18, 0.15, 0.1, 0.05, 0.02]), "flow", "sum")]
        for shape, make, kind, want in cases:
            with self.subTest(shape=shape, kind=kind, want=want):
                req = make(); q = PS.Req(req, FN)
                sec = PS.whole(q) if kind == "whole" else PS.flow(q)[0]
                words = "".join(v for k, v in sec["so"] if k == "w")
                ks = [v for k, v in sec["so"] if k == "f"]
                facts = compute({**q.facts(), **sec["facts"]}, req["rows"])
                self.assertEqual("超过其余" in words, want in ("major", "more"), words)
                self.assertEqual("只有" in words, want in ("drop", "less"), words)
                self.assertNotRegex(words, r"因为|由于|导致|所以")
                if want == "major":
                    k = ks[0]
                    self.assertEqual(sec["facts"].get(k, q.facts().get(k))["op"], "share"); self.assertGreater(round(facts[k][0] * 100), 50)
                    if kind == "whole":   # (12-05) the level's line also says the largest as a multiple of the second, marked for layer 1's quotient check
                        self.assertEqual((len(ks), sec["facts"]["so_whole_k"]["op"], sec["so_cmp"]["rel"]), (2, "times", "times"))
                        self.assertGreater(facts["so_whole_k"][0], 1)
                    else: self.assertEqual(len(ks), 1)
                    continue
                kk = next(k for k in ks if k.startswith(f"so_{kind}_k"))
                plus = sec["facts"][kk]
                self.assertEqual(plus["op"], "plus")
                if want in ("more", "less"):   # the sum against the rest: the sum is the last number, no third is printed; the claim as printed
                    self.assertEqual(ks[-1], kk)
                    self.assertEqual(PS.pct_printed(facts[kk][0]) > 50, want == "more", facts[kk][0])
                    self.assertNotEqual(PS.pct_printed(facts[kk][0]), 50)
                    self.assertEqual(facts[kk][0] > 0.5, want == "more", facts[kk][0])   # the exact sum agrees with the printed one
                    continue
                sc = ks[-1]
                second = facts[plus["b"]][0]; third = facts[sc][0]
                self.assertLess(round(facts[plus["a"]][0] * 100), 51)
                self.assertEqual(second >= PS.ONLY_X * third, want == "drop", (second, third))

    def test_the_members_left_out_say_they_moved_against_the_largest_mover(self):
        """(11-29, a judge read the left-out members' note as saying what, not why) the note sets their pooled change against the whole or the
        subject: where they moved the pooled change's way and the largest mover's (q3's bars, six_fall's dots), their share of the members'
        pooled change; where they moved against the largest mover (six_years), the larger of the two changes as a multiple of the smaller,
        naming the largest mover; where their change prints too short for a steady multiple and its share prints 0% (the tiny fall), the old
        words, no fact of its own. Every number a ledger fact as layer 1 works it out."""
        # (the cap) the eight smaller places' fall 21.6 under the largest's 81,000: a multiple of 3,750, over FN.TIMES_CAP, so the old words;
        # 826.5 under it: 98.0, under the cap, kept
        for shape, make, opp, kind in (("six_years", six_years, True, "times"), ("fall", six_fall, False, "share"), ("q3", q3, False, "share"),
                                       ("tiny", lambda: six_fall(4e-7), False, None), ("over_cap", lambda: six_fall(2e-6), False, None),
                                       ("under_cap", lambda: six_fall(81000 / (98 * 1.08e7)), False, "times")):
            with self.subTest(shape=shape):
                req, names = make()
                composed = compose_all(req, [c["id"] for c in FN.candidates(req)[1]][:4])
                _, facts = ledger(req, composed, names)
                sec = next(x for x in composed["sections"] if x["id"] == "movers")
                d = composed["leaves"][sec["layer"]]
                note = (d.get("lines") or [d.get("omit")])[0]
                words = "".join(x.get("w", "") for x in note if isinstance(x, dict))
                self.assertEqual("却" in words, opp, words)
                q = PS.Req(req, FN); s_ = PS.totals_series(q); y0, y1 = FN.common_ends(s_)
                ch = {c: s_.panel[c][y1][0] - s_.panel[c][y0][0] for c in q.members}
                big = max(q.members, key=lambda c: (abs(ch[c]), c))   # the largest mover (findings.angle_movers)
                drawn = [r["label"][0]["name"] for side in ("up", "down") for r in d[side]["rows"]] if sec["layer"] == "winners_losers" else [r["code"] for r in d["rows"]]
                rest = sum(ch[c] for c in q.members if c not in drawn)
                self.assertEqual(rest * ch[big] < 0, opp)
                self.assertAlmostEqual(facts["mv_od"][0], abs(rest), places=3)   # the number the note prints: the left-out members' pooled change
                said = self.facts_said(note, facts)
                f = composed["facts"]
                if kind is None:
                    self.assertEqual(said, ["mv_on", "mv_od"])
                    self.assertFalse({"mv_os", "mv_ox"} & set(f))
                    continue
                self.assertEqual(said[:2], ["mv_on", "mv_od"])
                (k,) = said[2:]
                pool = sum(ch.values())
                if kind == "share":
                    self.assertEqual({x: f[k][x] for x in ("op", "a", "b", "fmt")}, {"op": "share", "a": "mv_od", "b": "mv_pd", "fmt": "pct"})
                    self.assertAlmostEqual(facts[k][0], abs(rest) / abs(pool), places=6)
                    self.assertTrue(rest * pool > 0 and rest * ch[big] > 0 and 0 < PS.pct_printed(facts[k][0]) < 100)
                    self.assertIn("占全部" + ("升" if rest > 0 else "降") + "幅", words)
                else:
                    self.assertEqual(f[k]["op"], "times")
                    self.assertEqual({f[k]["a"], f[k]["b"]}, {"mv_od", "mv_dbig" if ch[big] > 0 else "mv_dsz"})
                    self.assertAlmostEqual(facts[k][0], max(abs(rest), abs(ch[big])) / min(abs(rest), abs(ch[big])), places=6)
                    self.assertLessEqual(round(facts[k][0], 1), FN.TIMES_CAP)
                    self.assertIn(big, [x.get("name") for x in note if isinstance(x, dict)])   # the subject: the largest mover, by name
                self.assertNotRegex(words, r"因为|由于|导致|所以")


class ShortNotes(unittest.TestCase):
    """(12-05) The composition page's line under its chart is a short note the page-good check reads (a g[data-notes] group: a bold fact number,
    a comparison word, marked with its quotient): the places line of many members says the highest share as a multiple of the pooled one, the
    level line of a largest part above half says it as a multiple of the second; no multiple stands (a near-0 share, a ratio that prints 1.0)
    and the line stays plain, no number is made up; the lead never repeats a multiple the note says."""
    NOTE = re.compile(r'<g data-notes="cmp">(<text [^>]*data-cmp="times" data-a="fact:(\w+)" data-b="fact:(\w+)"[^>]*>.*?</text>)</g>', re.S)

    def notes(self, html):
        return [(re.sub(r"<[^>]+>", "", m[1]), m[2], m[3], m[1]) for m in self.NOTE.finditer(html)]

    def test_a_page_of_many_members_notes_the_highest_share_against_the_pooled_one(self):
        for shape, who in (("q3_run", "CY"), ("q3", "DK")):
            with self.subTest(shape=shape):
                req, composed, facts, bodies, html, h = page(self, shape)
                got = [n for n in self.notes(html) if "fact:so_places_px" in n[3]]
                self.assertEqual(len(got), 1, shape)
                text, a, b, raw = got[0]
                self.assertRegex(text, r"最高，达 \d+%，是合计占比 \d+% 的 [\d.]+ 倍")
                self.assertIn('data-src="fact:so_places_px"', raw)   # the multiple is a declared fact, printed with its source
                self.assertEqual(composed["facts"]["so_places_px"]["op"], "times")
                self.assertAlmostEqual(facts["so_places_px"][0], facts[a][0] / facts[b][0], places=6)
                self.assertGreater(round(facts["so_places_px"][0], 1), 1.0)
                lead = re.sub(r"<[^>]+>", "", re.search(r'<p class="dek">(.*?)</p>', html, re.S)[1])
                self.assertNotIn(text.rstrip("。"), lead)   # the lead's sentences are not the note again

    def test_a_page_of_one_member_notes_the_largest_part_against_the_second(self):
        for shape in ("q2_real", "q2"):
            with self.subTest(shape=shape):
                req, composed, facts, bodies, html, h = page(self, shape)
                got = [n for n in self.notes(html) if "fact:so_whole_k" in n[3]]
                self.assertEqual(len(got), 1, shape)
                text, a, b, raw = got[0]
                self.assertRegex(text, r"一项就占 \d+%，是第二位.+的 [\d.]+ 倍")
                self.assertIn('data-src="fact:so_whole_k"', raw)
                self.assertGreater(facts[a][0], facts[b][0])   # the larger share over the smaller: a ratio above 1
                self.assertAlmostEqual(facts["so_whole_k"][0], facts[a][0] / facts[b][0], places=6)
                self.assertNotIn("dek_k", composed["facts"])   # the lead keeps the year alone: the multiple is said once

    def test_no_multiple_stands_where_the_pooled_share_is_near_zero_or_the_second_part_is_empty(self):
        groups = [("fossil", ["C0000X0350-0370"]), ("renewable", ["RA000"]), ("nuclear", ["N900H"])]
        totals = {"CY": 5000, "DE": 500000, "FR": 500000, "SE": 150000}
        # the highest share far above a pooled share under SHARE_FLOOR: the plain contrast, no quotient declared or marked
        shares = {"CY": [0.9, 0.1, 0.0], "DE": [0.0005, 0.6, 0.3995], "FR": [0.0005, 0.3, 0.6995], "SE": [0.0005, 0.6, 0.3995]}
        q = PS.Req(request(groups, shares, totals), FN)
        sec = PS.places(q)
        self.assertLess(q.pool["fossil"], PS.SHARE_FLOOR)
        self.assertEqual(sec["so"], FN.T("story.parts.so_places_only", hi=sec["hi"], p="fossil", s=PS._key("sh", "fossil", sec["hi"]), t=PS._key("psh", "fossil")))
        self.assertIsNone(sec["so_cmp"]); self.assertNotIn("so_places_px", sec["facts"])
        # one member whose second part is near 0: no multiple of it (900 times says nothing), the plain largest-outweighs note
        q = PS.Req(request(groups, {"DE": [0.998, 0.0005, 0.0015]}, {"DE": 2500000}), FN)
        sec = PS.whole(q)
        self.assertEqual(sec["so"], FN.T("story.parts.so_whole_major", a="fossil", sa="sh_fossil_de"))
        self.assertIsNone(sec["so_cmp"]); self.assertNotIn("so_whole_k", sec["facts"])

    def test_a_multiple_that_prints_one_point_zero_makes_no_note(self):
        groups = [("fossil", ["C0000X0350-0370"]), ("renewable", ["RA000"]), ("nuclear", ["N900H"])]
        # the two parts' shares print alike (a ratio of 1.0): no "1.0 times" note is made up
        q = PS.Req(request(groups[:2], {"DE": [0.5001, 0.4999]}, {"DE": 2500000}), FN)
        sec = PS.whole(q)
        self.assertIsNone(sec["so"]); self.assertIsNone(sec["so_cmp"])
        self.assertNotIn("so_whole_k", sec["facts"])


class DisplayGroups(unittest.TestCase):
    """The numbers one sentence or one picture prints are one display group (findings with_groups), printed at one width: one number of
    places for the group (no 1,290,450 beside 1,290,450.3), no places when every number of it is whole; a group printed only by the words
    may take the ten-thousand or hundred-million word (each number with its unit beside it), a group a picture prints never does; and (12-06, legend census 2d) a page
    prints a unit at one magnitude (q3: 4,397 GWh beside 277 ten-thousand GWh was the fault), so the composition shapes here, whose pictures print
    the page's unit plain, print it plain in the words too."""

    def test_a_composition_page_prints_each_group_at_one_width(self):
        seen_units = 0
        for shape in ("q3", "q2", "six_years"):
            with self.subTest(shape=shape):
                req, composed, facts, bodies, html, _ = page(self, shape)
                rows = ledger(req, composed, SHAPE_OF[shape]()[1])[0]
                widths, in_svg = printed_widths(composed, html, rows)
                groups = {(f, q[f]["id"]): q[f]["big"] for q in composed["facts"].values() for f, _, _ in GROUP_SIDES if f in q}
                self.assertTrue(groups, shape)
                for gid, got in widths.items():
                    self.assertEqual(len({p for _, p, _ in got}), 1, (shape, gid, got))   # one number of places a group
                    if any("万" in u or "亿" in u for _, _, u in got): self.assertTrue(groups[gid], (shape, gid))
                # one unit, one magnitude a page: every printed unit's stem (the ten-thousand and hundred-million words taken off) at one prefix
                mags = {}
                for got in widths.values():
                    for _, _, u in got:
                        u = re.sub(r"\s+", "", u or "")
                        if not u: continue
                        mags.setdefault(u.lstrip("万亿"), set()).add(u[:1] if u[:1] in "万亿" else "")
                        seen_units += 1
                self.assertEqual({k: v for k, v in mags.items() if len(v) > 1}, {}, shape)
                # a picture's numbers are in no big group: a picture prints its numbers under a unit written apart
                self.assertFalse([d for d in in_svg if any(composed["facts"][d].get(f, {}).get("big") for f, _, _ in GROUP_SIDES)], shape)
                self.assertFalse([g for g, big in groups.items() if big and g[0] == "leaf_group"], shape)   # no group of the pictures is big
                # each fact in one unit on the page (next_ledger check_units_bound)
                self.assertEqual(units_bound(html, rows, composed["facts"]), {}, shape)
                sides_kept(self, html, shape)   # a sentence prints the words' width parts, a picture its own (next_facts GROUP_SIDES)
                no_false_precision(self, html, shape)   # whole from 100, one place at most under it (next_facts WHOLE_FROM)
                sums_kept(self, composed, rows, shape)   # a group's sums add up as printed (next_facts adds_up)
        self.assertGreater(seen_units, 0, "no shape printed a number with its unit")


class SetPiece(unittest.TestCase):
    """The set-piece (findings.SETPIECE flow, 11-29): one place's sources over its uses, where every row of the uses holds a source code of
    the level's parts (q2's real rows), draws the flow section as a sankey across the page (story.COLUMN_OPEN wide, its two columns
    SETPIECE_SANKEY_H tall, inside the sankey's knob ranges) right after the lead's section, in place of the uses' 100% bar; each node's
    printed value a fact of the rows its bands add up. A shape with no such rows (the test shape's uses at the source total alone) has no
    set-piece and keeps the bar; the run's readings (story.module_readings) count the large modules either way."""

    def test_the_flow_is_the_set_piece_on_the_real_rows_and_its_nodes_add_up(self):
        req, composed, facts, bodies, html, h = page(self, "q2_real")
        ids = [(s["id"], s["layer"], bool(s.get("setpiece"))) for s in composed["sections"]]
        self.assertEqual(ids, [("level", "part_whole", False), ("flow", "sankey", True), ("kinds", "rankbar", False)])
        self.assertEqual(FN.setpiece_readings(composed), ("flow", "sankey"))
        self.assertEqual({c["id"]: c["layer"] for c in FN.candidates(req)[1]}["flow"], "sankey")
        st = composed["style"]["sankey"]
        self.assertEqual((st["height"], st["width"], st["finding"]), (FN.SETPIECE_SANKEY_H, 1140, "none"))
        self.assertTrue(240 <= st["height"] <= 900 and 480 <= st["width"] <= 1400)   # the sankey's own knob ranges (sankey.py)
        sk = composed["leaves"]["sankey"]
        for side, nodes in (("source", ["fossil", "renewable", "other"]), ("target", ["FC_OTH_HH_E", "FC_TRA_E", "FC_IND_E"])):
            for code in nodes:
                key = sk["node_text"][code][len("fact:"):]
                flows = sum(float(r["value"]) for f in sk["flows"] if f[side] == code for r in req["rows"] if r["src"] == f["value"])
                self.assertAlmostEqual(facts[key][0], flows, places=3, msg=(side, code))
        other = sk["other_target"]
        merged = sum(float(r["value"]) for f in sk["flows"] if f["target"] in other["members"] for r in req["rows"] if r["src"] == f["value"])
        self.assertNotIn("value_text", other)   # its members' values print in the kinds' bars: it prints its name alone (whole from 100, below)
        self.assertAlmostEqual(facts["tp_rest"][0], merged, places=3)
        got = story.module_readings(html)
        self.assertEqual((got["setpiece"], got["large"]), ("flow", 1))
        sp = next(m for m in got["modules"] if m["id"] == "flow")
        self.assertEqual(sp["w"], story.COLUMN_OPEN); self.assertGreaterEqual(sp["h"], story.SETPIECE_H)
        self.assertEqual(len(re.findall(r'data-setpiece="sankey"', html)), 1)

    def test_the_flows_line_is_the_sankeys_own_note_at_the_two_largest_uses(self):
        """(11-29) The flow section's "so what" (the two largest uses' shares added, set against the rest) is the sankey's note: in its svg,
        in ink, marked data-part="note", a leader from the two largest uses' nodes (note_at) down to it, said once on the page; the page's
        annotation rule (PAGE_RULES) passes the sankey by it (before: a grey line under the marks, no note: by "")."""
        req, composed, facts, bodies, html, h = page(self, "q2_real")
        sk = composed["leaves"]["sankey"]
        self.assertEqual(sk["note_at"], ["FC_OTH_HH_E", "FC_TRA_E"])
        notes = [ln for ln in sk["lines"] if K.is_note(ln)]
        self.assertEqual(len(notes), 1)
        g = re.search(r'<g data-part="note"><path d="([^"]+)"[^>]*/>(<text [^>]*fill="var\(--t-title\)".*?</text>)</g>', bodies["sankey"])
        self.assertTrue(g)
        said = re.sub(r"<[^>]+>", "", g[2])
        self.assertIn("超过其余去向之和", said)
        self.assertEqual(re.sub(r"<[^>]+>", "", html).count(said), 1)   # once on the page
        self.assertEqual(len(re.findall(r"M[0-9.]+,([0-9.]+) L[0-9.]+,\1 ", g[1])), 2)
        for code in sk["note_at"]: self.assertIn(code, sk["node_text"])
        if RULES:   # the page to a scratch folder (PARTS_DIR when set, for a screenshot), never into the repo
            with tempfile.TemporaryDirectory() as tmp:
                path = os.path.join(os.environ.get("PARTS_DIR") or tmp, "q2_real_note.html")
                with open(path, "w", encoding="utf-8") as fh: fh.write(html)
                got = json.loads(subprocess.run([sys.executable, "-I", RULES, path], capture_output=True, text=True, check=True).stdout)
            self.assertEqual({c["chart"]: c["result"] for c in got["annotation"]["per_chart"]}.get("sankey"), "pass", got["annotation"])

    def test_the_set_piece_prints_a_number_as_the_bars_do_whole_from_100(self):
        """(11-29) The sankey and the kinds' bars print the same uses' values in one display group (one number, one way); the sankey's merged
        node printed its sum (27,399) beside the bars' members (23,801 + 3,520 + 60 + 17 = 27,398), which layer 1's rule (a group whole from
        100 only where its sums add up printed whole) answered with one place on the whole group and every group sharing a number with it
        (52,455.8 on every picture and in the words). Where the page's other pictures print each merged use's value, the merged node prints
        no amount but its share of the uses (q2 1129: "Commercial and public services etc. has no value label"; a share prints in no width group): each value prints
        the same in both pictures, and no number of 100 or more on the page has a decimal."""
        req, composed, facts, bodies, html, h = page(self, "q2_real")
        other = composed["leaves"]["sankey"]["other_target"]
        self.assertNotIn("value_text", other)
        self.assertEqual(other["share_text"], "fact:tsh_rest")
        self.assertRegex(bodies["sankey"], r'<tspan font-weight="700"><tspan data-src="name:zh_names:nrg_bal:FC_OTH_CP_E">商业公服</tspan>等</tspan> 占 <tspan data-src="fact:tsh_rest[^"]*">\d+%</tspan></text>')
        printed = lambda body, k: sorted(set(re.findall(r'data-src="fact:%s(?:\.[a-z]+)?">([^<]*)<' % re.escape(k), body)))
        both = [k for k in (n[len("fact:"):] for c, n in composed["leaves"]["sankey"]["node_text"].items()) if printed(bodies["rankbar"], k)]
        self.assertEqual(len(both), 3, both)   # the three uses the sankey draws as nodes, ranked in the bars too
        for k in both:
            self.assertEqual([t.split(" ")[0] for t in printed(bodies["sankey"], k)], printed(bodies["rankbar"], k), k)
        text = re.sub(r"<[^>]+>", " ", re.sub(r"<style.*?</style>|<script.*?</script>", "", html, flags=re.S | re.I))
        self.assertEqual(re.findall(r"(?<![\d.,])((?:\d{1,3}(?:,\d{3})+|\d{3,})\.\d+)", text), [])

    def test_every_band_between_drawn_nodes_says_its_share_of_its_source_at_its_destination(self):
        """q2 1129 (image review: "crossing pale grey ribbons carry bare percentages with no destination", "which grey ribbon goes where"):
        the set-piece declares, for each band between two drawn nodes, the band's amount (its source part's codes into its use's, a fact
        that does not print) and its share of the source node (fs_<part>); the sankey prints the share inside the band at its destination
        end, naming its source ("41% of fossil energy"), where the band is thick enough; every band is opaque in its source's tone, and every
        node carries a number. Two shapes: a q2 run's real rows with the test's names and with the names as layer 1 gives them."""
        for shape in ("q2_real", "q2_real_named"):
            req, composed, facts, bodies, html, h = page(self, shape)
            sk, svg = composed["leaves"]["sankey"], bodies["sankey"]
            merged = set((sk.get("other_target") or {}).get("members") or []) | set((sk.get("other_source") or {}).get("members") or [])
            bands = {(r["source"], r["target"]) for r in sk["flows"] if r["source"] not in merged and r["target"] not in merged}
            self.assertEqual(set(sk["flow_share"]), {f"{a}>{b}" for a, b in bands}, shape)
            for key, src in sk["flow_share"].items():
                q = composed["facts"][src[len("fact:"):]]
                self.assertEqual((q["op"], q["b"]), ("share", f"fs_{key.split('>')[0].lower()}"), (shape, key))
            for p in {k.split(">")[0] for k in sk["flow_share"]}:   # a source's bands add up to its node's value at most (the merged use's band apart)
                got = sum(facts[composed["facts"][v[len("fact:"):]]["a"]][0] for k, v in sk["flow_share"].items() if k.split(">")[0] == p)
                self.assertLessEqual(got, facts[f"fs_{p.lower()}"][0] * (1 + 1e-9), (shape, p))
            labels = [re.sub(r"<[^>]+>", "", m) for m in re.findall(r'<text [^>]*text-anchor="end"[^>]*>(占(?:(?!</text>).)*)</text>', svg)]
            self.assertGreaterEqual(len(labels), 3, (shape, labels))
            self.assertTrue(all(re.fullmatch(r"占\S+的 \d+%", t) for t in labels), labels)
            self.assertFalse(re.findall(r'<path [^>]*fill-opacity[^>]*data-flow=', svg), shape)   # opaque bands
            nodes = [re.sub(r"<[^>]+>", "", m) for m in re.findall(r'<text [^>]*text-anchor="(?:start|end)"[^>]*>(<tspan font-weight="700">.*?)</text>', svg)]
            self.assertTrue(nodes and all(re.search(r"\d", t) for t in nodes), (shape, nodes))
            # a catch-all source part (PS.GENERIC) is handed as rest_source, and its bands say the other sources' share (q2 1129: "of Other")
            gen = [p for p in {r["source"] for r in sk["flows"]} if p in PS.GENERIC and p not in merged]
            self.assertEqual(sk.get("rest_source", []), gen, shape)
            if gen: self.assertTrue(any(t.startswith(FN.WD.WORDS["sankey.share.of_rest"].split("{")[0]) for t in labels), (shape, labels))
            self.assertFalse([t for t in labels if t.startswith("占其他的")], (shape, labels))
            # the uses' rounding line (two whole percents beside a sum they do not add up to: 30% + 28% and 57% here) prints under the
            # sankey once, as the uses bar would have printed it (q2 1129: the set-piece dropped it)
            rounded = FN.WD.WORDS["story.parts.rounded"]
            if shape == "q2_real_named": self.assertIn("footnote", sk, shape)
            sec_html = re.search(r'<section [^>]*data-id="flow".*?</section>', html, flags=re.S).group(0)   # words alone go over the picture
            self.assertEqual(re.sub(r"<[^>]+>", "", sec_html).count(rounded), 1 if sk.get("footnote") else 0, shape)

    def test_a_merged_nodes_members_line_opens_on_that_nodes_own_label(self):
        """(11-29) The line under the sankey listing a merged node's members opens on that node's own label ("Commercial and public services etc. include:"), never on a
        word of its own: "Other includes:" read as the left column's node "Other" (a source part named so). Likewise a bar's residual footnote opens
        on the residual's label. No such line names a group by a label another node of the picture carries."""
        req, composed, facts, bodies, html, h = page(self, "q2_real")
        sk = composed["leaves"]["sankey"]
        other = sk["other_target"]
        self.assertEqual(other["members_head"][:len(other["name"])], other["name"])
        text = lambda m: re.sub(r"<[^>]+>", "", m)
        labels = {side: [text(m) for m in re.findall(r'<text [^>]*text-anchor="%s"[^>]*><tspan font-weight="700">((?:<tspan[^>]*>[^<]*</tspan>|[^<])*)</tspan>' % a, bodies["sankey"])]
                  for side, a in (("source", "end"), ("target", "start"))}
        self.assertIn("其他", labels["source"])   # the source part the old word read as
        heads = [text(m).split("包括：")[0] for m in re.findall(r"<text [^>]*>(.*?)</text>", bodies["sankey"]) if "包括：" in text(m)]
        self.assertEqual(heads, ["商业公服等"])
        self.assertIn(heads[0], labels["target"])
        self.assertNotIn(heads[0], labels["source"])
        # the uses' 100% bar of the test shape (no set-piece): its residual footnote opens on the residual's label
        req, composed, facts, bodies, html, h = page(self, "q2")
        bar = composed["leaves"]["stacked100"]
        self.assertEqual(bar["footnote"][:len(bar["rest"]["label"])], bar["rest"]["label"])
        self.assertNotIn("其他：", text(html))

    def test_a_shape_with_no_source_codes_in_its_uses_rows_keeps_the_bar_and_has_no_set_piece(self):
        for shape in ("q2", "q3"):
            with self.subTest(shape=shape):
                req, composed, facts, bodies, html, h = page(self, shape)
                self.assertEqual(FN.setpiece_readings(composed), (None, None))
                self.assertNotIn("sankey", composed["leaves"])
                got = story.module_readings(html)
                self.assertEqual((got["setpiece"], got["large"]), (None, 0))
                self.assertNotIn("data-setpiece", html)
        self.assertEqual({c["id"]: c["layer"] for c in PS.candidates(q2()[0], FN)[1]}["flow"], "stacked100")
        q = PS.Req(q2()[0], FN)
        fl, _ = PS.flow(q)
        self.assertRegex(PS.flow_sankey(q, fl)[1], r"holds the siec code TOTAL, which no source part holds")


class SizeLineSaysTheLeafsReason(unittest.TestCase):
    """The size line of a composition page (run.story_size): a section's leaf whose text runs out of its picture refuses the size line in
    its own words, naming its layer, with no height (never the frame height SECTION_MAX_H); layer 1 stops there (next_leaf), and the
    child answers the next line. The same page as composed tells its size."""

    def test_a_leaf_out_of_its_picture_refuses_the_size_line_naming_its_layer(self):
        import story
        long_words = [{"w": "这一行单位写得比整幅图还要长" * 12}]
        for shape in ("q3", "six"):
            for leaf in ("stacked100", "part_whole"):
                with self.subTest(shape=shape, leaf=leaf):
                    req, names = SHAPE_OF[shape]()
                    composed = compose_all(req, [c["id"] for c in FN.candidates(req)[1]][:4])
                    as_composed, _, _ = story_line(req, json.loads(json.dumps(composed)), names)
                    composed["leaves"][leaf]["unit"] = composed["leaves"][leaf]["unit"] + long_words
                    line, _, _ = story_line(req, composed, names)
                    go = lambda ls: [json.loads(x) for x in subprocess.run([sys.executable, "-I", "-B", run.__file__], input="\n".join(ls) + "\n",
                                                                           capture_output=True, text=True, timeout=120, check=True).stdout.splitlines()]
                    got = go([line(phase="size"), line(layer=leaf)])
                    self.assertEqual(len(got), 2, got)   # the child is alive after the refusal
                    self.assertEqual(list(got[0]), ["refused"], got[0])   # no w, no h
                    self.assertRegex(got[0]["refused"][0], r"^size: %s: unit: the text leaves the \d+x\d+ picture$" % leaf)
                    self.assertEqual(got[1]["refused"], [got[0]["refused"][0][len("size: "):]])   # the reason its own layer line gives
                    ok = go([as_composed(phase="size")])[0]   # the page as composed lays out (a child takes its panel from its first line)
                    self.assertEqual(set(ok), {"w", "h"}, ok)
                    self.assertNotEqual(ok["h"], story.SECTION_MAX_H)


if __name__ == "__main__":
    unittest.main()
