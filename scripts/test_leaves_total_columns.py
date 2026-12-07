"""total_columns leaf (runtime/leaves_py/total_columns.py): columns from zero, the break mark rule, a single period's big
number, the accent only on the latest column, and the 14 px text floor.
Run: python3 -I scripts/test_leaves_total_columns.py"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "runtime", "leaves_py"))
import total_columns as T  # noqa: E402

fails = []
n_checks = [0]


def check(ok, what):
    n_checks[0] += 1
    if not ok:
        fails.append(what)


def cols(pairs, est=()):
    return dict(unit="GWh", estimate_note="estimate",
                columns=[dict(period=p, value=v, text=f"{v:,}", estimate=p in est) for p, v in pairs])


# columns from zero: every column's bottom is the base line, its height in proportion to the largest
lay = T.layout(cols([("2015", 50), ("2016", 100), ("2017", 75)]))
check(lay["mode"] == "columns", "three periods draw columns")
check(all(abs(b["y"] + b["h"] - lay["base"]) < 1e-9 for b in lay["bars"]), "every column starts at zero")
hs = [b["h"] for b in lay["bars"]]
check(abs(hs[1] - 220) < 1e-9 and abs(hs[0] - 110) < 1e-9 and abs(hs[2] - 165) < 1e-9, f"heights in proportion {hs}")
check([t["text"] for t in lay["texts"][::2]] == ["50", "100", "75"], "the value is printed on every column")

# accent and bold only on the latest
check([b["accent"] for b in lay["bars"]] == [False, False, True], "only the latest column is in the accent")
vals = lay["texts"][::2]
check([t["bold"] for t in vals] == [False, False, True], "only the latest value is bold")
check(sum(t["accent"] for t in lay["texts"]) == 1, "one accented text")
off = T.layout(cols([("2015", 50), ("2016", 100)]), dict(end_bold="off"))
check(not any(t["bold"] for t in off["texts"]), "end_bold off: no bold")

# break marks: none for even steps; marks at the wide gaps when max/min step > 2; none at exactly 2
check(T.layout(cols([("2015", 1), ("2016", 2), ("2017", 3)]))["breaks"] == [], "even years: no break")
uneven = T.layout(cols([("2000", 1), ("2010", 2), ("2022", 3), ("2023", 4)]))
check(len(uneven["breaks"]) == 2, f"steps 10, 12, 1: two wide gaps marked {uneven['breaks']}")
check(all(abs(m["y"] - (uneven["base"] - 110)) < 1e-9 for m in uneven["breaks"]), "the mark stands at mid-height")
check(T.breaks_at(["2020", "2022", "2023"], 2) == [], "a ratio of exactly 2 is no break")
check(T.breaks_at(["2010", "2020", "2023", "2024"], 2) == [1, 2], "10 and 3 over 1: both wider gaps")
check(T.breaks_at(["2025-01", "2025-02", "2025-03"], 2) == [], "months of one year: no year step, no break")

# estimates starred, one note
est = T.layout(cols([("2023", 10), ("2024", 12)], est=("2024",)))
check(est["texts"][2]["text"].endswith("*") and est["note"] == "estimate", "an estimate is starred with its note")
try:
    T.layout(dict(columns=[dict(period="2024", value=1, text="1", estimate=True)]))
    check(False, "an estimate with no note refuses")
except T.Refused:
    pass

# one period: a single big number at the big size
big = T.layout(dict(unit="KTOE", columns=[dict(period="2024", value=242424, text="242,424")]))
check(big["mode"] == "big" and big["bars"] == [], "one period is a big number, no column")
check(big["texts"][0]["px"] == 58 and big["texts"][0]["bold"] and big["texts"][0]["text"] == "242,424", "58 px, bold")
check(big["texts"][1]["text"] == "2024", "its period under it")

# the 14 px floor: no text under it, and a knob under it refuses
check(all(t["px"] >= 14 for L in (lay, uneven, est, big) for t in L["texts"]), "no text under 14 px")
try:
    T.layout(cols([("2015", 1), ("2016", 2)]), dict(size=12))
    check(False, "a size under 14 refuses")
except T.Refused:
    pass

# refusals: no column, below zero, out of order, too many
for bad, why in ((dict(columns=[]), "no column"), (cols([("2015", -1), ("2016", 2)]), "below zero"),
                 (cols([("2016", 1), ("2015", 2)]), "out of order"),
                 (cols([(str(2000 + i), i) for i in range(13)]), "more than max_bars")):
    try:
        T.layout(bad)
        check(False, f"{why} refuses")
    except T.Refused:
        pass

# the SVG: no gridline, one accent fill, the unit once
s = T.svg(lay)
check(s.count('fill="var(--accent)"') == 2 and "grid" not in s, "one accent bar and one accent value, no grid")
check(s.count(">GWh<") == 1, "the unit once")

# every knob is a plain kind as knobs.py reads them
for n, (dflt, ch, what) in T.KNOBS.items():
    ok = (isinstance(ch, tuple) and len(ch) == 3 and ch[0] <= dflt <= ch[1]) or (isinstance(dflt, str) and dflt in ch)
    check(ok and what, f"knob {n} is plain")

# (review 12-01) through the visual group's shell (run.py TotalFrame) with a ledger: every digit the fragment prints is a ledger
# entry (each value's fact, each period's period:<table>:<t> parts, the unit's name row), yearly and monthly; the unit prints its
# name row's text, not the segments' list
import re  # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "runtime", "leaves_py"))
import run  # noqa: E402
import wbkit as K  # noqa: E402


def shell_fragment(periods, monthly):
    rows, ledger = [], {}
    for i, t in enumerate(periods):
        rows.append({"src": f"series:t/DE:{t}:OBS_VALUE", "table": "t", "dims": {"geo": "DE"}, "time": t, "value": 100 + 10 * i})
        rows.append({"src": f"fact:tot_{i}.n", "text": f"{100 + 10 * i}"})
        if monthly:
            y, m = t.split("-")
            rows += [{"src": f"period:t:{t}.y", "text": y}, {"src": f"period:t:{t}.m", "text": str(int(m))}]
        else:
            rows.append({"src": f"period:t:{t}", "text": t})
    rows.append({"src": "name:unit_short_zh:GWH", "text": "吉瓦时"})
    K.setup(rows, {}, run.tables)
    h = {"data": {"table": "t", "filter": {"geo": "DE"}, "unit": [{"src": "name:unit_short_zh:GWH"}],
                  "columns": [{"code": t, "text": f"fact:tot_{i}.n"} for i, t in enumerate(periods)]}, "style": {}}
    return run.cl_total_columns(run.TotalFrame(h), None)


for what, periods, monthly in (("yearly", ["2022", "2023", "2024"], False), ("monthly", ["2024-01", "2024-02"], True),
                               ("one year", ["2024"], False)):
    frag = shell_fragment(periods, monthly)
    got, bad = run.drawn(frag)
    check(not bad and got, f"{what}: the fragment's texts are drawn ({bad})")
    loose = re.sub(r"<[^>]+>", "", re.sub(r'<tspan[^>]*data-src="[^"]*"[^>]*>[^<]*</tspan>', "", frag))
    check(not re.search(r"[0-9０-９]", loose), f"{what}: a digit printed with no ledger entry: {loose!r}")
    for t in periods:
        srcs = [f"period:t:{t}.y", f"period:t:{t}.m"] if monthly else [f"period:t:{t}"]
        check(all(f'data-src="{x}"' in frag for x in srcs), f"{what}: the period {t} prints from its ledger parts")
    check('data-src="name:unit_short_zh:GWH"' in frag and "吉瓦时" in frag and "[{" not in frag and "src" not in loose,
          f"{what}: the unit prints its name row's text, not the segments")

if fails:
    print("FAIL:\n  " + "\n  ".join(fails))
    sys.exit(1)
print(f"total_columns ok ({n_checks[0]} checks)")
