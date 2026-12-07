"""The mark contract (12-06): every mark that stands for one member (bar, dot, line, cell, circle, map shape, slope line, change-dot pair) carries
data-code="<the member's code>", a code of the input rows; every mark that is no member's (gap ribbon, average or target rule, bracket, omit line,
legend swatch, leader, the merged rest) carries data-role="<kind>" (wbkit.NONMEMBER_ROLES) and never a data-code. A level-6 opening check and the
scoreboard read the marks by this, so it holds over every leaf the short skeletons and the story pages draw, on more than one data shape.
Pages: the short skeletons on three World Bank shapes (scripts/fixtures/skel: skeleton B on sm1 and sm10, skeleton A one and two asked on sm1, sm10, sm3),
the story pages on the EU shape, the 27-member EU shape and the 12-economy World Bank shape (test_story_findings requests, every pick of three), and the
column bars of the 14 pages of the replay list (test_leaf_placed, made-up codes).
What is read: an element with data-code names a code of the rows, and carries no non-member role; an element with a non-member role carries no data-code;
a shape (rect, circle, path, polygon, polyline, ellipse) outside a member glyph (a g with data-code) names a code or a role, or is the page background or
a clip; a line with a data-* of its own (data-line, -join, -leader, -rule, -bracket, -mean) names a code or a role. Plain furniture (axis, tick, hairline)
is neither. The kinds mean, gap and bracket are seen at least once. Run: python3 -I -B scripts/test_mark_contract.py"""
import json
import os
import sys
import unittest
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)
import wbkit as K  # noqa: E402
import findings as FN  # noqa: E402
import run  # noqa: E402
import test_short_skeletons as TSK  # noqa: E402
import test_story_findings as TSF  # noqa: E402
import test_leaf_placed as TLP  # noqa: E402
import prod  # noqa: E402

SHAPES = ("rect", "circle", "path", "polygon", "polyline", "ellipse")
FURNITURE_PARTS = {"tick", "index_base", "zero", "diagonal"}   # a line that is a scale's own
SEMANTIC_LINE = ("data-line", "data-join", "data-leader", "data-rule", "data-bracket", "data-mean")


class Marks(HTMLParser):
    """Every element of a svg with its attributes and whether it sits in a member glyph (a g with data-code) or in defs, clipPath or style."""
    def __init__(s):
        super().__init__(convert_charrefs=True)
        s.els, s.stack = [], []

    def handle_starttag(s, tag, attrs):
        a = dict(attrs)
        s.els.append((tag, a, any(t == "g" and ("data-code" in x or "data-role" in x) for t, x in s.stack), any(t in ("defs", "clippath", "style") for t, _ in s.stack)))
        s.stack.append((tag, a))

    def handle_startendtag(s, tag, attrs):
        a = dict(attrs)
        s.els.append((tag, a, any(t == "g" and ("data-code" in x or "data-role" in x) for t, x in s.stack), any(t in ("defs", "clippath", "style") for t, _ in s.stack)))

    def handle_endtag(s, tag):
        while s.stack:
            if s.stack.pop()[0] == tag: break


def faults(svg, codes, where):
    """(faults, the kinds seen, the codes seen) of one drawn layer: `codes` the codes of the input rows."""
    p = Marks(); p.feed(svg)
    bad, kinds, seen = [], set(), set()
    for tag, a, in_glyph, hidden in p.els:
        if hidden: continue
        code, role = a.get("data-code"), a.get("data-role")
        if code is not None:
            seen.add(code)
            if code not in codes: bad.append(f"{where}: <{tag}> data-code={code!r} is no code of the rows")
            if role in K.NONMEMBER_ROLES: bad.append(f"{where}: <{tag}> data-code={code!r} also has the non-member role {role!r}")
            continue
        if role is not None and role in K.NONMEMBER_ROLES: kinds.add(role)
        if role is not None or in_glyph: continue
        if tag in SHAPES:
            if tag == "rect" and a.get("fill") in ("var(--bg)", "#fff") and "stroke" not in a: continue   # a page or a panel background
            bad.append(f"{where}: <{tag} {' '.join(f'{k}={v}' for k, v in list(a.items())[:6])}> names neither a code nor a role")
        elif tag == "line" and any(k in a for k in SEMANTIC_LINE) and a.get("data-part") not in FURNITURE_PARTS:
            bad.append(f"{where}: <line {' '.join(f'{k}={v}' for k, v in a.items() if k.startswith('data-'))}> names neither a code nor a role")
    return bad, kinds, seen


class Contract(unittest.TestCase):
    layers = []   # (where, svg, codes, leaf)

    @classmethod
    def setUpClass(cls):
        cls.layers = []
        for n in ("sm1", "sm10"):   # skeleton B
            req, names = TSK.request(n)
            ids, composed, _, _ = TSK.page_of(req)
            _, bodies = TSK.draw(req, names, composed)
            codes = {r["dims"]["country"] for r in req["rows"]}
            cls.layers += [(f"skel B {n} {ly}", svg, codes, ly) for ly, svg in bodies.items()]
        for n in TSK.A_CASES:   # skeleton A
            req, names = TSK.a_request(n)
            ids, composed, _, _ = TSK.page_of(req)
            _, bodies = TSK.draw(req, names, composed)
            codes = {r["dims"]["country"] for r in req["rows"]}
            cls.layers += [(f"skel A {n} {ly}", svg, codes, ly) for ly, svg in bodies.items()]
        tc = unittest.TestCase()
        for rn in ("eu_request", "eu27_request", "wb12_request"):   # story pages, every pick of three
            req, names = getattr(TSF, rn)()
            codes = {r["dims"][req["main"]["by"]] for r in req["rows"] if req["main"]["by"] in r["dims"]}
            ids = [c["id"] for c in FN.candidates(req)[1]]
            for k in range(len(ids)):
                pk = ids[k:k + 3] if len(ids[k:k + 3]) >= 2 else ids[-2:]
                try: _, _, drawn = TSF.draw_all(tc, req, names, pk)
                except Exception as e:
                    if "picks" in str(e) or "Refused" in type(e).__name__: continue
                    raise
                cls.layers += [(f"story {rn} {'+'.join(pk)} {ly}", str(svg), codes, ly) for ly, svg in drawn.items()]
        # the column bars of the 14 pages of the replay list: made-up codes C00.., the placed geometry as the core writes it
        with open(os.path.join(TLP.REPO, "scripts", "fixtures", "p4a", "column-bars.json"), encoding="utf-8") as fh: pages = json.load(fh)["pages"]
        col_layers = run.KINDS["column"][0]
        for page in pages:
            f = TLP.Frame(page)
            svg = run.layer_fn(col_layers, "bars", {"external": ["bars"], "placed": {"bars": TLP.placed_of(f)}})(f, prod.Occ())
            cls.layers.append((f"column bars {page['sha'][:8]}", svg, {c for c, _ in f.vals}, "bars"))

    def test_the_run_drew_the_leaves_of_both_pages_on_several_shapes(self):
        leaves = {ly for _, _, _, ly in self.layers}
        for ly in ("rank_slope", "gap_ribbon", "change_dots", "dot_strip", "small_multiples", "glyph_row", "rankbar", "nest_area",
                   "tile_map", "member_map", "unit_grid", "bars"):
            self.assertIn(ly, leaves)
            self.assertGreaterEqual(len({w.rsplit(" ", 1)[0] if l != "bars" else w for w, _, _, l in self.layers if l == ly}), 2, f"{ly} drawn on one shape only")

    def test_every_mark_names_a_row_code_or_a_non_member_role_and_never_both(self):
        bad = []
        for where, svg, codes, _ in self.layers: bad += faults(svg, codes, where)[0]
        uniq = sorted(set(b.split(": ", 1)[1] for b in bad))
        self.assertEqual(uniq, [], f"{len(bad)} marks in {len({b.split(':')[0] for b in bad})} layers")

    def test_the_member_leaves_carry_codes_and_the_kinds_are_seen(self):
        kinds, coded = set(), {}
        for where, svg, codes, ly in self.layers:
            _, k, seen = faults(svg, codes, where)
            kinds |= k; coded.setdefault(ly, set()).update(seen)
        for ly in ("rank_slope", "change_dots", "dot_strip", "small_multiples", "glyph_row", "rankbar", "tile_map", "member_map", "unit_grid", "bars"):
            self.assertTrue(coded.get(ly), f"{ly} carries no data-code")
        for kind in ("mean", "gap", "bracket", "leader", "legend", "goal", "ref"): self.assertIn(kind, kinds)

    def test_a_rankbar_draws_one_coded_bar_per_row(self):
        n = 0
        for where, svg, codes, ly in self.layers:
            if ly != "rankbar": continue
            p = Marks(); p.feed(svg)
            bars = [a for t, a, g, h in p.els if t == "rect" and a.get("data-part") != "legend" and (a.get("data-code") or a.get("data-role") == "other")]
            self.assertTrue(bars, where)
            self.assertTrue(all(a.get("data-code") or a.get("data-role") == "other" for a in bars), where)
            n += len(bars)
        self.assertGreater(n, 20)

    def test_a_missing_code_and_a_wrong_code_are_found(self):
        svg = '<g><rect x="1" y="2" width="3" height="4" fill="var(--t-sec)"/><rect x="1" y="2" width="3" height="4" data-code="ZZ"/><line x1="0" x2="1" y1="0" y2="1" data-role="mean" data-code="DE"/></g>'
        got = faults(svg, {"DE"}, "t")[0]
        self.assertEqual(len(got), 3, got)


if __name__ == "__main__":
    unittest.main(verbosity=1)
