"""The line under the opening picture (story.py opening_caption): when the picture child drew the lead's proportion (layer 1 passes the
child's scene name on, drawn_as.illus_hero "<topic>.proportion"), the page prints one line under the picture from the lead section's
picture.caption (findings.py: fixed words, the member by its name row, the claim's own fact, a slot for the measure's name, which the page
fills from its kicker: the request's measure words are the table's English title when it has no reviewed Chinese name, as on the real
unemployment page), every number a ledger entry and no digit or Latin letter in its words; with any other picture, none drawn, or no proportion (a money measure), the page is the one it was.
Run: python3 -I -B scripts/test_story_opening_caption.py"""
import json
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)
import findings as FN  # noqa: E402
import run  # noqa: E402
from test_story_findings import FMT_DEFS, SHAPES, ledger, wb_request  # noqa: E402
from test_story_proportion import rate_request  # noqa: E402

RATE_NAMES = {"ES": "西班牙", "EL": "希腊", "IT": "意大利", "FR": "法国", "SE": "瑞典", "DE": "德国", "PL": "波兰", "CZ": "捷克"}
HERO = '<g transform="scale(1)"><path d="M0 0L10 10" fill="#b8433a"/></g>'   # a stand-in for the picture child's markup


def money_request():
    req, names = wb_request()
    return {**req, "fmt_defs": {**req["fmt_defs"], "x": {"scale": 1, "dec": 0, "suffix": " 美元"}}, "words": {"measure": "人均国内生产总值", "unit": "美元"}}, names


# The rate rows' table as one with no reviewed short name (words.short_measure: une_rt_ has one since 11-26), so the page's kicker stays
# the text step's words (story.reviewed_kicker) and the tests below read the slots it fills; a test-only id.
UNNAMED = {"une_rt_a": {"id": "test_unnamed_table"}}


def page(req, names, picks, drawn_as=None, hero=True, edit=None, kicker="失业率", tables=None):
    """(composed, the page's html) drawn by the real child, the opening picture given as layer 1 gives it (its svg and size) and, when
    `drawn_as` is given, the scene name layer 1 passes on; `tables` in place of the rows' own (spec.tables)."""
    composed = FN.compose({**req, "picks": picks})
    if edit: edit(composed)
    rows, _ = ledger(req, composed, names)
    spec = {"title": composed["title"], "kicker": kicker, "dek": composed["dek"], "end": composed["end"], "source": "s", "refs": [], "facts": composed["facts"],
            "sections": composed["sections"], "tables": tables or {t: {"id": t} for t in sorted({r["table"] for r in req["rows"]})},
            "fmts": {**FMT_DEFS, **req["fmt_defs"], "n": {"scale": 1, "dec": 0, "suffix": ""}, "time": {}},
            "hero": {"data": {}, "leaves": composed["leaves"], "style": dict(composed.get("style", {}))}}
    members = req["main"].get("members") or sorted({r["dims"][req["main"]["by"]] for r in req["rows"] if r["table"] == req["main"]["table"]})
    line = lambda **kv: json.dumps({"node": "page_story", "panel": {"w": 1140, "h": 0, "frame": None}, "rows": rows,
                                    "knobs": {"spec": spec, "labels": names, "shapes": SHAPES, "members": members}, **kv}, ensure_ascii=False)
    layers = [x["layer"] for x in composed["sections"]]
    lines = [line(phase="size")] + [line(layer=n) for n in layers]
    go = lambda ls: [json.loads(x) for x in subprocess.run([sys.executable, "-I", "-B", run.__file__], input="\n".join(ls) + "\n",
                                                           capture_output=True, text=True, timeout=120, check=True).stdout.splitlines()]
    got = go(lines)
    assert not [g for g in got if "refused" in g or "error" in g], got
    bodies = {n: g.get("svg") or g.get("html") for n, g in zip(layers, got[1:])}
    ask = {"phase": "page", "layers": {**bodies, **({"illus_hero": HERO} if hero else {})}, "sizes": {"illus_hero": [1140, 400]} if hero else {}}
    if drawn_as is not None: ask["drawn_as"] = drawn_as
    last = go(lines + [json.dumps(ask, ensure_ascii=False)])[-1]
    assert not last.get("refused"), last
    return composed, last["html"]


def captions(html): return re.findall(r'<p class="opening-cap" data-cap="proportion">(.*?)</p>', html, re.S)


def undrawn(html):
    """The page without the opening's data-drawn (the picture child's scene name): what else differs is what a test looks for."""
    return re.sub(r' data-drawn="[^"]*"', "", html)


class OpeningCaption(unittest.TestCase):
    PROP = {"illus_hero": "people.proportion"}

    def test_the_composed_caption_is_the_member_the_claim_s_fact_and_the_measure(self):
        comp = FN.compose({**rate_request(10.5), "picks": ["rank", "ends"]})
        lead = comp["sections"][2]
        num = lead["title"].rsplit("{", 1)[1].rstrip("}")
        cap = lead["picture"]["caption"]
        self.assertEqual([g for g in cap if "name" in g], [{"name": "ES"}])
        self.assertEqual([g["src"] for g in cap if "src" in g], [f"fact:{num}"])          # the headline's own fact, the only number
        self.assertFalse(any(re.search(r"[0-9〇一二三四五六七八九十百千]", g.get("w", "")) for g in cap), cap)   # no digit or numeral word
        self.assertIn({"slot": "measure"}, cap)                                            # the measure's name: the page's kicker fills it
        self.assertNotIn("Unemployment", json.dumps(cap))                                   # never the request's English table title
        self.assertNotIn("caption", lead["picture"]["subject"])                             # the picture child gets the subject alone

    def test_a_drawn_proportion_prints_one_line_under_the_picture(self):
        for top in (10.5, 25.0):
            comp, html = page(rate_request(top), RATE_NAMES, ["rank", "ends"], self.PROP)
            got = captions(html)
            self.assertEqual(len(got), 1, top)
            num = comp["sections"][2]["title"].rsplit("{", 1)[1].rstrip("}")
            self.assertRegex(got[0], rf'<span data-src="fact:{num}">{re.escape(f"{top:.1f}%")}</span>')
            self.assertIn(">西班牙</span>", got[0])
            self.assertFalse(re.search(r"[0-9]", re.sub(r"<[^>]+>", "", re.sub(r'<span data-src="fact:[^"]*">[^<]*</span>', "", got[0]))), got[0])   # every digit a fact
            self.assertRegex(html, r'<div class="opening" data-drawn="[^"]*"><svg aria-hidden="true" ')          # the picture hidden, the line read
            self.assertEqual(re.sub(r"<[^>]+>", "", got[0]), f"深蓝色的人表示西班牙 {top:.1f}% 的失业率")
            self.assertFalse(re.search(r"[A-Za-z]", re.sub(r"<[^>]+>", "", got[0])), got[0])   # no Latin letter (the real run's leak)

    def test_a_table_with_a_reviewed_name_gives_the_kicker_and_the_caption_that_name(self):
        for kick in ("Unemployment by sex and age - annual data", "各国失业率排名", ""):
            html = page(rate_request(10.5), RATE_NAMES, ["rank", "ends"], self.PROP, kicker=kick)[1]
            self.assertIn('<div class="kicker">失业率</div>', html, kick)
            self.assertEqual([re.sub(r"<[^>]+>", "", g) for g in captions(html)], ["深蓝色的人表示西班牙 10.5% 的失业率"], kick)

    def test_a_kicker_with_no_chinese_name_gives_the_plain_word_for_a_share(self):
        for kick in ("Unemployment by sex and age - annual data", "失业率 2025", ""):
            got = captions(page(rate_request(10.5), RATE_NAMES, ["rank", "ends"], self.PROP, kicker=kick, tables=UNNAMED)[1])
            self.assertEqual([re.sub(r"<[^>]+>", "", g) for g in got], ["深蓝色的人表示西班牙 10.5% 的比例"], kick)

    def test_the_layout_note_in_brackets_is_not_part_of_the_measure_name(self):
        for kick, name in (("失业率（最近时点排名）", "失业率"), ("失业率 (latest)", "失业率"), ("失业率（最近一年）", "失业率")):
            got = captions(page(rate_request(10.5), RATE_NAMES, ["rank", "ends"], self.PROP, kicker=kick, tables=UNNAMED)[1])
            self.assertEqual([re.sub(r"<[^>]+>", "", g) for g in got], [f"深蓝色的人表示西班牙 10.5% 的{name}"], kick)
        for kick in ("（最近时点排名）", "Unemployment（最近）"):
            got = captions(page(rate_request(10.5), RATE_NAMES, ["rank", "ends"], self.PROP, kicker=kick, tables=UNNAMED)[1])
            self.assertEqual([re.sub(r"<[^>]+>", "", g) for g in got], ["深蓝色的人表示西班牙 10.5% 的比例"], kick)

    def test_the_charts_head_the_measure_in_chinese_where_the_table_has_only_an_english_title(self):
        """The head of each chart was the English table title (the request's measure words); the page's Chinese name stands there."""
        req = rate_request(10.5)
        html = page(req, RATE_NAMES, ["rank", "ends"], kicker="失业率（最近时点排名）")[1]
        heads = re.findall(r'<svg[^>]*>', html)
        self.assertTrue(heads)
        body = re.sub(r"<[^>]+>", "", html)
        self.assertNotIn("Unemployment by sex", body)                       # no chart head, no row label in English (the page's source line here is "s")
        self.assertIn("失业率", body)
        # a Chinese measure name the findings child already had is left as it was
        zh = {**req, "words": {"measure": "失业率", "unit": "百分比"}}
        body_zh = re.sub(r"<[^>]+>", "", page(zh, RATE_NAMES, ["rank", "ends"], kicker="别的名字", tables=UNNAMED)[1])
        self.assertEqual(body_zh.count("别的名字"), 1)                       # only the kicker: the heads keep the Chinese name the findings child had
        self.assertGreaterEqual(body_zh.count("失业率"), 3)

    def test_a_chinese_name_with_an_acronym_in_it_is_a_name_and_an_english_title_is_not(self):
        """GDP per head: the kicker holds Latin letters but is the page's Chinese name; the English table title is not one."""
        import story
        for kick, name in (("人均GDP", "人均GDP"), ("人均GDP（最近时点排名）", "人均GDP"), ("失业率", "失业率")):
            self.assertEqual(story.measure_name({"kicker": kick}), name, kick)
        for kick in ("Gross domestic product per capita", "GDP", "", "（最近时点排名）", "人均GDP 2020"):
            self.assertIsNone(story.measure_name({"kicker": kick}), kick)
        html = page(rate_request(10.5), RATE_NAMES, ["rank", "ends"], kicker="人均GDP（最近时点排名）", tables=UNNAMED)[1]
        body = re.sub(r"<[^>]+>", "", html)
        self.assertNotIn("Unemployment by sex", body)
        # 11-26: the table's measure family names the heads (the Chinese word for the unemployment rate, a table lookup) before the kicker does; the kicker prints its own name
        self.assertGreaterEqual(body.count("人均GDP"), 1)
        self.assertGreaterEqual(body.count("失业率"), 2)

    def test_a_later_findings_note_that_only_says_its_titles_numbers_again_goes_and_the_page_stands(self):
        """The "under the line" finding led the page: its section is headed by its claim and its note prints the line. Picked after another
        finding its section prints its full title (the line in it), so that note only said it again and the page refused. Now the note goes
        and the page stands, on the shape with the whole's value as the line, the one with the members' mean, and the one with a target."""
        from test_story_findings import eu27_plain, eu_request
        for mk in (eu27_plain, lambda: eu27_plain(whole=True), lambda: eu_request()):
            for picks in (["ends", "below", "movers"], ["movers", "below", "ends"], ["below", "ends", "movers"]):
                req, names = mk()
                try: FN.compose({**req, "picks": picks})
                except FN.Refused: continue
                composed, html = page(req, names, picks, hero=False, kicker="人均GDP")
                self.assertIn("unit_grid", [x["layer"] for x in composed["sections"]], picks)
                notes = (composed["leaves"]["unit_grid"].get("notes") or [])
                if picks[0] != "below":
                    shown = {f"fact:{v}" for x in composed["sections"] if x["layer"] == "unit_grid" for k, v in re.findall(r"\{([a-z]):([a-z_0-9.]+)\}", x["title"] + x.get("text", ""))}
                    for n in notes: self.assertFalse({n["num"]} <= shown, (picks, n["num"]))

    def test_what_stands_in_brackets_goes_with_the_brackets_nested_or_not(self):
        import story
        for given, want in (("a(b)c", "ac"), ("a(b(c)d)e", "ae"), ("x(y", "x"), ("no brackets", "no brackets"), ("p)q", "pq")):
            self.assertEqual(story.unbracketed(given), want, given)

    def test_no_line_with_another_picture_none_drawn_or_no_proportion(self):
        req = rate_request(10.5)
        _, plain = page(req, RATE_NAMES, ["rank", "ends"])                          # layer 1 passes no scene name (as today)
        self.assertEqual(captions(plain), [])
        self.assertRegex(plain, r'<div class="opening" data-drawn="[^"]*" aria-hidden="true">')
        for other in ({"illus_hero": "energy.rank"}, {"illus_hero": "people.rank"}, {}):   # the old subject drawn, or nothing said
            self.assertEqual(undrawn(page(req, RATE_NAMES, ["rank", "ends"], other)[1]), undrawn(plain), other)
        # the strip stood in (no opening picture): no line, whatever the scene name says
        self.assertEqual(captions(page(req, RATE_NAMES, ["rank", "ends"], self.PROP, hero=False)[1]), [])
        # a page whose lead section carries no caption is byte for byte the page with the proportion drawn and nothing said
        drop = lambda comp: comp["sections"][2]["picture"].pop("caption")
        self.assertEqual(undrawn(page(req, RATE_NAMES, ["rank", "ends"], self.PROP, edit=drop)[1]), undrawn(plain))

    def test_the_opening_names_the_scene_the_picture_child_drew(self):
        """page-used reads which drawing the opening is from the page itself: data-drawn holds the picture child's scene name (an etching's carries its unit)."""
        for scene in ("emissions.stack.tally", "energy.turbine.tally", "trade.post.tally"):
            _, html = page(rate_request(10.5), RATE_NAMES, ["rank", "ends"], {"illus_hero": scene})
            self.assertEqual(re.findall(r'<div class="opening" data-drawn="([^"]*)"', html), [scene])

    def test_a_money_measure_has_no_line(self):
        req, names = money_request()
        comp, html = page(req, names, ["rank", "ends"], self.PROP)
        self.assertNotIn("caption", json.dumps(comp["sections"], ensure_ascii=False))
        self.assertEqual(captions(html), [])
        self.assertEqual(undrawn(page(req, names, ["rank", "ends"])[1]), undrawn(html))


class OpeningNames(unittest.TestCase):
    """The name row's names (story.py opening_names, 12-03): when the child drew the opening as the name row (its scene name identity_row, also as the
    fallback of a scene it could not draw), the page prints each tile's name over the picture where lead_scene.row_layout puts it, the page-red one bold,
    each marked with its name row; a code with no name row gets none; any other picture prints no names. 12-04: the row names the headline's places only
    (the red one, the two-subject page's second), never the members after them."""
    SUB = {"look": "scene", "template": "event_up_down", "lit": ["ES"], "others": ["EL", "IT", "ZZ"], "contrast": ["EL"], "family": None, "direction": None, "seed": 0, "identity": "none"}

    def edit(self, comp):
        for s in comp["sections"]:
            if "picture" in s: s["picture"] = {"subject": dict(self.SUB)}

    def test_the_name_row_prints_one_name_a_tile_where_the_row_puts_it(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("ls", os.path.join(HERE, "..", "runtime", "illus_hero", "lead_scene.py")); L = importlib.util.module_from_spec(spec); spec.loader.exec_module(L)
        lay = L.row_layout(L.fell_back(self.SUB))      # the child drew the name row the scene fell back to
        html = page(rate_request(10.5), RATE_NAMES, ["rank", "ends"], {"illus_hero": "identity_row"}, edit=self.edit)[1]
        row = re.search(r'<div class="nrow">(.*?)</div></div>', html, re.S); self.assertIsNotNone(row)
        spans = re.findall(r'<span class="nm( lit| two)?" data-code="([A-Z]+)" style="left:([\d.]+)%;top:([\d.]+)%;max-width:([\d.]+)%">(.*?)</span>', row[1])
        self.assertEqual([c for _, c, *_ in spans], ["ES", "EL"])      # the two named places; IT and ZZ are members the headline does not name
        self.assertEqual([l for l, *_ in spans], [" lit", " two"])      # the red one bold, the second named one semibold
        self.assertEqual([t["code"] for t in lay["tiles"]], ["ES", "EL"])
        sub = dict(self.SUB, contrast=["ZZ"]); ed = lambda comp: [s_.update(picture={"subject": dict(sub)}) for s_ in comp["sections"] if "picture" in s_]
        html2 = page(rate_request(10.5), RATE_NAMES, ["rank", "ends"], {"illus_hero": "identity_row"}, edit=ed)[1]      # ZZ: no name row, no name (its tile keeps its dot)
        self.assertEqual(re.findall(r'<span class="nm[^"]*" data-code="([A-Z]+)"', html2), ["ES"])
        for (_, c, x, y, w, name), t in zip(spans, lay["tiles"]):
            self.assertAlmostEqual(float(x), t["text"][0] / lay["W"] * 100, places=2); self.assertAlmostEqual(float(y), t["text"][1] / lay["H"] * 100, places=2)
            self.assertIn(RATE_NAMES[c], name); self.assertIn(f'data-src="name:', name); self.assertNotRegex(re.sub(r"<[^>]+>", "", name), r"\d")
        self.assertIn('<svg aria-hidden="true"', row[1])

    def test_another_picture_prints_no_names(self):
        for drawn in ({"illus_hero": "event_up_down/plant"}, {"illus_hero": "energy.turbine.tally"}, None):
            html = page(rate_request(10.5), RATE_NAMES, ["rank", "ends"], drawn, edit=self.edit)[1]; self.assertNotIn('class="nrow"', html, drawn); self.assertNotIn('class="nm', html)


if __name__ == "__main__":
    unittest.main()
