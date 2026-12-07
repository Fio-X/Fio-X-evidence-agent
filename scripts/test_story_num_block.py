"""(12-05, R15) The big-number block of the single-column story (story.py block_cells, findings.py column_block): inside its section's box after the section's last line (R4: the blank between sections stays one step),
one number of the section above's finding with the word table's label of that kind, never a quantity (absolute value and unit, not fact key) the h1, the lead, a headline or a section's first sentence prints, its label always naming a member the thesis or the section's finding is about,
at most two a page, none after the last section, none on a page of another layout, none with the knob num_block off.
On the q1 and q4 shapes of test_story_single_focus (the page child draws the real page).
Run: python3 -I -B scripts/test_story_num_block.py"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)
import findings as FN  # noqa: E402
import story  # noqa: E402
import test_story_findings as TSF  # noqa: E402
import test_story_single_focus as TSF1  # noqa: E402

BLK = re.compile(r'<div class="numblk"[^>]*>(.*?)</div></div>', re.S)
SEC = re.compile(r'<section class="sec" data-id="(\w+)" data-layout="col"[^>]*style="left:[\d.]+px;top:([\d.]+)px;width:[\d.]+px;height:([\d.]+)px"(.*?)</section>', re.S)


def page(mk, picks, cands=None, knob=None):
    """The column page with the findings' block candidates replaced by `cands` {section id: list} (None: as composed) and the knob set to `knob`."""
    old_b, old_c = FN.column_block, FN.compose
    knob = knob or "on"   # the default is off (fallback commit): the tests ask for the block
    if cands is not None: FN.column_block = lambda sid, facts, by_id: cands.get(sid, [])
    def comp(r):
        c = old_c(r)
        if knob: c["style"] = {**c["style"], "story_layout": {**c["style"]["story_layout"], "num_block": knob}}
        return c
    FN.compose = comp
    try: return TSF1.column_page(mk, picks)
    finally: FN.column_block, FN.compose = old_b, old_c


def blocks(h): return BLK.findall(h)
def gaps(h):
    b = [(float(t), float(x)) for _, t, x, _ in SEC.findall(h)]
    return [t2 - (t1 + h1) for (t1, h1), (t2, _) in zip(b, b[1:])]
def height(h): return float(re.search(r'class="story column"[^>]*height:([\d.]+)px', h)[1])
def text(x): return re.sub("<[^>]+>", "", x)


class NumBlock(unittest.TestCase):
    PICKS = ["rank", "movers", "level", "map"]
    # a ratio of the two ends (one_fell, late) and the highest member's value (pct): two data shapes, three pages
    PAGES = ((TSF.column_q1_one_fell, "倍"), (TSF.column_q1_late, "倍"), (TSF.column_q1_pct, "2025"))

    def test_each_shape_gains_a_block_inside_its_section_naming_its_subject(self):
        for mk, label in self.PAGES:
            h = page(mk, self.PICKS)[1]
            self.assertEqual(len(blocks(h)), 1, mk.__name__)
            self.assertRegex(blocks(h)[0], r'data-src="fact:[a-z0-9_]+')
            self.assertIn("瑞典", text(blocks(h)[0]))               # (c) the label names its member
            self.assertIn(label, text(blocks(h)[0]))
            secs = SEC.findall(h)
            holder = [sid for sid, _, _, inner in secs if "numblk" in inner]
            self.assertEqual(holder, [secs[0][0]])               # (a) in the first section's box (not the last), not between sections
            self.assertTrue(secs[0][3].rstrip().endswith("</div></section>") or "numblk" in secs[0][3][-700:])

    def test_the_blank_between_sections_is_one_step_and_the_page_grows_under_a_tenth_screen(self):
        for mk, _ in self.PAGES:
            on, off = page(mk, self.PICKS)[1], page(mk, self.PICKS, knob="off")[1]
            self.assertEqual(blocks(off), [])
            self.assertEqual(set(gaps(on)), {56.0}, gaps(on))                # R4: every gap one step, none above 120, spread 0
            self.assertEqual(gaps(on), gaps(off))                              # a page without a block keeps its old gaps exactly
            self.assertLessEqual(height(on) - height(off), 100, mk.__name__)  # 0.1 screen of 1000 px

    def test_the_quantity_is_compared_not_the_fact_key_and_a_sign_flip_is_a_repeat(self):
        q = story.quantity
        self.assertEqual(q("-294,385"), q("294,385")); self.assertEqual(q("\u2212294,385"), q("294,385"))
        self.assertNotEqual(q("294,385"), q("294,385 \u4eba")); self.assertNotEqual(q("4.4"), q("4.5"))
        self.assertIsNone(q("\u5927\u7ea6"))
        mk = TSF.column_q1   # the h1 prints the highest's value (r_se): the block of that fact repeats it, whatever the key, and is left out
        h = page(mk, self.PICKS, {"rank": [{"fact": "r_se", "subject": "SE", "label": {"word": "story.big.hi", "name": "SE", "year": {"src": "fact:r_se.t.y"}}}]})[1]
        self.assertEqual(blocks(h), [])

    def test_a_label_with_no_name_or_a_member_the_thesis_and_section_do_not_name_makes_no_block(self):
        mk = TSF.column_q1_late
        self.assertEqual(blocks(page(mk, self.PICKS, {"rank": [{"fact": "col_gap", "label": {"word": "story.big.range"}}]})[1]), [])
        far = {"fact": "mx", "subject": "NL", "label": {"word": "story.big.ratio", "name": "DE"}}   # DE is no member the h1 or the headline names
        self.assertEqual(blocks(page(mk, self.PICKS, {"rank": [far]})[1]), [])
        ok = {"fact": "mx", "subject": "SE", "label": {"word": "story.big.ratio", "name": "SE"}}
        self.assertEqual(len(blocks(page(mk, self.PICKS, {"rank": [ok]})[1])), 1)

    def test_no_candidate_no_block(self):
        for mk, _ in self.PAGES:
            self.assertEqual(blocks(page(mk, self.PICKS, {})[1]), [])

    def test_at_most_two_blocks_and_none_after_the_last_section(self):
        mk = TSF.column_q1_late
        ok = lambda k, w, who, **f: [{"fact": k, "subject": who, "label": {"word": w, "name": who, **f}}]
        cands = {"rank": ok("mx", "story.big.ratio", "SE"), "movers": ok("mv_dbig", "story.big.moved", "SE")}
        h = page(mk, self.PICKS, cands)[1]
        self.assertEqual(len(blocks(h)), 1)                                   # the movers section is last on this page: none under it
        self.assertEqual(story.BLOCK_MAX, 2)

    def test_the_knob_off_gives_none(self):
        for mk, _ in self.PAGES:
            self.assertEqual(blocks(page(mk, self.PICKS, knob="off")[1]), [])

    def test_a_page_of_another_layout_gets_none(self):
        for lay in ("side", "stack"):
            spec = {"hero": {"style": {"story_layout": {"layout": lay}}}}
            self.assertEqual(story.block_cells(spec, None, []), {})

    def test_the_findings_offer_named_candidates_by_kind(self):
        facts = {"so_rk_k": {"op": "times"}, "col_gap": {"op": "minus"}, "mv_dbig": {"op": "minus"}, "mx": {"op": "times"}, "r_se": {"op": "value"}, "r_nl": {"op": "value"}}
        by_id = {"rank": {"about": ["SE", "NL"]}, "movers": {"about": ["SE", "NL"]}, "map": {"about": ["DE", "NL"]}}
        self.assertEqual([c["fact"] for c in FN.column_block("rank", facts, by_id)], ["so_rk_k", "mx", "r_se", "r_nl"])
        self.assertEqual([c["label"]["word"] for c in FN.column_block("movers", facts, by_id)], ["story.big.moved"])
        self.assertEqual([c["fact"] for c in FN.column_block("map", facts, by_id)], ["mx"])
        self.assertEqual(FN.column_block("level", facts, by_id), [])
        for sid in ("rank", "movers", "map"):
            for c in FN.column_block(sid, facts, by_id): self.assertTrue(c["label"].get("name") and c["subject"] == c["label"]["name"])


if __name__ == "__main__":
    unittest.main()
