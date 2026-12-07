#!/usr/bin/env python3
"""CJK punctuation on every leaf page (runtime/leaves_py/tokens.css, 11-28): the serif face (Songti SC) carries no halt or chws
feature, so Chrome's text-spacing-trim had nothing to trim with and a title set a full em for each of two marks in a row
(q2's sankey title "(natural gas 45,028), is 1.3 times it": the closing paren and the comma a full em each, the line-starting opening paren a blank half
before it). tokens.css sets the marks of --serif in "PJ Punct" (PingFang SC, which has halt; regular and semibold by the
text's weight) and text-spacing-trim: trim-start on the body: a line-starting opening bracket and the first of two adjacent
marks take half an em (CSS Text 4 text-spacing-trim; W3C clreq 3.1.6), and a mark between two ideographs keeps its em.
Drawn in Chrome (bake.command, the page's own dump), on macOS only, where the page's faces are installed."""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "runtime", "leaves_py"))
import bake  # noqa: E402

TOKENS = open(os.path.join(ROOT, "runtime", "leaves_py", "tokens.css"), encoding="utf-8").read()
# (style, text): the q2 title in the page's h1 face (900) on two lines, the same at a regular weight, and body text in --sans
CASES = [
    ("font:900 58px/70px var(--serif);width:1000px", "石油 60,699 千吨油当量，比第二名高<br>（天然气 45,028），是它的 1.3 倍"),
    ("font:400 32px/44px var(--serif);width:900px", "比第二名高<br>（天然气 45,028），是它的 1.3 倍"),
    ("font:400 16px/24px var(--sans);width:600px", "比第二名高<br>（天然气 45,028），是它的 1.3 倍"),
]
JS = """window.onload=function(){const r=[];document.querySelectorAll('.c').forEach(function(el){const size=parseFloat(getComputedStyle(el).fontSize);
const w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT);let n,seen=[];while(n=w.nextNode()){for(let i=0;i<n.data.length;i++){const ch=n.data[i];
if('（），'.indexOf(ch)<0)continue;const g=document.createRange();g.setStart(n,i);g.setEnd(n,i+1);const b=g.getBoundingClientRect();
seen.push([ch,b.width/size,Math.round(b.left-el.getBoundingClientRect().left)]);}}r.push(seen);});
const p=document.createElement('pre');p.id='r';p.textContent=JSON.stringify(r);document.body.appendChild(p);};"""


@unittest.skipUnless(sys.platform == "darwin" and bake.chrome(), "the page's faces (Songti SC, PingFang SC) and Chrome are on macOS")
class CjkPunct(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        body = "".join(f'<div class="c" style="{st}">{t}</div>' for st, t in CASES)
        html = f'<!doctype html><meta charset="utf-8"><style>{TOKENS}</style><body>{body}<script>{JS}</script></body>'
        with tempfile.TemporaryDirectory() as tmp:
            page = os.path.join(tmp, "page.html")
            with open(page, "w", encoding="utf-8") as fh: fh.write(html)
            out = subprocess.run(bake.command(bake.chrome(), tmp, page, 1440), capture_output=True, text=True, timeout=180).stdout
        m = re.search(r'<pre id="r">(.*?)</pre>', out)
        assert m, out[-400:]
        cls.got = json.loads(m.group(1))

    def test_a_line_starting_bracket_and_the_first_of_two_marks_take_half_an_em(self):
        for (st, _), seen in zip(CASES, self.got):
            open_, close, comma = seen[-3], seen[-2], seen[-1]
            self.assertEqual([open_[0], close[0], comma[0]], ["（", "）", "，"], st)
            self.assertLessEqual(open_[1], 0.55, (st, seen))   # the line's first glyph: no blank half before it
            self.assertLessEqual(open_[2], 1, (st, seen))      # and it starts at the line's edge
            self.assertLessEqual(close[1], 0.55, (st, seen))   # closing paren before comma: half an em

    def test_a_mark_between_two_ideographs_keeps_its_em(self):
        # a comma between two characters on the title's first line: the comma is not next to another mark
        first = self.got[0][0]
        self.assertEqual(first[0], "，")
        self.assertGreaterEqual(first[1], 0.95, first)

    def test_the_serif_marks_come_from_the_punctuation_face_by_weight(self):
        faces = re.findall(r'@font-face\{font-family:"PJ Punct";src:local\("([^"]+)"\)[^}]*font-weight:([0-9 ]+);unicode-range:([^}]+)\}', TOKENS)
        self.assertEqual([(f, w) for f, w, _ in faces], [("PingFang SC Regular", "100 500"), ("PingFang SC Semibold", "600 900")])
        self.assertEqual(faces[0][2], faces[1][2])
        self.assertNotIn("4E00", faces[0][2])  # marks only, never an ideograph
        self.assertIn('--serif:"PJ Punct","Songti SC"', TOKENS)
        self.assertIn("text-spacing-trim:trim-start", TOKENS)


if __name__ == "__main__":
    unittest.main()
