"""Tests of the lead scene (runtime/illus_hero/lead_scene.py, scene_gate.py), moved from the critic window's prototype (12-03) and adapted to its request: the
page-tree input is gone, the child gets a subject {look, template, lit, others, family, direction, seed, identity}. No browser here; the pixel self-checks (the
prototype's check.py on the shipped markup: 1, 3, 4, 7, 8, 9, 10 incl. self-check 10, focus colour distance >= 85%) are scripts/test_lead_scene_pixels.py.
Self-check 5 (a fact changes nothing) is the subject test: the subject carries no value (any other key is refused), the picture is the same bytes whatever the
seed's parity picks nothing of, and the module reads no value. Run: python3 -I -B scripts/test_lead_scene.py
The prototype's checks that stay out: its self-check 6 (labels are page names: the picture has no text now) and the tree-driven tests (a name table, a caption of fact
spans, the lead's kinds): the page owns names and figures."""
import copy
import os
import re
import sys
import tempfile
import unittest
import zlib
import struct
import shutil

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
HERO = os.path.join(HERE, "..", "runtime", "illus_hero"); sys.path.insert(0, HERO)
import lead_scene as L  # noqa: E402
import scene_gate as G  # noqa: E402
import identity as ID  # noqa: E402
import scene_pixel_checks as C  # noqa: E402
import lead_scene_novelty as N  # noqa: E402
sys.path.append(os.path.join(HERE, "..", "runtime", "leaves_py"))
import palette as PAL  # noqa: E402

CHROME = C.bake.chrome()
need_chrome = unittest.skipUnless(CHROME, "no Chrome or Chromium installed: the pixel self-checks are skipped")
SETS = {n: PAL.tokens(n)["accent"] for n in PAL.NAMES}
GREYACC = "#c8102e"                      # no set's highlight: the greys stay (the prototype's baseline)
WORK = tempfile.mkdtemp(prefix="lead-scene-")      # under TMPDIR; this folder only is removed at exit
import atexit  # noqa: E402
atexit.register(shutil.rmtree, WORK, True)


def sub(template, lit, others=(), **kw):
    return {"look": "scene", "template": template, "lit": list(lit), "others": list(others), **kw}


Q4 = sub("event_up_down", ["CN"], ["US"], direction="up", seed=0, family="power")
Q4H = dict(Q4, seed=1, identity="none")      # the harbour: drawn where no identity is asked (with the two sides' identity the plant is drawn, 12-03)
Q3 = sub("island_plant", ["CY"], [], family="power")
Q2 = sub("refinery", ["EU"], [], family="oil")
Q3TOP = sub("cooling_towers", ["FR"], ["EU", "DE", "IT", "ES", "PL", "NL"], family="nuclear")
ROW = sub("identity_row", ["IN"], ["BR"])      # at most the two places a headline names (12-04)
COLS = {"max": 7, "sides": [{"code": "US", "end": "fact:sm_us", "change": "fact:dlo", "levels": 7, "moved": 1}, {"code": "CN", "end": "fact:sm_cn", "change": "fact:dhi", "levels": 5, "moved": 1}]}
Q4C = dict(Q4, columns=COLS)      # q4's 13.6 and 9.3 at max 7: 7 and 5 levels, one taken down and one built (findings.scene_columns)
SY = sub("aerial_intake", ["SY"], ["AF", "VE", "TR"], family="asylum")


class Subject(unittest.TestCase):
    def test_none_without_page_red(self): self.assertTrue(L.draw(dict(Q3, lit=[]), 1440, GREYACC, None).get("none"))
    def test_unknown_template_is_refused(self): self.assertTrue(L.draw(dict(Q3, template="harbour"), 1440, GREYACC, None).get("refused"))
    def test_no_text_in_the_picture(self):
        for s in (Q4, Q4H, Q3, Q2, Q3TOP, SY, ROW):
            d = L.draw(s, 1440, SETS["palm"], None); self.assertNotRegex(d["svg"], r"<text|<image|data:"); self.assertNotIn("<svg", d["svg"]); self.assertTrue(d["svg"].startswith('<g transform="scale('))
    def test_event_with_several_others_draws_the_first(self):
        self.assertEqual(L.draw(dict(Q4, others=["US", "DE"]), 1440, GREYACC, None)["svg"], L.draw(Q4, 1440, GREYACC, None)["svg"])
    def test_none_without_direction(self): self.assertTrue(L.draw(dict(Q4, direction=None), 1440, GREYACC, None).get("none"))
    def test_none_for_two_lit_in_a_one_subject_template(self): self.assertTrue(L.draw(dict(Q3, lit=["CY", "MT"]), 1440, GREYACC, None).get("none"))
    def test_event_red_must_be_rising(self): self.assertTrue(L.draw(dict(Q4, direction="down"), 1440, GREYACC, None).get("none"))
    def test_caption_is_empty_and_the_picture_names_no_fact(self):
        for s in (Q4, Q3, Q2, Q3TOP, SY, ROW): self.assertEqual(L.draw(s, 1440, GREYACC, None)["caption"], "")
    def test_injected_image_is_caught(self):
        bad = '<svg xmlns="http://www.w3.org/2000/svg"><image href="data:image/png;base64,AAAA" width="1" height="1"/></svg>'
        with self.assertRaises(ValueError): G.flatten(bad, 10, 10)
        self.assertTrue(re.search(r"<image|data:", L.build(Q3, GREYACC)["svgs"]["scene"].replace("</svg>", '<image href="data:image/png;base64,AAAA"/></svg>')))
    def test_png_decoder_roundtrip(self):
        def chunk(t, d): return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
        raw = b"".join(b"\0" + b"".join(bytes([x, y, 7]) for x in range(3)) for y in range(2))
        png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 3, 2, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")
        p = os.path.join(WORK, "t.png"); open(p, "wb").write(png); w, h, ch, rows = C.load_png(p); self.assertEqual((w, h, ch), (3, 2, 3)); self.assertEqual(list(rows[1][3:6]), [1, 1, 7])
    # self-check 5: nothing is scaled or counted from a fact value
    def test_self_check_5_the_subject_carries_no_value(self):
        for k in ("value", "facts", "share", "count", "values", "members"): self.assertTrue(L.draw(dict(Q3TOP, **{k: 59}), 1440, GREYACC, None).get("refused"), k)
    def test_self_check_5_picture_is_the_same_bytes_whatever_the_page_says(self):
        for s in (Q3, Q2, Q3TOP, SY, ROW, Q4):
            a = L.draw(dict(s, seed=0), 1440, SETS["porcelain"], None)["svg"]; self.assertEqual(L.draw(dict(s, seed=0, family=None), 1440, SETS["porcelain"], None)["svg"], a)
            self.assertEqual(L.draw(dict(s, seed=0), 1440, SETS["porcelain"], None)["svg"], a)      # same request, same bytes
        for seed in (0, 2, 4, 1000): self.assertEqual(L.draw(dict(Q3TOP, seed=seed), 1440, SETS["porcelain"], None)["svg"], L.draw(dict(Q3TOP, seed=0), 1440, SETS["porcelain"], None)["svg"])
    def test_self_check_5_the_module_reads_no_value(self):
        src = open(os.path.join(HERO, "lead_scene.py"), encoding="utf-8").read(); code = "\n".join(l for l in src.split("\n") if not l.lstrip().startswith("#"))
        for pat in (r'\["facts"\]', r'\["value"\]', r'\.get\("value"', r'\.get\("facts"', r"float\(subject", r"int\(subject"): self.assertFalse(re.search(pat, code), pat)
    def test_tower_counts_are_constants(self):
        for share_like in (0, 1):
            s = L.build(dict(Q3TOP, seed=share_like), SETS["porcelain"])["svgs"]["scene"]
            self.assertEqual(s.count('data-role="target" data-part="cooling_tower_side"'), L.N_FR); self.assertEqual(s.count('data-role="other" data-part="cooling_tower_side"'), L.N_REST)
        self.assertEqual(s.count('data-part="reactor_dome"'), 2); self.assertEqual(L.build(Q3TOP, GREYACC)["meta"]["fact_driven"], [])
    def test_big_plant_is_at_least_55pct_of_height(self):
        sc = L.build(Q3TOP, SETS["porcelain"])["scene"]; bb = [p["bbox"] for p in sc.pieces if p["role"] == "target" and p["name"] == "cooling_tower_side"]
        self.assertGreaterEqual((430 - min(b[1] for b in bb)) / 560, 0.55)
    def test_malformed_subjects_are_refused(self):
        for bad in (dict(Q3, extra=1), dict(Q3, lit="CY"), dict(Q3, lit=["c y"]), dict(Q3, lit=[""]), dict(Q3, others=["CY"]), dict(Q3, seed=-1), dict(Q3, seed=True), dict(Q3, identity="all"), dict(Q3, direction="left"),
                    dict(Q3, look="etch"), dict(Q3, family=""), "x", None):
            self.assertTrue(L.draw(bad, 1440, GREYACC, None).get("refused"), bad)
        for w in (100, 5000, 1440.5, "1440", True): self.assertTrue(L.draw(Q3, w, GREYACC, None).get("refused"), w)
        for a in ("red", "#12", None): self.assertTrue(L.draw(Q3, 1440, a, None).get("refused"), a)


class Colours(unittest.TestCase):
    def test_grey_keeps_the_greys_and_the_accent_replaces_the_red(self):
        self.assertEqual(L.recolor('fill="#a39d92"', None, "#112233"), 'fill="#a39d92"'); self.assertEqual(L.recolor('fill="#c8102e"', None, "#112233"), 'fill="#112233"')
    def test_red_maps_to_the_accent_and_none_left(self):
        for n in SETS:
            o = L.build(Q4H, SETS[n])["svgs"]["scene"].lower(); self.assertNotIn("#c8102e", o); self.assertIn(SETS[n].lower(), o)
    def test_greys_become_the_sets_declared_classes_not_grey(self):
        d = L.draw(Q4H, 1440, SETS["porcelain"], None)["svg"].lower(); self.assertTrue(any(c in d for c in L.declared("porcelain")))
        pd = L.draw(Q4H, 1440, SETS["palm"], None)["svg"].lower(); self.assertGreater(pd.count("#d6d1c7"), d.count("#d6d1c7"))      # palm declares no class: its greys stay neutral
    def test_the_set_is_leaves_palette_not_a_second_palette(self):
        self.assertFalse(os.path.exists(os.path.join(HERO, "palette.py"))); self.assertIs(L.leaves_palette().NAMES, L.leaves_palette().NAMES)
        for n in SETS: self.assertEqual(L.preset_of(SETS[n]), n); self.assertTrue(all(c in str(PAL.preset(n)).lower() for c in L.declared(n)))
        self.assertIsNone(L.preset_of(GREYACC))
    def test_ground_is_the_colour_sets_paper_or_the_given_one(self):
        self.assertIn(PAL.preset("palm")["BG"], L.build(Q3, SETS["palm"])["svgs"]["scene"]); self.assertIn("#123456", L.build(Q3, SETS["palm"], "#123456")["svgs"]["scene"])


class Registered(unittest.TestCase):
    def test_identity_registered_for_us_cn_as_landmarks_and_no_flag(self):
        s = L.build(Q4, GREYACC)["svgs"]["scene"]
        for k in ("skyline:manhattan", "skyline:pudong"): self.assertIn(k, s)
        for k in ("flag:", "flagbg:", "rgb("): self.assertNotIn(k, s)
    def test_unregistered_code_gets_no_identity_piece(self):
        s = L.build(sub("event_up_down", ["MX"], ["ZA"], direction="up", seed=0), GREYACC)["svgs"]["scene"]; self.assertNotIn("skyline:", s)
    def test_identity_off_matches_noid_render(self):
        a = L.build(dict(Q4, identity="none"), GREYACC)["svgs"]["scene"]; b = L.build(Q4, GREYACC)["svgs"]["noid"]; self.assertEqual(a, b)
    def test_all_eight_q4_countries_registered(self):
        for k in ("US", "CN", "ID", "IN", "BR", "PK", "BD", "NG"): self.assertIn(k, L.IDENT)
    def test_identity_json_holds_landmarks_only(self):
        for k, v in L.IDENT.items():
            if k.startswith("_"): continue
            self.assertEqual(set(v), {"skyline"}, k); self.assertIn(v["skyline"], ID.SKY)
        for gone in ("flag", "face", "flag_palette", "ASPECT", "BG_OPACITY"): self.assertFalse(hasattr(ID, gone), gone)
    def test_no_template_draws_a_flag_or_a_real_colour(self):
        for s in (Q4, Q4H, Q3, Q2, Q3TOP, SY, ROW, dict(Q4, contrast=["US"])):
            for n in SETS:
                b = L.build(s, SETS[n])["svgs"]["scene"]; self.assertNotIn("rgb(", b, s["template"]); self.assertNotRegex(b, r'data-id="flag', s["template"])
    def test_cooling_has_landmarks_and_no_backdrop(self):
        s = L.build(Q3TOP, SETS["porcelain"])["svgs"]["scene"]; self.assertIn("skyline:paris", s); self.assertNotIn("flagbg", s)
    def test_cooling_unregistered_subject_has_no_identity_and_still_draws(self):
        d = L.draw(dict(Q3TOP, lit=["ZZ"], others=[]), 1440, SETS["porcelain"], None); self.assertIn("svg", d)
    def test_aerial_pens_and_limits(self):
        for n in (1, 2, 4): self.assertIn("svg", L.draw(sub("aerial_intake", ["SY"], ["AF", "VE", "TR", "BD"][:n]), 1440, GREYACC, None))
        r = L.build(sub("aerial_intake", ["SY"], ["AF", "VE", "TR", "BD", "IN", "PK"]), GREYACC); self.assertEqual(r["svgs"]["scene"].count('data-part="box_top"') > 0, True)      # more origins than pens: the first four others
        self.assertIn("svg", L.draw(sub("aerial_intake", ["SY"], ["AF", "VE", "TR", "BD", "IN", "PK"]), 1440, GREYACC, None)); self.assertTrue(L.draw(sub("aerial_intake", ["SY"], []), 1440, GREYACC, None).get("none"))
    def test_identity_row_has_no_scene_objects_no_bar_and_no_frame(self):
        r = L.build(ROW, SETS["palm"]); self.assertLessEqual({p["name"] for p in r["scene"].pieces}, {"landmark", "name_dot"})
        self.assertEqual([p["role"] for p in r["scene"].pieces].count("target"), 1)       # the page-red tile only
        for part in ("thermal_plant", "tower_crane", "tanker_ship", "distillation", "oil_tank", "cooling_tower_side", "box_top", 'data-part="bar"', 'fill="none"'): self.assertNotIn(part, r["svgs"]["scene"])      # no frame, no bar
    def test_identity_row_a_code_without_a_landmark_is_a_name_tile_never_an_empty_one(self):
        r = L.build(sub("identity_row", ["IN"], ["ZZ"]), GREYACC); names = [p["name"] for p in r["scene"].pieces]
        self.assertEqual(names.count("landmark"), 1); self.assertEqual(names.count("name_dot"), 1); self.assertEqual(len(names), 2)
        lay = L.row_layout(sub("identity_row", ["IN"], ["ZZ", "fossil", "BR", "PK"])); self.assertEqual([t["code"] for t in lay["tiles"]], ["IN", "ZZ", "fossil", "BR", "PK"])      # the geometry alone
        self.assertEqual([t["landmark"] for t in lay["tiles"]], ["agra", None, None, "rio", "islamabad"])
    def test_identity_row_draws_for_any_red_code(self):
        for lit, others in ((["IN"], []), (["IN"], ["BR"]), (["ZZ"], ["IN"]), (["ZZ"], ["YY"]), (["AF"], ["SY"])):
            d = L.draw(sub("identity_row", lit, others), 1440, GREYACC, None); self.assertIn("svg", d, (lit, others)); self.assertNotRegex(d["svg"], r"<text")
        for lit, others in ((["ZZ"], ["IN", "BR", "PK"]), (["AF"], ["SY", "VE"])):      # (12-04) more than the two places a headline names: no row at all, never a list of members
            self.assertIn("at most 2", L.draw(sub("identity_row", lit, others), 1440, GREYACC, None).get("none", ""), (lit, others))
        self.assertTrue(L.draw(sub("identity_row", [], ["IN"]), 1440, GREYACC, None).get("none"))
        d = L.build(dict(ROW, identity="none"), GREYACC); self.assertEqual({p["name"] for p in d["scene"].pieces}, {"name_dot"})      # no identity: dots and names
    def test_greece_is_el_and_alpha3_codes_reach_their_entry(self):
        for a3, a2 in (("CHN", "CN"), ("USA", "US"), ("IND", "IN"), ("FRA", "FR")): self.assertIs(L.ident(a3), L.IDENT[a2])
        self.assertIsNone(L.ident("_alias")); self.assertIsNone(L.ident("ZZZ")); self.assertIsNone(L.ident("EL"))      # Greece: no landmark, its name alone
    def test_the_row_holds_at_most_max_tiles(self):
        self.assertEqual(L.MAX_TILES, 2)
        self.assertTrue(L.draw(sub("identity_row", ["IN"], ["BR", "PK", "CN", "US", "ID", "NG", "BD", "FR", "DE", "IT"]), 1440, GREYACC, None).get("none"))      # 12-04: not the first eight in the page's order
        self.assertEqual(len(L.build(sub("identity_row", ["IN"], ["BR"]), GREYACC)["scene"].pieces), 2)
    def test_lead_chart_is_no_picture(self):
        """(12-04) the lead chart opens the page: the child draws nothing (run_hero: not_drawn) and no name row stands in."""
        d = L.draw(sub("lead_chart", ["SE"], []), 1440, GREYACC, None); self.assertIn("lead chart", d.get("none", "").replace("_", " "), d)
        self.assertTrue(L.draw(sub("lead_chart", [], []), 1440, GREYACC, None).get("none"))


class NameRow(unittest.TestCase):
    """The name row (12-03: the q1 row of 8 flags over a band with a bar under each read as a progress bar; user 22:40: no flags): one tile a code, its landmark
    (or a dot) in its ONE colour and the page's name beside it on one line; at most ROW_COLS a line, the lines balanced and centred; nothing from a value."""
    def test_lines_are_balanced_and_tiles_do_not_overlap(self):
        for n, want in ((1, [1]), (3, [3]), (4, [4]), (5, [3, 2]), (7, [4, 3]), (8, [4, 4])):
            codes = ["US", "FR", "IT", "ES", "PL", "IN", "SE", "AT"][:n]; lay = L.row_layout(sub("identity_row", codes[:1], codes[1:]))
            ys = [t["text"][1] for t in lay["tiles"]]; self.assertEqual([ys.count(y) for y in dict.fromkeys(ys)], want, n)
            for a, b in zip(lay["tiles"], lay["tiles"][1:]):
                if a["text"][1] == b["text"][1]: self.assertLess(a["box"][2], b["box"][0])
            for t in lay["tiles"]:
                self.assertTrue(t["box"][0] <= t["mark"][0] < t["mark"][2] < t["text"][0] < t["box"][2], t); self.assertTrue(0 <= t["box"][0] and t["box"][2] <= lay["W"])
                self.assertTrue(t["box"][1] <= t["mark"][1] and t["mark"][3] <= t["box"][3] <= lay["H"])
            row1 = [t for t in lay["tiles"] if t["text"][1] == ys[0]]; self.assertAlmostEqual(row1[0]["box"][0], lay["W"] - row1[-1]["box"][2], delta=0.2)      # centred
    def test_one_colour_a_country_by_its_role(self):
        self.assertEqual([t["role"] for t in L.row_layout(sub("identity_row", ["IN"], ["US", "BR", "ZZ"], contrast=["US"]))["tiles"]], ["target", "contrast", "other", "other"])      # the geometry
        s = sub("identity_row", ["IN"], ["US"], contrast=["US"]); lay = L.row_layout(s)
        self.assertEqual([t["role"] for t in lay["tiles"]], ["target", "contrast"])
        r = L.build(s, SETS["porcelain"]); acc = SETS["porcelain"].lower()
        for p in r["scene"].pieces:
            fills = set(re.findall(r'fill="(#[0-9a-fA-F]{6})"', p["svg"])) - {"#f7f6f2"}
            want = {"target": "#c8102e", "contrast": "#3b3732", "other": "#a39d92"}[p["role"]]; self.assertEqual(fills, {want}, p["name"])      # before recolor: one tone a tile
        self.assertIn(acc, r["svgs"]["scene"].lower()); self.assertNotIn("#c8102e", r["svgs"]["scene"].lower())
    def test_contrast_is_one_of_the_others_at_most_one(self):
        self.assertTrue(L.draw(sub("identity_row", ["IN"], ["US"], contrast=["CN"]), 1440, GREYACC, None).get("refused"))
        self.assertTrue(L.draw(sub("identity_row", ["IN"], ["US", "BR"], contrast=["US", "BR"]), 1440, GREYACC, None).get("refused"))
    def test_same_codes_same_layout_whatever_the_template_and_seed(self):
        a = L.row_layout(sub("identity_row", ["VE"], ["SY", "AF"])); b = L.row_layout(sub("event_up_down", ["VE"], ["SY", "AF"], direction="up", seed=7)); self.assertEqual(a, b)


class EventVariant(unittest.TestCase):
    def test_the_plant_carries_the_two_sides_identity_the_harbour_only_without_one(self):
        self.assertEqual(L.build(dict(Q4, seed=1), GREYACC)["template"], "event_up_down/plant")      # identity asked: one side building, one taken down (the q4 sample)
        self.assertEqual(L.build(Q4H, GREYACC)["template"], "event_up_down/harbour")
        s = L.build(dict(Q4, lit=["CHN"], others=["USA"]), GREYACC)["svgs"]["scene"]; self.assertIn("skyline:pudong", s); self.assertIn("skyline:manhattan", s)      # World Bank codes
    def test_the_two_subject_event_paints_the_falling_stack_in_the_ink(self):
        b = L.build(dict(Q4, contrast=["US"]), SETS["porcelain"]); two = [p for p in b["scene"].pieces if p["role"] == "contrast"]
        self.assertGreater(len(two), 3); self.assertTrue(all("--ac:#3b3732" in p["svg"] for p in two))
        self.assertFalse([p for p in L.build(Q4, SETS["porcelain"])["scene"].pieces if p["role"] == "contrast"])


class EventColumns(unittest.TestCase):
    """(12-04, the q4 judges: the US 13.6 stood four levels, China 9.3 nine) the up-and-down scene's two columns stand the levels the subject's columns give
    (findings.scene_columns counts them from the facts it names), the falling side's taken-down levels on the ground, the rising side's newest on the hook;
    without columns the scene draws the building and the taking down alone: no column."""
    def rings(self, s):
        ps = L.build(s, GREYACC)["scene"].pieces
        left = [p for p in ps if p["name"] == "chimney_ring" and p["role"] != "target"]; right = [p for p in ps if p["name"] == "chimney_ring" and p["role"] == "target"]
        ground = lambda xs: sum(1 for p in xs if p["bbox"][3] > 470)
        return len(left) - ground(left), ground(left), len(right), ps
    def test_the_levels_are_the_subjects_counts(self):
        for nl, ml, nr, mr in ((7, 1, 5, 1), (5, 2, 7, 3), (2, 4, 7, 1)):
            cols = {"max": 7, "sides": [dict(COLS["sides"][0], levels=nl, moved=ml), dict(COLS["sides"][1], levels=nr, moved=mr)]}
            stand, down, right, ps = self.rings(dict(Q4, columns=cols))
            self.assertEqual((stand, down, right), (nl, ml, nr), (nl, ml, nr, mr))
            self.assertEqual(sum(1 for p in ps if p["name"] == "chimney_cap"), 1)
    def test_the_taller_column_is_the_larger_value(self):
        ps = L.build(Q4C, GREYACC)["scene"].pieces
        top = lambda role: min(p["bbox"][1] for p in ps if p["name"] in ("chimney_ring", "chimney_cap") and (p["role"] == "target") == role and p["bbox"][3] <= 470)
        base = lambda role: max(p["bbox"][3] for p in ps if p["name"] == "chimney_base" and (p["role"] == "target") == role)
        self.assertGreater(base(False) - top(False), base(True) - top(True) - 30)      # the US (7) at least as tall as China (5, its hook ring 22 over it)
    def test_without_columns_no_column_stands(self):
        stand, down, right, ps = self.rings(Q4)
        self.assertEqual((stand, down), (0, 3)); self.assertEqual(right, 2)      # one ring on the hook, one waiting: the action alone
        self.assertFalse([p for p in ps if p["name"] == "chimney_cap"])
    def test_malformed_columns_are_refused(self):
        bad = [dict(COLS, max=13), dict(COLS, sides=COLS["sides"][:1]), dict(COLS, sides=COLS["sides"][::-1]), dict(COLS, extra=1),
               dict(COLS, sides=[dict(COLS["sides"][0], levels=8), COLS["sides"][1]]), dict(COLS, sides=[COLS["sides"][0], dict(COLS["sides"][1], moved=6)]),
               dict(COLS, sides=[dict(COLS["sides"][0], end=13.6), COLS["sides"][1]]), dict(COLS, sides=[dict(COLS["sides"][0], value=13.6), COLS["sides"][1]])]
        for c in bad: self.assertTrue(L.draw(dict(Q4, columns=c), 1440, GREYACC, None).get("refused"), c)
        self.assertTrue(L.draw(dict(Q3, columns=COLS), 1440, GREYACC, None).get("refused"))      # event_up_down only
        self.assertEqual(L.build(dict(Q4C, identity="none", seed=1), GREYACC)["template"], "event_up_down/plant")      # the columns stand in the plant, never the harbour
        self.assertIn("svg", L.draw(Q4C, 1440, GREYACC, None))


class FallBack(unittest.TestCase):
    def test_fell_back_is_the_name_row_of_the_same_codes_with_landmarks(self):
        s = dict(Q4, direction="down"); self.assertTrue(L.draw(s, 1440, GREYACC, None).get("none"))
        f = L.fell_back(s); self.assertEqual((f["template"], f["direction"], f["identity"], f["lit"], f["others"]), ("identity_row", None, "landmarks", ["CN"], []))      # no second named place: the red one alone
        self.assertIn("svg", L.draw(f, 1440, GREYACC, None)); self.assertEqual(L.fell_back(dict(Q4, identity="none"))["identity"], "landmarks")
        # (12-04) the row names the headline's places only: the red one and the two-subject page's second, never the members after them; no columns
        f = L.fell_back(dict(Q4C, direction="down", others=["US", "DE", "FR", "IT"], contrast=["US"])); self.assertEqual((f["lit"], f["others"], "columns" in f), (["CN"], ["US"], False))
        self.assertIn("svg", L.draw(f, 1440, GREYACC, None))
        self.assertFalse(hasattr(L, "flag_zones"))


class Gate(unittest.TestCase):
    def test_every_template_passes_the_hero_gate_in_every_set_and_identity(self):
        for s in (Q4, Q4C, Q4H, Q3, Q2, Q3TOP, SY, ROW):
            for idn in L.IDENTITIES:
                for acc in list(SETS.values()) + [GREYACC]:
                    d = L.draw(dict(s, identity=idn), 1440, acc, None)
                    if "none" in d: continue
                    self.assertEqual(C.hero_faults(d["svg"]), [], (s["template"], idn, acc)); self.assertLess(len(d["svg"]), L.MAX_BYTES)
    def test_scale_width_and_height(self):
        d = L.draw(Q4, 720, SETS["palm"], None); self.assertEqual((d["w"], d["h"]), (720.0, 280.0)); self.assertTrue(d["svg"].startswith('<g transform="scale(0.50000)">'))
        self.assertEqual(L.draw(Q2, 1440, SETS["palm"], None)["h"], 400.0)
    def flat(self, inner): return G.flatten(f'<svg xmlns="http://www.w3.org/2000/svg">{inner}</svg>', 100, 100)
    def test_shapes_become_paths(self):
        for el in ('<rect x="1" y="2" width="30" height="20" fill="#112233"/>', '<polygon points="1,1 9,1 5,9" fill="#112233"/>', '<circle cx="5" cy="5" r="4" fill="#112233"/>',
                   '<ellipse cx="5" cy="5" rx="4" ry="2" fill="#112233"/>', '<line x1="0" y1="0" x2="9" y2="9" stroke="#112233" stroke-width="2"/>',
                   '<path d="M0,0 A5,5 0 0 1 10,0 Z" fill="#112233"/>'):
            out = self.flat(el); self.assertTrue(out.startswith("<path d="), out); self.assertEqual(C.hero_faults(out), [])
    def test_arc_is_curves_and_ends_on_the_point(self):
        out = self.flat('<path d="M0,0 A5,5 0 0 1 10,0" fill="none" stroke="#000000"/>'); self.assertIn("C", out); self.assertNotRegex(re.search(r'd="([^"]*)"', out).group(1), r"[Aa]"); self.assertRegex(re.search(r'd="([^"]*)"', out).group(1), r"10 0$")
    def test_transform_is_applied_and_stroke_scaled(self):
        out = self.flat('<g transform="translate(10,20) scale(2)"><line x1="0" y1="0" x2="5" y2="0" stroke="#000" stroke-width="1.5"/></g>'); self.assertIn("M10 20 L20 20", out); self.assertIn('stroke-width="3"', out)
    def test_clip_path_becomes_a_mask(self):
        out = self.flat('<clipPath id="c"><rect x="0" y="0" width="5" height="5"/></clipPath><rect x="0" y="0" width="9" height="9" fill="#000" clip-path="url(#c)"/>')
        self.assertIn("<mask", out); self.assertIn('mask="url(#m1)"', out); self.assertEqual(C.hero_faults(out), [])
    def test_dash_is_cut_into_subpaths(self):
        out = self.flat('<line x1="0" y1="0" x2="20" y2="0" stroke="#000" stroke-width="1" stroke-dasharray="4 4"/>'); self.assertEqual(out.count("M"), 3); self.assertNotIn("dasharray", out)
    def test_fill_and_stroke_opacity_split(self):
        out = self.flat('<rect width="5" height="5" fill="#111111" fill-opacity=".5" stroke="#222222" stroke-opacity=".25" stroke-width="1"/>'); self.assertEqual(out.count("<path"), 2); self.assertIn('opacity="0.5"', out); self.assertIn('opacity="0.25"', out)
    def test_evenodd_hole_winds_the_other_way(self):
        out = self.flat('<path d="M0,0 L10,0 L10,10 L0,10 Z M2,2 L8,2 L8,8 L2,8 Z" fill="#000" fill-rule="evenodd"/>'); self.assertIn("M2 8", out)      # the inner square starts at its reversed end
    def test_css_variables_and_filter_saturate_and_colours(self):
        out = self.flat('<g style="--ac:#336699"><rect width="5" height="5" style="fill:var(--ac,#999999)"/></g>'); self.assertIn('fill="#336699"', out)
        out = self.flat('<g style="filter:saturate(0)"><rect width="5" height="5" fill="rgb(255,0,0)"/></g>'); self.assertRegex(out, r'fill="#([0-9a-f]{2})\1\1"')
        self.assertEqual(G.colour("#abc"), "#aabbcc"); self.assertEqual(G.colour("white"), "#ffffff")
    def test_what_a_hero_cannot_hold_is_refused(self):
        for bad in ("<text>1</text>", '<image href="x" width="1" height="1"/>', '<rect width="1" height="1" fill="#000" style="mix-blend-mode:multiply"/>', '<rect width="1" height="1" fill="blue"/>', "<use/>", "<foo/>"):
            with self.assertRaises(ValueError): self.flat(bad)


class Novelty(unittest.TestCase):
    def test_novelty_flags_repeat(self):
        a = dict(page="q3", domain="energy", template="event_up_down/plant", main_parts=["thermal_plant", "chimney_ring"], palette="grey", viewpoint="iso_overview")
        b = dict(a, page="q4", palette="palm", viewpoint="close_up"); self.assertTrue(any("repeat template" in x for x in N.violations([a, b])))
    def test_novelty_flags_same_palette_and_viewpoint(self):
        a = dict(page="q3", domain="energy", template="x", main_parts=["a"], palette="palm", viewpoint="iso_overview"); b = dict(a, page="q4", template="y")
        v = N.violations([a, b]); self.assertTrue(any("palette" in x for x in v) and any("viewpoint" in x for x in v))
    def test_novelty_batch3_needs_3_viewpoints(self):
        es = [dict(page=f"p{i}", domain=d, template=f"t{i}", main_parts=[f"m{i}"], palette=p, viewpoint=v) for i, (d, p, v) in enumerate([("a", "porcelain", "iso_overview"), ("b", "palm", "close_up"), ("c", "wire", "iso_overview")])]
        self.assertTrue(any("fewer than 3" in x for x in N.violations(es)))
    def test_plan_batch_rotates_and_blocks_unimplemented(self):
        pl = N.plan_batch([dict(page=f"q{i}", domain="energy", template="t", main_parts=["m"]) for i in range(3)])
        self.assertEqual([p["viewpoint"] for p in pl], N.VIEWPOINTS); self.assertEqual(len({p["palette"] for p in pl}), 3)
        self.assertNotIn("blocked", pl[0]); self.assertIn("blocked", pl[1])


if __name__ == "__main__":
    unittest.main(verbosity=1)
