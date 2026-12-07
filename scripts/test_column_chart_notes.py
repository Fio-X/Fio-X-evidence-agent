"""Every chart of the single-column story carries a note that compares (the page's annotation rule): on two column shapes, eight
members (the small multiples stand in the movers' place, the rank has no class cuts) and twelve members (the movers stay, the small
multiples after them), the composed page is drawn by the real child and each chart's svg must hold, outside its footnotes and grey
reading lines, a text that states an extreme or a comparison: an extreme word, a comparison word, a "higher than ..." pattern or a signed
difference (the rule's criterion, reproduced here; the cells' "since the first year +N%" index labels state none). The small multiples'
notes are the two end members' change between the grid's periods (findings.column_members_notes), marked data-cmp="change" on a fact
of op minus over two op-last reads of one series; an eight-member rank of close values (no class cuts) notes its highest against the lowest
(findings.column_rank_notes: the highest against the lowest). PAGE_RULES, when set, names a page-rules.py whose own annotation rule is run on the drawn page too.
Run: python3 -I -B scripts/test_column_chart_notes.py"""
import html
import importlib.util
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_story_findings as TS  # noqa: E402  (its shapes, ledger and page drawing; it puts runtime/leaves_py on the path)

FN = TS.FN

EXTREME = ["最高", "最低", "最大", "最小", "最多", "最少", "最快", "最慢", "居首", "首位", "垫底", "倒数", "峰值", "新高", "新低"]
COMPARISON = ["倍", "高于", "低于", "多于", "少于", "超过", "相差", "差距", "升", "降", "涨", "跌", "增", "减", "领先", "落后", "反超"]
SIGNED = re.compile(r"^\s*(\+|＋)\s*\d|^\s*[-−–]\s*\d[\d.,]*\s*(个百分点|percentage point|pp\b)")
COMPARE = re.compile(r"比.{0,12}?(高|低|多|少|大|小|快|慢|强|弱)")
FOOT = ("how_to_read", "foot", "source", "members")


def compares(svg):
    """The texts of a chart's svg that state an extreme or a comparison, its footnotes (a foot/source/how-to-read part) and grey texts left out."""
    out = []
    for attrs, inner in re.findall(r"<text\b([^>]*)>(.*?)</text>", svg, re.S):
        part = re.search(r'data-part="([^"]*)"', attrs)
        if (part and any(p in part.group(1) for p in FOOT)) or "var(--t-sec)" in attrs: continue
        t = html.unescape(re.sub(r"<[^>]+>", "", inner)).strip()
        if any(w in t for w in EXTREME + COMPARISON) or SIGNED.search(t) or COMPARE.search(t): out.append(t)
    return out


CLOSE8 = [36.0, 30.0, 25.3, 25.1, 24.9, 24.4, 24.2, 23.7]   # test-only: eight shares close together (the bars part into no three classes)


def column_close8():
    """Eight members, ten periods, a percent, no points (no map), values close together: the rank has no class cuts, so no class notes."""
    codes = list(TS.EU27)[:8]
    req, names = TS.column_q1(codes=codes, years=tuple(range(2016, 2026)))
    req.pop("points", None)
    t, fixed = "nrg_ind_ren", {"nrg_bal": "REN"}
    req["rows"] = [TS.row(t, fixed, "geo", c, y, CLOSE8[i] * (0.8 + 0.2 * ((y - 2016) / 9) ** (1 + 0.3 * i))) for i, c in enumerate(codes) for y in range(2016, 2026)]
    return {**req, "fmt_defs": {**req["fmt_defs"], "x": {**req["fmt_defs"]["x"], "suffix": "%"}}}, names


class ColumnChartsCompare(unittest.TestCase):
    @classmethod
    def setUpClass(cls): FN.COLUMN_MEMBERS = TS.COLUMN_MEMBERS_ON

    @classmethod
    def tearDownClass(cls): FN.COLUMN_MEMBERS = 10 ** 6

    def draw(self, mk):
        req, names = mk()
        return req, TS.Findings._page(self, req, names, ["rank", "movers", "level"])

    def check_members(self, what, req, composed, facts, svg):
        self.assertTrue(compares(svg), (what, "small_multiples: no text on the chart compares"))   # the rule's criterion first
        data = composed["leaves"]["small_multiples"]
        notes = data.get("change_notes") or []
        sm = next(x for x in composed["sections"] if x["id"] == "members")
        self.assertTrue(sm, what)
        y0, y1 = (p.rsplit(":", 1)[1] for p in data["periods"])
        q = FN.Req(req)
        ends = [c for c in data["accent"] if q.panel[c][y0][0] != q.panel[c][y1][0]]
        self.assertEqual([n["code"] for n in notes], ends, what)                       # the two end members, each a note
        for n in notes:
            k = n["a"][len("fact:"):]
            d = composed["facts"][k]
            self.assertEqual(d["op"], "minus", what)
            reads = [composed["facts"][d[x]] for x in ("a", "b")]
            self.assertEqual({(r["op"], r["from"] == r["to"]) for r in reads}, {("last", True)}, what)   # one series read at two periods
            self.assertEqual({r["from"] for r in reads}, {y0, y1}, what)
            self.assertEqual(len({str((r["table"], r["filter"], r["fmt"])) for r in reads}), 1, what)
            self.assertGreater(facts[k]["v"], 0, what)                                   # printed as a size, the words give the direction
            up = q.panel[n["code"]][y1][0] > q.panel[n["code"]][y0][0]
            self.assertEqual(composed["facts"][d["a"]]["from"], y1 if up else y0, what)
            self.assertEqual(n["head"][0], {"name": n["code"]}, what)
            # drawn marked for layer 1's change check: a g[data-notes=change] around one <text data-cmp="change" data-a=...> printing the fact
            m = re.search(r'<g data-notes="change"><text\b[^>]*data-cmp="change" data-a="fact:' + re.escape(k) + r'(?:\.n|\.r)?"[^>]*>(.*?)</text></g>', svg, re.S)
            self.assertTrue(m, (what, k))
            self.assertIn(f'data-src="fact:{k}', m.group(1), what)

    def test_eight_members_the_small_multiples_and_the_rank_compare(self):
        req, (composed, facts, bodies, page) = self.draw(TS.column_wb8)
        self.assertEqual([x["id"] for x in composed["sections"]], ["members", "rank"])
        self.check_members("wb8", req, composed, facts, bodies["small_multiples"])
        self.assertTrue(compares(bodies["rankbar"]), "wb8 rankbar: no text on the chart compares")
        rk = composed["leaves"]["rankbar"]
        self.assertTrue(rk.get("end_notes"), "wb8 rankbar: no end note")
        self.assertEqual(composed["style"]["rankbar"].get("end_notes"), "on")
        for n in rk["end_notes"]:   # every number a ledger fact the page declares, the note's relation over the rank's own facts
            for g in n["text"]:
                if isinstance(g, dict) and str(g.get("src", "")).startswith("fact:"): self.assertIn(g["src"][5:].split(".")[0], composed["facts"])
            self.assertTrue({n["cmp"]["a"][5:], n["cmp"]["b"][5:]} <= set(composed["facts"]))
        self.page_rules("wb8", page)

    def test_eight_close_members_the_rank_with_no_classes_notes_its_highest(self):
        with TS.without_openers():   # (12-04) the page opens on an opening node now; this test's subject is the rank bar's own end note
            req, (composed, facts, bodies, page) = self.draw(column_close8)
        self.assertEqual([x["id"] for x in composed["sections"]], ["rank", "members"])
        rk = composed["leaves"]["rankbar"]
        self.assertNotIn("classes", rk)                                                  # no class cuts: no class notes of its own
        self.assertTrue(compares(bodies["rankbar"]), "close8 rankbar: no text on the chart compares")
        self.check_members("close8", req, composed, facts, bodies["small_multiples"])
        at = TS.at_rank(req)
        hi, lo = max(at, key=at.get), min(at, key=at.get)
        self.assertEqual([n["code"] for n in rk.get("end_notes") or []], [hi])           # the highest, its gap over the lowest in points (a percent)
        self.assertEqual(composed["facts"]["vs_e"], {"op": "minus", "a": f"r_{hi.lower()}", "b": f"r_{lo.lower()}", "fmt": req["fmts"].get("delta") or req["fmts"]["value"]})
        self.assertEqual(rk["end_notes"][0]["cmp"], {"rel": "diff", "a": f"fact:r_{hi.lower()}", "b": f"fact:r_{lo.lower()}"})
        self.assertEqual(rk["end_notes"][0]["text"], FN.ST("story.note.rank.end_hi_pp", lo=lo, d="vs_e"))
        self.assertEqual(composed["style"]["rankbar"].get("end_notes"), "on")
        self.page_rules("close8", page)

    def test_twelve_members_keep_the_movers_and_the_small_multiples_compare(self):
        req, (composed, facts, bodies, page) = self.draw(TS.column_q4)
        self.assertEqual([x["id"] for x in composed["sections"]], ["members", "rank", "movers"])
        self.check_members("q4", req, composed, facts, bodies["small_multiples"])
        self.assertTrue(compares(bodies["change_dots"]), "q4 change_dots: no text on the chart compares")
        self.page_rules("q4", page)

    def test_a_member_that_did_not_move_has_no_note(self):
        req, _ = TS.column_wb8()
        q = FN.Req(req)
        sm, _ = FN.angle_members(q)
        y0, y1 = (p.rsplit(":", 1)[1] for p in sm["data"]["periods"])
        flat = sm["about"][1]
        q.panel[flat][y1] = q.panel[flat][y0]
        got = FN.column_members_notes(q, sm)
        self.assertEqual([n["code"] for n in got["data"]["change_notes"]], [sm["about"][0]])
        self.assertNotIn(f"sm_ch_{flat.lower()}", got["facts"])
        self.assertNotIn("change_notes", sm["data"])                                     # the finding as it was

    def page_rules(self, what, page):
        path = os.environ.get("PAGE_RULES")
        if not path: return
        spec = importlib.util.spec_from_file_location("page_rules", path)
        pr = importlib.util.module_from_spec(spec); spec.loader.exec_module(pr)
        got = pr.rules_text(page)["annotation"]
        self.assertEqual(got["result"], "pass", (what, got))


if __name__ == "__main__":
    unittest.main()
