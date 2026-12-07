"""One quantity, one magnitude a page (12-07): the page's numbers print in the unit layer 1's format gives them (a ledger entry per number,
its ticks worked out at the format's scale), so a count that reaches 1e8 reads in hundred-millions and one in the hundred thousands in ten-thousands only when layer 1's
fmt_defs carry that scaled format (a unit short name with a magnitude row: PER_E4 ten-thousand people, PER_E8 hundred-million people; plans/log/magnitude-l1-ask-1207.md).
This pins what layer 2 does with such a format, as layer 1 hands it over: the composed page declares every number of the quantity in that
one format, never another form of the same unit beside it, and its axis ticks are the ticks of the scaled value (findings.ticks at the
format's scale and places), the same ticks every leaf names. A table that must stay unscaled (a percent, tonnes a head) is left as it is.
  * a population-like table (people, 1e8 range): every page candidate of the ranking shape in hundred-million people, ticks in hundred-millions;
  * a q6-like page (asylum applicants, hundred thousands): the same shape in ten-thousand people;
  * the unscaled tables: no magnitude word in any format the page's facts print in.
Run: python3 -I -B scripts/test_unit_page_magnitude.py"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)
import findings as FN  # noqa: E402
import test_story_findings as TSF  # noqa: E402

MAGNITUDE = re.compile(r"[万亿]")


def rescaled(req, factor, fmt):
    """req with every main-table value times factor and its value format `fmt` (what layer 1 hands over for a count at that magnitude)."""
    req = dict(req)
    t = req["main"]["table"]
    req["rows"] = [{**r, "value": f"{float(r['value']) * factor:.0f}"} if r.get("table") == t else r for r in req["rows"]]
    req["fmt_defs"] = {**req["fmt_defs"], "v": fmt}
    req["fmts"] = {**req["fmts"], "value": "v"}
    return req


def printed_formats(page, defs):
    """{fmt name: suffix} of every format a fact of the page prints in (a fact with a format of the request's defs)."""
    return {q["fmt"]: (defs.get(q["fmt"]) or {}).get("suffix", "") for q in page["facts"].values() if isinstance(q, dict) and q.get("fmt") in defs}


class Magnitude(unittest.TestCase):
    def pages(self, req, n=4):
        ids = [c["id"] for c in FN.candidates(req)[1]][:n]
        self.assertTrue(ids, "the shape offers candidates")
        if "level" in [c["id"] for c in FN.candidates(req)[1]]: ids = ["rank", "level"]   # the level pair draws an axis (its ticks)
        return ids, FN.compose({**req, "picks": ids})

    def check_scaled(self, req, word, unit):
        defs = {**req["fmt_defs"], **(req.get("chain_fmts") or {})}
        _, page = self.pages(req)
        fm = printed_formats(page, defs)
        mags = {s.strip() for s in fm.values() if MAGNITUDE.search(s)}
        self.assertEqual(mags, {word + unit}, fm)   # one magnitude: ten-thousand people or hundred-million people on the page, never both, never the plain person unit beside it
        self.assertFalse([k for k, s in fm.items() if s.strip() == unit], fm)
        seen = 0
        # every axis the page draws has the ticks of the scaled value: the leaf names as many as findings.ticks works out at the format
        for leaf, d in page["leaves"].items():
            ax = (d.get("axis") or {}) if isinstance(d, dict) else {}
            names = [t for t in ax.get("ticks") or [] if isinstance(t, str)]
            if not names: continue
            base = names[0].rsplit(".tick", 1)[0]
            q = page["facts"][base[len("fact:"):]]
            self.assertTrue(q.get("axis"), (leaf, q))
            fmt = defs[q["fmt"]]
            top = FN.value_of(page["facts"], req["rows"], base[len("fact:"):])
            self.assertEqual(len(names), len(FN.ticks(top, fmt)), (leaf, names))   # as many ticks as the scaled value's axis
            seen += 1
            self.assertEqual(float(fmt["scale"]), req["fmt_defs"]["v"]["scale"], (leaf, fmt))
            if "scale" in ax: self.assertEqual(float(ax["scale"]), float(fmt["scale"]), leaf)   # the leaf reads its ticks at the page's scale
        self.assertTrue(seen, "the page draws an axis")

    def test_population_like_table_reads_in_hundred_millions(self):
        req = rescaled(TSF.wb12_request()[0], 3e7, {"scale": 1e-8, "dec": 2, "suffix": " 亿人"})
        self.check_scaled(req, "亿", "人")

    def test_q6_like_table_reads_in_ten_thousands(self):
        req = rescaled(TSF.eu27_request()[0], 1e5, {"scale": 1e-4, "dec": 0, "suffix": " 万人"})
        self.check_scaled(req, "万", "人")

    def test_ticks_are_the_scaled_values_ticks(self):
        # 285,721,236 people at hundred-millions (2 places): steps of 1 hundred-million (the first of 5, 2, 1 times a power of ten that fits a third of the top), as layer 1 prints them
        fmt = {"scale": 1e-8, "dec": 2, "suffix": " 亿人"}
        got = [round(t * 1e-8, 6) for t in FN.ticks(285721236, fmt)]
        self.assertEqual(got, [0.5, 1.0, 1.5, 2.0, 2.5, 3.0])
        plain = FN.ticks(285721236, {"scale": 1, "dec": 0, "suffix": " 人"})
        self.assertEqual(plain[-1], 300000000.0)   # what the sm2 page printed: 300,000,000, the unreadable plain form

    def test_unscaled_tables_stay_unscaled(self):
        for mk in (TSF.eu27_request, TSF.wb12_request):   # a percent, tonnes a head
            req = mk()[0]
            defs = {**req["fmt_defs"], **(req.get("chain_fmts") or {})}
            _, page = self.pages(req)
            fm = printed_formats(page, defs)
            self.assertFalse([k for k, s in fm.items() if MAGNITUDE.search(s)], (mk.__name__, fm))
            self.assertTrue(all(float(defs[k].get("scale", 1)) in (1.0, 100.0) for k in fm), (mk.__name__, fm))


if __name__ == "__main__":
    unittest.main()
