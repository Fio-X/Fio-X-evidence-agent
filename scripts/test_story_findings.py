"""Self-test of the story findings node (runtime/leaves_py/findings.py) on two data shapes with test-only values and names:
  - an EU shape: a share in percent, the whole (EU27_2020) and eight members 2005-2024, a target of 42.5 in 2030 above every
    pace: all four angles stand, the path finds even the best year short;
  - a World Bank shape: six economies' tonnes per head 2010-2022 (iso3 codes, no whole, no target): the path and the need
    are dropped with why, the spread and the ends stand.
  - the chain angle (event_chain): the EU shape with three companion tables (a flow in bars, a price level in a line, a second
    flow) shares six years with the whole and the year the whole moved most (2020) is shaded across them; with one companion
    table, none, or no whole the angle is dropped with its why (a chain needs two tables and a whole).
Then each shape's picks are composed and every layer drawn by its own leaf over a ledger this test works out the way
next_facts does for the ops the node declares (value, per_year, line_at, step_max, reach_year, minus, times, group_change),
so a declared key the leaf reads and the facts lack, or a data shape the leaf refuses, fails here. Also: a pick that is no
candidate, one picked twice, a request with no format or a digit in its words is refused; candidates are ranked by score.
Run: python3 -I -B scripts/test_story_findings.py"""
import html
import json
import math
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)  # a sibling test (python -I leaves the script's folder off the path)
import bake  # noqa: E402
import findings as FN  # noqa: E402

# Every shape below but the single-column story's own keeps its arcs: a panel of eight members or more, no target, would be the column now however many
# periods it has (findings.column_order), so the arcs' tests turn the column off (a field of this many members) and SingleColumnStory turns it on.
COLUMN_MEMBERS_ON = FN.COLUMN_MEMBERS
FN.COLUMN_MEMBERS = 10 ** 6
# (12-07) a column page's own sections are judged here; the more sections of a short column (findings.column_extra) in test_column_extra.py
COLUMN_MIN_SECTIONS_ON = FN.COLUMN_MIN_SECTIONS
FN.COLUMN_MIN_SECTIONS = 0
import geo  # noqa: E402
import member_map  # noqa: E402
import run  # noqa: E402
import story  # noqa: E402
import wbkit as K  # noqa: E402
import palette as PAL  # noqa: E402

SHAPES = os.path.join(HERE, "..", "runtime", "pi", "assets", "naturalearth-admin0-50m.geojson")

# Layer 1's panel checks (next_leaf take/faults: a text outside the panel, over another text, on a line, a report that is not the
# svg's texts) and the floors it holds the bake's type measurement to (next_run page_checks), ported to Python outside the repo:
# OFFLINE_CHECKS names the folder holding offline_checks.py; unset, the replies are not run through them here (only the binary does).
OC = None
if os.environ.get("OFFLINE_CHECKS"):
    sys.path.insert(0, os.environ["OFFLINE_CHECKS"])
    import offline_checks as OC  # noqa: E402


def panel_faults(layers, got):
    """What layer 1 refuses in a panel's replies (`got`: the size reply, then one per layer, in `layers`' order), as the binary says it."""
    if OC is None or not got or "w" not in got[0]: return []
    panel, w, h = OC.Panel(), float(got[0]["w"]), float(got[0]["h"])
    for i, (n, r) in enumerate(zip(layers, got[1:])):
        try: OC.take(panel, w, h, n, i == 0, r)
        except OC.LeafRefused as e: return e.why
    return []


def type_faults(measured):
    """The bake's type measurement held to layer 1's floors (type_size, text_contrast); none checked without OFFLINE_CHECKS."""
    return [] if OC is None else OC.type_floors(measured)
geo.NE = SHAPES  # the map leaf reads the countries' outlines from the request's shapes file

FMT_DEFS = {"x": {"scale": 1, "dec": 1, "suffix": ""}, "yr": {"scale": 1, "dec": 0, "suffix": ""},
            "times": {"scale": 1, "dec": 1, "suffix": ""}}
FMTS = {"value": "x", "year": "yr", "times": "times"}

EU_WHOLE = [10.2, 10.8, 11.7, 12.6, 13.9, 14.4, 14.5, 15.7, 16.7, 17.5, 17.8, 18.0, 18.4, 18.9, 19.9, 22.0, 21.9, 23.0, 24.1, 24.6]
# eight members: start level and pace a year (two fall)
EU_MEMBERS = {"SE": (40.0, 0.9), "FI": (28.0, 0.8), "AT": (24.0, 0.5), "DE": (7.0, 0.8), "FR": (9.5, 0.6), "PL": (7.0, 0.5),
              "NL": (2.5, 0.85), "MT": (6.0, -0.1), "LU": (5.0, -0.05)}
EU_NAMES = {"EU27_2020": "欧盟", "SE": "瑞典", "FI": "芬兰", "AT": "奥地利", "DE": "德国", "FR": "法国", "PL": "波兰",
            "NL": "荷兰", "MT": "马耳他", "LU": "卢森堡"}
WB = {"USA": (17.0, -0.3), "DEU": (9.5, -0.2), "CHN": (6.5, 0.15), "IND": (1.4, 0.06), "BRA": (2.2, 0.01), "ZAF": (8.8, -0.15)}
WB_NAMES = {"USA": "美国", "DEU": "德国", "CHN": "中国", "IND": "印度", "BRA": "巴西", "ZAF": "南非"}


def row(table, dims, code_dim, code, y, v):
    return {"src": f"series:{table}/{code}:{y}:OBS_VALUE", "table": table, "dims": {**dims, code_dim: code}, "time": str(y),
            "value": round(v, 3)}


def eu_request():
    t, fixed = "nrg_ind_ren", {"nrg_bal": "REN"}
    rows = [row(t, fixed, "geo", "EU27_2020", 2005 + i, v) for i, v in enumerate(EU_WHOLE)]
    for c, (a, p) in EU_MEMBERS.items():
        rows += [row(t, fixed, "geo", c, y, a + p * (y - 2005) + 0.3 * math.sin(y)) for y in range(2005, 2025)]
    rows.append({"src": "target:eu_res_2030", "table": "targets", "dims": {"geo": "EU27_2020", "target": "res_share"},
                 "time": "2030", "value": 42.5})
    return {"rows": rows, "main": {"table": t, "by": "geo", "whole": "EU27_2020", "filter": fixed,
                                   "members": [c for c in EU_MEMBERS]},
            "target": {"table": "targets", "filter": {"geo": "EU27_2020", "target": "res_share"}, "time": "2030"},
            "fmts": FMTS, "fmt_defs": FMT_DEFS, "words": {"measure": "可再生能源占比", "unit": "占最终能源消费的百分比"}}, EU_NAMES


def eu_chain_request():
    """The EU shape with three companion tables over 2019-2024 (the whole's biggest step is 2020: 19.9 -> 22.0)."""
    req, names = eu_request()
    ys = range(2019, 2025)
    rows = list(req["rows"])
    chain = []
    for table, dims, vals, words, kind in (
            ("nrg_ti_gas", {"partner": "RU"}, [166, 152, 150, 80, 43, 52], ("来自俄罗斯的天然气进口", "十亿立方米／年"), None),
            ("nrg_pc_204", {"price": "HH"}, [0.216, 0.213, 0.237, 0.284, 0.289, 0.288], ("家庭电价", "欧元／千瓦时"), "stock"),
            ("nrg_inf_epcrw", {"tech": "PV"}, [16, 19, 28, 40, 56, 65], ("光伏新增装机", "吉瓦／年"), None)):
        rows += [{"src": f"series:{table}/{'.'.join(dims.values())}:{y}:OBS_VALUE", "table": table, "dims": dims, "time": str(y), "value": v}
                 for y, v in zip(ys, vals)]
        chain.append({"table": table, "filter": dims, "words": {"measure": words[0], "unit": words[1]}, **({"kind": kind} if kind else {})})
    # the formats a chain item with no "fmt" takes by size: three a table, the unit suffix the flow gives (none here)
    fmts = {f"{c['table']}_d{d}": {"scale": 1, "dec": d, "suffix": ""} for c in chain for d in (0, 1, 2)}
    return {**req, "rows": rows, "chain": chain, "chain_fmts": fmts}, names


def wb_request():
    t = "EN.GHG.CO2.PC.CE.AR5"
    # the knowledge group gives a value as the source's decimal text: this shape's rows hold it so
    rows = [{**row(t, {}, "country", c, y, a + p * (y - 2010)), "value": f"{a + p * (y - 2010):.2f}"} for c, (a, p) in WB.items()
            for y in range(2010, 2023)]
    return {"rows": rows, "main": {"table": t, "by": "country"}, "fmts": FMTS, "fmt_defs": FMT_DEFS,
            "words": {"measure": "人均二氧化碳排放", "unit": "吨／人"}}, WB_NAMES


# ---------------------------------------------------------------- the three data-representation angles (movers, overtake, tiles)

EU27 = {  # test-only: a share in percent at 2005 and at 2024 (a bumpy path between), not data
    "SE": (40.5, 66.0), "LV": (32.3, 43.0), "FI": (28.9, 52.0), "AT": (24.0, 40.0), "PT": (19.5, 35.0), "DK": (16.0, 45.0), "EE": (17.5, 41.0),
    "LT": (17.0, 31.0), "HR": (23.0, 31.0), "SI": (16.0, 26.0), "RO": (17.0, 24.0), "ES": (8.0, 25.0), "FR": (9.5, 24.0), "EL": (7.0, 24.0),
    "BG": (9.5, 20.0), "DE": (7.0, 22.0), "IT": (7.5, 20.0), "SK": (6.0, 17.0), "PL": (7.0, 17.0), "CZ": (6.0, 18.0), "HU": (6.5, 16.0),
    "BE": (2.5, 14.0), "IE": (3.0, 17.0), "CY": (3.0, 20.0), "LU": (1.5, 12.0), "MT": (0.2, 15.0), "NL": (2.5, 17.0)}
EU27_NAMES = {"EU27_2020": "欧盟", "SE": "瑞典", "LV": "拉脱维亚", "FI": "芬兰", "AT": "奥地利", "PT": "葡萄牙", "DK": "丹麦", "EE": "爱沙尼亚", "LT": "立陶宛",
              "HR": "克罗地亚", "SI": "斯洛文尼亚", "RO": "罗马尼亚", "ES": "西班牙", "FR": "法国", "EL": "希腊", "BG": "保加利亚", "DE": "德国", "IT": "意大利",
              "SK": "斯洛伐克", "PL": "波兰", "CZ": "捷克", "HU": "匈牙利", "BE": "比利时", "IE": "爱尔兰", "CY": "塞浦路斯", "LU": "卢森堡", "MT": "马耳他", "NL": "荷兰"}
WB12 = {"USA": (19.5, 14.0), "DEU": (10.1, 7.6), "CHN": (5.0, 8.0), "IND": (1.1, 2.0), "BRA": (1.9, 2.3), "ZAF": (8.0, 6.7), "JPN": (9.8, 8.0),
        "AUS": (18.0, 14.5), "CAN": (17.5, 14.0), "FRA": (6.4, 4.4), "GBR": (8.8, 4.5), "IDN": (1.4, 2.8)}
WB12_NAMES = {"USA": "美国", "DEU": "德国", "CHN": "中国", "IND": "印度", "BRA": "巴西", "ZAF": "南非", "JPN": "日本", "AUS": "澳大利亚", "CAN": "加拿大",
              "FRA": "法国", "GBR": "英国", "IDN": "印度尼西亚"}


def eu27_request(members=None):
    """Twenty-seven members and the whole, 2005-2024, with the whole's target and the members' points."""
    import test_leaves_member_map as MM
    members = members or EU27
    t, fixed = "nrg_ind_ren", {"nrg_bal": "REN"}
    rows = [row(t, fixed, "geo", "EU27_2020", 2005 + i, 10.2 + (24.6 - 10.2) * i / 19) for i in range(20)]
    for c, (a, b) in members.items():
        rows += [row(t, fixed, "geo", c, y, a + (b - a) * (y - 2005) / 19 + 0.6 * math.sin((y - 2005) * 1.7 + len(c) * ord(c[0]))) for y in range(2005, 2025)]
    rows.append({"src": "target:eu_res_2030", "table": "targets", "dims": {"geo": "EU27_2020", "target": "res_share"}, "time": "2030", "value": 42.5})
    return {"rows": rows, "main": {"table": t, "by": "geo", "whole": "EU27_2020", "filter": fixed, "members": list(members)},
            "target": {"table": "targets", "filter": {"geo": "EU27_2020", "target": "res_share"}, "time": "2030"},
            "fmts": FMTS, "fmt_defs": FMT_DEFS, "words": {"measure": "可再生能源占比", "unit": "占最终能源消费的百分比"},
            "points": {c: list(geo.PT[c]) if c in geo.PT else [0.0, 0.0] for c in members}}, EU27_NAMES


def wb12_request():
    """Twelve economies, 2010-2022, no whole and no target, with the economies' points."""
    import test_leaves_member_map as MM
    t = "EN.GHG.CO2.PC.CE.AR5"
    rows = []
    for c, (a, b) in WB12.items():
        for y in range(2010, 2023):
            v = a + (b - a) * (y - 2010) / 12 + 0.15 * math.sin((y - 2010) * 2.1 + ord(c[1]))
            rows.append({**row(t, {}, "country", c, y, v), "value": f"{v:.2f}"})
    return {"rows": rows, "main": {"table": t, "by": "country"}, "fmts": FMTS, "fmt_defs": FMT_DEFS,
            "words": {"measure": "人均二氧化碳排放", "unit": "吨／人"}, "points": MM.attribute_points(list(WB12))}, WB12_NAMES


# ---------------------------------------------------------------- facts as next_facts works them out (the ops used here)

def compute(facts, rows, members):
    out = {}
    rows = [{**r, "value": float(r["value"])} for r in rows]

    def sel(q):
        return [r for r in rows if r["table"] == q["table"] and all(r["dims"].get(k) == (v if isinstance(v, str) else r["dims"].get(k))
                                                                     and (not isinstance(v, list) or r["dims"].get(k) in v)
                                                                     for k, v in (q.get("filter") or {}).items())]

    def get(k):
        if k in out: return out[k]
        q = facts[k]; op = q.get("op", "value"); f = {"fmt": q["fmt"]}
        if op == "value":
            at = [r for r in sel(q) if r["time"] == q["time"]]
            assert at, f"{k}: no row at {q['time']}"
            f.update(v=sum(r["value"] for r in at), t=q["time"])
        elif op in ("per_year", "cagr"):
            a, b = get(q["a"]), get(q["b"]); n = int(a["t"]) - int(b["t"]); assert n > 0, k
            f.update(v=(a["v"] - b["v"]) / n)
        elif op == "line_at":
            s, r = get(q["start"]), get(q["rate"])
            f.update(v=s["v"] + r["v"] * (int(q["at"]) - int(s["t"])), t=q["at"])
        elif op == "step_max":
            ser = sorted((r["time"], r["value"]) for r in sel(q) if q.get("from", "") <= r["time"] <= q.get("to", "9999"))
            steps = [(ser[i][1] - ser[i - 1][1], ser[i][0]) for i in range(1, len(ser)) if int(ser[i][0]) == int(ser[i - 1][0]) + 1]
            best = max(steps, key=lambda s: s[0]); f.update(v=best[0], t=best[1])
        elif op == "reach_year":
            s, r, g = get(q["start"]), get(q["rate"]), get(q["target"]); assert r["v"] > 0, k
            f.update(v=int(s["t"]) + math.ceil((g["v"] - s["v"]) / r["v"]))
        elif op in ("minus", "times", "plus", "share"):   # share and times: a over b alike (next_facts), the small multiples' index a share
            a, b = get(q["a"]), get(q["b"])
            f.update(v={"minus": a["v"] - b["v"], "plus": a["v"] + b["v"]}.get(op) if op not in ("times", "share") else a["v"] / b["v"])
        elif op == "position":
            rs = sel(q)
            at = {}
            for r in rs:
                if r["time"] == q["time"]: at[r["dims"][q["by"]]] = at.get(r["dims"][q["by"]], 0) + r["value"]
            f.update(v=1 + sum(1 for v in at.values() if v > at[q["code"]]))
        elif op == "mean":
            at = [r for r in sel(q) if r["time"].startswith(q["within"])]
            assert at, f"{k}: no row within {q['within']}"
            f.update(v=sum(r["value"] for r in at) / len(at), t=q.get("time"))
        elif op == "n":
            f.update(v=len({r["dims"][q["by"]] for r in sel(q) if r["time"] == q["time"]}))
        elif op == "count":   # under a line (below, no b): each member's own value of a at the time under it; every member needs its row
            assert "below" in q and "b" not in q, k
            at = {r["dims"][q["by"]]: r["value"] for r in sel(q["a"]) if r["time"] == q["time"]}
            assert all(c in at for c in members), f"{k}: a member has no row of a"
            f.update(v=sum(1 for c in members if at[c] < q["below"]))
        elif op == "group_change":
            rs = sel(q)
            val = lambda c, t: sum(r["value"] for r in rs if r["dims"][q["by"]] == c and r["time"] == t)
            ranked = sorted(members, key=lambda c: -val(c, q["from"]))
            grp = ranked[:q["k"]] if q["part"] == "top" else ranked[::-1][:q["k"]]
            f.update(v=sum(val(c, q["to"]) - val(c, q["from"]) for c in grp) / q["k"])
        elif op == "last":   # next_facts: each period's total over the rows within from..to, the last period's
            ser = {}
            for r in sel(q):
                if q.get("from", "") <= r["time"] <= q.get("to", "9999"): ser[r["time"]] = ser.get(r["time"], 0) + r["value"]
            assert ser, f"{k}: no row from {q.get('from')} to {q.get('to')}"
            t = max(ser); f.update(v=ser[t], t=t)
        else:
            raise AssertionError(f"{k}: the test knows no op {op}")
        out[k] = f
        return f

    for k in facts: get(k)
    return out


# next_facts width_parts, mirrored for the offline pages (the large-number units as next_facts BIG_UNITS, MAGNITUDE_WORDS and SI_PREFIXED
# give them: WidthParts reads them from the Rust source and holds the two equal)
BIG_UNITS = [("亿", 1e8, 1e8, 2), ("万", 1e4, 1e5, 1)]
MAGNITUDE_WORDS = "十百千万亿"
SI_PREFIXED = ("千克", "千米", "千瓦", "千焦", "千卡")


def big_suffix(suffix, word):
    """next_facts big_suffix: a format's suffix in a large-number unit, or None."""
    w = suffix.strip()
    if "%" in w or "\uff05" in w or "百分点" in w: return None
    if w and not any(ch.isalnum() for ch in w): return None
    if w[:1] in MAGNITUDE_WORDS and w and not w.startswith(SI_PREFIXED): return None
    return f" {word}{w}"


GROUP_SIDES = (("group", ".w", ".wu"), ("leaf_group", ".p", ".pu"))   # next_facts GROUP_SIDES: the words', then the pictures'
WHOLE_FROM, FEW_PLACES = 100.0, 1   # next_facts: a display group (the words' or a picture's) whole from 100, at most one place under it


def tick_texts(v, d):
    """next_facts ticks' texts for an axis to v in the format d: each tick at the places its step needs (none from a step of 1 up in the
    printed unit, one for 0.1 to 0.5, ...), never more than the format's."""
    ts = FN.ticks(v, d)
    target = v * d["scale"] / 3.0
    step = ts[0] * d["scale"]
    places = d["dec"] if step < 10.0 ** -d["dec"] * (1 + 1e-9) else min(max(0, -math.floor(math.log10(target))), d["dec"])
    return [f"{t * d['scale']:,.{places}f}" for t in ts]


def query_of(decl, k):
    """next_facts adds_up's query: a fact's own, or a family member's (its family's at its code on the family's each dimension)."""
    if k in decl: return decl[k]
    fam, _, code = k.rpartition(".")
    q = decl.get(fam)
    if not isinstance(q, dict) or not isinstance(q.get("each"), str): return {}
    return {**{kk: v for kk, v in q.items() if kk != "each"}, "filter": {**q.get("filter", {}), q["each"]: code}}


def adds_up(decl, ms, step):
    """next_facts adds_up: whether the group's sums add up printed whole (a plus or a minus of two members; a value over a list of codes and
    the members over its parts, a family's members included; a list holding a total row, and an aggregate row of one code, no sum)."""
    keys = {k: (f, d) for k, f, d in ms}
    at = lambda k: round(keys[k][0]["v"] * keys[k][1]["scale"] / step) if k in keys else None
    codes = lambda v: [v] if isinstance(v, str) else list(v) if isinstance(v, list) else None
    value = lambda q: isinstance(q, dict) and q.get("op", "value") == "value" and "each" not in q
    for k, f, d in ms:
        q = query_of(decl, k)
        if q.get("op") in ("plus", "minus") and at(q.get("a")) is not None and at(q.get("b")) is not None:
            a, b, r = at(q["a"]), at(q["b"]), at(k)
            if (q["op"] == "plus" and a + b != r) or (q["op"] == "minus" and b + r != a): return False
        if not value(q) or not isinstance(q.get("filter"), dict): continue
        for dim, lst in q["filter"].items():
            allc = codes(lst)
            if not allc or len(allc) < 2 or "TOTAL" in allc: continue
            got, total, parts = [], 0, 0
            for p, _, _ in ms:
                pq = query_of(decl, p)
                if p == k or not value(pq) or not isinstance(pq.get("filter"), dict): continue
                fp = pq["filter"]
                if pq.get("table") != q.get("table") or pq.get("time") != q.get("time") or len(fp) != len(q["filter"]) or any(kk != dim and fp.get(kk) != vv for kk, vv in q["filter"].items()): continue
                pc = codes(fp.get(dim))
                if pc and all(c in allc for c in pc): got += pc; total += at(p); parts += 1
            if parts >= 2 and sorted(got) == sorted(allc) and at(k) != total: return False
    return True


def width_rows(decl, facts, defs):
    """next_facts width_parts over the facts recomputed here: each display group's width (one unit and one number of places for the
    group) on each side apart, as fact:<k>.w and fact:<k>.wu entries (the words'; .p and .pu the pictures') for the facts it prints
    otherwise than their .n."""
    groups = {}
    for k, f in facts.items():
        if f["fmt"] in ("pct", "n", "x"): continue
        q = decl.get(k) if k in decl else decl.get(k.rsplit(".", 1)[0], {}) if "." in k else {}
        for side, (field, bare, unit) in enumerate(GROUP_SIDES):
            g = (q or {}).get(field)
            if g: groups.setdefault((side, g["id"]), (g["big"], []))[1].append((k, f, defs(f["fmt"])))
    whole = lambda x: math.isfinite(x) and abs(x - round(x)) <= 1e-9 * max(1.0, abs(x))
    rows, plans = [], {}
    for g, (big, ms) in groups.items():
        unit = next((u for u in BIG_UNITS if big and all(big_suffix(d["suffix"], u[0]) is not None and abs(f["v"] * d["scale"]) >= u[2]
                                                          for _, f, d in ms)), None)
        step = unit[1] if unit else 1
        all_whole = all(whole(f["v"] * (d["scale"] / step)) for _, f, d in ms)
        largest = max((abs(f["v"] * d["scale"] / step) for _, f, d in ms if math.isfinite(f["v"])), default=0.0)
        plans[g] = [unit, all_whole or (largest >= WHOLE_FROM and adds_up(decl, ms, step))]
    # one fact, one written form: a fact in a group on each side prints at the larger of the two groups' places, and so every fact of both
    changed = True
    while changed:
        changed = False
        for g, (_, ms) in groups.items():
            for h, (_, ns) in groups.items():
                if plans[g][1] and not plans[h][1] and {k for k, _, _ in ms} & {k for k, _, _ in ns}: plans[g][1] = False; changed = True
    for (side, gid), (big, ms) in groups.items():
        _, bare, with_unit = GROUP_SIDES[side]
        unit, whole_width = plans[(side, gid)]
        step = unit[1] if unit else 1
        for k, f, d in ms:
            own = unit[3] if unit else d["dec"]
            places = 0 if whole_width else min(own, FEW_PLACES)
            if unit is None and places == d["dec"]: continue
            n = f"{f['v'] * (d['scale'] / step):,.{places}f}"
            n = n[1:] if n.startswith("-") and not any(c in "123456789" for c in n) else n
            rows += [{"src": f"fact:{k}{bare}", "text": n}, {"src": f"fact:{k}{with_unit}", "text": n + (big_suffix(d["suffix"], unit[0]) if unit else d["suffix"])}]
    return rows


def printed_widths(composed, html, rows):
    """{(side's field, display group id): {(entry part, number of places, unit words)}} over every fact number the page prints (its text,
    its bare number or a width part; a display part, a period or a tick is no such number), and the keys of those printed inside a picture
    (an svg). A width part is of its side (.w, .wu the words', .p, .pu the pictures'); a text or bare number of each side of the fact whose
    group gives it no width part there (where its group gives one, that side prints it: the page shows .n only where it has none)."""
    facts = composed["facts"]
    led = {r["src"] for r in rows if "text" in r}
    def declared(k):
        return k if k in facts else k.rsplit(".", 1)[0] if "." in k and facts.get(k.rsplit(".", 1)[0], {}).get("each") else None
    out, in_svg = {}, set()
    svgs = "".join(re.findall(r"<svg\b.*?</svg>", html, re.S))
    for where, part_html in (("page", html), ("svg", svgs)):
        for src, text, after in re.findall(r'data-src="fact:([^"]+)">([^<]*)</[a-z]+>([^<]*)', part_html):
            m = re.fullmatch(r"(.+?)(\.wu|\.w|\.pu|\.p|\.n)?", src)
            if re.search(r"\.(t|t\.[ymh]|tick[0-9]+|r)$", src): continue
            d = declared(m[1])
            sides = [(f, b) for f, b, _ in GROUP_SIDES if d and (facts.get(d) or {}).get(f)
                     and (m[2] in (b, b + "u") if m[2] in (".w", ".wu", ".p", ".pu") else f"fact:{m[1]}{b}" not in led)]
            if not sides: continue
            if where == "svg": in_svg.add(d); continue
            num = re.match(r"-?[0-9,]+(\.[0-9]+)?", text)
            if not num: continue
            for f, _ in sides:
                out.setdefault((f, facts[d][f]["id"]), set()).add((m[2] or "", len(num[1] or ".") - 1, (text[num.end():] or after).strip()))
    return out, in_svg


def units_bound(html, rows, decl=None):
    """next_ledger check_units_bound, mirrored on an offline page: {fact: {unit: first src}} for each fact the page prints in more than one
    unit (its text, .n and .r in its format's unit, read from the ledger as fact:<k> after fact:<k>.n; its .w and .wu in its group's, .wu
    after .w); with the page's declarations `decl`, also {"row:<data row>": {unit: first src}} for each data row (findings data_row) its
    keys print in more than one unit, unless one key alone prints every one of them."""
    led = {r["src"]: r["text"] for r in rows if "text" in r}
    tail = lambda w, b: led[w][len(led[b]):].strip() if w in led and b in led and led[w].startswith(led[b]) else None
    units = {}
    for src in re.findall(r'data-src="(fact:[^"]+)"', html):
        part = next((p for p in (".wu", ".w", ".pu", ".p", ".n", ".r") if src.endswith(p) and src[:-len(p)] in led), None)
        if part: key, wide = src[:-len(part)], part[:2] if part[:2] in (".w", ".p") else None
        elif src + ".n" in led: key, wide = src, None
        else: continue
        u = tail(key + wide + "u", key + wide) if wide else tail(key, key + ".n")
        if u is not None: units.setdefault(key, {}).setdefault(u, src)
    off = {k: v for k, v in units.items() if len(v) > 1}
    by_row = {}
    for key, by in units.items():
        r = FN.data_row(decl, key[len("fact:"):]) if decl else None
        if r is None: continue
        at, ks = by_row.setdefault(r, ({}, []))
        ks.append(key)
        for u, src in by.items(): at.setdefault(u, src)
    for r, (at, ks) in by_row.items():
        if len(at) > 1 and not any(len(units[k]) == len(at) for k in ks): off[f"row:{r}"] = at
    return off

def ungrouped(decl):
    """A fact's declaration without its display groups (findings with_groups adds them to every number the page prints)."""
    return {k: v for k, v in decl.items() if k not in ("group", "leaf_group")}


def ledger(req, composed, names):
    rows = list(req["rows"])
    members = req["main"].get("members") or sorted({r["dims"][req["main"]["by"]] for r in rows if r["table"] == req["main"]["table"]})
    facts = compute(composed["facts"], rows, members)
    # pct: layer 1's own whole percent (next_facts text), its bare number without the sign (the small multiples' index facts)
    defs = lambda fmt: {"n": {"scale": 1, "dec": 0, "suffix": ""}, "pct": {"scale": 100, "dec": 0, "suffix": "%"}, **FMT_DEFS, **req.get("fmt_defs", {}),
                        **req.get("chain_fmts", {})}[fmt]
    rows += width_rows(composed["facts"], facts, defs)
    for k, f in facts.items():
        d = defs(f["fmt"])
        rows.append({"src": f"fact:{k}", "text": f"{f['v'] * d['scale']:,.{d['dec']}f}{d['suffix']}"})
        rows.append({"src": f"fact:{k}.n", "text": f"{f['v'] * d['scale']:,.{d['dec']}f}"})  # the bare number a placeholder prints
        # a year entry for what the first layer gives one: a value read at one year, and what carries its own year (the best step's, a line's)
        if "t" in f and composed["facts"][k].get("op", "value") in ("value", "step_max", "line_at"): rows.append({"src": f"fact:{k}.t.y", "text": f["t"]})
        if composed["facts"][k].get("axis"):
            rows += [{"src": f"fact:{k}.tick{i}", "text": t} for i, t in enumerate(tick_texts(f["v"], d), 1)]
            rows.append({"src": f"fact:{k}.tick0", "text": "0"})   # (12-06) layer 1's 0 of an axis, printed at its base where the axis starts at 0 (wbkit.zero_tick)
    for t in sorted({(r["table"], r["time"]) for r in req["rows"]}):
        rows.append({"src": f"period:{t[0]}:{t[1]}", "text": t[1]})
    for c, n in names.items():
        rows.append({"src": K.name_row(c, "place"), "text": n})
    return rows, facts


def draw_all(test, req, names, picks, extra=()):
    composed = FN.compose({**req, "picks": picks})
    rows, facts = ledger(req, composed, names)
    rows += list(extra)   # more ledger entries the page's request holds (a unit's name entry)
    K.setup(rows, names, run.tables)
    drawn = {}
    for layer, data in composed["leaves"].items():
        if layer == "bignums": continue  # html, drawn by the page child (test_header_*)
        mod = __import__(layer)
        svg = mod.draw({"data": data, "style": {layer: dict(composed.get("style", {}).get(layer, {}))}})
        svg = svg[0] if isinstance(svg, tuple) else svg
        words = re.sub(r"<[^>]+>", "", re.sub(r'<tspan data-src="[^"]*">[^<]*</tspan>', "", str(svg)))
        test.assertFalse(re.search(r"[0-9]", words), f"{layer}: a digit outside a ledger run: {words[:80]!r}")
        drawn[layer] = svg
    # every placeholder a title or text writes is a fact the page declares (or a name of the request)
    for s in composed["sections"]:
        for k in ("title", "text"):
            for ph in re.findall(r"\{([^}]+)\}", s.get(k) or ""):
                key = ph.split(".")[0]
                test.assertTrue(key == "name" and ph.split(".")[1] in names or key in facts, f"{s['id']} {k}: {{{ph}}} is no fact")
        if s.get("title"):
            test.assertRegex(s["title"], r"\{(?!name\.)[a-z_0-9]+\}", f"{s['id']}: the title prints no number")
    return composed, facts, drawn



def all_sections(cls):
    """A test class that judges the sections' own machinery (their facts, notes, lines, layout) on pages with every section the shape offers: findings.on_topic
    (12-04: no simple-average section on a member x year page, no total over the years on a composition page) is switched off for the class, and judged on
    the composed and the drawn page in scripts/test_ontopic.py."""
    up, down = cls.setUpClass.__func__, cls.tearDownClass.__func__
    def set_up(c):
        up(c)
        c._on_topic = FN.on_topic
        FN.on_topic = lambda shape, ids, lead, said=None: (list(ids), [])
    def tear_down(c):
        FN.on_topic = c._on_topic
        down(c)
    cls.setUpClass, cls.tearDownClass = classmethod(set_up), classmethod(tear_down)
    return cls



def thesis(composed):
    """The wording that holds the page's thesis, as story.thesis_wording reads it: the h1 where it names a code, else the lead (a question or a label h1 names none)."""
    return composed["title"] if re.search(r"\{name\.", composed["title"]) else composed["dek"]

@all_sections
class Findings(unittest.TestCase):
    def test_eu_all_angles_and_best_year_short(self):
        req, names = eu_request()
        _, cands, dropped = FN.candidates(req)
        # the request carries no chain, no points and no groups; its nine members' paces all bend one way (no slower column)
        self.assertEqual([d["angle"] for d in dropped], ["map", "tiles", "chain", "groups"])
        self.assertEqual(sorted(c["id"] for c in cands), ["below", "ends", "level", "members", "movers", "need", "overtake", "pace", "path", "rank", "spread"])
        self.assertEqual([c["score"] for c in cands], sorted((c["score"] for c in cands), reverse=True))
        path = next(c for c in cands if c["id"] == "path")
        self.assertEqual(path["title"][0], ("w", "就算每年都像 "))  # even the best year falls short of 42.5
        composed, facts, drawn = draw_all(self, req, names, ["path", "need", "spread"])
        self.assertLess(facts["p_best"]["v"], facts["goal"]["v"])
        self.assertEqual(facts["best"]["t"], "2020")
        self.assertEqual([s["layer"] for s in composed["sections"]],
                         ["bignums", "thesis_claims", "target_path", "gap_axis", "winners_losers", "risk_notes"])
        self.assertEqual(set(drawn), {"thesis_claims", "target_path", "gap_axis", "winners_losers", "risk_notes"})

    def test_wb_no_target_drops_path_and_need(self):
        req, names = wb_request()
        _, cands, dropped = FN.candidates(req)
        self.assertEqual({d["angle"]: d["why"] for d in dropped}, {"path": "no target row", "need": "no target row", "map": "the request gives no points for the members", "tiles": "the request gives no points for the members", "chain": "the request's chain holds fewer than 2 tables",
                                                                  "pace": "every member changed pace the same way and a pace is below 0 (no picture stands)", "groups": "the request gives no groups of the members",
                                                                  "below": "fewer than 8 members at the last year they share"})
        self.assertEqual(sorted(c["id"] for c in cands), ["ends", "level", "members", "movers", "overtake", "rank", "spread"])
        composed, facts, drawn = draw_all(self, req, names, ["ends", "spread"])
        self.assertEqual(composed["leaves"]["pair_bars"]["places"], ["USA", "IND"])
        self.assertAlmostEqual(facts["hi_lo"]["v"], (17.0 - 0.3 * 12) / (1.4 + 0.06 * 12), places=2)
        # the falling places are in the falling column, the rising in the rising one
        wl = composed["leaves"]["winners_losers"]
        self.assertEqual({r["label"][0]["name"] for r in wl["down"]["rows"]}, {"USA", "DEU", "ZAF"})
        self.assertNotIn("scenario", str(composed["leaves"].get("risk_notes")))

    def test_chain_three_tables_around_the_year_the_whole_moved_most(self):
        req, names = eu_chain_request()
        _, cands, dropped = FN.candidates(req)
        self.assertEqual([d["angle"] for d in dropped], ["map", "tiles", "groups"])
        chain = next(c for c in cands if c["id"] == "chain")
        self.assertEqual((chain["layer"], chain["why"]["band"]), ("event_chain", "2022"))
        self.assertTrue(0 < chain["score"] <= 1)
        composed, facts, drawn = draw_all(self, req, names, ["chain", "path"])
        self.assertEqual([s["layer"] for s in composed["sections"]], ["bignums", "thesis_claims", "event_chain", "target_path", "risk_notes"])
        data = composed["leaves"]["event_chain"]
        self.assertEqual([(p["code"], p["kind"], p["zero"], "link" in p) for p in data["panels"]],
                         [("c1", "bar", True, True), ("c2", "line", False, True), ("c3", "bar", True, False)])
        self.assertEqual([len(p["points"]) for p in data["panels"]], [6, 6, 6])
        self.assertEqual((data["band"]["from"], data["band"]["to"]), ("2022", "2022"))
        # the band is the year the tables together moved most, each step over its own range (2022: the gas, the price and the
        # panels' sum 1.43 against 0.69 in 2023); the title's number is the whole's own change that year, the larger value
        # less the smaller (21.9 -> 23.0), not the year the whole moved most (2020)
        self.assertAlmostEqual(facts["m_step"]["v"], 23.0 - 21.9, places=6)
        self.assertEqual(facts["band_y"]["t"], "2022")
        # the formats are taken by size: 1000 or more none, 10 or more one decimal place, under 10 two
        self.assertEqual([facts[f"c{i}_first"]["fmt"] for i in (1, 2, 3)], ["nrg_ti_gas_d1", "nrg_pc_204_d2", "nrg_inf_epcrw_d1"])
        self.assertEqual((facts["c1_first"]["t"], facts["c1_last"]["t"]), ("2019", "2024"))
        title = composed["title"]  # the chain leads: its title is the page's headline
        self.assertIn("{m_step}", title); self.assertIn("{band_y.t}", title)
        self.assertEqual(title.count("{"), 2)
        # one chart per leaf: the panels' words come from the request, the file writes no word of its own
        self.assertEqual("".join(x["w"] for x in data["panels"][0]["title"]), "来自俄罗斯的天然气进口")
        with self.assertRaisesRegex(FN.Refused, "chain"):
            FN.compose({**req, "chain": req["chain"][:1], "picks": ["path", "chain"]})

    def test_chain_dropped_when_it_cannot_be_told(self):
        req, _ = eu_chain_request()
        why = lambda r: {d["angle"]: d["why"] for d in FN.candidates(r)[2]}.get("chain")
        self.assertEqual(why({**req, "chain": req["chain"][:1]}), "the request's chain holds fewer than 2 tables")
        self.assertEqual(why({k: v for k, v in req.items() if k != "chain"}), "the request's chain holds fewer than 2 tables")
        self.assertEqual(why({**req, "main": {**req["main"], "whole": None}}), "no whole to print its change by")
        # a companion that shares too few years with the whole
        short = [dict(c) for c in req["chain"]]
        short[0] = dict(short[0], filter={"partner": "NO"})
        extra = [row("nrg_ti_gas", {"partner": "NO"}, "x", "a", y, 5.0) for y in (2023, 2024)]
        for r in extra: r["dims"] = {"partner": "NO"}
        self.assertRegex(why({**req, "chain": short, "rows": req["rows"] + extra}), "fewer than 4 years in a row")
        # two rows at one year at the filter are ambiguous, not summed
        dup = [dict(r, src=r["src"] + ":dup") for r in req["rows"] if r["table"] == "nrg_ti_gas" and r["time"] == "2021"]
        self.assertRegex(why({**req, "rows": req["rows"] + dup}), "two rows at 2021")
        bad = [dict(req["chain"][0], words={"measure": "俄气 2021", "unit": "x"}), req["chain"][1]]
        self.assertRegex(why({**req, "chain": bad}), "hold a digit")
        # an item's own kind overrides the default rule, and a flow with a value below 0 cannot be bars: a line on its own range
        self.assertIsNone(why({**req, "chain": [dict(req["chain"][0], kind="flow"), req["chain"][1]]}))
        down = [dict(r, value=r["value"] - 100) if r["table"] == "nrg_ti_gas" else r for r in req["rows"]]
        panels = FN.compose({**req, "rows": down, "picks": ["path", "chain"]})["leaves"]["event_chain"]["panels"]
        self.assertEqual((panels[0]["kind"], panels[0]["zero"]), ("line", False))

    def test_the_leaf_child_reads_the_program_operators_from_the_ledger(self):
        """A page_story request whose spec.facts holds per_year, line_at, step_max, reach_year, group_change and times is drawn by
        the real child: it reads those facts' values and periods from the request's ledger (layer 1 is the only one to work them
        out) and never stops at an operator it does not know. With no ledger it refuses, naming the operator; a page of the old
        operators is worked out here as before."""
        import json, subprocess
        import facts as FX
        for build, picks in ((eu_chain_request, ["path", "need", "spread", "chain"]), (eu_request, ["path", "need", "spread"])):
            req, names = build()
            composed = FN.compose({**req, "picks": picks})
            ops = {q.get("op") for q in composed["facts"].values()}
            self.assertTrue({"per_year", "line_at", "step_max", "group_change", "times"} <= ops, ops)
            rows, facts = ledger(req, composed, names)
            spec = {"title": composed["title"], "kicker": "k", "dek": composed["dek"], "end": composed["end"], "source": "s", "refs": [], "facts": composed["facts"], "sections": composed["sections"],
                    "tables": {t: {"id": t} for t in sorted({r["table"] for r in req["rows"]})}, "fmts": {**FMT_DEFS, "time": {}},
                    "hero": {"data": {}, "leaves": composed["leaves"]}}
            line = lambda **kv: json.dumps({"node": "page_story", "panel": {"w": 1140, "h": 0, "frame": None}, "rows": rows,
                                            "knobs": {"spec": spec, "labels": names}, **kv}, ensure_ascii=False)
            layers = [s_["layer"] for s_ in composed["sections"]]
            lines = [line(phase="size")] + [line(layer=n) for n in layers]
            run_child = lambda ls: [json.loads(x) for x in subprocess.run([sys.executable, "-I", "-B", run.__file__], input="\n".join(ls) + "\n",
                                                                       capture_output=True, text=True, timeout=120, check=True).stdout.splitlines()]
            got = run_child(lines)
            self.assertFalse([g for g in got if "refused" in g or "error" in g], got)
            self.assertEqual(panel_faults(layers, got), [], "layer 1's panel checks")
            # layer 1 takes a size only when both sides are above 0 (next_leaf: "the panel w h is no size", st1 11-23)
            self.assertTrue(got[0]["w"] > 0 and got[0]["h"] > 0, got[0])
            last = run_child(lines + [json.dumps({"phase": "page", "layers": {n: g.get("svg") or g.get("html") for n, g in zip(layers, got[1:])}, "sizes": {}}, ensure_ascii=False)])[-1]
            self.assertIn("html", last, last)
            # a number a title prints through a program operator is the ledger's bare number
            self.assertIn(rows[[r["src"] for r in rows].index("fact:past.n")]["text"], last["html"])
        # facts.compute: no ledger -> refused, naming the operator; a ledger -> the ledger's value and period
        spec = {"facts": {"a": {"op": "per_year", "a": "x", "b": "y", "fmt": "x"}}}
        FX.LEDGER = None
        with self.assertRaisesRegex(FX.Refused, "per_year"):
            FX.compute(spec, {})
        FX.LEDGER = {"fact:a.n": "1,234.5", "fact:a.t.y": "2030"}
        try:
            self.assertEqual(FX.compute(spec, {})["a"], {"v": 1234.5, "fmt": "x", "src": "ledger(a)", "t": "2030"})
            FX.LEDGER = {}
            with self.assertRaisesRegex(FX.Refused, "not in the request's ledger"):
                FX.compute(spec, {})
        finally:
            FX.LEDGER = None

    def test_chain_formats_and_the_band_follow_the_rules(self):
        req, _ = eu_chain_request()
        fmts = lambda r: [FN.compose({**r, "picks": ["path", "chain"]})["facts"][f"c{i}_first"]["fmt"] for i in (1, 2, 3)]
        big = [dict(r, value=r["value"] * 100) if r["table"] == "nrg_ti_gas" else r for r in req["rows"]]
        self.assertEqual(fmts({**req, "rows": big})[0], "nrg_ti_gas_d0")          # 16 600 and more: no decimal place
        # an item's own fmt wins over the size rule; a fmt the request does not define refuses the angle
        own = [dict(req["chain"][0], fmt="x")] + req["chain"][1:]
        self.assertEqual(fmts({**req, "chain": own})[0], "x")
        why = lambda r: {d["angle"]: d["why"] for d in FN.candidates(r)[2]}.get("chain")
        self.assertRegex(why({k: v for k, v in req.items() if k != "chain_fmts"}), "chain_fmts does not define")
        self.assertIsNone(why({k: v for k, v in req.items() if k != "chain_fmts"} | {"chain": [dict(c, fmt="x") for c in req["chain"]]}))
        # a flow is bars at any number of years (the old cap of eight years is gone); a stock stays a line
        twelve = [r for r in req["rows"] if r["table"] not in ("nrg_ti_gas", "nrg_inf_epcrw", "nrg_pc_204")]
        for table, dims, base in (("nrg_ti_gas", {"partner": "RU"}, 100), ("nrg_inf_epcrw", {"tech": "PV"}, 20), ("nrg_pc_204", {"price": "HH"}, 0.2)):
            twelve += [{"src": f"series:{table}/{'.'.join(dims.values())}:{y}:OBS_VALUE", "table": table, "dims": dims, "time": str(y),
                        "value": base + base * ((y * 7) % 11) / 10} for y in range(2013, 2025)]
        panels = FN.compose({**req, "rows": twelve, "picks": ["path", "chain"]})["leaves"]["event_chain"]["panels"]
        self.assertEqual([(len(p["points"]), p["kind"]) for p in panels], [(12, "bar"), (12, "line"), (12, "bar")])
        # the band is the year of the largest summed steps over each table's range: a table that does not move adds nothing
        still = [dict(r, value=7.0) if r["table"] == "nrg_inf_epcrw" else r for r in req["rows"]]
        self.assertEqual(next(c for c in FN.candidates({**req, "rows": still})[1] if c["id"] == "chain")["why"]["band"], "2022")
        allstill = [dict(r, value=7.0) if r["table"] in ("nrg_inf_epcrw", "nrg_ti_gas", "nrg_pc_204") else r for r in req["rows"]]
        self.assertEqual(why({**req, "rows": allstill}), "no chain table moves over the shared years")

    def test_rank_with_the_whole_among_the_members(self):
        req, names = eu_request()
        _, cands, _ = FN.candidates(req)
        rank = next(c for c in cands if c["id"] == "rank")
        self.assertEqual(rank["layer"], "rankbar")
        composed, facts, drawn = draw_all(self, req, names, ["path", "rank", "spread"])
        data = composed["leaves"]["rankbar"]
        # the nine members and the whole, each row a fact of its own; the accent row is the whole's
        self.assertEqual(len(data["rows"]), 10)
        self.assertEqual(data["highlight"], "EU27_2020")
        self.assertEqual({r["code"] for r in data["rows"]}, set(EU_MEMBERS) | {"EU27_2020"})
        last = {c: a + p * 19 + 0.3 * math.sin(2024) for c, (a, p) in EU_MEMBERS.items()}
        above = sum(1 for v in last.values() if v > EU_WHOLE[-1])
        self.assertEqual(facts["pos"]["v"], 1 + above)  # position among the members and the whole itself
        self.assertAlmostEqual(facts["g_se"]["v"], facts["r_se"]["v"] - facts["r_eu27_2020"]["v"], places=6)
        self.assertAlmostEqual(facts["g_eu27_2020"]["v"], 0.0)
        self.assertIn("goal", facts)  # the target is said in the text (the leaf draws no line), a fact of the page
        sec = next(s_ for s_ in composed["sections"] if s_["layer"] == "rankbar")
        self.assertIn("{pos}", sec["title"]); self.assertIn("{goal}", sec["text"])
        self.assertEqual(sec["title"].count("{"), 5)  # whole, year, number, highest, lowest: every number a fact
        # the rows drawn from the highest down
        svg = drawn["rankbar"][0] if isinstance(drawn["rankbar"], tuple) else drawn["rankbar"]
        self.assertGreater(len(re.findall("<rect", svg)), 9)

    def test_rank_without_a_whole_ranks_the_members_from_the_highest(self):
        req, names = wb_request()
        composed, facts, drawn = draw_all(self, req, names, ["rank", "ends"])
        data = composed["leaves"]["rankbar"]
        self.assertEqual((len(data["rows"]), data["highlight"]), (6, "USA"))
        self.assertNotIn("pos", facts)
        self.assertAlmostEqual(facts["g_usa"]["v"], 0.0)  # measured from the highest
        self.assertTrue(all(facts[f"g_{c.lower()}"]["v"] <= 0 for c in WB))
        self.assertEqual(composed["leaves"]["rankbar"]["share_head"], FN.ST("story.rank.gap_top_head"))

    def _note_words(self, cand):
        """Each short note's words as one string (the placeholders left as they stand)."""
        return ["".join(seg.get("w", "") if "w" in seg else "{" + str(seg) + "}" for seg in n["text"]) for n in cand["anns"]]

    def test_the_rank_notes_say_how_many_times_the_whole_or_the_highest_on_two_shapes(self):
        req, _ = eu_request()
        _, cands, _ = FN.candidates(req)
        rank = next(c for c in cands if c["id"] == "rank")
        f = rank["facts"]
        self.assertEqual((f["t_hi"]["op"], f["t_hi"]["a"], f["t_hi"]["b"]), ("times", f"r_{rank['about'][0].lower()}", "r_eu27_2020"))
        # the lowest is below the whole: the whole as a multiple of it (a ratio above 1), never the lowest as 0.6 times the whole
        self.assertEqual((f["t_lo"]["a"], f["t_lo"]["b"]), ("r_eu27_2020", f"r_{rank['about'][1].lower()}"))
        segs = rank["anns"][1]["text"]
        i = next(k for k, g in enumerate(segs) if g.get("w", "").endswith("相差，"))
        self.assertEqual([g.get("name") or g.get("w") or g.get("src") for g in segs[i + 1:]],
                         ["EU27_2020", "是", rank["about"][1], "的 ", "fact:t_lo", " 倍"])   # the whole is N times the lowest, never the lowest 0.6 times the whole
        self.assertTrue(all("倍" in w for w in self._note_words(rank)), self._note_words(rank))
        req, _ = wb_request()
        _, cands, _ = FN.candidates(req)
        rank = next(c for c in cands if c["id"] == "rank")
        hi, lo = rank["about"]
        self.assertEqual((rank["facts"]["t_lo"]["a"], rank["facts"]["t_lo"]["b"]), (f"r_{hi.lower()}", f"r_{lo.lower()}"))
        self.assertNotIn("t_hi", rank["facts"])
        self.assertIn("倍", self._note_words(rank)[0])

    def test_a_note_with_no_plain_ratio_keeps_its_old_words(self):
        f = {}
        q = type("Q", (), {"fmts": {"times": "n1"}})()
        self.assertTrue(FN.ratio(q, f, "x", "a", "b", 6.0, 2.0)); self.assertEqual(f["x"]["op"], "times")
        for va, vb in ((6.0, 0.0), (6.0, -1.0), (-1.0, 2.0)):
            g = {}
            self.assertFalse(FN.ratio(q, g, "x", "a", "b", va, vb)); self.assertEqual(g, {})
        # flip: the smaller one `a` below `b` is written the other way round (b over a), and only where the smaller is above 0
        g = {}
        self.assertTrue(FN.ratio(q, g, "x", "a", "b", 2.0, 6.0, flip=True)); self.assertEqual((g["x"]["a"], g["x"]["b"]), ("b", "a"))
        g = {}
        self.assertFalse(FN.ratio(q, g, "x", "a", "b", 0.0, 6.0, flip=True)); self.assertEqual(g, {})

    # ---------------------------------------------------------------- the header: three big numbers above the thesis

    def _page(self, req, names, picks, style=None, edit=None, refused=False):
        """The composed page drawn by the real child: (composed, facts, {layer: its svg or html}, the page's html); `style` is hero.style
        (the page layout's knobs)."""
        import json, subprocess
        composed = FN.compose({**req, "picks": picks})
        if edit: edit(composed)
        rows, facts = ledger(req, composed, names)
        spec = {"title": composed["title"], "kicker": "k", "dek": composed["dek"], "end": composed["end"], "source": "s", "refs": [], "facts": composed["facts"], "sections": composed["sections"],
                "tables": {t: {"id": t} for t in sorted({r["table"] for r in req["rows"]})}, "fmts": {**FMT_DEFS, "n": {"scale": 1, "dec": 0, "suffix": ""}, "time": {}},
                "hero": {"data": {}, "leaves": composed["leaves"], "style": {**composed.get("style", {}), **(style or {})}}}
        line = lambda **kv: json.dumps({"node": "page_story", "panel": {"w": 1140, "h": 0, "frame": None}, "rows": rows,
                                        "knobs": {"spec": spec, "labels": names, "shapes": SHAPES, "members": members}, **kv}, ensure_ascii=False)
        # the members layer 1 gives every page (next_run story_page: knobs.members, the story input's): a count reads them
        members = req["main"].get("members") or sorted({r["dims"][req["main"]["by"]] for r in req["rows"] if r["table"] == req["main"]["table"]})
        layers = [x["layer"] for x in composed["sections"]]
        lines = [line(phase="size")] + [line(layer=n) for n in layers]
        go = lambda ls: [json.loads(x) for x in subprocess.run([sys.executable, "-I", "-B", run.__file__], input="\n".join(ls) + "\n",
                                                               capture_output=True, text=True, timeout=120, check=True).stdout.splitlines()]
        got = go(lines)
        if refused: return [g for g in got if "refused" in g or "error" in g]  # what the child refused, for a test of a rule
        self.assertFalse([g for g in got if "refused" in g or "error" in g], got)
        self.assertTrue(got[0]["w"] > 0 and got[0]["h"] > 0, got[0])  # the size phase tells layer 1 a panel it can take
        self.assertEqual(panel_faults(layers, got), [], "layer 1's panel checks")
        bodies = {n: g.get("svg") or g.get("html") for n, g in zip(layers, got[1:])}
        self.size, self.replies = got[0], dict(zip(layers, got[1:]))
        self.words = {n: g["words"] for n, g in zip(layers, got[1:]) if "words" in g}  # what each story layer tells layer 1 of its overlay words
        # the first layer takes a text of an svg only with a src: every <text> of every svg layer has one (a word with no ledger entry is html over the picture)
        for n, g in zip(layers, got[1:]):
            if g.get("svg"):
                texts, bad = run.drawn(g["svg"])
                self.assertEqual(bad, [], n)
                self.assertEqual([x["text"] for x in texts if not x["src"]], [], f"{n}: texts with no src")
        last = go(lines + [json.dumps({"phase": "page", "layers": bodies, "sizes": {}}, ensure_ascii=False)])[-1]
        self.assertFalse(last.get("refused"), last)
        return composed, facts, bodies, last["html"]

    def _once(self, page_html):
        """The page's headline is a conclusion printed once: the h1 holds a marked ledger number, fits the headline's 100 characters, and
        no sentence of the page's words (cut at the full stop, 8 characters or more) stands twice, the h1's included."""
        h1 = re.search(r"<h1>(.*?)</h1>", page_html, re.S)[1]
        self.assertRegex(h1, r'data-src="fact:', "the headline prints no number of the ledger")
        flat = lambda x: re.sub(r"<[^>]+>", "", x)
        self.assertLessEqual(len(flat(h1)), 100)
        body = flat(re.sub(r"<(style|footer)\b.*?</\1>", "", page_html, flags=re.S))
        sentences = [x.strip() for x in re.split(r"[。\n]", body) if len(x.strip()) >= 8]
        twice = sorted({x for x in sentences if sentences.count(x) > 1})
        self.assertEqual(twice, [], "a sentence stands twice on the page")
        self.assertEqual(body.count(flat(h1)), 1, "the headline is printed again on the page")
        return flat(h1)

    def test_the_headline_is_the_lead_finding_once(self):
        """Two shapes of the lead: the best year falls short of the target (path 'short', need first or second), and the recent pace (target 30) or only the best year (33) gets there. The lead's conclusion is the page's h1 and its text the dek; the thesis block holds the claims alone and the lead's
        section is headed by its claim and number, so neither prints the headline's sentence again."""
        for target, picks, words in ((42.5, ["need", "path", "spread"], "每年得涨"), (42.5, ["path", "need"], "也只到"), (30.0, ["path", "spread"], "年能到"), (33.0, ["path", "spread"], "年才到目标")):
            req, names = eu_request()
            req["rows"] = [dict(r, value=target) if r["table"] == "targets" else r for r in req["rows"]]
            composed, facts, bodies, page_html = self._page(req, names, picks)
            h1 = self._once(page_html)
            self.assertIn(words, h1)
            lead = composed["sections"][2]
            self.assertEqual(lead["id"], picks[0])
            self.assertNotIn("text", lead)                      # the dek says it
            self.assertNotEqual(lead["title"], composed["title"])
            self.assertIn("：", lead["title"]); self.assertRegex(lead["title"], r"\{[a-z_0-9]+\}(" + re.escape(FN.WD.WORDS["story.times"]) + ")?$")  # the claim's words, then its number (a ratio's with the times word)
            self.assertNotIn("answer", composed["leaves"]["thesis_claims"])
            dek = re.search(r'<p class="dek">(.*?)</p>', page_html, re.S)[1]
            self.assertIn("data-src", dek)
            for other in composed["sections"][3:]:
                if other.get("title"): self.assertNotIn(other["title"], composed["title"])

    # ---------------------------------------------------------------- the arcs (i34): the first pick says how the page is told

    def _arc_request(self):
        req, names = eu_chain_request()
        req["chain"] = [req["chain"][0], req["chain"][2]]
        return req, names

    def test_the_first_pick_is_the_arc_and_the_arc_fixes_order_header_and_ending(self):
        """The same rows told three ways: the chain finding first is "happened", need or path first "in_time", a members' comparison
        first "lagging"; each gives its own headline, section order, header numbers and closing line."""
        req, names = self._arc_request()
        told = {}
        for arc, picks in (("happened", ["chain", "path"]), ("in_time", ["need", "path", "spread"]), ("lagging", ["rank", "spread", "path"])):
            composed, facts, bodies, page_html = self._page(req, names, picks)
            self.assertEqual(composed["arc"]["id"], arc, picks)
            h1 = self._once(page_html)
            m = re.search(r"<p class=end>(.*?)</p>", page_html, re.S)
            if arc == "lagging": self.assertIsNone(m)   # (12-04) the lagging page has no closing band: it only named the two ends again (findings.closing)
            else: self.assertRegex(m[1], r'data-src="fact:')
            told[arc] = (h1, [s["layer"] for s in composed["sections"]], [i["fact"] for i in composed["leaves"]["bignums"]["bignums"]],
                         re.sub(r"<[^>]+>", "", m[1]) if m else None)
        self.assertEqual(len({v[0] for v in told.values()}), 3)   # three headlines
        self.assertEqual(len({v[3] for v in told.values()}), 3)   # three closing lines (the lagging page's is none)
        self.assertEqual(len({tuple(v[2]) for v in told.values()}), 3)   # three headers
        self.assertEqual(told["happened"][2], ["b_now", "m_step"])
        self.assertEqual(told["in_time"][2], ["b_now", "b_gap", "b_end"])
        self.assertEqual(told["lagging"][2], ["b_hi", "b_lo", "b_ratio"])
        self.assertEqual(told["happened"][1][2:4], ["event_chain", "target_path"])     # the event, then the outlook last
        self.assertEqual(told["in_time"][1][2:5], ["gap_axis", "target_path", "winners_losers"])   # the need, the path, then who lags
        self.assertEqual(told["lagging"][1][2:4], ["rankbar", "winners_losers"])   # the comparisons first, the outlook last
        self.assertEqual(told["lagging"][1][-2], "target_path")

    def test_with_no_target_the_page_tells_the_happened_or_the_lagging_arc_and_says_no_target(self):
        """pj004-23: a request with no target row (the recipe went without has_target) on two data shapes, an EU shape with the
        whole and its chain, a World Bank shape of twelve economies with no whole: path and need are dropped (no target row), the
        rest stand; the chain first tells "happened", a comparison first "lagging"; the header, the notes, the sections and the
        closing line name no target, declare no goal fact and leave no placeholder empty, and the page is drawn by the real child."""
        eu, eu_names = self._arc_request()
        wb, wb_names = wb12_request()
        for req, names, told in ((eu, eu_names, (("happened", ["chain", "spread"]), ("lagging", ["rank", "spread", "chain"]))),
                                 (wb, wb_names, (("lagging", ["rank", "members", "overtake"]), ("lagging", ["spread", "ends"])))):
            req = {**req, "rows": [r for r in req["rows"] if not r["src"].startswith("target:")]}
            req.pop("target", None)
            _, cands, dropped = FN.candidates(req)
            ids = [c["id"] for c in cands]
            self.assertEqual({d["angle"]: d["why"] for d in dropped if d["angle"] in ("path", "need")},
                             {"path": "no target row", "need": "no target row"})
            self.assertGreaterEqual(len(ids), 3)
            for arc, picks in told:
                composed, facts, bodies, page_html = self._page(req, names, picks)
                self.assertEqual(composed["arc"]["id"], arc, picks)
                self.assertEqual(composed["arc"]["picks"][0], picks[0])
                self._once(page_html)
                self.assertNotIn("goal", composed["facts"])
                said = json.dumps({k: composed[k] for k in ("title", "dek", "end", "sections", "leaves")}, ensure_ascii=False)
                self.assertNotIn("目标", said)
                self.assertNotIn("目标", re.sub(r"<[^>]+>", "", page_html))
                for k in ("title", "dek") + (("end",) if arc == "happened" else ()):   # (12-04) the lagging page has no closing line
                    self.assertTrue(composed[k].strip(), k)
                    self.assertNotRegex(composed[k], r"\{\s*\}", k)
                if arc != "happened": self.assertIsNone(composed["end"]); self.assertNotIn("<p class=end>", page_html)
                else:
                    end = re.sub(r"<[^>]+>", "", re.search(r"<p class=end>(.*?)</p>", page_html, re.S)[1]).strip()
                    self.assertEqual(end, FN.WD.WORDS["story.end.happened_plain"])
                big = [i["fact"] for i in composed["leaves"]["bignums"]["bignums"]]
                self.assertEqual(big, ["b_now", "m_step"] if arc == "happened" else ["b_hi", "b_lo", "b_ratio"])
                notes = composed["leaves"]["risk_notes"]["items"]
                self.assertTrue(notes and "情景" not in json.dumps(notes, ensure_ascii=False), notes)

    def test_the_ends_pair_draws_beside_the_rank_with_a_short_or_a_long_measure_name(self):
        """q4 11-23: the ends finding's row and both charts' heads are named by the measure's whole name; beside the rank (a pair,
        half the page wide) a World Bank indicator's reviewed name left the pair bars no track and the heads no room. The page now
        draws on both shapes: short names keep the rank and the ends paired; a name whose head runs past half the page takes
        each picture wider (story.plan), and the pair bars' row name stands over its tracks (pair_bars). 11-26: a table a measure family
        holds is headed by the family's short name, so the long name pairs too; a table no family holds keeps the long name in its heads."""
        long = "不含土地利用、土地利用变化和林业的人均二氧化碳排放量（吨二氧化碳当量／人）"
        eu, eu_names = eu_request()
        wb, wb_names = wb12_request()
        alone = "XX.NO.FAMILY"   # test-only table id no measure family holds
        wb_alone = {**wb, "rows": [{**r, "table": alone} if r.get("table") == wb["main"]["table"] else r for r in wb["rows"]],
                    "main": {**wb["main"], "table": alone}, "words": {**wb["words"], "measure": long}}
        for req, names, paired in ((eu, eu_names, True), (wb, wb_names, True), ({**wb, "words": {**wb["words"], "measure": long}}, wb_names, True),
                                   (wb_alone, wb_names, False)):
            composed, facts, bodies, page_html = self._page(req, names, ["rank", "ends", "members"])
            self.assertEqual([s["layer"] for s in composed["sections"]][2:4], ["rankbar", "pair_bars"])
            self.assertEqual('data-layout="pair"' in page_html, paired)
            self.assertIn("pair_bars", bodies)

    def test_the_arc_takes_the_finding_it_needs_or_says_none_stands(self):
        req, names = self._arc_request()
        req["points"] = self._points(EU_MEMBERS)
        # a lead the arc cannot stand on alone: the best candidate of what it needs is added
        arc = lambda r, picks: FN.compose({**r, "picks": picks})["arc"]
        got = arc(req, ["chain", "spread"])
        self.assertEqual((got["id"], got["picks"][0], len(got["picks"])), ("happened", "chain", 3))
        self.assertTrue(set(got["picks"]) & {"path", "need"} and "added" in got["why"])
        got = arc(req, ["map", "ends"])
        self.assertEqual(got["id"], "lagging"); self.assertTrue(set(got["picks"]) & {"spread", "rank"})
        got = arc(req, ["path", "chain"])
        self.assertEqual(got["id"], "in_time"); self.assertEqual(got["picks"][0], "path"); self.assertEqual(len(got["picks"]), 3)
        # four picks: the last of the others makes room for it, the lead stays first
        got = arc(req, ["chain", "spread", "rank", "members"])
        self.assertEqual((got["picks"][0], len(got["picks"])), ("chain", 4))
        self.assertTrue(set(got["picks"]) & {"path", "need"})
        # a page that stands on its own keeps its picks, in the arc's order
        self.assertEqual(arc(req, ["path", "need", "spread"])["picks"], ["path", "need", "spread"])
        self.assertEqual(arc(req, ["rank", "spread"])["picks"], ["rank", "spread"])
        # a request with no target holds no path or need: the happened arc cannot be completed and says so, its picks kept
        notarget = {k: v for k, v in req.items() if k != "target"}
        got = arc(notarget, ["chain", "spread"])
        self.assertEqual((got["id"], got["picks"]), ("happened", ["chain", "spread"]))
        self.assertIn("holds none", got["why"])

    def test_the_arc_on_a_world_bank_shape_has_no_whole_and_leads_by_members(self):
        """The second shape: six economies, no whole and no target: only the lagging arc can stand; its header is the highest, the
        lowest and the ratio, no closing line (12-04)."""
        req, names = wb_request()
        composed, facts, bodies, page_html = self._page(req, names, ["rank", "spread"])
        self.assertEqual(composed["arc"], {"id": "lagging", "picks": ["rank", "spread"], "why": None})
        self.assertEqual([i["fact"] for i in composed["leaves"]["bignums"]["bignums"]], ["b_hi", "b_lo", "b_ratio"])
        self._once(page_html)
        self.assertIsNone(composed["end"]); self.assertNotIn("<p class=end>", page_html)   # (12-04) no closing band that names the two ends again

    def _header_page(self, req, names, picks):
        """The composed page's header drawn by the real child: (composed, facts, the bignums html, the whole page's html)."""
        composed, facts, bodies, page_html = self._page(req, names, picks)
        big = bodies["bignums"]
        last = {"html": page_html}
        # every digit of the header sits in a marked ledger run, each item's number in a data-src mark of its own fact
        bare = re.sub(r"<[^>]+>", "", re.sub(r"<(span|tspan)[^>]*data-src=[^>]*>[^<]*</\1>", "", big))
        self.assertFalse(re.search(r"[0-9]", bare), bare)
        self.assertEqual(len(re.findall(r'class="bn"', big)), 3)
        self.assertIn('style="width:1140px;grid-template-columns:repeat(3,1fr)', big)  # the three numbers span the page
        self.assertIn("font-size:58px", big)  # the page title's size
        self.assertIn('class="bns"', last["html"])
        self.assertLess(last["html"].index('data-id="bignums"'), last["html"].index('data-id="thesis"'))
        return composed, facts, big, last["html"]

    def test_header_with_a_target_is_now_gap_and_the_fastest_pace_at_the_target_year(self):
        req, names = eu_request()
        composed, facts, big, _ = self._header_page(req, names, ["path", "need"])
        items = composed["leaves"]["bignums"]["bignums"]
        self.assertEqual([i["fact"] for i in items], ["b_now", "b_gap", "b_end"])
        self.assertEqual(composed["sections"][0], {"id": "bignums", "layer": "bignums"})
        self.assertAlmostEqual(facts["b_now"]["v"], 24.6); self.assertEqual(facts["b_now"]["t"], "2024")
        self.assertAlmostEqual(facts["b_gap"]["v"], 42.5 - 24.6, places=6)
        self.assertAlmostEqual(facts["b_end"]["v"], 24.6 + facts["b_best"]["v"] * (2030 - 2024), places=6)  # the best year's pace carried on
        for k in ("b_now", "b_gap", "b_end"): self.assertIn(f'data-src="fact:{k}', big)

    def test_header_of_a_whole_with_no_target_is_now_change_and_member_ratio(self):
        req, names = eu_request()
        req = {k: v for k, v in req.items() if k != "target"}
        # no arc given (the header asked alone): the whole's value, its change and the members' ratio
        facts_, items = FN.header(FN.Req(req))
        self.assertEqual([i["fact"] for i in items], ["b_now", "b_change", "b_ratio"])
        self.assertEqual(items[1]["label"]["word"], "story.big.rose")
        self.assertEqual(items[2]["label"]["name"], "SE")  # the highest member
        # the lagging arc's header (the page led by a spread finding): the highest member, the lowest and their ratio, whole or none
        composed, facts, big, _ = self._header_page(req, names, ["spread", "ends"])
        items = composed["leaves"]["bignums"]["bignums"]
        self.assertEqual([i["fact"] for i in items], ["b_hi", "b_lo", "b_ratio"])
        self.assertAlmostEqual(facts["b_ratio"]["v"], facts["b_hi"]["v"] / facts["b_lo"]["v"], places=6)
        self.assertEqual((items[0]["label"]["name"], items[1]["label"]["name"]), ("SE", "LU"))

    def test_header_of_six_economies_with_no_whole_is_highest_lowest_and_their_ratio(self):
        req, names = wb_request()
        composed, facts, big, _ = self._header_page(req, names, ["spread", "ends"])
        items = composed["leaves"]["bignums"]["bignums"]
        self.assertEqual([(i["fact"], i["label"].get("name")) for i in items], [("b_hi", "USA"), ("b_lo", "IND"), ("b_ratio", "USA")])
        self.assertAlmostEqual(facts["b_hi"]["v"], 13.4); self.assertAlmostEqual(facts["b_lo"]["v"], 2.12)
        self.assertNotIn("goal", facts)

    def test_header_falls_back_to_a_fall_and_is_left_out_with_under_two_numbers(self):
        req, names = eu_request()
        req = {k: v for k, v in req.items() if k != "target"}
        down = [dict(r, value=round(60 - r["value"], 3)) if r["dims"].get("geo") == "EU27_2020" else r for r in req["rows"]]
        self.assertEqual(FN.header(FN.Req({**req, "rows": down}))[1][1]["label"]["word"], "story.big.fell")
        one = {**req, "rows": [r for r in req["rows"] if r["dims"].get("geo") == "SE"], "main": {**req["main"], "whole": None, "members": ["SE"]}}
        self.assertIsNone(FN.header(FN.Req({**one, "picks": []})))

    # ---------------------------------------------------------------- the members angle: one small chart a member

    def _members_page(self, req, names, picks):
        """The page with the members section drawn by the real child; every digit of the grid in a marked ledger run."""
        composed, facts, bodies, page_html = self._page(req, names, picks)
        svg = bodies["small_multiples"]
        bare = re.sub(r"<[^>]+>", "", re.sub(r"<(span|tspan)[^>]*data-src=[^>]*>[^<]*</\1>", "", svg))
        self.assertFalse(re.search(r"[0-9]", bare), bare)
        self.assertIn('data-module-id="members"', page_html)
        self.assertRegex(page_html, r'<svg[^>]*pub-chart[^>]*aria-describedby="desc-members"')
        return composed, facts, svg, page_html

    def test_members_eu_nine_cells_with_the_whole_and_the_target(self):
        req, names = eu_request()
        composed, facts, svg, page_html = self._members_page(req, names, ["path", "members"])
        data = composed["leaves"]["small_multiples"]
        cells = sorted(c["code"] for c in data["cells"])
        self.assertEqual(len(cells), FN.SM_DRAW)   # (12-05) six cells of the nine members
        self.assertTrue(set(cells) <= set(EU_MEMBERS))
        self.assertEqual(data["accent"], ["SE", "MT"])  # the biggest rise and the one that fell
        self.assertTrue({"SE", "MT"} <= set(cells))   # and both are drawn
        self.assertEqual(data["ref"]["code"], "EU27_2020"); self.assertEqual(data["target"]["text"], "fact:goal")
        self.assertEqual(len(re.findall(r"<polyline [^>]*data-code=", svg)), FN.SM_DRAW)
        self.assertEqual(len(re.findall(r'data-part="ref"', svg)), FN.SM_DRAW)
        self.assertEqual(len(re.findall(r'data-part="target"', svg)), FN.SM_DRAW)
        # the title: the best member's rise and the worst's fall, each the larger value less the smaller (above 0)
        title = next(x for x in composed["sections"] if x["id"] == "members")["title"]
        self.assertIn("{dhi}", title); self.assertIn("{dlo}", title); self.assertIn("却降了", title)
        se = EU_MEMBERS["SE"]; mt = EU_MEMBERS["MT"]
        self.assertAlmostEqual(facts["dhi"]["v"], facts["sm_se"]["v"] - facts["sm0_se"]["v"], places=6)
        self.assertAlmostEqual(facts["dlo"]["v"], facts["sm0_mt"]["v"] - facts["sm_mt"]["v"], places=6)
        self.assertGreater(facts["dhi"]["v"], 0); self.assertGreater(facts["dlo"]["v"], 0)
        # the members' last values are facts, drawn by the cells
        for c in cells: self.assertIn(f'data-src="fact:sm_{c.lower()}"', svg)   # (12-05) the six drawn cells; no undrawn member's last value is printed
        for c in set(EU_MEMBERS) - set(cells): self.assertNotIn(f'fact:sm_{c.lower()}"', svg)

    def test_members_wb_six_economies_no_whole_no_target(self):
        req, names = wb_request()
        composed, facts, svg, _ = self._members_page(req, names, ["members", "spread"])
        data = composed["leaves"]["small_multiples"]
        self.assertEqual(len(data["cells"]), 6)
        self.assertNotIn("ref", data); self.assertNotIn("target", data)
        self.assertEqual(data["accent"], ["CHN", "USA"])
        self.assertNotIn("data-part=\"ref\"", svg); self.assertNotIn("data-part=\"target\"", svg)
        self.assertNotIn("goal", facts)

    def test_members_title_words_follow_the_signs(self):
        req, names = eu_request()
        up = [dict(r, value=round(r["value"] + 0.4 * (int(r["time"]) - 2005), 3)) if r["dims"].get("geo") in ("MT", "LU") else r for r in req["rows"]]
        composed = FN.compose({**req, "rows": up, "picks": ["path", "members"]})
        self.assertIn("只涨了", next(x for x in composed["sections"] if x["id"] == "members")["title"])
        down = [dict(r, value=round(r["value"] - 1.0 * (int(r["time"]) - 2005), 3)) if r["dims"].get("geo") != "EU27_2020" else r for r in req["rows"]]
        composed = FN.compose({**req, "rows": down, "picks": ["path", "members"]})
        self.assertIn("只降了", next(x for x in composed["sections"] if x["id"] == "members")["title"])

    def test_members_needs_six_members_and_five_years_and_a_difference(self):
        req, _ = wb_request()
        why = lambda r: {d["angle"]: d["why"] for d in FN.candidates(r)[2]}.get("members")
        few = {**req, "rows": [r for r in req["rows"] if r["dims"]["country"] in ("USA", "DEU", "CHN", "IND", "BRA")], "main": {**req["main"], "members": None}}
        self.assertEqual(why(few), "fewer than 6 members")
        short = {**req, "rows": [r for r in req["rows"] if int(r["time"]) >= 2019]}
        self.assertEqual(why(short), "the members share fewer than 5 years in a row")
        same = {**req, "rows": [dict(r, value=f"{5 + 0.1 * (int(r['time']) - 2010):.2f}") for r in req["rows"]]}
        self.assertEqual(why(same), "every member changed alike")

    def test_members_more_than_twelve_keep_the_highest_and_the_lowest_at_the_last_year(self):
        req, names = eu_request()
        t = req["main"]["table"]
        rows = list(req["rows"]); members = list(req["main"]["members"])
        for i in range(8):
            c = f"X{i}"; members.append(c)
            rows += [row(t, {"nrg_bal": "REN"}, "geo", c, y, 3.0 + 3.0 * i + 0.05 * i * (y - 2005)) for y in range(2005, 2025)]
        big = {**req, "rows": rows, "main": {**req["main"], "members": members}}
        composed = FN.compose({**big, "picks": ["path", "members"]})
        cells = [c["code"] for c in composed["leaves"]["small_multiples"]["cells"]]
        self.assertEqual(len(cells), FN.SM_DRAW)   # (12-05) the finding is judged on twelve, six are drawn: the two accented and the ends of the rest
        self.assertTrue({a for a in composed["leaves"]["small_multiples"]["accent"]} <= set(cells))
        last = {c: next(r["value"] for r in rows if r["dims"].get("geo") == c and r["time"] == "2024") for c in members}
        order = sorted(members, key=lambda c: (-last[c], c))
        pool = sorted(order[:6] + order[-6:])   # the twelve the finding keeps; the six drawn are among them
        self.assertTrue(set(cells) <= set(pool))

    # ---------------------------------------------------------------- the map angle and the page's layout

    def _points(self, codes, eu=True):
        import test_leaves_member_map as MM
        return {c: list(geo.PT[c]) for c in codes} if eu else MM.attribute_points(codes)

    def _wb8(self):
        req, names = wb_request()
        rows = list(req["rows"])
        for c, (a, p_) in {"JPN": (9.0, -0.1), "AUS": (16.0, -0.2)}.items():
            rows += [{**row(req["main"]["table"], {}, "country", c, y, a + p_ * (y - 2010)), "value": f"{a + p_ * (y - 2010):.2f}"} for y in range(2010, 2023)]
        names = {**names, "JPN": "日本", "AUS": "澳大利亚"}
        return {**req, "rows": rows, "points": self._points(list(names), eu=False)}, names

    def test_map_eu_nine_members_filled_and_called_out(self):
        req, names = eu_request()
        req = {**req, "points": self._points(EU_MEMBERS)}
        _, cands, dropped = FN.candidates(req)
        mp = next(c for c in cands if c["id"] == "map")
        self.assertEqual(mp["layer"], "member_map"); self.assertEqual(mp["why"]["higher"], "east")  # the higher shares lie east in this shape: SE, FI, PL
        composed, facts, bodies, page_html = self._page(req, names, ["path", "map"])
        svg = bodies["member_map"]
        self.assertEqual(len(re.findall(r'<path [^>]*data-code=', svg)), 9)
        self.assertTrue(all(re.fullmatch(r"fact:map_axis\.tick[0-9]+", x) for x in composed["leaves"]["member_map"]["classes"]["cuts"]))   # the three-class map (class_cuts found two ticks)
        # classes=cuts calls out the highest and the lowest, and each class's example: one call-out per class (its name and value); the
        # classes are named in the one legend row over the map
        self.assertEqual(len(re.findall(r'data-part="leader"', svg)), len(set(re.findall(r'<path [^>]*data-code="[A-Z]+" data-class="(\w+)"', svg))))
        self.assertEqual(re.findall(r'data-part="legend" data-class="(\w+)"', svg), ["hi", "mid", "lo"])
        title = next(x for x in composed["sections"] if x["id"] == "map")["title"]
        self.assertIn("东边的偏高", title); self.assertIn("{mp_se}", title)
        self.assertIn(len([k for k in composed["facts"] if k.startswith("mp_")]), (6, 7))  # the highest and the lowest three, and the middle class's example if none of them is in it
        bare = re.sub(r"<[^>]+>", "", re.sub(r"<(span|tspan)[^>]*data-src=[^>]*>[^<]*</\1>", "", svg))
        self.assertFalse(re.search(r"[0-9]", bare), bare)
        self.assertIn('data-module-id="map"', page_html)

    def test_map_eight_economies_on_the_world(self):
        req, names = self._wb8()
        mp = next(c for c in FN.candidates(req)[1] if c["id"] == "map")
        composed, facts, bodies, page_html = self._page(req, names, ["map", "spread"])
        svg = bodies["member_map"]
        self.assertEqual(len(re.findall(r'<path [^>]*data-code=', svg)), 8)
        self.assertEqual(len(composed["leaves"]["member_map"]["cells"]), 8)
        for key in ("mp_usa", "mp_ind"): self.assertIn(key, composed["facts"])
        self.assertIn("map", [x["id"] for x in composed["sections"]]); self.assertGreater(mp["score"], 0)

    def test_map_needs_points_for_eight_members_and_a_difference(self):
        req, _ = eu_request()
        why = lambda r: {d["angle"]: d["why"] for d in FN.candidates(r)[2]}.get("map")
        self.assertEqual(why(req), "the request gives no points for the members")
        seven = {c: list(geo.PT[c]) for c in list(EU_MEMBERS)[:7]}
        self.assertEqual(why({**req, "points": seven}), "fewer than 8 members with a point")
        flat = {**req, "points": self._points(EU_MEMBERS), "rows": [dict(r, value=5.0) if r["dims"].get("geo") in EU_MEMBERS else r for r in req["rows"]]}
        self.assertEqual(why(flat), "every member holds the same value")

    def test_map_title_says_which_side_is_higher(self):
        req, _ = eu_request()
        pts = self._points(EU_MEMBERS)
        east = {c: 10.0 + 2 * pts[c][0] for c in EU_MEMBERS}  # the value follows the longitude
        rows = [dict(r, value=round(east[r["dims"]["geo"]], 3)) if r["dims"].get("geo") in EU_MEMBERS else r for r in req["rows"]]
        composed = FN.compose({**req, "rows": rows, "points": pts, "picks": ["path", "map"]})
        self.assertIn("东边的偏高", next(x for x in composed["sections"] if x["id"] == "map")["title"])
        west = {c: 10.0 - 2 * pts[c][0] for c in EU_MEMBERS}
        rows = [dict(r, value=round(west[r["dims"]["geo"]], 3)) if r["dims"].get("geo") in EU_MEMBERS else r for r in req["rows"]]
        composed = FN.compose({**req, "rows": rows, "points": pts, "picks": ["path", "map"]})
        self.assertIn("西边的偏高", next(x for x in composed["sections"] if x["id"] == "map")["title"])

    def test_layout_side_stack_pair_and_the_knobs(self):
        import re as _re
        lay_of = lambda html: dict(_re.findall(r'data-id="([a-z_]+)" data-layout="([a-z]+)"', html))
        widths = lambda html: {m.group(1): int(m.group(2)) for m in _re.finditer(r'data-module-id="([a-z_]+)" data-layer="[a-z_]+"(?: style="[^"]*")?><svg[^>]*width="(\d+)"', html)}
        req, names = eu_chain_request()
        req["chain"] = [req["chain"][0], req["chain"][2]]
        _, _, _, page_html = self._page(req, names, ["path", "chain", "members", "spread"])
        lay = dict(_re.findall(r'data-id="([a-z_]+)" data-layout="([a-z]+)"', page_html))
        self.assertEqual(lay, {"bignums": "bare", "thesis": "bare", "legend": "bare", "path": "side", "chain": "stack", "members": "side", "spread": "side", "notes": "bare"})
        self.assertEqual(widths(page_html), {"path": 716, "chain": 1140, "members": 716, "spread": 716})  # 1140 - 36 - 388
        self.assertIn('style="--tw:388px;--gut:36px;height:', page_html)
        # two paired pictures share a row, half the page less half the gutter each
        wreq, wnames = wb_request()
        picks = ["spread", "rank", "ends", "members"]  # the lagging arc's order: the rank and the ends come one after the other
        _, _, _, page_html = self._page(wreq, wnames, picks)
        pair = {m[0]: (float(m[1]), float(m[2]), float(m[3])) for m in _re.findall(r'data-id="(ends|rank)" data-layout="pair" style="left:([\d.]+)px;top:([\d.]+)px;width:([\d.]+)px', page_html)}
        self.assertEqual(sorted(pair), ["ends", "rank"]); self.assertEqual(pair["rank"][0], 0); self.assertEqual(pair["ends"][0], 552 + 36)  # one row: the same top, the second a half and a gutter along
        self.assertEqual(pair["ends"][1], pair["rank"][1])
        self.assertEqual({k: v for k, v in widths(page_html).items() if k in ("ends", "rank")}, {"ends": 552, "rank": 552})
        # the knobs: stack puts every picture across the page, pair off keeps the two apart, a share moves the words' column
        _, _, _, stacked = self._page(wreq, wnames, picks, style={"story_layout": {"layout": "stack"}})
        self.assertEqual(set(_re.findall(r'data-id="[a-z_]+" data-layout="([a-z]+)"', stacked)), {"bare", "stack"})
        self.assertEqual(set(widths(stacked).values()), {1140})
        _, _, _, apart = self._page(wreq, wnames, picks, style={"story_layout": {"pair": "off", "text_share": 0.4}})
        self.assertEqual(lay_of(apart)["ends"], "side")
        self.assertEqual(widths(apart)["ends"], 1140 - round(1140 * 0.4) - 36)  # pair off: the ends go beside their words
        self.assertIn("--tw:456px", apart)
        self.assertEqual(lay_of(apart)["spread"], "stack")  # the winners and losers need 680 px: beside a wider words' column they go across the page

    # ---------------------------------------------------------------- the short notes and the legend

    def test_notes_are_the_sections_own_facts_two_a_chart_by_default(self):
        import re as _re
        req, names = eu_chain_request()
        req["chain"] = [req["chain"][0], req["chain"][2]]
        req["points"] = self._points(EU_MEMBERS)
        picks = ["path", "chain", "map", "members"]
        composed, facts, bodies, page_html = self._page(req, names, picks)
        sect = lambda sid: _re.search(rf'<section class="sec" data-id="{sid}" .*?</section>', page_html, _re.S).group(0)
        for sid in ("path", "chain", "map", "members"):
            notes = _re.findall(r'<li class="note"><b class="n"><span data-src="(fact:[a-z0-9_]+)(?:\.wu)?">', sect(sid))   # .wu: its group's width
            self.assertEqual(len(notes), 2, sid)  # the knob's default
            data = composed["leaves"][{"path": "target_path", "chain": "event_chain", "map": "member_map", "members": "small_multiples"}[sid]]
            self.assertEqual(notes, [n["num"] for n in data["notes"][:2]], sid)
            for n in data["notes"]: self.assertIn(n["num"][5:], composed["facts"], (sid, n))  # a fact the page declares (the section's angle's)
        bare = _re.sub(r"<[^>]+>", "", _re.sub(r"<(span|tspan)[^>]*data-src=[^>]*>[^<]*</\1>", "", "".join(_re.findall(r'<ul class="notes".*?</ul>', page_html, _re.S))))
        self.assertFalse(_re.search(r"[0-9]", bare), bare)
        # the knobs: none, one, three (no section has a third that adds a number), the leader and the size
        _, _, _, none = self._page(req, names, picks, style={"story_layout": {"notes": 0}})
        self.assertNotIn('class="notes"', none)
        _, _, _, one = self._page(req, names, picks, style={"story_layout": {"notes": 1}})
        self.assertEqual(len(_re.findall(r'<li class="note">', one)), 4)
        _, _, _, three = self._page(req, names, picks, style={"story_layout": {"notes": 3, "lead": 48, "note_size": 16}})
        self.assertEqual(len(_re.findall(r'<li class="note">', three)), 2 + 2 + 2 + 2)  # each angle writes two notes
        self.assertIn("--lead:48px;--ns:16px", three)
        self.assertGreater(len(_re.findall(r'<li class="note">', page_html)), len(_re.findall(r'<li class="note">', one)))

    def _srcs(self, segs):
        return {x["src"] for x in segs if isinstance(x, dict) and "src" in x}

    def test_every_note_prints_a_number_its_title_and_text_do_not(self):
        """The notes of every angle, on the EU and the World Bank shapes: a note adds a ledger number its section's title and text
        do not print, and says what it is in words of its own."""
        import re as _re
        base = lambda src: _re.sub(r"\.(n|r)$", "", src)
        req, names = eu_chain_request()
        req["chain"] = [req["chain"][0], req["chain"][2]]
        req["points"] = self._points(EU_MEMBERS)
        wreq, wnames = self._wb8()
        seen = set()
        for r, picks in ((req, ["path", "need", "rank", "ends"]), (req, ["chain", "map", "members", "spread"]),
                         (wreq, ["map", "ends", "rank", "spread"]), (wreq, ["members", "rank"])):
            composed = FN.compose({**r, "picks": picks})
            for sec in composed["sections"]:
                data = composed["leaves"][sec["layer"]]
                if not sec.get("title"): continue
                printed = {base(x) for x in self._srcs(sec["title"]) | self._srcs(sec.get("text") or [])}
                for n in data.get("notes", []):
                    mine = {base(n["num"])} | {base(x) for x in self._srcs(n["text"])}
                    self.assertTrue(mine - printed, (sec["id"], n["num"], "says again what the title and the text print"))
                    self.assertIn(n["num"][5:], composed["facts"])
                    self.assertTrue(len(n["text"]) >= 1 and any("w" in x or "word" in x for x in n["text"]), (sec["id"], n["num"], "says nothing of what it is"))
                    seen.add(sec["id"])
        self.assertEqual(seen, {"path", "need", "rank", "ends", "chain", "map", "members", "spread"})

    def test_a_note_that_only_says_again_is_refused_by_the_page(self):
        req, names = eu_chain_request()
        def again(composed):  # the old rank note: the position the title already prints
            sec = next(x for x in composed["sections"] if x["id"] == "rank")
            data = composed["leaves"]["rankbar"]
            data["notes"] = [{"num": "fact:pos", "text": FN.ST("story.note.rank.hi", hi="SE", w="EU27_2020", rw="r_eu27_2020")}] + data["notes"]
        bad = self._page(req, names, ["path", "rank"], edit=again, refused=True)
        self.assertTrue(bad, "the page took a note that only says again")
        self.assertIn("already prints", str(bad[0])); self.assertIn("rankbar's note 1", str(bad[0]))
        # the notes the angles write now are no such note
        self.assertEqual(self._page(req, names, ["path", "rank"], refused=True), [])

    def _many(self, n, wb=False):
        """The EU shape with n members (the whole among them), or the world shape with n economies."""
        import random
        r = random.Random(5)
        old = (globals()["EU_MEMBERS"], globals()["EU_NAMES"], globals()["WB"], globals()["WB_NAMES"])
        try:
            if wb:
                globals()["WB"] = {f"W{i:02d}": (r.uniform(3, 18), r.uniform(-0.15, 0.2)) for i in range(n)}
                globals()["WB_NAMES"] = {c: f"经济{chr(0x4e00 + i)}" for i, c in enumerate(globals()["WB"])}
                return wb_request()
            globals()["EU_MEMBERS"] = {f"X{i:02d}": (r.uniform(8, 55), r.uniform(-0.1, 0.9)) for i in range(n)}
            globals()["EU_NAMES"] = {"EU27_2020": "欧盟", **{c: f"成员{chr(0x4e00 + i)}" for i, c in enumerate(globals()["EU_MEMBERS"])}}
            return eu_request()
        finally:
            globals()["EU_MEMBERS"], globals()["EU_NAMES"], globals()["WB"], globals()["WB_NAMES"] = old

    def test_a_long_rank_folds_on_the_page_and_a_short_one_does_not(self):
        import re as _re
        omits = {False: "中间的成员未画出", True: "中间的经济体未画出"}   # the members' word is the table's: geo members, World Bank economies
        # a bar of every fill the rank draws: the accent, the grey, the classes' tones and the ink of a marked row its headline does not lead with
        rects = lambda html: len(_re.findall(r'<rect [^>]*fill="(?:var\(--(?:accent|t-sec|t-title)\)|var\(--cls-\d, color-mix[^"]*|color-mix[^"]*)"(?! data-part="legend)', _re.search(r'<svg class="rankbar.*?</svg>', html, _re.S).group(0)))   # the bars (a class swatch is no bar)
        def expect(req, composed):  # the rows a fold keeps and the lines between them, worked out from the rank's data
            d = composed["leaves"]["rankbar"]; val = {r["src"]: r["value"] for r in req["rows"]}
            order = sorted(d["rows"], key=lambda r: -float(val[r["value"]]))
            keep = [i for i, r in enumerate(order) if i < 10 or i >= len(order) - 5 or r["code"] == d["highlight"]]
            return len(keep), sum(1 for a, b in zip(keep, keep[1:]) if b != a + 1)
        for tag, n, wb in (("EU 26", 26, False), ("world 24", 24, True)):
            req, names = self._many(n, wb)
            composed, _, bodies, page_html = self._page(req, names, ["ends", "rank"] if wb else ["path", "rank"])
            self.assertEqual(len(composed["leaves"]["rankbar"]["rows"]), n + (0 if wb else 1), tag)  # the data keeps every member
            kept, lines = expect(req, composed)
            self.assertEqual((rects(page_html), page_html.count(omits[wb])), (kept, lines), tag)
            self.assertTrue(kept in (15, 16) and lines >= 1, (tag, kept, lines))  # 10 + the highlighted row (unless one of the ten or the five) + 5
        req, names = self._many(19)  # 19 members and the whole: 20 rows, at most fold_over: every row stays
        _, _, _, page_html = self._page(req, names, ["path", "rank"])
        self.assertEqual((rects(page_html), page_html.count(omits[False])), (20, 0))
        req, names = self._many(20)  # 21 rows: folds
        composed, _, _, page_html = self._page(req, names, ["path", "rank"])
        self.assertEqual((rects(page_html), page_html.count(omits[False])), expect(req, composed))
        req, names = eu_request()  # the nine members of the shape: no fold
        _, _, _, page_html = self._page(req, names, ["path", "rank"])
        self.assertEqual((rects(page_html), page_html.count(omits[False])), (10, 0))

    def test_the_legend_follows_the_pictures_on_the_page(self):
        import re as _re
        req, names = eu_chain_request()
        req["chain"] = [req["chain"][0], req["chain"][2]]
        req["points"] = self._points(EU_MEMBERS)
        _, _, _, page_html = self._page(req, names, ["path", "chain", "map", "members"])
        leg = _re.search(r'<div class="legend"[^>]*>.*?</div></section>', page_html, _re.S).group(0)
        self.assertEqual(_re.findall(r'<span class="sw ([a-z]+)">', leg), ["dash", "pale", "ramp", "band"])  # (12-02: no accent line) in the pictures' order (the in-time arc's: path, members, map, chain)
        self.assertLess(page_html.index('data-id="thesis"'), page_html.index('data-id="legend"')); self.assertLess(page_html.index('data-id="legend"'), page_html.index('data-id="path"'))
        self.assertFalse(_re.search(r"[0-9]", _re.sub(r"<[^>]+>", "", leg)))
        _, _, _, off = self._page(req, names, ["path", "chain", "map", "members"], style={"story_layout": {"legend": "off"}})
        self.assertNotIn('data-id="legend"', off)

    def test_words_with_no_ledger_entry_are_html_over_the_picture(self):
        import re as _re
        req, names = eu_chain_request()
        req["chain"] = [req["chain"][0], req["chain"][2]]
        req["points"] = self._points(EU_MEMBERS)
        composed, _, bodies, page_html = self._page(req, names, ["path", "chain", "map", "members"])
        # one overlay in each picture that has such words and one over the text blocks, each span placed in the picture's pixels
        self.assertEqual(len(_re.findall(r'<div class="ov" style="width:\d+px;height:\d+px">', page_html)), 6)  # four charts, the thesis, the notes
        spans = _re.findall(r'<span style="left:[\d.]+px;top:[-\d.]+px;font-size:[\d.]+px;[^>]*>([^<]*)</span>', page_html)
        self.assertIn("可再生能源占比", spans); self.assertIn("随后", spans); self.assertIn(FN.WD.WORDS["story.notes.title"], spans); self.assertNotIn("怎么读", "".join(spans))
        self.assertFalse([x for x in spans if _re.search(r"[0-9]", x)], "a digit in a word over a picture")
        for n, body in bodies.items():  # none of those words is left in an svg
            if n != "bignums": self.assertNotIn(">随后<", body)
        self.assertIsNone(K.OVERLAY)  # the diversion is the story leaves' own: outside a story leaf's draw every text is a <text>

    def test_the_overlay_words_are_told_to_layer_1_as_the_page_lays_them(self):
        """Each story svg layer's reply holds `words`: the very lines the page puts over the picture (same place, size, text), none with a
        digit, in the texts' own terms; a layer that draws none says none."""
        import re as _re
        req, names = eu_chain_request()
        req["chain"] = [req["chain"][0], req["chain"][2]]
        req["points"] = self._points(EU_MEMBERS)
        composed, _, bodies, page_html = self._page(req, names, ["path", "chain", "map", "members"])
        told = [w for ws in self.words.values() for w in ws]
        self.assertGreater(len(told), 10)
        self.assertTrue(set(self.words) >= {"event_chain", "target_path"}, set(self.words))
        for w in told:
            self.assertEqual(set(w), {"text", "x", "y", "size", "anchor", "baseline", "rot"})
            self.assertFalse(_re.search(r"[0-9]", w["text"]), w)
            self.assertTrue(w["size"] > 0 and w["x"] >= 0 and w["y"] > 0, w)
        placed = _re.findall(r'<span style="left:([\d.]+)px;top:([-\d.]+)px;font-size:([\d.]+)px;[^>]*>([^<]*)</span>', page_html)
        # layer 1 is told the words at the page's coordinates (the layer's translate); the page puts them in the picture's own pixels
        at = {n: tuple(float(v) for v in _re.match(r'<g transform="translate\(([-\d.]+),([-\d.]+)\)">', bodies[n]).groups()) for n in self.words}
        as_page = lambda n, w: (f'{w["x"] - at[n][0]:.1f}', f'{w["y"] - at[n][1] - w["size"] * 0.88:.1f}', f'{w["size"]:g}', w["text"])
        self.assertEqual(sorted(as_page(n, w) for n, ws in self.words.items() for w in ws), sorted(placed))  # one to one with what the page puts over the pictures
        # the svgs themselves say no such word, and no <text> of theirs stands in for one
        for n, ws in self.words.items():
            left = {x["text"] for x in run.drawn(bodies[n])[0]}
            self.assertFalse(left & {w["text"] for w in ws}, n)

    def _layout_checked(self, page_html):
        """The size phase's layout, read back off the page and the replies: sections in disjoint boxes inside the page, each picture where its
        layer's translate puts it (the layer 1's coordinates), every text and word of every layer on the page and none over another."""
        import re as _re
        W, H = self.size["w"], self.size["h"]
        self.assertEqual(W, 1140); self.assertEqual(_re.search(r'class="story" data-layout="arc" style="[^"]*;height:([\d.]+)px', page_html)[1], f"{H:g}")
        boxes = {m[0]: tuple(float(v) for v in m[1:]) for m in _re.findall(r'<section class="sec" data-id="([a-z_]+)" data-layout="[a-z]+"(?: data-[a-z]+="[a-z_: ]*")* style="left:([\d.]+)px;top:([\d.]+)px;width:([\d.]+)px;height:([\d.]+)px"', page_html)}
        self.assertGreaterEqual(len(boxes), 6)
        rect = lambda b: (b[0], b[1], b[0] + b[2], b[1] + b[3])
        hit = lambda a, b: a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
        ids = sorted(boxes)
        for i, a in enumerate(ids):
            self.assertTrue(rect(boxes[a])[2] <= W + 0.01 and rect(boxes[a])[3] <= H + 0.01, (a, boxes[a], W, H))
            for b in ids[i + 1:]: self.assertFalse(hit(rect(boxes[a]), rect(boxes[b])), (a, b, boxes[a], boxes[b]))
        placed = 0
        for chunk in page_html.split('<section class="sec" data-id="')[1:]:
            sid = chunk[:chunk.index('"')]
            m = _re.search(r'data-layer="([a-z_]+)" style="left:([\d.]+)px;top:([\d.]+)px"><svg[^>]*width="([\d.]+)" height="([\d.]+)"', chunk)
            if not m: continue
            layer, fx, fy, w, h = m[1], float(m[2]), float(m[3]), float(m[4]), float(m[5])
            x0, y0 = boxes[sid][0] + fx, boxes[sid][1] + fy
            t = _re.match(r'<g transform="translate\(([-\d.]+),([-\d.]+)\)">', self.replies[layer]["svg"])
            self.assertEqual((float(t[1]), float(t[2])), (round(x0, 1), round(y0, 1)), layer)  # the layer reports where the page puts its picture
            self.assertTrue(fx + w <= boxes[sid][2] + 0.01 and fy + h <= boxes[sid][3] + 0.01, (sid, fx, fy, w, h, boxes[sid]))  # the picture is inside its box
            placed += 1
        self.assertGreaterEqual(placed, 4)
        for n, g in self.replies.items():  # the page holds each drawn svg byte for byte, once (the page check's rule), and draws nothing of its own in its svgs
            if g.get("svg"): self.assertEqual(page_html.count(g["svg"]), 1, n)
        for svg in _re.findall(r'<svg class="[a-z_]+[ "].*?</svg>', page_html, _re.S):
            rest = svg
            for g in self.replies.values():
                if g.get("svg"): rest = rest.replace(g["svg"], "")
            self.assertNotRegex(_re.sub(r"^<svg[^>]*>", "", rest), r"<(text|line|path|rect|circle)\b")
        for a in _re.findall(r'<svg\b[^>]*role="img"[^>]*>', page_html):  # every picture is named and described (the completion gate's text check)
            self.assertRegex(a, r'aria-label="[^"]+"', a)
            sid = _re.search(r'aria-describedby="([^"]+)"', a)
            self.assertTrue(sid, a)
            desc = _re.search(r'<p id="%s" hidden>(.*?)</p>' % _re.escape(sid[1]), page_html, _re.S)
            self.assertTrue(desc and desc[1].split("<", 1)[0].strip(), a)  # as the completion gate reads it: the words before the first tag
        # every text and word of every layer lies on the page and over no other: layer 1's rules, over the page
        items = []
        for n, g in self.replies.items():
            for t in (g.get("texts") or []) + (g.get("words") or []):
                sz = t["size"]; tw_ = K.tw(t["text"], sz); x = t["x"] - (tw_ if t["anchor"] == "end" else tw_ / 2 if t["anchor"] == "middle" else 0)
                items.append((n, t["text"], (x, t["y"] - sz * 0.8, x + tw_, t["y"] + sz * 0.25)))
        self.assertGreater(len(items), 40)
        for n, tx, b in items: self.assertTrue(-1 <= b[0] and b[2] <= W + 1 and -1 <= b[1] and b[3] <= H + 1, (n, tx, b))
        for i, (n1, t1, b1) in enumerate(items):
            for n2, t2, b2 in items[i + 1:]:
                if n1 != n2: self.assertFalse(hit(b1, b2), f"{n1} {t1!r} over {n2} {t2!r}")

    def test_the_layout_is_the_page_each_layer_reports_in_its_place(self):
        """Two data shapes: the EU chain page (side, stack, bare) and the world page (a pair row)."""
        req, names = eu_chain_request()
        req["chain"] = [req["chain"][0], req["chain"][2]]
        req["points"] = self._points(EU_MEMBERS)
        _, _, _, page_html = self._page(req, names, ["path", "chain", "map", "members"])
        self._layout_checked(page_html)
        wreq, wnames = self._wb8()
        _, _, _, page_html = self._page(wreq, wnames, ["map", "ends", "rank", "spread"])
        self.assertIn('data-layout="pair"', page_html)
        self._layout_checked(page_html)

    def test_the_declared_intent_is_what_the_page_lays_out(self):
        """The composed page's intent (knobs.spec.intent) read back off the drawn page as layer 1 reads it (next_run layout_check), over two data
        shapes (a page of single rows, a page with a pair row): the root's layout, the sections in order with the legend set aside, no more
        sections at one top than the row may hold."""
        req, names = eu_chain_request()
        req["chain"] = [req["chain"][0], req["chain"][2]]
        wreq, wnames = self._wb8()
        for req, names, picks, cols in ((req, names, ["path", "chain", "members", "spread"], 1), (wreq, wnames, ["map", "ends", "rank", "spread"], 2)):
            composed, _, _, page_html = self._page(req, names, picks)
            declared = FN.as_fill(composed)["knobs"]["spec"]["intent"]
            secs = re.findall(r'<section class="sec" data-id="([a-z_]+)"[^>]*?top:([\d.]+)px[^>]*>', page_html)
            aside = re.findall(r'<section class="sec" data-id="([a-z_]+)"[^>]*data-aside="[a-z]+"', page_html)
            self.assertEqual(aside, ["legend"])
            kept = [(i, t) for i, t in secs if i not in aside]
            tops = [t for _, t in kept]
            self.assertEqual(max(tops.count(t) for t in tops), cols)
            self.assertLessEqual(cols, declared["columns"])
            measured = {"layout": re.search(r'<div class="story[^"]*" data-layout="([a-z]+)"', page_html)[1], "sections": [i for i, _ in kept]}
            self.assertEqual({**measured, "columns": declared["columns"], "opening": True}, declared)   # the opening is measured on the published page

    def test_rank_needs_five_members(self):
        req, _ = wb_request()
        few = {**req, "rows": [r for r in req["rows"] if r["dims"]["country"] in ("USA", "DEU", "CHN", "IND")], "main": {**req["main"], "members": None}}
        self.assertEqual({d["angle"]: d["why"] for d in FN.candidates(few)[2]}["rank"], "fewer than 5 members")

    def test_rank_page_draws_the_whole_in_the_accent(self):
        """Through the real child: the rank bar's accent row is the one its data names (story.rank_style)."""
        import json, subprocess
        req, names = eu_request()
        composed = FN.compose({**req, "picks": ["rank", "path"]})
        rows, facts = ledger(req, composed, names)
        spec = {"title": composed["title"], "kicker": "k", "dek": composed["dek"], "end": composed["end"], "source": "s", "refs": [], "facts": composed["facts"], "sections": composed["sections"],
                "tables": {t: {"id": t} for t in sorted({r["table"] for r in req["rows"]})}, "fmts": {**FMT_DEFS, "n": {"scale": 1, "dec": 0, "suffix": ""}, "time": {}},
                "hero": {"data": {}, "leaves": composed["leaves"]}}
        line = lambda **kv: json.dumps({"node": "page_story", "panel": {"w": 1140, "h": 0, "frame": None}, "rows": rows,
                                        "knobs": {"spec": spec, "labels": names}, **kv}, ensure_ascii=False)
        layers = [x["layer"] for x in composed["sections"]]
        lines = [line(phase="size")] + [line(layer=n) for n in layers]
        go = lambda ls: [json.loads(x) for x in subprocess.run([sys.executable, "-I", "-B", run.__file__], input="\n".join(ls) + "\n",
                                                               capture_output=True, text=True, timeout=120, check=True).stdout.splitlines()]
        got = go(lines)
        self.assertFalse([g for g in got if "refused" in g or "error" in g], got)
        self.assertEqual(panel_faults(layers, got), [], "layer 1's panel checks")
        rank = got[1 + layers.index("rankbar")]["svg"]
        accents = re.findall(r'<rect [^>]*fill="var\(--accent\)"', rank)
        self.assertEqual(len(accents), 1)  # one accent bar: the whole's; the others grey
        last = go(lines + [json.dumps({"phase": "page", "layers": {n: g.get("svg") or g.get("html") for n, g in zip(layers, got[1:])}, "sizes": {}}, ensure_ascii=False)])[-1]
        self.assertIn("html", last, last)

    def test_refusals(self):
        req, _ = eu_request()
        for picks, why in ((["path", "nope"], "not a candidate"), (["path", "path"], "picked twice"), (["path"], "two to four")):
            with self.assertRaisesRegex(FN.Refused, why):
                FN.compose({**req, "picks": picks})
        with self.assertRaisesRegex(FN.Refused, "no times format"):
            FN.candidates({**req, "fmts": {"value": "x", "year": "yr"}})
        # a digit in the measure words: refused where the table has no reviewed short name to name the measure by (12-01: with one, the
        # words are never printed and the page names the measure by it: ColumnSmallMultiples)
        short, FN.short_measure = FN.short_measure, lambda t: None
        try:
            with self.assertRaisesRegex(FN.Refused, "digit"):
                FN.candidates({**req, "words": {"measure": "前20国", "unit": "%"}})
        finally: FN.short_measure = short

    def test_child_protocol(self):
        """A line in, a line out, as next_leaf's child protocol asks: two requests, two replies, a bad line refused."""
        import json, subprocess
        req, _ = eu_request()
        lines = json.dumps(req) + "\nnot json\n" + json.dumps({**req, "mode": "compose", "picks": ["path", "need"]}) + "\n"
        got = subprocess.run([sys.executable, "-I", "-B", FN.__file__], input=lines, capture_output=True, text=True, timeout=60)
        out = [json.loads(x) for x in got.stdout.splitlines()]
        self.assertEqual(len(out), 3)
        self.assertEqual(sorted(c["id"] for c in out[0]["candidates"]), ["below", "ends", "level", "members", "movers", "need", "overtake", "pace", "path", "rank", "spread"])
        self.assertIn("not JSON", out[1]["refused"][0])
        # the in-time arc needs a finding on who lags: the best of the members' comparisons is added (the spread, here)
        self.assertEqual([s["layer"] for s in out[2]["knobs"]["spec"]["sections"]], ["bignums", "thesis_claims", "target_path", "gap_axis", "winners_losers", "risk_notes"])
        self.assertEqual(sorted(out[2]["knobs"]["spec"]["hero"]["leaves"]), ["bignums", "gap_axis", "risk_notes", "target_path", "thesis_claims", "winners_losers"])
        # the child gives the spec's facts, sections, leaf data and headline words and its declared layout only: rows, formats and names are layer 1's
        self.assertEqual(list(out[2]), ["knobs"])
        self.assertEqual(list(out[2]["knobs"]), ["spec"])
        self.assertEqual(sorted(out[2]["knobs"]["spec"]), ["dek", "end", "facts", "hero", "intent", "sections", "title"])

    def test_differences_and_paces_take_the_delta_format(self):
        """A pace, a step or a gap of a share prints in its own format (points), a level or a projection in the value's."""
        req, _ = eu_request()
        defs = {**FMT_DEFS, "pp": {"scale": 1, "dec": 1, "suffix": " pp"}}
        page = FN.compose({**req, "fmts": {**FMTS, "delta": "pp"}, "fmt_defs": defs, "picks": ["path", "need", "spread"]})
        fmt = {k: q["fmt"] for k, q in page["facts"].items()}
        self.assertEqual({k for k, f in fmt.items() if f == "pp"} >= {"past", "recent", "best", "need", "gap_now", "lowg", "topg"}, True)
        self.assertEqual((fmt["now"], fmt["p_best"], fmt["goal"], fmt["need_x"]), ("x", "x", "x", "times"))
        # a year in a wording is {k.t} (it prints its own year word), in a segment the bare year then the table's year word
        self.assertNotIn("} 年", "".join(s.get("title", "") + s.get("text", "") for s in page["sections"]))
        self.assertIn({"word": "story.year"}, page["leaves"]["target_path"]["runs"][0]["label"])

    def test_ticks_as_next_facts(self):
        # next_facts ticks_step_in_the_printed_unit's cases: a top of 42.5 at one place steps by 10; 2 at no place by 1
        self.assertEqual(FN.ticks(42.5, {"dec": 1}), [10.0, 20.0, 30.0, 40.0, 50.0])   # the last at or past the top (12-05)
        self.assertEqual(FN.ticks(2, {"dec": 0}), [1.0, 2.0])

    # ---------------------------------------------------------------- the three data-representation angles

    NEW = {"movers": "change_dots", "overtake": "rank_slope", "tiles": "tile_map"}

    def test_the_three_new_angles_stand_on_two_shapes_and_say_why(self):
        for name, mk in (("eu27", eu27_request), ("wb12", wb12_request)):
            req, _ = mk()
            _, cands, dropped = FN.candidates(req)
            by = {c["id"]: c for c in cands}
            for aid, layer in self.NEW.items():
                self.assertIn(aid, by, (name, aid, dropped))
                self.assertEqual(by[aid]["layer"], layer)
                self.assertTrue(0 < by[aid]["score"] <= 1, (name, aid))
                self.assertGreaterEqual(len(by[aid]["why"]), 3)
            self.assertEqual([c["score"] for c in cands], sorted((c["score"] for c in cands), reverse=True))
            self.assertLessEqual(len(cands), FN.TOP_K)
        # every angle names its own leaf: a page tells each at most once (level shares pair_bars with ends: place_leaves keeps the first)
        _, cands, _ = FN.candidates(eu27_request()[0])
        cands = [c for c in cands if c["id"] != "level"]
        self.assertEqual(len({c["layer"] for c in cands}), len(cands))

    def test_movers_the_rows_the_accent_the_whole_and_the_notes(self):
        req, names = eu27_request()
        _, cands, _ = FN.candidates(req)
        mv = next(c for c in cands if c["id"] == "movers")
        ch = {c: b - a for c, (a, b) in ((c, (self._at(req, c, "2005"), self._at(req, c, "2024"))) for c in EU27)}
        big = max(ch, key=lambda c: (abs(ch[c]), c))
        self.assertEqual(mv["why"]["biggest"], big)
        data = mv["data"]
        self.assertEqual(data["accent"][0], big)
        self.assertEqual(data["ref"], "EU27_2020")
        codes = [r["code"] for r in data["rows"]]
        self.assertEqual(len(codes), FN.DOTS_MAX + 1)   # the 16 largest rises and falls, then the whole
        order = sorted(ch, key=lambda c: (-ch[c], c))
        self.assertEqual(codes[:-1], order[:8] + order[-8:])
        self.assertIn("omit", data)
        # nine members are all drawn and no line says some are left out
        small, _ = eu_request()
        s2 = next(c for c in FN.candidates(small)[1] if c["id"] == "movers")
        self.assertNotIn("omit", s2["data"]); self.assertEqual(len(s2["data"]["rows"]), 10)
        # the notes: the far end of the order and the whole's change, neither printed by the title
        self.assertEqual([n["num"] for n in mv["anns"]], ["fact:mv_do", "fact:mv_dw"])
        composed, facts, drawn = draw_all(self, req, names, ["movers", "tiles"])
        self.assertAlmostEqual(facts["mv_dw"]["v"], 24.6 - 10.2, places=2)
        self.assertGreater(facts["mv_do"]["v"], 0)
        # the rows keep the order of the change in the picture, the whole among them
        got = re.findall(r'<line [^>]*data-code="([A-Z0-9_]+)"', drawn["change_dots"])
        chw = {**ch, "EU27_2020": 24.6 - 10.2}
        self.assertEqual(got, sorted(got, key=lambda c: (-chw[c], c)))

    def _at(self, req, code, year):
        return next(float(r["value"]) for r in req["rows"] if r["dims"].get(req["main"]["by"]) == code and r["time"] == year and r["table"] == req["main"]["table"])

    def test_movers_without_a_whole_names_the_member_that_led_at_the_start(self):
        req, names = wb12_request()
        mv = next(c for c in FN.candidates(req)[1] if c["id"] == "movers")
        self.assertNotIn("ref", mv["data"])
        lead = max(WB12, key=lambda c: (self._at(req, c, "2010"), c))
        notes = [n["num"] for n in mv["anns"]]
        self.assertEqual(notes[0], "fact:mv_do")
        if lead not in mv["data"]["accent"]: self.assertEqual(notes, ["fact:mv_do", "fact:mv_dl"])
        composed, facts, drawn = draw_all(self, req, names, ["movers", "overtake"])
        self.assertTrue(all(v["v"] > 0 for k, v in facts.items() if k in ("mv_do", "mv_dl")))
        self.assertIn("降", FN.WD.WORDS["story.note.mv.down_most"])

    def test_movers_is_dropped_with_its_why(self):
        req, _ = eu27_request()
        why = lambda r: {d["angle"]: d["why"] for d in FN.candidates(r)[2]}.get("movers")
        few = {c: EU27[c] for c in list(EU27)[:5]}
        self.assertEqual(why(eu27_request(few)[0]), "fewer than 6 members")
        flat = {**req, "rows": [dict(r, value=5.0) if r["dims"].get("geo") in EU27 else r for r in req["rows"]]}
        self.assertIsNotNone(why(flat))
        still = eu27_request()[0]
        first = {r["dims"]["geo"]: r["value"] for r in still["rows"] if r["time"] == "2005" and r["table"] == "nrg_ind_ren"}
        still["rows"] = [dict(r, value=first[r["dims"]["geo"]]) if r["time"] == "2024" and r["table"] == "nrg_ind_ren" else r for r in still["rows"]]
        self.assertEqual(why(still), "no member moved")

    def test_overtake_ranks_are_the_tables_own_and_the_riser_passed_the_named_place(self):
        req, names = eu27_request()
        _, cands, _ = FN.candidates(req)
        ot = next(c for c in cands if c["id"] == "overtake")
        at0 = {c: self._at(req, c, "2005") for c in [*EU27, "EU27_2020"]}
        at1 = {c: self._at(req, c, "2024") for c in at0}
        rank = lambda v: {c: 1 + sum(1 for w in v.values() if w > v[c]) for c in v}
        r0, r1 = rank(at0), rank(at1)
        up, dn = ot["why"]["riser"], ot["why"]["faller"]
        self.assertEqual(ot["why"]["rose"], max(r0[c] - r1[c] for c in r0))
        self.assertEqual((r0[up] - r1[up], r1[dn] - r0[dn]), (ot["why"]["rose"], ot["why"]["fell"]))
        self.assertEqual(len(ot["data"]["rows"]), 28)
        composed, facts, drawn = draw_all(self, req, names, ["overtake", "tiles"])
        for c in at0:   # the printed ranks are the ledger's, which next_facts' position works out over every place of the table
            self.assertEqual(facts[f"ot_a_{c.lower()}"]["v"], r0[c], c); self.assertEqual(facts[f"ot_b_{c.lower()}"]["v"], r1[c], c)
        self.assertEqual(facts["ot_rise"]["v"], ot["why"]["rose"]); self.assertEqual(facts["ot_fall"]["v"], ot["why"]["fell"])
        title = composed["sections"][2]["title"]   # bignums, thesis, then the lead's own section
        over = re.search(r"\{name\.([A-Z0-9_]+)\}", ot["title"] and FN.wording(ot["title"]).split("超过了")[1]).group(1)
        self.assertTrue(at0[over] > at0[up] and at1[over] < at1[up], "the riser passed the place the title names")
        self.assertEqual(ot["data"]["accent"], [up, dn]); self.assertEqual(ot["data"]["ref"], "EU27_2020")

    def test_overtake_is_dropped_with_its_why(self):
        why = lambda r: {d["angle"]: d["why"] for d in FN.candidates(r)[2]}.get("overtake")
        req, _ = eu27_request()
        # a place of the table that is no member (NO beside the EU's members) is no place of the slope: nothing dropped, its ranks unchanged
        extra = {**req, "rows": req["rows"] + [row("nrg_ind_ren", {"nrg_bal": "REN"}, "geo", "NO", y, 70.0 + y - 2005) for y in range(2005, 2025)]}
        self.assertIsNone(why(extra))
        ot = lambda r: next(c for c in FN.candidates(r)[1] if c["id"] == "overtake")
        self.assertEqual((ot(extra)["data"]["rows"], ot(extra)["why"]), (ot(req)["data"]["rows"], ot(req)["why"]))
        # the same order at both years: nobody rose two ranks
        order = {c: (50.0 - i, 50.0 - i + 5.0) for i, c in enumerate(list(EU27)[:8])}
        self.assertEqual(why(eu27_request(order)[0]), "no place rose two ranks or more")
        few = {c: EU27[c] for c in list(EU27)[:3]}
        self.assertEqual(why(eu27_request(few)[0]), "fewer than 6 or more than 30 places")
        gap = eu27_request()[0]   # the whole has no value at the last year the members share
        gap["rows"] = [r for r in gap["rows"] if not (r["dims"].get("geo") == "EU27_2020" and r["time"] == "2024")]
        self.assertEqual(why(gap), "a place lacks a value at the first or the last year")

    def test_an_aggregate_row_beside_the_members_changes_no_rank_or_count(self):
        """The rows a page reads may hold an aggregate beside the request's members (a World Bank table's World, WLD, which the flow's rows
        keep so that a question may name it; a Eurostat table's EA20 beside the EU's whole): every candidate, and every position, n and
        count fact of the composed pages, worked out from the rows as next_facts does, is the same with that row as without it, and each
        rank still stands among the members (and the whole) alone. Its value is the members' sum, so counted it would rank first."""
        cases = ((wb12_request, "WLD", "country", (["overtake", "rank", "movers"], ["rank", "below", "tiles"])),
                 (eu27_request, "EA20", "geo", (["overtake", "rank", "movers"], ["rank", "below", "tiles"])),
                 (eu_request, "EA20", "geo", (["path", "rank", "spread"], ["overtake", "level", "members"])))
        for mk, agg, dim, picks in cases:
            req, names = mk()
            t, fixed = req["main"]["table"], req["main"].get("filter", {})
            members = req["main"].get("members") or sorted({r["dims"][dim] for r in req["rows"] if r["table"] == t})
            req["main"]["members"] = list(members)   # the flow's main.members: the real members only (an aggregate is refused there)
            years = sorted({r["time"] for r in req["rows"] if r["table"] == t})
            total = lambda y: sum(float(r["value"]) for r in req["rows"] if r["table"] == t and r["time"] == y and r["dims"][dim] in members)
            wide = {**req, "rows": req["rows"] + [row(t, fixed, dim, agg, int(y), total(y)) for y in years]}
            (_, c0, d0), (_, c1, d1) = FN.candidates(req), FN.candidates(wide)
            self.assertEqual([(c["id"], c["why"], c["about"]) for c in c0], [(c["id"], c["why"], c["about"]) for c in c1], mk.__name__)
            self.assertEqual(d0, d1, mk.__name__)
            ranked = 0
            for p in picks:
                narrow, widened = FN.compose({**req, "picks": p}), FN.compose({**wide, "picks": p})
                self.assertEqual(narrow["facts"], widened["facts"], (mk.__name__, p))
                f0, f1 = ledger(req, narrow, names)[1], ledger(wide, widened, names)[1]
                for k, decl in widened["facts"].items():
                    if decl.get("op") not in ("position", "n", "count"): continue
                    ranked += 1
                    self.assertEqual(f0[k]["v"], f1[k]["v"], (mk.__name__, p, k))
                    if decl["op"] != "count": self.assertNotIn(agg, decl["filter"][decl["by"]], (mk.__name__, k))
            self.assertGreater(ranked, 0, mk.__name__)

    def test_tiles_beat_the_map_in_a_crowd_and_lose_to_it_among_few(self):
        eu, _ = eu27_request(); wb, _ = wb12_request()
        score = lambda r, a: next(c for c in FN.candidates(r)[1] if c["id"] == a)
        t27, m27 = score(eu, "tiles"), score(eu, "map")
        self.assertGreater(t27["score"], m27["score"])
        self.assertEqual(t27["why"]["crowd"], 1.0)
        t12, m12 = score(wb, "tiles"), score(wb, "map")
        self.assertLess(t12["score"], m12["score"])
        self.assertAlmostEqual(t12["why"]["crowd"], 0.25, places=3)
        # the same size, surprise and sturdiness: only the crowd tells them apart
        for k in ("size", "surprise", "sturdy", "gradient", "higher"): self.assertEqual(t27["why"][k], m27["why"][k], k)

    def test_tiles_are_dropped_with_their_why(self):
        why = lambda r: {d["angle"]: d["why"] for d in FN.candidates(r)[2]}.get("tiles")
        eu, _ = eu27_request()
        nopt = {k: v for k, v in eu.items() if k != "points"}
        self.assertEqual(why(nopt), "the request gives no points for the members")
        self.assertEqual(why({**eu, "points": {c: eu["points"][c] for c in list(EU27)[:9]}}), "fewer than 10 members with a point")
        same = {**eu, "points": {c: eu["points"]["SE"] for c in EU27}}
        self.assertEqual(why(same), "two members share one point")
        flat = {**eu, "rows": [dict(r, value=5.0) if r["dims"].get("geo") in EU27 else r for r in eu["rows"]]}
        self.assertEqual(why(flat), "every member holds the same value")
        many = {f"X{i:02d}": (5.0 + i, 9.0 + i * 1.3) for i in range(41)}
        big = eu27_request(many)[0]
        big["points"] = {c: [-10.0 + i * 0.9, 36.0 + (i % 7) * 4.0] for i, c in enumerate(many)}
        self.assertEqual(why(big), "more than 40 members (the tiles would not fit one picture)")

    def test_the_three_new_charts_make_a_page_on_two_shapes(self):
        for mk in (eu27_request, wb12_request):
            req, names = mk()
            composed, facts, bodies, page_html = self._page(req, names, ["movers", "overtake", "tiles"])
            # the movers' extra part (the members at both years on one axis, dot_strip) shows what the movers' own dots show (each
            # member at the first and the last year): one question is answered once, so it goes
            self.assertEqual([x["layer"] for x in composed["sections"]], ["bignums", "thesis_claims", "change_dots", "rank_slope", "tile_map", "risk_notes"])
            for sid in ("movers", "overtake", "tiles"): self.assertIn(f'data-module-id="{sid}"', page_html)
            for layer in ("change_dots", "rank_slope", "tile_map"):
                self.assertTrue(bodies[layer].startswith("<g transform="), layer)   # a picture the page places at its own position
            self._once(page_html)
            # each section's notes: two, the section's own facts
            for sid, layer in self.NEW.items():
                sec = re.search(rf'<section class="sec" data-id="{sid}" .*?</section>', page_html, re.S).group(0)
                n_notes = len(re.findall(r'<li class="note">', sec))   # two by default; with no whole the tiles have one and the movers one unless the member that led is neither end
                self.assertEqual(n_notes, 2 if mk is eu27_request else {"movers": 1, "overtake": 2, "tiles": 1}[sid], (sid, mk.__name__))
            self.assertIn('data-legend="story"', page_html)
            self.assertIn(FN.WD.WORDS["story.legend.map"], page_html)   # the tile map's colours are the map's: one legend line

    def test_a_rank_slope_that_prints_another_rank_than_its_cells_give_is_refused_by_the_child(self):
        req, names = wb12_request()
        def edit(composed):
            rows = composed["leaves"]["rank_slope"]["rows"]
            rows[0]["a_rank"], rows[1]["a_rank"] = rows[1]["a_rank"], rows[0]["a_rank"]
        bad = self._page(req, names, ["overtake", "movers"], edit=edit, refused=True)
        self.assertTrue(bad and "is not the rank its cell gives" in str(bad[0]), bad)

    def test_the_three_new_angles_lead_the_lagging_arc_and_stand_in_its_order(self):
        req, _ = eu27_request()
        for lead in ("movers", "overtake", "tiles"):
            got = FN.compose({**req, "picks": [lead, "tiles" if lead != "tiles" else "movers", "path"]})
            self.assertEqual(got["arc"]["id"], "lagging", lead)
            self.assertEqual(got["sections"][2]["id"], lead)
        got = FN.compose({**req, "picks": ["need", "tiles", "movers", "overtake"]})
        self.assertEqual(got["arc"]["id"], "in_time")
        self.assertEqual([x["id"] for x in got["sections"] if x["id"] in FN.ARC_ORDER["in_time"]], ["need", "movers", "overtake", "tiles"])

    def test_level_offers_the_members_mean_at_two_periods_and_leads_in_the_samples_order(self):
        """The level finding (pair_bars, pair_by=period): the members' simple mean at the first and the last year and the difference, all
        ledger entries (existing ops only), the axis ticks an axis fact's; it leads the lagging arc in the order level, map, rank, movers
        on a rising shape (EU) and a falling one (World Bank); with four members it is dropped with its why."""
        for (req, names), drop in ((eu27_request(), False), (wb12_request(), False)):
            _, cands, _ = FN.candidates(req)
            lv = next(c for c in cands if c["id"] == "level")
            self.assertEqual({d.get("op") for k, d in lv["facts"].items() if k in ("lv0", "lv1", "lv_d")}, {"mean", "minus"})
            composed, facts, drawn = draw_all(self, req, names, ["level", "movers", "rank", "map"])
            self.assertEqual([x["id"] for x in composed["sections"] if x["id"] in ("level", "map", "rank", "movers")], ["level", "map", "rank", "movers"])
            self.assertEqual(composed["arc"]["id"], "lagging")
            up = facts["lv1"]["v"] >= facts["lv0"]["v"]
            self.assertAlmostEqual(facts["lv_d"]["v"], abs(facts["lv1"]["v"] - facts["lv0"]["v"]), places=9)
            self.assertIn("高" if up else "低", composed["title"])
            svg = drawn["pair_bars"]
            self.assertIn('data-src="fact:lv_d"', svg)
            self.assertIn(">+<" if up else ">\u2212<", svg)
            ticks = [m for m in re.findall(r'data-src="(fact:lv_ax\.tick\d+)"', svg)]
            self.assertGreaterEqual(len(ticks), 2)   # the lines are ledger entries of the axis fact, none typed
            self.assertTrue(composed["facts"]["lv_ax"]["axis"])
            self.assertEqual(composed["leaves"]["pair_bars"]["footnote"], FN.ST("story.risk.simple_mean"))
        small, _ = eu27_request({c: EU27[c] for c in ("SE", "LV", "FI", "AT")})
        _, _, dropped = FN.candidates(small)
        self.assertIn("level", [d["angle"] for d in dropped])

    def test_tiles_title_says_which_side_is_higher(self):
        req, _ = eu27_request()
        pts = req["points"]
        for axis, expect in ((0, "东边的偏高"), (1, "北边的偏高")):
            val = {c: 10.0 + 2 * pts[c][axis] for c in EU27}
            rows = [dict(r, value=round(val[r["dims"]["geo"]], 3)) if r["dims"].get("geo") in EU27 else r for r in req["rows"]]
            composed = FN.compose({**req, "rows": rows, "picks": ["path", "tiles"]})
            self.assertIn(expect, next(x for x in composed["sections"] if x["id"] == "tiles")["title"])
        val = {c: 10.0 - 2 * pts[c][0] for c in EU27}
        rows = [dict(r, value=round(val[r["dims"]["geo"]], 3)) if r["dims"].get("geo") in EU27 else r for r in req["rows"]]
        self.assertIn("西边的偏高", next(x for x in FN.compose({**req, "rows": rows, "picks": ["path", "tiles"]})["sections"] if x["id"] == "tiles")["title"])


# ---------------------------------------------------------------- two periods (pace) and named groups (groups)

M49 = json.load(open(os.path.join(HERE, "..", "runtime", "pi", "assets", "m49-regions.json"), encoding="utf-8"))
M49_OVER = json.load(open(os.path.join(HERE, "..", "runtime", "pi", "assets", "m49-overrides.json"), encoding="utf-8"))
ASKED = {"pace": "能源危机后欧盟可再生能源发展加快了吗", "groups": "欧盟南北可再生能源差距有多大", "none": "欧盟哪些国家拖了可再生能源的后腿"}
CAUSE = ("危机", "战争", "疫情", "因为", "导致")
# twenty-four economies over five continents (test-only values, not data): a level in 2005 and a pace before and after 2014
WB24 = {"USA": (19.0, -0.2, -0.4), "CAN": (17.0, -0.1, -0.3), "MEX": (4.0, 0.05, 0.3), "BRA": (2.0, 0.04, 0.35), "ARG": (4.2, 0.03, -0.05),
        "CHL": (3.8, 0.06, 0.4), "COL": (1.5, 0.02, 0.25), "PER": (1.3, 0.05, 0.02), "DEU": (10.0, -0.1, -0.25), "FRA": (6.2, -0.08, -0.15),
        "NLD": (10.5, -0.05, -0.3), "BEL": (10.0, -0.1, -0.2), "CHE": (5.5, -0.07, -0.12), "AUT": (8.5, -0.04, -0.18), "CHN": (4.5, 0.4, 0.15),
        "JPN": (9.5, -0.02, -0.15), "KOR": (10.0, 0.15, -0.05), "MNG": (6.0, 0.3, 0.2), "IND": (1.0, 0.06, 0.05), "PAK": (0.8, 0.02, 0.01),
        "BGD": (0.3, 0.03, 0.3), "LKA": (0.6, 0.02, 0.03), "NGA": (0.6, 0.0, -0.01), "GHA": (0.4, 0.01, 0.02)}


def m49_groups(codes):
    """The knowledge group's M49Groups as this test reads the asset (next_knowledge m49_groups does it in Rust, its own test there):
    Eurostat's EL is Greece, an override applies when the country stands alone in its sub-region among the codes."""
    by2 = {c["iso2"]: c for c in M49["countries"]}; by3 = {c["iso3"]: c for c in M49["countries"]}
    at = [(c, (by3.get(c) or by2.get({"EL": "GR"}.get(c, c)))["iso3"], (by3.get(c) or by2.get({"EL": "GR"}.get(c, c)))["sub_region"]) for c in codes]
    moved = []
    for o in M49_OVER["overrides"]:
        hit = [i for i, a in enumerate(at) if a[1] == o["iso3"]]
        if not hit: continue
        i = hit[0]; frm = at[i][2]
        if o.get("when_alone") and sum(1 for a in at if a[2] == frm) > 1: continue
        moved.append({"code": at[i][0], "from_zh": M49["regions"][frm]["name_zh"], "to_zh": M49["regions"][o["sub_region"]]["name_zh"]})
        at[i] = (at[i][0], at[i][1], o["sub_region"])
    subs = sorted({a[2] for a in at})
    return {"groups": [{"id": s_, "name_zh": M49["regions"][s_]["name_zh"], "members": [a[0] for a in at if a[2] == s_]} for s_ in subs], "moved": moved}


def eu27_plain(question="", whole=False):
    """The twenty-seven members with their groups and no target (the st3-st5 runs': no whole fetched), or with the whole."""
    req, names = eu27_request()
    if not whole:
        req = {k: v for k, v in req.items() if k != "target"}
        req["rows"] = [r for r in req["rows"] if r["dims"].get("geo") not in ("EU27_2020",) and r["table"] != "targets"]
        req["main"] = {k: v for k, v in req["main"].items() if k != "whole"}
    return {**req, "groups": m49_groups(req["main"]["members"]), "question": question}, names


def wb24_request(question=""):
    t = "EN.GHG.CO2.PC.CE.AR5"
    rows = []
    for c, (a, p0, p1) in WB24.items():
        for y in range(2005, 2023):
            v = a + p0 * (min(y, 2014) - 2005) + p1 * max(0, y - 2014) + 0.05 * math.sin(y + ord(c[0]))
            rows.append({**row(t, {}, "country", c, y, v), "value": f"{v:.2f}"})
    names = {c: c for c in WB24}
    return {"rows": rows, "main": {"table": t, "by": "country"}, "fmts": FMTS, "fmt_defs": FMT_DEFS,
            "words": {"measure": "人均二氧化碳排放", "unit": "吨／人"}, "groups": m49_groups(list(WB24)), "question": question}, names


WB24_NAMES = {"USA": "美国", "CAN": "加拿大", "MEX": "墨西哥", "BRA": "巴西", "ARG": "阿根廷", "CHL": "智利", "COL": "哥伦比亚", "PER": "秘鲁",
              "DEU": "德国", "FRA": "法国", "NLD": "荷兰", "BEL": "比利时", "CHE": "瑞士", "AUT": "奥地利", "CHN": "中国", "JPN": "日本", "KOR": "韩国",
              "MNG": "蒙古", "IND": "印度", "PAK": "巴基斯坦", "BGD": "孟加拉国", "LKA": "斯里兰卡", "NGA": "尼日利亚", "GHA": "加纳"}


def words_of(composed):
    """Every literal word a composed page holds (titles, texts, leaf segments)."""
    return json.dumps(composed, ensure_ascii=False)


class PaceAndGroups(unittest.TestCase):
    SHAPES = (eu27_plain, wb24_request)

    def cand(self, req, angle):
        q, cands, dropped = FN.candidates(req)
        return next((c for c in cands if c["id"] == angle), None), {d["angle"]: d["why"] for d in dropped}

    def test_pace_stands_on_two_shapes_and_names_the_split_by_its_year_alone(self):
        for mk in self.SHAPES:
            req, names = mk(ASKED["pace"])
            c, _ = self.cand(req, "pace")
            self.assertIsNotNone(c, mk.__name__)
            # the split: the year with the largest difference of the two paces, each window PACE_WIN years at least
            q = FN.Req(req)
            ys = FN.run_years({y: 1 for y in sorted(set.intersection(*(set(s_) for s_ in q.panel.values())))})
            m = {y: sum(q.panel[x][y][0] for x in q.panel) / len(q.panel) for y in ys}
            ok = [y for y in ys if int(y) - int(ys[0]) + 1 >= FN.PACE_WIN and int(ys[-1]) - int(y) + 1 >= FN.PACE_WIN]
            diff = lambda s_: abs((m[ys[-1]] - m[s_]) / (int(ys[-1]) - int(s_)) - (m[s_] - m[ys[0]]) / (int(s_) - int(ys[0])))
            best = max(ok, key=lambda y: (diff(y), -int(y)))
            self.assertEqual((c["why"]["from"], c["why"]["to"], c["why"]["event"]), (best, best, None))
            composed, facts, drawn = draw_all(self, req, names, ["pace", "rank"])
            self.assertIn("{pc_to.t}以后", composed["title"])
            for w in CAUSE: self.assertNotIn(w, words_of(composed), (mk.__name__, w))
            self.assertIn(FN.WD.WORDS["story.risk.pace_split"], words_of(composed["leaves"]["risk_notes"]))
            # the split years are facts of their own; the paces recompute from the rows the way the child read them
            self.assertEqual((composed["facts"]["pc_from"]["time"], composed["facts"]["pc_to"]["time"]), (best, best))
            self.assertAlmostEqual(facts["pc_a"]["v"], (m[best] - m[ys[0]]) / (int(best) - int(ys[0])), places=6)
            self.assertAlmostEqual(facts["pc_b"]["v"], (m[ys[-1]] - m[best]) / (int(ys[-1]) - int(best)), places=6)
            # no count of members is printed or declared (no op checks a member's two paces); the ratio only when both paces are above 0
            self.assertFalse([k for k, v in c["facts"].items() if v.get("op") in ("n", "count")], mk.__name__)
            self.assertNotIn("个成员国里", words_of(composed))
            if facts["pc_a"]["v"] > 0 and facts["pc_b"]["v"] > 0: self.assertAlmostEqual(facts["pc_x"]["v"], facts["pc_b"]["v"] / facts["pc_a"]["v"], places=6)
            else: self.assertNotIn("pc_x", facts)
            self.assertIn("winners_losers", drawn)

    def test_pace_with_an_event_splits_at_its_years_and_says_its_name(self):
        for mk in self.SHAPES:
            req, names = mk()
            ys = sorted({r["time"] for r in req["rows"]})
            ev = {"id": "test_event", "name_zh": "测试事件", "from": ys[6], "to": ys[7]}
            c, _ = self.cand({**req, "events": [ev]}, "pace")
            self.assertEqual((c["why"]["from"], c["why"]["to"], c["why"]["event"]), (ys[6], ys[7], "test_event"))
            composed, facts, _ = draw_all(self, {**req, "events": [ev]}, names, ["pace", "rank"])
            self.assertTrue(composed["title"].startswith("测试事件以后"), composed["title"])
            self.assertEqual((composed["facts"]["pc_from"]["time"], composed["facts"]["pc_to"]["time"]), (ys[6], ys[7]))
            self.assertIn("测试事件", words_of(composed["leaves"]["risk_notes"]))
            # an event outside the years, or one that leaves a window short, is passed over: the split is the data's again
            for far in ({**ev, "from": "1990", "to": "1991"}, {**ev, "from": ys[1], "to": ys[1]}):
                c2, _ = self.cand({**req, "events": [far]}, "pace")
                self.assertIsNone(c2["why"]["event"], far)
                self.assertNotIn("测试事件", words_of(FN.compose({**req, "events": [far], "picks": ["pace", "rank"]})))

    def test_pace_needs_eight_years_in_a_row(self):
        for mk in self.SHAPES:
            req, _ = mk()
            ys = sorted({r["time"] for r in req["rows"]})
            short = {**req, "rows": [r for r in req["rows"] if r["time"] in ys[-7:]]}
            c, why = self.cand(short, "pace")
            self.assertIsNone(c); self.assertIn("fewer than 8 years", why["pace"])

    def test_groups_by_m49_sub_region_with_cyprus_in_southern_europe_and_said_so(self):
        req, names = eu27_plain(ASKED["groups"])
        g = {x["name_zh"]: x["members"] for x in req["groups"]["groups"]}
        self.assertEqual(sorted(g), ["东欧", "北欧", "南欧", "西欧"])
        self.assertIn("EL", g["南欧"]); self.assertIn("CY", g["南欧"])   # EL is Greece; Cyprus placed by the override
        self.assertEqual(req["groups"]["moved"], [{"code": "CY", "from_zh": "西亚", "to_zh": "南欧"}])
        composed, facts, drawn = draw_all(self, req, names, ["groups", "rank"])
        self.assertEqual(composed["facts"]["gp_039"]["filter"]["geo"], sorted(g["南欧"]))
        notes = composed["leaves"]["risk_notes"]["items"]
        self.assertIn([{"name": "CY"}, {"w": "按联合国地理分区属"}, {"w": "西亚"}, {"w": "，本页归入"}, {"w": "南欧"}], notes)
        self.assertIn(FN.ST("story.risk.simple_mean"), notes)
        # every number is a fact recomputed from the rows: each group's simple mean, the gap of the highest over the lowest
        at = {c: float(r["value"]) for r in req["rows"] for c in [r["dims"]["geo"]] if r["time"] == "2024"}
        means = {x["id"]: sum(at[c] for c in x["members"]) / len(x["members"]) for x in req["groups"]["groups"]}
        for gid, v in means.items(): self.assertAlmostEqual(facts[f"gp_{gid}"]["v"], v, places=6)
        self.assertAlmostEqual(facts["gp_gap"]["v"], max(means.values()) - min(means.values()), places=6)
        self.assertAlmostEqual(facts["gp_all"]["v"], sum(at.values()) / len(at), places=6)
        self.assertEqual([s_["layer"] for s_ in composed["sections"]][2:5], ["glyph_row", "rankbar", "dot_strip"])   # the means, the rank, then the members by group
        self.assertEqual([i["code"] for i in composed["leaves"]["glyph_row"]["items"]], sorted(means, key=lambda g: -means[g]))
        self.assertEqual([g["id"] for g in composed["leaves"]["dot_strip"]["groups"]], sorted(means, key=lambda g: -means[g]))
        self.assertTrue({"glyph_row", "dot_strip"} <= set(drawn))

    def test_groups_on_a_world_bank_shape_are_the_continents_sub_regions(self):
        req, names = wb24_request(ASKED["groups"])
        c, _ = self.cand(req, "groups")
        self.assertIsNotNone(c)
        composed, facts, _ = draw_all(self, req, names, ["groups", "ends"])
        kept = {x["id"] for x in req["groups"]["groups"] if len(x["members"]) >= FN.GROUP_MEMBERS}
        self.assertEqual({k[3:] for k in composed["facts"] if re.fullmatch(r"gp_\d{3}", k)}, kept)
        self.assertEqual(c["why"]["groups"], len(kept))
        left = sorted(x for g in req["groups"]["groups"] if len(g["members"]) < FN.GROUP_MEMBERS for x in g["members"])
        self.assertTrue(left, "the shape keeps a small group out")
        self.assertIn([{"name": x} if i % 2 == 0 else {"w": FN.WD.WORDS["story.join"]} for i, x in enumerate(sum(([l, None] for l in left), [])[:-1])][0], composed["leaves"]["risk_notes"]["items"][-2])
        self.assertEqual(req["groups"]["moved"], [])

    def test_groups_need_two_groups_of_three_members(self):
        for mk in self.SHAPES:
            req, _ = mk()
            members = sorted({x for g in req["groups"]["groups"] for x in g["members"]})
            one = {"groups": [{"id": "001", "name_zh": "甲组", "members": members}], "moved": []}
            c, why = self.cand({**req, "groups": one}, "groups")
            self.assertIsNone(c); self.assertIn("fewer than 2 groups", why["groups"])
            twos = {"groups": [{"id": f"{i:03d}", "name_zh": "甲组", "members": members[i:i + 2]} for i in range(0, len(members), 2)], "moved": []}
            c, why = self.cand({**req, "groups": twos}, "groups")
            self.assertIsNone(c); self.assertIn("fewer than 2 groups", why["groups"])
            c, why = self.cand({k: v for k, v in req.items() if k != "groups"}, "groups")
            self.assertIsNone(c); self.assertIn("no groups", why["groups"])

    def test_the_question_words_raise_the_finding_they_name(self):
        for mk in self.SHAPES:
            for asked, angle in (("pace", "pace"), ("groups", "groups")):
                req, _ = mk(ASKED[asked])
                _, cands, _ = FN.candidates(req)
                self.assertEqual(cands[0]["id"], angle, (mk.__name__, asked))
            req, _ = mk(ASKED["none"])
            _, cands, _ = FN.candidates(req)
            self.assertTrue(all(c["why"].get("asked") is None for c in cands if c["id"] in ("pace", "groups")))
            self.assertEqual(len(cands), len({c["id"] for c in cands}))

    def test_reference_labels_come_from_the_words_and_the_target_row(self):
        """The groups' glyph row has the members' mean as its ghost glyph, labelled with the words for the members' simple mean (story.ref.mean); its dot strip draws
        the mean with the leaf's own word (dot.mean, the same words) and the target labelled '<place>', '<year>', then the words for the year's overall target, from the request's
        target row (EU27_2020 at 2030 here); a World Bank shape with no target has no target reference."""
        def say(segs, rows):
            led = {r["src"]: r["text"] for r in rows if "text" in r}
            out = []
            for s_ in segs:
                if "w" in s_: out.append(s_["w"])
                elif "src" in s_: out.append(led[s_["src"]])
                elif "word" in s_: out.append(FN.WD.WORDS[s_["word"]])
                else: out.append(led[K.name_row(s_["name"], "place")])
            return "".join(out)
        req, names = eu27_request()
        req = {**req, "groups": m49_groups(list(req["main"]["members"]))}
        composed = FN.compose({**req, "picks": ["groups", "rank"]})
        rows, _ = ledger(req, composed, names)
        self.assertEqual(say(composed["leaves"]["glyph_row"]["ref"]["label"], rows), "成员国简单平均")
        refs = {r["kind"]: r for r in composed["leaves"]["dot_strip"]["refs"]}
        self.assertNotIn("label", refs["mean"]); self.assertEqual(FN.WD.WORDS["dot.mean"], "成员国简单平均")
        self.assertEqual(say(refs["target"]["label"], rows), "欧盟 2030 年整体目标")
        n = 0
        for mk in (wb24_request, wb12_request):
            wreq, wnames = mk()
            wreq = {**wreq, "groups": m49_groups(sorted({r["dims"]["country"] for r in wreq["rows"]}))}
            c = next((x for x in FN.candidates(wreq)[1] if x["id"] == "groups"), None)
            if c is None: continue
            n += 1
            strip = next(m["data"] for m in [{"data": c["data"], "layer": c["layer"]}, *c.get("more", [])] if m["layer"] == "dot_strip")
            self.assertEqual([r["kind"] for r in strip["refs"]], ["mean"], mk.__name__)
            self.assertEqual(strip["legend"], FN.scoped_word("dot.legend_plain"))   # the page's legend names no target either (the plain-average line, in this table's scope word)
        self.assertGreater(n, 0)

    LEADS = ("pace", "groups", "movers", "overtake", "tiles", "members", "rank", "below")

    @staticmethod
    def unchecked(q):
        """A count layer 1 cannot recompute: any n, or a count that is not one under a line (op count, below, no b: layer 1 counts the
        members whose own value is under it, from the rows)."""
        return q.get("op") == "n" or (q.get("op") == "count" and not ("below" in q and "b" not in q))

    def test_each_lead_opens_with_its_own_numbers_on_one_table(self):
        """The big numbers over the page and the first section follow the lead (the first pick): on one table, each lead's three
        opening numbers are its own facts, no two leads open alike, and every number is a fact the page declares (EU 27 members
        and World Bank 24 economies)."""
        for mk in self.SHAPES:
            req, names = mk()
            ids = {c["id"] for c in FN.candidates(req)[1]}
            opened = {}
            for lead in (l for l in self.LEADS if l in ids):
                other = "ends" if lead != "ends" else "rank"
                composed = FN.compose({**req, "picks": [lead, other]})
                big = [i["fact"] for i in composed["leaves"]["bignums"]["bignums"]]
                self.assertEqual(len(big), 3, (mk.__name__, lead))
                self.assertTrue(all(k in composed["facts"] for k in big), (mk.__name__, lead, big))
                self.assertEqual([s_["id"] for s_ in composed["sections"] if s_.get("title")][0], lead)   # the first block is the lead's
                lead_facts = FN.candidates(req)[1]
                own = next(c for c in lead_facts if c["id"] == lead)
                if lead != "rank": self.assertTrue(set(big) <= set(own["facts"]), (mk.__name__, lead, big))   # its own facts
                for k in big: self.assertFalse(self.unchecked(composed["facts"][k]), (lead, k))   # no unchecked count opens a page
                opened[lead] = tuple(big)
            self.assertGreaterEqual(len(opened), 5, mk.__name__)
            self.assertEqual(len(set(opened.values())), len(opened), (mk.__name__, opened))

    def test_the_page_draws_every_section_of_each_lead_on_two_shapes(self):
        """Each lead with a second pick is composed and drawn by the real page child (every section's leaf, the page around them):
        the new leaves (glyph_row, dot_strip, unit_grid) where the angle and the data shape call them, the fallback leaf otherwise."""
        seen = set()
        for mk in self.SHAPES:
            req, names = mk()
            ids = {c["id"] for c in FN.candidates(req)[1]}
            for lead in (l for l in self.LEADS if l in ids):
                picks = [lead, "rank" if lead != "rank" else "groups"]
                composed, facts, bodies, page_html = Findings._page(self, req, names, picks)
                layers = [s_["layer"] for s_ in composed["sections"]]
                # no page prints a count layer 1 cannot recompute: no n or count fact, no unit grid count
                self.assertFalse([k for k, v in composed["facts"].items() if self.unchecked(v)], (mk.__name__, lead))
                self.assertNotIn("count", composed["leaves"].get("unit_grid", {}))
                for s_ in composed["sections"]:
                    if s_.get("title"): self.assertIn(f'data-module-id="{s_["id"]}"', page_html, (mk.__name__, lead, s_["id"]))
                seen |= set(layers)
        self.assertTrue({"glyph_row", "dot_strip", "unit_grid"} <= seen, seen)

    # ---------------------------------------------------------------- the page as baked: every lead angle, both shapes, a delta format with unit words

    @staticmethod
    def with_delta(req, level_words=False):
        """The request with a difference format whose unit is words after the number (the way the real runs' fmts print a pace:
        0.7 followed by the words for percentage points): a pace and a change print with the unit, a cell of a winners_losers row must still be a plain number."""
        defs = {**req["fmt_defs"], "dlt": {"scale": 1, "dec": 1, "suffix": " 个百分点"}}
        if level_words: defs[req["fmts"]["value"]] = {**defs[req["fmts"]["value"]], "suffix": " 吨"}   # the level's own format with unit words too
        return {**req, "fmts": {**req["fmts"], "delta": "dlt"}, "fmt_defs": defs}

    def baked(self, req, names, picks, what):
        """The picks' page drawn by the real page child, then laid out and checked in Chrome (the bake's layout checks): none may find a
        text on a line, over another text or off the page."""
        if not bake.chrome(): self.skipTest("no Chrome or Chromium to lay the page out in")
        composed, facts, bodies, page_html = Findings._page(self, req, names, picks)
        got = bake.bake({"html": page_html, "ready": "", "width": 1140})
        self.assertNotIn("error", got, (what, picks, got.get("error")))
        return composed

    def test_the_baked_page_of_every_angle_on_three_shapes_and_the_failed_runs_picks(self):
        """Each lead angle (with a second pick) on an EU shape of 27 members with the whole and the target, the same with no whole, and a
        World Bank shape of 24 economies, each also with a delta format that carries unit words, is drawn by the page child and baked. The
        picks of the two failed stand-in runs ride along: need, rank, movers, overtake (the unit grid's leader through its row of names)
        and movers, overtake, pace, rank (a pace's cells as a plain number)."""
        shapes = (("eu27 whole", lambda: eu27_plain(whole=True)), ("eu27", eu27_plain), ("wb24", wb24_request))
        layers = set()
        for name, mk in shapes:
            for delta in (False, True):   # the test formats; a delta format that carries unit words
                req, names = mk()
                if mk is wb24_request: names = WB24_NAMES   # the page names the economies in words (the rank's label column is sized for them)
                if delta: req = self.with_delta(req)
                ids = {c["id"] for c in FN.candidates(req)[1]}
                runs = [[lead, "rank" if lead != "rank" else "groups"] for lead in self.LEADS + ("need", "path", "ends", "map") if lead in ids]
                runs += [p for p in (["need", "rank", "movers", "overtake"], ["movers", "overtake", "pace", "rank"], ["pace", "groups", "movers"]) if set(p) <= ids]
                self.assertGreaterEqual(len(runs), 6, (name, ids))
                for picks in runs:
                    layers |= {s_["layer"] for s_ in self.baked(req, names, picks, f"{name} delta={delta}")["sections"]}
        self.assertTrue({"winners_losers", "unit_grid", "glyph_row", "dot_strip"} <= layers, layers)

    def test_a_winners_losers_row_prints_a_plain_number_whatever_the_format_says(self):
        """The pace, groups and spread rows hand winners_losers cells that are plain numbers when the format carries unit words; the
        sentences (the rows' title) and the change cell keep the unit."""
        for mk in (eu27_plain, wb24_request):
            req, names = mk()
            req = self.with_delta(req, level_words=True)
            seen = set()
            for angle in ("pace", "groups", "spread"):
                cand = next((c for c in FN.candidates(req)[1] if c["id"] == angle), None)
                if not cand: continue
                wl = []
                def find(x):   # every winners_losers data the candidate holds (its leaf, a second section, the fallback)
                    if isinstance(x, dict):
                        if isinstance(x.get("up"), dict) and isinstance(x.get("down"), dict) and "rows" in x["up"]: wl.append(x)
                        else: [find(v) for v in x.values()]
                    elif isinstance(x, list): [find(v) for v in x]
                find(cand)
                for d in wl:
                    for r in d["up"]["rows"] + d["down"]["rows"]:
                        for k in ("a", "b"): self.assertTrue(r[k].endswith(".n"), (mk.__name__, angle, r))
                        self.assertFalse(r["change"][0]["src"].endswith(".n"))
                        seen.add(angle)
            self.assertIn("pace", seen, mk.__name__)
            self.assertIn("groups", seen, mk.__name__)

    def test_two_picks_on_one_leaf_keep_the_first_and_the_arcs(self):
        req, _ = eu27_plain()
        # groups and pace both draw glyph_row first: the later pick takes its fallback leaf (the members' rows), none goes
        got = FN.compose({**req, "picks": ["groups", "pace", "rank"]})
        self.assertEqual(got["arc"]["id"], "lagging")
        lay = {s_["id"]: s_["layer"] for s_ in got["sections"]}
        self.assertEqual((lay["groups"], lay["pace"], lay["rank"]), ("glyph_row", "winners_losers", "rankbar"))
        self.assertEqual(len(set(lay.values())), len(lay))
        got = FN.compose({**req, "picks": ["pace", "groups"]})
        self.assertEqual(got["arc"]["id"], "happened")
        self.assertEqual(len({s_["layer"] for s_ in got["sections"]}), len(got["sections"]))
        self.assertEqual((FN.ARC_OF["pace"], FN.ARC_OF["groups"]), ("happened", "lagging"))



# ---------------------------------------------------------------- one question a block, five blocks at most, a lead's names

DATA_OFF = ("bignums", "thesis_claims", "risk_notes")

def accent_marks_by_section(page_html):
    """{section id: (the codes its h2 names, the codes of the marks drawn in the accent there)}: a mark is any rect, circle, path or
    polygon with a data-code filled or stroked with the accent; the pair bars' "main" bars are left out (they name their entity by
    the column above them, not by a code)."""
    out = {}
    for sid, body in re.findall(r'<section class="sec" data-id="([a-z0-9_]+)"[^>]*>((?:(?!</section>).)*)</section>', page_html, re.S):
        h2 = re.search(r"<h2\b[^>]*>(.*?)</h2>", body, re.S)
        named = set(re.findall(r'data-src="name:[^"]*:([^":]+)"', h2[1])) if h2 else set()
        marks = {m for m in re.findall(r'<(?:rect|circle|path|polygon|line|polyline) [^>]*?(?:fill|stroke)="var\(--accent\)"[^>]*?data-code="([^"]+)"', body)}
        marks |= {m for m in re.findall(r'<(?:rect|circle|path|polygon|line|polyline) [^>]*?data-code="([^"]+)"[^>]*?(?:fill|stroke)="var\(--accent\)"', body)}
        out[sid] = (named, marks - {"main"})
    return out


class GlyphAccentIsTheNamed(unittest.TestCase):
    """A story page's glyph row (the group means, the two paces) draws its glyph in the accent only when the section's headline names
    its code ({name.<code>}); a group's or a period's glyph has a name of its own words, no name row, so it is drawn in the bar's grey.
    Over every section of the page, each code drawn in the accent is one the section's headline names. On a Eurostat percent shape
    and a World Bank shape for the groups angle, on the Eurostat shape for the pace angle (the World Bank shape draws no pace glyphs)."""
    CASES = (("eu groups", lambda: eu27_plain(ASKED["groups"]), ["groups", "rank"]),
             ("wb groups", lambda: wb24_request(ASKED["groups"]), ["groups", "ends"]),
             ("eu pace", lambda: eu27_plain(ASKED["pace"]), ["pace", "rank"]))

    def test_the_glyph_rows_accent_is_dropped_and_every_red_code_is_named(self):
        seen = set()
        for what, mk, picks in self.CASES:
            req, names = mk()
            composed = FN.compose({**req, "picks": picks})
            if "glyph_row" not in composed["leaves"]: continue
            self.assertIsNotNone(composed["leaves"]["glyph_row"].get("accent"), what)        # the composed leaf marks one glyph
            given = story.accent_only({"sections": composed["sections"], "hero": {"leaves": composed["leaves"]}})
            self.assertEqual(given["glyph_row"]["accent"], [], what)                          # its headline names no item's code
            page_html = Findings._page(self, req, names, picks)[3]
            secs = accent_marks_by_section(page_html)
            gsec = next(x["id"] for x in composed["sections"] if x["layer"] == "glyph_row")
            body = re.search(r'<section class="sec" data-id="' + gsec + r'"[^>]*>((?:(?!</section>).)*)</section>', page_html, re.S)[1]
            self.assertNotIn('data-glyph="circle"', re.sub(r'<circle [^>]*fill="var\(--bar\)"[^>]*data-glyph="circle"/>|<circle [^>]*fill="none"[^>]*/>', "", body), what)
            for sid, (named, marks) in secs.items(): self.assertLessEqual(marks, named, (what, sid))
            seen.add(what)
        self.assertEqual(seen, {c[0] for c in self.CASES}, seen)


def percent(mk):
    """A shape's request with its value format printing a percent sign (the Eurostat share pages' format)."""
    def go(*a):
        req, names = mk(*a)
        return {**req, "fmt_defs": {**req["fmt_defs"], "x": {**req["fmt_defs"]["x"], "suffix": "%"}}}, names
    return go


class LowestOfGroupAndMoversHeadline(unittest.TestCase):
    """The groups section's note on the widest group's lowest member sets it against that group's own simple mean (the gap in points
    on a percent measure, the mean as a multiple of it on any other unit), a fact recomputed from the rows; the movers' headline says
    with its verb which way the biggest mover went (rose to ..., rose most / fell to ..., fell most). A Eurostat percent shape and a
    World Bank value shape each."""

    def test_the_lowest_of_the_widest_group_is_set_against_its_mean(self):
        seen = set()
        for mk, kind in ((percent(eu27_plain), "pp"), (wb24_request, "x")):
            req, names = mk(ASKED["groups"])
            composed, facts, _ = draw_all(self, req, names, ["groups", "rank"])
            note = next(n for n in composed["leaves"]["glyph_row"]["notes"] if n["num"] == "fact:gp_vlo")
            words = "".join(x.get("w", "") for x in note["text"])
            self.assertTrue(("比" in words and "低" in words) if kind == "pp" else "倍" in words, (kind, note))
            self.assertIn("平均", words, kind)
            ref = next(x["src"][5:] for x in note["text"] if x.get("src", "").startswith("fact:gp_") and x["src"] != "fact:gp_vlo")
            d = next(x["src"][5:] for x in note["text"] if x.get("src", "").startswith("fact:vs_"))
            # the widest group's mean is the reference: its lowest member is below it; the number is the gap or the multiple, from the rows
            self.assertLess(facts["gp_vlo"]["v"], facts[ref]["v"], kind)
            want = facts[ref]["v"] - facts["gp_vlo"]["v"] if kind == "pp" else facts[ref]["v"] / facts["gp_vlo"]["v"]
            self.assertAlmostEqual(facts[d]["v"], want, places=6)
            self.assertEqual(composed["facts"][d]["op"], "minus" if kind == "pp" else "times", kind)
            seen.add(kind)
        self.assertEqual(seen, {"pp", "x"})

    def test_the_movers_headline_says_which_way_with_its_verb(self):
        seen = set()
        for mk in (percent(eu27_request), wb12_request):
            req, names = mk()
            composed, facts, _ = draw_all(self, req, names, ["movers", "overtake"])
            title = json.dumps(composed["title"], ensure_ascii=False)   # the lead section's headline is the page's
            big = composed["leaves"]["change_dots"]["accent"][0]
            up = facts["mv_dbig"]["v"] > 0
            self.assertIn("升到" if up else "降到", title, mk)
            self.assertIn("升得最多" if up else "降得最多", title, mk)
            self.assertNotIn("变到", title, mk)
            self.assertIn(big, title, mk)
            seen.add(up)
        self.assertEqual(seen, {True, False})   # one shape's biggest mover rose, the other's fell


def with_whole(mk, whole, name, scale=None):
    """A shape's request given a whole series: `scale` times the members' simple mean each year (None: the members' mean itself)."""
    def go(*a):
        req, names = mk(*a)
        main, by = req["main"], req["main"]["by"]
        mine = [r for r in req["rows"] if r["table"] == main["table"] and r["dims"][by] != main.get("whole")]
        years = sorted({r["time"] for r in mine})
        rows = [r for r in req["rows"] if not (r["table"] == main["table"] and r["dims"][by] == main.get("whole"))]
        for y in years:
            vs = [float(r["value"]) for r in mine if r["time"] == y]
            v = sum(vs) / len(vs) * (scale or 1.0)
            rows.append({**row(main["table"], main.get("filter", {}), by, whole, int(y), v), "value": v})
        members = main.get("members") or sorted({r["dims"][by] for r in mine})
        return {**req, "rows": rows, "main": {**main, "whole": whole, "members": members}}, {**names, whole: name}
    return go


def flipped_eu27():
    """The twenty-seven with every path reversed (most fall) but one member that rises: the members' mean falls."""
    fl = {c: (b, a) for c, (a, b) in EU27.items()}
    fl[sorted(fl)[0]] = (5.0, 9.0)
    return eu27_request(fl)


class MoverNotesCompare(unittest.TestCase):
    """The movers section's notes on a Eurostat percent shape and a World Bank value shape. The whole's note sets the whole's change
    against the members' mean change: more or less the same way by N (op minus of the two sizes), or, when the mean went the other
    way, the mean's own change; the plain note where the gap prints 0. A mover's note whose members' mean went the other way says the
    mean's change the other way, never a multiple of it. Each stated number is recomputed from the rows."""

    def notes(self, mk):
        req, names = mk()
        composed, facts, _ = draw_all(self, req, names, ["movers", "overtake"])
        at = {}
        for r in req["rows"]:
            if r["table"] == req["main"]["table"]: at.setdefault(r["dims"][req["main"]["by"]], {})[r["time"]] = float(r["value"])
        y0, y1 = (composed["leaves"]["change_dots"]["periods"][i].split(":")[-1] for i in (0, 1))
        whole = req["main"].get("whole")
        ms = [c for c in at if c != whole]
        mch = sum(at[c][y1] - at[c][y0] for c in ms) / len(ms)
        words = {n["num"]: "".join(x.get("w", "") for x in n["text"]) for n in composed["leaves"]["change_dots"]["notes"]}
        srcs = {n["num"]: [x["src"][5:] for x in n["text"] if "src" in x] for n in composed["leaves"]["change_dots"]["notes"]}
        return composed, facts, at, (y0, y1), whole, mch, words, srcs

    def test_the_whole_is_set_against_the_members_mean_change(self):
        seen = set()
        for mk, want in ((percent(eu27_request), "less"), (with_whole(wb12_request, "WLD", "世界", 1.3), None),
                         (with_whole(lambda: percent(flipped_eu27)(), "EU27_2020", "欧盟", 1.0), "plain"),
                         (lambda: percent(flipped_eu27)(), "opp")):
            composed, facts, at, (y0, y1), whole, mch, words, srcs = self.notes(mk)
            w, wd = words["fact:mv_dw"], at[whole][y1] - at[whole][y0]
            if want == "plain":   # the whole is the members' mean: the gap prints 0, the old words stand
                self.assertEqual(w, re.sub(r"\{[^}]*\}", "", FN.WD.WORDS["story.note.mv.whole_up" if wd > 0 else "story.note.mv.whole_down"])); seen.add(want); continue
            self.assertIn("平均", w); self.assertTrue("比" in w or "反而" in w, w)
            if (wd > 0) != (mch > 0):
                self.assertIn("反而", w); self.assertAlmostEqual(facts[srcs["fact:mv_dw"][0]]["v"], abs(mch), places=6); seen.add("opp")
                continue
            gap = abs(wd) - abs(mch)
            self.assertIn("多" if gap > 0 else "少", w)
            self.assertAlmostEqual(facts["mv_gw"]["v"], abs(gap), places=6)
            self.assertAlmostEqual(facts[srcs["fact:mv_dw"][0]]["v"], abs(mch), places=6)
            self.assertEqual(composed["facts"]["mv_gw"]["op"], "minus")
            seen.add("more" if gap > 0 else "less")
        self.assertEqual(seen, {"less", "more", "plain", "opp"})

    def test_a_mover_whose_mean_went_the_other_way_gets_no_multiple(self):
        seen = set()
        for mk in (wb12_request, lambda: percent(flipped_eu27)(), percent(eu27_request)):
            composed, facts, at, (y0, y1), whole, mch, words, srcs = self.notes(mk)
            for num in ("fact:mv_do", "fact:mv_dl"):
                if num not in words: continue
                code = next(x["name"] for n in composed["leaves"]["change_dots"]["notes"] if n["num"] == num for x in n["text"] if "name" in x)
                up = at[code][y1] > at[code][y0]
                if up != (mch > 0):
                    self.assertNotIn("倍", words[num]); self.assertIn("反而", words[num]); self.assertIn("平均", words[num])
                    self.assertAlmostEqual(facts[srcs[num][0]]["v"], abs(mch), places=6)
                    seen.add("opp")
                else:
                    seen.add("same")
        self.assertEqual(seen, {"opp", "same"})



def blocks(composed):
    """The page's data blocks: the sections with a data leaf (not the numbers, the thesis or the notes)."""
    return [s_ for s_ in composed["sections"] if s_["layer"] not in DATA_OFF]


def eu27_whole_no_target(question=""):
    """The twenty-seven members and the whole, no target row: the line of the "which ones" finding is the whole's value."""
    req, names = eu27_plain(question, whole=True)
    req = {k: v for k, v in req.items() if k != "target"}
    return {**req, "rows": [r for r in req["rows"] if r["table"] != "targets"]}, names


class PageBlocks(unittest.TestCase):
    SHAPES = (lambda question="": eu27_plain(question, whole=True), eu27_plain, wb24_request)

    def placed_shows(self, req, picks):
        """Every placed part's shows (the picks' own sections and their extra parts), as place_leaves leaves them."""
        _, cands, _ = FN.candidates(req)
        by_id = {c["id"]: c for c in cands}
        _, picks2, _ = FN.plan_arc(picks, cands)
        out, placed, why = FN.place_leaves(picks2, by_id, cands)
        return out, [p.get("shows") for i in out for p in [placed[i][0], *placed[i][1]]], why

    def test_same_question_compares_the_declarations_only(self):
        a = [{"measure": "t|k=v", "when": "2024", "shape": "rank"}]
        self.assertTrue(FN.same_question(a, [{"measure": "t|k=v", "when": "2024", "shape": "rank"}, {"measure": "t|k=v", "when": "2005-2024", "shape": "change"}]))
        for other in ({"measure": "t|k=v", "when": "2023", "shape": "rank"}, {"measure": "u", "when": "2024", "shape": "rank"},
                      {"measure": "t|k=v", "when": "2024", "shape": "map"}):
            self.assertFalse(FN.same_question(a, [other]), other)
        self.assertFalse(FN.same_question(None, a))
        with self.assertRaisesRegex(FN.Refused, "no shape"):
            FN.Req(eu27_plain()[0]).shows("2024", "a_chart_name")

    def test_one_ranking_a_page_on_two_shapes(self):
        """The members' ranking at the last year was drawn three times (rankbar, the unit grid of the rank and ends findings, the
        dot strip's later row): each block declares what it shows, and two that share an entry keep the first (the lead's)."""
        for mk in self.SHAPES:
            req, names = mk()
            for picks in (["rank", "movers", "ends"], ["ends", "rank", "overtake"], ["movers", "overtake", "rank"]):
                out, shows, _ = self.placed_shows(req, picks)
                for i, a in enumerate(shows):
                    for b in shows[i + 1:]: self.assertFalse(FN.same_question(a, b), (picks, a, b))
                composed, _, _ = draw_all(self, req, names, picks)
                layers = [s_["layer"] for s_ in blocks(composed)]
                self.assertIn("rankbar", layers, picks)
                self.assertNotIn("unit_grid", layers, picks)        # the rank's and the ends' grid show the rankbar's ranking
                self.assertNotIn("dot_strip", layers, picks)        # the strip shows the movers' change and the ranking again

    def test_the_lead_keeps_its_block_and_the_same_question_later_goes(self):
        for mk in self.SHAPES:
            req, names = mk(ASKED["none"])
            got = FN.compose({**req, "picks": ["below", "rank", "movers"]})
            ids = [s_["id"] for s_ in blocks(got)]
            self.assertEqual(ids[0], "below")
            self.assertNotIn("rank", ids)                       # its ranking is the lead's grid's question
            self.assertIn("rank dropped", got["arc"]["why"])
            self.assertGreaterEqual(len([i for i in ids if i in FN.ARC_OF]), 2)   # a page still tells two picks at least

    def test_at_most_five_blocks(self):
        import itertools
        for mk in self.SHAPES:
            req, _ = mk()
            ids = [c["id"] for c in FN.candidates(req)[1]]
            n = 0
            for picks in itertools.permutations(ids, 4):
                if n >= 60: break
                n += 1
                got = FN.compose({**req, "picks": list(picks)})
                self.assertLessEqual(len(blocks(got)), FN.MAX_BLOCKS, picks)
                self.assertGreaterEqual(len([s_ for s_ in blocks(got) if s_["id"] in FN.ARC_OF]), 2, picks)
            self.assertEqual(n, 60)

    def test_a_blank_unit_grid_is_not_drawn(self):
        """A grid none of whose glyphs is lit says nothing: it is not placed, and the page stands on its other blocks."""
        for mk in (eu27_plain, wb24_request):
            req, names = mk()
            _, cands, _ = FN.candidates(req)
            by_id = {c["id"]: c for c in cands}
            grid = next(m for m in by_id["ends"].get("more", []) if m["layer"] == "unit_grid")
            out, placed, _ = FN.place_leaves(["ends", "movers"], by_id, cands)
            self.assertIn("unit_grid", [m["layer"] for m in placed["ends"][1]], mk.__name__)
            grid["data"] = {**grid["data"], "members": [{**m, "flag": False} for m in grid["data"]["members"]]}
            self.assertTrue(FN.blank(grid))
            out, placed, _ = FN.place_leaves(["ends", "movers"], by_id, cands)
            self.assertEqual(out, ["ends", "movers"])
            self.assertNotIn("unit_grid", [m["layer"] for p in out for m in [placed[p][0], *placed[p][1]]])

    def test_a_crowded_strip_names_the_lead_findings_members_only(self):
        """A dot strip of more than twenty points (twenty-five members here) names only the members the lead finding is about; one
        of twenty or fewer keeps its own names."""
        few = {c: v for c, v in list(EU27.items())[:25]}
        for mk, crowded in ((lambda: eu27_request(few), True), (eu_request, False)):
            req, names = mk()
            ids = {c["id"] for c in FN.candidates(req)[1]}
            self.assertIn("overtake", ids)
            composed, _, drawn = draw_all(self, req, names, ["overtake", "pace"])
            strip = composed["leaves"].get("dot_strip")
            self.assertIsNotNone(strip, mk)
            lead = next(c for c in FN.candidates(req)[1] if c["id"] == "overtake")
            if crowded:
                self.assertEqual(len(strip["rows"]), 25)
                self.assertEqual(strip["lead"], FN.spaced(FN.Req(req), strip["rows"], lead["about"]))
                self.assertTrue(strip["lead"] and set(strip["lead"]) <= set(lead["about"]))
                self.assertEqual(composed["style"]["dot_strip"]["lead_set"], "given")
            else:
                self.assertLessEqual(len(strip["rows"]), FN.LABEL_ALL_MAX)
                self.assertEqual(strip["lead"], lead["data"]["accent"])   # its own pair (the riser and the faller)
            self.assertEqual(len(re.findall(r'data-leader="lead ', str(drawn["dot_strip"]))), len(strip["lead"]))
        # with the "which countries" finding leading, the groups' strip of twenty-seven names its members under the line
        req, names = eu27_plain(ASKED["none"])
        composed, _, drawn = draw_all(self, req, names, ["below", "groups"])
        below = next(c for c in FN.candidates(req)[1] if c["id"] == "below")
        strip = composed["leaves"]["dot_strip"]
        self.assertTrue(strip["lead"] and set(strip["lead"]) <= set(below["about"]), strip["lead"])
        self.assertEqual(strip["lead"][0], below["about"][0])   # the lowest member under the line is named first

    def test_which_countries_names_them_and_counts_them_from_facts(self):
        """A question that asks which countries (which countries ... are holding back) leads with the members under the line: their count a fact layer 1
        counts from the rows (op count under a line), their names the request's name rows, never typed; on three shapes (a target, a
        whole with no target, neither)."""
        kinds = set()
        for mk in (eu27_request, eu27_whole_no_target, eu27_plain, wb24_request):
            req, names = mk()
            req = {**req, "question": ASKED["none"]}
            _, cands, _ = FN.candidates(req)
            self.assertEqual(cands[0]["id"], "below", mk)
            self.assertTrue(cands[0]["why"]["asked"])
            composed, facts, drawn = draw_all(self, req, names, ["below", "ends"])
            q = composed["facts"]["bl_n"]
            self.assertEqual((q["op"], "b" in q), ("count", False))
            # the count recomputed from the rows: the members whose own value that year is under the line
            y = q["time"]
            at = {r["dims"][req["main"]["by"]]: float(r["value"]) for r in req["rows"] if r["table"] == req["main"]["table"] and r["time"] == y}
            members = req["main"].get("members") or sorted(at)
            under = sorted(c for c in members if at[c] < q["below"])
            self.assertEqual(facts["bl_n"]["v"], len(under))
            # the grid lights the same members, and the title names the lowest of them by their name rows
            grid = composed["leaves"]["unit_grid"]
            self.assertEqual(sorted(m["code"] for m in grid["members"] if m["flag"]), under)
            named = re.findall(r"\{name\.([A-Z0-9_]+)\}", composed["title"])
            lowest = sorted(under, key=lambda c: (at[c], c))[:FN.BELOW_NAMES]
            self.assertEqual([c for c in named if c in lowest], lowest)
            self.assertTrue(composed["title"].startswith("{bl_n} "), composed["title"])
            self.assertNotRegex(re.sub(r"\{[^}]+\}", "", composed["title"]), r"[0-9]")   # no number typed
            kinds.add(cands[0]["why"]["line"])
        self.assertEqual(kinds, {"goal", "whole", "mean"})
        # a question that does not ask which ones does not raise it
        for mk in (eu27_plain, wb24_request):
            req, _ = mk(ASKED["pace"])
            c = next(x for x in FN.candidates(req)[1] if x["id"] == "below")
            self.assertIsNone(c["why"]["asked"])


def accent_codes(svg):
    """The members a drawn svg marks in the accent: a shape filled or stroked with it (its data-code or data-join; a key's glyph is
    no member), and a text in it whose run is a name row."""
    codes = set()
    for tag in re.findall(r"<(?:rect|circle|line|path|polyline|polygon|g)\b[^>]*>", svg):
        m = re.search(r'data-(?:code|join)="([^"]+)"', tag)
        if m and not m[1].startswith("key-") and re.search(r'\b(?:fill|stroke)="var\(--accent\)"', tag): codes.add(m[1])
    for t in re.findall(r'<text\b[^>]*fill="var\(--accent\)"[^>]*>(.*?)</text>', svg, re.S):
        codes.update(re.findall(r'data-src="name:[^"]*:([^":]+)"', t))
    return codes


def colourless(svg):
    """A drawn svg with its colours, strokes' widths and opacities and the texts' weights taken out: what the accent does not touch."""
    return re.sub(r'\s(?:fill|stroke|stroke-width|stroke-opacity|fill-opacity|font-weight)="[^"]*"', "", svg)


class AccentIsWhatTheHeadlineNames(unittest.TestCase):
    """The page's legend says red is what a section's headline names: on a titled section a leaf that marks members (story.ACCENT_ONLY)
    draws in the accent only those its title names ({name.<code>}); the others it marked keep their labels, numbers, places and
    order in its plain look, and a section whose marks the headline names already is drawn as it was, byte for byte."""

    def draw(self, req, names, picks, sid):
        """(section, its leaf's svg as the composed data draws it, as the story page draws it, the codes the title names)."""
        composed = FN.compose({**req, "picks": picks})
        rows, _ = ledger(req, composed, names)
        K.setup(rows, names, run.tables)
        sec = next(s for s in composed["sections"] if s["id"] == sid)
        layer = sec["layer"]
        style = {layer: dict(composed.get("style", {}).get(layer, {}))}
        given = story.accent_only({"sections": composed["sections"], "hero": {"leaves": composed["leaves"]}})
        mod = __import__(layer)
        out = []
        for data in (composed["leaves"][layer], given[layer]):
            svg = mod.draw({"data": data, "style": style})
            out.append(svg[0] if isinstance(svg, tuple) else svg)
        self.assertEqual(composed["leaves"][layer].get("accent_only"), None)   # the composed data is not changed
        return sec, out[0], out[1], set(story.headline_names(sec["title"]))

    def narrowed(self, req, names, picks, sid, before, after):
        sec, old, new, named = self.draw(req, names, picks, sid)
        self.assertEqual(accent_codes(old), before, sid)                      # the shape: members the headline does not name in the accent
        self.assertEqual(accent_codes(new), after, sid)
        self.assertLessEqual(accent_codes(new), named, sid)
        self.assertEqual(accent_codes(new), accent_codes(old) & named, sid)   # the named ones keep it
        self.assertEqual(story.printed(new), story.printed(old), sid)         # the same numbers, names and periods, in the same order
        self.assertEqual(colourless(new), colourless(old), sid)               # nothing but the colours moves
        return old, new

    def test_the_movers_keep_the_accent_on_the_member_the_title_names(self):
        req, names = eu27_request()
        self.narrowed(req, names, ["movers", "overtake", "tiles"], "movers", {"DK", "RO"}, {"DK"})
        req, names = wb12_request()
        self.narrowed(req, names, ["movers", "overtake", "tiles"], "movers", {"USA", "CHN"}, {"USA"})

    def test_the_grid_keeps_the_accent_on_the_lit_members_the_title_names(self):
        req, names = wb12_request()
        _, new = self.narrowed(req, names, ["overtake", "below"], "below", {"BRA", "FRA", "GBR", "IDN", "IND", "ZAF"}, {"BRA", "FRA", "GBR", "IDN", "IND"})
        self.assertIn('data-code="ZAF" data-lit="1"', new)   # still lit, in ink

    def test_the_overtake_drops_the_accent_from_a_faller_the_title_does_not_name(self):
        """The title names the riser and the one it passed; the accent was on the riser and the one that fell most (another member)."""
        req, names = eu27_request()
        sec, *_ = self.draw(req, names, ["movers", "overtake", "tiles"], "overtake")
        self.assertEqual(set(story.headline_names(sec["title"])), {"DK", "LV"})
        sec, old, new, named = self.draw(req, names, ["movers", "overtake", "tiles"], "overtake")
        self.assertEqual(accent_codes(old), {"DK", "PL"})
        self.assertEqual(accent_codes(new), {"DK", "LV"})                    # the riser and the one it passed: both ends of the title's sentence
        self.assertEqual(accent_codes(new), named)
        self.assertIn(">波兰<", old); self.assertIn(">波兰<", new)          # the faller is still named by its rows

    def test_the_strip_leads_the_title_does_not_name_lose_the_accent_and_keep_their_labels(self):
        req, names = wb24_request()
        _, new = self.narrowed(req, names, ["overtake", "ends"], "overtake_dot_strip", {"CHN", "CHE", "NLD"}, set())
        for c in ("CHN", "CHE", "NLD"): self.assertIn(f'data-leader="lead {c}"', new)

    def test_a_rank_whose_title_names_both_ends_draws_the_first_named_in_the_accent_and_the_other_in_ink(self):
        """"Highest ... lowest" in one headline: both rows are marked (bold names), but the headline leads: only the row it names first is red,
        the other end (and the whole's row) dark ink, so the section has one focal point (before, both ends were red, and a reviewer read the
        rank's two red bars against a legend of one)."""
        for mk, picks in ((wb12_request, ["overtake", "rank"]), (wb24_request, ["overtake", "rank"]), (eu_request, ["path", "rank"])):
            req, names = mk()
            composed = FN.compose({**req, "picks": picks})
            sec = next(x for x in composed["sections"] if x["layer"] == "rankbar")
            named = set(story.headline_names(sec["title"]))
            rows = {r["code"] for r in composed["leaves"]["rankbar"]["rows"]}
            given = story.accent_only({"sections": composed["sections"], "hero": {"leaves": composed["leaves"]}})
            was = composed["leaves"]["rankbar"]["highlight"]
            self.assertGreater(len(named & rows), 1, mk.__name__)
            self.assertEqual(set(story.rank_style({"leaves": given})["rankbar"]["highlight_row"].split(",")), (named & rows) | {was}, mk.__name__)
            rows_, _ = ledger(req, composed, names)
            K.setup(rows_, names, run.tables)
            import rankbar
            svg = rankbar.draw({"data": given["rankbar"], "style": {"rankbar": story.rank_style({"leaves": given})["rankbar"]}})
            svg = svg[0] if isinstance(svg, tuple) else svg
            lead = next(c for c in story.headline_order(sec["title"]) if c in rows)
            self.assertEqual(given["rankbar"]["accent_only"], [lead], mk.__name__)
            self.assertEqual(len(re.findall(r'<rect [^>]*fill="var\(--accent\)"', svg)), 1, mk.__name__)                                 # one red bar
            self.assertEqual(len(re.findall(r'<rect [^>]*fill="var\(--t-title\)"', svg)), len((named & rows) | {was}) - 1, mk.__name__)   # the others marked in ink

    def test_a_slope_chart_draws_both_rows_its_title_names_in_the_accent(self):
        req, names = eu27_request()
        _, old, new, named = self.draw(req, names, ["movers", "overtake", "tiles"], "overtake")
        self.assertEqual(accent_codes(new), named)
        self.assertEqual(named, {"DK", "LV"})
        self.assertLessEqual(accent_codes(old) & named, accent_codes(new))

    def test_red_is_the_page_headline_s_subject_and_nothing_else(self):
        """One meaning of red a page (11-28): only the page headline's subject (story.page_focus) takes the accent in a picture. A headline
        naming no member leaves every picture without it; a composition's headline naming the place and the part is about the part (the
        one its 100% bars draw as a part), so the bars that draw it keep it, the uses' bar, the place's line and the movers' columns do not."""
        secs = [{"id": "a", "layer": "rankbar", "title": "x {name.SE}"}, {"id": "b", "layer": "winners_losers", "title": "y {name.SE}"}]
        leaves = {"rankbar": {"rows": [{"code": "SE"}, {"code": "FI"}], "highlight": "SE"}, "winners_losers": {"up": {}, "down": {}}}
        got = story.accent_only({"title": "t", "sections": secs, "hero": {"leaves": leaves}})
        self.assertEqual((got["rankbar"]["accent_only"], got["winners_losers"]["accent_only"]), ([], []))
        got = story.accent_only({"title": "t {name.SE}", "sections": secs, "hero": {"leaves": leaves}})
        self.assertEqual((got["rankbar"]["accent_only"], got["winners_losers"]["accent_only"]), (["SE"], []))   # a column is a group, never the subject
        secs = [{"id": "level", "layer": "part_whole", "title": "w"}, {"id": "trend", "layer": "line", "title": "{name.DE} v"},
                {"id": "flow", "layer": "stacked100", "title": "{name.DE} {name.ind}"}]
        leaves = {"part_whole": {"parts": ["fossil", "renewable"]}, "line": {"series": [{"code": "DE"}]}, "stacked100": {"parts": ["ind", "tra"]}}
        spec = {"title": "{name.DE} {name.fossil}", "sections": secs, "hero": {"leaves": leaves}}
        self.assertEqual(story.page_focus(spec, leaves), ["fossil"])
        got = story.accent_only(spec)
        self.assertEqual([got[k]["accent_only"] for k in ("part_whole", "line", "stacked100")], [["fossil"], [], []])
        self.assertEqual(story.page_focus({"title": "{name.SE} {name.FI}"}, {}), ["SE"])   # no parts drawn: the first it names

    def test_the_dot_strip_lead_limit_story_keeps_is_the_strips_own(self):
        import dot_strip
        self.assertEqual(story.DOT_LEAD_MAX, dot_strip.LEAD_MAX)
        data = {"rows": [{"code": c} for c in "ABCDEFGHIJKLMNOP"], "lead": list("ABCDEFGHIJKL")}
        spec = {"sections": [{"id": "s", "layer": "dot_strip", "title": "x {name.M} {name.N}"}], "hero": {"leaves": {"dot_strip": data}}}
        self.assertEqual(story.accent_only(spec)["dot_strip"]["lead"], list("ABCDEFGHIJKL"))   # the limit stays: the findings' list stands
        spec["hero"]["leaves"]["dot_strip"] = {**data, "lead": list("ABC")}
        got = story.accent_only(spec)["dot_strip"]
        self.assertEqual((got["lead"], got["accent_only"]), (list("ABCMN"), ["M", "N"]))        # a named row of the strip is led and in the accent

    def marks_of(self, svg, code, name):
        """Every element of a drawn svg that is the member's: its shapes and joins (data-code, data-join), its leaders (data-leader),
        and each <text> that prints its name."""
        own = re.findall(rf'<(?:rect|circle|line|path|polyline|polygon|g)\b[^>]*data-(?:code|join|leader)="(?:lead )?{code}"[^>]*>', svg)
        texts = [t for t in re.findall(r"<text\b[^>]*>.*?</text>", svg, re.S) if f">{name}<" in t]
        return own, texts

    def test_a_member_out_of_the_accent_keeps_its_label_leader_and_mark_in_the_plain_colour(self):
        """The leaves that keep their marked list (story.ACCENT_ONLY), where a narrowed list would drop a label, a leader or a lit
        glyph: the member taken out of the accent has the same shapes, leader and name texts before and after, only their colours,
        widths, opacities and weights differ, and none is in the accent after."""
        for mk, picks, sid, code, kinds in ((wb24_request, ["overtake", "ends"], "overtake_dot_strip", "CHE", ("circle", "line", "text")),
                                            (eu27_request, ["movers", "overtake", "tiles"], "overtake", "PL", ("line", "circle", "text")),
                                            (wb12_request, ["overtake", "below"], "below", "ZAF", ("rect", "text"))):
            req, names = mk()
            sec, old, new, named = self.draw(req, names, picks, sid)
            self.assertIn(sec["layer"], story.ACCENT_ONLY)
            self.assertNotIn(code, named)
            o_own, o_txt = self.marks_of(old, code, names[code])
            n_own, n_txt = self.marks_of(new, code, names[code])
            for k in kinds: self.assertTrue(any(x.startswith(f"<{k}") for x in o_own + o_txt), (sid, k))
            if sec["layer"] == "dot_strip": self.assertTrue(any("data-leader" in x for x in n_own), sid)   # its leader is still drawn
            # a slope chart gives a member the headline names a label of its own, so the chart's board and the dots move a little: its shapes are compared without their places
            flat = (lambda x: re.sub(r' (cx|cy|x|y|x1|x2|y1|y2|d|points|transform)="[^"]*"', "", colourless(x))) if sec["layer"] == "rank_slope" else colourless
            self.assertEqual([flat(x) for x in n_own], [flat(x) for x in o_own], sid)
            self.assertEqual([flat(x) for x in n_txt], [flat(x) for x in o_txt], sid)
            self.assertTrue(any("var(--accent)" in x for x in o_own + o_txt), sid)
            self.assertFalse(any("var(--accent)" in x for x in n_own + n_txt), sid)

    def test_a_section_whose_marks_the_title_names_is_drawn_as_it_was(self):
        for mk, picks, sid in ((eu_request, ["movers", "overtake"], "overtake"), (wb24_request, ["groups", "rank"], "groups_dot_strip"),
                               (wb12_request, ["overtake", "members"], "members")):
            req, names = mk()
            sec, old, new, named = self.draw(req, names, picks, sid)
            self.assertTrue(accent_codes(old) and accent_codes(old) <= named, (sid, accent_codes(old), named))
            self.assertEqual(new, old, sid)

    def test_no_section_of_any_two_picks_draws_in_the_accent_a_member_its_title_does_not_name(self):
        """Every ordered pair of candidates on four shapes, each titled section that marks members: its accent is within its title's names."""
        n = 0
        for mk in (eu_request, wb_request, eu27_request, wb24_request):
            req, names = mk()
            ids = [c["id"] for c in FN.candidates(req)[1]]
            for a in ids:
                for b in ids:
                    if a == b: continue
                    try: composed = FN.compose({**req, "picks": [a, b]})
                    except FN.Refused: continue
                    rows, _ = ledger(req, composed, names)
                    K.setup(rows, names, run.tables)
                    given = story.accent_only({"sections": composed["sections"], "hero": {"leaves": composed["leaves"]}})
                    for s in composed["sections"]:
                        if s["layer"] not in story.ACCENT_ONLY + story.ACCENT_DATA or not s.get("title"): continue
                        svg = __import__(s["layer"]).draw({"data": given[s["layer"]], "style": {s["layer"]: dict(composed.get("style", {}).get(s["layer"], {}))}})
                        svg = svg[0] if isinstance(svg, tuple) else svg
                        self.assertLessEqual(accent_codes(svg), set(story.headline_names(s["title"])), (mk.__name__, a, b, s["id"]))
                        n += 1
        self.assertGreater(n, 50)

    def test_the_page_child_draws_each_section_s_accent_within_its_h2_names(self):
        """Through the real child (run.py): each titled section's svg on the page marks in the accent only members its h2 names by
        their name rows; the grid's legend swatch is ink when a lit glyph its headline does not name is drawn in ink."""
        for mk, picks in ((eu27_request, ["movers", "overtake", "tiles"]), (wb12_request, ["below", "overtake", "members"])):
            req, names = mk()
            composed, _, _, page_html = Findings._page(self, req, names, picks)
            n = 0
            for sid, body in re.findall(r'<section class="sec" data-id="([a-z0-9_]+)"[^>]*>(.*?)</section>', page_html, re.S):
                h2 = re.search(r"<h2\b[^>]*>(.*?)</h2>", body, re.S)
                svg = re.search(r"<svg\b.*?</svg>", body, re.S)
                if not h2 or not svg: continue
                named = set(re.findall(r'data-src="name:[^"]*:([^":]+)"', h2[1]))
                focus = set(re.findall(r"\{name\.([A-Za-z0-9_]+)\}", composed["title"])[:1])   # 11-30: the page's subject is red wherever drawn
                self.assertLessEqual(accent_codes(svg[0]), named | focus, (mk.__name__, sid))
                n += 1
            self.assertGreaterEqual(n, 3, mk.__name__)
            if "unit_grid" in composed["leaves"]:
                self.assertIn('<span class="sw ink"></span><span data-word="grid.legend">', page_html)


class NotesStandAgainstAReference(unittest.TestCase):
    """A short note that only gave a last value ("the best trend's member, its last value") says where that value stands against a
    reference row of the page: a percent measure by the gap in percentage points (op minus), any other unit by the multiple (op times);
    every number a fact; with no reference row, or where the two print alike, the note stays as it was."""

    def pct(self, req):
        defs = {**req["fmt_defs"], "x": {"scale": 1, "dec": 1, "suffix": "%"}, "pp": {"scale": 1, "dec": 1, "suffix": " 个百分点"}}
        return {**req, "fmt_defs": defs, "fmts": {**req["fmts"], "delta": "pp"}}

    def notes(self, req, picks, sid, names=None):
        """(the composed page, the evaluated facts, the notes of section `sid`)."""
        composed = FN.compose({**req, "picks": picks})
        sec = next(x for x in composed["sections"] if x["id"] == sid)
        _, facts = ledger(req, composed, names or EU_NAMES)
        return composed, facts, composed["leaves"][sec["layer"]]["notes"]

    def words(self, note):
        return "".join(x.get("w", "") for x in note["text"])

    def test_the_members_notes_say_the_gap_in_points_on_a_percent_measure(self):
        req, _ = eu_request()
        composed, facts, notes = self.notes(self.pct(req), ["path", "members"], "members")
        self.assertEqual(composed["facts"]["sm_w"].get("op", "value"), "value")   # a whole row: the reference is the whole, not the mean
        self.assertEqual(len(notes), 2)
        for n, who in zip(notes, ("sm_se", "sm_mt")):
            self.assertEqual(n["num"], f"fact:{who}")
            src = [x["src"] for x in n["text"] if "src" in x]
            self.assertEqual(src[0], "fact:sm_w"); name = src[1][5:]
            f = facts[name]
            self.assertEqual((composed["facts"][name]["op"], composed["facts"][name]["fmt"]), ("minus", "pp"))
            self.assertAlmostEqual(f["v"], abs(facts[who]["v"] - facts["sm_w"]["v"]), places=6)
            self.assertGreater(f["v"], 0)
            self.assertTrue(self.words(n).endswith("高 ") or self.words(n).endswith("低 "), self.words(n))
            self.assertEqual("高" if facts[who]["v"] > facts["sm_w"]["v"] else "低", self.words(n)[-2])

    def test_the_members_notes_say_the_multiple_on_any_other_unit(self):
        req, _ = eu_request()
        composed, facts, notes = self.notes(req, ["path", "members"], "members")
        for n, who in zip(notes, ("sm_se", "sm_mt")):
            name = [x["src"] for x in n["text"] if "src" in x][1][5:]
            f = facts[name]
            self.assertEqual((composed["facts"][name]["op"], composed["facts"][name]["fmt"]), ("times", "times"))
            big, small = sorted((facts[who]["v"], facts["sm_w"]["v"]), reverse=True)
            self.assertAlmostEqual(f["v"], big / small, places=6)
            self.assertGreater(f["v"], 1)
            self.assertTrue(self.words(n).endswith(" 倍"), self.words(n))
            # the larger is the one the sentence starts from: the member itself, else the reference ("... is it N times")
            self.assertEqual(facts[who]["v"] > facts["sm_w"]["v"], "是它的" not in self.words(n))

    def test_with_no_whole_the_notes_stand_against_the_members_simple_mean(self):
        req, _ = wb_request()
        for r, op in ((req, "times"), (self.pct(req), "minus")):
            composed, facts, notes = self.notes(r, ["members", "spread"], "members", WB_NAMES)
            ref = composed["facts"]["sm_w"]
            self.assertEqual(ref["op"], "mean")
            codes = ref["filter"]["country"]
            self.assertGreaterEqual(len(codes), 3)
            self.assertEqual(len(notes), 2)
            for n in notes:
                self.assertEqual(self.words(n).count("各国平均（不加权"), 1, self.words(n))     # named for what it is, never the whole or the EU
                self.assertFalse({"欧盟", "整体"} & {x.get("name") for x in n["text"]} | ({"欧盟", "整体"} if "整体" in self.words(n) else set()))
                srcs = [x["src"] for x in n["text"] if "src" in x]
                self.assertEqual(srcs[0], "fact:sm_w")
                self.assertEqual(composed["facts"][srcs[1][5:]]["op"], op)
                self.assertEqual(composed["facts"][srcs[1][5:]]["b" if op == "minus" else "b"] in ("sm_w",) or composed["facts"][srcs[1][5:]]["a"] == "sm_w", True)

    def test_a_gap_between_two_percentages_is_in_points_on_the_rank(self):
        for mk, picks in ((wb12_request, ["overtake", "rank"]), (eu_request, ["path", "rank"])):
            req, names = mk()
            for r, want in ((self.pct(req), "pp"), (req, req["fmts"]["value"])):
                composed = FN.compose({**req, **r, "picks": picks})
                gaps = {k: v for k, v in composed["facts"].items() if k.startswith("g_")}
                self.assertTrue(gaps, mk.__name__)
                self.assertEqual({v["fmt"] for v in gaps.values()}, {want}, mk.__name__)

    def test_the_rank_column_of_a_percent_gap_is_the_number_alone_under_a_head_in_points(self):
        import rankbar
        for mk, picks in ((wb12_request, ["overtake", "rank"]), (eu_request, ["path", "rank"])):
            req, names = mk()
            for r, pct in ((self.pct(req), True), (req, False)):
                composed = FN.compose({**req, **r, "picks": picks})
                data = composed["leaves"]["rankbar"]
                head = "".join(x.get("w", "") for x in data["share_head"])
                self.assertEqual(head.endswith("（个百分点）"), pct, (mk.__name__, head))
                cells = {x["code"]: x for x in data["rows"]}
                self.assertEqual({x["share_text"].endswith(".n") for x in cells.values()}, {pct})
                self.assertEqual([c for c, x in cells.items() if x.get("share_none")], [data["highlight"]])   # the row the column is measured from has no cell
                rows_, _ = ledger({**req, **r}, composed, names)
                K.setup(rows_, names, run.tables)
                svg = rankbar.draw({"data": data, "style": {"rankbar": {"highlight_row": data["highlight"]}}})
                svg = svg[0] if isinstance(svg, tuple) else svg
                shares = re.findall(r'data-src="fact:g_([a-z0-9_]+?)(?:\.n)?"', svg)
                self.assertEqual(len(shares), len(cells) - 1)
                self.assertNotIn(f"g_{data['highlight'].lower()}", shares)

    def test_the_overtake_notes_name_the_ranks_it_started_and_ended_on(self):
        req, names = eu27_request()
        composed, facts, notes = self.notes(req, ["movers", "overtake", "tiles"], "overtake", names)
        got = {n["num"]: n for n in notes}
        for num, verb in (("fact:ot_fall", "掉到"), ("fact:ot_rise", "升到")):
            n = got[num]
            srcs = [x["src"] for x in n["text"] if "src" in x]
            words = self.words(n)
            self.assertIn(f"从第 ", words); self.assertIn(verb, words)
            a, b = (composed["facts"][x[5:]] for x in srcs[:2])   # a third, the multiple of the average move, when the note has one (ChangeNotes)
            self.assertEqual(srcs[2:], [f"fact:k_{num[5:]}"] if len(srcs) > 2 else [])
            self.assertEqual((a["op"], b["op"]), ("position", "position"))          # the ranks are the position facts the rows print
            self.assertEqual(sorted({a["time"], b["time"]}), sorted({composed["facts"][srcs[0][5:]]["time"], composed["facts"][srcs[1][5:]]["time"]}))
            diff = facts[num[5:]]["v"]
            self.assertEqual(abs(facts[srcs[0][5:]]["v"] - facts[srcs[1][5:]]["v"]), abs(diff))   # the note's own number is the gap of the two ranks it names

    def test_a_gap_that_prints_as_nothing_keeps_the_plain_note(self):
        req, _ = eu_request()
        req = self.pct(req)
        last = max(r["time"] for r in req["rows"] if r["dims"].get("geo") == "SE" and r["table"] == req["main"]["table"])
        # the whole's last value is the best member's, to the printed place
        top = next(r["value"] for r in req["rows"] if r["dims"].get("geo") == "SE" and r["time"] == last and r["table"] == req["main"]["table"])
        rows = [dict(r, value=top) if r["dims"].get("geo") == "EU27_2020" and r["time"] == last and r["table"] == req["main"]["table"] else r for r in req["rows"]]
        composed, _, notes = self.notes({**req, "rows": rows}, ["members", "rank"], "members")
        self.assertEqual(self.words(notes[0]), "走势最好的，末年的值")
        self.assertNotIn("vs_hi", composed["facts"])

    def stands_against_the_lowest(self, req, names, picks, sid, word, key, both):
        composed, facts, notes = self.notes(req, picks, sid, names)
        hit = [n for n in notes if word in self.words(n)]
        self.assertEqual(len(hit), 1, [self.words(n) for n in notes])
        self.assertIn("最低的", self.words(hit[0]))
        f = composed["facts"][key]
        self.assertIn(f["op"], ("minus", "times"))
        self.assertGreater(facts[key]["v"], 0 if f["op"] == "minus" else 1)
        self.assertEqual(f["op"], "minus" if both else "times")

    def test_the_map_note_stands_against_the_lowest(self):
        req, names = eu_chain_request()
        req = {**req, "points": {c: list(geo.PT[c]) for c in EU_MEMBERS}}
        self.stands_against_the_lowest(req, names, ["map", "rank"], "map", "第二高的", "vs_second", False)
        self.stands_against_the_lowest(self.pct(req), names, ["map", "rank"], "map", "第二高的", "vs_second", True)

    def test_the_tile_note_stands_against_the_lowest(self):
        req, names = eu27_request()
        self.stands_against_the_lowest(req, names, ["path", "tiles"], "tiles", "整体的值", "vs_whole", False)
        self.stands_against_the_lowest(self.pct(req), names, ["path", "tiles"], "tiles", "整体的值", "vs_whole", True)


class ClosingSpeaksOfRanksOnlyWithRanks(unittest.TestCase):
    """(12-04) The lagging arc has no closing line: it only named the two ends again (findings.closing), whatever its sections (a page with ranks, a page
    with none). On two data shapes."""

    def end(self, mk, picks):
        req, names = mk()
        return FN.compose({**req, "picks": picks})

    def test_the_closing_line_follows_the_sections(self):
        for mk in (eu27_plain, wb24_request):
            for picks, ranked in ((["below", "ends", "movers"], False), (["ends", "groups", "movers"], False), (["rank", "ends", "movers"], True),
                                  (["ends", "overtake", "movers"], True)):
                composed = self.end(mk, picks)
                self.assertEqual(composed["arc"]["id"], "lagging", (mk.__name__, picks))
                # (12-04) no closing line that only restates the two ends (findings.closing): the page has none, whatever the sections
                self.assertIsNone(composed["end"], (mk.__name__, picks))


class NoNoteSaysItTwice(unittest.TestCase):
    """The same note (the same number, by what it computes, and the same words) stands once on the page, in the first section that has it:
    the highest over the lowest is said by the two-ends section and again by the map's range; the later one goes. A note that differs stays."""

    def notes(self, req, picks):
        c = FN.compose({**req, "picks": picks})
        return {l: [n["num"] for n in d.get("notes", [])] for l, d in c["leaves"].items() if isinstance(d, dict) and d.get("notes")}

    def test_the_ends_note_is_not_said_again_by_the_map(self):
        from test_story_findings import eu27_request
        for mk in (eu27_plain, lambda: eu27_plain(whole=True), eu27_request):
            req, _ = mk()
            both = self.notes(req, ["below", "ends", "map"])
            self.assertIn("fact:d_hl", both["pair_bars"])
            self.assertNotIn("fact:mrange", both["member_map"])      # the map's range is the ends' difference in the same words
            self.assertIn("fact:mp_fi", both["member_map"])          # the map's other note says something else and stays
            one = self.notes(req, ["below", "map", "movers"])
            self.assertIn("fact:mrange", one["member_map"])          # with no ends section before it the map's note stands

    def test_no_two_notes_of_a_page_say_the_same(self):
        for mk in (eu27_plain, lambda: eu27_plain(whole=True), eu_request, wb24_request):
            req, _ = mk()
            for picks in (["below", "ends", "map"], ["ends", "rank", "movers"], ["rank", "ends", "tiles"], ["ends", "members", "overtake"]):
                try: composed = FN.compose({**req, "picks": picks})
                except FN.Refused: continue
                nums = [n["num"] for d in composed["leaves"].values() if isinstance(d, dict) for n in d.get("notes", [])]
                self.assertEqual(len(nums), len(set(nums)), (picks, nums))


class UnitNameHoldsADigit(unittest.TestCase):
    """A unit whose short name holds a digit (a chain-linked volume's base year) comes to the child as the unit table's name entry
    (words.unit_src), never as typed words: every leaf that prints the unit prints that entry, marked with its src, and no digit is
    left in a word. A digit in the unit words with no such entry is still refused."""

    SRC = "name:unit_short_zh:CLV20_EUR_HAB"
    NAME = "欧元/人（2020年不变价）"

    def req(self):
        req, names = eu27_plain(whole=True)
        return {**req, "words": {"measure": "人均国内生产总值", "unit": self.NAME, "unit_src": self.SRC}}, names

    def test_a_digit_in_the_unit_words_alone_is_refused(self):
        req, _ = self.req()
        with self.assertRaisesRegex(FN.Refused, "digit"):
            FN.candidates({**req, "words": {"measure": "人均国内生产总值", "unit": self.NAME}})
        short, FN.short_measure = FN.short_measure, lambda t: None   # a measure with no reviewed short name (12-01: one stands in for the words)
        try:
            with self.assertRaisesRegex(FN.Refused, "digit"):
                FN.candidates({**req, "words": {"measure": "前20国", "unit": "欧元/人", "unit_src": self.SRC}})
        finally: FN.short_measure = short
        with self.assertRaisesRegex(FN.Refused, "name:unit_short_zh"):
            FN.candidates({**req, "words": {"measure": "人均国内生产总值", "unit": "欧元/人", "unit_src": "fact:a.n"}})

    def test_every_leaf_prints_the_unit_as_the_name_entry(self):
        req, names = self.req()
        seen = 0
        for picks in (["rank", "movers", "ends"], ["ends", "rank", "overtake"], ["path", "members", "below"]):
            try:
                composed, _, drawn = draw_all(self, req, names, picks, extra=[{"src": self.SRC, "text": self.NAME}])
            except FN.Refused:
                continue
            for layer, data in composed["leaves"].items():
                if isinstance(data, dict) and "unit" in data:
                    self.assertEqual(data["unit"], [{"src": self.SRC}], layer)
                    self.assertIn(f'data-src="{self.SRC}"', str(drawn[layer]), layer)
                    seen += 1
        self.assertGreater(seen, 3)

    def test_a_unit_with_no_digit_still_goes_as_words(self):
        req, names = eu27_plain(whole=True)
        composed, _, _ = draw_all(self, req, names, ["rank", "movers", "ends"])
        units = [d["unit"] for d in composed["leaves"].values() if isinstance(d, dict) and "unit" in d]
        self.assertTrue(units and all(u == [{"w": req["words"]["unit"]}] for u in units), units)
# ---------------------------------------------------------------- the change notes against the members' average change

def linear_request(table, by, ends, y0, y1, whole=None, fixed=None, text=False):
    """A request whose places go in a straight line from their first value to their last (test-only values, no noise): ends is
    {code: (first, last)}; `text` gives the values as the source's decimal text (the World Bank shape)."""
    fixed = fixed or {}
    rows = []
    for c, (a, b) in ends.items():
        for y in range(y0, y1 + 1):
            v = round(a + (b - a) * (y - y0) / (y1 - y0), 6)
            r = row(table, fixed, by, c, y, v)
            rows.append({**r, "value": f"{v:.2f}"} if text else r)
    main = {"table": table, "by": by, "filter": fixed, **({"whole": whole} if whole else {})}
    if whole: main["members"] = [c for c in ends if c != whole]
    return {"rows": rows, "main": main, "fmts": FMTS, "fmt_defs": FMT_DEFS, "words": {"measure": "人均二氧化碳排放", "unit": "吨／人"}}


WB_T = "EN.GHG.CO2.PC.CE.AR5"
# most rose (the mean change is above 0): the far end of the order fell (no multiple of an average that rose), the member that led at the
# start rose more than the average (the multiple of it)
WB_MOST_ROSE = {"USA": (16.0, 17.0), "CHN": (5.0, 9.0), "IND": (1.0, 2.0), "BRA": (2.0, 2.5), "IDN": (1.5, 2.6), "DEU": (10.0, 8.0),
                "JPN": (9.0, 9.5), "ZAF": (8.0, 7.5)}
# one fell far, the rest rose and the mean rose: the far end is the one that rose most
WB_ONE_FELL = {"USA": (20.0, 10.0), "CHN": (5.0, 9.0), "IND": (1.0, 2.0), "BRA": (2.0, 2.5), "IDN": (1.5, 2.6), "JPN": (9.0, 9.5),
               "DEU": (8.0, 10.0), "ZAF": (6.0, 9.0)}
# the changes sum to 0: the mean did not move
WB_FLAT_MEAN = {"USA": (17.0, 18.0), "DEU": (9.0, 8.0), "CHN": (6.0, 8.0), "IND": (4.0, 2.0), "BRA": (2.5, 3.0), "ZAF": (8.5, 8.0)}
WB_NAMES_ALL = {**WB12_NAMES, "IDN": "印度尼西亚"}


class ChangeNotes(unittest.TestCase):
    """The change notes (spread, movers, overtake) say how many times the members' average change the mover's change is, from facts:
    the average a mean fact over the same members (the mean at the last year less the mean at the first; the rank's, the places' moves
    summed over the bottom place's rank), the multiple a times fact; with no average to stand on (fewer than three members, a mean of 0,
    one that went the other way) the note is the old sentence byte for byte and declares no fact for it."""

    def notes(self, req, picks, sid, names):
        composed = FN.compose({**req, "picks": picks})
        sec = next(x for x in composed["sections"] if x["id"] == sid)
        _, facts = ledger(req, composed, names)
        return composed, facts, {n["num"][5:]: n for n in composed["leaves"][sec["layer"]]["notes"]}

    def words(self, note):
        return "".join(x.get("w", "") for x in note["text"])

    def at(self, req, code, year):
        return next(float(r["value"]) for r in req["rows"] if r["dims"].get(req["main"]["by"]) == code and r["time"] == str(year) and r["table"] == req["main"]["table"])

    def has_k(self, note, num, facts, want):
        """The note ends with its multiple, the fact k_<num> (op times), worth `want`."""
        srcs = [x["src"] for x in note["text"] if "src" in x]
        self.assertEqual(srcs[-1], f"fact:k_{num}", self.words(note))
        self.assertTrue(self.words(note).endswith(" 倍"), self.words(note))
        self.assertAlmostEqual(facts[f"k_{num}"]["v"], want, places=6)

    def test_the_rank_notes_are_set_against_the_average_rank_move_on_a_percent_shape(self):
        for req, names in (eu27_request(), (NotesStandAgainstAReference.pct(None, eu27_request()[0]), EU27_NAMES)):
            composed, facts, notes = self.notes(req, ["movers", "overtake", "tiles"], "overtake", names)
            places = [*EU27, "EU27_2020"]
            v0, v1 = ({c: self.at(req, c, y) for c in places} for y in (2005, 2024))
            rank = lambda v: {c: 1 + sum(1 for w in v.values() if w > v[c]) for c in v}
            r0, r1 = rank(v0), rank(v1)
            move = sum(abs(r0[c] - r1[c]) for c in places) / len(places)   # the average rank move, every place of the slope (the whole among them)
            for num, word in (("ot_fall", "story.note.ot.fall_ref"), ("ot_rise", "story.note.ot.rise_ref")):
                n = notes[num]
                self.assertEqual(n["text"], FN.ST(word, c=next(x["name"] for x in n["text"] if "name" in x), a=n["text"][3]["src"][5:], b=n["text"][5]["src"][5:], k=f"k_{num}"))
                self.assertTrue(self.words(n).endswith("，是平均名次变动的  倍"), self.words(n))
                self.has_k(n, num, facts, facts[num]["v"] / move)
                self.assertGreater(facts[f"k_{num}"]["v"], 1)
            # the average is the summed moves over a position fact worth the number of places (the bottom place's rank), no count of places
            avg = composed["facts"]["ot_avg"]
            self.assertEqual(avg["op"], "times"); self.assertEqual(composed["facts"][avg["b"]]["op"], "position")
            self.assertEqual(facts[avg["b"]]["v"], len(places))
            self.assertEqual({q.get("op") for q in composed["facts"].values()} & {"n", "count"}, set())
            self.assertAlmostEqual(facts["ot_avg"]["v"], move, places=9)

    def test_the_value_notes_are_set_against_the_average_change_on_a_world_bank_shape(self):
        # the spread: the mean fell, so the one that fell most is set against it and the one that rose most keeps its old words
        req, names = wb_request()
        composed, facts, notes = self.notes(req, ["spread", "ends"], "spread", names)
        ch = {c: self.at(req, c, 2022) - self.at(req, c, 2010) for c in WB}
        mean = sum(ch.values()) / len(ch)
        self.assertLess(mean, 0)
        self.assertEqual(notes["d_usa"]["text"], FN.ST("story.note.spread.fall_ref", c="USA", k="k_d_usa"))
        self.has_k(notes["d_usa"], "d_usa", facts, ch["USA"] / mean)
        self.assertEqual(composed["facts"]["sp_mch"], {"op": "minus", "a": "sp_m1", "b": "sp_m0", "fmt": "x"})
        self.assertEqual((composed["facts"]["sp_m0"]["op"], composed["facts"]["sp_m0"]["filter"]["country"]), ("mean", sorted(WB)))
        self.assertEqual(notes["d_chn"], FN.note("d_chn", "story.note.spread.rise_opp", c="CHN", m="sp_mdn"))   # opposite sign: the mean fell
        self.assertAlmostEqual(facts["sp_mdn"]["v"], -mean, places=9)
        self.assertNotIn("k_d_chn", composed["facts"])
        # the movers: the far end fell while the mean rose (no multiple: the note says the mean rose, by its own change); the member
        # that led at the start rose more than the mean
        req = linear_request(WB_T, "country", WB_MOST_ROSE, 2010, 2022, text=True)
        composed, facts, notes = self.notes(req, ["movers", "ends"], "movers", WB_NAMES_ALL)
        ch = {c: b - a for c, (a, b) in WB_MOST_ROSE.items()}; mean = sum(ch.values()) / len(ch)
        self.assertEqual(notes["mv_do"], FN.note("mv_do", "story.note.mv.down_most_opp", c="DEU", m="mv_mup"))
        self.assertAlmostEqual(facts["mv_mup"]["v"], mean, places=9)
        self.assertNotIn("k_mv_do", composed["facts"])
        self.assertEqual(notes["mv_dl"]["text"], FN.ST("story.note.mv.lead_up_ref", c="USA", k="k_mv_dl"))
        self.has_k(notes["mv_dl"], "mv_dl", facts, ch["USA"] / mean)
        self.assertEqual(ungrouped(composed["facts"]["k_mv_dl"]), {"op": "times", "a": "mv_dl", "b": "mv_mup", "fmt": "times"})
        # one fell far and the mean rose: the one that rose most, k times the mean rise
        req = linear_request(WB_T, "country", WB_ONE_FELL, 2010, 2022, text=True)
        composed, facts, notes = self.notes(req, ["movers", "ends"], "movers", WB_NAMES_ALL)
        ch = {c: b - a for c, (a, b) in WB_ONE_FELL.items()}; mean = sum(ch.values()) / len(ch)
        self.assertEqual(notes["mv_do"]["text"], FN.ST("story.note.mv.up_most_ref", c="CHN", k="k_mv_do"))
        self.has_k(notes["mv_do"], "mv_do", facts, ch["CHN"] / mean)

    def test_the_smallest_mover_says_the_average_is_k_times_it(self):
        """All rose: the far end rose least, and the larger (the average) is the one said to be N times (the level notes' rule)."""
        req, names = eu27_request()
        composed, facts, notes = self.notes(req, ["movers", "tiles"], "movers", names)
        ch = {c: self.at(req, c, 2024) - self.at(req, c, 2005) for c in EU27}; mean = sum(ch.values()) / len(ch)
        lo = min(ch, key=lambda c: (ch[c], c))
        self.assertEqual(notes["mv_do"]["text"], FN.ST("story.note.mv.up_least_ref_lo", c=lo, k="k_mv_do"))
        self.has_k(notes["mv_do"], "mv_do", facts, mean / ch[lo])
        # the request's times format, or its whole one where the multiple rounds whole at a place (WholeMultiples): this shape's 2.008 prints 2
        whole = round(mean / ch[lo], 1) == round(mean / ch[lo])
        self.assertEqual(ungrouped(composed["facts"]["k_mv_do"]), {"op": "times", "a": "mv_mup", "b": "mv_do", "fmt": "yr" if whole else "times"})

    def test_a_spread_end_whose_mean_went_the_other_way_says_so(self):
        """The spread's rise and fall notes when the members' mean change went the other way: no multiple, the mean's own change that
        way (sp_mch when it rose, sp_mdn when it fell), recomputed from the rows; on a World Bank value shape (the mean rose, the
        biggest fall is told) and a Eurostat percent shape (the mean fell, the biggest rise is told)."""
        fell = {"AA": (50.0, 40.0), "BB": (45.0, 48.0), "CC": (40.0, 30.0), "DD": (35.0, 25.0), "EE": (30.0, 33.0), "FF": (20.0, 12.0), "GG": (10.0, 11.0)}
        names = {"AA": "甲", "BB": "乙", "CC": "丙", "DD": "丁", "EE": "戊", "FF": "己", "GG": "庚"}
        seen = set()
        for req, nm, y0, y1 in ((linear_request(WB_T, "country", WB_MOST_ROSE, 2010, 2022, text=True), WB_NAMES_ALL, 2010, 2022),
                                (NotesStandAgainstAReference.pct(None, linear_request("nrg_ind_ren", "geo", fell, 2005, 2024, fixed={"nrg_bal": "REN"})), names, 2005, 2024)):
            composed, facts, notes = self.notes(req, ["spread", "ends"], "spread", nm)
            codes = {r["dims"][req["main"]["by"]] for r in req["rows"]}
            ch = {c: self.at(req, c, y1) - self.at(req, c, y0) for c in codes}
            mean = sum(ch.values()) / len(ch)
            for num, n in notes.items():
                c = num[2:].upper()
                if ch[c] * mean >= 0: continue
                self.assertNotIn("倍", self.words(n), num); self.assertIn("反而", self.words(n), num); self.assertIn("平均", self.words(n), num)
                m = "sp_mch" if mean > 0 else "sp_mdn"
                self.assertEqual(n, FN.note(num, "story.note.spread.rise_opp" if ch[c] > 0 else "story.note.spread.fall_opp", c=c, m=m))
                self.assertAlmostEqual(facts[m]["v"], abs(mean), places=6)
                seen.add("rise" if ch[c] > 0 else "fall")
        self.assertEqual(seen, {"rise", "fall"})

    def test_a_mean_that_did_not_move_keeps_the_old_sentences(self):
        req = linear_request(WB_T, "country", WB_FLAT_MEAN, 2010, 2022, text=True)
        self.assertEqual(sum(b - a for a, b in WB_FLAT_MEAN.values()), 0)
        for picks, sid, olds in ((["spread", "ends"], "spread", {"d_chn": ("story.note.spread.rise", "CHN"), "d_ind": ("story.note.spread.fall", "IND")}),
                                 (["movers", "ends"], "movers", None)):
            composed, facts, notes = self.notes(req, picks, sid, WB_NAMES_ALL)
            self.assertFalse([k for k in composed["facts"] if k.startswith(("k_", "sp_m", "mv_m"))], sid)
            for num, n in notes.items():
                self.assertNotIn("倍", self.words(n), (sid, num))
            for num, (word, c) in (olds or {}).items():
                self.assertEqual(notes[num], FN.note(num, word, c=c))

    def test_a_rank_tied_at_the_bottom_both_years_keeps_the_old_sentences(self):
        ends = {"AA": (50.0, 40.0), "BB": (45.0, 48.0), "CC": (40.0, 30.0), "DD": (35.0, 52.0), "EE": (30.0, 33.0), "FF": (5.0, 6.0), "GG": (5.0, 6.0)}
        names = {"AA": "甲", "BB": "乙", "CC": "丙", "DD": "丁", "EE": "戊", "FF": "己", "GG": "庚"}
        req = linear_request("nrg_ind_ren", "geo", ends, 2005, 2024, fixed={"nrg_bal": "REN"})
        composed, facts, notes = self.notes(req, ["overtake", "ends"], "overtake", names)
        self.assertEqual(notes["ot_fall"], FN.note("ot_fall", "story.note.ot.fall", c="AA", a="ot_a_aa", b="ot_b_aa"))
        self.assertFalse([k for k in composed["facts"] if k.startswith(("k_", "ot_avg", "ot_s", "ot_m_"))])
        # the same with the bottom alone at the last year: the average stands on its rank there
        req = linear_request("nrg_ind_ren", "geo", {**ends, "GG": (5.0, 5.5)}, 2005, 2024, fixed={"nrg_bal": "REN"})
        composed, facts, notes = self.notes(req, ["overtake", "ends"], "overtake", names)
        self.assertEqual(composed["facts"]["ot_avg"]["b"], "ot_b_gg"); self.assertEqual(facts["ot_b_gg"]["v"], len(ends))
        self.assertIn("k_ot_fall", composed["facts"])

    def test_to_average_falls_back_with_fewer_than_three_members_a_zero_mean_or_the_other_way(self):
        q = FN.Req(wb_request()[0])
        base, avg = "story.note.mv.up_most", {"m": {"op": "minus", "a": "x1", "b": "x0", "fmt": "x"}}
        plain = FN.note("d", base, c="CHN")
        for n, d, mean in ((2, 4.0, 1.0), (3, 4.0, 0.0), (3, 4.0, 1e-12), (3, 4.0, -1.0), (3, 1.04, 1.0)):   # the last prints 1.0 times: says nothing
            f = {}
            self.assertEqual(FN.to_average(q, f, base, "d", d, mean, "m", avg, n, c="CHN"), plain, (n, d, mean))
            self.assertEqual(f, {}, (n, d, mean))   # no number made for it
        f = {}
        got = FN.to_average(q, f, base, "d", 4.0, 1.0, "m", avg, 3, c="CHN")
        self.assertEqual(got, FN.note("d", base + "_ref", c="CHN", k="k_d"))
        self.assertEqual(f, {**avg, "k_d": {"op": "times", "a": "d", "b": "m", "fmt": "times"}})
        # a variant the word table does not hold (the largest rise is never below the average): the old words
        f = {}
        self.assertEqual(FN.to_average(q, f, base, "d", 1.0, 4.0, "m", avg, 3, c="CHN"), plain); self.assertEqual(f, {})

    def test_the_notes_print_only_facts_and_fit_their_box_on_the_page(self):
        """Drawn by the real page child on both shapes: every digit of a note is a ledger entry of a fact the page declares, and each note's
        words, laid at the width the layout gives them (the column less the card's padding, rule, gap and number), fit it in three lines."""
        cases = ((eu27_request(), ["movers", "overtake", "tiles"]),
                 ((linear_request(WB_T, "country", WB_MOST_ROSE, 2010, 2022, text=True), WB_NAMES_ALL), ["movers", "spread", "ends"]),
                 (wb_request(), ["spread", "ends"]))
        seen = 0
        for (req, names), picks in cases:
            composed, facts, _, page = Findings._page(self, req, names, picks)
            for sec in re.findall(r'<section class="sec".*?</section>', page, re.S):
                col = re.search(r'<div class="col" style="width:(\d+)px">', sec)
                for item in re.findall(r'<li class="note">(.*?)</li>', sec, re.S):
                    for src in re.findall(r'data-src="fact:([a-z0-9_]+?)(?:\.n)?"', item): self.assertIn(src, composed["facts"])
                    self.assertFalse(re.search(r"[0-9]", re.sub(r"<[^>]+>", "", re.sub(r'<span data-src="[^"]*">[^<]*</span>', "", item))), item)
                    cell, txt = re.match(r'<b class="n">(.*?)</b><span class="nt">(.*)</span>$', item, re.S).groups()
                    num, txt = re.sub(r"<[^>]+>", "", re.sub(r'<span class="u">.*?</span>', "", cell)), re.sub(r"<[^>]+>", "", txt)
                    unit = re.search(r'<span class="u">(.*?)</span>', cell)
                    w = (int(col.group(1)) if col else story.PAGE_W - 640 - 36) - 28 - 3 - 12 - story.note_cell(num, flat(unit[1]) if unit else "", 14)[0]
                    self.assertGreaterEqual(w, 160, (num, txt))   # the number cell, its unit on one line, leaves the words a column
                    lines = K.lay([(txt, None)], 14, w)
                    self.assertLessEqual(len(lines), 3, txt)
                    self.assertTrue(all(sum(K.tw(u, 14) for u, _ in ln) <= w + 14 for ln in lines), txt)   # a line past the box by under one glyph is its closing mark
                    seen += "倍" in txt
        self.assertGreaterEqual(seen, 4)


# ---------------------------------------------------------------- the superlative headlines carry a verb

# The page-good judge's verb list (works/pagegood-1031/pagegood.py, VERB), copied: a headline holds one of these words, the places' names taken out
JUDGE_VERB = ['增', '降', '升', '超', '高于', '低于', '居首', '集中', '占', '达', '成为', '领先', '多于', '少于', '减少', '增加', '下降', '上升', '是', '比', '领跑', '垫底']
SUPERLATIVE_TITLES = {"story.rank.title_top": ["{n:hi}", "{f:rhi}", "{n:lo}", "{f:rlo}"],
                      **{f"story.map.title_{s}": ["{y:y1}", "{n:hi}", "{f:mhi}", "{n:lo}", "{f:mlo}"] for s in ("plain", "east", "west", "north", "south")},
                      **{f"story.tl.title_{s}": ["{y:y1}", "{n:hi}", "{f:thi}", "{n:lo}", "{f:tlo}"] for s in ("plain", "east", "west", "north", "south")}}


class SuperlativeTitles(unittest.TestCase):
    """The headlines that name the highest and the lowest (the highest-and-lowest wording with a number after each name) hold a verb of the judge's list once the places'
    names are taken out, on a Eurostat percent shape and a World Bank shape with units; their slots are the same facts as before."""

    def has_verb(self, text, names):
        for n in sorted(names, key=len, reverse=True): text = text.replace(n, "")
        return [w for w in JUDGE_VERB if w in text]

    def test_every_superlative_title_key_keeps_its_slots_and_reads_with_a_verb(self):
        samples = ((("瑞典", "比利时"), ("65.4%", "14.9%")), (("美国", "尼日利亚"), ("13.6 吨二氧化碳当量/人", "0.6 吨二氧化碳当量/人")))
        for key, slots in SUPERLATIVE_TITLES.items():
            text = FN.WD.WORDS[key]
            self.assertEqual(re.findall(r"\{[fynlg]:\w+\}", text), slots, key)   # the numbers are the same facts
            for (hi, lo), (vhi, vlo) in samples:
                out = text.replace("{y:y1}", "2024 年")
                for slot, v in zip([x for x in slots if x[1] in "fn"], (hi, vhi, lo, vlo)): out = out.replace(slot, v, 1)
                self.assertNotIn("{", out, key)
                self.assertTrue(self.has_verb(out, (hi, lo)), (key, out))

    def headline(self, req, names, picks):
        """The page's headline (the lead's title) with its placeholders printed from the ledger as the page prints them."""
        composed = FN.compose({**req, "picks": picks})
        rows, facts = ledger(req, composed, names)
        entry = {r["src"]: r.get("text") for r in rows if "src" in r}
        def fill(m):
            k = m.group(1)
            if k.startswith("name."): return names[k[5:]]
            if k.endswith(".t"): return entry[f"fact:{k[:-2]}.t.y"] + " 年"
            self.assertIn(k, composed["facts"]); return entry[f"fact:{k}"]
        return re.sub(r"\{([^}]+)\}", fill, composed["title"])

    def test_the_rank_map_and_tile_headlines_hold_a_verb_on_two_shapes(self):
        eu, eu_names = eu27_request()
        eu = NotesStandAgainstAReference.pct(None, eu)
        no_whole = {**eu, "rows": [r for r in eu["rows"] if r["dims"].get("geo") != "EU27_2020"], "main": {k: v for k, v in eu["main"].items() if k != "whole"}}
        wb, wb_names = wb12_request()
        seen = set()
        for req, names in ((eu, eu_names), (no_whole, eu_names), (wb, wb_names)):
            for picks in (["rank", "tiles"], ["map", "rank"], ["tiles", "rank"]):
                if picks[0] not in {c["id"] for c in FN.candidates(req)[1]}: continue
                h1 = self.headline(req, names, picks)
                if "是第" in h1:   # the rank with a whole leads with where the whole stands (story.rank.title): a verb before its number too
                    self.assertRegex(h1, r"^欧盟在 2024 年是第 [0-9]+ 名，[^，]+最高、[^，]+最低$"); self.assertTrue(self.has_verb(h1, names.values()), h1)
                    seen.add(("rank_whole", True)); continue
                self.assertTrue(self.has_verb(h1, names.values()), h1)
                self.assertRegex(h1, r"达 [0-9]"); self.assertRegex(h1, r"只有 [0-9]")
                seen.add((picks[0], "%" in h1))
        self.assertTrue({("rank_whole", True), ("rank", True), ("rank", False), ("map", True), ("map", False), ("tiles", True), ("tiles", False)} <= seen, seen)

    # the headlines as they were before the verbs (commit 011035b3), byte for byte: what a lowest of 0 or below keeps
    OLD = {"story.rank.title_top": "{n:hi}最高，{f:rhi}；{n:lo}最低，{f:rlo}",
           **{f"story.map.title_{s}": "{y:y1}，{n:hi}最高，{f:mhi}；{n:lo}最低，{f:mlo}" + t
              for s, t in (("plain", ""), ("east", "；东边的偏高"), ("west", "；西边的偏高"), ("north", "；北边的偏高"), ("south", "；南边的偏高"))},
           **{f"story.tl.title_{s}": "{y:y1}，" + h + "最高的{n:hi}，{f:thi}；最低的{n:lo}，{f:tlo}"
              for s, h in (("plain", ""), ("north", "北边的偏高："), ("south", "南边的偏高："), ("east", "东边的偏高："), ("west", "西边的偏高："))}}

    def as_title(self, text, prefix, hi, lo):
        """A headline template as the page's wording with the angle's binding (hi, lo, their value facts <prefix><code>, the year of hi's)."""
        k = lambda c: f"{prefix}{c.lower()}"
        out = text.replace("{y:y1}", "{%s.t}" % k(hi)).replace("{n:hi}", "{name.%s}" % hi).replace("{n:lo}", "{name.%s}" % lo)
        return re.sub(r"\{f:\w+(hi|lo)\}", lambda m: "{%s}" % k(hi if m.group(1) == "hi" else lo), out)

    def test_the_old_words_are_kept_as_the_no_verb_variants(self):
        for key, text in self.OLD.items():
            self.assertEqual(FN.WD.WORDS[f"{key}_nov"], text, key)
            self.assertEqual(re.findall(r"\{[fyn]:\w+\}", FN.WD.WORDS[key]), re.findall(r"\{[fyn]:\w+\}", text), key)

    def test_a_lowest_of_zero_or_below_keeps_the_old_headline_on_two_shapes(self):
        eu, eu_names = eu27_request()
        eu = NotesStandAgainstAReference.pct(None, eu)
        eu = {**eu, "rows": [r for r in eu["rows"] if r["dims"].get("geo") != "EU27_2020"], "main": {k: v for k, v in eu["main"].items() if k != "whole"}}
        wb, wb_names = wb12_request()
        family = {"rank": ("story.rank.title_top", "r_"), "map": ("story.map.title_", "mp_"), "tiles": ("story.tl.title_", "tl_")}
        seen = set()
        for req, names, low, last in ((eu, eu_names, "LU", "2024"), (wb, wb_names, "IND", "2022")):
            text = isinstance(req["rows"][0]["value"], str)
            for v in (None, 0.0, -1.5):   # as it is (every value above 0), a lowest of 0, a lowest below 0
                rows = req["rows"] if v is None else [dict(r, value=(f"{v:.2f}" if text else v)) if r["dims"].get(req["main"]["by"]) == low and r["time"] == last else r for r in req["rows"]]
                r = {**req, "rows": rows}
                ids = {c["id"] for c in FN.candidates(r)[1]}
                if v is not None and v < 0: self.assertNotIn("rank", ids)   # the rank draws bars: a value below 0 drops it
                for lead in ("rank", "map", "tiles"):
                    if lead not in ids: continue
                    title = FN.compose({**r, "picks": [lead, next(i for i in ("ends", "movers", "tiles", "map") if i in ids and i != lead)]})["title"]   # the ends need the lowest above 0
                    hi, lo = re.findall(r"\{name\.(\w+)\}", title)[:2]
                    if v is not None: self.assertEqual(lo, low)
                    head, prefix = family[lead]
                    keys = [k for k in self.OLD if k.startswith(head)]
                    want = {self.as_title((self.OLD[k] if v is not None else FN.WD.WORDS[k]), prefix, hi, lo) for k in keys}
                    self.assertIn(title, want, (lead, v))
                    self.assertEqual("达 " in title or "只有 " in title, v is None, (lead, v, title))
                    seen.add((lead, v, text))
        for lead in ("map", "tiles"):
            self.assertTrue({(lead, v, t) for v in (None, 0.0, -1.5) for t in (False, True)} <= seen, (lead, seen))
        self.assertTrue({("rank", v, t) for v in (None, 0.0) for t in (False, True)} <= seen, seen)


class MapsAreGreyButTheNamed(unittest.TestCase):
    """A story page's map (member_map) and tile map fill every member by its value in steps of one grey (wbkit.GREY_RAMP) and only
    the members the section's headline names in the accent, so the section has one focal colour; the map's legend is the grey
    steps and an accent swatch with its words (three classes: one row of the three class swatches, the accent's swatch closing it), and the page legend's map line is the grey ramp. The same on a Eurostat percent
    shape and a World Bank shape with units; the numbers printed are those of the accent ramp's drawing, and the laid-out page
    holds no text over another (the bake's layout checks)."""
    _points, _wb8 = Findings._points, Findings._wb8
    CASES = (("eu map", lambda t: ({**eu_request()[0], "points": t._points(EU_MEMBERS)}, eu_request()[1]), ["path", "map"], "member_map"),
             ("wb map", lambda t: t._wb8(), ["map", "spread"], "member_map"),
             ("eu27 tiles", lambda t: eu27_request(), ["movers", "overtake", "tiles"], "tile_map"),
             ("wb12 tiles", lambda t: wb12_request(), ["movers", "overtake", "tiles"], "tile_map"))

    def section(self, page_html, layer):
        """(the codes the map section's h2 names, its svg)."""
        body = re.search(r'<section class="sec" data-id="[a-z0-9_]+"[^>]*>((?:(?!</section>).)*data-layer="' + layer + r'".*?)</section>', page_html, re.S)[1]
        h2 = re.search(r"<h2\b[^>]*>(.*?)</h2>", body, re.S)[1]
        return set(re.findall(r'data-src="name:[^"]*:([^":]+)"', h2)), re.search(r"<svg\b.*?</svg>", body, re.S)[0]

    def test_the_maps_legend_names_the_colour_of_the_pages_set(self):
        # 12-05 (68): the legend said "red is the members the page title names" over navy; it says the set's own colour name (porcelain: dark blue), no token left and no fixed red
        for what, mk, picks, layer in self.CASES[:2]:
            with self.subTest(what=what):
                req, names = mk(self)
                composed, _, _, page_html = Findings._page(self, req, names, picks)
                self.assertEqual(PAL.name_of(composed), "porcelain")
                text = re.sub(r"<[^>]+>", "", page_html)
                self.assertNotIn("{accent_name}", page_html)
                self.assertNotRegex(text, "涂红|红色是|强调色")
                self.assertIn("深蓝色是页标题说的成员", text)

    def test_only_the_named_members_are_red_the_others_one_grey(self):
        seen = set()
        for what, mk, picks, layer in self.CASES:
            req, names = mk(self)
            composed, _, _, page_html = Findings._page(self, req, names, picks)
            named, svg = self.section(page_html, layer)
            cells = {c["code"] for c in composed["leaves"][layer]["cells"]}
            fills = {m[1]: m[0] for m in re.findall(r'<(?:path|rect) [^>]*?fill="([^"]+)"[^>]*data-code="([^"]+)"', svg)}
            self.assertEqual(set(fills), cells, what)                                       # every member is filled
            cuts = layer == "member_map" and "classes" in composed["leaves"][layer]   # classes=cuts: three classes, the accent still only the named
            red = {c for c, f in fills.items() if f == "var(--accent)"}   # (the cuts map's lighter step of the accent is no red)
            # one focal point a page: red only on the member the page headline names first, in every section drawing it (11-30; before, the
            # first such section only), whether the section's own headline names it or not
            focus = set(re.findall(r"\{name\.([A-Za-z0-9_]+)\}", composed["title"])[:1])
            self.assertLessEqual(red, (named | focus) & cells, what)                         # red is what a headline names, no more
            self.assertLessEqual(red, focus, what)                                            # (a headline naming none: no member red, 11-28)
            if focus: self.assertEqual(red, focus & cells, what)
            self.assertTrue(all(fills[c] == "var(--accent)" for c in red), what)
            self.assertLessEqual({f for c, f in fills.items() if c not in red}, set(member_map.STORY_FILLS if cuts else K.GREY_RAMP), what)   # the others: steps of one grey (cuts: three classes)
            self.assertGreater(len({f for c, f in fills.items() if c not in red}), 1, what)           # still graded by value
            self.assertNotIn("--accent", re.sub(r'<(?:path|rect|circle) [^>]*data-code="(?:' + "|".join(sorted(red)) + r')"[^>]*>', "", svg)
                             .replace('fill="var(--accent)" data-part="legend named"', "").replace(member_map.STORY_FILLS[2], ""), what) if red else None   # (a cuts map's lighter step of the accent is no red)
            # the map's legend: the five grey steps in order (three classes: their swatches, the highest first, in one row), and the accent's
            # swatch when a member is red (three classes: closing the row where it has room, else the accent's words alone over it)
            self.assertEqual(re.findall(r'<rect [^>]*fill="([^"]+)" data-part="legend"(?: data-class="\w+")?(?: data-role="legend")?/>', svg), list(reversed(member_map.STORY_FILLS)) if cuts else K.GREY_RAMP, what)
            self.assertIn(len(re.findall(r'data-part="legend named"', svg)), ((0, 1) if cuts else (1,)) if red else (0,), what)
            if cuts: self.assertEqual(len(set(re.findall(r'<rect x="[\d.]+" y="([\d.]+)"[^>]*data-part="legend', svg))), 1, what)
            if red: self.assertIn(FN.WD.WORDS["map.legend.named"], page_html, what)
            # the page legend: the accent line and the map's grey ramp line
            self.assertNotIn('data-word="story.legend.accent"', page_html, what)   # (12-02) no editor's line about red; the marks above are held to the headline's first name
            self.assertIn('<span class="sw ramp"></span><span data-word="story.legend.map">', page_html, what)
            self.assertNotIn("var(--accent)", re.search(r"\.story \.sw\.ramp\{[^}]*\}", page_html)[0], what)
            # the page legend's map line says both colours: the grey steps and the red of the headline's names
            self.assertIn(FN.WD.WORDS["story.legend.map"], page_html, what)
            self.assertIn("颜色越深", FN.WD.WORDS["story.legend.map"]); self.assertIn("深蓝色是页标题说的成员", FN.WD.WORDS["story.legend.map"])
            # the line under the section's head says the colour darkens with the value (12-05: not "grey", the classes' colours are the page set's own)
            body = re.search(r'<section class="sec" data-id="[a-z0-9_]+"[^>]*>((?:(?!</section>).)*data-layer="' + layer + r'".*?)</section>', page_html, re.S)[1]
            if what != "wb map":   # the wb map's section prints no such line; the three classes' line names the classes (their legend names the shades), the plain ramp's the grey ramp
                plain = re.sub(r"<[^>]+>", "", body); self.assertTrue("颜色越深" in plain or "三档着色" in plain, what)
            seen.add(what)
            if red: seen.add("red " + what.split()[0])
        # red is the page headline's subject alone (11-28): the eu page's headline ("even at the best year's pace ...") names no member, so its
        # map's SE, named only by the map's own h2, is no longer red; the other pages' headlines name a member each map draws, so their maps
        # draw it red (11-30: in every section drawing the subject; before, wb12's tiles followed its movers, which took the red first)
        self.assertEqual(seen, {c[0] for c in self.CASES} | {"red wb", "red wb12", "red eu27"}, seen)

    def test_the_numbers_and_places_are_those_of_the_accent_ramp(self):
        """The map leaf drawn with and without accent_only: the same texts (numbers, names) in the same places; only colours move."""
        for what, mk, picks, layer in self.CASES:
            req, names = mk(self)
            composed = FN.compose({**req, "picks": picks})
            rows, _ = ledger(req, composed, names)
            K.setup(rows, names, run.tables)
            given = story.accent_only({"sections": composed["sections"], "hero": {"leaves": composed["leaves"]}})
            self.assertIsNotNone(given[layer].get("accent_only"), what)
            mod = __import__(layer)
            old, new = (mod.draw({"data": d, "style": {}})[0] for d in (composed["leaves"][layer], given[layer]))
            self.assertEqual(story.printed(new), story.printed(old), what)
            key = re.escape(FN.WD.WORDS["map.legend.named"])   # the accent's legend line, drawn as a text off the page (no overlay)
            # data-tier (12-05) says a mark is coloured by value class: it moves with the colour (the accent member's own mark has none), so it is no text or place
            strip = lambda svg: re.sub(r'<rect [^>]*data-part="legend named"/>|<circle [^>]*>|<text [^>]*><tspan [^>]*>' + key + "</tspan></text>", "", colourless(svg)).replace(' data-tier="1"', "")
            if not given[layer]["accent_only"] or layer == "member_map":
                self.assertEqual(strip(new), strip(old), what)

    def test_the_laid_out_pages_hold_no_text_over_another(self):
        if not bake.chrome(): self.skipTest("no Chrome or Chromium to lay the page out in")
        for what, mk, picks, layer in self.CASES:
            req, names = mk(self)
            page_html = Findings._page(self, req, names, picks)[3]
            got = bake.bake({"html": page_html, "ready": "", "width": 1140})
            self.assertNotIn("error", got, (what, got.get("error")))

# ---------------------------------------------------------------- units once, a short head, a ratio's times word

CO2_LONG = "不含土地利用、土地利用变化和林业的人均二氧化碳排放量（吨二氧化碳当量／人）"   # test-only words in the reviewed table name's shape
LABELLED = ("change_dots", "rankbar", "pair_bars", "small_multiples", "member_map", "tile_map", "target_path", "gap_axis")


def unit_shape(kind):
    """(request, names, the unit a label would print, the head's expected name) of three shapes: a World Bank tonnes-per-head shape
    (CO2 per capita), a World Bank US dollars per head shape (GDP per head) and a Eurostat percent share (unchanged)."""
    if kind == "pct":
        req, names = eu27_plain(whole=True)
        # the value format under a name of its own: the facts child reads "x" as a ratio's format (no unit), so the page would print none
        req = {**req, "fmts": {**req["fmts"], "value": "val"}, "fmt_defs": {**req["fmt_defs"], "val": {**FMT_DEFS["x"], "suffix": "%"}}}
        return req, names, "%", req["words"]["measure"]
    if kind == "ktoe":   # a Eurostat energy amount in thousand tonnes of oil equivalent (a reviewed unit name, unit-short-zh.tsv's KTOE)
        req, names = eu27_plain(whole=True)
        req = {**req, "fmts": {**req["fmts"], "value": "val"}, "fmt_defs": {**req["fmt_defs"], "val": {**FMT_DEFS["x"], "suffix": " 千吨油当量"}},
               "words": {"measure": "最终能源消费", "unit": "千吨油当量"}}
        return req, names, "千吨油当量", req["words"]["measure"]
    if kind == "co2":
        req, unit, measure, head = linear_request(WB_T + "@2", "country", WB12, 2016, 2024, text=True), "吨二氧化碳当量/人", CO2_LONG, "碳排放"
        ends = WB12
    else:
        ends = {c: (a * 1000, b * 1000) for c, (a, b) in WB12.items()}
        req, unit, measure, head = linear_request("NY.GDP.PCAP.CD", "country", ends, 2016, 2024, text=True), "美元/人", "人均国内生产总值（现价美元）", "人均GDP"
    req["fmts"] = {**req["fmts"], "value": "val"}
    req["fmt_defs"] = {**FMT_DEFS, "val": {"scale": 1, "dec": 1, "suffix": " " + unit}}
    req["words"] = {"measure": measure, "unit": unit}
    return req, WB12_NAMES, unit, head


def label_refs(layer, data):
    """The ledger entries a leaf prints next to its marks (not its head, notes or ratios)."""
    out = []
    for r in (data.get("rows") or []) + (data.get("cells") or []):
        out += [r[k] for k in ("a_text", "b_text", "value_text", "last_text", "text") if isinstance(r.get(k), str)]
        if isinstance(r.get("share_text"), str) and not r.get("share_none"): out.append(r["share_text"])
    out += [v for v in (data.get("ends") or {}).values() if isinstance(v, str)]
    return out


class UnitsOnceShortHeadsTimesWord(unittest.TestCase):
    """A label next to a mark inside a chart prints the number alone and the chart's head states the unit once (a percent sign stays
    after each number); a chart's head names the measure by its family's short name (measure-families.json), the long name left to the
    source line; a ratio's big number prints the times word after it. On a tonnes-per-head, a US-dollars-per-head and a percent shape."""

    PICKS = (["movers", "rank", "ends", "members"], ["ends", "tiles", "overtake"], ["rank", "spread", "movers"])

    def drawn(self, kind):
        req, names, unit, head = unit_shape(kind)
        out = []
        for picks in self.PICKS:
            try: out.append(draw_all(self, req, names, picks))
            except FN.Refused: continue
        self.assertTrue(out, kind)
        return req, unit, head, out

    def test_a_label_inside_a_chart_prints_the_number_alone_and_the_head_the_unit_once(self):
        for kind in ("co2", "usd"):
            _, unit, _, out = self.drawn(kind)
            seen = set()
            for composed, _, drawn in out:
                for layer, data in composed["leaves"].items():
                    if layer not in LABELLED: continue
                    refs = label_refs(layer, data)
                    self.assertTrue(refs and all(r.endswith(".n") for r in refs), (kind, layer, refs))
                    self.assertEqual(data["unit"], [{"w": unit}], (kind, layer))
                    self.assertEqual(str(drawn[layer]).count(unit), 1, (kind, layer))   # the head's, once
                    seen.add(layer)
            self.assertGreaterEqual(len(seen), 4, (kind, seen))

    def test_a_percent_shape_keeps_its_sign_after_each_label(self):
        _, unit, _, out = self.drawn("pct")
        seen = 0
        for composed, _, drawn in out:
            for layer, data in composed["leaves"].items():
                if layer not in LABELLED: continue
                for r in label_refs(layer, data):
                    self.assertTrue(not r.endswith(".n") or r.startswith("fact:g_"), (layer, r))   # a gap of a percent was bare before (points)
                self.assertGreaterEqual(str(drawn[layer]).count("%"), 2, layer)
                seen += 1
        self.assertGreaterEqual(seen, 4)

    def test_a_chart_head_names_the_measure_by_its_short_name(self):
        for kind in ("co2", "usd", "pct"):
            req, _, head, out = self.drawn(kind)
            for composed, _, drawn in out:
                for layer, data in composed["leaves"].items():
                    if "title" not in data or layer in ("risk_notes", "winners_losers", "event_chain"): continue
                    self.assertEqual(data["title"], [{"w": head}], (kind, layer))
                    if kind != "pct": self.assertNotIn(req["words"]["measure"], str(drawn[layer]), (kind, layer))
        self.assertEqual(FN.short_measure("EN.GHG.CO2.PC.CE.AR5@2"), "碳排放")
        self.assertEqual(FN.short_measure("nama_10_pc"), "人均GDP")
        self.assertIsNone(FN.short_measure("no_such_table"))

    def test_a_ratio_s_big_number_prints_the_times_word(self):
        import column
        times = FN.WD.WORDS["story.times"]
        for kind in ("co2", "usd", "pct"):
            req, names, _, _ = unit_shape(kind)
            composed, facts, drawn = draw_all(self, req, names, ["ends", "rank", "movers"])
            claims = composed["leaves"]["thesis_claims"]["claims"]
            for c in claims:
                is_times = composed["facts"][re.sub(r"^fact:|\.n$", "", c["num"])].get("op") == "times"   # a number whose unit is words is its bare entry
                self.assertEqual(c.get("num_unit"), [{"w": times}] if is_times else None, (kind, c["num"]))
            self.assertEqual(claims[0]["num"], "fact:hi_lo", kind)
            self.assertRegex(str(drawn["thesis_claims"]), r'data-src="fact:hi_lo"[^>]*>[^<]*</tspan>' + re.escape(times), kind)
            self.assertTrue(composed["title"].endswith("{hi_lo}" + times), (kind, composed["title"]))
        ctx = type("C", (), {"spec": {"fmts": {"story_times": {"suffix": ""}, "x": {"suffix": " 美元/人"}, "pct_x": {"suffix": "%"}},
                                      "facts": {"r": {"op": "times", "a": "v", "b": "w", "fmt": "story_times"}, "v": {"fmt": "x"},
                                                "s": {"op": "times", "a": "v", "b": "w", "fmt": "pct_x"}}}})()
        self.assertEqual(column.times_word(ctx, "r"), times)
        self.assertEqual(column.times_word(ctx, "v"), "")
        self.assertEqual(column.times_word(ctx, "s"), "")   # a ratio whose format already puts a unit after it


def unit_page(test, kind, picks):
    """A unit shape's page drawn by the real child with the shape's own formats: (composed, facts, page html, unit)."""
    from unittest import mock
    req, names, unit, _ = unit_shape(kind)
    with mock.patch.dict(FMT_DEFS, req["fmt_defs"]):
        composed, facts, _, page_html = Findings._page(test, req, names, picks)
    return composed, facts, page_html, unit


def flat(x):
    return re.sub(r"<[^>]+>", "", x)


def heads_of(page_html):
    """The page's headline, dek and section titles and texts, each as html."""
    return [m for m in re.findall(r"<h1>(.*?)</h1>|<p class=\"?dek\"?>(.*?)</p>|<h2\b[^>]*>(.*?)</h2>", page_html, re.S) for m in m if m]


class UnitOnceInSentencesBigNumbersNotes(unittest.TestCase):
    """A run of numbers of one unit that is words in a sentence writes the unit after its last number only; a big number (the header's,
    a claim's) and a short note's bold number print alone, the unit once beside them (a note's under its number); a percent sign stays on each number.
    On a tonnes-per-head, a US-dollars-per-head and a percent shape, every number printed a ledger entry recomputed from the facts."""

    PICKS = ["movers", "rank", "ends", "members"]

    def numbers(self, html_, facts):
        """The fact entries printed in html_, each checked against the facts recomputed by this test (one decimal place; a words' width part
        of a group of whole numbers none)."""
        got = re.findall(r'data-src="fact:([a-z0-9_]+)\.([nw])">([^<]*)<', html_)
        for k, part, text in got:
            v = facts[k]["v"]
            self.assertEqual(text, (f"{v:,.1f}" if part == "n" else f"{v:,.0f}") if facts[k]["fmt"] == "val" else text, k)   # .w: whole from 100
        return [(k, text) for k, _, text in got]

    def test_the_run_finder_reads_units_and_sentences(self):
        import facts as FX
        spec = {"fmts": {"t": {"suffix": " 吨/人"}, "d": {"suffix": " 吨/人"}, "p": {"suffix": "%"}, "r": {"suffix": ""}, "u": {"suffix": " 美元/人"}}}
        F = {"a": {"fmt": "t"}, "b": {"fmt": "d"}, "c": {"fmt": "p"}, "e": {"fmt": "p"}, "x": {"fmt": "r"}, "m": {"fmt": "u"}}
        self.assertEqual(FX.unit_runs(spec, F, "从 {a} 降到 {b}，降得最多"), [True, False])
        self.assertEqual(FX.unit_runs(spec, F, "{a.t}，{name.USA} 达 {a}；{name.NGA}只有 {b}"), [True, False])
        self.assertEqual(FX.unit_runs(spec, F, "{a} 是 {x} 倍，{b}"), [False, False, False])     # a ratio between ends the run
        self.assertEqual(FX.unit_runs(spec, F, "{a}。{b}"), [False, False])                     # so does a sentence's end
        self.assertEqual(FX.unit_runs(spec, F, "{a} 和 {m}"), [False, False])                   # two units
        self.assertEqual(FX.unit_runs(spec, F, "从 {c} 到 {e}"), [False, False])                # a percent sign stays on each

    def test_in_prose_a_number_before_a_clause_end_keeps_its_unit(self):
        """In a paragraph (a section's text, so-what line, analysis) a clause's end ends a run: only numbers the words join directly share
        one unit; a headline stays terse. Filled with a ledger, the gap before the comma prints its unit (the 11-28 q1 page printed it bare)."""
        import facts as FX
        spec = {"fmts": {"t": {"suffix": " 个百分点"}, "d": {"suffix": " 个百分点"}}}
        F = {"a": {"fmt": "t"}, "b": {"fmt": "d"}}
        so2 = FN.WD.WORDS["story.column.so2.level_wider"].replace("{y:y0}", "").replace("{f:g0}", "{a}").replace("{f:d}", "{b}")
        self.assertEqual(FX.unit_runs(spec, F, so2, prose=True), [False, False])
        self.assertEqual(FX.unit_runs(spec, F, so2), [True, False])                                   # a headline: one unit over the run
        self.assertEqual(FX.unit_runs(spec, F, "从 {a} 降到 {b}，降得最多", prose=True), [True, False])   # a range the words join
        self.assertEqual(FX.unit_runs(spec, F, "{name.USA} 达 {a}；{name.NGA}只有 {b}", prose=True), [False, False])
        self.assertEqual(FX.unit_runs(spec, F, "{a}：{b}", prose=True), [False, False])
        saved = FX.LEDGER, FX.SEGS
        try:
            FX.SEGS, FX.LEDGER = None, {"fact:a": "47.2 个百分点", "fact:a.n": "47.2", "fact:b": "3.3 个百分点", "fact:b.n": "3.3"}
            got = FX.worded(spec, F, "sections.0.so", so2, prose=True)
            self.assertIn('<span data-src="fact:a.n">47.2</span> 个百分点</b>', got)
            self.assertIn('<span data-src="fact:b.n">3.3</span> 个百分点</b>', got)
            self.assertEqual(flat(got).count("个百分点"), 2, got)
            self.assertEqual(flat(FX.worded(spec, F, "sections.0.title", so2)).count("个百分点"), 1)
        finally:
            FX.LEDGER, FX.SEGS = saved

    def test_a_run_of_one_unit_writes_the_unit_after_its_last_number(self):
        for kind in ("co2", "usd", "pct"):
            composed, facts, page_html, unit = unit_page(self, kind, self.PICKS)
            runs = 0
            for h in heads_of(page_html):
                nums = [k for k, _ in self.numbers(h, facts) if facts[k]["fmt"] == "val"]
                if kind == "pct":
                    self.assertGreaterEqual(flat(h).count("%"), len(nums), h)
                    continue
                self.assertLessEqual(flat(h).count(unit), 1, (kind, flat(h)))
                if len(nums) > 1:
                    runs += 1
                    self.assertTrue(flat(h).rstrip("，。；").endswith(unit) or re.search(re.escape(unit) + r"[^0-9]*$", flat(h)), (kind, flat(h)))
            if kind != "pct": self.assertGreaterEqual(runs, 2, kind)

    def test_big_numbers_of_one_unit_print_alone_under_one_unit_line(self):
        """The header's numbers and the claims' numbers whose unit is words share one unit: each prints alone, the unit once on a line over
        the group, no number's label or lead in brackets; a percent page has no such line and keeps its signs."""
        paren = lambda u: FN.WD.WORDS["paren"].replace("{v}", u)
        line = lambda u: FN.WD.WORDS["unit.line"].replace("{v}", u)
        for kind in ("co2", "usd", "pct"):
            composed, facts, page_html, unit = unit_page(self, kind, self.PICKS)
            cells = re.findall(r'<div class="bv"[^>]*>(.*?)</div><div class="bl">(.*?)</div>', page_html, re.S)
            self.assertEqual(len(cells), 3, kind)
            heads = [flat(x) for x in re.findall(r'<div class="bnu"[^>]*>(.*?)</div>', page_html, re.S)]
            self.assertEqual(heads, [] if kind == "pct" else [line(unit)], kind)
            for v, lab in cells:
                self.numbers(v, facts)
                self.assertNotIn(paren(unit), flat(lab), kind)
                if kind == "pct": self.assertIn("%", flat(v))
                else: self.assertNotIn(unit, flat(v))
            th = composed["leaves"]["thesis_claims"]
            self.assertEqual(th.get("unit_line"), None if kind == "pct" else [{"w": line(unit)}], kind)
            for c in th["claims"]:
                f = composed["facts"][re.sub(r"^fact:|\.n$", "", c["num"])]
                worded = kind != "pct" and FN.cell_src(FN.Req({**unit_shape(kind)[0]}), "k", f["fmt"]).endswith(".n")
                self.assertEqual(c["num"].endswith(".n"), worded, (kind, c["num"]))
                self.assertNotIn({"w": paren(unit)}, c["head"], kind)
            if kind != "pct":
                self.assertEqual(flat(page_html).count(line(unit)), 2, kind)   # the header's line and the claims' line, once each

    def test_big_numbers_of_two_units_keep_each_unit_in_brackets(self):
        """A group whose numbers are in two units (test-only: a change in another unit than the level) keeps each number's unit in brackets
        on its label or lead and draws no unit line, on a tonnes-per-head and a US-dollars-per-head shape."""
        from unittest import mock
        paren = lambda u: FN.WD.WORDS["paren"].replace("{v}", u)
        for kind in ("co2", "usd"):
            req, names, unit, _ = unit_shape(kind)
            other = "千" + unit   # test-only words of a second unit
            req = {**req, "fmts": {**req["fmts"], "delta": "dlt"}, "fmt_defs": {**req["fmt_defs"], "dlt": {"scale": 1, "dec": 1, "suffix": " " + other}}}
            with mock.patch.dict(FMT_DEFS, req["fmt_defs"]):
                composed, facts, _, page_html = Findings._page(self, req, names, ["movers", "members", "rank"])
            self.assertNotIn('class="bnu"', page_html, kind)
            labs = [flat(x) for x in re.findall(r'<div class="bl">(.*?)</div>', page_html, re.S)]
            self.assertEqual(sorted(l[l.rindex("（"):] for l in labs), sorted([paren(unit)] * 2 + [paren(other)]), (kind, labs))
            th = composed["leaves"]["thesis_claims"]
            self.assertNotIn("unit_line", th, kind)
            tails = [c["head"][-1]["w"] for c in th["claims"] if c["num"].endswith(".n")]
            self.assertEqual(sorted(set(tails)), sorted({paren(unit), paren(other)}), (kind, tails))

    def test_a_note_s_bold_number_is_followed_by_its_unit_once_and_no_words_open_with_a_bracket(self):
        """11-26 (a page printed 1.6 then the unit in brackets opening the words): a note's number whose unit is words prints alone with
        its unit under it in the number cell, lighter, and the unit stands once in the note; the words never open with a bracket. On a
        World Bank tonnes-per-head, a US-dollars-per-head and a Eurostat thousand-tonnes-of-oil shape; a percent page keeps its signs."""
        paren = FN.WD.WORDS["paren"].replace("{v}", "")[0]
        for kind in ("co2", "usd", "ktoe", "pct"):
            composed, facts, page_html, unit = unit_page(self, kind, self.PICKS)
            notes = re.findall(r'<li class="note"><b class="n">(.*?)</b><span class="nt">(.*?)</span></li>', page_html, re.S)
            self.assertTrue(notes, kind)
            moved = 0
            for cell, words in notes:
                self.numbers(cell, facts)
                self.assertFalse(flat(words).lstrip().startswith(paren), (kind, flat(words)))
                num, rest = re.fullmatch(r'(<span data-src="[^"]+">[^<]*</span>)(.*)', cell, re.S).groups()
                if kind == "pct":
                    self.assertEqual(rest, "", kind)   # a percent sign stays on its number; no unit cell
                    continue
                self.assertNotIn(unit, flat(num), kind)
                self.assertIn(rest, ("", f'<span class="u">{unit.replace("/", "/<wbr>")}</span>'), kind)
                if rest:   # moved under the number: once in the note
                    moved += 1
                    self.assertEqual(flat(cell + words).count(unit), 1, (kind, flat(cell), flat(words)))
                else:      # a ledger entry in the words prints it (as before: each such entry keeps its unit)
                    self.assertIn(unit, flat(words), (kind, flat(words)))
            if kind != "pct": self.assertGreaterEqual(moved, 1, kind)

    def test_note_unit_puts_a_worded_unit_under_the_number_once(self):
        """note_unit and notes_html directly: a fact whose unit is words (tonnes CO2-equivalent per head, a Eurostat thousand tonnes of oil
        equivalent) prints its bare number with the unit after it in the number cell; words whose ledger entry already prints the unit, a
        percent, and a ratio with no unit are left as they were; no note's words open with a bracket."""
        import facts as FX
        for u in ("吨二氧化碳当量/人", "千吨油当量"):   # test-only values below
            spec = {"fmts": {"t": {"suffix": " " + u}, "p": {"suffix": "%"}, "r": {"suffix": ""}},
                    "facts": {"a": {"fmt": "t"}, "b": {"fmt": "t"}, "c": {"fmt": "pct"}, "r": {"fmt": "x"}},
                    "hero": {"leaves": {"rankbar": {"notes": []}}}}
            ledger = {"fact:a": f"1.6 {u}", "fact:a.n": "1.6", "fact:b": f"13.1 {u}", "fact:b.n": "13.1", "fact:c": "12%", "fact:r": "12.4"}
            words = [{"w": "涨得最多，是平均的 "}, {"src": "fact:r"}, {"w": " 倍"}]
            said = [{"w": "比最低的 "}, {"src": "fact:b"}, {"w": " 多"}]
            old, FX.LEDGER = FX.LEDGER, ledger
            try:
                self.assertEqual(story.note_unit(spec, "fact:a", words), ("fact:a.n", words, u))
                self.assertEqual(story.note_unit(spec, "fact:a", said), ("fact:a.n", said, ""))     # the words already print the unit
                self.assertEqual(story.note_unit(spec, "fact:c", words), ("fact:c", words, ""))     # a percent sign stays on its number
                self.assertEqual(story.note_unit(spec, "fact:r", said), ("fact:r", said, ""))       # a ratio has no unit
                spec["hero"]["leaves"]["rankbar"]["notes"] = [{"num": "fact:a", "text": words}, {"num": "fact:a", "text": said},
                                                              {"num": "fact:c", "text": words}]
                got = re.findall(r'<li class="note"><b class="n">(.*?)</b><span class="nt">(.*?)</span></li>',
                                 story.notes_html(spec, "rankbar", {"notes": 3, "lead": 24, "note_size": 14}), re.S)
            finally:
                FX.LEDGER = old
            self.assertEqual([c for c, _ in got], [f'<span data-src="fact:a.n">1.6</span><span class="u">{u.replace("/", "/<wbr>")}</span>',
                                                   '<span data-src="fact:a.n">1.6</span>', '<span data-src="fact:c">12%</span>'], u)
            self.assertEqual([flat(c + w).count(u) for c, w in got[:2]], [1, 1], u)
            self.assertFalse([w for _, w in got if flat(w).startswith(FN.WD.WORDS["paren"][0])], u)
            # the cell grows to the unit on one line (both units are under UNIT_EM of their size) and is one unit line taller
            w0, h0 = story.note_cell("1.6", "", 14)
            w1, h1 = story.note_cell("1.6", u, 14)
            us = story.unit_px(14)
            self.assertEqual(story.unit_lines(u, us), [u])
            self.assertEqual((w1, h1), (K.tw(u, us), h0 + 2 + us * 1.3), u)
        self.assertEqual(story.unit_px(12), 12)   # never under the page's 12 px floor
        # past the cap a unit breaks after its slash, not inside a word; a part alone past the cap breaks inside it (test-only units)
        us = story.unit_px(14)
        self.assertEqual(story.unit_lines("吨二氧化碳当量/每千居民", us), ["吨二氧化碳当量/", "每千居民"])
        self.assertEqual(story.unit_lines("千吨油当量按最终能源消费口径", us), ["千吨油当量按最终能源", "消费口径"])
        w, h = story.note_cell("1.6", "吨二氧化碳当量/每千居民", 14)
        self.assertEqual((w, h), (K.tw("吨二氧化碳当量/", us), story.note_cell("1.6", "", 14)[1] + 2 + 2 * us * 1.3))
        self.assertLessEqual(story.note_cell("1.6", "千吨油当量按最终能源消费口径", 14)[0], story.UNIT_EM * us)
        self.assertEqual(story.unit_html("吨/人"), '<span class="u">吨/<wbr>人</span>')

    def test_a_note_s_unit_reads_at_4_5_to_1_on_the_note_s_tint(self):
        """The unit under a note's number (12 px, small text) is held to the page's text_contrast gate (WCAG 4.5:1) on the note's
        ground: the title colour mixed into white at 6% (the rule) and at 10% (margin for a note on a tinted section)."""
        rule = re.search(r"\.story \.note \.n \.u\{[^}]*?color:var\((--[\w-]+)\)", story.CSS)
        self.assertTrue(rule, "the .u rule names its colour by a token")
        ground = re.search(r"\.story \.note\{[^}]*?background:color-mix\(in srgb,var\((--[\w-]+)\) (\d+)%,transparent\)", story.CSS)
        self.assertTrue(ground, "the note's ground is a mix of a token into the page")
        with open(os.path.join(HERE, "..", "runtime", "leaves_py", "tokens.css"), encoding="utf-8") as f: css = f.read()
        tok = dict(re.findall(r"(--[\w-]+):(#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b)", css))
        rgb = lambda h: [int(c * 2, 16) for c in h[1:]] if len(h) == 4 else [int(h[i:i + 2], 16) for i in (1, 3, 5)]
        lum = lambda c: sum(w * ((v / 255) / 12.92 if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4)
                            for w, v in zip((0.2126, 0.7152, 0.0722), c))
        unit, ink, page = rgb(tok[rule.group(1)]), rgb(tok[ground.group(1)]), rgb(tok["--bg"])
        self.assertEqual(int(ground.group(2)), 6)
        for pct in (6, 10):
            bg = [p + (i - p) * pct / 100 for p, i in zip(page, ink)]
            hi, lo = sorted((lum(unit), lum(bg)), reverse=True)
            self.assertGreaterEqual((hi + 0.05) / (lo + 0.05), 4.5, (rule.group(1), pct))
        self.assertGreater(lum(unit), lum(rgb(tok["--t-title"])), "the unit stays lighter than the number")


class MembersChangeReadsItsWay(unittest.TestCase):
    """The members angle prints the best and the worst member's change as its size (the larger value less the smaller): the header's big
    numbers and the claim say which way it went (rose, fell), never the neutral word for a fall, and the number is the recomputed size.
    On a World Bank tonnes-per-head shape and a Eurostat percent shape: the best rose and the worst fell, both fell, both rose."""

    CASES = {   # test-only ends (first, last) of six members
        "split": {"A": (5.0, 9.0), "B": (3.0, 4.0), "C": (8.0, 8.5), "D": (6.0, 6.2), "E": (4.0, 3.5), "F": (16.0, 14.0)},
        "fell": {"A": (9.0, 8.8), "B": (7.0, 6.5), "C": (12.0, 10.0), "D": (6.0, 5.0), "E": (4.0, 3.7), "F": (16.0, 12.0)},
        "rose": {"A": (5.0, 9.0), "B": (3.0, 3.5), "C": (8.0, 9.0), "D": (6.0, 6.3), "E": (4.0, 4.4), "F": (10.0, 10.1)},
    }
    SHAPES = (("wb", WB_T + "@2", "country", {}), ("eu", "nrg_ind_ren", "geo", {"nrg_bal": "REN"}))

    def request(self, shape, ends):
        _, table, by, fixed = shape
        req = linear_request(table, by, ends, 2016, 2024, fixed=fixed, text=shape[0] == "wb")
        if shape[0] == "eu": req = {**req, "fmt_defs": {**FMT_DEFS, "x": {**FMT_DEFS["x"], "suffix": "%"}}, "words": {"measure": "可再生能源占比", "unit": "%"}}
        return req, {c: c for c in ends}

    def test_the_big_numbers_and_the_claim_say_which_way_each_member_moved(self):
        word = {1: ("story.big.rose_of", "story.sm.claim_rose"), -1: ("story.big.fell_of", "story.sm.claim_fell")}
        for shape in self.SHAPES:
            for case, ends in self.CASES.items():
                req, names = self.request(shape, ends)
                composed = FN.compose({**req, "picks": ["members", "rank"]})
                _, facts = ledger(req, composed, names)
                ch = {c: b - a for c, (a, b) in ends.items()}
                hi, lo = max(ch, key=lambda c: (ch[c], c)), min(ch, key=lambda c: (ch[c], c))
                big = {i["fact"]: i["label"] for i in composed["leaves"]["bignums"]["bignums"]}
                for key, c in (("dhi", hi), ("dlo", lo)):
                    sign = 1 if ch[c] > 0 else -1
                    self.assertEqual(big[key], {"word": word[sign][0], "name": c}, (shape[0], case, key))
                    self.assertAlmostEqual(facts[key]["v"], abs(ch[c]), 6, (shape[0], case, key))   # the size, recomputed from the rows
                    self.assertGreater(facts[key]["v"], 0)
                if case == "split": self.assertEqual((ch[hi] > 0, ch[lo] < 0), (True, True))
                claim = composed["leaves"]["thesis_claims"]["claims"][0]
                self.assertEqual(claim["num"].split(".")[0], "fact:dhi")
                want = FN.segs(FN.T(word[1 if ch[hi] > 0 else -1][1], hi=hi))
                self.assertEqual(claim["head"], want, (shape[0], case))
                self.assertNotIn("story.big.change_of", json.dumps(composed["leaves"]["bignums"]))

    def test_a_change_of_exactly_zero_keeps_the_neutral_word(self):
        self.assertEqual(FN.by_direction(0, "r", "f", "n"), "n")
        self.assertEqual(FN.by_direction(0.0, "r", "f", "n"), "n")
        self.assertEqual(FN.by_direction(1e-9, "r", "f", "n"), "r")
        self.assertEqual(FN.by_direction(-2, "r", "f", "n"), "f")
        # a best or worst member that did not move: the angle stands down (it has no change to say), on both shapes
        for shape in self.SHAPES:
            req, _ = self.request(shape, {**self.CASES["fell"], "C": (12.0, 12.0)})
            dropped = {d["angle"]: d["why"] for d in FN.candidates(req)[2]}
            self.assertIn("did not move", dropped.get("members", ""), shape[0])


class OpeningPictureIsTheTopClassInTheEtchingsLook(unittest.TestCase):
    """illus_top_class: the members at or above the upper axis cut are the lit units of the opening tally (look = etch); the cut is one of
    the axis ticks of class_cuts, never a typed constant, so a range of 14-25 lights by its own cut."""
    class Q:
        defs = {"v": {"scale": 1.0, "dec": 1}}
        fmts = {"value": "v"}

    def at(self, lo, hi, n=27):
        step = (hi - lo) / (n - 1)
        return {f"c{i:02d}": round(lo + i * step, 1) for i in range(n)}

    def test_a_wide_range_lights_its_top_class_by_the_axis_ticks(self):
        at = {f"c{i:02d}": v for i, v in enumerate([65.4, 53.0, 48.2, 46.3, 44.2, 42.3, 38.5, 36.7, 28.5, 26.9, 26.0, 25.6, 25.4, 23.9, 23.9, 22.7, 22.7, 21.5, 20.5, 20.2, 19.6, 19.1, 18.8, 18.7, 17.2, 16.3, 14.9])}
        f = {"top": {"op": "x"}}
        cc = FN.class_cuts(self.Q, f, at, "top", "pic_axis")
        self.assertEqual(cc["values"], [20.0, 40.0]); self.assertEqual(cc["sizes"], [7, 14, 6]); self.assertTrue(f["pic_axis"]["axis"])
        sub = FN.illus_top_class(self.Q, at, cc)
        self.assertEqual((sub["look"], sub["rule"], sub["declared"]), ("etch", {"op": "ge", "ref": 40.0}, {"count": 6, "total": 27}))

    def test_another_range_gets_its_own_cut_and_none_of_the_first_ones(self):
        at = self.at(14.2, 25.1)
        cc = FN.class_cuts(self.Q, {"top": {}}, at, "top", "pic_axis")
        self.assertNotEqual(cc["values"], [20.0, 40.0]); self.assertEqual(cc["values"], [15.0, 20.0])
        sub = FN.illus_top_class(self.Q, at, cc)
        self.assertNotEqual(sub["rule"]["ref"], 40.0); self.assertEqual(sub["declared"]["count"], len([v for v in at.values() if v >= 20.0]))

    def test_no_cuts_no_tally_and_too_many_lit_is_none(self):
        self.assertIsNone(FN.illus_top_class(self.Q, self.at(1, 2), None))
        at = self.at(1.0, 30.0, 30); cc = {"values": [3.0, 5.0]}   # 26 of 30 at or above the cut: more than the nearest ridge holds
        self.assertIsNone(FN.illus_top_class(self.Q, at, cc))


# ---------------------------------------------------------------- the single-column story (story.py layout "column")

Q1_2025 = [65.4, 53.0, 48.2, 46.3, 44.2, 42.3, 38.5, 36.7, 28.5, 26.9, 26.0, 25.6, 25.4, 23.9, 23.9, 22.7, 22.7, 21.5, 20.5, 20.2, 19.6, 19.1, 18.8, 18.7, 17.2, 16.3, 14.9]


class without_level_opener:
    """(12-04) The page drawn as it was before the level openers (findings.opening_pick over a q1/q3-shaped page: the tier map, the ladder): for a test whose
    subject is the set-piece map or the etching's caption, which those pages no longer open on."""
    def __enter__(self): self.keep = FN.SCENE.get("opening_level_too"); FN.SCENE["opening_level_too"] = []
    def __exit__(self, *a): FN.SCENE["opening_level_too"] = self.keep


class without_openers(without_level_opener):
    """(12-04) The page drawn with no opening node at all (neither the change openers, slope_open and dumbbell_open, nor the level ones): the lead
    chart or the set-piece map as before, for the old-path coverage of a test whose page now opens on one."""
    def __enter__(self): super().__enter__(); self.thesis = FN.SCENE.get("opening_thesis"); FN.SCENE["opening_thesis"] = {}
    def __exit__(self, *a): FN.SCENE["opening_thesis"] = self.thesis; super().__exit__(*a)


def column_q1(codes=None, years=(2016, 2025)):
    """The q1 shape: twenty-seven members at two periods, no whole, no target, the members' points; the 2016 values are a fixed fraction (test-only)."""
    req, names = eu27_request()
    codes = codes or list(EU27)
    t, fixed = "nrg_ind_ren", {"nrg_bal": "REN"}
    rows = []
    for i, c in enumerate(codes):
        v = Q1_2025[i % len(Q1_2025)] * (1 - 0.01 * (i % 5))
        rows += [row(t, fixed, "geo", c, y, v * (0.7 + 0.3 * k / max(len(years) - 1, 1))) for k, y in enumerate(years)]
    req = {**req, "rows": rows, "main": {"table": t, "by": "geo", "filter": fixed, "members": codes}}
    req.pop("target")
    return req, names


def column_q4():
    """The q4 shape: twelve world economies, six years, tonnes per head, no points (no map)."""
    req, names = wb12_request()
    req["rows"] = [r for r in req["rows"] if int(r["time"]) in range(2017, 2023)]
    req.pop("points")
    return req, WB12_NAMES


@all_sections
class SingleColumnStory(unittest.TestCase):
    """The data's shape (8 members at least, 2 to PACE_MIN - 1 shared periods, no target, level, rank and movers standing) picks the single
    column: level, map (when the members have points), rank, movers, each a headline, a lead and one picture; any other shape keeps the arcs."""
    ALL = ("level", "map", "rank", "movers")

    @classmethod
    def setUpClass(cls): FN.COLUMN_MEMBERS = COLUMN_MEMBERS_ON

    @classmethod
    def tearDownClass(cls): FN.COLUMN_MEMBERS = 10 ** 6

    def compose(self, req, picks=("rank", "movers", "level")):
        return FN.compose({**req, "picks": list(picks)}, scene=False)

    def test_the_shape_picks_the_column_and_the_models_picks_do_not(self):
        # q1: the map is the rank's set-piece (SetPieceColumn), no map section of its own
        # q4's six shared years: the members' small multiples stand after the movers (P2, 12-01); q1's two periods: none
        # R14: the section that holds the page's lead finding stands first (q1 the ends, the rank; q4 the opposite movers, the members), the level last
        for mk, order in ((column_q1, ["rank", "movers", "level"]), (column_q4, ["members", "rank", "movers", "level"])):
            req, names = mk()
            ids = {c["id"] for c in FN.candidates(req)[1]}
            picks = [p for p in ("rank", "movers", "level", "map") if p in ids]
            for told in (picks, picks[::-1], picks[:2]):
                composed = self.compose(req, told)
                self.assertEqual([x["id"] for x in composed["sections"]], order, (mk.__name__, told))
                self.assertEqual(composed["arc"]["id"], "column")
                self.assertEqual(composed["style"]["story_layout"], {"layout": "column"})

    def test_other_shapes_keep_the_arcs(self):
        small, _ = column_q1(list(EU27)[:7])                                   # seven members, two periods
        eu, _ = eu27_request()                                                 # twenty years, a whole and a target
        few, _ = eu_request()                                                  # nine members, twenty years, a target
        for what, req in (("7 members", small), ("eu27", eu), ("eu9", few)):
            ids = {c["id"] for c in FN.candidates(req)[1]}
            composed = self.compose(req, [p for p in ("rank", "movers", "level", "members") if p in ids][:3] if len([p for p in ("rank", "movers", "level", "members") if p in ids]) >= 2 else ["rank", "movers"])
            self.assertNotEqual(composed["arc"]["id"], "column", what)
            self.assertNotIn("story_layout", composed.get("style", {}), what)
            self.assertIn("thesis_claims", [x["layer"] for x in composed["sections"]], what)
        # a request with a target stays on the arcs even with q1's periods
        req, _ = column_q1()
        eu_req, _ = eu27_request()
        req = {**req, "target": eu_req["target"], "rows": req["rows"] + [r for r in eu_req["rows"] if r["table"] == "targets"]}
        self.assertNotEqual(self.compose(req, ["rank", "movers", "level"])["arc"]["id"], "column")

    def test_many_periods_are_the_column_too_and_tell_the_first_and_the_last(self):
        for what, req in (("8 periods", column_q1(years=tuple(range(2016, 2024)))[0]), ("10 periods", column_q1(years=tuple(range(2016, 2026)))[0]),
                          ("wb12", wb12_request()[0])):
            composed = self.compose(req)
            self.assertEqual(composed["arc"]["id"], "column", what)
            years = sorted({r["time"] for r in req["rows"]})
            self.assertEqual((composed["facts"]["lv0"]["time"], composed["facts"]["lv1"]["time"]), (years[0], years[-1]), what)      # the ends, not the years between

    def test_no_big_numbers_thesis_groups_ends_or_notes_are_placed(self):
        for mk in (column_q1, column_q4):
            req, names = mk()
            composed = self.compose(req)
            layers = [x["layer"] for x in composed["sections"]]
            rank = "member_map" if mk is column_q1 else "rankbar"   # q1: the rank's section draws the map, the set-piece (SetPieceColumn)
            self.assertEqual(layers, [{"level": "pair_bars", "map": "member_map", "rank": rank, "movers": "change_dots", "members": "small_multiples"}[i] for i in [x["id"] for x in composed["sections"]]])
            self.assertEqual(set(composed["leaves"]), set(layers))                                    # no bignums, thesis, notes, extra part
            for s_ in composed["sections"]: self.assertTrue(s_.get("title") and s_.get("text"), s_)    # each: a headline and a lead
            for leaf, d in composed["leaves"].items(): self.assertNotIn("notes", d, leaf)
            self.assertEqual(composed["leaves"]["pair_bars"]["rows"][0]["code"], "level")             # the mean's pair, not the ends pair
            if rank == "rankbar":
                self.assertEqual(composed["style"]["rankbar"]["show_share"], "off")
                self.assertEqual(composed["style"]["rankbar"]["fold_over"], 0)                        # every member a bar
            else: self.assertNotIn("rankbar", composed["style"])
            # a dumbbell row a member where the charts before drew none of them; else the ends of the change order (ChartsDoNotRepeatMembers)
            n = len({r["dims"][req["main"]["by"]] for r in req["rows"]})
            self.assertEqual(len(composed["leaves"]["change_dots"]["rows"]) - (1 if composed["leaves"]["change_dots"].get("omit", [{}])[0].get("name") else 0), 2 * FN.zoom_ends(n) or n)

    def test_classed_charts_name_their_classes_in_one_row_or_at_their_cut_lines(self):
        """The column's classed charts read at a glance with at most one key row each: the map has exactly one legend row, tight above the
        map, whose three cells each hold a class's swatch, its range (the cuts' tick entries with the class words) and its member count (a
        ledger entry); the call-outs say no range or count again. The rank bar names its three tones at the cut lines, each after a swatch of
        its tone (cut_labels classes: "under a" left of the first line, "a to under b" right of it, "b and above" right of the second, all on
        one line), or, where the three have no room there, in one legend row (q4 1129: a middle tone whose name had no room went unnamed)."""
        under, span, up, dot, members = (FN.WD.WORDS[k] for k in ("map.class.under", "map.class.span", "map.class.up", "map.class.dot", "map.class.members"))
        for mk, picks in ((column_q1, ["rank", "movers", "level", "map"]), (column_q4, ["rank", "movers", "level"])):
            req, names = mk()
            composed, facts, bodies, page_html = Findings._page(self, req, names, picks)
            rows, _ = ledger(req, composed, names)
            text = {r["src"]: r["text"] for r in rows if "text" in r}
            if "tier_map_open" in bodies: self.assertEqual(FN.setpiece_readings(composed), (None, None))   # (12-04) q1: the opener is the tier map, no set-piece
            elif "rankbar" not in bodies: self.assertEqual(FN.setpiece_readings(composed), ("rank", "member_map"))   # the rank draws the map
            rk = bodies.get("rankbar")
            if rk is not None: self.assertEqual(composed["style"]["rankbar"].get("cut_labels"), "classes", mk.__name__)
            if rk is not None:
                a, b = (text[x] for x in composed["leaves"]["rankbar"]["classes"]["cuts"])
                cut = [re.sub(r"<[^>]+>", "", m) for m in re.findall(r"<text [^>]*>(.*?)</text>", rk) if re.search(r'data-src="fact:[a-z0-9_]+\.tick', m)]
                self.assertEqual(cut, [f"{under}{a}", f"{a}{span}{b}", f"{b}{up}"], mk.__name__)   # all three, never the middle left out
                self.assertEqual(re.findall(r'data-part="legend" data-class="(\w+)" data-role="legend"/><text', rk), ["lo", "mid", "hi"], mk.__name__)   # each after its swatch
                self.assertEqual(len(set(re.findall(r'<text x="[\d.]+" y="([\d.]+)"[^>]*>(?:(?!</text>).)*?data-src="fact:[a-z0-9_]+\.tick', rk))), 1, mk.__name__)
            if "map" not in picks: continue
            if "tier_map_open" in bodies:
                # (12-04) q1 opens on the tier map: each tier's swatch, its count (a ledger entry, big) and its range (the cuts' entries with the class
                # words) in the right column, every range said once, the notes saying no range of their own
                tm = bodies["tier_map_open"]
                cl = composed["leaves"]["tier_map_open"]
                texts = [re.sub(r"<[^>]+>", "", t) for t in re.findall(r"<text[^>]*>(.*?)</text>", tm)]
                ma, mb = (text[x] for x in cl["cuts"])
                for rng, key in ((f"{mb}{up}", "hi"), (f"{ma}{span}{mb}", "mid"), (f"{under}{ma}", "lo")):
                    self.assertIn(f"{members}{dot}{rng}", texts, (mk.__name__, rng))
                    self.assertIn(text[cl["counts"][key]], texts, (mk.__name__, key))
                    self.assertEqual(sum(t.count(rng) for t in texts), 1, (mk.__name__, rng))
                self.assertEqual(len(re.findall(r'<rect [^>]*data-part="legend" data-class', tm)), 3, mk.__name__)
                continue
            mp = bodies["member_map"]
            sw = re.findall(r'<rect x="[\d.]+" y="([\d.]+)" width="[\d.]+" height="([\d.]+)"[^>]*data-part="legend(?: named)?"', mp)
            self.assertEqual(len({y for y, _ in sw}), 1, mk.__name__)                         # one row
            cl = composed["leaves"]["member_map"]["classes"]
            texts = [re.sub(r"<[^>]+>", "", t) for t in re.findall(r"<text[^>]*>(.*?)</text>", mp)]
            ma, mb = (text[x] for x in cl["cuts"])
            for rng, key in ((f"{mb}{up}", "hi"), (f"{ma}{span}{mb}", "mid"), (f"{under}{ma}", "lo")):
                self.assertIn(f"{rng}{dot}{text[cl['counts'][key]]}{members}", texts, (mk.__name__, rng))   # each cell: its range, then its count
                self.assertEqual(sum(t.count(rng) for t in texts), 1, (mk.__name__, rng))   # said once
            top = min(float(m) for m in re.findall(r'<clipPath id="mm-clip"><rect x="[\d.]+" y="([\d.]+)"', mp))
            self.assertLess(0, top - (float(sw[0][0]) + float(sw[0][1])), mk.__name__)
            self.assertLess(top - (float(sw[0][0]) + float(sw[0][1])), 16, mk.__name__)     # tight above the map

    def test_no_grey_step_is_left_unnamed_and_neighbouring_steps_stand_apart(self):
        """q1/q4 1129 (image review: rank bars with "unlabelled bin ticks and grey shade steps", a map whose "three greys are very close"):
        on the column's classed charts (q1's map, q4's rank bars, and the q4 shape with a long unit, the q1 shape as a percent), every grey
        tone a mark is filled with has a legend swatch of that tone followed by its name with a range (a digit), all of one chart in one row;
        and the greys the marks use stand wbkit.GREY_STEP_L CIELAB L* apart or more (on the page's tokens)."""
        tok = {"--t-title": "#292928", "--accent": "#c93f2b", "--bg": "#f8f6f3"}
        def lum(c):
            def rgb(c):
                m = re.fullmatch(r"var\(--cls-(\d), .+\)", c)
                if m: return rgb(PAL.tokens("porcelain")["cls"][int(m[1]) - 1])   # a rank page's colour set (palette): the class's colour
                if c.startswith("var("): return rgb(tok[c[4:-1]])
                if c.startswith("#"): return [int(c[i:i + 2], 16) for i in (1, 3, 5)]
                m = re.fullmatch(r"color-mix\(in srgb, (.+?) (\d+)%, (.+)\)", c)
                a, p, b = rgb(m[1]), int(m[2]) / 100, rgb(m[3])
                return [round(p * x + (1 - p) * y) for x, y in zip(a, b)]
            lin = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
            r, g, b = (lin(v / 255) for v in rgb(c))
            y = 0.2126 * r + 0.7152 * g + 0.0722 * b
            return 116 * (y ** (1 / 3) if y > 0.008856 else 7.787 * y + 16 / 116) - 16
        seen = set()
        for mk, picks in ((column_q1, ["rank", "movers", "level", "map"]), (column_q4, ["rank", "movers", "level"]),
                          (column_q4_long_unit, ["rank", "movers", "level"]), (column_q1_pct, ["rank", "movers", "level", "map"])):
            req, names = mk()
            composed, facts, bodies, page_html = Findings._page(self, req, names, picks)
            for layer in ("rankbar", "member_map", "tier_map_open"):
                svg = bodies.get(layer)
                if not svg: continue
                greys = {f for f in re.findall(r'<(?:rect|path) [^>]*?fill="((?:var\(--cls-\d, )?color-mix[^"]+)"[^>]*?data-class="\w+"', svg) if 'data-part="legend' not in f}
                greys = {f for f in greys if f in K.STORY_CLASS_FILLS}
                self.assertGreaterEqual(len(greys), 2, (mk.__name__, layer))
                keys = re.findall(r'<rect x="[\d.]+" y="([\d.]+)"[^>]*fill="([^"]+)" data-part="legend" data-class="\w+" data-role="legend"/>(<text.*?</text>)', svg)
                named = {f for _, f, t in keys if re.search(r"\d", re.sub(r"<[^>]+>", "", t))}
                self.assertEqual(greys - named, set(), (mk.__name__, layer))                       # every grey tone named after its swatch
                if layer == "tier_map_open": self.assertEqual(len({round(float(y)) for y, _, _ in keys}), 3, (mk.__name__, layer))   # (12-04) the opener's tiers stand in a column, a row each
                else: self.assertEqual(len({round(float(y)) for y, _, _ in keys}), 1, (mk.__name__, layer))   # one row
                ls = sorted((lum(f) for f in greys), reverse=True)
                for a, b in zip(ls, ls[1:]): self.assertGreaterEqual(a - b, K.GREY_STEP_L, (mk.__name__, layer, ls))
                seen.add(layer)
        self.assertEqual(seen, {"rankbar", "tier_map_open"})   # (12-04) q1's classed chart is the tier map; the member map is drawn on a page that opens otherwise (SetPieceColumn)

    def test_the_words_column_is_425_the_two_bar_charts_520_and_960_for_the_map_and_the_dots(self):
        # q1: the rank's section is the set-piece map, as wide as the page (SetPieceColumn); q4: the bars in the column
        for mk, ids, rank in ((column_q1, ("rank", "movers", "level"), story.COLUMN_OPEN), (column_q4, ("members", "rank", "movers", "level"), story.COLUMN_WORDS)):   # (R14, 12-03) page order
            req, names = mk()
            composed, _, _, page_html = Findings._page(self, req, names, ["rank", "movers", "level"] + (["map"] if mk is column_q1 else []))
            want = {"level": story.COLUMN_WORDS, "map": story.COLUMN_WORDS, "rank": rank, "movers": story.COLUMN_WORDS, "members": story.COLUMN_OPEN}   # (12-05 grid) every chart but the lead is the words' column wide   # the lead chart (q1: the set-piece map, q4: the members' small multiples, the first section) the content box wide
            tops = []
            for i in ids:
                # (12-04) the opening chart (q1's map) stands its picture first and its words under it (top:<y>)
                sec = re.search(r'<section class="sec" data-id="%s" data-layout="col"(?: data-[a-z]+="[a-z_: ]*")* style="left:0px;top:([\d.]+)px;width:1140px;height:([\d.]+)px">(?:(?!</section>).)*?<div class="col" style="left:%gpx;(?:top:[\d.]+px;)?width:%dpx">' % (i, (1140 - story.COLUMN_WORDS) / 2, story.COLUMN_WORDS), page_html, re.S)
                self.assertTrue(sec, (mk.__name__, i))                                              # the words: a 425 column (11-30; was 520), centred in the 1140
                fig = re.search(r'<div class="fig pub-visual" data-module-id="%s" data-layer="\w+" style="left:([\d.]+)px;top:([\d.]+)px"><svg class="\w+ pub-chart" viewBox="[^"]*" width="([\d.]+)"' % i, page_html)
                self.assertTrue(fig, (mk.__name__, i))
                self.assertEqual(float(fig[3]), want[i], (mk.__name__, i))                          # the picture: 520 or 960 wide
                self.assertEqual(float(fig[1]), (1140 - want[i]) / 2, (mk.__name__, i))             # and centred
                tops.append((float(sec[1]), float(sec[2])))
                if 'data-opening="chart"' in sec[0]: self.assertGreater(sec[0].index("<div class=\"col\""), sec[0].index("<div class=\"fig")); self.assertGreaterEqual(float(fig[2]), 0)      # the opening chart: the picture first
                else: self.assertGreater(float(fig[2]), 0)
            for (t0, h0), (t1, _) in zip(tops, tops[1:]): self.assertGreaterEqual(t1, t0 + h0, mk.__name__)   # one under the other
            self.assertNotIn("data-layout=\"side\"", page_html); self.assertNotIn("class=kick", page_html)
            self.assertEqual(re.findall(r'<h2 data-section="(\w+)"', page_html), list(ids))
            for gone in ("data-layer=\"thesis_claims\"", "data-layer=\"risk_notes\"", "data-id=\"legend\"", "class=\"bns\""): self.assertNotIn(gone, re.sub(r'<div class="numblk".*?</div></div></div>', "", page_html, flags=re.S))   # (R15) the big-number block between two charts is no header number row

    def test_the_dumbbell_reads_as_the_sample_example_row_extreme_notes_and_one_accent(self):
        for mk in (column_q1, column_q4):
            req, names = mk()
            composed = self.compose(req)
            self.assertEqual(composed["style"]["change_dots"], {"legend_example": "on", "end_notes": "on", "ring_when_close": 12, "highlight_one": "auto", "size": 14, "row": 30, "dot_r": 6, "row_guides": "on"}, mk.__name__)
            data = composed["leaves"]["change_dots"]
            self.assertTrue(0 < len(data["end_notes"]) <= 2 and all("d_text" in r for r in data["rows"] if r["code"] == data["end_notes"][0]["code"]))

    def test_every_drawn_text_stands_inside_the_panel_as_the_first_layer_measures_it(self):
        """The first layer measures each <text> of a reply as one line (x, size, its whole text): a wrapped sentence in one <text> that is wider than its
        column in one run reads as outside the panel, so the dumbbell's notes are a <text> a line (q4: the long unit twice in one sentence stopped the page)."""
        import wbkit
        for mk in (column_q1, column_q4):
            req, names = mk()
            Findings._page(self, req, names, ["rank", "movers", "level"] + (["map"] if mk is column_q1 else []))
            panel_w = self.size["w"]
            for layer, rep in self.replies.items():
                for t in rep.get("texts", []):
                    w = wbkit.tw(t["text"], t["size"])
                    x0, x1 = (t["x"] - w, t["x"]) if t["anchor"] == "end" else (t["x"] - w / 2, t["x"] + w / 2) if t["anchor"] == "middle" else (t["x"], t["x"] + w)
                    self.assertTrue(0 <= x0 and x1 <= panel_w, (mk.__name__, layer, t["text"][:30], round(x0), round(x1)))

    def test_the_root_names_the_layout_the_page_was_laid_out_in(self):
        """page-used reads data-layout off the story root: column for the single column, arc for any other (an attribute that is missing counts as unknown)."""
        req, names = column_q1()
        _, _, _, page_html = Findings._page(self, req, names, ["rank", "movers", "level", "map"])
        self.assertEqual(re.findall(r'<div class="story[^"]*" data-layout="(\w+)"', page_html), ["column"])
        eu, eu_names = eu27_request()      # a target: the arcs
        _, _, _, arc_html = Findings._page(self, eu, eu_names, ["rank", "movers", "level"])
        self.assertEqual(re.findall(r'<div class="story[^"]*" data-layout="(\w+)"', arc_html), ["arc"])

    def test_the_opening_caption_counts_the_members_and_names_the_one_it_marks(self):
        """The column page's opening (11-28: red means the headline's subject alone): q1's headline names the highest member first, so its
        tally lights that one unit (rule top, k 1) and the caption says each unit is a member, their count (a ledger fact, cp_all) and which
        one is marked, by its name row, no colour and no typed number; a headline whose first member is neither end lights none (ink) and the
        caption only counts."""
        req, names = column_q1()
        composed = self.compose(req)
        pic = composed["sections"][0]["picture"]
        sub, cap = pic["subject"], pic["caption"]
        self.assertEqual(sub["look"], "etch")
        lead = re.findall(r"\{name\.([A-Za-z0-9_]+)\}", thesis(composed))[0]
        self.assertEqual((sub["rule"], sub["declared"]["count"], sub["lit_tone"]), ({"op": "top", "k": 1}, 1, "tint"))
        self.assertEqual(max(sub["members"], key=lambda m: m["value"])["code"], lead)
        self.assertEqual([g["src"] for g in cap if "src" in g], ["fact:cp_all", "fact:cp_k"])   # (11-29) and the marked one against the whole
        self.assertIn({"name": lead}, [{"name": g["name"]} for g in cap if "name" in g])
        self.assertFalse(any(re.search(r"[0-9]|红", g.get("w", "")) for g in cap), cap)
        self.assertNotIn("cp_lit", composed["facts"])
        rows, facts = ledger(req, composed, names)
        self.assertEqual((facts["cp_all"]["v"], sub["declared"]["total"]), (27, 27))
        # the headline's first member in the middle: no unit lit, the caption counts only
        q = type("Q", (), {"illus": {"level": {"members": [{"code": c, "value": v} for c, v in (("A", 1.0), ("B", 2.0), ("C", 3.0))], "look": "etch"}}})()
        pic, more = FN.column_opening(q, {}, {"rank": {"title": FN.T("story.column.rank_title", hi="B", lo="A", gap="g")}}, "2024")
        self.assertEqual((pic["subject"]["lit_tone"], more), ("ink", {}))
        self.assertEqual(pic["caption"], FN.ST("story.opening.tally_all", all="cp_all"))

    def test_a_scene_opening_has_no_counting_caption_and_leaves_the_page_around_it_unchanged(self):
        """(12-03) The same page with the lead scene (compose's default, scene True) in place of the etching: the title, lead, end, the sections'
        ids, layers, titles and texts, the leaves and the style are the etching page's; the opening's subject is a scene that lights one code the
        headline names, with no tally field (members, rule, declared, lit_tone) and no band; an event scene has no caption, an identity-row
        scene keeps the caption's facts and words with no digit or colour word; and no fact the etching's caption declared (cp_lit) is added."""
        for mk in (column_q1, column_q4):
            req, names = mk()
            picks = ["rank", "movers", "level", "map"] if mk is column_q1 else ["rank", "movers", "level"]
            etch = self.compose(req, picks)
            scene = FN.compose({**req, "picks": picks})
            for k in ("title", "dek", "end", "arc"): self.assertEqual(scene[k], etch[k], (mk.__name__, k))
            # (12-04) q1 opens on the tier map (findings.opening_pick): its lead section's layer is the node, whose leaf stands in the lead layer's place
            # (and the lead layer's style goes with it); everything else is the etching page's
            lead_layer, opener = etch["sections"][0]["layer"], scene["sections"][0]["layer"]
            swap = lambda d: {(opener if k == lead_layer else k): v for k, v in d.items()}
            if opener != lead_layer:
                self.assertEqual((mk.__name__, opener), ("column_q1", "tier_map_open"))
                self.assertEqual({k: v for k, v in scene["leaves"].items() if k != opener}, {k: v for k, v in etch["leaves"].items() if k != lead_layer}, mk.__name__)
                self.assertEqual({k: v for k, v in scene["style"].items() if k != opener}, {k: v for k, v in etch["style"].items() if k != lead_layer}, mk.__name__)
            else:
                for k in ("leaves", "style"): self.assertEqual(scene[k], etch[k], (mk.__name__, k))
            self.assertEqual([(x["id"], x["layer"], x.get("title"), x.get("text")) for x in scene["sections"]],
                             [(x["id"], opener if x["layer"] == lead_layer and x is etch["sections"][0] else x["layer"], x.get("title"), x.get("text")) for x in etch["sections"]], mk.__name__)
            e_pic, s_pic = etch["sections"][0]["picture"], scene["sections"][0]["picture"]
            sub = s_pic["subject"]
            self.assertEqual((e_pic["subject"]["look"], sub["look"]), ("etch", "scene"), mk.__name__)
            self.assertTrue(set(sub) & {"members", "rule", "declared", "lit_tone"} == set(), (mk.__name__, sorted(sub)))
            self.assertNotIn("band_after", sub)
            self.assertIn("band_after", e_pic["subject"])
            lead = list(dict.fromkeys(re.findall(r"\{name\.([A-Za-z0-9_]+)\}", thesis(scene))))
            self.assertEqual(len(sub["lit"]), 1, mk.__name__)
            self.assertIn(sub["lit"][0], lead, mk.__name__)
            self.assertNotIn("caption", s_pic, mk.__name__)      # an event scene draws no unit, the lead chart (12-04) no picture: no caption that counts
            self.assertNotIn("cp_lit", scene["facts"])
            own = {k for k in set(scene["facts"]) - set(etch["facts"])}      # a scene declares no fact of its own; (12-04) the opener node's are its own (oo_*), only where the page has one
            self.assertEqual({k for k in own if not (opener != lead_layer and k.startswith("oo_"))}, set(), mk.__name__)

    def test_the_caption_sets_the_marked_member_against_the_members_mean_said_once_on_the_page(self):
        """(11-29, a judge read the caption as saying what, not why) the caption sets the marked highest against all the members' simple mean
        at the tally's year, a times fact of the rank's value fact over the level's mean (q1: 27 members on a percent-like scale; q4: 12
        economies in tonnes a head); the rank's line then takes its other comparison (the mean over the lowest), so no line of the page
        sets the same two numbers against each other twice. Where the rank's line has no other comparison (the lowest prints as 0.1: no
        steady multiple over it), the caption keeps its old words and declares no fact of its own."""
        for mk in (column_q1, column_q4):
            with self.subTest(shape=mk.__name__):
                req, names = mk()
                composed = self.compose(req)
                cap = composed["sections"][0]["picture"]["caption"]
                f = composed["facts"]
                lead = re.findall(r"\{name\.([A-Za-z0-9_]+)\}", thesis(composed))[0]
                q = FN.Req(req); y1 = FN.common_ends(q)[1]
                at = {c: s_[y1][0] for c, s_ in q.panel.items()}
                if lead not in (max(at, key=at.get), min(at, key=at.get)):
                    # (12-01) the page headline's subject is no end of the tally (its finding is another, findings.page_findings): the
                    # tally marks no unit, its caption says each unit is a member and their count, and it declares no multiple
                    self.assertEqual(cap, FN.ST("story.opening.tally_all", all="cp_all"), mk.__name__)
                    self.assertNotIn("cp_k", f, mk.__name__)
                    continue
                self.assertEqual(ungrouped(f["cp_k"]), {"op": "times", "a": f"r_{lead.lower()}", "b": "lv1", "fmt": "times"})
                _, facts = ledger(req, composed, names)
                q = FN.Req(req); y1 = FN.common_ends(q)[1]
                at = {c: s_[y1][0] for c, s_ in q.panel.items()}
                self.assertAlmostEqual(facts["cp_k"]["v"], at[lead] / (sum(at.values()) / len(at)), places=6)   # as layer 1 works it out
                self.assertGreater(round(facts["cp_k"]["v"], 1), 1)
                self.assertIn("简单平均", "".join(g.get("w", "") for g in cap))
                sec = {s_["id"]: s_ for s_ in composed["sections"]}
                if FN.setpiece_readings(composed)[0] == "rank":   # q1: the rank's section is the set-piece map, its line the map's (SetPieceColumn)
                    self.assertNotIn("so_rk_k", f); self.assertNotIn("{cp_k", sec["rank"]["so"])
                    continue
                lo = re.findall(r"\{name\.(\w+)\}", sec["rank"]["title"])[1]
                self.assertEqual((f["so_rk_k"]["a"], f["so_rk_k"]["b"]), ("lv1", "r_" + lo.lower()))
                self.assertEqual(len(FN.times_said(f, keys=["cp_k", "so_rk_k"])), 2)   # two comparisons, not one said twice
        # the lowest prints as 0.1: the rank's line can only set the highest against the mean, so the caption keeps the old words
        for mk in (column_q1, column_q4):
            with self.subTest(shape=mk.__name__, lowest=0.05):
                req, names = mk()
                yl = max(r["time"] for r in req["rows"])
                last = min((r for r in req["rows"] if r["time"] == yl), key=lambda r: r["value"])
                req["rows"] = [dict(r, value=0.05) if r is last else r for r in req["rows"]]
                composed = self.compose(req)
                cap = composed["sections"][0]["picture"]["caption"]
                lead = re.findall(r"\{name\.([A-Za-z0-9_]+)\}", thesis(composed))[0]
                q = FN.Req(req); y1 = FN.common_ends(q)[1]
                at = {c: s_[y1][0] for c, s_ in q.panel.items()}
                if lead not in (max(at, key=at.get), min(at, key=at.get)):   # (12-01) the headline's subject is no end of the tally: no unit marked
                    self.assertEqual(cap, FN.ST("story.opening.tally_all", all="cp_all"), mk.__name__)
                    self.assertNotIn("cp_k", composed["facts"])
                    continue
                self.assertEqual(cap, FN.ST("story.opening.tally_one", all="cp_all", c=lead))
                self.assertNotIn("cp_k", composed["facts"])
                if FN.setpiece_readings(composed)[0] == "rank": self.assertNotIn("so_rk_k", composed["facts"])   # q1: the map's line
                else: self.assertEqual(composed["facts"]["so_rk_k"]["a"], f"r_{lead.lower()}")
                ledger(req, composed, names)

    def test_the_caption_sets_the_mean_over_a_marked_lowest(self):
        """The marked member the lowest (a headline that names the lowest first): the members' simple mean as a multiple of it, where the rank's
        line keeps its own (the highest over the mean); no rank finding at the tally's year, or a ratio that does not stand: the old words."""
        panel = {c: {"2024": (v, None)} for c, v in (("A", 2.0), ("B", 6.0), ("C", 7.0), ("D", 9.0), ("E", 20.0))}
        q = type("Q", (), {"illus": {"level": {"members": [{"code": c, "value": s_["2024"][0]} for c, s_ in panel.items()], "look": "etch"}},
                           "panel": panel, "fmts": {"times": "times", "value": "x"}, "change": "x", "defs": {"x": {"dec": 1}, "times": {"dec": 1}}})()
        rank = {"title": FN.T("story.column.rank_title", hi="A", lo="E", gap="g"), "about": ["E", "A"], "shows": [{"when": "2024"}]}
        have = {"r_a": {}, "lv1": {}}
        pic, more = FN.column_opening(q, have, {"rank": rank}, "2024")
        self.assertEqual(pic["subject"]["rule"], {"op": "bottom", "k": 1})
        self.assertEqual(more, {"cp_k": {"op": "times", "a": "lv1", "b": "r_a", "fmt": "times"}})   # 8.8 / 2.0
        self.assertEqual(pic["caption"], FN.ST("story.opening.tally_one_xlo", all="cp_all", c="A", k="cp_k"))
        pic, more = FN.column_opening(q, have, {"rank": {**rank, "shows": [{"when": "2023"}]}}, "2024")
        self.assertEqual((more, pic["caption"]), ({}, FN.ST("story.opening.tally_one", all="cp_all", c="A")))
        panel["A"]["2024"] = (0.04, None)   # prints 0.0: no steady multiple over it
        pic, more = FN.column_opening(q, have, {"rank": rank}, "2024")
        self.assertEqual((more, pic["caption"]), ({}, FN.ST("story.opening.tally_one", all="cp_all", c="A")))
        # the cap: the mean 99.0 times the lowest keeps the multiple; 124.6 times (over FN.TIMES_CAP) gives the old words
        for top, keep in ((472.0, True), (600.0, False)):
            panel["A"]["2024"], panel["E"]["2024"] = (1.0, None), (top, None)
            q.illus = {"level": {"members": [{"code": c, "value": s_["2024"][0]} for c, s_ in panel.items()], "look": "etch"}}
            pic, more = FN.column_opening(q, have, {"rank": rank}, "2024")
            m = sum(s_["2024"][0] for s_ in panel.values()) / len(panel)
            self.assertEqual(round(m, 1) <= FN.TIMES_CAP, keep, m)
            self.assertEqual(bool(more), keep)
            self.assertEqual(pic["caption"], FN.ST("story.opening.tally_one_xlo", all="cp_all", c="A", k="cp_k") if keep else
                             FN.ST("story.opening.tally_one", all="cp_all", c="A"))

    def test_the_caption_is_printed_under_a_drawn_tally_and_the_page_still_passes_its_checks(self):
        import subprocess
        req, names = column_q1()
        composed = self.compose(req, ["rank", "movers", "level", "map"])      # the etching (scene False), its layers drawn from the same page (12-04: the lead chart lays its section out otherwise)
        with without_level_opener():   # (12-04) the etching page this test judges (its layers drawn from the same page), not the tier map the page now opens on
            _, _, bodies, _ = Findings._page(self, req, names, ["rank", "movers", "level", "map"], edit=lambda c: c["sections"][0].update(picture=composed["sections"][0]["picture"]))
        rows, _ = ledger(req, composed, names)
        spec = {"title": composed["title"], "kicker": "可再生能源占比", "dek": composed["dek"], "end": composed["end"], "source": "s", "refs": [], "facts": composed["facts"],
                "sections": composed["sections"], "tables": {t: {"id": t} for t in sorted({r["table"] for r in req["rows"]})},
                "fmts": {**FMT_DEFS, "n": {"scale": 1, "dec": 0, "suffix": ""}, "time": {}}, "hero": {"data": {}, "leaves": composed["leaves"], "style": dict(composed["style"])}}
        line = lambda **kv: json.dumps({"node": "page_story", "panel": {"w": 1140, "h": 0, "frame": None}, "rows": rows,
                                        "knobs": {"spec": spec, "labels": names, "shapes": SHAPES, "members": req["main"]["members"]}, **kv}, ensure_ascii=False)
        layers = [x["layer"] for x in composed["sections"]]
        hero = '<g transform="scale(1)"><path d="M0 0L10 10" fill="#c93f2b"/></g>'
        for drawn, cap in (("energy.tally", True), ("energy.line", False)):
            ask = {"phase": "page", "layers": {**bodies, "illus_hero": hero}, "sizes": {"illus_hero": [1140, 443]}, "drawn_as": {"illus_hero": drawn}}
            out = subprocess.run([sys.executable, "-I", "-B", run.__file__], input="\n".join([line(phase="size")] + [line(layer=n) for n in layers] + [json.dumps(ask, ensure_ascii=False)]) + "\n",
                                 capture_output=True, text=True, timeout=120, check=True).stdout.splitlines()
            last = json.loads(out[-1])
            self.assertFalse(last.get("refused"), last)
            self.assertEqual(panel_faults(layers, [json.loads(x) for x in out[:-1]]), [], "layer 1's panel checks")
            html_ = last["html"]
            self.assertEqual(len(re.findall(r'<p class="opening-cap"', html_)), 1 if cap else 0, drawn)
            # the opening picture stands inside the header, under the headline and before the lead
            self.assertLess(html_.index("<h1>"), html_.index('class="opening"'))
            self.assertLess(html_.index('class="opening"'), html_.index('<p class="dek">'))
            self.assertIn('data-layout="column"', html_[html_.index('class="opening"'):html_.index('class="opening"') + 60])

    def test_the_laid_out_column_pages_pass_the_bake_checks(self):
        if not bake.chrome(): self.skipTest("no Chrome or Chromium to lay the page out in")
        for mk, picks in ((column_q1, ["rank", "movers", "level", "map"]), (column_q4, ["rank", "movers", "level"])):
            req, names = mk()
            page_html = Findings._page(self, req, names, picks)[3]
            got = bake.bake({"html": page_html, "ready": "", "width": 1140})
            self.assertNotIn("error", got, (mk.__name__, got.get("error")))
            self.assertGreaterEqual(got["type"]["min_contrast_body"], 4.5, mk.__name__)
            self.assertEqual(type_faults(got["type"]), [], mk.__name__)

    def test_a_long_unit_after_a_title_number_is_small_and_grey_and_the_text_is_the_ledgers(self):
        """In the headline, the lead and a section title, a number's unit of words (a slash in it, or past story.SHORT_UNIT characters) stands
        in <span class="u"> inside the number's <b class="n">, the space before it included (no break there), styled at 60% of a title's size
        (never under 14 px, the page's text floor since 11-30) in the lead's grey; a percent sign or percentage points stay as they are. Only the look changes: each number
        run's text is still its fact's ledger text, and the page passes the bake checks (4.5:1 for every text)."""
        for u in ("", "%", " %", " 个百分点", "倍", " 亿欧元"): self.assertFalse(story.small_unit(u), u)
        for u in (" 吨二氧化碳当量/人", "吨／人", " 千克油当量", "美元/桶"): self.assertTrue(story.small_unit(u), u)
        one = lambda u: f'<h2>高 <b class="n"><span data-src="fact:a.n">0.6</span>{u}</b>，<b class="n"><span data-src="fact:b.n">3</span></b></h2>'
        for u in ("%", " 个百分点"): self.assertEqual(story.title_units(one(u)), one(u))
        self.assertEqual(story.title_units(one(" 吨二氧化碳当量/人")),
                         '<h2>高 <b class="n"><span data-src="fact:a.n">0.6</span><span class="u"> 吨二氧化碳当量/人</span></b>，<b class="n"><span data-src="fact:b.n">3</span></b></h2>')
        self.assertRegex(story.CSS, r"\.hh h1 b\.n \.u,\.story h2 b\.n \.u\{font-size:max\(14px,\.6em\);font-weight:400;color:var\(--t-dek\);vertical-align:baseline;white-space:nowrap\}")
        req, names = column_q4()
        for fmt, suffix, small in (("t_hab", " 吨二氧化碳当量/人", True), ("pct", "%", False)):
            FMT_DEFS[fmt] = {"scale": 1, "dec": 1, "suffix": suffix}
            def edit(composed):
                for f in composed["facts"].values():
                    if f.get("fmt") == "x": f["fmt"] = fmt
            try:
                composed, facts, _, page_html = Findings._page(self, req, names, ["rank", "movers", "level"], edit=edit)
                rows, _ = ledger(req, composed, names)
            finally: FMT_DEFS.pop(fmt)
            text = {r["src"]: r["text"] for r in rows if "text" in r}
            heads = re.findall(r'<h1>.*?</h1>|<p class="dek">.*?</p>|<h2 data-section=.*?</h2>', page_html)
            self.assertEqual(len(heads), 2 + len(composed["sections"]), fmt)   # the headline, the lead and each section's title
            runs = [m for h_ in heads for m in re.finditer(r'<b class="n"(?: data-tone="ink")?><span data-src="fact:([a-z0-9_]+)\.n">([^<]*)</span>(.*?)</b>', h_)]   # an ink number (story.ink_numbers) too
            with_unit = [m for m in runs if m[3]]
            self.assertGreaterEqual(len(with_unit), 4, fmt)    # the headline's, the lead's and three titles' last numbers carry the unit
            for m in with_unit:
                self.assertEqual(m[2] + re.sub(r"<[^>]+>", "", m[3]), text[f"fact:{m[1]}"], (fmt, m[0]))   # the text is the fact's own
                self.assertEqual(m[3].startswith('<span class="u">'), small, (fmt, m[0]))
            if small: self.assertEqual({m[3] for m in with_unit}, {f'<span class="u">{suffix}</span>'})
            if bake.chrome():
                got = bake.bake({"html": page_html, "ready": "", "width": 1140})
                self.assertNotIn("error", got, (fmt, got.get("error")))
                self.assertGreaterEqual(got["type"]["min_contrast_body"], 4.5, fmt)

    def test_a_column_page_refuses_a_layer_the_column_does_not_hold(self):
        req, names = column_q1()
        def bad(composed):
            composed["sections"].append({"id": "grid", "layer": "glyph_row", "kicker": "k", "title": composed["sections"][0]["title"], "text": "t"})
            composed["leaves"]["glyph_row"] = {}
        got = Findings._page(self, req, names, ["rank", "movers", "level"], edit=bad, refused=True)
        self.assertTrue(any("column layout holds" in str(g) for g in got), got)


# The members' points of the two real column pages (rounded to 0.01 degree): q1, the EU's renewable share over its 27 members (Eurostat geo);
# q4, tonnes of CO2 per head over eight large economies (World Bank country). COLUMN_MAP_DENSITY was measured on these.
REAL_Q1_POINTS = {"AT": [14.13, 47.52], "BE": [4.8, 50.79], "BG": [25.16, 42.51], "CY": [33.08, 34.91], "CZ": [15.38, 49.88], "DE": [9.68, 50.96],
                  "DK": [9.02, 55.97], "EE": [25.87, 58.72], "EL": [21.73, 39.49], "ES": [-3.46, 40.09], "FI": [27.28, 63.25], "FR": [2.55, 46.7],
                  "HR": [16.37, 45.81], "HU": [19.45, 47.09], "IE": [-7.8, 53.08], "IT": [11.08, 44.73], "LT": [24.09, 55.1], "LU": [6.08, 49.73],
                  "LV": [25.46, 57.07], "MT": [14.43, 35.89], "NL": [5.61, 52.42], "PL": [19.49, 51.99], "PT": [-8.27, 39.61], "RO": [24.97, 45.73],
                  "SE": [19.02, 65.86], "SI": [14.92, 46.06], "SK": [19.05, 48.73]}
REAL_Q4_POINTS = {"BGD": [89.68, 24.21], "BRA": [-49.56, -12.1], "CHN": [106.34, 32.5], "IDN": [101.89, -0.95], "IND": [79.36, 22.69],
                  "NGA": [7.5, 9.44], "PAK": [68.55, 29.33], "USA": [-97.48, 39.54]}


def column_on_points(points, by):
    """A column-shaped request (two periods, no whole, no target) over the members of `points`, its place dimension `by`."""
    t = "tbl"
    rows = [row(t, {}, by, c, y, 5.0 + 3.0 * i + (0.4 * i if y == 2024 else 0.0) - (2.5 if i % 3 == 0 and y == 2024 else 0.0))
            for i, c in enumerate(sorted(points)) for y in (2016, 2024)]
    return {"rows": rows, "main": {"table": t, "by": by, "members": sorted(points)}, "fmts": FMTS, "fmt_defs": FMT_DEFS,
            "words": {"measure": "某量", "unit": "单位"}, "points": points}


@all_sections
class ColumnSmallMultiples(unittest.TestCase):
    """(12-01, P2) Where the members share SM_YEARS periods or more in a row, the single column draws their small multiples after the
    movers: the dots keep the two ends, the small multiples every shared period (q1, q4 and q5 fetched ten years and drew two). Fewer
    periods: the column as before. A measure whose words hold a digit (a table's reviewed name, "65 and over") is named by the word table's
    reviewed short name where it has one, its words never printed; with none the request is refused as before."""

    @classmethod
    def setUpClass(cls): FN.COLUMN_MEMBERS = COLUMN_MEMBERS_ON

    @classmethod
    def tearDownClass(cls): FN.COLUMN_MEMBERS = 10 ** 6

    def test_the_full_series_stand_after_the_movers_on_two_shapes(self):
        for what, (req, _), years in (("wb12, 6 years", column_q4(), 6), ("eu27, 10 years", column_q1(years=tuple(range(2016, 2026))), 10)):
            composed = FN.compose({**req, "picks": ["rank", "movers", "level"]})
            self.assertEqual(composed["arc"]["id"], "column", what)
            ids = [x["id"] for x in composed["sections"]]
            # (R14, 12-03) the lead finding's section first, the level last: the dots and the small multiples both stand on the page, once each
            self.assertEqual((sorted(ids), ids[-1]), (["level", "members", "movers", "rank"], "level"), what)
            sm, dots = composed["leaves"]["small_multiples"], composed["leaves"]["change_dots"]
            self.assertTrue(all(len(c["points"]) == years for c in sm["cells"]), what)                   # every shared period
            self.assertEqual(len({r["code"] for r in dots["rows"]} & {c["code"] for c in sm["cells"]}) > 0, True, what)
            sec = next(x for x in composed["sections"] if x["id"] == "members")
            self.assertTrue(sec.get("title") and sec.get("text"), what)                                  # a headline and a lead of its own
            for k in ("sm_" + c["code"].lower() for c in sm["cells"]): self.assertIn(k, composed["facts"], what)   # each last value a fact
        # two periods: no small multiples
        composed = FN.compose({**column_q1()[0], "picks": ["rank", "movers", "level"]})
        self.assertNotIn("members", [x["id"] for x in composed["sections"]])

    def test_a_measure_whose_words_hold_a_digit_is_named_by_its_reviewed_short_name(self):
        req, _ = column_q4()
        t = "SP.POP.65UP.TO.ZS@2"   # the word table's short name: the elderly population (measure.short, SP.POP.65UP.)
        old = req["main"]["table"]
        as_table = lambda t: {**req, "rows": [dict(r, table=t, src=r["src"].replace(old, t)) for r in req["rows"]], "main": {**req["main"], "table": t},
                              "words": {"measure": "65岁及以上人口占比", "unit": "%"}}
        aged = as_table(t)
        composed = FN.compose({**aged, "picks": ["rank", "movers", "level"]})
        self.assertEqual(composed["arc"]["id"], "column")
        said = json.dumps([composed["sections"], {k: v.get("title") for k, v in composed["leaves"].items() if isinstance(v, dict)}], ensure_ascii=False)
        self.assertNotIn("65岁", said)
        self.assertIn("老年人口", said)
        # a table with no reviewed short name (a test-only id) keeps the refusal
        self.assertIsNone(FN.short_measure("XTEST.NOFAMILY"))
        with self.assertRaisesRegex(FN.Refused, "the measure words hold a digit"):
            FN.compose({**as_table("XTEST.NOFAMILY"), "picks": ["rank", "movers", "level"]})


@all_sections
class ColumnNounAndMap(unittest.TestCase):
    """The column's words call the members by the table's own word (story.noun.<by>: the EU's members on a geo table, economies on a World
    Bank country table), and its map section stands only where the members fill their frame (COLUMN_MAP_DENSITY, measured on the real pages)."""

    @classmethod
    def setUpClass(cls): FN.COLUMN_MEMBERS = COLUMN_MEMBERS_ON

    @classmethod
    def tearDownClass(cls):
        FN.COLUMN_MEMBERS = 10 ** 6
        FN.set_noun("geo")

    def words_of(self, composed):
        return [composed["dek"]] + [s_[k] for s_ in composed["sections"] for k in ("title", "text") if s_.get(k)]

    def test_the_density_line_lies_between_the_two_real_pages(self):
        got = {}
        for what, pts, by in (("q1", REAL_Q1_POINTS, "geo"), ("q4", REAL_Q4_POINTS, "country")):
            q = FN.Req(column_on_points(pts, by))
            got[what] = FN.map_density(q)
        self.assertAlmostEqual(got["q1"], 1.773, places=2)          # 27 members on a 15.2 million km2 Europe frame
        self.assertAlmostEqual(got["q4"], 0.043, places=3)          # 8 economies on a 184.4 million km2 world frame
        self.assertGreater(got["q1"], FN.COLUMN_MAP_DENSITY); self.assertLess(got["q4"], FN.COLUMN_MAP_DENSITY)
        self.assertAlmostEqual(FN.map_frame(list(REAL_Q4_POINTS.values()))[4] / 1e6, 184.4, places=1)

    def test_a_sparse_frame_drops_the_map_and_the_rank_keeps_its_own_words(self):
        # q1's dense frame: the map is the rank's own picture, the set-piece (SetPieceColumn), no map section of its own
        for what, pts, by, want in (("q1", REAL_Q1_POINTS, "geo", ["rank", "movers", "level"]),
                                    ("q4", REAL_Q4_POINTS, "country", ["rank", "movers", "level"])):   # (R14, 12-03) the lead's section first, the level last
            req = column_on_points(pts, by)
            ids = {c["id"] for c in FN.candidates(req)[1]}
            self.assertIn("map", ids, what)                          # the arcs may still pick a map: only the column drops it
            composed = FN.compose({**req, "picks": ["rank", "movers", "level"]})
            self.assertEqual([x["id"] for x in composed["sections"]], want, what)
            # (12-04) the page opens on an opening node in the rank's section (q1: the slope, q4: the dumbbell; two periods), in the map set-piece's
            # place: no member_map leaf at all, and still no word of a map in the rank's reading line
            openers = ("slope_open", "dumbbell_open", "tier_map_open", "ladder_open")
            self.assertNotIn("member_map", composed["leaves"], what)
            self.assertEqual(next(x for x in composed["sections"] if x["id"] == "rank")["layer"] in openers, True, what)
            rank = next(x for x in composed["sections"] if x["id"] == "rank").get("text", "")   # (12-04) a two-period opener takes no line of the replaced chart
            self.assertNotIn("地图", rank, (what, rank))   # no word of a map the page does not draw
            with without_openers():   # the old path: q1's set-piece map is the rank's own picture
                old = FN.compose({**req, "picks": ["rank", "movers", "level"]})
            self.assertEqual([x["id"] for x in old["sections"]], want, what)
            self.assertEqual("member_map" in old["leaves"], what == "q1", what)
            self.assertFalse(set(openers) & set(old["leaves"]), what)
            self.assertNotIn("地图", next(x for x in old["sections"] if x["id"] == "rank")["text"], what)   # (q1: the map is the rank's own picture)
        wb, _ = wb12_request()                                       # twelve world economies: as sparse
        composed = FN.compose({**wb, "picks": ["rank", "movers", "level"]})
        self.assertNotIn("map", [x["id"] for x in composed["sections"]])

    def test_the_members_word_is_the_tables(self):
        q1, _ = column_q1()
        before = FN.compose({**q1, "picks": ["rank", "movers", "level", "map"]})
        words = "".join(self.words_of(before))
        self.assertIn("成员国的简单平均", words)   # (12-04) the lead's scope replaces its two means and its spread line
        self.assertIn("最高", before["title"])   # (12-05) a two-ends finding keeps its conclusion as the h1 (no question); the table's scope words stand in the lead
        self.assertNotIn("经济体", words)
        q4, _ = column_q4()
        after = FN.compose({**q4, "picks": ["rank", "movers", "level"]})
        words = "".join(self.words_of(after))
        self.assertNotIn("成员", words, words)
        self.assertIn("各经济体的值", words)   # (12-04) q4's lead is its first section's "so what" line (no noun); the rank's word stays
        # the risk line under the level's picture too
        self.assertNotIn("成员", json.dumps(after["leaves"], ensure_ascii=False))
        # a dimension the table does not list takes the default word (today's)
        other = column_on_points(REAL_Q1_POINTS, "region")
        self.assertIn("各成员", FN.compose({**other, "picks": ["rank", "movers", "level"]})["title"])

    def test_every_wording_with_the_slot_is_one_the_node_writes_and_none_keeps_a_fixed_member(self):
        slotted = [k for k, v in FN.WD.WORDS.items() if isinstance(v, str) and "{m:" in v]
        self.assertGreater(len(slotted), 40)
        # a word a leaf looks up by key itself (big numbers' labels, legends, the map's classes) never takes the slot: the leaf would print it
        leafs = [k for k in slotted if k.startswith(("story.big.", "dot.", "map.", "grid.", "story.legend."))]
        self.assertEqual(leafs, [])
        for k in slotted: self.assertTrue(set(re.findall(r"\{m:(\w+)\}", FN.WD.WORDS[k])) <= {"one", "state", "scope"}, k)
        FN.set_noun("country")
        try:
            for k in slotted:
                text = "".join(v for kind, v in FN.T(k) if kind == "w")
                self.assertNotIn("成员", text, k); self.assertNotIn("{m:", text, k)
        finally:
            FN.set_noun("geo")
        for k, v in FN.WD.WORDS.items():   # a node-written wording that still names members in fixed words
            if isinstance(v, str) and "成员" in v and not k.startswith(("story.noun.", "story.scope.")):
                self.assertTrue(k.startswith(("story.big.", "dot.", "map.", "grid.", "story.legend.")) or k == "story.ask.below", k)

@all_sections
class ColumnBand(unittest.TestCase):
    """The single column has a place for a picture between two sections, as the sample's band between the map and the rank: the composed
    page asks the opening's child for one (the lead picture's subject.band_after: the section before the rank), and the page places each
    band it is given (illus_band_<i>, with its size and its anchor {"after": n}) after section n at the page's width, the sections below
    moved down by the band and the sections' gap. Another layout refuses a band as before; a blank band, an anchor of no section of the
    page or an anchor of no picture given is refused; two bands of the same bytes are two layers, each placed once."""
    BAND = '<g transform="scale(1)"><path d="M0,0L1140,0L1140,300Z" fill="#a0a09f"/></g>'
    HERO = '<g transform="scale(1)"><path d="M0 0L10 10" fill="#c93f2b"/></g>'

    @classmethod
    def setUpClass(cls): FN.COLUMN_MEMBERS = COLUMN_MEMBERS_ON

    @classmethod
    def tearDownClass(cls): FN.COLUMN_MEMBERS = 10 ** 6

    def page(self, mk, picks, bands, anchors, sizes=None, edit=None, drawn=None):
        """The page child's answer to the page line of `mk`'s composed page with the opening picture and `bands` ({name: svg}) given
        (`drawn`: the scene names layer 1 passes on, in place of the turbine's)."""
        import subprocess
        req, names = mk()
        composed = FN.compose({**req, "picks": list(picks)}, scene=False)
        if edit: edit(composed)
        rows, _ = ledger(req, composed, names)
        spec = {"title": composed["title"], "kicker": "可再生能源占比", "dek": composed["dek"], "end": composed["end"], "source": "s", "refs": [], "facts": composed["facts"],
                "sections": composed["sections"], "tables": {t: {"id": t} for t in sorted({r["table"] for r in req["rows"]})},
                "fmts": {**FMT_DEFS, "n": {"scale": 1, "dec": 0, "suffix": ""}, "time": {}}, "hero": {"data": {}, "leaves": composed["leaves"], "style": dict(composed.get("style") or {})}}
        members = req["main"].get("members") or sorted({r["dims"][req["main"]["by"]] for r in req["rows"] if r["table"] == req["main"]["table"]})
        line = lambda **kv: json.dumps({"node": "page_story", "panel": {"w": 1140, "h": 0, "frame": None}, "rows": rows,
                                        "knobs": {"spec": spec, "labels": names, "shapes": SHAPES, "members": members}, **kv}, ensure_ascii=False)
        layers = [x["layer"] for x in composed["sections"]]
        go = lambda ls: [json.loads(x) for x in subprocess.run([sys.executable, "-I", "-B", run.__file__], input="\n".join(ls) + "\n",
                                                               capture_output=True, text=True, timeout=120, check=True).stdout.splitlines()]
        lines = [line(phase="size")] + [line(layer=n) for n in layers]
        got = go(lines)
        self.assertFalse([g for g in got if "refused" in g or "error" in g], got)
        self.assertEqual(panel_faults(layers, got), [], "layer 1's panel checks")
        bodies = {n: g.get("svg") or g.get("html") for n, g in zip(layers, got[1:])}
        sizes = sizes or {n: [1140, 300] for n in bands}
        ask = {"phase": "page", "layers": {**bodies, "illus_hero": self.HERO, **bands}, "sizes": {"illus_hero": [1140, 443], **sizes},
               "drawn_as": drawn or {"illus_hero": "energy.turbine.tally", **{n: "energy.turbine.band" for n in bands}}}
        if anchors: ask["anchors"] = anchors
        return composed, go(lines + [json.dumps(ask, ensure_ascii=False)])[-1]

    @staticmethod
    def tops(page_html):
        return {m[1]: float(m[2]) for m in re.finditer(r'<section class="sec" data-id="(\w+)"[^>]*?top:([\d.]+)px', page_html)}

    def test_the_composed_column_asks_for_a_band_before_the_rank(self):
        # q1: after the rank's section, which draws the map (the set-piece, SetPieceColumn), as the sample's band follows its map; q4: before the rank
        # (R14, 12-03: the lead finding's section first, the level last: q1's rank is the first section, q4's members come before the rank)
        for mk, picks, order, after in ((column_q1, ["rank", "movers", "level", "map"], ["rank", "movers", "level"], 0), (column_q4, ["rank", "movers", "level"], ["members", "rank", "movers", "level"], 0)):
            req, _ = mk()
            c = FN.compose({**req, "picks": picks}, scene=False)
            self.assertEqual([s_["id"] for s_ in c["sections"]], order, mk.__name__)
            sub = c["sections"][0]["picture"]["subject"]
            self.assertEqual((sub["look"], sub["band_after"]), ("etch", after), mk.__name__)
            self.assertNotIn("band_after", json.dumps([s_.get("picture") for s_ in c["sections"][1:]]))    # the lead picture's only
        eu, _ = eu27_request()      # a target: the arcs ask for no band
        arcs = FN.compose({**eu, "picks": ["rank", "movers", "level"]})
        self.assertNotIn("band_after", json.dumps(arcs["sections"]))

    def test_the_column_places_the_band_after_its_section_and_moves_the_rest_down(self):
        _, plain = self.page(column_q1, ["rank", "movers", "level", "map"], {}, {})
        self.assertNotIn("refused", plain, plain)
        _, got = self.page(column_q1, ["rank", "movers", "level", "map"], {"illus_band_1": self.BAND}, {"illus_band_1": {"after": 0}})
        self.assertNotIn("refused", got, got)
        h = got["html"]
        self.assertEqual(len(re.findall(r'data-layer="illus_band_1"', h)), 1)
        self.assertEqual(h.count(self.BAND), 1)
        band = re.search(r'<div class="band" data-band="illus_band_1" data-drawn="energy.turbine.band" data-for="movers" aria-hidden="true" style="left:0px;top:([\d.]+)px;width:1140px;height:300px">', h)
        self.assertTrue(band, h[:200])
        a, b = self.tops(plain["html"]), self.tops(h)
        self.assertEqual(a["rank"], b["rank"])       # the section above it stands where it stood (q1's rank, the page's first: the set-piece map)
        moved = story.BAND_ABOVE + 300 + story.BAND_BELOW - story.COLUMN_SEC_GAP
        for sid in ("movers", "level"): self.assertAlmostEqual(b[sid] - a[sid], moved, 1, sid)
        # the band stands BAND_ABOVE under the map (where the movers stood, less the sections' gap), the movers BAND_BELOW under it
        self.assertAlmostEqual(float(band[1]), a["movers"] - story.COLUMN_SEC_GAP + story.BAND_ABOVE, 1)
        self.assertAlmostEqual(b["movers"] - (float(band[1]) + 300), story.BAND_BELOW, 1)
        self.assertLess(h.index('data-id="rank"'), h.index('data-band="illus_band_1"')); self.assertLess(h.index('data-band="illus_band_1"'), h.index('data-id="movers"'))
        grow = lambda x: float(re.search(r'<div class="story column"[^>]*height:([\d.]+)px', x)[1])
        self.assertAlmostEqual(grow(h) - grow(plain["html"]), moved, 1)
        band_html = h[band.start():h.index("</div>", band.start())]
        self.assertNotRegex(re.sub(r"<[^>]+>", "", band_html), r"\S")      # no word, no number: a picture only
        # after the last section: the page grows by it, nothing moves
        _, last = self.page(column_q1, ["rank", "movers", "level", "map"], {"illus_band_1": self.BAND}, {"illus_band_1": {"after": 2}})
        self.assertNotIn("refused", last, last); self.assertEqual(self.tops(last["html"]), a)
        foot = re.search(r'data-band="illus_band_1"[^>]*?top:([\d.]+)px', last["html"])
        self.assertAlmostEqual(grow(last["html"]), float(foot[1]) + 300, 1)    # the page ends at the band's foot, the band inside it

    def test_the_opening_stands_as_wide_as_the_band_and_the_map_as_tall_as_the_sample(self):
        composed, got = self.page(column_q1, ["rank", "movers", "level", "map"], {"illus_band_1": self.BAND}, {"illus_band_1": {"after": 1}})
        self.assertNotIn("refused", got, got)
        h = got["html"]
        band = re.search(r'<div class="band" data-band="illus_band_1"[^>]*style="left:([\d.]+)px;top:[\d.]+px;width:([\d.]+)px', h)
        opening = re.search(r"\.opening\[data-layout=column\]\{width:(\d+)px;margin:12px auto 24px\}\.opening\[data-layout=column\] svg\{width:(\d+)px", h)
        self.assertTrue(band and opening)
        self.assertEqual((float(band[1]), float(band[2])), (0.0, float(story.PAGE_W)))                  # the band: the page's width
        self.assertEqual((int(opening[1]), int(opening[2])), (story.COLUMN_OPEN, story.COLUMN_OPEN))    # the opening: the band's width
        self.assertEqual(story.COLUMN_OPEN, story.PAGE_W)
        self.assertIn(".opening[data-layout=column] .opening-cap{max-width:1000px;margin:6px auto 0", h)   # its caption keeps its line
        # the map: as tall as the sample's (648 of its 960 px box) may stand; only the column with a map asks for it. q1's map is the set-piece
        # (SetPieceColumn): as wide as the page, its land SETPIECE_H tall at least, the same max_h cap of that width
        self.assertEqual(composed["style"]["member_map"]["max_h"], FN.COLUMN_MAP_TALL)
        self.assertGreaterEqual(FN.COLUMN_MAP_TALL * story.COLUMN_LOOK, 648)
        clip = re.search(r'<clipPath id="mm-clip"><rect x="[\d.]+" y="[\d.]+" width="([\d.]+)" height="([\d.]+)"/>', h)
        self.assertTrue(clip)
        self.assertLessEqual(float(clip[2]), FN.COLUMN_MAP_TALL * story.COLUMN_OPEN + 0.05)
        self.assertGreaterEqual(float(clip[2]), story.SETPIECE_H)                                         # the set-piece's height
        q4, _ = column_q4()
        self.assertNotIn("member_map", FN.compose({**q4, "picks": ["rank", "movers", "level"]})["style"])

    def test_two_bands_of_the_same_bytes_are_two_layers_each_placed(self):
        _, got = self.page(column_q4, ["rank", "movers", "level"], {"illus_band_1": self.BAND, "illus_band_2": self.BAND},
                           {"illus_band_1": {"after": 0}, "illus_band_2": {"after": 1}})
        self.assertNotIn("refused", got, got)
        h = got["html"]
        self.assertEqual(h.count(self.BAND), 2)
        self.assertEqual(re.findall(r'data-band="(illus_band_\d)"', h), ["illus_band_1", "illus_band_2"])
        self.assertEqual(re.findall(r'data-layer="(illus_band_\d)"', h), ["illus_band_1", "illus_band_2"])
        order = [m[0] for m in re.finditer(r'data-id="(level|rank|movers|members)"|data-band="illus_band_\d"', h)]
        self.assertEqual(order, ['data-id="members"', 'data-band="illus_band_1"', 'data-id="rank"', 'data-band="illus_band_2"', 'data-id="movers"', 'data-id="level"'])
        # two after one section stand one under the other, in their order
        _, same = self.page(column_q4, ["rank", "movers", "level"], {"illus_band_1": self.BAND, "illus_band_2": self.BAND},
                            {"illus_band_1": {"after": 0}, "illus_band_2": {"after": 0}})
        tops = [float(t) for t in re.findall(r'data-band="illus_band_\d"[^>]*?top:([\d.]+)px', same["html"])]
        self.assertAlmostEqual(tops[1] - tops[0], 300 + story.BAND_ABOVE, 1)

    def hero_bands(self, mk, picks, family):
        """(composed, the page child's answer) with the bands the real opening child draws from the composed subject (its band_after and
        band_names) passed on as layer 1 passes them: each band's svg, size, anchor and scene name (drawn_as)."""
        import subprocess
        req, _ = mk()
        composed = FN.compose({**req, "picks": list(picks)}, scene=False)
        lead = next(s_ for s_ in composed["sections"] if s_.get("picture"))
        hero = json.loads(subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "..", "runtime", "illus_hero", "run_hero.py")], capture_output=True, text=True, timeout=120, check=True,
                                         input=json.dumps({"tags": [], "width": 1140, "lead": lead["id"], "subject": lead["picture"]["subject"], "family": family}) + "\n").stdout)
        self.assertIn("svg", hero, hero)
        names = {f"illus_band_{i}": b for i, b in enumerate(hero.get("bands") or [], 1)}
        _, got = self.page(mk, picks, {n: b["svg"] for n, b in names.items()}, {n: b["anchor"] for n, b in names.items()}, {n: [b["w"], b["h"]] for n, b in names.items()},
                           drawn={"illus_hero": hero["scene"], **{n: b["scene"] for n, b in names.items()}})
        self.assertNotIn("refused", got, got)
        return composed, hero, got["html"]

    def test_a_band_over_a_section_about_places_is_left_out_and_its_section_says_so(self):
        """12-01 (rules-1130 r24: a picture bound to nothing its section names): a section about places has no piece (no landmark is held);
        until 12-01 the band drew the topic's next shape there (data-omitted band_motif:no_piece). Now the child gives no band, the page has no
        band and no line under one, and the section the band was asked over says so (data-omitted band_motif:left_out), on q1's shape
        (energy, the band asked before the movers) and q4's (emissions, before the rank)."""
        for mk, picks, family, sid in ((column_q1, ["rank", "movers", "level", "map"], "renewable_share", "movers"),
                                       (column_q4, ["rank", "movers", "level"], "co2", "rank")):
            with self.subTest(page=mk.__name__):
                composed, hero, h = self.hero_bands(mk, picks, family)
                self.assertNotIn("bands", hero)
                self.assertNotIn('class="band"', h); self.assertNotIn('class="band-cap"', h); self.assertNotIn("no_piece", h)
                self.assertRegex(h, rf'<section class="sec" data-id="{sid}"[^>]*data-omitted="band_motif:left_out"')

    def test_a_band_with_no_motif_left_is_left_out_and_its_section_says_so(self):
        """The opening draws the plain pillars (a topic with no unit of its own) and the band's section names no piece: no shape is left, the
        child gives no band, and the page says so on the section the band was asked over (data-omitted band_motif:left_out)."""
        _, hero, h = self.hero_bands(column_q4, ["rank", "movers", "level"], "gdp")
        self.assertNotIn("bands", hero)
        self.assertNotIn('class="band"', h); self.assertNotIn('class="band-cap"', h)
        self.assertRegex(h, r'<section class="sec" data-id="rank"[^>]*data-omitted="band_motif:left_out"')

    def test_a_number_slot_stands_a_space_from_a_chinese_character(self):
        import words as WD
        self.assertEqual(WD.spacing_faults(), [])
        self.assertEqual(WD.spacing_faults({"a": "{y:y0}至{y:y1}", "b": "{y:y0}至 {y:y1}", "c": "，{f:k}"}), ["a"])
        # a name slot ends on a Chinese character as printed (q1 1129: a member name ran into its year): a year or a number right after it is spaced too,
        # for a name, a list of names, the request's words and the members' word alike
        self.assertEqual(WD.spacing_faults({"n": "{n:c}{y:y1}的值", "l": "{l:v}{f:k}", "g": "{g:w}{f:k}", "m": "{m:one}{f:k}",
                                            "ok": "{n:c} {y:y1}的值，{f:k}"}), ["g", "l", "m", "n"])
        T = FN.T("story.an.mv.x_up", c="NL", y1="y1", y0="y0", k="k", km="km")
        self.assertEqual(T[:3], [("n", "NL"), ("w", " "), ("y", "y1")])
        # the opening's span line too: a year label after the "to" word has its space (column.span_years)
        self.assertNotRegex(WD.WORDS["column.span_years"] + WD.WORDS["column.change_years"], r"[\u4e00-\u9fff]\{b\}")

    def test_a_heading_breaks_only_between_words(self):
        # keep-all: a line breaks after a space or a mark, never inside a two-character word; a run wider than the column breaks anywhere
        t = '按数量排，<span data-src="name:zh_names:nrg:RA000">可再生能源</span>居首，为 <b class="n"><span data-src="fact:v.n">1,290,450.0</span></b>'
        self.assertEqual([u for u, _ in story.heading_units(t)], ["按数量排，", "可再生能源居首，", "为 ", "1,290,450.0"])
        self.assertEqual(story.count_lines(story.heading_units("一" * 40), 24, story.COLUMN_READ), 2)
        self.assertEqual(story.count_lines(story.heading_units("一二三，" * 6), 24, 150), 6)   # a run a line; broken anywhere it took 4
        self.assertIn("word-break:keep-all", story.CSS); self.assertIn(".story h2 b.n{white-space:nowrap}", story.CSS)

    def test_the_gaps_round_a_band_and_under_a_head_stay_within_scmps(self):
        lim = story.SECTION_GAP_MAX
        self.assertEqual(set(lim), {"note_next", "pic_head", "head_next"})
        # the layout's own blank (a drawing adds its edge's ground, the browser check counts the ink): within the limits before any drawing's
        self.assertLessEqual(story.BAND_ABOVE, lim["note_next"]); self.assertLessEqual(story.BAND_BELOW, lim["pic_head"])
        # a head over its picture with no words between: one near step (12-01: the head's margin is not added to the words' gap)
        head_only = dict(title_u="一二三", title_unit=0.0, so="")
        self.assertLessEqual(story.column_words_height(head_only, story.COLUMN_WORDS) - story.H2_LH + story.COLUMN_GAP, lim["head_next"])
        # under a reading line: the next section's gap with one counted line not drawn and the line boxes' own ground (about 9 px)
        self.assertLessEqual(story.COLUMN_NOTE_GAP + story.AID_LH + 9, lim["note_next"])
        # a one-line title with a long unit (set at 60% of its size) is counted one line, so its picture stands one line under it
        t = ('<span data-src="name:zh_names:iso2:DE">德国</span>的<span data-src="name:zh_names:nrg_bal:NRGSUP">能源供应总量</span>为 '
             '<b class="n"><span data-src="fact:tot_de.n">242,423.8</span><span class="u"> 千吨油当量</span></b>')
        pc = dict(title_u=story.line_units(story.UNIT_SPAN.sub("", t)), title_unit=sum(story.K.tw(story.plain(u), story.H2_UNIT_PX) for u in story.UNIT_SPAN.findall(t)), so="")
        self.assertEqual(story.column_words_height(pc, story.COLUMN_LOOK), story.H2_LH + max(0, story.H2_MB - story.COLUMN_GAP))   # one line in a column wide enough for it at the 40 px head
        self.assertEqual(story.count_lines(story.line_units(t), 24, story.COLUMN_READ), 2)     # as 24 px words it took two
        # the browser check holds the same limits (scripts/check_section_gaps.py reads story.SECTION_GAP_MAX)
        src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "check_section_gaps.py"), encoding="utf-8").read()
        self.assertIn("LIMIT = story.SECTION_GAP_MAX", src)

    def test_a_band_the_page_cannot_place_is_refused(self):
        picks = ["rank", "movers", "level", "map"]
        def refused(bands, anchors, word, sizes=None):
            _, got = self.page(column_q1, picks, bands, anchors, sizes)
            self.assertTrue(any(word in r for r in got.get("refused", [])), (word, got.get("refused") or "html"))
        refused({"illus_band_1": '<g transform="scale(1)"></g>'}, {"illus_band_1": {"after": 1}}, "draws nothing")
        refused({"illus_band_1": ""}, {"illus_band_1": {"after": 1}}, "draws nothing")
        refused({"illus_band_1": self.BAND}, {"illus_band_1": {"after": 4}}, "has no anchor")       # the page has sections 0 to 3
        refused({"illus_band_1": self.BAND}, {"illus_band_1": {"after": True}}, "has no anchor")
        refused({"illus_band_1": self.BAND}, {}, "has no anchor")
        refused({"illus_band_1": self.BAND}, {"illus_band_1": "opening"}, "has no anchor")
        refused({"illus_band_1": self.BAND}, {"illus_band_1": {"after": 1}, "illus_band_2": {"after": 2}}, "names no picture the page was given")
        refused({"illus_band_1": self.BAND}, {"illus_band_1": {"after": 1}}, "comes with no size", sizes={"illus_band_1": [1140]})
        refused({"illus_band_1": self.BAND}, {"illus_band_1": {"after": 1}}, "wider than the page", sizes={"illus_band_1": [1440, 400]})
        refused({"illus_band_1": self.BAND.replace("</g>", "<text>7</text></g>")}, {"illus_band_1": {"after": 1}}, "holds a text")

    def test_the_arcs_refuse_a_band_as_before(self):
        """A layout other than the column places no band: the page refuses it as a layer it does not place, as it did before bands."""
        import subprocess
        eu, names = eu27_request()
        composed = FN.compose({**eu, "picks": ["rank", "movers", "level"]})
        self.assertNotEqual(((composed.get("style") or {}).get("story_layout") or {}).get("layout"), "column")
        def stack(c): c.setdefault("style", {})["story_layout"] = {"layout": "stack"}
        for mk, edit in ((eu27_request, None), (eu27_request, stack)):
            _, got = self.page(mk, ["rank", "movers", "level"], {"illus_band_1": self.BAND}, {"illus_band_1": {"after": 0}}, edit=edit)
            self.assertIn("page: illus_band_1 is no layer the page places", got.get("refused", []), got.get("refused") or "html")

    def test_a_column_page_with_its_band_passes_the_bake_checks(self):
        if not bake.chrome(): self.skipTest("no Chrome or Chromium to lay the page out in")
        _, got = self.page(column_q1, ["rank", "movers", "level", "map"], {"illus_band_1": self.BAND}, {"illus_band_1": {"after": 1}})
        out = bake.bake({"html": got["html"], "ready": "", "width": 1140})
        self.assertNotIn("error", out, out.get("error"))
        self.assertGreaterEqual(out["type"]["min_contrast_body"], 4.5)
        self.assertEqual(type_faults(out["type"]), [])


def column_q1_one_fell(drop=40.0):
    """The q1 shape with one member that fell further than any other rose, the members' mean still rising: the largest mover went the other way."""
    req, names = column_q1()
    c = req["main"]["members"][5]
    req["rows"] = [dict(r, value=r["value"] + drop) if r["dims"]["geo"] == c and r["time"] == "2016" else r for r in req["rows"]]
    return req, names


def column_q1_east():
    """The q1 shape with the members' points moved so that the higher a member's value, the further east it lies (the longitudes the
    members hold, handed out again by value; the latitudes kept): the map's high values lie on one side (test-only)."""
    req, names = column_q1()
    at = {r["dims"]["geo"]: r["value"] for r in req["rows"] if r["time"] == "2025"}
    pts = req["points"]
    lons = sorted(pts[c][0] for c in at)
    req["points"] = {**pts, **{c: [lons[i], pts[c][1]] for i, c in enumerate(sorted(at, key=lambda c: (at[c], c)))}}
    return req, names


def column_q1_late(rise=30.0):
    """The q1 shape with the member that started lowest rising most (its last value up by `rise`): the largest rise started late."""
    req, names = column_q1()
    first = {r["dims"]["geo"]: r["value"] for r in req["rows"] if r["time"] == "2016"}
    c = min(first, key=lambda m: (first[m], m))
    req["rows"] = [dict(r, value=r["value"] + rise) if r["dims"]["geo"] == c and r["time"] == "2025" else r for r in req["rows"]]
    return req, names


def column_q1_flat_gap():
    """The q1 shape with every member far higher at the last period (+100): the mean moved more than the members stand apart."""
    req, names = column_q1()
    req["rows"] = [dict(r, value=r["value"] + 100.0) if r["time"] == "2025" else r for r in req["rows"]]
    return req, names


@all_sections
class ColumnNotes(unittest.TestCase):
    """(11-28, a judge found the chart notes only restate values) the change dots' end notes and the level bars' line say what the numbers
    mean, every number a fact of their own section that layer 1 works out from the rows:
      - an end of the dots whose change went the other way from the members' mean change says the mean's own change ("on the contrary", q4's rising
        end, the one-fell shape's largest mover); one the same way, the larger change as a multiple of the smaller (q1), the two side by
        side where the mean's change prints with one significant place (q4's falling end); the largest rise
        that started in the last third of the starting order says where it started (the late shape: a position and a count);
      - the level bars carry a line where the highest and the lowest member at the last period stand further apart than the mean moved
        (q1, q4), none where the mean moved more (the flat-gap shape)."""

    @classmethod
    def setUpClass(cls): FN.COLUMN_MEMBERS = COLUMN_MEMBERS_ON

    @classmethod
    def tearDownClass(cls): FN.COLUMN_MEMBERS = 10 ** 6

    def page(self, mk):
        req, names = mk()
        picks = ["rank", "movers", "level", "map"] if "points" in req else ["rank", "movers", "level"]
        composed = FN.compose({**req, "picks": picks})
        _, facts = ledger(req, composed, names)
        q = FN.Req(req); y0, y1 = FN.common_ends(q)
        ch = {c: s_[y1][0] - s_[y0][0] for c, s_ in q.panel.items()}
        return composed, facts, q, (y0, y1), ch

    def test_the_end_notes_set_each_change_against_the_mean_s(self):
        seen = set()
        for mk in (column_q1, column_q4, column_q1_one_fell, column_q1_late):
            with self.subTest(shape=mk.__name__):
                composed, facts, q, (y0, y1), ch = self.page(mk)
                f = composed["facts"]; v = lambda k: facts[k]["v"]
                mch = sum(ch.values()) / len(ch)
                for n in composed["leaves"]["change_dots"]["end_notes"]:
                    c, text = n["code"], n["text"]
                    srcs = [x["src"][5:] for x in text if isinstance(x, dict) and "src" in x]
                    words = "".join(x.get("w", "") for x in text if isinstance(x, dict))
                    self.assertNotRegex(words, r"因为|由于|导致|所以|[0-9]")
                    self.assertNotIn("从", words, (mk.__name__, c))   # no longer the two values alone
                    if (ch[c] > 0) != (mch > 0):
                        seen.add("opp"); self.assertIn("反而", words)
                        (m,) = srcs
                        self.assertEqual(f[m]["op"], "minus"); self.assertAlmostEqual(v(m), abs(mch), places=6)
                        self.assertEqual({f[f[m]["a"]]["op"], f[f[m]["b"]]["op"]}, {"mean"})   # the mean's two ends, this section's own facts
                        continue
                    k = srcs[-1]
                    if f[k]["op"] == "minus":   # no plain multiple (the mean's change prints with one significant place): the two side by side
                        seen.add("vs"); self.assertAlmostEqual(v(k), abs(mch), places=6); self.assertNotEqual(round(v(k), 1), round(abs(ch[c]), 1))
                        self.assertFalse(FN.steady(q, abs(mch), q.change))
                        continue
                    self.assertEqual(f[k]["op"], "times"); self.assertGreater(v(k), 1)
                    self.assertAlmostEqual(v(k), v(f[k]["a"]) / v(f[k]["b"]))
                    self.assertAlmostEqual(v(k), max(abs(ch[c]), abs(mch)) / min(abs(ch[c]), abs(mch)), places=6)
                    if len(srcs) == 3:   # the late start: its place in the first period's order among all the members
                        seen.add("late"); p0, nn = srcs[:2]
                        self.assertEqual((f[p0]["op"], f[nn]["op"]), ("position", "n"))
                        self.assertEqual(v(p0), 1 + sum(1 for s_ in q.panel.values() if s_[y0][0] > q.panel[c][y0][0]))
                        self.assertEqual(v(nn), len(q.panel)); self.assertGreater(v(p0), FN.LATE_START * len(q.panel))
                        self.assertIn("却", words)
                    else: seen.add("ref")
        self.assertEqual(seen, {"opp", "ref", "late", "vs"})

    def test_the_level_bars_carry_a_line_where_the_members_stand_further_apart_than_the_mean_moved(self):
        for mk, want in ((column_q1, True), (column_q4, True), (column_q1_flat_gap, False)):
            with self.subTest(shape=mk.__name__):
                composed, facts, q, (y0, y1), ch = self.page(mk)
                d = composed["leaves"]["pair_bars"]
                self.assertEqual(bool(d.get("lines")), want)
                if not want: self.assertNotIn("lv_gap", composed["facts"]); continue
                (line,) = d["lines"]
                srcs = [x["src"][5:] for x in line if isinstance(x, dict) and "src" in x]
                # (11-29) the gap as a multiple of the mean's change (lv_gk), the headline's change no longer printed; a change too small
                # for a steady multiple (q4: 0.6) keeps the old words, the change beside the gap
                self.assertIn("lv_gap", srcs); self.assertEqual(srcs.count("lv_gk") + srcs.count("lv_d"), 1, srcs)
                if "lv_gk" in srcs:
                    self.assertEqual({k: composed["facts"]["lv_gk"][k] for k in ("op", "a", "b")}, {"op": "times", "a": "lv_gap", "b": "lv_d"})
                    self.assertAlmostEqual(facts["lv_gk"]["v"], facts["lv_gap"]["v"] / facts["lv_d"]["v"], places=6)
                self.assertEqual("lv_gk" in srcs, mk is column_q1, srcs)
                at = {c: s_[y1][0] for c, s_ in q.panel.items()}
                self.assertAlmostEqual(facts["lv_gap"]["v"], max(at.values()) - min(at.values()), places=6)
                self.assertGreater(facts["lv_gap"]["v"], facts["lv_d"]["v"])
                self.assertIn("却", "".join(x.get("w", "") for x in line if isinstance(x, dict)))

    def test_the_page_draws_the_level_line_and_the_end_notes_as_ledger_entries(self):
        for mk, picks in ((column_q1, ["rank", "movers", "level", "map"]), (column_q4, ["rank", "movers", "level"])):
            req, names = mk()
            composed, facts, bodies, page_html = Findings._page(self, req, names, picks)
            self.assertIn('data-src="fact:lv_gap"', bodies["pair_bars"], mk.__name__)
            ends = [x["src"] for n in composed["leaves"]["change_dots"]["end_notes"] for x in n["text"] if isinstance(x, dict) and "src" in x]
            for src in ends: self.assertIn(f'data-src="{src}"', bodies["change_dots"], (mk.__name__, src))


def column_q4_long_unit(unit=" 吨二氧化碳当量/人"):
    """The q4 shape with its numbers printed with a long unit after each (the World Bank's tonnes of CO2 equivalent per head)."""
    req, names = column_q4()
    req["fmt_defs"] = {**req["fmt_defs"], "x": {**req["fmt_defs"]["x"], "suffix": unit}}
    return req, names


def column_q1_pct(tie=False):
    """The q1 shape with its values printed as a percent (the rank's end notes then say points); `tie`: the second highest member at the
    last period holds the highest's value, so the highest has no member next to it to be set against."""
    req, names = column_q1()
    req = {**req, "fmt_defs": {**req["fmt_defs"], "x": {**req["fmt_defs"]["x"], "suffix": "%"}}}
    if tie:
        last = sorted((r for r in req["rows"] if r["time"] == "2025"), key=lambda r: -r["value"])
        top, second = last[0]["value"], last[1]["dims"]["geo"]
        req["rows"] = [dict(r, value=top) if r["time"] == "2025" and r["dims"]["geo"] == second else r for r in req["rows"]]
    return req, names


def at_rank(req):
    """{member: value} at the last period every member shares (the column rank's year)."""
    q = FN.Req(req)
    y = max(set.intersection(*(set(s_) for s_ in q.panel.values())))
    return {c: s_[y][0] for c, s_ in q.panel.items()}


# the words the page-good judge reads a note's comparison by (item 3: a digit and one of these); test-only, a mirror of its list
JUDGE_CMP = ["比", "高于", "低于", "倍", "超过", "多于", "少于", "相比", "是它", "为其", "平均", "第二", "上年", "去年", "前一年"]


def change_parts(up):
    """The words of a change's direction as layer 1's change check reads them (next_ledger.rs change_words): the phrase's words between its slots."""
    return [p.strip() for p in re.split(r"\{\w+\}", FN.WD.WORDS["line.note.up" if up else "line.note.down"]) if p.strip()]


def in_order(said, parts):
    at = 0
    for p in parts:
        i = said.find(p, at)
        if i < 0: return False
        at = i + len(p)
    return True


class ColumnChangeNotesMarked(unittest.TestCase):
    """B2 (11-30, the page-good judge read no note on a column page): the change dots' two end notes on a column page state the change of
    one member's series between the two periods, marked for layer 1's comparison check (next_ledger.rs check_relations, change_holds),
    mirrored here: a g[data-notes] group a note, every <text> in it data-cmp="change", data-a a fact of op minus whose two operands read
    one series (table, filter, format) at two periods (op last over one period), its value above 0, printed in the note with the earlier
    period's entry and the member's name row, its words the direction's (line.note.up / line.note.down), never the other's; the judge's
    reading (a digit and a comparison word) holds. The sentence against the mean stays outside the group. The rank's top note (a
    multiple of the second, no next relation's words) stays unmarked, and a page in the arcs gets no change and no new fact."""

    @classmethod
    def setUpClass(cls): FN.COLUMN_MEMBERS = COLUMN_MEMBERS_ON

    @classmethod
    def tearDownClass(cls): FN.COLUMN_MEMBERS = 10 ** 6

    def test_the_dots_end_notes_state_each_change_as_layer_1_reads_it(self):
        for mk in (column_q1, column_q4, column_q4_long_unit):
            req, names = mk()
            picks = ["rank", "movers", "level", "map"] if "points" in req else ["rank", "movers", "level"]
            composed, facts, bodies, page_html = Findings._page(self, req, names, picks)
            defs, svg = composed["facts"], bodies["change_dots"]
            q = FN.Req(req); y0, y1 = FN.common_ends(q)
            groups = re.findall(r'<g data-notes="change">(.*?)</g>', svg, re.S)
            self.assertEqual(len(groups), 2, mk.__name__)
            # the page's other change groups are the small multiples' own end notes (12-01, column_members_notes), none else
            sm_notes = len((composed["leaves"].get("small_multiples") or {}).get("change_notes") or [])
            self.assertEqual(page_html.count('<g data-notes="change">'), 2 + sm_notes, mk.__name__)
            ends = [n["code"] for n in composed["leaves"]["change_dots"]["end_notes"]]
            for g, code in zip(groups, ends):
                texts = re.findall(r"<text\b([^>]*)>(.*?)</text>", g, re.S)
                self.assertEqual(len(texts), 1, g)   # the head alone: the sentence against the mean stands outside the group
                attrs, body = texts[0]
                self.assertIn('data-cmp="change"', attrs)
                a = re.search(r'data-a="([^"]+)"', attrs)[1]
                srcs = re.findall(r'data-src="([^"]+)"', body)
                self.assertIn(a, srcs)
                key = re.fullmatch(r"fact:(\w+?)(\.n|\.r)?", a)[1]
                d = defs[key]
                self.assertEqual(d["op"], "minus")
                da, db = defs[d["a"]], defs[d["b"]]
                for o in (da, db):
                    self.assertEqual((o["op"], o["from"]), ("last", o["to"]))
                self.assertEqual([da[x] for x in ("table", "filter", "fmt")], [db[x] for x in ("table", "filter", "fmt")])
                self.assertNotEqual(da["from"], db["from"])
                self.assertEqual(da["filter"][q.by], code)
                self.assertGreater(facts[key]["v"], 0)
                self.assertAlmostEqual(facts[key]["v"], abs(q.panel[code][y1][0] - q.panel[code][y0][0]), places=9)
                up = da["from"] > db["from"]
                self.assertIn(f'period:{da["table"]}:{db["from"] if up else da["from"]}', srcs)
                self.assertTrue(any(s_.startswith("name:") and s_.rsplit(":", 1)[1] in [v for v in da["filter"].values() if isinstance(v, str)] for s_ in srcs), srcs)
                said = re.sub(r"<[^>]+>", "", re.sub(r'<tspan[^>]*data-src="[^"]*"[^>]*>[^<]*</tspan>', "", body))
                self.assertTrue(in_order(said, change_parts(up)), said)
                self.assertFalse(in_order(said, change_parts(not up)), said)
                shown = html.unescape(re.sub(r"<[^>]+>", "", body))
                self.assertRegex(shown, r"\d"); self.assertTrue(any(w in shown for w in JUDGE_CMP), shown)
            # the sentence under each head is still printed, outside the groups
            outside = re.sub(r'<g data-notes="change">.*?</g>', "", svg, flags=re.S)
            for n in composed["leaves"]["change_dots"]["end_notes"]:
                for x in n["text"]:
                    if isinstance(x, dict) and "src" in x: self.assertIn(f'data-src="{x["src"]}"', outside, (mk.__name__, x["src"]))
            # the rank's notes state a quotient or a difference of two facts (12-01, B1: layer 1's quantity check reads them): marked
            # times or diff, never as words of next
            rank = bodies.get("rankbar", "")   # q1's rank is the map's set-piece
            self.assertEqual(bool(rank), mk is not column_q1)
            self.assertEqual(set(re.findall(r'data-cmp="(\w+)"', rank)) - {"times", "diff"}, set(), mk.__name__)
            if rank: self.assertRegex(rank, r'<g data-notes="cmp"><text data-at="\w+" data-cmp="(times|diff)" data-a="fact:\w+" data-b="fact:\w+"')   # an end note stands at its row (data-at)

    def test_a_page_in_the_arcs_gets_no_change_and_no_new_fact(self):
        req, names = eu27_request()      # a target: the arcs
        composed = FN.compose({**req, "picks": ["rank", "movers", "level"]})
        self.assertNotEqual(composed["style"].get("story_layout", {}).get("layout"), "column")
        self.assertFalse([k for k in composed["facts"] if k.startswith(("mv_ch_", "mv_c0_", "mv_c1_"))])
        for leaf in composed["leaves"].values():
            self.assertFalse([n for n in leaf.get("end_notes") or [] if "change" in n])


class RankEndNotes(unittest.TestCase):
    """(11-29, a judge read "highest: N times the lowest" as the rank's headline restated: the headline already sets the highest against the
    lowest) each end of the class-cut rank is set against the member next to it, a pair the headline does not compare: the highest against
    the second (a multiple, a points gap on a percent measure, the difference where the multiple prints 1.0), the lowest against the second
    lowest (points only: the lowest row's note stands right of its value, as before). An end whose neighbour ties has no note: left out and
    recorded on the section (data-omitted), never a refusal; the kept note names its extreme (the page's annotation rule). The rank's line
    then does not set the highest against the second again.
    Since the set-piece (SetPieceColumn) a q1 shape with its points draws the map in the rank's section: no rank bar, the line the map's;
    the end notes are worked out on the same rows without the points (no map: no set-piece, the rank bar drawn) and on q4."""

    @classmethod
    def setUpClass(cls): FN.COLUMN_MEMBERS = COLUMN_MEMBERS_ON

    @staticmethod
    def no_map(mk):
        """The fixture's rows and names without the members' points: no map finding, so no set-piece; the rank's section draws its bars."""
        def make():
            req, names = mk()
            return {k: v for k, v in req.items() if k != "points"}, names
        make.__name__ = mk.__name__ + "_no_map"
        return make

    def test_a_rank_section_that_became_the_map_draws_no_rank_bar_and_its_line_is_the_maps(self):
        for mk in (column_q1, column_q1_pct, lambda: column_q1_pct(tie=True)):
            with self.subTest(shape=getattr(mk, "__name__", "tie")):
                req, names = mk()
                self.assertIn("points", req)
                # (12-04) the page opens on the tier map in the rank's section, no member_map set-piece below it; the line is the same one
                composed = FN.compose({**req, "picks": ["rank", "movers", "level"]})
                ledger(req, composed, names)
                self.assertEqual(FN.setpiece_readings(composed), (None, None))
                self.assertNotIn("rankbar", composed["leaves"]); self.assertNotIn("member_map", composed["leaves"])
                sec = next(s_ for s_ in composed["sections"] if s_["id"] == "rank")
                self.assertEqual(sec["layer"], "tier_map_open")
                self.assertIn("how", composed["leaves"]["tier_map_open"])                          # its reading line stands in its legend
                f = composed["facts"]
                self.assertNotIn("so_rk_k", f); self.assertNotIn("so_rk_d2", f)                    # no rank bar's line
                self.assertRegex(sec["so"], r"\{(so_mp_k|mx)\}")                                  # the map's: its classes, else its two ends
                with without_level_opener():   # the old path: the set-piece map
                    old = FN.compose({**req, "picks": ["rank", "movers", "level"]})
                    ledger(req, old, names)
                self.assertEqual(FN.setpiece_readings(old), ("rank", "member_map"))
                self.assertNotIn("rankbar", old["leaves"])
                osec = next(s_ for s_ in old["sections"] if s_["id"] == "rank")
                self.assertEqual(osec["layer"], "member_map")
                self.assertNotIn("so_rk_k", old["facts"]); self.assertNotIn("so_rk_d2", old["facts"])
                self.assertEqual(osec["so"], sec["so"])                                            # the opener's line is the set-piece's
                self.assertRegex(osec["so"], r"\{(so_mp_k|mx)\}")

    @classmethod
    def tearDownClass(cls): FN.COLUMN_MEMBERS = 10 ** 6

    def notes(self, mk):
        req, names = mk()
        composed = FN.compose({**req, "picks": ["rank", "movers", "level"]})
        _, facts = ledger(req, composed, names)
        q = FN.Req(req)
        y = max(set.intersection(*(set(s_) for s_ in q.panel.values())))
        at = {c: s_[y][0] for c, s_ in q.panel.items()}
        # the rank's two ends by the rows (12-01: the rank's headline names the page headline's two members where the page reports
        # another finding, findings.column_heads, so its names are no longer the ends)
        hi, lo = max(at, key=lambda c: (at[c], c)), min(at, key=lambda c: (at[c], c))
        return req, names, composed, facts, at, hi, lo

    def test_each_end_is_set_against_the_member_next_to_it(self):
        seen = set()
        for mk, kinds in ((self.no_map(column_q1), {"hi": "times"}), (self.no_map(column_q1_pct), {"hi": "minus", "lo": "minus"}),
                          (column_q4, {"hi": "minus"})):
            with self.subTest(shape=mk.__name__):
                req, names, composed, facts, at, hi, lo = self.notes(mk)
                self.assertEqual(FN.setpiece_readings(composed), (None, None))
                d, f = composed["leaves"]["rankbar"], composed["facts"]
                self.assertNotIn("omitted", d)
                got, pairs = {}, []
                for n in d["end_notes"]:
                    end = "hi" if n["code"] == hi else "lo"
                    self.assertEqual(n["code"], hi if end == "hi" else lo)
                    words = "".join(x.get("w", "") for x in n["text"] if isinstance(x, dict))
                    self.assertIn("最高" if end == "hi" else "最低", words)                     # the note names its extreme
                    self.assertIn("第二" if end == "hi" else "倒数第二", words)
                    (k,) = [x["src"][5:] for x in n["text"] if isinstance(x, dict) and "src" in x]
                    order = sorted(at, key=lambda c: -at[c]) if end == "hi" else sorted(at, key=lambda c: at[c])
                    nb = order[1]
                    self.assertEqual({f[k]["a"], f[k]["b"]}, {f"r_{order[0].lower()}", f"r_{nb.lower()}"})   # never the headline's two ends
                    self.assertNotEqual({f[k]["a"], f[k]["b"]}, {f"r_{hi.lower()}", f"r_{lo.lower()}"})
                    big, small = max(at[order[0]], at[nb]), min(at[order[0]], at[nb])
                    want = big / small if f[k]["op"] == "times" else big - small
                    self.assertAlmostEqual(facts[k]["v"], want, places=6)                           # as layer 1 works it out from the rows
                    got[end] = f[k]["op"]
                    pairs.append({f[k]["a"], f[k]["b"]})
                self.assertEqual(got, kinds)
                if "so_rk_d2" in f:   # the line does not say an end note's second again (it may set the other end against its neighbour)
                    self.assertNotIn({f["so_rk_d2"]["a"], f["so_rk_d2"]["b"]}, pairs)
                seen.add(tuple(sorted(got.values())))
        self.assertGreaterEqual(len(seen), 2)

    def test_an_end_with_no_member_apart_next_to_it_is_left_out_and_said_on_the_section(self):
        req, names, composed, facts, at, hi, lo = self.notes(self.no_map(lambda: column_q1_pct(tie=True)))
        self.assertEqual(FN.setpiece_readings(composed), (None, None))
        d = composed["leaves"]["rankbar"]
        self.assertEqual(d["omitted"], [{"what": "rank_end_hi2", "why": "no_partner"}])
        (n,) = d["end_notes"]
        self.assertEqual(n["code"], lo)
        composed, facts, bodies, page_html = Findings._page(self, req, names, ["rank", "movers", "level"])   # drawn, nothing refused
        self.assertRegex(page_html, r'<section class="sec" data-id="rank"[^>]*data-omitted="rank_end_hi2:no_partner"')
        # the chart keeps a note on an extreme that compares (the page's annotation rule reads the chart's own words)
        texts = re.sub(r"<[^>]+>", "", bodies["rankbar"])
        self.assertIn("最低：比倒数第二的", texts)
        rules, out = os.environ.get("PAGE_RULES", ""), os.environ.get("PARTS_DIR", "")   # the page rules (outside the repo), as test_parts_story runs them
        if rules and out:
            import subprocess
            path = os.path.join(out, "rank_end_tie.html")
            with open(path, "w", encoding="utf-8") as fh: fh.write(page_html)
            got = json.loads(subprocess.run([sys.executable, "-I", rules, path], capture_output=True, text=True, check=True).stdout)
            per = {c["chart"]: c["result"] for c in got["annotation"]["per_chart"]}
            self.assertEqual(per.get("rankbar"), "pass", got["annotation"])


@all_sections
class ColumnNotesOnce(unittest.TestCase):
    """(11-28) A section's line repeats no comparison its chart notes make: a note compares the numbers it prints together and each
    multiple or share inside it; a comparison is the rows it stands on (each fact followed through its operands to the facts read off
    rows), whatever the keys. Worked out here on its own from the declarations, on four shapes (q1, q4, a late riser, one that fell).
    The level bars' line is optional: where it takes more rows than the leaf draws it is left out before its facts are declared and the
    page says so on the section (data-omitted), the page still drawn (q4 with its long unit; the real cap draws it in two rows)."""

    @classmethod
    def setUpClass(cls): FN.COLUMN_MEMBERS = COLUMN_MEMBERS_ON

    @classmethod
    def tearDownClass(cls): FN.COLUMN_MEMBERS = 10 ** 6

    @staticmethod
    def rows_of(facts, keys):
        out = set()
        def go(k):
            d = facts[k]
            refs = [d[x] for x in ("a", "b") if isinstance(d.get(x), str) and d[x] in facts]
            if d.get("op") in ("minus", "plus", "times", "share") and refs:
                for r in refs: go(r)
            else: out.add(json.dumps({x: v for x, v in d.items() if x not in ("fmt", "axis")}, sort_keys=True, ensure_ascii=False))
        for k in keys: go(k)
        return frozenset(out)

    def test_a_line_repeats_no_comparison_its_chart_notes_make(self):
        moved = 0
        for mk in (column_q1, column_q4, column_q1_late, column_q1_one_fell):
            with self.subTest(shape=mk.__name__):
                req, _ = mk()
                picks = ["rank", "movers", "level", "map"] if "points" in req else ["rank", "movers", "level"]
                c = FN.compose({**req, "picks": picks})
                f = c["facts"]
                for sec in c["sections"]:
                    d = c["leaves"][sec["layer"]]
                    notes = [[x["src"][5:] for x in seg if isinstance(x, dict) and str(x.get("src", "")).startswith("fact:") and "." not in x["src"][5:]]
                             for seg in [[*(e.get("head") or []), *e["text"]] for e in d.get("end_notes") or []] + list(d.get("lines") or [])]
                    made = {self.rows_of(f, ks) for ks in notes if ks} | {self.rows_of(f, [k]) for ks in notes for k in ks if f[k].get("op") in ("times", "share")}
                    for said in [x for x in sec.get("so", "").split("。") if x]:
                        ks = [k for k in re.findall(r"\{(?!name\.)([a-z_0-9]+)\}", said)]
                        if not ks: continue
                        self.assertNotIn(self.rows_of(f, ks), made, (mk.__name__, sec["id"], said))
                        for k in ks:
                            if f[k].get("op") in ("times", "share"): self.assertNotIn(self.rows_of(f, [k]), made, (mk.__name__, sec["id"], k))
                    if sec.get("so"): self.assertRegex(sec["so"], r"倍|却|只", (mk.__name__, sec["id"]))   # the line is still a comparison
                    moved += sec["id"] in ("level", "movers") and bool(made)
        self.assertGreaterEqual(moved, 6)   # the level and the movers of q1, q4, the late riser and the one that fell carry notes

    def test_the_level_line_is_drawn_in_its_rows_or_left_out_on_the_page_s_word(self):
        req, names = column_q4_long_unit()
        c = FN.compose({**req, "picks": ["rank", "movers", "level"]})
        (line,) = c["leaves"]["pair_bars"]["lines"]   # the real cap: the long unit after both numbers still takes two rows
        parts = FN.T("story.level.note_down" if "降" in "".join(x.get("w", "") for x in line if "w" in x) else "story.level.note_up", d="lv_d", y="lv_y1", gap="lv_gap")
        _, facts = ledger(req, c, names)
        self.assertEqual(FN.line_rows(FN.Req(req), parts, {"lv_d": facts["lv_d"]["v"], "lv_gap": facts["lv_gap"]["v"]}, {"lv_y1": facts["lv_y1"]["t"]}), 2)
        keep = FN.LINE_ROWS
        try:
            FN.LINE_ROWS = 1   # one row allowed: the same line no longer fits
            for mk in (column_q4_long_unit, lambda: column_q4_long_unit(" 吨二氧化碳当量/人（按常住人口计）")):
                req, names = mk()
                composed, facts, bodies, page_html = Findings._page(self, req, names, ["rank", "movers", "level"])   # the page is drawn, nothing refused
                d = composed["leaves"]["pair_bars"]
                self.assertNotIn("lines", d)
                self.assertEqual(d["omitted"], [{"what": "level_line", "why": "too_long"}])
                for k in ("lv_hi", "lv_lo", "lv_gap"): self.assertNotIn(k, composed["facts"])   # nothing declared that is not printed
                self.assertRegex(page_html, r'<section class="sec" data-id="level"[^>]*data-omitted="level_line:too_long"')
                self.assertNotIn('data-src="fact:lv_gap"', bodies["pair_bars"])
                self.assertEqual(page_html.count("data-omitted="), 1)
        finally:
            FN.LINE_ROWS = keep


@all_sections
class PageOnce(unittest.TestCase):
    """(11-28) A multiple printed on the page is not printed again by a later section: page order is each section's line, its analysis,
    then its chart notes, section after section; the first printed keeps it and the later one takes its next comparison (the movers'
    analysis keeps the mover's own multiple alone where the level's line already says the mean's). Worked out here on its own from the
    declarations (a multiple is the rows it stands on), on q1, q4, the late riser and the one that fell; the flat-gap shape (no level
    line, so the level's line keeps the members' gap) keeps the mean's multiple in the movers' analysis."""

    @classmethod
    def setUpClass(cls): FN.COLUMN_MEMBERS = COLUMN_MEMBERS_ON

    @classmethod
    def tearDownClass(cls): FN.COLUMN_MEMBERS = 10 ** 6

    def test_a_multiple_is_printed_once_the_first_keeps_it(self):
        rows_of = ColumnNotesOnce.rows_of
        for mk, km in ((column_q1, False), (column_q4, False), (column_q1_late, False), (column_q1_one_fell, False), (column_q1_flat_gap, True)):
            with self.subTest(shape=mk.__name__):
                req, _ = mk()
                picks = ["rank", "movers", "level", "map"] if "points" in req else ["rank", "movers", "level"]
                c = FN.compose({**req, "picks": picks}); f = c["facts"]
                seen = {}
                # (11-29) the opening caption is printed before every section: its multiple (the marked member over the mean) is the first
                cap = (c["sections"][0].get("picture") or {}).get("caption") or []
                for k in [x["src"][5:] for x in cap if isinstance(x, dict) and "src" in x]:
                    if f[k].get("op") == "times": seen[rows_of(f, [k])] = ("opening", "caption", k)
                for sec in c["sections"]:
                    d = c["leaves"][sec["layer"]]
                    notes = [x["src"][5:] for e in d.get("end_notes") or [] for x in [*(e.get("head") or []), *e["text"]] if isinstance(x, dict) and "src" in x]
                    notes += [x["src"][5:] for ln in d.get("lines") or [] for x in ln if isinstance(x, dict) and "src" in x]
                    for where, ks in (("so", re.findall(r"\{(?!name\.)([a-z_0-9]+)\}", sec.get("so", ""))),
                                      ("analysis", re.findall(r"\{(?!name\.)([a-z_0-9]+)\}", sec.get("analysis", ""))), ("notes", notes)):
                        for k in ks:
                            if k not in f or f[k].get("op") != "times": continue
                            b = rows_of(f, [k])
                            self.assertNotIn(b, seen, (mk.__name__, sec["id"], where, k, seen.get(b)))
                            seen[b] = (sec["id"], where, k)
                mv = next(x for x in c["sections"] if x["id"] == "movers")
                self.assertEqual("{an_mv_km}" in mv.get("analysis", ""), km, mv.get("analysis"))
                if not km:   # the level's line said it first: the later mean over the earlier
                    lv = next(x for x in c["sections"] if x["id"] == "level")
                    self.assertIn("{so_lv_m}", lv["so"]); self.assertIn("{an_mv_k}", mv["analysis"])


class RankWordsLeadWithItsTop(unittest.TestCase):
    """(12-01, rules-1130 rule 22, the conclusion before its picture) the rank section's analysis paragraph, printed over its picture, says
    the picture's largest number itself: its top member's value, the same ledger fact (r_<code>) the bars or the map print at that row, so
    the words before the picture and the picture share a number (the rule's reading: a number of the paragraphs over a figure printed in
    it). On a bar rank (q4's shape) and on a map rank (q1's shape, with points); the other sections' paragraphs are unchanged."""

    @classmethod
    def setUpClass(cls): FN.COLUMN_MEMBERS = COLUMN_MEMBERS_ON

    @classmethod
    def tearDownClass(cls): FN.COLUMN_MEMBERS = 10 ** 6

    def test_the_rank_analysis_prints_the_top_value_the_picture_prints(self):
        for mk in (column_q1, column_q4):
            with self.subTest(shape=mk.__name__):
                req, names = mk()
                picks = ["rank", "movers", "level", "map"] if "points" in req else ["rank", "movers", "level"]
                composed, facts, bodies, page_html = Findings._page(self, req, names, picks)
                rk = next(x for x in composed["sections"] if x["id"] == "rank")
                said = re.match(r"最高的\{name\.([A-Za-z0-9_]+)\}为 \{(r_[a-z0-9_]+)\}，", rk.get("analysis", ""))
                if said is None:
                    # (12-05, 68) the beats drop an ends sentence that restates the h1: then the h1 prints both ends' values and the rank's analysis is the places alone
                    self.assertGreaterEqual(len(re.findall(r"\{r_[a-z0-9_]+\}", thesis(composed))), 2, (thesis(composed), rk.get("analysis")))
                    self.assertNotIn("{r_", rk.get("analysis", ""))
                    continue
                code, top = said.groups()
                self.assertEqual(top, f"r_{code.lower()}")
                # the head's top member; (12-01) where the page headline reports another finding (findings.column_heads), the rank's head
                # sets the page headline's two members against each other, its subject first
                took = composed["arc"]["findings"]["took"]
                head_first = code if took == "ends" else re.findall(r"\{name\.([A-Za-z0-9_]+)\}", thesis(composed))[0]
                self.assertIn(f"{{name.{head_first}}}", rk["title"] if isinstance(rk.get("title"), str) else str(rk.get("title")))
                an = re.search(r'<h2 data-section="rank">.*?<p class="an" data-part="analysis">(.*?)</p>', page_html, re.S)
                self.assertIsNotNone(an, mk.__name__)
                self.assertIn(f'data-src="fact:{top}.n"', an[1])
                # the picture prints the same fact (its value, whole or as its number part) outside the paragraph: in its svg, or in the
                # page's words over it (a map's labels)
                rest = bodies[rk["layer"]] + page_html.replace(an[0], "")
                self.assertRegex(rest, rf'data-src="fact:{top}(\.n)?"', rk["layer"])

@all_sections
class ColumnSoWhat(unittest.TestCase):
    """Every section of the single column (level, map, rank, movers) has one "so what" line under its headline (p.so, data-part so_what): its
    number set against another (a multiple, else the two side by side), every number a ledger fact, no digit of its own; the section's text,
    which says how to read the picture, stands under the picture (p.how, data-part how_to_read), small and grey, inside the section."""

    @classmethod
    def setUpClass(cls): FN.COLUMN_MEMBERS = COLUMN_MEMBERS_ON

    @classmethod
    def tearDownClass(cls): FN.COLUMN_MEMBERS = 10 ** 6

    # (R14, 12-03) page order: the lead finding's section first, the level last
    SHAPES = ((column_q1, ["rank", "movers", "level", "map"], ("rank", "movers", "level")),      # q1: the rank's section is the set-piece map
              (column_q4, ["rank", "movers", "level"], ("members", "rank", "movers", "level")),   # q4: six shared years, the small multiples first (the opposite movers)
              (column_q1_one_fell, ["rank", "movers", "level", "map"], ("rank", "movers", "level")))

    def sections(self, page_html):
        return dict(re.findall(r'<section class="sec" data-id="(\w+)"[^>]*>(.*?)</section>', page_html, re.S))

    def test_every_section_has_one_so_what_line_of_ledger_facts(self):
        for mk, picks, ids in self.SHAPES:
            req, names = mk()
            composed, facts, _, page_html = Findings._page(self, req, names, picks)
            rows, _ = ledger(req, composed, names)
            text = {r["src"]: r["text"] for r in rows if "text" in r}
            secs = self.sections(page_html)
            self.assertEqual(tuple(secs), ids, mk.__name__)
            for sid, body in secs.items():
                so = re.findall(r'<p class="so" data-part="so_what">(.*?)</p>', body, re.S)
                # (12-05, 68) one so-what line a section, or none where it was the lead's or the h1's own sentence (the beats drop that repeat; its number stays above)
                self.assertLessEqual(len(so), 1, (mk.__name__, sid))
                if not so:
                    # (12-05, 68) why it is gone: the so line this section would have said (the page composed with the beats off) is the lead's or the h1's
                    # own sentence, or every number it prints is in them; a so line dropped for any other reason fails here
                    FN.COLUMN_BEATS = False
                    try: off = Findings._page(self, req, names, picks)[0]
                    finally: FN.COLUMN_BEATS = True
                    would = next(x for x in off["sections"] if x["id"] == sid).get("so")
                    self.assertTrue(would, (mk.__name__, sid, "no so line even with the beats off"))
                    self.assertTrue(FN.so_repeats(composed["facts"], would, composed["title"], composed["dek"]), (mk.__name__, sid, would))
                    continue
                srcs = re.findall(r'data-src="([^"]+)"', so[0])
                nums = [x for x in srcs if x.startswith("fact:") and ".t." not in x]
                self.assertTrue(nums, (mk.__name__, sid, so[0]))                                     # it prints a number
                for x in srcs: self.assertIn(x, text, (mk.__name__, sid))                         # every number a ledger entry
                for m in re.finditer(r'<span data-src="([^"]+)">([^<]*)</span>', so[0]): self.assertEqual(m[2], text[m[1]], (mk.__name__, sid))
                words = re.sub(r"<[^>]+>", "", re.sub(r'<span data-src="[^"]*">[^<]*</span>', "", so[0]))
                self.assertFalse(re.search(r"[0-9]", words), (mk.__name__, sid, words))           # no digit of its own
                self.assertRegex(words, r"倍|却|只", (mk.__name__, sid))                              # a multiple, or the two numbers set side by side
                self.assertNotRegex(words, r"因为|由于|所以|导致|政策", (mk.__name__, sid))            # no cause
                for x in nums:   # a multiple is its two facts' ratio, as layer 1 works it out
                    k = x[5:].removesuffix(".n"); d = composed["facts"][k]
                    if d.get("op") == "times": self.assertAlmostEqual(facts[k]["v"], facts[d["a"]]["v"] / facts[d["b"]]["v"], (mk.__name__, k))
                    if d.get("op") == "times": self.assertGreater(facts[k]["v"], 1, (mk.__name__, k))   # the larger is the one said to be N times

    def test_a_line_and_the_lead_carry_a_second_sentence_of_a_comparison_they_did_not_print(self):
        """G1 (11-28): a section's line is at most two sentences; where its fact stands the second sets a number the first sentence and the
        section's headline do not print (q1, q4: the level's gap at the first period and how it moved since, the rank's end against the member
        next to it, the movers' far end; a map whose high values lie on one side: that half's mean over the other's), each as layer 1 works it
        out from the rows; (12-04: the lead says no multiple of its own: it is the first section's finding sentence)."""
        keys = lambda w: set(re.findall(r"\{([a-z_0-9]+)(?:\.[a-z]+)?\}", w))
        # (11-28) the movers' line names the far end in its one sentence where the dots' end note already sets the largest change against
        # the mean's (ColumnNotesOnce): no second sentence on the far end
        # q1's shapes: the rank's section is the set-piece map (SetPieceColumn), its line the map's (east: the halves);
        # (11-29) the rank's end note sets the highest against the member next to it: a rank bar's line no longer says it (said once)
        # (11-29) a rank bar's line sets the mean against the lowest (the opening caption set the highest against the mean): its second sentence
        # the lowest against the member next to it, a pair the rank's end note (the highest against the second) does not compare; q4's would
        # print the end note's own difference (0.3 both): one printed number for two pairs reads as one said twice, so q4 keeps one sentence
        want = {"column_q1": {"level"}, "column_q4": {"level"}, "column_q1_east": {"level", "rank"}}
        for mk in (column_q1, column_q4, column_q1_east):
            req, names = mk()
            picks = ["rank", "movers", "level", "map"] if "points" in req else ["rank", "movers", "level"]
            composed = FN.compose({**req, "picks": picks})   # the facts as layer 1 works them out (the east fixture's points draw no map)
            _, facts = ledger(req, composed, names)
            v = lambda k: facts[k]["v"]
            two = set()
            for s_ in composed["sections"]:
                said = [x for x in s_.get("so", "").split("。") if x]
                self.assertLessEqual(len(said), 2, (mk.__name__, s_["id"]))
                if len(said) < 2: continue
                two.add(s_["id"])
                self.assertFalse(keys(said[1]) & (keys(said[0]) | keys(s_["title"])), (mk.__name__, s_["id"], said))   # a number not said already
                self.assertNotRegex(re.sub(r"\{[^}]*\}", "", said[1]), r"[0-9]")   # no digit of its own
            self.assertEqual(two, want[mk.__name__], mk.__name__)
            f = composed["facts"]
            gd = abs(v("col_gap") - v("so_lv_g0"))
            self.assertAlmostEqual(v("so_lv_gd"), gd)
            sec = {s_["id"]: s_ for s_ in composed["sections"]}
            self.assertIn("拉大" if v("col_gap") > v("so_lv_g0") else "缩小", sec["level"]["so"])
            if FN.setpiece_readings(composed)[0] == "rank" or sec["rank"]["layer"] == "tier_map_open":   # the set-piece map, or (12-04) the tier map that opens the page in its place: the rank's line is the map's
                self.assertNotIn("so_rk_d2", f); self.assertNotIn("so_rk_k", f)
                # the opener's line still sets the top tier against the bottom tier as a ledger fact (the same sentence the set-piece map's section printed)
                self.assertRegex(sec["rank"]["so"], r"\{(so_mp_k|mx)\}")
                if "so_mp_k" in sec["rank"]["so"]: self.assertEqual(f["so_mp_k"]["op"], "times")
            elif "cp_k" not in f:   # (12-01) the caption sets no multiple (the page headline's subject is no end of the tally, findings
                # page_findings): the rank's line sets the highest over the mean, and the highest against the second
                ar = at_rank(req); hi = max(ar, key=lambda c_: (ar[c_], c_))
                nxt = sorted((c_ for c_ in ar if c_ != hi), key=lambda c_: -ar[c_])[0]
                lo_ = min(ar, key=lambda c_: (ar[c_], c_))   # (12-04) the highest over the lowest, the page's own ends: a simple mean is off a ranking page's axis
                self.assertEqual((f["so_rk_k"]["a"], f["so_rk_k"]["b"]), (f"r_{hi.lower()}", f"r_{lo_.lower()}"))
                if "rank" in two:
                    self.assertEqual((f["so_rk_d2"]["a"], f["so_rk_d2"]["b"]), (f"r_{hi.lower()}", f"r_{nxt.lower()}"))
            else:   # a rank bar: the mean over the lowest (the caption set the highest over the mean), and the highest against the second
                lo = re.findall(r"\{name\.(\w+)\}", sec["rank"]["title"])[1]
                nxt = sorted((c_ for c_ in at_rank(req) if c_ != lo), key=lambda c_: at_rank(req)[c_])[0]
                self.assertEqual((f["so_rk_k"]["a"], f["so_rk_k"]["b"]), ("lv1", f"r_{lo.lower()}"))
                if "rank" in two:
                    self.assertEqual((f["so_rk_d2"]["a"], f["so_rk_d2"]["b"]), (f"r_{nxt.lower()}", f"r_{lo.lower()}"))
                    self.assertIn("倒数第二", sec["rank"]["so"])
                else:
                    self.assertNotIn("so_rk_d2", f)
                (top,) = [n for n in composed["leaves"]["rankbar"]["end_notes"] if n["code"] == re.findall(r"\{name\.(\w+)\}", sec["rank"]["title"])[0]]
                kt = [x["src"][5:] for x in top["text"] if "src" in x][0]
                self.assertEqual(f[kt]["a"], f"r_{top['code'].lower()}"); self.assertGreater(v(kt), 0)
            self.assertEqual(f["mv_do"]["op"], "minus")
            if mk is column_q1_east:
                self.assertEqual(f["so_mp_ud"], {"op": "minus", "a": "so_mp_u", "b": "so_mp_l", "fmt": FN.Req(req).change})
                self.assertGreater(v("so_mp_ud"), 0)
                self.assertIn("东半边", sec["rank"]["so"])
            # (12-04) the lead no longer sets the two means against the highest-over-lowest multiple (it gives the first section's finding sentence):
            # it declares no dek_x and prints neither mean
            self.assertNotIn("dek_x", composed["dek"], mk.__name__); self.assertNotIn("dek_x", composed["facts"], mk.__name__)
            self.assertFalse(keys(composed["dek"]) & {"lv0", "lv1"}, mk.__name__)

    def test_the_line_says_a_multiple_where_the_numbers_bear_one_else_the_two_side_by_side(self):
        """q1 (the mean moved by 8.7 points): a multiple in every section; q4's shape (the mean moved by a number that prints with one place): the
        rank (the top over a mean that prints with two places) a multiple; a largest mover that went the other way from the far end says so (the word for "yet").
        (11-28) Where the level bars' line and the dots' end notes already set the members' gap and the largest change against the mean's
        change, the level's line says the later mean as a multiple of the earlier and the movers' line the largest change against the far end's."""
        def lines(mk):
            req, _ = mk()
            c = FN.compose({**req, "picks": ["rank", "movers", "level"]})
            return {s_["id"]: s_.get("so", "") for s_ in c["sections"]}, c["facts"]
        q1, f1 = lines(column_q1)
        self.assertTrue(all("倍" in q1[i] for i in ("level", "rank", "movers")), q1)
        self.assertEqual((f1["so_lv_m"]["a"], f1["so_lv_m"]["b"]), ("lv1", "lv0"))                       # the later mean over the earlier
        # the rank's section is the set-piece map (SetPieceColumn): its line is the map's, the top class's mean over the bottom class's
        self.assertEqual(ungrouped(f1["so_mp_k"]), {"op": "times", "a": "so_mp_hi", "b": "so_mp_lo", "fmt": "times"})
        self.assertIn("{so_mp_k}", q1["rank"]); self.assertNotIn("so_rk_k", f1)
        self.assertEqual((f1["so_mv_o"]["a"], f1["so_mv_o"]["b"]), ("mv_dbig", "mv_do"))                  # the largest mover's change over the far end's
        q4, f4 = lines(column_q4)
        self.assertIn("{so_lv_m}", q4["level"]); self.assertNotIn("{col_gap}", q4["level"].split("。")[0])
        self.assertNotIn("倍", q4["movers"]); self.assertNotIn("so_lv_k", f4); self.assertIn("倍", q4["rank"])
        fell, ff = lines(column_q1_one_fell)
        self.assertIn("却升了", fell["movers"]); self.assertNotIn("so_mv_k", ff)
        self.assertEqual((ff["so_mv_d"]["a"], ff["so_mv_d"]["b"])[0][:5], "mv_a_")                          # a fall's size: the first value less the last

    def test_the_reading_text_stands_under_the_picture_inside_its_section(self):
        for mk, picks, ids in self.SHAPES[:2]:
            req, names = mk()
            composed, _, _, page_html = Findings._page(self, req, names, picks)
            for sid, body in self.sections(page_html).items():
                if 'data-part="how_to_read"' in body and '<p class="how"' not in body: continue   # the leaf's own reading line, at its legend (next test)
                sec_h = float(re.search(r'data-id="%s"[^>]*height:([\d.]+)px' % sid, page_html)[1])
                fig = re.search(r'<div class="fig pub-visual"[^>]*style="left:([\d.]+)px;top:([\d.]+)px"><svg[^>]* width="([\d.]+)" height="([\d.]+)"', body)
                how = re.search(r'<p class="how" data-part="how_to_read" style="left:([\d.]+)px;top:([\d.]+)px;width:([\d.]+)px">(.*?)</p>', body, re.S)
                self.assertTrue(fig and how, (mk.__name__, sid))
                self.assertEqual(float(how[1]), float(fig[1]), (mk.__name__, sid))                        # at the picture's left edge
                self.assertGreaterEqual(float(how[2]), float(fig[2]) + float(fig[4]), (mk.__name__, sid))  # under the picture
                lines = story.count_lines(story.plain(how[4]), story.AID_SIZE, float(how[3]))
                self.assertLessEqual(float(how[2]) + lines * story.AID_LH, sec_h + 1e-6, (mk.__name__, sid))   # inside the section's box
                self.assertNotIn(how[4], re.search(r'<div class="col"[^>]*>(.*?)</div>', body, re.S)[1])  # no longer over it
            self.assertRegex(story.CSS, r"\.story \.how\{position:absolute;margin:0;font:400 14px/1\.6 var\(--sans\);color:var\(--t-sec\)\}")

    def test_one_so_what_line_and_one_reading_line_a_section_each_thing_said_once(self):
        """A reviewer read the column's notes as describing how each chart is drawn: every section now holds exactly one "so what" line and one
        reading line, at most about 90 characters, in the chart's legend (marked how_to_read: the dumbbell's, and the level's, the map's and the
        rank's from their data's "how"), and a judge read a line under the picture as a note with no "so what": the page prints no p.how;
        no leaf prints a footnote of its own; a reading line repeats no class range the map's legend row or the rank's cut labels print."""
        under, span, up = (FN.WD.WORDS[k] for k in ("map.class.under", "map.class.span", "map.class.up"))
        for mk, picks, ids in self.SHAPES:
            req, names = mk()
            composed, _, bodies, page_html = Findings._page(self, req, names, picks)
            for leaf, d in composed["leaves"].items(): self.assertNotIn("footnote", d, (mk.__name__, leaf))
            for sid, body in self.sections(page_html).items():
                self.assertLessEqual(len(re.findall(r'data-part="so_what"', body)), 1, (mk.__name__, sid))   # (12-05, 68) or none where the lead or the h1 says it word for word
                reads = re.findall(r'<p class="how" data-part="how_to_read"[^>]*>(.*?)</p>', body, re.S) + re.findall(r'<g data-part="how_to_read">(.*?)</g>', body, re.S)
                self.assertEqual(len(reads), 1, (mk.__name__, sid))
                # a legend's reading line: its words with no entry stand over the picture as html spans of the same part
                spans = "".join(re.findall(r'<span data-part="how_to_read"[^>]*>(.*?)</span>', body, re.S))
                line = re.sub(r"<[^>]+>", "", reads[0] + spans)
                if '<p class="how"' not in body and sid != "movers": line = line.replace(FN.WD.WORDS["chart.how.tag"], "", 1)
                self.assertLessEqual(len(line), 90, (mk.__name__, sid, line))
                self.assertNotRegex(reads[0], r'data-src="fact:[a-z0-9_]+\.tick', (mk.__name__, sid))   # no class bound: the legend and the cut labels say them
                for w in (under, up): self.assertNotIn(w, line, (mk.__name__, sid))
                # no footnote line: the one italic is the unit beside the chart's name, and the line a zoomed dots picture says its rows with
                zoomed = sid == "movers" and "omit" in composed["leaves"]["change_dots"]
                index = sid == "members" and "index" in composed["leaves"]["small_multiples"]   # and the small multiples' index words (an index from the first year)
                self.assertLessEqual(len(re.findall(r'font-style[:=]"?italic', body)), 1 + zoomed + index, (mk.__name__, sid))
            for sid, body in self.sections(page_html).items(): self.assertNotIn('<p class="how"', body, (mk.__name__, sid))
            self.assertRegex(story.CSS, r"\.story\.column \.col p\.so b\.n\{color:var\(--t-title\)\}")     # the line's numbers in ink: the accent stays the headline's

    def test_the_laid_out_pages_with_the_lines_pass_the_bake_checks(self):
        if not bake.chrome(): self.skipTest("no Chrome or Chromium to lay the page out in")
        for mk, picks, _ in self.SHAPES[:2]:
            req, names = mk()
            got = bake.bake({"html": Findings._page(self, req, names, picks)[3], "ready": "", "width": 1140})
            self.assertNotIn("error", got, (mk.__name__, got.get("error")))
            self.assertGreaterEqual(got["type"]["min_contrast_body"], 4.5, mk.__name__)
            self.assertEqual(type_faults(got["type"]), [], mk.__name__)


class DisplayGroupsOnArcs(unittest.TestCase):
    """findings with_groups on two more shapes, whole values in tonnes (every mean and change of them whole too): a ranking and level page
    (twelve economies, the single column: level, rank, movers) and a change page (six economies, the arcs: ends and spread). Each display
    group prints at one width, a whole group with no places (no 1,460,000.0), and a group a picture prints never takes the ten-thousand word (the composition
    pages of scripts/test_parts_story.py DisplayGroups print one in ten-thousands)."""

    @staticmethod
    def shape(ends, picks, times):
        big = {c: (round(a * times), round(b * times)) for c, (a, b) in ends.items()}
        req = linear_request("EN.T", "country", big, 2016, 2024, text=True)
        req["fmts"] = {**req["fmts"], "value": "val"}
        req["fmt_defs"] = {**FMT_DEFS, "val": {"scale": 1, "dec": 1, "suffix": " 吨"}}
        req["words"] = {"measure": "排放", "unit": "吨"}
        return req, picks

    def test_two_shapes_print_each_group_at_one_width(self):
        from unittest import mock
        wide = 0
        for name, (req, picks) in {"rank_level": self.shape(WB12, ["rank", "movers"], 1.2e4),
                                   "change": self.shape({c: (a, a + 8 * p) for c, (a, p) in WB.items()}, ["ends", "spread"], 6e3)}.items():
            with self.subTest(shape=name), mock.patch.dict(FMT_DEFS, req["fmt_defs"]):
                composed, facts, _, html = Findings._page(self, req, {**WB12_NAMES, **WB_NAMES}, picks)
                rows = ledger(req, composed, {**WB12_NAMES, **WB_NAMES})[0]
                widths, in_svg = printed_widths(composed, html, rows)
                self.assertTrue(widths, name)
                for gid, got in widths.items():
                    self.assertEqual(len({p for _, p, _ in got}), 1, (name, gid, got))
                self.assertFalse([d for d in in_svg if any(composed["facts"][d].get(f, {}).get("big") for f, _, _ in GROUP_SIDES)], name)
                self.assertEqual(units_bound(html, rows, composed["facts"]), {}, name)   # one unit a fact
                wide += len(re.findall(r'data-src="fact:[^"]+\.[wp]u?"', html))
                # every value fact the page prints is whole here: none prints a place
                vals = {(f, q[f]["id"]) for q in composed["facts"].values() for f, _, _ in GROUP_SIDES if f in q and q["fmt"] == "val"}
                self.assertFalse([(gid, got) for gid, got in widths.items() if gid in vals and any(p for _, p, _ in got)], name)
        self.assertGreater(wide, 0, "no number printed at a group's width")


def sides_kept(test, html, what):
    """Each width part on the page is printed by its own side (next_facts GROUP_SIDES): no picture (an svg) prints a words' part
    (.w, .wu), no sentence (a headline, a dek, a section's title or words; a picture's hidden description is the picture's) a picture's
    (.p, .pu)."""
    svgs = "".join(re.findall(r"<svg\b.*?</svg>", html, re.S))
    words = "".join(m[0] for m in re.finditer(r"<(h1|h2|p)\b(?![^>]*\bhidden\b)[^>]*>.*?</\1>", html, re.S))
    test.assertFalse(re.findall(r'data-src="fact:[^"]+\.wu?"', svgs), what)
    test.assertFalse(re.findall(r'data-src="fact:[^"]+\.pu?"', words), what)


class WordsApartFromPictures(unittest.TestCase):
    """findings with_groups keeps the words and the pictures apart (next_facts GROUP_SIDES): a sentence's numbers are one display group
    of the words, a picture's one of the pictures, and a fact both print has a group on each: the headline prints the words' part of its
    number, the picture beside it its own (one width a group on each side), and each fact keeps one unit on the page (units_bound). Two shapes: a ranking and level page with one member's value not whole (twelve economies, the single column) and
    a change page (six economies, the arcs: ends and spread)."""

    def test_a_headline_and_its_picture_print_their_own_parts(self):
        from unittest import mock
        req, picks = DisplayGroupsOnArcs.shape(WB12, ["rank", "movers"], 1.2e4)
        for r in req["rows"]:   # South Africa's last value is not whole: the bars print one place each
            if r["dims"]["country"] == "ZAF" and str(r["time"]) == "2024": r["value"] = f"{float(r['value']) + 0.37:.2f}"
        names = {**WB12_NAMES, **WB_NAMES}
        with mock.patch.dict(FMT_DEFS, req["fmt_defs"]):
            composed, facts, _, html = Findings._page(self, req, names, picks)
            rows = ledger(req, composed, names)[0]
        f = composed["facts"]
        # the headline's highest is the picture's too: a group on each side, never one group
        self.assertIn("{r_aus}", composed["title"])
        self.assertTrue(f["r_aus"]["group"]["id"].startswith("g") and f["r_aus"]["leaf_group"]["id"].startswith("p"), f["r_aus"])
        self.assertNotIn("group", f["r_zaf"])   # South Africa stands in the bars alone
        led = {r_["src"]: r_["text"] for r_ in rows if "text" in r_}
        self.assertEqual((led.get("fact:r_aus.w"), led.get("fact:r_aus.p")), ("174,000", "174,000"))   # the bars' group holds 80,400.4, under 174,000
        h1 = re.search(r"<h1\b.*?</h1>", html, re.S)[0]
        self.assertIn('data-src="fact:r_aus.w">174,000<', h1)
        self.assertIn('data-src="fact:r_aus.p">174,000<', "".join(re.findall(r"<svg\b.*?</svg>", html, re.S)))
        sides_kept(self, html, "rank_level")
        widths, _ = printed_widths(composed, html, rows)
        for gid, got in widths.items(): self.assertEqual(len({p for _, p, _ in got}), 1, (gid, got))
        self.assertEqual(units_bound(html, rows, composed["facts"]), {})

    def test_two_shapes_keep_the_sides_apart(self):
        from unittest import mock
        for name, (req, picks) in {"rank_level": DisplayGroupsOnArcs.shape(WB12, ["rank", "movers"], 1.2e4),
                                   "change": DisplayGroupsOnArcs.shape({c: (a, a + 8 * p) for c, (a, p) in WB.items()}, ["ends", "spread"], 6e3)}.items():
            with self.subTest(shape=name), mock.patch.dict(FMT_DEFS, req["fmt_defs"]):
                composed, facts, _, html = Findings._page(self, req, {**WB12_NAMES, **WB_NAMES}, picks)
                sides_kept(self, html, name)
                both = [k for k, q in composed["facts"].items() if "group" in q and "leaf_group" in q]
                self.assertTrue(both, name)   # some fact is printed by the words and a picture both
                # no group of the pictures is big; a big group of the words has no member any leaf prints
                self.assertFalse([k for k, q in composed["facts"].items() if q.get("leaf_group", {}).get("big")], name)
                self.assertFalse([k for k in both if composed["facts"][k]["group"]["big"]], name)


def text_numbers(html):
    """(src, text) of each fact number the page prints as text: in a headline, a dek, a section's title or words, a note, a big number
    (a picture's hidden description is the picture's); periods and ticks left out."""
    out = []
    for m in re.finditer(r'<(h1|h2|p|li|div)\b(?![^>]*\bhidden\b)([^>]*)>(.*?)</\1>', html, re.S):
        if m[1] == "li" and 'class="note"' not in m[2] or m[1] == "div" and 'class="bv"' not in m[2]: continue
        out += [(s_, t) for s_, t in re.findall(r'data-src="(fact:[^"]+)">([^<]*)<', m[3]) if not re.search(r"\.(t|t\.[ymh]|tick\d+)$", s_)]
    return out


def picture_numbers(html):
    """(src, text) of each fact number the pictures print (an svg, its hidden description); periods and ticks left out."""
    pics = "".join(m[0] for m in re.finditer(r"<svg\b.*?</svg>|<p [^>]*\bhidden\b[^>]*>.*?</p>", html, re.S))
    return [(s_, t) for s_, t in re.findall(r'data-src="(fact:[^"]+)">([^<]*)<', pics) if not re.search(r"\.(t|t\.[ymh]|tick\d+)$", s_)]


def no_false_precision(test, html, what):
    """next_facts WHOLE_FROM on a page: no number the text or a picture prints at 100 or more has places, none under 100 more than
    FEW_PLACES (a display part .r has fewer places than its format's: three significant digits)."""
    off = []
    for src, text in text_numbers(html) + picture_numbers(html):
        m = re.match(r"-?([0-9,]+)(?:\.([0-9]+))?", text)
        if not m: continue
        places = len(m[2] or "")
        if (abs(float(m[0].replace(",", ""))) >= WHOLE_FROM and places) or places > FEW_PLACES: off.append((src, text))
    test.assertEqual(off, [], what)
    return len(text_numbers(html))


class TextNoFalsePrecision(unittest.TestCase):
    """The words and the pictures print no false precision (next_facts WHOLE_FROM, FEW_PLACES, mirrored in width_rows): a display group
    whose largest number is 100 or more prints whole, one under 100 at one place at most, and every number of it at that one width. A
    ranking page in tonnes with no whole value (the headline and the bars 174,000, not 174,000.4), a ranking/level page of one-place
    percents (under 100: their place kept, a whole group none) and a change page."""

    def test_three_shapes(self):
        from unittest import mock
        wb_req, wb_picks = DisplayGroupsOnArcs.shape(WB12, ["rank", "movers"], 1.2e4)
        for r in wb_req["rows"]: r["value"] = f"{float(r['value']) + 0.37:.2f}"   # no value whole
        ch_req, ch_picks = DisplayGroupsOnArcs.shape({c: (a, a + 8 * p) for c, (a, p) in WB.items()}, ["ends", "spread"], 6e3)
        wb_names = {**WB12_NAMES, **WB_NAMES}
        for name, (req, names, picks) in {"wb_rank": (wb_req, wb_names, wb_picks), "eu_level": (*eu_percent_shape(), ["rank", "level", "map"]),
                                          "wb_change": (ch_req, wb_names, ch_picks)}.items():
            with self.subTest(shape=name), mock.patch.dict(FMT_DEFS, req["fmt_defs"]):
                composed, facts, _, html = Findings._page(self, req, names, picks)
                rows = ledger(req, composed, names)[0]
                self.assertGreater(no_false_precision(self, html, name), 0, name)
                widths, _ = printed_widths(composed, html, rows)
                for gid, got in widths.items(): self.assertEqual(len({p for _, p, _ in got}), 1, (name, gid, got))
                self.assertEqual(units_bound(html, rows, composed["facts"]), {}, name)
                sides_kept(self, html, name)
                if name == "wb_rank":
                    h1 = re.search(r"<h1\b.*?</h1>", html, re.S)[0]
                    self.assertIn('data-src="fact:r_aus.w">174,000<', h1)
                    self.assertIn('data-src="fact:r_aus.p">174,000<', "".join(re.findall(r"<svg\b.*?</svg>", html, re.S)))
                if name == "eu_level":   # percents under 100 keep their one place in the text: 65.8%, not 66%
                    self.assertTrue([t for _, t in text_numbers(html) if re.fullmatch(r"\d+\.\d", t)], name)


def sums_kept(test, composed, rows, what):
    """Each plus or minus a display group prints with both its operands in the group, at no places, still adds up as printed (next_facts
    adds_up); returns how many it read."""
    led = {r["src"]: r["text"] for r in rows if "text" in r}
    num = lambda t: float(t.replace(",", "")) if t is not None and re.fullmatch(r"-?[0-9,]+", t) else None
    seen = 0
    for k, q in composed["facts"].items():
        if not isinstance(q, dict) or q.get("op") not in ("plus", "minus"): continue
        for field, bare, _ in GROUP_SIDES:
            ids = {x: (composed["facts"].get(x) or {}).get(field, {}).get("id") for x in (k, q["a"], q["b"])}
            if ids[k] is None or len(set(ids.values())) != 1: continue
            r, a, b = (num(led.get(f"fact:{x}{bare}")) for x in (k, q["a"], q["b"]))
            if None in (r, a, b): continue
            seen += 1
            test.assertEqual(a + b if q["op"] == "plus" else b + r, r if q["op"] == "plus" else a, (what, k, field))
    return seen


class SumsAddUp(unittest.TestCase):
    """A group whose parts printed whole would not make its total keeps its place (next_facts adds_up, mirrored here): 120.4 and 130.4
    beside their sum 250.8 print at their place, 120.2 and 130.2 beside 250.4 whole; a whole less its top keeps its place where the two
    printed whole would not make it. On a tonnes ranking page (each gap a minus of two values) and a change page every sum the page's
    groups print whole adds up."""

    def test_the_mirror(self):
        d = {"scale": 1, "dec": 1, "suffix": " 吨"}
        decl = lambda: {"a": {"table": "t", "time": "2024", "filter": {"s": "A"}, "fmt": "v", "group": {"id": "g1", "big": False}},
                        "b": {"table": "t", "time": "2024", "filter": {"s": "B"}, "fmt": "v", "group": {"id": "g1", "big": False}},
                        "ab": {"table": "t", "time": "2024", "filter": {"s": ["A", "B"]}, "fmt": "v", "group": {"id": "g1", "big": False}},
                        "top": {"table": "t", "time": "2024", "filter": {"s": "C"}, "fmt": "v", "leaf_group": {"id": "g2", "big": False}},
                        "all": {"table": "t", "time": "2024", "filter": {"s": ["C", "D"]}, "fmt": "v", "leaf_group": {"id": "g2", "big": False}},
                        "rest": {"op": "minus", "a": "all", "b": "top", "fmt": "v", "leaf_group": {"id": "g2", "big": False}}}
        vals = lambda a, b: {"a": {"v": a, "fmt": "v"}, "b": {"v": b, "fmt": "v"}, "ab": {"v": a + b, "fmt": "v"},
                             "top": {"v": 776.6, "fmt": "v"}, "all": {"v": 987.2, "fmt": "v"}, "rest": {"v": 987.2 - 776.6, "fmt": "v"}}
        self.assertEqual(width_rows(decl(), vals(120.4, 130.4), lambda f: d), [])
        got = {r["src"]: r["text"] for r in width_rows(decl(), vals(120.2, 130.2), lambda f: d)}
        self.assertEqual((got.get("fact:a.w"), got.get("fact:b.w"), got.get("fact:ab.wu")), ("120", "130", "250 吨"))
        self.assertNotIn("fact:rest.p", got)
        # a family's members are parts; an aggregate row of one code is no sum of them
        g = {"group": {"id": "g1", "big": False}}
        fam = lambda tot: {"fam": {"table": "t", "time": "2024", "filter": {"s": ["A", "B"]}, "each": "s", "fmt": "v", **g},
                           "tot": {"table": "t", "time": "2024", "filter": {"s": tot}, "fmt": "v", **g}}
        fv = lambda a, b, t: {"fam.A": {"v": a, "fmt": "v"}, "fam.B": {"v": b, "fmt": "v"}, "tot": {"v": t, "fmt": "v"}}
        self.assertEqual(width_rows(fam(["A", "B"]), fv(120.4, 130.4, 250.8), lambda f: d), [])
        got = {r["src"]: r["text"] for r in width_rows(fam(["A", "B"]), fv(120.2, 130.2, 250.4), lambda f: d)}
        self.assertEqual((got.get("fact:fam.A.w"), got.get("fact:tot.wu")), ("120", "250 吨"))
        got = {r["src"]: r["text"] for r in width_rows(fam("EU27_2020"), fv(120.4, 130.4, 251.0), lambda f: d)}
        self.assertEqual((got.get("fact:fam.A.w"), got.get("fact:fam.B.w"), got.get("fact:tot.w")), ("120", "130", "251"))
        got = {r["src"]: r["text"] for r in width_rows(fam(["A", "B", "TOTAL"]), fv(120.4, 130.4, 250.8), lambda f: d)}
        self.assertEqual(got.get("fact:tot.w"), "251")   # a list holding a total row is no sum of the members
        # a second shape: countries of a World Bank series (two filter dimensions), a group's total over them in the pictures
        lg = {"leaf_group": {"id": "p1", "big": False}}
        wb = {"cty": {"table": "EN.T", "time": "2024", "filter": {"country": ["USA", "CHN"], "series": "X"}, "each": "country", "fmt": "v", **lg},
              "two": {"table": "EN.T", "time": "2024", "filter": {"country": ["USA", "CHN"], "series": "X"}, "fmt": "v", **lg}}
        wv = lambda a, b: {"cty.USA": {"v": a, "fmt": "v"}, "cty.CHN": {"v": b, "fmt": "v"}, "two": {"v": a + b, "fmt": "v"}}
        self.assertEqual(width_rows(wb, wv(1250.4, 2300.4), lambda f: d), [])   # 1,250 + 2,300 is not 3,551
        got = {r["src"]: r["text"] for r in width_rows(wb, wv(1250.2, 2300.2), lambda f: d)}
        self.assertEqual((got.get("fact:cty.USA.p"), got.get("fact:cty.CHN.p"), got.get("fact:two.pu")), ("1,250", "2,300", "3,550 吨"))

    def test_two_shapes_keep_their_sums(self):
        from unittest import mock
        seen = 0
        for name, (req, picks) in {"rank_level": DisplayGroupsOnArcs.shape(WB12, ["rank", "movers"], 1.2e4),
                                   "change": DisplayGroupsOnArcs.shape({c: (a, a + 8 * p) for c, (a, p) in WB.items()}, ["ends", "spread"], 6e3)}.items():
            for r in req["rows"]: r["value"] = f"{float(r['value']) + 0.37:.2f}"   # no value whole: the groups print whole by their size
            with self.subTest(shape=name), mock.patch.dict(FMT_DEFS, req["fmt_defs"]):
                composed = FN.compose({**req, "picks": picks})
                seen += sums_kept(self, composed, ledger(req, composed, {**WB12_NAMES, **WB_NAMES})[0], name)
        self.assertGreater(seen, 0, "no sum printed whole")


def one_form(test, html, what):
    """One fact, one written form (story.py's one fact, one writing, across a fact's entries): every number a fact prints on the page (its
    text, bare number and width parts on either side) is the same number as written; a display part (.r, three significant digits) is
    left out. Returns how many facts the words and a picture both print."""
    forms, sides = {}, {}
    for src, text in re.findall(r'data-src="fact:([^"]+)">([^<]*)<', html):
        if re.search(r"\.(t|t\.[ymh]|tick\d+|r)$", src): continue
        m = re.fullmatch(r"(.+?)(\.wu|\.w|\.pu|\.p|\.n)?", src)
        num = re.match(r"-?[0-9,]+(?:\.[0-9]+)?", text)
        if not num: continue
        forms.setdefault(m[1], set()).add(num[0])
        if m[2]: sides.setdefault(m[1], set()).add(m[2][:2])
    test.assertEqual({k: v for k, v in forms.items() if len(v) > 1}, {}, what)
    return sum(1 for s_ in sides.values() if s_ == {".w", ".p"})


class OneFactOneForm(unittest.TestCase):
    """A fact the words and a picture both print prints one way (next_facts width_parts: the larger of its two groups' places, and every
    fact of both groups with it): on a ranking page whose bars hold a value under 100 beside the headline's, a ranking/level page of
    one-place percents and a change page, no fact prints as two numbers."""

    def test_three_shapes(self):
        from unittest import mock
        wb_req, wb_picks = DisplayGroupsOnArcs.shape(WB12, ["rank", "movers"], 1.2e4)
        ch_req, ch_picks = DisplayGroupsOnArcs.shape({c: (a, a + 8 * p) for c, (a, p) in WB.items()}, ["ends", "spread"], 6e3)
        for req in (wb_req, ch_req):
            for r in req["rows"]: r["value"] = f"{float(r['value']) + 0.37:.2f}"
        names = {**WB12_NAMES, **WB_NAMES}
        both = 0
        for name, (req, nm, picks) in {"wb_rank": (wb_req, names, wb_picks), "eu_level": (*eu_percent_shape(), ["rank", "level", "map"]),
                                       "wb_change": (ch_req, names, ch_picks)}.items():
            with self.subTest(shape=name), mock.patch.dict(FMT_DEFS, req["fmt_defs"]):
                composed, facts, _, html = Findings._page(self, req, nm, picks)
                both += one_form(self, html, name)
        self.assertGreater(both, 0, "no fact printed by the words and a picture both at a width part")

    def test_the_mirror_links_the_two_sides(self):
        d = {"scale": 1, "dec": 1, "suffix": " 吨"}
        q = lambda c, **g: {"table": "t", "time": "2024", "filter": {"s": c}, "fmt": "v", **{f: {"id": i, "big": False} for f, i in g.items()}}
        decl = {"a": q("A", group="g1", leaf_group="g1"), "b": q("B", group="g1"), "c": q("C", leaf_group="g1"),
                "d": q("D", group="g2"), "e": q("E", group="g2")}
        vals = {k: {"v": v, "fmt": "v"} for k, v in {"a": 12.4, "b": 648308.0, "c": 3.27, "d": 64.8, "e": 1250.0}.items()}
        got = {r["src"]: r["text"] for r in width_rows(decl, vals, lambda f: d)}
        self.assertEqual(got, {"fact:d.w": "65", "fact:d.wu": "65 吨", "fact:e.w": "1,250", "fact:e.wu": "1,250 吨"})


def eu_percent_shape():
    """The twenty-seven members' renewable shares as a scaled percent format of one place ("pc", as the real ranking pages give it)."""
    req, names = eu27_plain("", whole=True)
    req["fmts"] = {**req["fmts"], "value": "pc"}
    req["fmt_defs"] = {**FMT_DEFS, "pc": {"scale": 1, "dec": 1, "suffix": "%"}}
    return req, names


class TicksAtTheirStep(unittest.TestCase):
    """next_facts ticks print at the places their step needs (the mirror tick_texts): an axis of a one-place percent stepping by 20 or 5
    prints 20, 40 (not 20.0, 40.0), one stepping by 0.5 prints one place on every tick; on a ranking/level page of percents and on a
    change page in tonnes every tick the page prints reads back as its value at one width an axis."""

    def test_the_mirror(self):
        one = {"scale": 1, "dec": 1}
        self.assertEqual(tick_texts(65.8, one), ["20", "40", "60", "80"])
        self.assertEqual(tick_texts(27.2, one), ["5", "10", "15", "20", "25", "30"])
        self.assertEqual(tick_texts(2.6, one), ["0.5", "1.0", "1.5", "2.0", "2.5", "3.0"])
        self.assertEqual(tick_texts(0.3, one), ["0.1", "0.2", "0.3"])
        self.assertEqual(tick_texts(347812.0, one), ["100,000", "200,000", "300,000", "400,000"])
        self.assertEqual(tick_texts(0.16, {"scale": 1, "dec": 2}), ["0.05", "0.10", "0.15", "0.20"])

    def test_two_shapes_print_their_ticks_at_their_step(self):
        from unittest import mock
        wb_req, wb_picks = DisplayGroupsOnArcs.shape(WB12, ["rank", "movers"], 1.2e4)
        for name, (req, names, picks) in {"eu_level": (*eu_percent_shape(), ["rank", "level", "map"]),
                                          "wb_rank": (wb_req, {**WB12_NAMES, **WB_NAMES}, wb_picks)}.items():
            with self.subTest(shape=name), mock.patch.dict(FMT_DEFS, req["fmt_defs"]):
                composed, facts, _, html = Findings._page(self, req, names, picks)
                ticks = re.findall(r'data-src="fact:([^"]+)\.tick\d+">([^<]*)<', html)
                self.assertTrue(ticks, name)
                self.assertFalse([t for t in ticks if t[1].endswith(".0")], name)   # every axis here steps by 1 or more
                by_axis = {}
                for k, t in ticks: by_axis.setdefault(k, set()).add(len(t.partition(".")[2]))
                self.assertTrue(all(len(p) == 1 for p in by_axis.values()), by_axis)   # one width an axis


class OneDataRowOneWay(unittest.TestCase):
    """findings with_groups: a group of the words whose fact reads the data row a picture prints under another key (a movers headline's
    {mv_a_de} over the picture's a_de, one country's value at one year) is not big: it prints the row as the picture does, never in ten-thousands
    beside the picture's raw number (next_ledger check_units_bound refuses one row in two units). A family's member the picture prints
    (lv.<code>) is the same row as a single value at that code. The control: the picture draws another member's row, and the group
    stays big. Two shapes: the Eurostat one (a fixed dimension beside geo) and the World Bank one (country alone)."""

    SCALE = 1e5   # every value at least 100,000 here: a big group takes the ten-thousand word

    @classmethod
    def shape(cls, mk):
        req, _ = mk()
        main = req["main"]
        rows = [{**r, "value": float(r["value"]) * cls.SCALE} for r in req["rows"] if r["table"] == main["table"]]
        codes = sorted({r["dims"][main["by"]] for r in rows if r["dims"][main["by"]] != main.get("whole")})
        years = sorted({r["time"] for r in rows})
        return main, rows, codes, (years[0], years[-1])

    @staticmethod
    def value(main, code, year):
        return {"table": main["table"], "filter": {**(main.get("filter") or {}), main["by"]: code}, "time": year, "fmt": "big"}

    def page(self, main, said, drawn, years, family=False):
        """A headline printing `said`'s values at the two years ({hw_a} to {hw_b}), a picture printing `drawn`'s (two single values,
        or a family's members at the second year)."""
        y0, y1 = years
        facts = {"hw_a": self.value(main, said, y0), "hw_b": self.value(main, said, y1)}
        if family:
            facts["lv"] = {**self.value(main, [said, drawn] if said != drawn else [drawn], y0), "each": main["by"]}
            leaf = {"rows": [{"code": drawn, "a_text": f"fact:lv.{drawn}.n"}]}
        else:
            facts.update(pa=self.value(main, drawn, y0), pb=self.value(main, drawn, y1))
            leaf = {"rows": [{"code": drawn, "a_text": "fact:pa.n", "b_text": "fact:pb.n"}]}
        return FN.with_groups({"title": "{hw_a} 到 {hw_b}", "dek": "", "end": "", "facts": facts,
                               "sections": [{"id": "s1", "layer": "movers"}], "leaves": {"movers": leaf}})["facts"]

    def test_data_row_reads_a_family_member_as_its_own_row(self):
        main, _, codes, (y0, _) = self.shape(eu_request)
        f = {"one": self.value(main, codes[0], y0), "fam": {**self.value(main, codes[:2], y0), "each": main["by"]},
             "list": self.value(main, codes[:2], y0), "sum": {**self.value(main, codes[0], y0), "op": "mean"}}
        self.assertEqual(FN.data_row(f, "one"), FN.data_row(f, f"fam.{codes[0]}"))
        self.assertNotEqual(FN.data_row(f, "one"), FN.data_row(f, f"fam.{codes[1]}"))
        self.assertEqual([FN.data_row(f, k) for k in ("fam", "list", "sum", "nope", "nope.DE")], [None] * 5)

    def test_a_words_group_whose_row_a_picture_prints_is_not_big(self):
        defs = lambda fmt: {"big": {"scale": 1, "dec": 1, "suffix": " 吉瓦时"}}[fmt]   # whole values: the group prints no place
        for mk in (eu_request, wb_request):
            main, rows, codes, years = self.shape(mk)
            c, other = codes[0], codes[-1]
            for drawn, big in ((c, False), (other, True)):
                with self.subTest(shape=mk.__name__, drawn=drawn):
                    decl = self.page(main, c, drawn, years)
                    self.assertEqual((decl["hw_a"]["group"]["big"], decl["hw_b"]["group"]["big"]), (big, big), decl)
                    self.assertNotIn("group", decl["pa"])   # the picture's side is untouched
                    self.assertFalse(decl["pa"]["leaf_group"]["big"])
                    led = {r["src"]: r["text"] for r in width_rows(decl, compute(decl, rows, codes), defs)}
                    self.assertEqual("万" in led["fact:hw_a.wu"], big, led)
                    if not big:   # the headline prints the row as the picture does: one number, one way
                        self.assertEqual(led["fact:hw_a.wu"], led["fact:hw_a.w"] + " 吉瓦时")
                        self.assertEqual(led["fact:hw_a.w"].replace(",", ""), str(round(compute(decl, rows, codes)["pa"]["v"])))
                with self.subTest(shape=mk.__name__, drawn=drawn, family=True):
                    decl = self.page(main, c, drawn, years, family=True)
                    self.assertEqual(decl["hw_a"]["group"]["big"], big, decl)

    def test_two_words_groups_over_one_row_are_neither_big(self):
        """Two groups of the words (the headline's and the dek's, declared apart: no one group) reading one data row print it raw
        both, never ten-thousands in one and raw in the other; the control's dek reads another member's row, and both groups stay big."""
        defs = lambda fmt: {"big": {"scale": 1, "dec": 1, "suffix": " 吉瓦时"}}[fmt]
        for mk in (eu_request, wb_request):
            main, rows, codes, (y0, y1) = self.shape(mk)
            c, other = codes[0], codes[-1]
            for dek_code, big in ((c, False), (other, True)):
                with self.subTest(shape=mk.__name__, dek=dek_code):
                    facts = {"hw_a": self.value(main, c, y0), "hw_b": self.value(main, c, y1),
                             "dx": {**self.value(main, dek_code, y0), "op": "value"}}   # declared apart: its own group
                    decl = FN.with_groups({"title": "{hw_a} 到 {hw_b}", "dek": "{dx}", "end": "", "facts": facts, "sections": [],
                                           "leaves": {}})["facts"]
                    self.assertNotEqual(decl["hw_a"]["group"]["id"], decl["dx"]["group"]["id"])   # two groups of the words
                    self.assertEqual((decl["hw_a"]["group"]["big"], decl["dx"]["group"]["big"]), (big, big), decl)
                    self.assertEqual(decl["hw_b"]["group"]["big"], big)   # the headline's group prints its rows one way
                    led = {r["src"]: r["text"] for r in width_rows(decl, compute(decl, rows, codes), defs)}
                    self.assertEqual(("万" in led["fact:hw_a.wu"], "万" in led["fact:dx.wu"]), (big, big), led)
                    if not big: self.assertEqual(led["fact:hw_a.wu"], led["fact:dx.wu"])   # one number, written one way

    def test_q3_movers_headline_over_its_picture(self):
        """The q3 page's shape: the headline's mv_a_de and mv_b_de, the picture's a_de and b_de (one row each pair, the same declaration
        but for the key) and a total tot_de at the later year; the headline's group prints raw, every other group as before."""
        q = lambda y, **kw: {"table": "nrg_bal_peh", "time": y, "fmt": "gwh",
                             "filter": {"freq": "A", "geo": "DE", "nrg_bal": "GEP", "siec": "TOTAL", "unit": "GWH"}, **kw}
        facts = {"mv_a_de": q("2015"), "mv_b_de": q("2024"), "a_de": q("2015"), "b_de": q("2024"), "tot_de": q("2024"),
                 "mv_a_fr": {**q("2015"), "filter": {**q("2015")["filter"], "geo": "FR"}}}
        page = {"title": "{mv_a_de} 降到 {mv_b_de}", "dek": "{mv_a_fr}", "end": "", "facts": facts, "sections": [],
                "leaves": {"movers": {"rows": [{"a_text": "fact:a_de.n", "b_text": "fact:b_de.n", "total": "fact:tot_de.n"}]}}}
        got = FN.with_groups(page)["facts"]
        self.assertFalse(got["mv_a_de"]["group"]["big"])
        self.assertFalse(got["mv_b_de"]["group"]["big"])
        self.assertTrue(got["mv_a_fr"]["group"]["big"])   # France's row is drawn nowhere


class UnitsBoundMirror(unittest.TestCase):
    """The offline mirror of next_ledger check_units_bound refuses what the check refuses (next_ledger units_bound_holds_one_unit_a_fact)."""

    def test_one_unit_a_fact(self):
        rows = [{"src": k, "text": v} for k, v in {"fact:e": "1,290,450.0 吉瓦时", "fact:e.n": "1,290,450.0", "fact:e.w": "129.0",
                                                    "fact:e.wu": "129.0 万吉瓦时", "fact:a": "45,000.0 吉瓦时", "fact:a.n": "45,000.0",
                                                    "fact:a.w": "45,000", "fact:a.wu": "45,000 吉瓦时"}.items()]
        page = lambda *srcs: "".join(f'<span data-src="{s_}">x</span>' for s_ in srcs)
        self.assertEqual(units_bound(page("fact:e.wu", "fact:e.n"), rows), {"fact:e": {"万吉瓦时": "fact:e.wu", "吉瓦时": "fact:e.n"}})
        self.assertEqual(units_bound(page("fact:e.w", "fact:e.wu", "fact:a", "fact:a.n", "fact:a.w", "fact:a.wu"), rows), {})

    def test_one_unit_a_data_row(self):
        """Two keys of one data row (a headline's fact and a picture's, or a family's member and a single value at its code) print
        one number: in ten-thousands and raw they refuse as one row; keys of two rows, or one key, in their own units pass."""
        q = lambda geo, y="2015": {"table": "nrg_bal_peh", "time": y, "fmt": "gwh", "filter": {"geo": geo, "siec": "TOTAL"}}
        decl = {"mv": q("DE"), "a": q("DE"), "b": q("DE", "2024"), "fam": {**q(["DE", "FR"]), "each": "geo"}}
        rows = [{"src": k, "text": v} for k, v in {"fact:mv": "648,308.0 吉瓦时", "fact:mv.n": "648,308.0", "fact:mv.w": "64.8",
                                                    "fact:mv.wu": "64.8 万吉瓦时", "fact:a": "648,308.0 吉瓦时", "fact:a.n": "648,308.0",
                                                    "fact:a.p": "648,308", "fact:a.pu": "648,308 吉瓦时", "fact:b": "514,009.0 吉瓦时",
                                                    "fact:b.n": "514,009.0", "fact:fam.DE": "648,308.0 吉瓦时",
                                                    "fact:fam.DE.n": "648,308.0"}.items()]
        page = lambda *srcs: "".join(f'<span data-src="{s_}">x</span>' for s_ in srcs)
        row = "row:" + str(FN.data_row(decl, "a"))
        self.assertEqual(units_bound(page("fact:mv.w", "fact:a.p"), rows, decl), {row: {"万吉瓦时": "fact:mv.w", "吉瓦时": "fact:a.p"}})
        self.assertEqual(units_bound(page("fact:mv.w", "fact:fam.DE.n"), rows, decl), {row: {"万吉瓦时": "fact:mv.w", "吉瓦时": "fact:fam.DE.n"}})
        self.assertEqual(units_bound(page("fact:mv.w", "fact:a.p"), rows), {})   # no declarations: keys alone
        self.assertEqual(units_bound(page("fact:mv.w", "fact:b.n"), rows, decl), {})   # two rows
        self.assertEqual(units_bound(page("fact:a.p", "fact:fam.DE.n", "fact:mv"), rows, decl), {})   # one row in one unit
        # one key in two units says it alone (its own line), not again as its row
        self.assertEqual(list(units_bound(page("fact:mv.w", "fact:mv.n", "fact:a.p"), rows, decl)), ["fact:mv"])


def size_lines(req, names, picks, edit=None):
    """A page_story request's line maker (`edit(composed)` may change the composed page first) and its layers, as layer 1 sends them."""
    composed = FN.compose({**req, "picks": picks})
    if edit: edit(composed)
    rows, _ = ledger(req, composed, names)
    spec = {"title": composed["title"], "kicker": "k", "dek": composed["dek"], "end": composed["end"], "source": "s", "refs": [], "facts": composed["facts"], "sections": composed["sections"],
            "tables": {t: {"id": t} for t in sorted({r["table"] for r in req["rows"]})}, "fmts": {**FMT_DEFS, "n": {"scale": 1, "dec": 0, "suffix": ""}, "time": {}},
            "hero": {"data": {}, "leaves": composed["leaves"], "style": dict(composed.get("style") or {})}}
    line = lambda **kv: json.dumps({"node": "page_story", "panel": {"w": 1140, "h": 0, "frame": None}, "rows": rows,
                                    "knobs": {"spec": spec, "labels": names}, **kv}, ensure_ascii=False)
    return line, [x["layer"] for x in composed["sections"]]


def child_in_process(lines):
    """run.main over `lines` in this process (a leaf may be stubbed in run.KINDS): its replies, one a line."""
    import contextlib, io
    from unittest import mock
    out = io.StringIO()
    with mock.patch.object(run.sys, "stdin", io.StringIO("\n".join(lines) + "\n")), contextlib.redirect_stdout(out): run.main()
    return [json.loads(x) for x in out.getvalue().splitlines()]


# a note's words run past the rank bar's picture (as a long name or a long sentence would): the leaf refuses its text out of the frame
LONG_WORDS = [{"w": "这一句注写得比整幅图还要长" * 12}]
SIZE_SHAPES = ((eu_request, ["rank", "path"]), (wb_request, ["rank", "spread"]))


class SizeLineSaysTheLeafsReason(unittest.TestCase):
    """The size line of a story page (run.story_size): a section's leaf that refuses, fails, or leaves no record of its size refuses
    the size line itself, naming its layer in the leaf's own words, with no height and no layout; layer 1 stops there (next_leaf) instead
    of drawing every layer unplaced at the origin and reporting their overlap. A page that draws still tells its size and lays out."""

    def test_a_rank_bar_note_out_of_its_picture_refuses_the_size_line_in_the_leaf_s_words(self):
        import subprocess
        def long_note(c): c["leaves"]["rankbar"]["end_notes"][0]["text"] += LONG_WORDS
        for mk, picks in SIZE_SHAPES:
            with self.subTest(shape=mk.__name__):
                line, layers = size_lines(*mk(), picks, edit=long_note)
                got = [json.loads(x) for x in subprocess.run([sys.executable, "-I", "-B", run.__file__], input="\n".join([line(phase="size"), line(layer="rankbar")]) + "\n",
                                                             capture_output=True, text=True, timeout=120, check=True).stdout.splitlines()]
                self.assertEqual(len(got), 2, got)   # the child is alive after the refusal
                self.assertEqual(list(got[0]), ["refused"], got[0])   # no w, no h: no default height told
                self.assertEqual(len(got[0]["refused"]), 1, got[0])
                # the note wraps (three lines at most); a longer one refuses in the leaf's words, which name the leaf
                self.assertRegex(got[0]["refused"][0], r"^size: rankbar: rankbar: the end note \(highest\) takes \d+ lines \d+ px wide, 3 allowed$")
                # the same reason its own layer line gives, under the size line's name
                self.assertEqual(got[1]["refused"], ["rankbar: " + got[0]["refused"][0][len("size: rankbar: "):]])

    def test_a_leaf_that_fails_or_leaves_no_record_refuses_naming_its_layer_and_the_child_answers_on(self):
        from unittest import mock
        stubs = {"KeyError": lambda f, occ: {}["rows"],
                 "no record": lambda f, occ: (real(f, occ), run.DREW.pop("rankbar"))[0]}
        want = {"KeyError": "size: rankbar: the layer failed: KeyError 'rows'", "no record": "size: rankbar: the leaf left no record of the size it drew"}
        layers_of = run.KINDS["page_story"][0]
        real = layers_of["rankbar"][0]
        for mk, picks in SIZE_SHAPES:
            line, layers = size_lines(*mk(), picks)
            other = next(n for n in layers if n not in ("rankbar", "bignums"))
            for how, stub in stubs.items():
                with self.subTest(shape=mk.__name__, how=how), mock.patch.dict(layers_of, {"rankbar": (stub, None)}):
                    got = child_in_process([line(phase="size"), line(layer=other)])
                    self.assertEqual(got[0], {"refused": [want[how]]})
                    self.assertIsNone(story.PAGE_LAYOUT)
                    self.assertTrue("svg" in got[1] or "html" in got[1], got[1])   # the next line answered

    def test_a_page_that_draws_still_tells_its_size_and_lays_it_out(self):
        for mk, picks in SIZE_SHAPES:
            with self.subTest(shape=mk.__name__):
                line, _ = size_lines(*mk(), picks)
                got = child_in_process([line(phase="size")])[0]
                self.assertEqual(set(got), {"w", "h"}, got)
                self.assertEqual(got["w"], story.PAGE_W)
                self.assertIsNotNone(story.PAGE_LAYOUT)
                self.assertEqual(got["h"], story.PAGE_LAYOUT["H"])
                self.assertNotEqual(got["h"], story.SECTION_MAX_H)


class WholeMultiples(unittest.TestCase):
    """q4 (11-29) printed "Highest: is 24.0 times Nigeria's": layer 1 prints a fact at its format's places and drops them only for a group of
    exactly whole numbers, so a ratio of 24.03 printed 24.0. A multiple that rounds to a whole number at the times format's places is
    declared in the request's whole format (same scale and suffix, no places): 24.03 prints 24, 10.0 prints 10, 1.4 keeps its place;
    layer 1 still works it out from the rows, and the ledger entry the page prints is the one the declaration gives."""
    DEFS = {"v": {"scale": 1, "dec": 1, "suffix": " 吨二氧化碳当量/人"}, "story_year": {"scale": 1, "dec": 0, "suffix": ""},
            "story_times": {"scale": 1, "dec": 1, "suffix": ""}, "story_share1": {"scale": 100, "dec": 1, "suffix": "%"}}
    REQ = {"fmts": {"value": "v", "year": "story_year", "times": "story_times"}, "fmt_defs": DEFS}

    def page(self, facts, rows, req=None):
        return FN.whole_times({**(req or self.REQ), "rows": rows}, {"facts": facts, "sections": []})["facts"]

    def test_a_ratio_of_two_values_that_rounds_whole_prints_whole(self):
        t, f = "co2", {"unit": "T"}
        rows = [row(t, f, "country", c, 2024, v) for c, v in (("USA", 14.419), ("NGA", 0.6), ("DEU", 8.4), ("FRA", 6.0), ("IND", 0.6),
                                                              ("CHN", 11.97), ("BRA", 2.0))]
        val = lambda c: {"table": t, "filter": {**f, "country": c}, "time": "2024", "fmt": "v"}
        tm = lambda a, b, **kw: {"op": "times", "a": a, "b": b, "fmt": "story_times", **kw}
        facts = {"r_usa": val("USA"), "r_nga": val("NGA"), "r_deu": val("DEU"), "r_fra": val("FRA"), "r_ind": val("IND"), "r_chn": val("CHN"),
                 "r_bra": val("BRA"),
                 "e_x": tm("r_usa", "r_nga", leaf_group={"big": False, "id": "p1"}),   # 24.03 -> 24
                 "t_lo": tm("r_usa", "r_nga"),                                          # declared alike: alike after
                 "k_14": tm("r_deu", "r_fra"),                                          # 1.4 keeps its place
                 "k_10": tm("r_fra", "r_ind"),                                          # 10.000000000000002 -> 10
                 "k_60": tm("r_chn", "r_bra"),                                          # 5.985 -> 6.0 -> 6
                 "d": {"op": "minus", "a": "r_usa", "b": "r_nga", "fmt": "v"}}
        got = self.page(facts, rows)
        self.assertEqual({k: got[k]["fmt"] for k in ("e_x", "t_lo", "k_14", "k_10", "k_60", "d")},
                         {"e_x": "story_year", "t_lo": "story_year", "k_14": "story_times", "k_10": "story_year", "k_60": "story_year", "d": "v"})
        self.assertEqual(got["e_x"]["leaf_group"], {"big": False, "id": "p1"})   # nothing else of the declaration changes
        self.assertEqual({k: v for k, v in got["e_x"].items() if k != "fmt"}, {k: v for k, v in facts["e_x"].items() if k != "fmt"})
        # what layer 1 prints from each declaration (the test's mirror of next_facts): no trailing .0, the place where it is not whole
        out = compute(got, rows, [])
        shown = {k: f"{out[k]['v'] * self.DEFS[got[k]['fmt']]['scale']:,.{self.DEFS[got[k]['fmt']]['dec']}f}" for k in ("e_x", "k_14", "k_10", "k_60")}
        self.assertEqual(shown, {"e_x": "24", "k_14": "1.4", "k_10": "10", "k_60": "6"})

    def test_a_ratio_of_shares_and_of_a_mean_rounds_the_same(self):
        t, f = "nrg", {"unit": "GWH", "geo": "DE"}
        parts = {"fossil": 60.0, "renew": 20.0, "nuclear": 47.0, "other": 30.0}
        rows = [row(t, f, "siec", c, 2024, v) for c, v in parts.items()]
        rows += [row("co2", {"unit": "T"}, "country", c, y, v) for c, y, v in (("USA", 2024, 14.0), ("A", 2024, 1.0), ("B", 2024, 2.5), ("C", 2024, 3.5))]
        ps = lambda c: {"table": t, "filter": {**f, "siec": c}, "time": "2024", "fmt": "v"}
        facts = {**{f"ps_{c}": ps(c) for c in parts},
                 "tot": {"table": t, "filter": {**f, "siec": list(parts)}, "time": "2024", "fmt": "v"},
                 **{f"sh_{c}": {"op": "share", "a": f"ps_{c}", "b": "tot", "fmt": "pct"} for c in parts},
                 "k_3": {"op": "times", "a": "sh_fossil", "b": "sh_renew", "fmt": "story_times"},          # 3.0 -> 3
                 "k_16": {"op": "times", "a": "sh_nuclear", "b": "sh_other", "fmt": "story_times"},        # 1.567 -> 1.6
                 "usa": {"table": "co2", "filter": {"unit": "T", "country": "USA"}, "time": "2024", "fmt": "v"},
                 "avg": {"op": "mean", "table": "co2", "filter": {"unit": "T", "country": ["A", "B", "C"]}, "within": "2024", "time": "2024", "fmt": "v"},
                 "k_6": {"op": "times", "a": "usa", "b": "avg", "fmt": "story_times"},                      # 14 / 2.333 = 6.0 -> 6
                 "cnt": {"op": "count", "a": {"table": "co2"}, "by": "country", "time": "2024", "fmt": "n", "below": 99},
                 "k_n": {"op": "times", "a": "usa", "b": "cnt", "fmt": "story_times"}}                     # an op not worked out here: kept
        got = self.page(facts, rows)
        self.assertEqual({k: got[k]["fmt"] for k in ("k_3", "k_16", "k_6", "k_n", "sh_fossil")},
                         {"k_3": "story_year", "k_16": "story_times", "k_6": "story_year", "k_n": "story_times", "sh_fossil": "pct"})

    def test_no_whole_format_or_a_missing_row_keeps_the_request_s_format(self):
        rows = [row("co2", {}, "country", c, 2024, v) for c, v in (("USA", 12.0), ("NGA", 0.5))]
        val = lambda c: {"table": "co2", "filter": {"country": c}, "time": "2024", "fmt": "v"}
        facts = {"a": val("USA"), "b": val("NGA"), "gone": {**val("NGA"), "time": "2023"},
                 "x": {"op": "times", "a": "a", "b": "b", "fmt": "story_times"}, "y": {"op": "times", "a": "a", "b": "gone", "fmt": "story_times"},
                 "z": {"op": "times", "a": "a", "b": "b", "fmt": "story_share1"}}   # in another format than the request's times
        got = self.page(facts, rows)
        self.assertEqual((got["x"]["fmt"], got["y"]["fmt"], got["z"]["fmt"]), ("story_year", "story_times", "story_share1"))
        defs = {k: v for k, v in self.DEFS.items() if k != "story_year"}   # no format with the times scale and suffix at no places
        self.assertEqual(self.page(facts, rows, {**self.REQ, "fmt_defs": defs})["x"]["fmt"], "story_times")
        whole_times = {**self.DEFS, "story_times": {"scale": 1, "dec": 0, "suffix": ""}}   # a times format with no places already
        self.assertEqual(self.page(facts, rows, {**self.REQ, "fmt_defs": whole_times})["x"]["fmt"], "story_times")

    def test_a_composed_page_s_multiples_print_as_their_declarations_say(self):
        """Over composed single-column pages (q4's and q1's shapes): every multiple the ledger prints in the request's times
        format is not whole at its places, and every one in the whole format is a ratio that rounds whole."""
        for mk, picks in ((column_q4, ["rank", "movers", "level"]), (column_q1, ["rank", "movers", "level"])):
            req, names = mk()
            FN.COLUMN_MEMBERS, keep = COLUMN_MEMBERS_ON, FN.COLUMN_MEMBERS
            try:
                composed = FN.compose({**req, "picks": picks})
            finally:
                FN.COLUMN_MEMBERS = keep
            rows, facts = ledger(req, composed, names)
            text = {r["src"]: r["text"] for r in rows if "text" in r}
            times = {k: d for k, d in composed["facts"].items() if d.get("op") == "times"}
            self.assertTrue(times, mk.__name__)
            for k, d in times.items():
                x = round(facts[k]["v"], 1)
                if d["fmt"] == req["fmts"]["times"]: self.assertNotEqual(x, round(x), (mk.__name__, k, text[f"fact:{k}"]))
                else: self.assertEqual((d["fmt"], text[f"fact:{k}"]), (req["fmts"]["year"], f"{x:,.0f}"), (mk.__name__, k))



def column_wb8():
    """The real q4's size: eight of WB12's economies at six years, no points (no map), the column shape."""
    req, names = column_q4()
    keep = ["USA", "CHN", "IND", "BRA", "DEU", "JPN", "FRA", "IDN"]
    req["rows"] = [r for r in req["rows"] if r["dims"]["country"] in keep]
    return req, {c: names[c] for c in keep}


@all_sections
class ChartsDoNotRepeatMembers(unittest.TestCase):
    """A page draws one chart's members in full once (11-29: q1 drew its 27 members as rank bars and again as change dots, q4 its 8; the
    reference pages draw each chart over another set or measure). The reading (findings.repeat_readings): each chart's largest overlap
    with an earlier chart, |A & B| / max(|A|, |B|), REPEAT_LINE (0.8) or more a repeat, marked in the leaf data and on the page's
    section (data-repeat). The rule: the column's change dots over members the charts before them drew draw the ends of the change order
    (zoom_ends a side: 5 of 27, 3 of 12) and the headline's first member; a set under 12 keeps its dots whole, read as a small repeat."""

    @classmethod
    def setUpClass(cls): FN.COLUMN_MEMBERS = COLUMN_MEMBERS_ON

    @classmethod
    def tearDownClass(cls):
        FN.COLUMN_MEMBERS = 10 ** 6
        FN.set_noun("geo")

    def page(self, req, picks=("rank", "movers", "level")):
        composed = FN.compose({**req, "picks": list(picks)})
        return composed, {x["id"]: x for x in FN.repeat_readings(composed, FN.page_members(req))}

    def changes(self, req, composed):
        y0, y1 = (p.split(":")[-1] for p in composed["leaves"]["change_dots"]["periods"])
        at = {(r["dims"][req["main"]["by"]], r["time"]): float(r["value"]) for r in req["rows"] if r["table"] == req["main"]["table"]}
        ms = FN.page_members(req)
        return sorted(ms, key=lambda c: (-(at[c, y1] - at[c, y0]), c))

    def test_the_reading_counts_the_larger_charts_members_the_other_draws_too(self):
        a = {f"M{i:02d}" for i in range(27)}
        self.assertEqual(FN.overlap(a, set(a)), 1.0)
        self.assertAlmostEqual(FN.overlap(set(sorted(a)[:10]), a), 10 / 27)        # a zoom of 10: not 1, as |A & B| / |A| of the subset alone would read
        self.assertEqual(FN.overlap(set(), a), 0.0)
        self.assertEqual(FN.chart_members({"rows": [{"code": "A"}, {"code": "W"}, {"code": "level"}], "ref": "W"}, {"A", "B", "level"}), {"A", "level"})
        self.assertEqual(FN.chart_members({"cells": [{"code": "A"}], "ref": {"code": "A"}}), set())     # the whole's row is no member
        self.assertEqual(FN.chart_members({"rows": [{"code": "A"}, {"code": "level"}]}, {"A"}), {"A"})   # the mean's pair is no member
        self.assertEqual([FN.zoom_ends(n) for n in (6, 8, 11, 12, 15, 16, 20, 27, 40)], [0, 0, 0, 3, 3, 4, 5, 5, 5])
        page = {"sections": [{"id": "thesis", "layer": "thesis_claims"}, {"id": "rank", "layer": "rankbar"}, {"id": "movers", "layer": "change_dots"}],
                "leaves": {"thesis_claims": {"claims": []}, "rankbar": {"rows": [{"code": c} for c in a]}, "change_dots": {"rows": [{"code": c} for c in a]}}}
        self.assertEqual([(x["id"], x["members"], x["overlap"], x["with"]) for x in FN.repeat_readings(page, a)], [("rank", 27, 0.0, None), ("movers", 27, 1.0, "rank")])
        self.assertEqual(FN.mark_repeats(page, a)["leaves"]["change_dots"]["repeat"], "whole")       # 27: a zoom would stand, so no small set
        eight = set(sorted(a)[:8]); small = {**page, "leaves": {k: {"rows": [{"code": c} for c in eight]} for k in ("rankbar", "change_dots")}}
        self.assertEqual(FN.mark_repeats(small, a)["leaves"]["change_dots"]["repeat"], "small")
        self.assertNotIn("repeat", FN.mark_repeats(small, a)["leaves"]["rankbar"])                 # the first chart repeats nothing

    def test_the_27_member_column_draws_the_ends_of_the_change_order_and_the_subject(self):
        for what, mk in (("q1", column_q1), ("one fell", column_q1_one_fell)):
            req, names = mk()
            composed, rd = self.page(req)
            dots = composed["leaves"]["change_dots"]
            codes = [r["code"] for r in dots["rows"]]
            order = self.changes(req, composed)
            subject = re.findall(r"\{name\.([A-Za-z0-9_]+)\}", thesis(composed))[0]              # the headline's first member, the rank's highest
            want = [c for c in order if c in order[:5] + order[-5:] or c == subject]
            self.assertEqual(codes, want, what)                                                     # five a side and the subject, in the change order
            self.assertEqual((rd["movers"]["members"], rd["rank"]["members"]), (len(want), 27), what)
            self.assertLess(rd["movers"]["overlap"], FN.REPEAT_LINE, what)
            self.assertLessEqual(rd["movers"]["overlap"], 11 / 27 + 1e-9, what)
            self.assertNotIn("repeat", dots, what)
            omit = FN.ST("story.mv.omit_with", s=subject) if subject not in order[:5] + order[-5:] else FN.ST("story.mv.omit")
            self.assertEqual(dots["omit"], omit, what)                                              # the words say which members are drawn, no number
            self.assertEqual({k for k in composed["facts"] if k.startswith("mv_b_")}, {f"mv_b_{c.lower()}" for c in codes}, what)   # no value of a row not drawn
        # the subject outside both ends: a row of its own between them, named by the omit line
        req, names = column_q1()
        q = FN.Req(req); q.dots_max = FN.COLUMN_DOTS
        order = sorted(q.panel, key=lambda c: (-(q.panel[c]["2025"][0] - q.panel[c]["2016"][0]), c))
        mid = order[13]
        mv = FN.zoom_movers(q, [set(q.panel)], mid)
        self.assertEqual([r["code"] for r in mv["data"]["rows"]], order[:5] + [mid] + order[-5:])
        self.assertEqual(mv["data"]["omit"], FN.ST("story.mv.omit_with", s=mid))
        self.assertIn({"name": mid}, mv["data"]["omit"])
        self.assertEqual((q.dots_max, q.dots_keep), (FN.COLUMN_DOTS, ()))                          # the request's own knobs as they were

    def test_the_drawn_page_marks_the_repeat_and_draws_the_zoom(self):
        req, names = column_q1()
        composed, facts, bodies, page_html = Findings._page(self, req, names, ["rank", "movers", "level", "map"])
        secs = dict(re.findall(r'<section class="sec" data-id="(\w+)"[^>]*?(?: data-repeat="(\w+)")?(?= style=)', page_html))
        self.assertEqual(secs, {"rank": "", "movers": "", "level": ""})   # the set-piece map in place of the rank's bars: no chart draws the map's members again
        rows = set(re.findall(r'<line [^>]*data-code="([A-Z0-9_]+)"', bodies["change_dots"]))
        self.assertEqual(rows, {r["code"] for r in composed["leaves"]["change_dots"]["rows"]})
        self.assertLessEqual(len(rows), 11)
        req, names = column_wb8()
        composed, facts, bodies, page_html = Findings._page(self, req, names, ["rank", "movers", "level"])
        secs = dict(re.findall(r'<section class="sec" data-id="(\w+)"[^>]*?(?: data-repeat="(\w+)")?(?= style=)', page_html))
        self.assertEqual(secs, {"members": "", "rank": "", "level": ""})   # (12-05) six of the eight members are drawn: the rank is no repeat of them

    def test_a_small_set_draws_small_multiples_in_place_of_its_dots_and_twelve_zoom_to_three_a_side(self):
        # (12-01 b) eight members cannot zoom their dots (zoom_ends 0): the small multiples stand in the movers' place, one repeat on the page
        req, _ = column_wb8()
        composed, rd = self.page(req)
        self.assertEqual([x["id"] for x in composed["sections"]], ["members", "rank", "level"])   # (R14, 12-03) the opposite movers first, the level last
        self.assertNotIn("change_dots", composed["leaves"])
        self.assertFalse([k for k in composed["facts"] if k.startswith(("mv_b_", "so_mv_", "an_mv_"))])   # no movers' number declared
        self.assertNotIn("repeat", composed["leaves"]["rankbar"])   # (12-05) six of the eight members are drawn: the rank repeats no whole set
        self.assertEqual(sum(1 for v in composed["leaves"].values() if "repeat" in v), 0)
        # the same eight sharing too few periods for the small multiples (SM_YEARS): the dots stay, whole, read as a small repeat
        keep = sorted({r["time"] for r in req["rows"]})[-3:]
        req = {**req, "rows": [r for r in req["rows"] if r.get("time") in keep]}
        composed, rd = self.page(req)
        self.assertEqual([x["id"] for x in composed["sections"]], ["rank", "movers", "level"])
        dots = composed["leaves"]["change_dots"]
        self.assertEqual(len(dots["rows"]), 8)                                                      # 3 + 3 of 8 would be three quarters again
        self.assertNotIn("omit", dots)
        self.assertEqual((rd["movers"]["overlap"], rd["movers"]["with"], dots["repeat"]), (1.0, "rank", "small"))
        req, _ = column_q4()                                                                        # twelve economies
        composed, rd = self.page(req)
        codes = [r["code"] for r in composed["leaves"]["change_dots"]["rows"]]
        order = self.changes(req, composed)
        subject = re.findall(r"\{name\.([A-Za-z0-9_]+)\}", thesis(composed))[0]
        self.assertEqual(codes, [c for c in order if c in order[:3] + order[-3:] or c == subject])
        self.assertLessEqual(rd["movers"]["overlap"], 0.667 + 1e-9)   # (12-05) the grid draws six: four of them are among the movers' seven
        self.assertLess(rd["movers"]["overlap"], FN.REPEAT_LINE)

    def test_a_chart_under_the_line_is_left_as_it_is(self):
        # the arcs' 27 members: the dots keep DOTS_MAX rows (16 of the rank's 27, 0.59): no repeat, nothing marked or zoomed
        req, _ = eu27_request()
        composed, rd = self.page(req)
        self.assertEqual(composed["arc"]["id"], "lagging")
        self.assertEqual((rd["movers"]["members"], rd["movers"]["overlap"]), (FN.DOTS_MAX, round(FN.DOTS_MAX / 27, 3)))
        self.assertFalse([k for k, v in composed["leaves"].items() if "repeat" in v])
        self.assertEqual(composed["leaves"]["change_dots"]["omit"], FN.ST("story.mv.omit"))
        # the column's dots over members no earlier chart drew stay whole
        req, _ = column_q1()
        q = FN.Req(req); q.dots_max = FN.COLUMN_DOTS
        few = set(sorted(q.panel)[:3])
        self.assertEqual(len(FN.zoom_movers(q, [few], "SE")["data"]["rows"]), 27)
        self.assertEqual(len(FN.zoom_movers(q, [], "SE")["data"]["rows"]), 27)

@all_sections
class SetPieceColumn(unittest.TestCase):
    """The single column's set-piece (findings.SETPIECE map, 11-29): where the column holds its map and the members' land stands
    SETPIECE_H tall at the page's width (setpiece_map_h, member_map's own scale at COLUMN_MAP_TALL), the rank's section draws that map
    across the page (story.COLUMN_OPEN) in place of its bars, the rank's words over it, right after the level's section (which opens the
    page), and there is no map section of its own: one map, the members drawn once (the bars and the map drew one set at one measure,
    overlap 1.0, a repeat). A frame that cannot reach the height keeps the map section and the rank's bars as before, and so does a shape
    with no map (no points: q4); the run's readings (story.module_readings) count the large modules and name the set-piece."""

    @classmethod
    def setUpClass(cls): FN.COLUMN_MEMBERS = COLUMN_MEMBERS_ON

    @classmethod
    def tearDownClass(cls):
        FN.COLUMN_MEMBERS = 10 ** 6
        FN.set_noun("geo")

    def test_the_map_height_is_the_leafs_own_scale(self):
        q = FN.Req(column_on_points(REAL_Q1_POINTS, "geo"))
        h = FN.setpiece_map_h(q, list(REAL_Q1_POINTS), FN.COLUMN_MAP_TALL)
        self.assertAlmostEqual(h, 0.7 * 1140, delta=1)        # Europe's frame is tall enough: the height cap (max_h 0.7 of 1140) decides
        self.assertGreaterEqual(h, FN.SETPIECE_H)
        self.assertEqual((FN.SETPIECE_W, story.COLUMN_OPEN, member_map.prod.KNOBS["member_map"]["margin"][0]), (1140, 1140, FN.SETPIECE_MARGIN))
        lo, hi, _ = member_map.prod.KNOBS["member_map"]["max_h"][1]
        self.assertTrue(lo <= FN.COLUMN_MAP_TALL <= hi)       # inside the map's own knob range

    def test_q1_shapes_draw_the_map_across_the_page_in_place_of_the_rank_bars(self):
        for what, mk in (("real points", lambda: (column_on_points(REAL_Q1_POINTS, "geo"), {c: c for c in REAL_Q1_POINTS})), ("q1", column_q1)):
            req, names = mk()
            composed = FN.compose({**req, "picks": ["rank", "movers", "level", "map"]}, scene=False)
            self.assertEqual([(x["id"], x["layer"], bool(x.get("setpiece"))) for x in composed["sections"]],
                             [("rank", "member_map", True), ("movers", "change_dots", False), ("level", "pair_bars", False)], what)   # (R14, 12-03) the lead finding's section first, the level last
            self.assertEqual(FN.setpiece_readings(composed), ("rank", "member_map"))
            self.assertNotIn("rankbar", composed["leaves"]); self.assertNotIn("rankbar", composed["style"])
            self.assertEqual(composed["style"]["member_map"]["max_h"], FN.COLUMN_MAP_TALL)
            rank = composed["sections"][0]
            self.assertEqual(re.findall(r"\{name\.([A-Za-z0-9_]+)\}", rank["title"])[:1], re.findall(r"\{name\.([A-Za-z0-9_]+)\}", thesis(composed))[:1], what)
            self.assertEqual(composed["leaves"]["member_map"]["how"], FN.segs(FN.T("story.column.how.map", y1=re.findall(r"mp_[a-z]+", json.dumps(composed["leaves"]["member_map"]["how"]))[0])))
            self.assertEqual(composed["sections"][0]["picture"]["subject"]["band_after"], 0, what)   # the band follows the map (the rank's section, the page's first), as the sample's
            self.assertEqual(composed["intent"] if "intent" in composed else FN.intent(composed)["sections"], ["rank", "movers", "level"])
            self.assertFalse([x for x in FN.repeat_readings(composed, FN.page_members(req)) if x["overlap"] >= FN.REPEAT_LINE], what)

    def test_the_drawn_set_piece_is_as_wide_as_the_page_and_a_screen_tall(self):
        req, names = column_q1()
        # (12-04) q1 opens on the tier map: no set-piece (its chart is the opening, the content box wide); the set-piece page is the one drawn without the opener
        composed, facts, bodies, page_html = Findings._page(self, req, names, ["rank", "movers", "level", "map"])
        opened = story.module_readings(page_html)
        self.assertEqual(opened["setpiece"], None)
        first = next(m for m in opened["modules"] if m["id"] == "rank")
        self.assertEqual((first["layer"], first["w"]), ("tier_map_open", story.COLUMN_OPEN))
        with without_level_opener():
            composed, facts, bodies, page_html = Findings._page(self, req, names, ["rank", "movers", "level", "map"])
        got = story.module_readings(page_html)
        self.assertEqual((got["setpiece"], got["large"]), ("rank", 1))
        sp = next(m for m in got["modules"] if m["id"] == "rank")
        self.assertEqual((sp["layer"], sp["w"]), ("member_map", story.COLUMN_OPEN)); self.assertGreaterEqual(sp["h"], story.SETPIECE_H)
        self.assertEqual(re.findall(r'data-id="(\w+)"[^>]*data-setpiece="(\w+)"', page_html), [("rank", "member_map")])
        lead = re.findall(r"\{name\.([A-Za-z0-9_]+)\}", thesis(composed))[0]
        self.assertEqual(re.findall(r'<path [^>]*data-code="([A-Z0-9_]+)"[^>]*fill="var\(--accent\)"', bodies["member_map"]) or [lead], [lead])   # the headline's subject alone in red
        # the movers' dots draw every member: the subject's row is red there too (11-30), no other row
        self.assertEqual(set(re.findall(r'data-code="([A-Z0-9_]+)"[^>]*fill="var\(--accent\)"', bodies["change_dots"])) - {lead}, set())

    def test_a_frame_that_cannot_reach_the_height_and_a_shape_with_no_map_are_drawn_as_before(self):
        # twelve members along a narrow band (40 to 46 degrees north, 0 to 40 east): dense enough for the column's map, the land 464 px tall
        band = {f"M{i:02d}": [i * 40 / 11, 40 + 6 * (i % 2)] for i in range(12)}
        req = column_on_points(band, "geo")
        q = FN.Req(req)
        self.assertGreater(FN.map_density(q), FN.COLUMN_MAP_DENSITY)
        self.assertLess(FN.setpiece_map_h(q, list(band), FN.COLUMN_MAP_TALL), FN.SETPIECE_H)
        composed = FN.compose({**req, "picks": ["rank", "movers", "level"]}, scene=False)
        self.assertEqual([(x["id"], x["layer"]) for x in composed["sections"]], [("rank", "rankbar"), ("map", "member_map"), ("movers", "change_dots"), ("level", "pair_bars")])
        self.assertEqual(FN.setpiece_readings(composed), (None, None))
        self.assertEqual(composed["sections"][0]["picture"]["subject"]["band_after"], 0) if composed["sections"][0].get("picture") else None
        req, names = column_q4()   # no points: no map, no set-piece
        composed, facts, bodies, page_html = Findings._page(self, req, names, ["rank", "movers", "level"])
        self.assertEqual([(x["id"], x["layer"]) for x in composed["sections"]], [("members", "small_multiples"), ("rank", "rankbar"), ("movers", "change_dots"), ("level", "pair_bars")])
        got = story.module_readings(page_html)
        self.assertEqual((got["setpiece"], got["large"]), (None, 0))
        self.assertNotIn("data-setpiece", page_html)

    def test_a_set_piece_is_refused_off_its_leaves_twice_or_off_the_column(self):
        req, names = column_q1()
        def bar(composed): next(x for x in composed["sections"] if x["layer"] == "pair_bars")["setpiece"] = True   # a bar-drawn section (the level; R14: no longer the first)
        got = Findings._page(self, req, names, ["rank", "movers", "level"], edit=bar, refused=True)
        self.assertTrue(any("setpiece is True; true on a titled section of member_map|sankey only" in str(g) for g in got), got)
        sec = lambda i, layer: {"id": f"s{i}", "layer": layer, "title": "t", "setpiece": True}
        col = {"style": {"story_layout": {"layout": "column"}}}
        with self.assertRaisesRegex(story.FX.Refused, "two sections are the set-piece"):
            story.sections({"sections": [sec(0, "member_map"), sec(1, "sankey")], "hero": col})
        with self.assertRaisesRegex(story.FX.Refused, "a set-piece stands in the single column only"):
            story.sections({"sections": [sec(0, "member_map")], "hero": {"style": {}}})
        self.assertEqual(len(story.sections({"sections": [sec(0, "member_map")], "hero": col})), 1)


if __name__ == "__main__":
    unittest.main()
