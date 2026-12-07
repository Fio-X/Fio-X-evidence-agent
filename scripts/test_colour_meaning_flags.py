"""The page-good colour judge (scripts/colour_meaning.py check (d)) with no flag exception (user 12-03 22:40: no flag is drawn any more; a country is its name, its
landmark and one colour). Until then a lead scene's flag zones and role="flag" elements kept their real colours out of the counts; now every chromatic paint in a
picture counts. Counter-examples: a flag's colours in the opening, inside what was a flag zone or not, a role="flag" element, a flag-sized patch; each is refused.
Positive: every template in every colour set, the name row and the two-subject scene (the second named object in the ink) pass (d) with only the page set's
declared colours, the greys, the ink and the accent. Run: python3 -I -B scripts/test_colour_meaning_flags.py"""
import copy
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "illus_hero")); sys.path.append(os.path.join(HERE, "..", "runtime", "leaves_py"))
import colour_meaning as CM  # noqa: E402
import lead_scene as L  # noqa: E402
import palette as PAL  # noqa: E402

EVENT = {"look": "scene", "template": "event_up_down", "lit": ["CN"], "others": ["US"], "family": None, "direction": "up", "seed": 0, "identity": "landmarks"}
SUBJECTS = [EVENT, dict(EVENT, seed=1, identity="none"), dict(EVENT, contrast=["US"]),
            {"look": "scene", "template": "cooling_towers", "lit": ["FR"], "others": ["EU", "DE", "IT"], "family": None, "direction": None, "seed": 0, "identity": "landmarks"},
            {"look": "scene", "template": "aerial_intake", "lit": ["SY"], "others": ["AF", "VE"], "family": None, "direction": None, "seed": 0, "identity": "landmarks"},
            {"look": "scene", "template": "identity_row", "lit": ["IN"], "others": ["BR"], "family": None, "direction": None, "seed": 0, "identity": "landmarks"},
            {"look": "scene", "template": "identity_row", "lit": ["SE"], "others": ["NL"], "contrast": ["NL"], "family": None, "direction": None, "seed": 0, "identity": "landmarks"},
            {"look": "scene", "template": "island_plant", "lit": ["CY"], "others": [], "family": None, "direction": None, "seed": 0, "identity": "none"},
            {"look": "scene", "template": "refinery", "lit": ["EU"], "others": [], "family": None, "direction": None, "seed": 0, "identity": "none"}]


def page(sub, set_name, extra=""):
    t = PAL.tokens(set_name); d = L.draw(sub, 1440, t["accent"], None); assert "svg" in d, d
    cls = "".join(f"--cls-{i + 1}:{c};" for i, c in enumerate(t["cls"] or [])) + (f"--cls-empty:{t['empty']};--bar:{t['bar']};" if t["cls"] else "")
    code = sub["lit"][0]
    html = (f"<html><head><style>:root{{--accent:{t['accent']};--bg:{PAL.preset(set_name)['BG']};{cls}}}</style></head><body>"
            f'<h1><span data-src="name:t:{code}">x</span></h1>'
            f'<div class="opening"><svg viewBox="0 0 1440 560" width="1440" height="560">{d["svg"][:-4]}{extra}</g></svg></div>'
            f'<section class="sec" data-id="s"><svg viewBox="0 0 100 50"><rect x="0" y="0" width="10" height="10" fill="var(--accent)" data-code="{code}"/></svg></section></body></html>')
    plan = {"title": "{name.%s}" % code, "sections": [{"picture": {"subject": sub}}]}
    return html, plan


def dwhy(html, plan): return [w for w in CM.judge(html, plan)["why"] if w.startswith("(d)") or w.startswith("(b) a second")]


def path(box_x, fill, y=100): return f'<path d="M{box_x} {y} L{box_x + 20} {y} L{box_x + 20} {y + 20} Z" fill="{fill}"/>'


class NoFlagException(unittest.TestCase):
    def test_every_template_in_every_set_passes_d_with_declared_colours_and_the_accent(self):
        for n in PAL.NAMES:
            for sub in SUBJECTS:
                with self.subTest(set=n, template=sub["template"], identity=sub["identity"], seed=sub["seed"]):
                    self.assertEqual(dwhy(*page(sub, n)), [])
    def test_the_flag_exception_is_gone(self):
        for gone in ("scene_zones", "flag_marks", "flag_area", "FLAG_SHARE_MAX", "FLAG_DELTA_E"): self.assertFalse(hasattr(CM, gone), gone)
        self.assertFalse(hasattr(L, "flag_zones"))
    def test_a_flag_colour_where_the_flag_zone_was_is_refused(self):
        for fill in ("#de2910", "#3c3b6e", "#006aa7"):      # the CN red, the US blue, the Swedish blue: inside the right half's old backdrop zone
            html, plan = page(EVENT, "palm", path(800, fill, y=60)); self.assertTrue([w for w in dwhy(html, plan) if "chromatic paint" in w], fill)
    def test_a_role_flag_element_is_counted_like_any_paint(self):
        flag = '<g role="flag"><rect x="1300" y="20" width="60" height="40" fill="#0055a4"/><rect x="1340" y="20" width="20" height="40" fill="#ef4135"/></g>'
        html, plan = page(EVENT, "palm", flag); w = dwhy(html, plan)
        self.assertTrue([x for x in w if "chromatic paint" in x], w)
    def test_a_tiny_flag_patch_is_refused_too(self):      # under the old 1.5% area exception it passed
        html, plan = page(EVENT, "palm", '<g role="flag"><rect x="10" y="10" width="6" height="4" fill="#009246"/></g>'); self.assertTrue(dwhy(html, plan))
    def test_the_accent_family_in_the_picture_names_the_lit_code(self):
        html, plan = page(EVENT, "palm"); plan2 = copy.deepcopy(plan); plan2["sections"][0]["picture"]["subject"]["lit"] = ["US"]
        self.assertTrue([w for w in dwhy(html, plan2) if "its red names" in w])


class OneColourACountry(unittest.TestCase):
    def test_a_picture_paints_only_declared_colours_greys_ink_and_the_accent(self):
        for n in PAL.NAMES:
            decl = {c.lower() for c in L.declared(n)}; acc = {PAL.tokens(n)["accent"].lower(), PAL.tokens(n)["accent_text"].lower()}
            for sub in SUBJECTS:
                d = L.draw(sub, 1440, PAL.tokens(n)["accent"], None)["svg"]
                self.assertNotIn("rgb(", d)
                for h in set(re.findall(r'(?:fill|stroke)="(#[0-9a-f]{6})"', d)):
                    r, g, b = (int(h[i:i + 2], 16) for i in (1, 3, 5))
                    self.assertTrue((max(r, g, b) - min(r, g, b)) / 255 < CM.CHROMA_MIN or h in decl | acc, (n, sub["template"], h))
    def test_the_name_row_gives_each_country_one_colour_by_its_role(self):
        sub = SUBJECTS[6]; lay = L.row_layout(sub)
        self.assertEqual([t["role"] for t in lay["tiles"]], ["target", "contrast"])      # the two places a headline names, no other member (12-04)
        t = PAL.tokens("porcelain"); d = L.draw(sub, 1440, t["accent"], None)["svg"].lower()
        self.assertIn(t["accent"].lower(), d); self.assertIn("#3b3732", d)      # the red one, and the second named one in the ink
    def test_no_step_is_made_up(self):
        self.assertEqual(L.accent_dark("palm", "#D4A017"), PAL.tokens("palm")["accent_text"].lower()); self.assertEqual(L.accent_dark(None, "#C8102E"), "#c8102e")
        self.assertEqual(L.declared("palm"), []); self.assertEqual(len(L.declared("porcelain")), 4)
        self.assertFalse(hasattr(L, "shade_of")); self.assertFalse(hasattr(L, "ramp_of"))


if __name__ == "__main__":
    unittest.main(verbosity=1)
