"""Self-test of a column page's reference lines and projection ticks through the real bake (runtime/leaves_py/bake.py, headless
Chrome) and layer 1's two reads of the page around it, ported (11-29, the third q6 stop):
  - next_leaf::bake: what a reader reads before and after the bake must be the same, every text and every data-src element
    with its text (src/next_leaf.rs read(), ported below as read(): a self-closed tag is skipped, so it holds no mark);
  - next_ledger::check_numbers on the baked page: each data-src element prints its ledger entry, each data-ref element (with
    no data-src) a table the page names, no digit outside them (ported below as check_numbers(), its marks and digits; the
    unanswered words and the one script are not ported, the page here has neither).
Chrome writes the laid-out page back as HTML, where an svg element is never self-closed: <line .../> comes back as
<line ...></line>. A line that carried data-src (the old pieces: data-src and data-ref on each reference line piece, data-src
on each projection tick) was no mark before the bake and an empty-text mark after it, so the bake refused the page ("the
data-src marks differ"), and the page check would refuse each piece (an empty text is no ledger entry and no table id).
The pieces now carry data-line only (ref-<k>, proj-<code>), the number only in the label.
Two shapes, the leaf drawing them through run.py (test_leaves_bars_marks): the next_run column shape (four places, the
highest's note naming the mean of the places drawn: one dashed line) and the EU level page naming two lines (the whole,
dashed; a target, solid) with five projection ticks. Each is baked as drawn (it must pass both reads) and with its pieces
put back in the old form (it must be refused, and by those marks). SerializedAsHtml does the same with Chrome's
serialization of a self-closed svg element written out by hand (by the HTML spec: inferred, no Chrome); Bake runs the real
bake (macOS with Chrome, else skipped).
Run: python3 -I -B scripts/test_bake_ref_lines.py"""
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
LEAVES = os.path.join(HERE, "..", "runtime", "leaves_py")
sys.path.insert(0, LEAVES)
sys.path.insert(0, HERE)
import bake  # noqa: E402
from test_leaves_bars_marks import (EU_NAMES, EU_PROJ_DATA, EU_REFS, SDG_NAMES, child, eu_lines,  # noqa: E402
                                    notes_naming, sdg_lines, themed)

# src/next_ledger.rs VOID, READ_ATTRS
VOID = ("meta", "link", "br", "img", "input", "hr")
READ_ATTRS = ("aria-label", "alt", "title")


def lower_ascii(s):
    return "".join(chr(ord(c) + 32) if "A" <= c <= "Z" else c for c in s)


def _ref(name):
    """The character a reference names (next_ledger unescape's match), or None."""
    named = {"amp": "&", "lt": "<", "gt": ">", "quot": '"', "nbsp": " "}
    if name in named: return named[name]
    n = None
    h = name[2:] if name[:2] in ("#x", "#X") else None
    if h is not None and re.fullmatch(r"\+?[0-9a-fA-F]+", h): n = int(h, 16)
    elif name[:1] == "#" and re.fullmatch(r"\+?[0-9]+", name[1:]): n = int(name[1:])
    if n is None or n > 0xFFFFFFFF or n > 0x10FFFF or 0xD800 <= n <= 0xDFFF: return None
    return chr(n)


def unescape(text):
    """src/next_ledger.rs unescape: character references read; a ';' more than 10 bytes on, or a name it does not know,
    leaves the '&' as written."""
    out, rest = [], text
    while "&" in rest:
        at = rest.index("&")
        out.append(rest[:at]); rest = rest[at:]
        end = rest.find(";")
        if end < 0 or len(rest[:end].encode("utf-8")) > 10:
            out.append("&"); rest = rest[1:]; continue
        ch = _ref(rest[1:end])
        if ch is None:
            out.append("&"); rest = rest[1:]
        else:
            out.append(ch); rest = rest[end + 1:]
    out.append(rest)
    return "".join(out)


def tag_end(h):
    """src/next_ledger.rs tag_end: where the tag starting at '<' ends, quotes skipped; None when it does not."""
    quote = None
    for i, c in enumerate(h):
        if i == 0: continue
        if quote is None and c in "\"'": quote = c
        elif quote is not None and c == quote: quote = None
        elif quote is None and c == ">": return i
    return None


def tag_parts(tag):
    """src/next_ledger.rs tag_parts: a tag's name and attributes (values unescaped)."""
    tag = tag.rstrip("/")
    name_end = next((i for i, c in enumerate(tag) if c.isspace()), len(tag))
    name, chars, attrs, i = lower_ascii(tag[:name_end]), tag[name_end:], [], 0
    while i < len(chars):
        while i < len(chars) and chars[i].isspace(): i += 1
        start = i
        while i < len(chars) and not chars[i].isspace() and chars[i] != "=": i += 1
        key, value = lower_ascii(chars[start:i]), ""
        if i < len(chars) and chars[i] == "=":
            i += 1
            quote = chars[i] if i < len(chars) and chars[i] in "\"'" else None
            if quote: i += 1
            frm = i
            while i < len(chars) and (chars[i] != quote if quote else not chars[i].isspace()): i += 1
            value = chars[frm:i]
            if quote: i += 1
        if key: attrs.append((key, unescape(value)))
    return name, attrs


def comment_len(body):
    """src/next_ledger.rs comment_len."""
    end = body.find("-->")
    if body.startswith(">") or body.startswith("->") or "--!>" in body[:end if end >= 0 else len(body)]:
        raise ValueError(f"a comment the browser ends early: <!--{body[:30]!r}; only <!-- ... --> is read")
    return len(body) if end < 0 else end + 3


def read(html):
    """src/next_leaf.rs read(), ported line for line: (texts, marks), marks sorted. A tag that ends in '/' or is a VOID one
    opens no element, so a self-closed data-src element is no mark; an open one is a mark with all the text inside it."""
    texts, marks, run, opened, rest = [], [], [""], [], html

    def flush():
        if run[0].strip(): texts.append(run[0])
        run[0] = ""
    while rest:
        if rest.startswith("<!--"):
            body = rest[4:]; rest = body[comment_len(body):]; continue
        if rest.startswith("<"):
            end = tag_end(rest)
            if end is None: raise ValueError("a tag is not closed")
            tag, rest = rest[1:end], rest[end + 1:]
            if tag.startswith("!"): continue
            name, attrs = tag_parts(tag.lstrip("/"))
            if name in ("style", "script"):
                if not tag.startswith("/"):
                    at = lower_ascii(rest).find(f"</{name}")
                    if at < 0: raise ValueError(f"a {name} is not closed")
                    rest = rest[at:]
                    e = tag_end(rest)
                    rest = "" if e is None else rest[e + 1:]
                continue
            flush()
            if tag.startswith("/"):
                if any(o[0] == name for o in opened):
                    while opened:
                        o = opened.pop()
                        if o[1] is not None: marks.append((o[1][0], o[1][1]))
                        if o[0] == name: break
                continue
            for k, v in attrs:
                if k in READ_ATTRS: texts.append(f"{k}={v}")
            if tag.rstrip().endswith("/") or name in VOID: continue
            src = next((v for k, v in attrs if k == "data-src"), None)
            opened.append([name, None if src is None else [src, ""]])
            continue
        nxt = rest.find("<")
        nxt = len(rest) if nxt < 0 else nxt
        text, rest = unescape(rest[:nxt]), rest[nxt:]
        for o in opened:
            if o[1] is not None: o[1][1] += text
        run[0] += text
    flush()
    while opened:
        o = opened.pop()
        if o[1] is not None: marks.append((o[1][0], o[1][1]))
    return texts, sorted(marks)


def bake_compared(before_html, after_html):
    """src/next_leaf.rs bake's comparison of the page before and after: the first text that differs, else the marks."""
    (bt, bm), (at, am) = read(before_html), read(after_html)
    for i in range(max(len(bt), len(at))):
        b, a = (bt[i] if i < len(bt) else None), (at[i] if i < len(at) else None)
        if b != a: return f"bake: text {i} was {b!r}, the laid-out page reads {a!r}"
    if bm != am:
        gone = [m for m in bm if m not in am][:3]
        came = [m for m in am if m not in bm][:3]
        return f"bake: the data-src marks differ: before only {gone}, after only {came}"
    return None


def digit_runs(text):
    """src/next_ledger.rs digit_runs: full-width digits read as ASCII, a point or comma kept between two digits."""
    cs = [chr(ord(c) - ord("０") + ord("0")) if "０" <= c <= "９" else c for c in text]
    runs, i = [], 0
    while i < len(cs):
        if not ("0" <= cs[i] <= "9"): i += 1; continue
        s = i
        while i < len(cs) and ("0" <= cs[i] <= "9" or (cs[i] in ".," and i + 1 < len(cs) and "0" <= cs[i + 1] <= "9")): i += 1
        runs.append("".join(cs[s:i]))
    return runs


def check_numbers(html, ledger, refs):
    """src/next_ledger.rs check_numbers, its marks and digits ported: an element marked data-src prints its ledger entry as
    entered, one marked data-ref (and not data-src) names a table in refs, a text's digits go to the innermost marked element
    open, and outside any are a finding. Each finding one line, as layer 1 words it."""
    off, opened, rest = [], [], html

    def plain(text):
        for r in digit_runs(text): off.append(f"the digits {r} in {text.strip()!r} come from no ledger entry")

    def close(o):
        kind, src, text = o[1], o[2], o[3].strip()
        if kind == "src":
            if src not in ledger: off.append(f"{src} is not in the ledger (it prints {text!r})")
            elif ledger[src] != text: off.append(f"{src} prints {text!r}, its ledger entry is {ledger[src]!r}")
        elif kind == "ref" and text not in refs:
            off.append(f"{text!r} is not a table the page names")
    while rest:
        if rest.startswith("<!--"):
            try: body = rest[4:]; rest = body[comment_len(body):]
            except ValueError as e: off.append(str(e)); break
            continue
        if rest.startswith("<![CDATA["):
            sec = rest[9:]; off.append(f"a CDATA section is not read: {sec.split(']]>')[0]!r}")
            e = sec.find("]]>"); rest = "" if e < 0 else sec[e + 3:]; continue
        if rest.startswith("<"):
            end = tag_end(rest)
            if end is None: off.append("a tag is not closed"); break
            tag, rest = rest[1:end], rest[end + 1:]
            if tag.startswith("!"):
                if not lower_ascii(tag[1:]).startswith("doctype"): off.append(f"<{tag}> is neither a comment nor the doctype")
                continue
            if tag.startswith("/"):
                name = lower_ascii(tag[1:].strip())
                if any(o[0] == name for o in opened):
                    while opened:
                        o = opened.pop(); close(o)
                        if o[0] == name: break
                continue
            name, attrs = tag_parts(tag)
            for k, v in attrs:
                if k in READ_ATTRS: plain(v)
            if name in ("style", "script"):
                at = lower_ascii(rest).find(f"</{name}")
                if at < 0: off.append(f"a {name} is not closed"); break
                rest = rest[at:]; e = tag_end(rest); rest = "" if e is None else rest[e + 1:]
                continue
            if tag.rstrip().endswith("/") or name in VOID: continue
            a = dict(reversed(attrs))  # the first of a key, as the check's find does
            kind = "src" if "data-src" in a else "ref" if "data-ref" in a else None
            opened.append([name, kind, a.get("data-src"), ""])
            continue
        nxt = rest.find("<")
        nxt = len(rest) if nxt < 0 else nxt
        text, rest = unescape(rest[:nxt]), rest[nxt:]
        marked = next((o for o in reversed(opened) if o[1] is not None), None)
        if marked is not None: marked[3] += text
        else: plain(text)
    while opened: close(opened.pop())
    return off


def serialized_as_html(page):
    """How Chrome's --dump-dom writes an element back (the HTML serialization): only an HTML void element has no end tag,
    every other element, an svg one included, is written open and closed. Inferred from the HTML spec, not Chrome."""
    return re.sub(r"<([a-zA-Z][\w-]*)((?:[^>\"']|\"[^\"]*\"|'[^']*')*?)\s*/>",
                  lambda m: m.group(0) if lower_ascii(m.group(1)) in VOID else f"<{m.group(1)}{m.group(2)}></{m.group(1)}>", page)


def shape(ls, names):
    """(page, ledger, refs, number of line pieces) of a column page the leaf draws for the request lines `ls`: its bars layer
    in a page as the bake takes it (a .pg box, themed), the ledger the request carries with its names."""
    size, bars = child(ls)
    assert "refused" not in bars, bars.get("refused")
    req = json.loads(ls[1])
    ledger = {r["src"]: r["text"] for r in req["rows"] if "text" in r}
    ledger.update({f"name:zh_names:iso2:{c}": n for c, n in names.items()})
    svg = themed(f'<g data-layer="bars">{bars["svg"]}</g>', size["w"], size["h"])
    page = f'<!doctype html><meta charset="utf-8"><body style="margin:0"><div class="pg" style="width:{size["w"]}px">{svg}</div></body>'
    pieces = len(re.findall(r'<line [^>]*data-line="(?:ref|proj)-[^"]*"[^>]*/>', page))
    return page, ledger, req["knobs"]["spec"]["refs"], pieces


def old_form(page, ex):
    """The page with its pieces as the leaf drew them before 11-29: each reference line piece self-closed with data-src (its
    line's entry) and data-ref (its place), each projection tick self-closed with data-src (its entry)."""
    srcs = [r["src"] for r in ex.get("refs") or []]
    page = re.sub(r'data-line="ref-(\d+)"[^>]*/>', lambda m: f'data-src="{srcs[int(m.group(1))]}" data-ref="{m.group(1)}"/>', page)
    return re.sub(r'data-line="proj-([^"]+)"[^>]*/>', lambda m: f'data-src="{ex["proj"]["of"][m.group(1)]}"/>', page)


MEAN = {"refs": [{"src": "fact:mean.n"}]}  # the mean line the core places from the note (one line, its entry fact:mean.n)
SHAPES = {
    "next_run column, a mean line": (lambda: sdg_lines(notes_naming("SE", ["column.note.x_mean"])), SDG_NAMES, MEAN),
    "EU level, two lines and projections": (lambda: eu_lines(EU_REFS, EU_PROJ_DATA), EU_NAMES, {"refs": EU_REFS, "proj": EU_PROJ_DATA}),
}


class Ports(unittest.TestCase):
    """The ports hold to what next_leaf's and next_ledger's own tests pin (no Chrome)."""

    def test_read_reads_as_next_leaf_reads(self):
        laid = ("<!doctype html><p>德国 <b data-src=\"fact:a.n\">44</b>%</p><svg><g></g></svg>"
                "<div class=\"h\" title=\"t 1\">年<script>layout()</script>月</div><script>READY</script>")
        self.assertEqual(read(laid), (["德国 ", "44", "%", "title=t 1", "年月"], [("fact:a.n", "44")]))
        self.assertEqual(read("<style>b{}</style><p>&amp;1<!--c-->2</p>")[0], ["&12"])

    def test_a_self_closed_mark_is_none_and_the_same_element_written_open_is_one_with_no_text(self):
        # as next_leaf's own test of read() pins it
        self.assertEqual(read('<svg><line data-src="x"/></svg>'), ([], []))
        self.assertEqual(read('<svg><line data-src="x"></line></svg>'), ([], [("x", "")]))
        self.assertEqual(serialized_as_html('<svg><line x1="1" data-src="x"/><br/></svg>'), '<svg><line x1="1" data-src="x"></line><br/></svg>')

    def test_check_numbers_holds_marks_and_tables(self):
        led = {"fact:a.n": "44"}
        self.assertEqual(check_numbers('<p><b data-src="fact:a.n">44</b> <span data-ref="">t1</span></p>', led, ["t1"]), [])
        self.assertEqual(check_numbers('<svg><line data-src="fact:a.n"></line><line data-ref="0"></line></svg>', led, ["t1"]),
                         ["fact:a.n prints '', its ledger entry is '44'", "'' is not a table the page names"])
        self.assertEqual(check_numbers('<svg><line data-src="fact:a.n" data-ref="0"/></svg>', led, ["t1"]), [])
        self.assertEqual(check_numbers("<p>2025</p>", led, []), ["the digits 2025 in '2025' come from no ledger entry"])


class SerializedAsHtml(unittest.TestCase):
    """Each shape with its pieces written back as Chrome writes them (serialized_as_html, inferred; no Chrome)."""

    def test_the_pieces_with_data_line_read_the_same_before_and_after_and_pass_the_page_check(self):
        for name, (ls, names, _) in SHAPES.items():
            page, ledger, refs, pieces = shape(ls(), names)
            self.assertGreater(pieces, 0, name)
            after = serialized_as_html(page)
            self.assertNotEqual(after, page, name)
            self.assertIsNone(bake_compared(page, after), name)
            self.assertEqual(check_numbers(page, ledger, refs), [], name)
            self.assertEqual(check_numbers(after, ledger, refs), [], name)

    def test_the_old_pieces_are_refused_by_their_empty_marks(self):
        for name, (ls, names, ex) in SHAPES.items():
            page, ledger, refs, pieces = shape(ls(), names)
            old = old_form(page, ex)
            self.assertEqual(len(re.findall(r"<line [^>]*data-src=", old)), pieces, name)
            self.assertEqual(check_numbers(old, ledger, refs), [], name)   # before the bake no reader sees a self-closed mark
            after = serialized_as_html(old)
            why = bake_compared(old, after)
            self.assertTrue(why and why.startswith("bake: the data-src marks differ: before only [], after only ["), f"{name}: {why}")
            self.assertEqual(len(read(after)[1]) - len(read(old)[1]), pieces, name)
            self.assertEqual(sum(1 for f in check_numbers(after, ledger, refs) if " prints '', its ledger entry is " in f), pieces, name)


# macOS only, as test_leaves_cjk_punct: the leaf measures its texts in the page's faces (PingFang SC), which are on macOS; on
# another system a text laid out wider could be a layout finding that has nothing to do with the marks
@unittest.skipUnless(sys.platform == "darwin" and bake.chrome(), "the page's faces (PingFang SC) and Chrome are on macOS")
class Bake(unittest.TestCase):
    """Each shape through the real bake (Chrome): as drawn it is taken (the same read before and after, the baked page
    passing the page check); with its old pieces the bake's comparison refuses it by their empty marks."""

    def baked(self, page):
        got = bake.bake({"html": page, "ready": "", "width": 1440})
        self.assertIn("html", got, got.get("error"))
        return got["html"]

    def test_the_pieces_with_data_line_bake_and_pass_the_page_check(self):
        for name, (ls, names, _) in SHAPES.items():
            page, ledger, refs, pieces = shape(ls(), names)
            self.assertGreater(pieces, 0, name)
            after = self.baked(page)
            self.assertEqual(len(re.findall(r'<line [^>]*data-line="(?:ref|proj)-', after)), pieces, name)
            self.assertIsNone(bake_compared(page, after), name)
            self.assertEqual(check_numbers(after, ledger, refs), [], name)

    def test_the_old_pieces_come_back_open_and_are_refused(self):
        for name, (ls, names, ex) in SHAPES.items():
            page, ledger, refs, pieces = shape(ls(), names)
            old = old_form(page, ex)
            after = self.baked(old)
            # Chrome wrote each self-closed piece back open: one empty-text mark more per piece
            self.assertEqual(len(re.findall(r"<line [^>]*data-src=[^>]*></line>", after)), pieces, name)
            why = bake_compared(old, after)
            self.assertTrue(why and why.startswith("bake: the data-src marks differ: before only [], after only ["), f"{name}: {why}")
            self.assertEqual(sum(1 for f in check_numbers(after, ledger, refs) if " prints '', its ledger entry is " in f), pieces, name)


if __name__ == "__main__":
    unittest.main()
