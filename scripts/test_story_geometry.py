"""The column page's geometry (layout plan 12-03, LAYOUT-SPEC R1, R2 size, R3, R4), judged by program on the page the real page child draws
(test_story_single_focus.column_page) from its CSS and the boxes the layout placed; nothing here needs Chrome:
  - the content is as wide as the panel layer 1 hands the page: the story box, every section's box, the set-piece's width and the lead chart (COLUMN_OPEN); the other wide pictures stay at COLUMN_LOOK;
  - R1 the headline is 56-66 px, set in at most two lines (counted at the serif's advances), with at most one number in the accent; the lead 21 px;
  - R2 a section head is at least 36 px (40);
  - R3 body words are 19-21 px, a section prints at most two paragraphs (its line and its analysis), each at most 120 characters;
  - R4 the blank between two sections is one step (the standard deviation of the gaps at most 6 px, none over 120), the same under a
    reading line or not; a note is at least 14 px (the knob's default).
What only Chrome can measure (a head's rendered line count, the ink gaps) stays with scripts/check_section_gaps.py.
Run: python3 -I -B scripts/test_story_geometry.py"""
import os
import re
import statistics
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)
import findings as FN  # noqa: E402
import story  # noqa: E402
import test_story_single_focus as TSG  # noqa: E402
import wbkit as K  # noqa: E402

SEC = re.compile(r'<section class="sec" data-id="(\w+)" data-layout="(\w+)"[^>]*style="left:([\d.]+)px;top:([\d.]+)px;width:([\d.]+)px;height:([\d.]+)px"')


def px(css, selector, prop="font"):
    """The first size (px) of the CSS rule of `selector` written in story.CSS or the page's own css."""
    m = re.search(r"(?:^|})" + re.escape(selector) + r"\{([^}]*)\}", css)
    assert m, selector
    v = re.search(prop + r":[^;}]*?(\d+(?:\.\d+)?)px", m[1])
    assert v, (selector, m[1])
    return float(v[1])


def text_of(markup): return re.sub(r"<[^>]+>", "", markup)


class Geometry(unittest.TestCase):
    PAGES = TSG.SingleFocus.PAGES

    @classmethod
    def setUpClass(cls):
        cls.pages = {mk.__name__: TSG.column_page(mk, picks) for mk, picks in cls.PAGES}

    def test_the_content_is_the_panels_width_and_no_leaf_is_drawn_wider_than_it_was_given(self):
        self.assertEqual((story.COLUMN_OPEN, story.COLUMN_LOOK, FN.SETPIECE_W), (story.PAGE_W, 960, story.PAGE_W))
        # layer 1 (next_leaf drawn) refuses a page whose size reply is wider than the panel it handed down: next_visual FILL_W
        fill = float(re.search(r"const FILL_W: f64 = ([\d.]+);", open(os.path.join(HERE, "..", "src", "next_visual.rs"), encoding="utf-8").read())[1])
        self.assertLessEqual(story.PAGE_W, fill)
        self.assertGreaterEqual(story.PAGE_W, 1140)
        for name in self.pages:
            size = TSG.column_page.sizes[name]
            self.assertLessEqual(size["w"], fill, name)      # the panel the page says it lays out, as the Rust check reads it
            self.assertGreater(size["h"], 0, name)
        self.assertIn(f".story{{width:{story.PAGE_W}px;", story.CSS)
        self.assertIn(f".pg{{width:{story.PAGE_W + 40}px}}", story.CSS)   # the page box's content (its 20 px sides apart) is the content width
        for name, (_, page) in self.pages.items():
            secs = SEC.findall(page)
            self.assertGreaterEqual(len(secs), 2, name)   # (12-04) q1 stands on two sections: the average is no section (findings.on_topic)
            for sid, how, left, top, w, h in secs: self.assertEqual(float(w), story.PAGE_W, (name, sid))

    def test_the_lead_chart_breaks_out_of_the_words_column_and_the_rest_stay(self):
        self.assertTrue(720 <= story.COLUMN_WORDS <= 800)
        self.assertEqual(story.COLUMN_OPEN, story.PAGE_W)
        for name, (_, page) in self.pages.items():
            words = {int(m) for m in re.findall(r'<div class="col" style="left:[\d.]+px;width:(\d+)px">', page)}
            self.assertEqual(words, {story.COLUMN_WORDS}, name)
            figs = [(m[1], m[2], float(m[3])) for m in re.finditer(r'data-module-id="(\w+)" data-layer="(\w+)"[^>]*><svg[^>]*?width="([\d.]+)"', page)]
            figs = [f for f in figs if f[1] in story.COLUMN_LAYERS]
            lead = next(f for f in figs if f[1] in story.LEAD_LAYERS)
            self.assertGreaterEqual(lead[2], 1.4 * story.COLUMN_WORDS, (name, lead))
            self.assertLessEqual(lead[2], story.PAGE_W, (name, lead))
            for f in figs: self.assertLessEqual(f[2], story.PAGE_W, (name, f))   # no leaf is drawn wider than the content box it was handed
            for f in figs:
                if f is lead: continue
                self.assertEqual(f[2], story.COLUMN_WORDS, (name, f))   # the others: the words' column wide (12-05 grid), edges the text's
        for layer in ("small_multiples", "rankbar", "pair_bars"):
            self.assertIn(layer, story.LEAD_LAYERS)
            self.assertLessEqual(story.prod.KNOBS[layer]["width"][1][1], story.PAGE_W, layer)   # the knob never reaches past the content box

    def test_the_headline_is_56_to_66_px_in_two_lines_with_one_accent_number(self):
        h1_px = px(story.CSS, ".hh.wide.col1 h1")
        self.assertTrue(56 <= h1_px <= 66, h1_px)
        for name, (_, page) in self.pages.items():
            h1 = re.search(r"<h1>(.*?)</h1>", page, re.S)[1]
            self.assertLessEqual(story.count_lines(story.heading_units(text_of(h1)), h1_px, story.PAGE_W, serif=True), 2, (name, text_of(h1)))
            self.assertLessEqual(len(re.findall(r'<b class="n">', h1)), 1, name)       # a number not marked ink is in the accent
        self.assertEqual(px(story.CSS, ".story.column .col p.so"), story.BODY_PX)
        dek = re.search(r"\.dek\{max-width:\d+px[^}]*\}", story.CSS)[0]
        self.assertIn("21px", dek)

    def test_a_section_head_is_at_least_36_px_and_the_counted_one(self):
        self.assertGreaterEqual(px(story.CSS, ".story h2"), 36)
        self.assertGreaterEqual(px(story.CSS, ".story.column h2"), 36)
        self.assertEqual(px(story.CSS, ".story h2"), story.H2_PX)

    def test_body_words_are_19_to_21_px_and_a_section_has_at_most_two_short_paragraphs(self):
        for sel in (".story .col p", ".story.column .col p", ".story.column .col p.so", ".story .col p.an"):
            self.assertTrue(19 <= px(story.CSS, sel) <= 21, sel)
        self.assertEqual(story.P_LH, story.BODY_PX * story.BODY_LH)
        for name, (_, page) in self.pages.items():
            for sec in re.findall(r"<section class=\"sec\".*?</section>", page, re.S):
                paras = [text_of(p) for p in re.findall(r'<p class="(?:so|an)"[^>]*>(.*?)</p>', sec, re.S)]
                self.assertLessEqual(len(paras), 2, name)
                for p in paras: self.assertLessEqual(len(p.strip()), 120, (name, p))

    def test_the_blank_between_sections_is_one_step(self):
        # the spec's program judge is the spread (stdev <= 6) and the cap (120) below; its 72-78 px is the sample's value, which the SCMP
        # note_next limit (SECTION_GAP_MAX, 89) does not allow under a reading line at this head size: the gap is 56, one step everywhere
        self.assertEqual(story.COLUMN_NOTE_GAP, story.COLUMN_SEC_GAP)
        for name, (_, page) in self.pages.items():
            secs = [(float(t), float(h)) for sid, how, _, t, _, h in SEC.findall(page) if how == "col"]
            gaps = [t2 - (t1 + h1) for (t1, h1), (t2, _) in zip(secs, secs[1:])]
            # (12-05, R15 gap) a big-number block stands inside its section's box, so the blank between sections stays one step with or without it
            self.assertGreaterEqual(len(gaps), 1, name)   # (12-04) two sections at least on q1: one gap
            self.assertLessEqual(statistics.pstdev(gaps), 6, (name, gaps))
            self.assertLessEqual(max(gaps), 120, (name, gaps))

    def test_a_note_is_at_least_14_px(self):
        self.assertGreaterEqual(K.knob({}, story.LAYOUT, "note_size") if False else story.prod.KNOBS[story.LAYOUT]["note_size"][0], 14)
        self.assertGreaterEqual(story.AID_SIZE, 14)


if __name__ == "__main__":
    unittest.main()
