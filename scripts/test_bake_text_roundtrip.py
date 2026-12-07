"""The bake keeps every word of a story page as it was written (12-06: a no-break space put between a date and its word was read back
as a plain space and the real path refused the page, "bake: text N was ..., the laid-out page reads ..."; every unit test had passed
because none of them baked). Each page here is laid out by the real bake (runtime/leaves_py/bake.py, headless Chrome; skipped where
there is none), and the text runs of the page before and after are compared the way layer 1 compares them (next_leaf bake: every text,
and every data-src with its text, character for character; only runs of plain spaces and line ends are folded, no-break spaces are not):
  - page_short3 pages (sm1, sm10: dates in their headings) and a page_story page (q2): the same texts, the same data-src entries;
  - the date number and its word stand in one nowrap span, with a plain space between them, on every heading that has one;
  - the comparison itself sees a no-break space where the old code put one (the guard the test relies on).
Run: python3 -I -B scripts/test_bake_text_roundtrip.py"""
import os
import re
import sys
import unittest
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)
import bake  # noqa: E402
import story  # noqa: E402
import test_short3_pages as T3  # noqa: E402
import test_parts_story as TPS  # noqa: E402


class Reader(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.texts, self.srcs, self.skip, self.open = [], [], 0, []

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"): self.skip += 1
        self.open.append(dict(attrs).get("data-src"))
        if self.open[-1] is not None: self.srcs.append([self.open[-1], ""])

    def handle_endtag(self, tag):
        if tag in ("script", "style"): self.skip -= 1
        if self.open: self.open.pop()

    def handle_data(self, data):
        if self.skip: return
        self.texts.append(data)
        if self.open and self.open[-1] is not None: self.srcs[-1][1] += data


def runs(page):
    """([text runs], [(data-src, text)]) of a page's body, scripts and styles out, plain-space runs folded (no-break spaces kept)."""
    r = Reader(); r.feed(page[page.find("<body"):]); r.close()
    fold = lambda t: re.sub(r"[ \t\r\n]+", " ", t).strip(" ")
    return [t for t in map(fold, r.texts) if t], [(s, fold(t)) for s, t in r.srcs]


@unittest.skipUnless(sys.platform == "darwin" and bake.chrome(), "Chrome on macOS")
class Roundtrip(unittest.TestCase):
    def check(self, name, page):
        out = bake.bake({"html": page, "ready": "", "width": 1440})
        self.assertNotIn("error", out, (name, out.get("error")))
        for label, h in (("assembled", page), ("laid out", out["html"])):   # layer 1 reads a no-break space back as a plain one (the old failure): none may stand in a text
            self.assertIsNone(re.search(r"\u00a0|&nbsp;|&#160;|&#xa0;", re.sub(r"<(script|style)\b.*?</\1>", "", h, flags=re.S)), f"{name}: a no-break space in the {label} page")
        before, after = runs(page), runs(out["html"])
        self.assertEqual(before[0], after[0], f"{name}: a text run changed in the bake")
        self.assertEqual(before[1], after[1], f"{name}: a data-src entry changed in the bake")
        return before[0]

    def test_short3_pages_bake_with_every_text_as_written(self):
        for n in T3.CASES:
            texts = self.check(f"page_short3 {n}", T3.build(n)[3])
            self.assertTrue(any("年" in t for t in texts), n)
            self.assertNotIn(" ", "".join(texts), n)

    def test_a_page_story_page_bakes_with_every_text_as_written(self):
        req, composed, facts, bodies, page, h = TPS.page(self, "q2_real")
        texts = self.check("page_story q2", page)
        self.assertNotIn(" ", "".join(texts))

    def test_the_comparison_sees_a_no_break_space(self):
        a = '<body><h2><span data-src="fact:x">2023</span> 年超过</h2></body>'
        b = '<body><h2><span data-src="fact:x">2023</span> 年超过</h2></body>'
        self.assertNotEqual(runs(a), runs(b))

    def test_every_dated_heading_keeps_number_and_word_in_one_span_with_a_plain_space(self):
        n, page = "sm1", T3.build("sm1")[3]
        heads = re.findall(r"<h2\b.*?</h2>", page, flags=re.S)
        dated = [h for h in heads if "年" in re.sub(r"<[^>]+>", "", h)]
        self.assertTrue(dated)
        for h in dated:
            self.assertEqual(len(re.findall(r"</span> 年", h)), len(re.findall(r'<span class="nw"><span [^>]*>\d+</span> 年</span>', h)), h)


if __name__ == "__main__":
    unittest.main()
