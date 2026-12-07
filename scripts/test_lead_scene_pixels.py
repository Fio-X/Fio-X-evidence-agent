"""The lead scene's pixel self-checks (the prototype's check.py: 1 red only in the target, 3 clean markup, 4 margin and occlusion, 7 identity not occluding; the flag
checks 8, 9 and 10 went with the flags, user 12-03 22:40), run on the SHIPPED markup (scene_gate.flatten) rendered in an installed Chrome; skipped when there
is none. Split from scripts/test_lead_scene.py (the pure-python PNG reading is slow: about 2 minutes here; the full comparison's limit per file is 240 s).
Run: python3 -I -B scripts/test_lead_scene_pixels.py"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import test_lead_scene as T  # noqa: E402  (the subjects and the work folder)
from test_lead_scene import L, G, ID, C, SETS, GREYACC, Q4, Q4C, Q4H, Q3, Q2, Q3TOP, SY, ROW, WORK, sub  # noqa: E402

CHROME = T.CHROME
need_chrome = T.need_chrome


def shot(r, mode, tag):
    sc = r["scene"]; svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{sc.W}" height="{sc.H}" viewBox="0 0 {sc.W} {sc.H}">{G.flatten(r["svgs"][mode], sc.W, sc.H, L.snapper(r["palette"]))}</svg>'
    return C.load_png(C.render(svg, os.path.join(WORK, tag + "_" + mode), sc.W, sc.H))


def run_checks(s, accent, tag):
    """the prototype's pixel checks on the shipped markup of subject s in the colour set whose highlight is accent."""
    r = L.build(s, accent); sc = r["scene"]; W, H = sc.W, sc.H; res = {}; marks = s.get("identity", "landmarks") != "none"
    full, foc, bgp = (shot(r, m, tag) for m in ("scene", "focus", "bg"))
    fx0, fy0, fx1, fy1, farea = C.diff_bbox(foc, bgp)
    heroes = [L._rgb(accent), L._rgb(L.accent_dark(L.preset_of(accent), accent))]; red = C.red_pixels(full, heroes)
    inb = sum(1 for x, y in red if fx0 - 3 <= x <= fx1 + 3 and fy0 - 3 <= y <= fy1 + 3); pct = 100 * inb / max(1, len(red))
    res["1_red_in_target"] = (len(red) > 0 and pct >= 95, f"red_px={len(red)} in_target_bbox={pct:.1f}%")
    bp = 100 * (fx1 - fx0 + 1) * (fy1 - fy0 + 1) / (W * H)
    res["2_focus_reading"] = (None, f"target bbox={bp:.1f}% (reading only, not a gate)")
    d = L.draw(s, 1440, accent, None); sv = d["svg"]
    bad = re.findall(r"<image|data:|href=\"https?:|<script|<foreignObject|<text", sv)
    res["3_clean_svg"] = (not bad and C.hero_faults(sv) == [], f"bad={bad} hero gate={C.hero_faults(sv)[:2]}")
    ps = sorted(sc.pieces, key=lambda p: p["order"]); occ = 0
    for i, p in enumerate(ps):
        if p["role"] != "target": continue
        for q in ps[i + 1:]:
            if q["role"] != "target": occ = max(occ, C.overlap_frac(p["bbox"], q["bbox"]))
    m = min(fx0, fy0, W - 1 - fx1, H - 1 - fy1)
    res["4_margin_occlusion"] = (m >= 8 and occ <= 0.35, f"target margin={m}px max_occlusion={occ:.2f}")
    if marks and sc.sky_ids:      # the landmarks (skylines) behind the scene must not cover the target
        S0 = shot(r, "noid", tag); core = shot(r, "core", tag); bgn = shot(r, "bgnoid", tag)
        w, h, ch, rc = core; rb = bgn[3]; rs = full[3]; r0 = S0[3]; tot = chg = 0
        for y in range(h):
            if rc[y] == rb[y]: continue
            for x in range(w):
                i = x * ch
                if abs(rc[y][i] - rb[y][i]) + abs(rc[y][i + 1] - rb[y][i + 1]) + abs(rc[y][i + 2] - rb[y][i + 2]) > 24:
                    tot += 1
                    if abs(rs[y][i] - r0[y][i]) + abs(rs[y][i + 1] - r0[y][i + 1]) + abs(rs[y][i + 2] - r0[y][i + 2]) > 24: chg += 1
        res["7_identity_not_occluding"] = (tot > 0 and chg / tot <= 0.03, f"target px changed by identity pieces: {chg}/{tot} = {100*chg/max(1,tot):.2f}% (<=3%)")
    return res


def ok(test, r, keys):
    for k in keys: test.assertTrue(r[k][0], r[k])


@need_chrome
class Scenes(unittest.TestCase):
    def test_island_plant_all_checks_pass(self):
        r = run_checks(dict(Q3, identity="none"), GREYACC, "q3"); self.assertTrue(all(v[0] for k, v in r.items() if k[0].isdigit() and v[0] is not None), r)
    def test_event_checks_and_reading(self):
        r = run_checks(Q4, GREYACC, "q4")
        ok(self, r, ("1_red_in_target", "3_clean_svg", "4_margin_occlusion", "7_identity_not_occluding"))
        self.assertIsNone(r["2_focus_reading"][0]); self.assertIn("4.6%", r["2_focus_reading"][1])      # pinned: a layout change shows as a diff (12-04: no columns, the building alone; 7.9% with the old constant stacks)
    def test_event_with_columns_checks(self):
        """(12-04) q4's columns (the US 7 levels in the ink, China 5 in the accent): the red stays in the target, the identity does not cover it."""
        r = run_checks(dict(Q4C, contrast=["US"]), SETS["porcelain"], "q4c"); ok(self, r, ("1_red_in_target", "3_clean_svg", "4_margin_occlusion", "7_identity_not_occluding"))
    def test_refinery_checks(self):
        r = run_checks(dict(Q2, identity="none"), GREYACC, "q2"); ok(self, r, ("1_red_in_target", "3_clean_svg", "4_margin_occlusion")); self.assertIsNone(r["2_focus_reading"][0])
    def test_harbour_scene_checks_pass_in_palm(self):
        r = run_checks(Q4H, SETS["palm"], "q4h"); ok(self, r, ("1_red_in_target", "3_clean_svg", "4_margin_occlusion"))      # the harbour has no identity piece
    def test_check7_passes_in_palm(self):
        r = run_checks(Q4, SETS["palm"], "q4id"); ok(self, r, ("7_identity_not_occluding", "1_red_in_target", "3_clean_svg"))
    def test_pair_of_new_countries_renders_with_checks(self):
        s = T.sub("event_up_down", ["IN"], ["BR"], direction="up", seed=0); r = run_checks(s, SETS["wire"], "inbr")
        ok(self, r, ("1_red_in_target", "3_clean_svg", "7_identity_not_occluding"))
    def test_the_two_subject_event_draws_the_falling_stack_in_ink_and_keeps_the_red_on_the_riser(self):
        """(R12's exception, user 12-03 22:40) q4: China up in the accent, the US (the headline's second name) down in the ink; the red stays on the target."""
        s = dict(Q4, contrast=["US"]); r = run_checks(s, SETS["porcelain"], "two"); ok(self, r, ("1_red_in_target", "3_clean_svg", "4_margin_occlusion"))
        b = L.build(s, SETS["porcelain"]); self.assertGreater(sum(1 for p in b["scene"].pieces if p["role"] == "contrast"), 3); self.assertIn("--ac:#3b3732", b["svgs"]["scene"])
    def test_cooling_towers_porcelain_all_checks(self):
        r = run_checks(Q3TOP, SETS["porcelain"], "q3top"); ok(self, r, ("1_red_in_target", "3_clean_svg", "4_margin_occlusion"))
    def test_aerial_and_identity_row_pass_the_gate_and_stay_on_red(self):
        for s in (SY, ROW):
            r = run_checks(s, SETS["palm"], "x" + s["template"]); ok(self, r, ("1_red_in_target", "3_clean_svg"))
    def test_the_two_place_name_rows_render_on_red_with_no_bar_and_no_flag_and_a_member_list_is_not_drawn(self):
        """(12-04) the name row names the headline's places only: Sweden red and Belgium (the two-subject page's second) in the ink, Cyprus alone; the old q1 row of
        Sweden and 26 members (8 drawn in code order) is not drawn at all."""
        Q1ROW = sub("identity_row", ["SE"], ["BE"], contrast=["BE"], identity="landmarks")
        Q3ROW = sub("identity_row", ["CY"], [], identity="landmarks")
        for s, tag, acc in ((Q1ROW, "q1row", SETS["porcelain"]), (Q3ROW, "q3row", SETS["palm"])):
            r = run_checks(s, acc, tag); ok(self, r, ("1_red_in_target", "3_clean_svg"))
            b = L.build(s, acc); self.assertEqual(len(b["scene"].pieces), 1 + len(s["others"])); self.assertLessEqual({p["name"] for p in b["scene"].pieces}, {"name_dot", "landmark"})
            self.assertNotIn('data-part="bar"', b["svgs"]["scene"]); self.assertNotIn("rgb(", b["svgs"]["scene"]); self.assertNotIn("flag", b["svgs"]["scene"])
        old = sub("identity_row", ["SE"], ["NL", "AT", "BE", "BG", "CY", "CZ", "DE", "DK"], identity="landmarks")
        self.assertTrue(L.draw(old, 1440, SETS["porcelain"], None).get("none"))
    def test_shipped_markup_matches_the_built_one(self):
        """scene_gate.flatten changes no picture but by hairlines: round caps end butt, strokes are cut: the mean difference per channel stays under 1.5."""
        for s in (Q4, Q4C, Q3, Q2, Q3TOP, SY, ROW):
            r = L.build(s, SETS["palm"]); sc = r["scene"]; svg = r["svgs"]["scene"]
            a = C.load_png(C.render(svg, os.path.join(WORK, "fid_a"), sc.W, sc.H)); b = shot(r, "scene", "fid"); self.assertLess(C.mean_abs_diff(a, b), 1.5, s["template"])


if __name__ == "__main__":
    unittest.main(verbosity=1)
