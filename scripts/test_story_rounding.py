#!/usr/bin/env python3
"""(12-01) A difference worked out from the unrounded data can differ in its last digit from the two rounded ends its section prints;
story.rounding_off finds such a section (its words: story.ROUNDING_WORD, no number), printed once at the page's sources. Two shapes from
the 11-30 pages: q4's dots (the change note's two ends printed by the dots under keys of their own) and q3's words (a total's two ends
in the head, its fall in the analysis); each also with numbers that agree, which gets no line."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "runtime", "leaves_py"))
import facts as FX  # noqa: E402
import story  # noqa: E402
from words import WORDS  # noqa: E402

Q4_FACTS = {"mv_ch_chn": {"op": "minus", "a": "mv_c1_chn", "b": "mv_c0_chn", "fmt": "story_delta"},
            "mv_c1_chn": {"op": "last", "fmt": "t"}, "mv_c0_chn": {"op": "last", "fmt": "t"},
            "mv_a_chn": {"op": "value", "fmt": "t"}, "mv_b_chn": {"op": "value", "fmt": "t"}}
Q4_LEAF = {"rows": [{"code": "CHN", "a": "fact:mv_a_chn", "b": "fact:mv_b_chn"}],
           "end_notes": [{"code": "CHN", "head": [{"src": "fact:mv_ch_chn.n", "bold": True}]}]}


def q4_ledger(change):
    return {"fact:mv_a_chn": "7.8 吨", "fact:mv_a_chn.n": "7.8", "fact:mv_b_chn": "9.3 吨", "fact:mv_b_chn.n": "9.3",
            "fact:mv_c0_chn": "7.8 吨", "fact:mv_c0_chn.n": "7.8", "fact:mv_c1_chn": "9.3 吨", "fact:mv_c1_chn.n": "9.3",
            "fact:mv_c0_chn.t.y": "2016", "fact:mv_ch_chn": f"{change} 吨", "fact:mv_ch_chn.n": change}


Q3_FACTS = {"tr_d": {"op": "minus", "a": "tr_0", "b": "pool_t", "fmt": "story_delta"}, "tr_0": {"fmt": "gwh"}, "pool_t": {"fmt": "gwh"}}
Q3_HEAD = ('2015 年至 2024 年，合计从 <b class="n"><span data-src="fact:tr_0.w">2,850,640</span></b> 降至 '
           '<b class="n"><span data-src="fact:pool_t.w">2,772,717</span></b> 吉瓦时')


def q3_analysis(w):
    return f'其间合计减少 <b class="n"><span data-src="fact:tr_d.w">{w}</span></b> 吉瓦时。'


def q3_ledger(w, n):
    return {"fact:tr_0": "2,850,640.4 吉瓦时", "fact:tr_0.n": "2,850,640.4", "fact:tr_0.w": "2,850,640", "fact:tr_0.r": "2,850,640",
            "fact:pool_t": "2,772,716.7 吉瓦时", "fact:pool_t.n": "2,772,716.7", "fact:pool_t.w": "2,772,717", "fact:pool_t.r": "2,772,717",
            "fact:tr_d": f"{n} 吉瓦时", "fact:tr_d.n": n, "fact:tr_d.w": w}


class RoundingNote(unittest.TestCase):
    def tearDown(self): FX.LEDGER = None

    def test_the_word_holds_no_digit(self):
        self.assertIn(story.ROUNDING_WORD, WORDS)
        self.assertFalse(any(ch.isdigit() for ch in WORDS[story.ROUNDING_WORD]))

    def test_q4_dots_change_off_by_its_last_digit(self):
        FX.LEDGER = q4_ledger("1.6")
        self.assertTrue(story.rounding_off({"facts": Q4_FACTS}, ("", "", "", ""), Q4_LEAF))
        FX.LEDGER = q4_ledger("1.5")
        self.assertFalse(story.rounding_off({"facts": Q4_FACTS}, ("", "", "", ""), Q4_LEAF))

    def test_q3_words_fall_off_by_one(self):
        FX.LEDGER = q3_ledger("77,924", "77,923.6")
        self.assertTrue(story.rounding_off({"facts": Q3_FACTS}, (Q3_HEAD, "", q3_analysis("77,924"), ""), {}))
        FX.LEDGER = q3_ledger("77,923", "77,923.4")
        self.assertFalse(story.rounding_off({"facts": Q3_FACTS}, (Q3_HEAD, "", q3_analysis("77,923"), ""), {}))

    def test_ends_not_printed_or_no_ledger_say_nothing(self):
        FX.LEDGER = q3_ledger("77,924", "77,923.6")
        self.assertFalse(story.rounding_off({"facts": Q3_FACTS}, ("", "", q3_analysis("77,924"), ""), {}))   # the ends are not in the section
        FX.LEDGER = None
        self.assertFalse(story.rounding_off({"facts": Q3_FACTS}, (Q3_HEAD, "", q3_analysis("77,924"), ""), {}))

    def test_printed_number(self):
        self.assertEqual(story.printed_number("2,850,640 吉瓦时"), (2850640.0, 0))
        self.assertEqual(story.printed_number("−1.9 吨"), (-1.9, 1))
        self.assertEqual(story.printed_number("约"), (None, 0))


class RoundingNoteOnThePage(unittest.TestCase):
    """The real child draws the page (test_story_findings fixtures): q4's dots print 16.2 -> 14.2 with a change of 2.1 (2.0 from the
    printed ends), q1's least mover 10.3 -> 14.8 with a rise of 4.4 (10.326 -> 14.751 in the rows): the page's sources hold the word,
    once, and no section does. The late riser at a rise of 29.95 (10.3 -> 44.7, up 34.4; the level's 20.0 -> 29.7, up 9.7; the rank's
    65.4 over 29.7 by 35.7) prints differences that its printed ends give, and holds none (at 30.0 its riser prints 10.3 -> 44.8, up 34.4:
    a line)."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, os.path.join(ROOT, "scripts"))
        import test_story_findings as T
        cls.T = T; T.FN.COLUMN_MEMBERS = T.COLUMN_MEMBERS_ON

    @classmethod
    def tearDownClass(cls): cls.T.FN.COLUMN_MEMBERS = 10 ** 6

    def page(self, mk):
        req, names = mk()
        picks = ["rank", "movers", "level", "map"] if "points" in req else ["rank", "movers", "level"]
        return self.T.Findings._page(self, req, names, picks)[3]

    def test_q4_and_q1_say_it_once_at_the_sources(self):
        w = WORDS[story.ROUNDING_WORD]
        for mk in (self.T.column_q4, self.T.column_q1, lambda: self.T.column_q1_late(30.0)):
            page = self.page(mk)
            self.assertEqual(page.count(w), 1)
            self.assertIn(w, page.split("<footer>", 1)[1].split("</footer>", 1)[0])

    def test_a_page_that_agrees_says_nothing(self):
        self.assertEqual(self.page(lambda: self.T.column_q1_late(29.95)).count(WORDS[story.ROUNDING_WORD]), 0)

if __name__ == "__main__":
    unittest.main()
