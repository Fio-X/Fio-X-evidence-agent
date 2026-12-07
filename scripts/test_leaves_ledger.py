"""Self-test of the ring leaf's ledger printing (runtime/leaves_py/facts.py): with a ledger, a text's fact placeholders print
the entry as given, marked with its src; a src the request lacks refuses instead of formatting a number; a record's cell
names the request row it came from. Run: python3 -I scripts/test_leaves_ledger.py"""
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tokenize
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "runtime", "leaves_py"))
import facts as FX  # noqa: E402
import prod  # noqa: E402
import run  # noqa: E402
import words  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_leaf_placed import placed_lines  # noqa: E402

SPEC = {"fmts": {"m": {"scale": 0.01, "dec": 0, "suffix": " 亿"}, "time": {"prefix": "截至"}}}
F = {"ru": {"v": 15500.0, "t": "2022-09", "fmt": "m"}}


class Ledger(unittest.TestCase):
    def tearDown(self):
        FX.LEDGER = None

    def test_without_a_ledger_the_prototype_formats(self):
        self.assertEqual(FX.fill(SPEC, F, "{ru}，{ru.t}"), '<b class="n">155 亿</b>，截至2022 年 9 月')

    def test_placeholders_print_bare_entries_and_write_the_words(self):
        """Only bare numbers are entries: {ru} is fact:ru.n with the unit written after it, {ru.t} the period's year and
        month each marked, the prefix and the 年／月 words written by the leaf; no digit sits outside a mark."""
        FX.LEDGER = {"fact:ru.n": "155", "fact:ru.t.y": "2022", "fact:ru.t.m": "9"}
        got = FX.fill(SPEC, F, "{ru}，{ru.n}，{ru.t}")
        self.assertEqual(
            got,
            '<b class="n"><span data-src="fact:ru.n">155</span> 亿</b>，<b class="n" data-src="fact:ru.n">155</b>，'
            '截至<span data-src="fact:ru.t.y">2022</span> 年 <span data-src="fact:ru.t.m">9</span> 月',
        )
        self.assertFalse(re.search(r"\d", re.sub(r"<[^>]*>[^<]*</[^>]*>|<[^>]*>", "", got)))  # marked runs, then tags, dropped
        FX.LEDGER = {"fact:ru.t.y": "2022", "fact:ru.t.h": "上"}  # a half year's .h entry is its word, marked
        self.assertEqual(FX.fill(SPEC, {"ru": {**F["ru"], "t": "2022-S1"}}, "{ru.t}"),
                         '截至<span data-src="fact:ru.t.y">2022</span> 年<span data-src="fact:ru.t.h">上</span>半年')
        FX.LEDGER = {"fact:ru.t.y": "2022"}
        self.assertEqual(FX.fill(SPEC, F, "{ru.t}"), '截至<span data-src="fact:ru.t.y">2022</span> 年')
        with self.assertRaises(FX.Refused):
            FX.fill(SPEC, F, "{ru}")  # the old non-bare entry is not asked for, and without fact:ru.n the layer refuses

    def test_a_name_placeholder_prints_the_name_marked_by_its_one_name_row(self):
        """{name.<code>} (planted errors 11-13): the code's one name row, marked, so the page checks read which place the
        words name; a part code with a row in the place table too takes its own; none, or two of its own kind, refuses.
        Without a ledger the label, bare."""
        FX.LEDGER = {"name:zh_names:iso3:VNM": "越南", "name:zh_names:iso3:fossil": "化石能源", "name:zh_names:siec_group:fossil": "化石能源"}
        self.assertEqual(FX.fill(SPEC, F, "{name.VNM}增幅最大"), '<span data-src="name:zh_names:iso3:VNM">越南</span>增幅最大')
        self.assertEqual(FX.fill(SPEC, F, "{name.fossil}占比"), '<span data-src="name:zh_names:siec_group:fossil">化石能源</span>占比')
        with self.assertRaises(words.Refused):
            FX.fill(SPEC, F, "{name.IDN}增幅最大")
        FX.LEDGER["name:zh_names:iso2:VN"] = "越南"
        FX.LEDGER["name:other:iso3:VNM"] = "越南"
        with self.assertRaises(words.Refused):
            FX.fill(SPEC, F, "{name.VNM}增幅最大")
        FX.LEDGER = None
        prod.NAMES = {"VNM": "越南"}
        self.assertEqual(FX.fill(SPEC, F, "{name.VNM}增幅最大"), "越南增幅最大")

    def test_a_place_the_worded_head_prints_bare_is_marked_by_its_place_row(self):
        """FX.placed (r12-q2, 11-13): a worded dek naming the page's place bare prints it marked by its ledger row, the
        longest name first; a part's row, a marked name and a tag are left alone; no ledger leaves the text as it is."""
        FX.LEDGER = {"name:zh_names:iso2:DE": "德国", "name:zh_names:iso3:IND": "印度", "name:zh_names:iso3:IDN": "印度尼西亚",
                     "name:zh_names:siec:O4000XBIO": "石油"}
        de = '<span data-src="name:zh_names:iso2:DE">德国</span>'
        self.assertEqual(FX.placed("德国能源的最大流量"), f"{de}能源的最大流量")
        self.assertEqual(FX.placed("印度尼西亚和印度"), '<span data-src="name:zh_names:iso3:IDN">印度尼西亚</span>和'
                         '<span data-src="name:zh_names:iso3:IND">印度</span>')
        self.assertEqual(FX.placed(f"{de}石油最多"), f"{de}石油最多")
        self.assertEqual(FX.placed('<b class="n" title="德国">1</b>'), '<b class="n" title="德国">1</b>')
        FX.LEDGER = None
        self.assertEqual(FX.placed("德国能源"), "德国能源")

    def test_the_entry_text_is_escaped(self):
        FX.LEDGER = {"fact:ru": "<1>"}
        self.assertEqual(FX.entry("fact:ru", "tspan", None), '<tspan data-src="fact:ru">&lt;1&gt;</tspan>')

    def test_a_missing_src_refuses(self):
        FX.LEDGER = {"fact:ru": "155 亿立方米"}
        with self.assertRaises(FX.Refused) as e:
            FX.fill(SPEC, F, "{ru.n}")
        self.assertEqual(str(e.exception), "fact:ru.n is not in the request's ledger")
        with self.assertRaises(FX.Refused):
            FX.text("period:imp:2021")

    def test_a_record_cell_names_its_request_row(self):
        T = run.tables([
            {"src": "record:ev.csv/0", "table": "ev.csv", "dims": {"date": "2022-09-26"}, "time": "", "value": ""},
            {"src": "series:imp/RU:2022:OBS_VALUE", "table": "imp", "dims": {"partner": "RU"}, "time": "2022", "value": "1"},
            {"src": "fact:ru", "text": "155 亿立方米"},
        ])
        self.assertEqual(FX.cell_src(T["ev.csv"][0]), "record:ev.csv/0")
        self.assertEqual(T["imp"][0], {"partner": "RU", "TIME_PERIOD": "2022", "OBS_VALUE": "1"})
        self.assertEqual(FX.cell_src(T["imp"][0]), "series:imp/RU:2022:OBS_VALUE")
        with self.assertRaises(FX.Refused) as e:
            FX.cell_src(dict(T["ev.csv"][0]))  # a copy of the cell, not the one the request row built
        self.assertEqual(str(e.exception), "a record cell that no request row built")

    def test_a_family_at_another_year_than_the_map_refuses(self):
        spec = {"hero": {"data": {"t0": "2021", "t1": "2024", "legend_fact": "big", "label_fact": "lab"}},
                "facts": {"big": {"each": "partner", "time": "2021"}, "lab": {"each": "partner", "time": "2024"}}}
        run.fact_times(spec)
        spec["facts"]["lab"]["time"] = "2023"
        with self.assertRaises(FX.Refused) as e:
            run.fact_times(spec)
        self.assertEqual(str(e.exception), "map: the label_fact family lab is at 2023, the map's t1 is 2024")
        spec["facts"]["lab"]["time"] = "2024"; spec["facts"]["big"]["time"] = "2024"
        with self.assertRaises(FX.Refused) as e:
            run.fact_times(spec)
        self.assertEqual(str(e.exception), "map: the legend_fact family big is at 2024, the map's t0 is 2021")


class Page(unittest.TestCase):
    def test_a_placeholder_left_anywhere_refuses_and_only_a_template_brace_passes(self):
        """bus122: a {key} in text, an attribute, a style or a script (the layout script writes into the page) is found;
        a script's ${px} is not."""
        self.assertEqual(run.placeholders('<p title="{a}">{b.t}</p><style>x{c}</style><script>s.innerHTML=`{zz}${px}`</script>'),
                         ["{a}", "{b.t}", "{c}", "{zz}"])
        self.assertEqual(run.placeholders('<script>o+=`<path d="M${px},${py}"/>`;</script><style>a{color:red}</style>'), [])


class Words(unittest.TestCase):
    LEAVES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "runtime", "leaves_py")
    CJK = re.compile(r"[\u3000-\u303f\u3400-\u9fff\uff00-\uffef]")

    def test_no_leaf_writes_a_word_of_its_own(self):
        """Every CJK string in the leaves' code: only the recipe's kind name, which moves with the recipe's kind names."""
        found = []
        for f in sorted(os.listdir(self.LEAVES)):
            if not f.endswith(".py"): continue
            with open(os.path.join(self.LEAVES, f), "rb") as fh:
                for t in tokenize.tokenize(io.BytesIO(fh.read()).readline):
                    if t.type in (tokenize.STRING, getattr(tokenize, "FSTRING_MIDDLE", -1)) and self.CJK.search(t.string):
                        found.append((f, t.string))
        self.assertEqual(found, [("prod.py", '"\u7ed3\u8bba"')])

    def test_the_word_table_fills_its_placeholders(self):
        self.assertEqual(words.word("date.ymd", y=2022, m=9, d=26), "2022 \u5e74 9 \u6708 26 \u65e5")
        self.assertEqual(FX.tlabel("2024-S1"), "2024 \u5e74\u4e0a\u534a\u5e74")

    def test_a_topic_word_the_request_does_not_give_refuses(self):
        with self.assertRaises(FX.Refused) as e:
            prod.hub_name({})
        self.assertEqual(str(e.exception), "map: the map names no hub_name")
        with self.assertRaises(FX.Refused) as e:
            prod.need({"unit": ""}, "unit")
        self.assertEqual(str(e.exception), "the module names no unit")
        prod.NAMES = {"DE": "x"}
        try:
            self.assertEqual(prod.NAME("DE"), "x")
            for c in ("NO", "TOTAL", "_g"):  # NO has a name in places.json; that name is not used
                with self.assertRaises(FX.Refused) as e:
                    prod.NAME(c)
                self.assertEqual(str(e.exception), f"the request labels no name for {c}")
        finally:
            prod.NAMES = {}

    def test_a_knob_value_or_colour_without_its_words_refuses(self):
        self.assertEqual(prod.inset_note("frame"), words.word("inset.note.frame"))
        with self.assertRaises(FX.Refused) as e:
            prod.inset_note("box")
        self.assertEqual(str(e.exception), "inset: note 'box' is not one of frame, locator")
        self.assertEqual(prod.halo_words({}), words.word("halo.words"))
        self.assertEqual(prod.halo_words({"rise": "#36c", "words": "w"}), "w")
        for d in ({"fall": "#36c"}, {"focus": "SY", "other": "#999"}, {"other": "#999", "words": ""}):
            with self.assertRaises(FX.Refused) as e:
                prod.halo_words(d)
            self.assertEqual(str(e.exception), "map legend: the module sets its colours but gives no words for them")
        # a focus on the default colours is named by the request's label for it, and refuses without one
        with self.assertRaises(FX.Refused) as e:
            prod.halo_words({"focus": "SY"})
        self.assertEqual(str(e.exception), "the request labels no name for SY")
        prod.NAMES = {"SY": "叙利亚"}
        try:
            self.assertEqual(prod.halo_words({"focus": "SY"}), words.word("halo.focus", name="叙利亚"))
        finally:
            prod.NAMES = {}

    def test_members_come_from_the_request(self):
        with self.assertRaises(FX.Refused) as e:
            FX.members()
        self.assertEqual(str(e.exception), "the request gives no members")
        FX.MEMBERS = ["DE", "FR"]
        try:
            self.assertEqual(FX.members(), ["DE", "FR"])
        finally:
            FX.MEMBERS = None



class Child(unittest.TestCase):
    def test_a_keyed_spec_computes_each_derived_fact_after_what_it_reads(self):
        facts = {"gap": {"op": "minus", "a": "hi", "b": "lo"}, "hi": {}, "lo": {}, "x": {"op": "times", "a": "gap", "b": "hi"},
                 "y": {"op": "share", "a": "none", "b": "hi"}}
        self.assertEqual(FX.ordered(facts), ["hi", "lo", "gap", "x", "y"])
        # a spec already in order keeps it
        self.assertEqual(FX.ordered({"a": {}, "b": {"op": "share", "a": "a", "b": "a"}, "c": {}}), ["a", "b", "c"])

    def test_an_svg_layer_reports_the_texts_it_draws_as_layer_1_reads_them(self):
        svg = ('<g data-layer="legend"><g transform="translate(16,16)"><text x="72" y="25" font-size="12">浅色 '
               '<b data-src="period:t:2015">2015</b> &amp; <tspan data-src="fact:a.n">1</tspan></text></g></g>'
               '<text x="5" y="6" font-size="10" text-anchor="middle" dominant-baseline="central" transform="rotate(30 5 6)" '
               'data-src="name:x">俄</text>')
        texts, bad = run.drawn(svg)
        self.assertEqual(bad, [])
        self.assertEqual(texts, [
            dict(src="period:t:2015+fact:a.n", text="浅色 2015 & 1", x=88.0, y=41.0, size=12.0, anchor="start", baseline="", rot=0.0),
            dict(src="name:x", text="俄", x=5.0, y=6.0, size=10.0, anchor="middle", baseline="central", rot=30.0)])
        for svg, why in [('<g transform="scale(2)"><text x="1" y="1" font-size="9">z</text></g>', "a group transform 'scale(2)'"),
                         ('<text x="1" y="1" font-size="9" transform="rotate(10 4 4)">z</text>', "a text turned about (4, 4)")]:
            self.assertTrue(run.drawn(svg)[1][0].startswith(why), svg)

    def test_a_text_in_a_nested_svg_stands_where_the_svg_places_it(self):
        # as scmp.rl_map places the map: a nested svg at the circle's corner, its viewBox the map's own size
        ring = lambda vb, wh, inner: (f'<g clip-path="url(#rc)"><svg x="270" y="40" {wh} viewBox="{vb}" role="img">{inner}</svg></g>'
                                      '<text x="1" y="2" font-size="9" data-src="name:b">外</text>')
        name = '<g data-layer="map.names"><g transform="translate(5,5)"><text x="10" y="20" font-size="10" data-src="name:a">德国</text></g></g>'
        for vb, wh, at in [("0 0 600 600", 'width="600" height="600"', (285.0, 65.0, 10.0)),
                           ("0 0 300 300", 'width="600" height="600"', (300.0, 90.0, 20.0)),  # scaled 2
                           ("0 0 300 300", 'width="600" height="300"', (435.0, 65.0, 10.0)),  # fitted, centred across
                           ("-10 0 600 600", 'width="600" height="600"', (295.0, 65.0, 10.0))]:
            texts, bad = run.drawn(ring(vb, wh, name))
            self.assertEqual(bad, [])
            self.assertEqual([(t["x"], t["y"], t["size"]) for t in texts], [at, (1.0, 2.0, 9.0)], vb)
        texts, bad = run.drawn('<svg x="3" y="4"><text x="1" y="1" font-size="9" data-src="name:a">z</text></svg>')
        self.assertEqual((bad, texts[0]["x"], texts[0]["y"]), ([], 4.0, 5.0))
        for wh in ('width="100%" height="600"', 'width="600" height="600" preserveAspectRatio="none"'):
            self.assertTrue(run.drawn(ring("0 0 600 600", wh, name))[1][0].startswith("a nested svg"), wh)
        # an x or y that is no plain number is said, never read as 0 nor raised (e3 14:03)
        for xy in ('x="10%" y="5"', 'x="1.2.3" y="5"', 'x="3" y="."', 'x="3" y="5" width="1.2.3" height="9" viewBox="0 0 9 9"',
                   'x="3" y="5" width="9" height="9" viewBox="0 0 9 9.9.9"'):
            texts, bad = run.drawn(f'<svg {xy}><text x="1" y="1" font-size="9" data-src="name:a">z</text></svg>')
            self.assertTrue(bad and bad[0].startswith("a nested svg"), xy)

    def test_with_a_ledger_a_place_name_is_marked_with_its_name_row(self):
        prod.NAMES = {"DE": "德国", "EU27_2020": "欧盟"}
        try:
            self.assertEqual(prod.named("DE"), "德国")  # without a ledger, the bare name
            FX.LEDGER = {}
            self.assertEqual(prod.named("DE"), '<tspan data-src="name:zh_names:iso2:DE">德国</tspan>')
            hub = {"hub_name": "欧盟", "q": {"filter": {"geo": "EU27_2020"}}}
            self.assertEqual(prod.hub_named(hub), '<tspan data-src="name:zh_names:iso3:EU27_2020">欧盟</tspan>')
            texts, _ = run.drawn(f'<text x="1" y="1" font-size="9">{prod.hub_named(hub)}</text>')
            self.assertEqual((texts[0]["src"], texts[0]["text"]), ("name:zh_names:iso3:EU27_2020", "欧盟"))
            for d in ({**hub, "hub_name": "欧元区"}, {"hub_name": "欧盟"}):
                with self.assertRaises(FX.Refused) as e:
                    prod.hub_named(d)
                self.assertTrue(str(e.exception).startswith("map: the hub name"), e.exception)
        finally:
            prod.NAMES, FX.LEDGER = {}, None


def column_request(values=(("SE", "65.4"), ("DE", "30.25"), ("BE", "14.9")), ledger=None):
    """A column page's lines as layer 1 sends them (next_run's fill and bignums_fill; ledger as next_facts makes it), its
    bars bound external and placed where the core places them (placed_lines); a page whose frame refuses, as it is."""
    rows = [{"src": f"series:sdg/A.PC.{g}:2025:OBS_VALUE", "table": "sdg", "dims": {"freq": "A", "unit": "PC", "geo": g},
             "time": "2025", "value": v} for g, v in values]
    at = lambda g: {"table": "sdg", "filter": {"geo": g}, "time": "2025", "fmt": "pc"}
    spec = {"title": "标题", "dek": "导语", "kicker": "栏目", "source": "sdg", "refs": ["sdg"], "tables": {"sdg": {"id": "sdg"}},
            "facts": {"val": {"each": "geo", "table": "sdg", "time": "2025", "fmt": "pc"}, "hi": at("SE"), "lo": at("BE"),
                      "gap": {"op": "minus", "a": "hi", "b": "lo", "fmt": "pp"}, "times": {"op": "times", "a": "hi", "b": "lo", "fmt": "times"}},
            "fmts": {"pc": {"scale": 1, "dec": 2, "suffix": "%"}, "pp": {"scale": 1, "dec": 2, "suffix": " 个百分点"}, "times": {"scale": 1, "dec": 1, "suffix": "倍"}, "time": {}},
            "hero": {"unit": "单位：%", "data": {"chart": "bars", "by": "geo", "year": "2025", "family": "val",
                                                "ranked": [g for g, _ in values], "marks": ["BE"], "hi": "hi", "lo": "lo", "gap": "gap", "times": "times"}}}
    if ledger is None:
        ledger = {f"fact:val.{g}.n": v for g, v in values}
        ledger.update({"fact:hi.n": "65.40", "fact:lo.n": "14.90", "fact:gap.n": "50.50", "fact:times.n": "4.4", "period:sdg:2025": "2025"})
    knobs = {"spec": spec, "labels": {"SE": "瑞典", "DE": "德国", "BE": "比利时"}}
    rows = rows + [{"src": k, "text": v} for k, v in ledger.items()]
    line = lambda **kv: json.dumps({"node": "column", "panel": {"w": 1140, "h": 0, "frame": None}, "rows": rows, "knobs": knobs, **kv},
                                   ensure_ascii=False)
    lines = [line(phase="size"), line(layer="bignums"), line(layer="bars")]
    try:
        return placed_lines(lines)
    except FX.Refused:
        return lines


def change_request(ends=(("SE", "60.0", "65.4"), ("DE", "31.0", "30.25"), ("BE", "10.1", "14.9"))):
    """A change page's lines as layer 1 sends them: two ends of one table, bars.measure change, each place's change its
    family member with its unit (no big numbers)."""
    rows = [{"src": f"series:sdg/A.PC.{g}:{t}:OBS_VALUE", "table": "sdg", "dims": {"freq": "A", "unit": "PC", "geo": g}, "time": t, "value": v}
            for g, a, b in ends for t, v in (("2015", a), ("2025", b))]
    by = sorted(ends, key=lambda e: float(e[1]) - float(e[2]))
    spec = {"title": "标题", "dek": "导语", "kicker": "栏目", "source": "sdg", "refs": ["sdg"], "tables": {"sdg": {"id": "sdg"}},
            "facts": {"val": {"each": "geo", "table": "sdg", "time": "2025", "fmt": "pc"}},
            "fmts": {"pc": {"scale": 1, "dec": 2, "suffix": "%"}, "time": {}},
            "hero": {"unit": "单位：个百分点", "style": {"bars": {"measure": "change"}},
                     "data": {"chart": "bars", "by": "geo", "t0": "2015", "year": "2025", "family": "val", "ranked": [g for g, _, _ in by], "marks": ["BE"]}}}
    ledger = {f"fact:val.{g}": f"{float(b) - float(a):+.2f} 个百分点" for g, a, b in ends}
    ledger.update({"period:sdg:2015": "2015", "period:sdg:2025": "2025"})
    knobs = {"spec": spec, "labels": {"SE": "瑞典", "DE": "德国", "BE": "比利时"}}
    rows = rows + [{"src": k, "text": v} for k, v in ledger.items()]
    line = lambda **kv: json.dumps({"node": "change", "panel": {"w": 1140, "h": 0, "frame": None}, "rows": rows, "knobs": knobs, **kv},
                                   ensure_ascii=False)
    return [line(phase="size"), line(layer="bars")]


def child(lines):
    """run.py as layer 1 runs it: one reply per line."""
    out = subprocess.run([sys.executable, "-I", "-B", os.path.join(Words.LEAVES, "run.py")], input="\n".join(lines) + "\n",
                         capture_output=True, text=True, check=True).stdout
    return [json.loads(l) for l in out.splitlines()]


def UNPUNCT(html):
    """(bytes now, bytes before 11-28) of the CJK marks change on a page's css: the two @font-face rules of "PJ Punct" (read off
    the page, one per weight), the font first in --serif, and the body's text-spacing-trim."""
    faces = re.findall(r'@font-face\{font-family:"PJ Punct";[^}]*\}\n', html)
    assert len(faces) == 2, faces
    return [(f, "") for f in faces] + [('--serif:"PJ Punct","Songti SC"', '--serif:"Songti SC"'),
                                       ("font:16px/24px var(--sans);text-spacing-trim:trim-start}", "font:16px/24px var(--sans)}")]


class Column(unittest.TestCase):
    def test_placed_level_bars_with_a_value_below_0_put_the_axis_at_the_zero_line(self):
        # 11-07: the axis the placed bars draw is the zero line the bars node hangs them from, not the first bar's left edge
        import bars_node, column
        from types import SimpleNamespace as NS
        vals = [("BE", -1.0), ("SE", 65.4), ("DK", 10.0)]
        req = {"rows": {"x0": 0, "lw": 60, "vw": 40, "bw": 500, "top": 20, "row": 24, "inset": 3},
               "marks": [{"id": c, "item": i, "value": v} for i, (c, v) in enumerate(vals)], "texts": []}
        rep = bars_node.reply(req)["marks"]
        items = [{"code": c, "mark": rep[c]} for c, _ in vals]
        z = column.zero_x(NS(vals=vals), items)
        self.assertAlmostEqual(z, rep["SE"]["x"]); self.assertAlmostEqual(z, rep["BE"]["x"] + rep["BE"]["w"])
        self.assertGreater(z, items[0]["mark"]["x"])
        pos = [("SE", 65.4), ("DK", 10.0)]
        rep = bars_node.reply({**req, "marks": [{"id": c, "item": i, "value": v} for i, (c, v) in enumerate(pos)]})["marks"]
        self.assertEqual(column.zero_x(NS(vals=pos), [{"code": c, "mark": rep[c]} for c, _ in pos]), rep["SE"]["x"])

    def test_a_column_page_sizes_draws_both_layers_from_the_ledger_and_lays_the_page_out(self):
        size, nums, bars = child(column_request())
        self.assertEqual(size["w"], 1140)
        self.assertEqual(size["h"], 6 + 24 * 3 + 4)
        self.assertEqual(set(nums), {"html"})
        for src in ("fact:hi.n", "fact:lo.n", "fact:gap.n", "fact:times.n", "name:zh_names:iso2:SE", "name:zh_names:iso2:BE"):
            self.assertIn(f'data-src="{src}"', nums["html"])
        self.assertEqual([(t["src"], t["text"]) for t in bars["texts"]],
                         [("name:zh_names:iso2:SE", "瑞典"), ("fact:val.SE.n", "65.4"), ("name:zh_names:iso2:DE", "德国"),
                          ("fact:val.DE.n", "30.25"), ("name:zh_names:iso2:BE", "比利时"), ("fact:val.BE.n", "14.9")])
        self.assertTrue(all(0 <= t["x"] <= 1140 and 0 <= t["y"] <= size["h"] for t in bars["texts"]))
        # every digit drawn is inside a mark
        self.assertFalse(re.search(r"\d", re.sub(r"<(\w+)[^>]*data-src[^>]*>[^<]*</\1>|<[^>]*>", "", nums["html"] + bars["svg"])))
        page = child(column_request()[:3] + [json.dumps({"phase": "page", "layers": {"bignums": nums["html"], "bars": bars["svg"]}})])[3]
        html = page["html"]
        self.assertIn(nums["html"].replace('<div class="bns"', '<div data-layer="bignums" class="bns"', 1), html)
        self.assertIn(f'<g data-layer="bars">{bars["svg"]}</g>', html)
        self.assertIn('data-module-id="column"', html)
        self.assertIn('<span data-src="period:sdg:2025">2025</span>', html)
        self.assertEqual(run.placeholders(html), [])

    def test_the_change_page_reads_its_bars_as_they_are_drawn(self):
        # (11-30) the hero's reading line says how the change bars run: a rise right of the zero line, a fall left, the two ends the
        # table's periods (ledger entries, never a year of its own); bars that all moved one way say only that a longer bar moved
        # more. Both shapes drawn, the words read against the geometry: each bar's side of the zero line is its change's sign
        for ends, both in (((("SE", "60.0", "65.4"), ("DE", "31.0", "30.25"), ("BE", "10.1", "14.9")), True),
                           ((("SE", "60.0", "65.4"), ("DE", "29.0", "30.25"), ("BE", "10.1", "14.9")), False)):
            with self.subTest(both=both):
                lines = change_request(ends)
                got = child(lines)[1:]
                page = child(lines + [json.dumps({"phase": "page", "layers": {"bars": got[0].get("svg") or got[0].get("html")}})])[-1]["html"]
                how = re.search(r'<div class="crd" data-part="how_to_read">(.*?)</div>', page, re.S)[1]
                self.assertNotIn("怎么读", how)   # (12-01) no tag word before the reading line
                self.assertIn('<span data-src="period:sdg:2015">2015</span>', how)
                self.assertIn('<span data-src="period:sdg:2025">2025</span>', how)
                self.assertEqual("零线右边是升、左边是降" in how, both, how)
                self.assertEqual("变化幅度" in how, not both, how)   # (12-03) a legend line: bar length = the size of the change
                svg = re.search(r'<svg class="bars[^"]*".*?</svg>', page, re.S)[0]
                z = float(re.search(r'<line x1="([\d.]+)" x2="\1"', svg)[1])
                rects = [(float(x), float(w)) for x, w in re.findall(r'<rect x="([\d.]+)" y="[\d.]+" width="([\d.]+)"', svg)]
                chg = sorted(((g, float(b) - float(a)) for g, a, b in ends), key=lambda e: -e[1])   # the rows' order (ranked: the largest change first)
                self.assertEqual(len(rects), len(chg))
                for (x, w), (g, v) in zip(rects, chg):
                    if v > 0: self.assertGreaterEqual(x, z - 0.1, g)        # a rise runs right of the zero line
                    else: self.assertLessEqual(x + w, z + 0.1, g)          # a fall runs left of it
                self.assertEqual(any(v < 0 for _, v in chg) and any(v > 0 for _, v in chg), both)

    def test_the_column_and_change_pages_are_byte_for_byte_the_bars_pages_they_were(self):
        """The column frame's main layer is its recipe's (run.MAIN), the bars on a column and a change page: their html is the
        page built before the frame took a declared main layer (the sha256 of this page's html at that commit, the same
        lines run through run.py; since R11 with tokens.css declaring the one accent #c93f2b, the only byte that moved), so the
        bars' page did not move when the frame stopped requiring them. Since B3 (11-04) the column page's style carries the
        noted grey's legend swatch rule, the only bytes that moved: without that rule the page is the one it was. Since review
        11-08 (SCMP P25) the legend line and both its rules are gone: the sha256s below are the pages without them (a page
        holds no "ak" class), the rest as before. Since 11-22 the change page draws no map: its unit line names the two ends
        (column.span_years) where it named the bars' years and the map's, the only bytes that moved on it. Since 11-22 the
        title rule carries text-wrap: pretty (a wrapped title leaves no lone character), the only bytes that moved on both.
        Since 11-24 only the first big number is in the accent (knob bignums.accent_n, default 1): the css gains one rule
        (.bn[data-hot] .bv b.n) and the first cell carries data-hot, the only bytes that moved on the column page (on the change
        page, which has no big numbers, the css rule is the only change). Since 11-27 every page's css keeps a name span on one
        line (prod.CSS: a name the name table gives never breaks inside): that one rule is the only bytes that moved on both, and
        without it each page is the one it was (the sha256s below are taken with it dropped). Since 11-28 the serif's CJK marks
        are set in PingFang SC (tokens.css: the two "PJ Punct" @font-face rules, "PJ Punct" first in --serif) and the body trims
        a line-starting mark (text-spacing-trim): those bytes are the only ones that moved on both, and with them taken back
        (UNPUNCT) each page is the one it was. Since 11-28 a year after a Chinese character stands a space from it (words.CJK_NUMBER:
        column.change_years "{a} [year word] to {b}"): that space on the change page is the only byte that moved, and with it taken back the
        page is the one it was. Since 11-30 the hero says how to read its bars and what their red means, two lines under the unit
        line (column.reading: .crd and .keyline, with their css): with those taken back each page is the one it was. Since 11-30
        the page's --bar is the light category grey #d3d3d3 (scmp.py, one set of greys a page; it was #d6d6d6): with it taken back
        each page is the one it was.
        Since 11-30 no text of a page is under 14 px: the bars' labels (bars.size 13 -> 14, which moves
        their rows and bar lengths), the unit line (.cu 12 -> 14 px) and the source line (scmp.SOURCE_PX 13 -> 14); the pages'
        words are the same characters, so the sha256s are re-taken from the pages as they are now (as on 11-08). The how and key lines and the grey are taken back on top of that."""
        READ_CSS = (".hero.column{display:flex;flex-direction:column}.hero.column .crd,.hero.column .keyline{order:2}.hero.column .crd{font:400 14px/1.6 var(--sans);color:var(--t-sec);margin-top:10px}.hero.column .crd b{font-weight:700;"
                    "color:var(--t-title);margin-right:16px}.hero.column .keyline{font:400 14px/1.6 var(--sans);color:var(--t-body);margin-top:4px}")
        def sha(lines, names, drop=""):
            got = child(lines)[1:]
            self.assertFalse([g for g in got if "refused" in g], got)
            layers = {n: g.get("svg") or g.get("html") for n, g in zip(names, got)}
            html = child(lines + [json.dumps({"phase": "page", "layers": layers})])[-1]["html"]
            if drop:
                self.assertEqual(html.count(drop), 1)
                html = html.replace(drop, "")
            for new, old in UNPUNCT(html):
                self.assertEqual(html.count(new), 1, new)
                html = html.replace(new, old)
            html = html.replace("</span> 年至 <span", "</span> 年至<span")
            html = html.replace("color:var(--accent-text,var(--accent))", "color:var(--accent)")   # (12-03) the accent as type is its text variant, 4.5:1; the page was pinned before it
            self.assertEqual(html.count("--bar:#d3d3d3;"), 1)
            html = html.replace("--bar:#d3d3d3;", "--bar:#d6d6d6;")
            # (12-05) a page with no closing sentence ends in the dark band with its source line alone: the pinned page is the page before the band
            import scmp
            self.assertEqual(html.count(scmp.CLOSE_CSS), 1)
            html = html.replace(scmp.CLOSE_CSS, "")
            self.assertEqual(len(re.findall(r'<div class="close bare">(<footer>.*?</footer>)</div>', html, flags=re.S)), 1)
            html = re.sub(r'<div class="close bare">(<footer>.*?</footer>)</div>', r"\1", html, count=1, flags=re.S)
            self.assertEqual(html.count(READ_CSS), 1)
            html = html.replace(READ_CSS, "")
            self.assertEqual(len(re.findall(r'<div class="crd" data-part="how_to_read">', html)), 1)
            html = re.sub(r'<div class="crd" data-part="how_to_read">.*?</div>(<div class="keyline" data-part="legend_key">.*?</div>)?', "", html, count=1, flags=re.S)
            return hashlib.sha256(html.encode("utf-8")).hexdigest()
        # (12-06) re-taken once: each bar gained data-code (the mark contract, scripts/test_mark_contract.py), three attributes a page; with
        # those taken out the old and the new page are equal
        # every page compared byte for byte (user 11-08: the sha256s re-taken from the pages as they are now), and none holds the
        # legend line or its rules
        for lines, names, want in ((column_request(), ["bignums", "bars"], "a3f1cce179ecf3eaed358bd00a37c62fc39adf79efd8c4f750e471fb5b0da11d"),
                                   (change_request(), ["bars"], "fc8b85f582265d2f8c1a2c9907fbc1b7e0ef2355f367ca09a8c92229b6246fc1")):
            self.assertEqual(sha(lines, names, drop='span[data-src^="name:"]{white-space:nowrap}\n'), want, names)
            got = child(lines)[1:]
            html = child(lines + [json.dumps({"phase": "page", "layers": {n: g.get("svg") or g.get("html") for n, g in zip(names, got)}})])[-1]["html"]
            self.assertNotIn('class="ak', html)
            self.assertNotIn(".hero.column .ak", html)
        self.assertIn('<svg class="bars pub-chart"', child(change_request() + [json.dumps({"phase": "page", "layers": {"bars": child(change_request())[1]["svg"]}})])[-1]["html"])

    def test_a_column_page_with_no_big_numbers_gives_the_title_the_whole_header(self):
        # a column page with no big numbers: no box, the header wide (the title across the page), the title's scope bracket one piece
        lines = column_request()
        spec = json.loads(lines[0])["knobs"]["spec"]
        spec["title"] = "谁领先，谁垫底（欧盟）"
        lines = [json.dumps({**json.loads(l), "knobs": {**json.loads(l)["knobs"], "spec": spec}}, ensure_ascii=False) for l in (lines[0], lines[2])]
        size, bars = child(lines)
        html = child(lines + [json.dumps({"phase": "page", "layers": {"bars": bars["svg"]}})])[2]["html"]
        self.assertIn('<header class="hh wide">', html)
        self.assertIn(".hh.wide{grid-template-columns:1fr}", html)
        self.assertIn("text-spacing-trim:trim-start", re.search(r"\.hh h1\{[^}]*\}", html)[0])  # a line the bracket starts loses its blank half
        self.assertNotIn('data-layer="bignums"', html)
        self.assertIn('<h1>谁领先，谁垫底<span class="nb">（欧盟）</span></h1>', html)
        self.assertIn(".hh h1 .nb{white-space:nowrap}", html)
        self.assertEqual(run.placeholders(html), [])

    def test_a_column_page_refuses_what_it_cannot_print_or_draw(self):
        for values, ledger, why in [
            ((("SE", "-65.4"), ("BE", "-1")), None, "bars: the values are not all 0 or more"),
            ((("SE", "65.4"), ("BE", "14.9")), {"fact:val.SE.n": "65.4"}, "fact:val.BE.n is not in the request's ledger"),
        ]:
            got = child(column_request(values, ledger)[:1])[0]
            self.assertTrue(got["refused"][0].startswith(f"size: {why}"), got)
        # 11-07 (round 2: n23, n28, n36, n42): a value below 0 with one above it is a bar left of the zero line, no refusal
        self.assertNotIn("refused", child(column_request((("SE", "65.4"), ("BE", "-1")), None)[:1])[0])
        lines = column_request()
        bad = json.loads(lines[0]); bad["node"] = "pie"
        self.assertEqual(child([json.dumps(bad)])[0]["refused"], ["size: no page recipe pie; e.g. one of ring|total_columns|column|change|flow|composition_steps|composition|one_line|ranked_bars|change_bars|block_ranks|scmp|page_story|composition_story|page_short3|page_named"])
        page = child(lines[:2] + [json.dumps({"phase": "page", "layers": {"bignums": "x"}})])[2]
        self.assertEqual(page["refused"], ["page: no layer bars"])

    def test_the_big_numbers_print_the_items_given_and_a_label_with_a_digit_refuses(self):
        def nums(items):
            line = json.loads(column_request()[1]); line["knobs"]["spec"]["hero"]["data"]["bignums"] = items
            return child([json.dumps(line, ensure_ascii=False)])[0]
        got = nums([{"fact": "hi", "label": {"word": "column.hi", "name": "SE"}},
                    {"fact": "gap", "label": {"word": "scmp.bn.ch", "name": "BE", "by_sign": "gap"}}])
        for src in ("fact:hi.n", "fact:gap.n", "name:zh_names:iso2:SE", "name:zh_names:iso2:BE"):
            self.assertIn(f'data-src="{src}"', got["html"])
        self.assertIn(words.word("scmp.bn.ch.rise", name="").removeprefix("："), got["html"].replace("</span>", ""))
        got = nums([{"fact": "hi", "label": {"word": "date.y", "y": {"src": "period:sdg:2025"}}}])  # a ledger entry fills, marked
        self.assertIn('<span data-src="period:sdg:2025">2025</span>', got["html"])
        neither = "fills {} with neither a place the request names nor a ledger entry"
        for items, why in [
            ([{"fact": "hi", "label": {"word": "date.y", "y": "2025"}}], neither.format("y")),  # a digit no ledger entry marks
            ([{"fact": "hi", "label": {"word": "scmp.note.share", "y": "去年", "v": "三成"}}], neither.format("y")),  # Chinese numerals are no Nd
            ([{"fact": "hi", "label": {"word": "scmp.note.share", "y": {"src": "period:sdg:2025"}, "v": "<b>翻倍</b>"}}], neither.format("v")),  # html
            ([{"fact": "hi", "label": {"word": "scmp.bn.ch", "name": "XX", "by_sign": "hi"}}], neither.format("name")),  # a code with no name
            ([{"fact": "hi", "label": "最高 65.4%"}], "label is not a word-table key"),
            ([{"fact": "nope", "label": {"word": "column.gap"}}], "names no fact the page has"),
            ([{"fact": "hi", "label": {"word": "column.gap", "by_sign": "nope"}}], "signs by 'nope', not its own fact hi"),
            ([{"fact": "hi", "label": {"word": "scmp.bn.tot", "by_sign": "gap"}}], "signs by 'gap', not its own fact hi"),
            ([{"fact": "gap", "label": {"word": "scmp.bn.tot.fall"}}], "names its own fall or rise word scmp.bn.tot.fall; by_sign picks it"),
            ([{"fact": "gap", "label": {"word": "scmp.bn.tot.flat"}}], "names its own fall or rise word scmp.bn.tot.flat; by_sign picks it"),
        ]:
            self.assertEqual(nums(items)["refused"], [f"bignums: bignums: item 0 {why}"], items)
        self.assertEqual(nums([])["refused"], ["bignums: bignums: 0 items; 1 to 6 are drawn"])
        self.assertEqual(nums([{"fact": "hi", "label": {"word": "column.hi"}}])["refused"], ["bignums: the word column.hi is given no name"])

    def test_a_change_that_prints_as_0_is_flat_and_the_sign_is_the_programs(self):
        def label(gap_n):
            lines = column_request()
            line = json.loads(lines[1]); line["knobs"]["spec"]["hero"]["data"]["bignums"] = [{"fact": "gap", "label": {"word": "scmp.bn.tot", "by_sign": "gap"}}]
            line["knobs"]["spec"]["facts"]["gap"] = {"op": "minus", "a": "hi", "b": "hi2", "fmt": "pp"}
            line["knobs"]["spec"]["facts"]["hi2"] = {"table": "sdg", "filter": {"geo": "SE"}, "time": "2025", "fmt": "pc"}
            line["rows"] = [r for r in line["rows"] if r.get("src") != "fact:gap.n"] + [{"src": "fact:gap.n", "text": gap_n}]
            return child([json.dumps(line, ensure_ascii=False)])[0]["html"]
        html = label("0.00")  # hi - hi: 0, so neither a fall nor a rise
        self.assertIn(words.word("scmp.bn.tot.flat"), html)
        self.assertNotIn(words.word("scmp.bn.tot.rise"), html)

    def test_the_trend_reads_digits_of_any_script_and_refuses_what_is_no_number(self):
        import column  # noqa: E402
        c = type("C", (), {})()
        FX.LEDGER = {}
        try:
            for v, shown, want in [(1.2, "１.２", ".rise"), (-0.004, "０", ".flat"), (-0.3, "٠.٣", ".fall"), (0.0, "0", ".flat"), (-0.0, "0.00", ".flat")]:
                c.F = {"k": {"v": v}}; FX.LEDGER["fact:k.n"] = shown
                self.assertEqual(column.trend(c, "k"), want, (v, shown))
            for v in (True, False, float("nan"), float("inf"), "3"):
                c.F = {"k": {"v": v}}
                with self.assertRaisesRegex(FX.Refused, "is no number"):
                    column.trend(c, "k")
        finally:
            FX.LEDGER = None

    def test_an_scmp_frame_without_an_extent_and_a_profile_legend_with_a_ledger_refuse(self):
        FX.LEDGER = {"fact:x.n": "1"}
        try:
            with self.assertRaisesRegex(FX.Refused, r"scmp: the request gives the map no extent"):
                run.scmp.SquareFrame(None, {"data": {"chart": "flowmap"}})
            with self.assertRaisesRegex(FX.Refused, r"profile: a legend is free words"):
                prod.profile(None, {"legend": "图例 3 种"}, 100)
        finally:
            FX.LEDGER = None

    def test_a_ring_month_with_no_row_is_a_box_on_the_band_and_a_legend_line_never_a_text_without_src(self):
        """The gas monthly table has no 2024-03 row: the ring layer drew a bare word there, which layer 1 refuses (a text
        with no src). The month is now an empty box (no text), and the legend's html says what the box means."""
        import math, types
        ms = run.scmp.months("2024-01", "2024-06")
        for one, gaps in [({t: 1.0 for t in ms if t != "2024-03"}, ["2024-03"]), ({t: 1.0 for t in ms}, []),
                          ({"2024-01": 1.0, "2024-06": 2.0}, ["2024-02", "2024-03", "2024-04", "2024-05"])]:
            f = types.SimpleNamespace(ms=ms, one=one, n=len(ms), R1=200.0, cx=300.0, cy=300.0, h={}, c=None, _ins=None)
            f.ang = lambda i, f=f: math.radians(-90 + 360 * i / f.n)
            f.pt = lambda a, r, f=f: (f.cx + r * math.cos(a), f.cy + r * math.sin(a))
            svg = run.scmp.gap_marks(f)
            self.assertEqual(run.drawn(svg), ([], []), gaps)  # no text at all, so none without a src
            self.assertEqual(re.findall(r'data-gap="([\d-]+)"', svg), gaps)
            lg = run.scmp.rl_legend(f, None)
            self.assertEqual(words.word("ring.gap") in lg, bool(gaps), gaps)
            self.assertEqual(lg == "", not gaps, gaps)  # no unit and no gap: no legend box
        self.assertNotIn('word("missing")', open(run.scmp.__file__, encoding="utf-8").read().split("def rl_ring", 1)[1].split("\ndef ", 1)[0])

    def test_the_ring_splits_its_months_by_the_headline_years_and_its_legend_names_them(self):
        """Owner 11-03: the ring's months inside the headline's years are drawn as the band is, the rest faded, and the
        legend line names the years from the map's table; with no years given, nothing is faded and no line is printed."""
        import types
        ms = run.scmp.months("2020-11", "2024-02")
        for ins, inside, line in [({"from": "2021", "to": "2023"}, [t for t in ms if "2021" <= t[:4] <= "2023"], True),
                                  ({"from": "2015", "to": "2024"}, ms, False), (None, ms, False)]:
            h = {"ring": {"inside": ins} if ins else {}, "data": {"q": {"table": "t"}}}
            f = types.SimpleNamespace(ms=ms, one={t: 1.0 for t in ms}, h=h, c=None, _ins=None)
            parts = run.scmp.split_months(f)
            self.assertEqual([t for fd, p in parts if not fd for t in p], inside, ins)
            self.assertEqual(sorted(t for _, p in parts for t in p), ms, ins)  # every month once
            FX.LEDGER = {"period:t:2021": "2021", "period:t:2023": "2023", "period:t:2015": "2015", "period:t:2024": "2024"}
            try:
                lg = run.scmp.rl_legend(f, None)
            finally:
                FX.LEDGER = None
            self.assertEqual('data-word="ring.inside"' in lg, line, ins)
            if line:
                self.assertIn('data-legend="ring"', lg)
                self.assertIn('<span data-src="period:t:2021">2021</span> 年至 <span data-src="period:t:2023">2023</span> 年', lg)

    def test_the_ring_page_s_map_is_a_reference_its_line_naming_the_later_year_and_the_unit(self):
        """Owner 11-03 15:14: the ring page's map draws each source at the later year only (no earlier-year halo), and the
        ring's legend says so with the registry's word, the year from the map's table and the unit of its label family."""
        import types
        ms = run.scmp.months("2024-01", "2024-03")
        c = types.SimpleNamespace(spec={"facts": {"lab_t1": {"fmt": "m"}}, "fmts": {"m": {"suffix": " 百万立方米"}}})
        h = {"ring": {}, "data": {"q": {"table": "t"}, "t1": "2024", "label_fact": "lab_t1", "legend_word": "ring.map.t1", "halo": False}}
        f = types.SimpleNamespace(ms=ms, one={t: 1.0 for t in ms}, h=h, c=c, _ins=None)
        FX.LEDGER = {"period:t:2024": "2024"}
        try:
            lg = run.scmp.rl_legend(f, None)
        finally:
            FX.LEDGER = None
        self.assertIn('data-legend="ring"', lg)
        self.assertIn('<div class="gapw" data-word="ring.map.t1">地图线宽＝<span data-src="period:t:2024">2024</span> 年各来源输入量，单位：百万立方米</div>', lg)
        m = types.SimpleNamespace(d={"halo": False}, c=c, t0="2015", t1="2024")
        self.assertEqual(prod.ml_legend(m, None), "")  # no halo, so no halo lines on the map

    def test_an_inset_with_no_room_on_a_ring_map_goes_to_the_ring_s_corner_and_is_no_left_out_mark(self):
        """The gas ring page stopped at the bake with "map.inset does not fit: 副图": the map found no free room inside for
        the locator inset and marked it left out, though the ring then sets it in a corner outside the ring (rl_inset). A
        ring's map (its frame hands _ret) now leaves nothing and says nothing; a map with no such fallback still marks it."""
        import types
        geom = prod.inset_geom
        try:
            prod.inset_geom = lambda m, w: ("geometry", 60)
            for ret, want in (({}, ""), (None, f'<g data-left="{words.word("inset.left")}"></g>')):
                d = {"round": True, "style": {}}
                if ret is not None: d["_ret"] = ret
                m = types.SimpleNamespace(d=d, W=400, H=400, P=lambda *p: (0, 0), hx=200, hy=200, inside=lambda b, pad: False)
                self.assertEqual(prod.ml_inset(m, prod.Occ()), want, ret)
                if ret is not None: self.assertNotIn("inset", ret)  # the ring's corner (inset_spot) is then taken
        finally:
            prod.inset_geom = geom

    def test_a_ring_corner_inset_is_taken_only_clear_of_the_legend_the_ring_and_the_page_edge(self):
        """Dropping the map's left-out mark is safe only because the ring checks its corner: a box over the legend (its
        map line wrapped long), the band or past the page edge is refused, a chosen corner with no clear room leaves the
        inset out with the mark the bake refuses, and auto takes a clear corner."""
        import types
        scmp = run.scmp
        mf, geom = prod.MapFrame, prod.inset_geom
        ms = [f"{y}-{m:02d}" for y in (2019, 2020) for m in range(1, 13)]
        def frame(style):
            f = object.__new__(scmp.RingFrame)
            f.W, f.R0, f.DEP, f.GAP0, f.GD = 1140, 300, 58, 24, -90
            f.ms, f.n = ms, len(ms); f.one = {t: 0.5 for t in ms if t != "2020-06"}; f.tot = {}; f.mx = 1
            f.cx, f.cy = 570, 408; f.RC, f.R1, f.RO = 304, 330, 388; f.H = 836; f.S = 600; f.events = []; f.ret = {}; f.c = None
            f.h = {"data": {"chart": "flowmap", "legend_word": "ring.map.t1", "t1": "2024"}, "unit": "百万立方米",
                   "ring": {"inside": {"from": "2019", "to": "2019"}}, "style": style}
            return f
        long_legend = {"legend": {"width": 160, "size": 15}}
        try:
            prod.MapFrame = lambda c, d, w, h: types.SimpleNamespace(d=d)
            prod.inset_geom = lambda m, w: ("far", (0, 0, 1, 1), 1, 1, 150)
            f = frame(long_legend); lgb = scmp.legend_box(f); pts = scmp.ring_pts(f)
            self.assertGreater(lgb[3], 130 - 18)  # the long map line pushes the legend past where the inset used to start
            # must fail: the old top-right spot (below_legend 130) runs into the legend's map line
            self.assertEqual(scmp.corner_clash(f, (f.W - 258, 112, f.W - 8, 130 + 150 + 14), lgb, pts), "legend")
            self.assertEqual(scmp.corner_clash(f, (f.W - 258, 700, f.W - 8, 900), None, []), "page edge")
            self.assertEqual(scmp.corner_clash(f, (f.W - 258, 300, f.W - 8, 450), None, pts), "ring")
            # top-right chosen: below the long legend it meets the band, so the inset is left out with the mark
            f = frame({**long_legend, "inset": {"corner": "tr"}})
            self.assertIsNone(scmp.inset_spot(f))
            self.assertEqual(scmp.rl_inset(f, prod.Occ()), f'<g data-left="{words.word("inset.left")}"></g>')
            # auto: a corner clear of all three
            f = frame(long_legend); got = scmp.inset_spot(f)
            self.assertIsNotNone(got)
            y0, corner, box = got[3], got[5], got[6]
            self.assertIsNone(scmp.corner_clash(f, (box[0], box[1], box[2], y0 + 150 + (14 if corner[0] == "t" else 0)), lgb, pts))
        finally:
            prod.MapFrame, prod.inset_geom = mf, geom

    def test_a_ring_corner_measures_the_legend_as_printed_and_keeps_off_leads_marks_and_callouts(self):
        """Review of the corner check: the legend's lines are 17px even at a smaller size, the map line is measured with the
        label fact's own unit, and a corner box over an event's lead or a value mark, or a corner holding callouts, is refused."""
        import math
        import types
        scmp = run.scmp
        mf, geom = prod.MapFrame, prod.inset_geom
        ms = [f"{y}-{m:02d}" for y in (2019, 2020) for m in range(1, 13)]
        def frame(style, suffix="", events=(), marks=()):
            f = object.__new__(scmp.RingFrame)
            f.W, f.R0, f.DEP, f.GAP0, f.GD = 1140, 300, 58, 24, -90
            f.ms, f.n = ms, len(ms); f.one = {t: 0.5 for t in ms}; f.tot = {}; f.mx = 1
            f.cx, f.cy = 570, 408; f.RC, f.R1, f.RO = 304, 330, 388; f.H = 836; f.S = 600; f.ret = {}
            f.events = [({}, a, {}) for a in events]
            f.c = types.SimpleNamespace(spec={"fmts": {"bcm": {"suffix": suffix}}, "facts": {"lab": {"fmt": "bcm"}}},
                                        F={"m1": {"t": "2019-03", "v": 0.5, "fmt": "n"}})
            f.h = {"data": {"chart": "flowmap", "legend_word": "ring.map.t1", "t1": "2024", "label_fact": "lab"},
                   "ring": {"marks": [{"key": k} for k in marks]}, "style": style}
            return f
        try:
            prod.MapFrame = lambda c, d, w, h: types.SimpleNamespace(d=d)
            prod.inset_geom = lambda m, w: ("far", (0, 0, 1, 1), 1, 1, 80)
            # font size 9: the page keeps 17px lines (map line and caption, one line each), not 9 * 17 / 12
            self.assertEqual(scmp.legend_box(frame({"legend": {"size": 9}}, "%"))[3], 2 * 17 + 10)
            # a 5-character unit wraps the map line at the default width; "%" does not
            self.assertEqual(scmp.legend_box(frame({}, "百万立方米"))[3] - scmp.legend_box(frame({}, "%"))[3], 17)
            # an event's dotted lead runs into a top-right box; a value mark outside the band likewise
            f = frame({}, events=[math.radians(-30)])
            self.assertEqual(scmp.corner_clash(f, (900, 180, 1132, 230), None, scmp.ring_pts(f)), "leader")
            self.assertIsNone(scmp.corner_clash(frame({}), (900, 180, 1132, 230), None, scmp.ring_pts(frame({}))))
            f = frame({}, marks=["m1"]); a = f.t2a("2019-03-15"); x, y = f.pt(a, 330 + 29 + 12)
            self.assertEqual(scmp.corner_clash(f, (x - 3, y - 3, x + 3, y + 3), None, scmp.ring_pts(f)), "mark")
            self.assertIsNone(scmp.corner_clash(frame({}), (x - 3, y - 3, x + 3, y + 3), None, scmp.ring_pts(frame({}))))
            # top right is clear with no event there; an event in that quarter (its lead below the box) puts a callout
            # there, so the chosen corner is refused with the mark and auto goes to a corner with none
            self.assertIsNotNone(scmp.inset_spot(frame({"inset": {"corner": "tr"}})))
            f = frame({"inset": {"corner": "tr"}}, events=[math.radians(-10)])
            self.assertIsNone(scmp.corner_clash(f, (882, 112, 1132, 224), scmp.legend_box(f), scmp.ring_pts(f)))
            self.assertIsNone(scmp.inset_spot(f))
            self.assertEqual(scmp.rl_inset(f, prod.Occ()), f'<g data-left="{words.word("inset.left")}"></g>')
            got = scmp.inset_spot(frame({}, events=[math.radians(-10)]))
            self.assertIsNotNone(got); self.assertNotEqual(got[5], "tr")
        finally:
            prod.MapFrame, prod.inset_geom = mf, geom

    def test_a_note_names_the_other_place_by_its_name_row_and_never_a_free_name(self):
        """J2 (owner 11-04): a gap two decimals cannot bring within 5% is not printed; the note names the other place
        (its words a name segment, printed from its name row's ledger entry) and only which is higher."""
        import wbkit
        src = wbkit.name_row("BE", "place")
        FX.LEDGER = {src: "比利时"}
        try:
            got = wbkit.segs([{"word": "column.note.rise_most"}, {"word": "column.note.vs_next_name"}, {"name": "BE", "kind": "place"}], "note")
            self.assertEqual(got, [(words.word("column.note.rise_most"), None), ("，高于第二名", None), ("比利时", src)])
            with self.assertRaisesRegex(FX.Refused, "is not in the request's ledger"):
                wbkit.segs([{"name": "NL", "kind": "place"}], "note")
            with self.assertRaisesRegex(FX.Refused, "not one of w, src, word, name"):
                wbkit.segs([{"name": "BE", "w": "x"}], "note")
        finally:
            FX.LEDGER = None

    def test_the_scmp_frame_reads_its_notes_from_the_notes_node_s_leaf_data(self):
        notes = [{"code": "NO", "a": "no19", "b": "no24", "ch": "no_ch", "share": "no24_share", "f": True},
                 {"code": "DZ", "a": "dz19", "b": "dz24", "ch": None, "share": "dz24_share", "f": False},
                 {"hub": True, "a": "tot19", "b": "tot24", "ch": "tot_ch"}]
        data = {"chart": "flowmap", "ext": [-10, 30, 40, 70]}
        FX.LEDGER = {"fact:x.n": "1"}
        try:
            f = run.scmp.SquareFrame(None, {"data": data, "leaves": {"notes": {"notes": notes}}})
            self.assertEqual((len(f.notes), f.notes), (3, notes))
            # the old key (hero.notes) is no longer read: a request that still wrote it draws no note
            self.assertEqual(run.scmp.SquareFrame(None, {"data": data, "notes": notes}).notes, [])
        finally:
            FX.LEDGER = None


class WidthParts(unittest.TestCase):
    """A fact in a display group prints its group's width parts (next_facts width_parts), on each side its own (GROUP_SIDES): the words
    (FX.said: a sentence, a note) its text as fact:<k>.wu and its bare number as fact:<k>.w where the unit stays the same, a {key}
    placeholder the .w entry and the group's own unit (a large-number unit included); a picture (FX.wide) the same with .pu and .p. A bare
    number of a group in a large-number unit, a fact in no group, and a fact with no group on that side print as before."""

    LED = {"fact:a": "1,290,450.0 吉瓦时", "fact:a.n": "1,290,450.0", "fact:a.w": "1,290,450", "fact:a.wu": "1,290,450 吉瓦时",
           "fact:a.p": "1,290,450", "fact:a.pu": "1,290,450 吉瓦时",
           "fact:b": "45,000.0 吉瓦时", "fact:b.n": "45,000.0", "fact:b.w": "45,000", "fact:b.wu": "45,000 吉瓦时",
           "fact:e": "1,290,450.0 吉瓦时", "fact:e.n": "1,290,450.0", "fact:e.w": "129.0", "fact:e.wu": "129.0 万吉瓦时",
           "fact:f": "450,000.0 吉瓦时", "fact:f.n": "450,000.0", "fact:f.w": "45.0", "fact:f.wu": "45.0 万吉瓦时",
           "fact:j": "1,290,450.3 吉瓦时", "fact:j.n": "1,290,450.3"}
    SPEC = {"fmts": {"g": {"scale": 1, "dec": 1, "suffix": " 吉瓦时"}, "time": {}}}
    F = {k: {"v": 1.0, "fmt": "g"} for k in "abefj"}

    def tearDown(self):
        FX.LEDGER = None

    def test_the_entries_a_leaf_prints(self):
        FX.LEDGER = dict(self.LED)
        srcs = ("fact:a", "fact:a.n", "fact:b", "fact:b.n", "fact:e", "fact:e.n", "fact:j", "fact:j.n", "fact:a.t.y", "period:t:2024")
        self.assertEqual([FX.said(s) for s in srcs],
                         ["fact:a.wu", "fact:a.w", "fact:b.wu", "fact:b.w", "fact:e.wu", "fact:e.n", "fact:j", "fact:j.n", "fact:a.t.y", "period:t:2024"])
        # a picture prints its own group's parts: b has a width in the words only, so the picture prints it at its format's
        self.assertEqual([FX.wide(s) for s in srcs],
                         ["fact:a.pu", "fact:a.p", "fact:b", "fact:b.n", "fact:e", "fact:e.n", "fact:j", "fact:j.n", "fact:a.t.y", "period:t:2024"])
        self.assertEqual(FX.entry("fact:a.n", "tspan", None), '<tspan data-src="fact:a.p">1,290,450</tspan>')
        self.assertEqual(FX.entry(FX.said("fact:b.n"), "tspan", None), '<tspan data-src="fact:b.w">45,000</tspan>')   # said's src prints as it is
        self.assertEqual(FX.text(FX.said("fact:e")), "129.0 万吉瓦时")
        self.assertEqual(FX.text("fact:e.n"), "1,290,450.0")   # a bare number under a unit written apart keeps its own unit
        self.assertEqual(FX.from_ledger("a", {"op": "spread", "fmt": "g"})["v"], 1290450.0)
        import wbkit
        self.assertEqual((wbkit.shown("fact:a.n"), wbkit.shown("fact:b.n"), wbkit.shown("fact:e.n")), ("fact:a.p", "fact:b.n", "fact:e.n"))
        FX.LEDGER = None
        self.assertEqual((FX.wide("fact:a.n"), FX.said("fact:a.n")), ("fact:a.n", "fact:a.n"))

    def test_a_placeholder_prints_the_group_s_width_and_unit(self):
        FX.LEDGER = dict(self.LED)
        self.assertEqual(FX.fill(self.SPEC, self.F, "{a}"), '<b class="n"><span data-src="fact:a.w">1,290,450</span> 吉瓦时</b>')
        self.assertEqual(FX.fill(self.SPEC, self.F, "{e}"), '<b class="n"><span data-src="fact:e.w">129.0</span> 万吉瓦时</b>')
        self.assertEqual(FX.fill(self.SPEC, self.F, "{j}"), '<b class="n"><span data-src="fact:j.n">1,290,450.3</span> 吉瓦时</b>')
        # {key.n} is the words' too: the words' bare part where it is in the same unit, never the picture's
        self.assertEqual(FX.fill(self.SPEC, self.F, "{b.n}"), '<b class="n" data-src="fact:b.w">45,000</b>')
        self.assertEqual(FX.fill(self.SPEC, self.F, "{e.n}"), '<b class="n" data-src="fact:e.n">1,290,450.0</b>')
        # a run of one unit writes it after its last number: ten-thousand gigawatt-hours is one unit, gigawatt-hours another
        self.assertEqual(FX.unit_runs(self.SPEC, self.F, "从 {e} 到 {f}"), [True, False])
        self.assertEqual(FX.unit_runs(self.SPEC, self.F, "从 {a} 到 {b}"), [True, False])
        self.assertEqual(FX.unit_runs(self.SPEC, self.F, "从 {a} 到 {e}"), [False, False])
        got = FX.fill(self.SPEC, self.F, "从 {e} 到 {f}")
        self.assertEqual(re.sub(r"<[^>]+>", "", got), "从 129.0 到 45.0 万吉瓦时")

    def test_no_space_between_a_unit_that_is_words_and_the_ideograph_after_it(self):
        """q2 "of a total 242,424 kilotonnes of oil equivalent", q3 "of a total 2,772,717 gigawatt-hours" (11-29): the word table's space after a number stands between two
        ideographs where the number ends in its unit's words, and goes; a number that ends in a digit, a percent sign or a Latin unit
        keeps it (a digit beside an ideograph, clreq 3.2.2), and so does a number whose unit a run leaves off."""
        plain = lambda h: re.sub(r"<[^>]+>", "", h)
        FX.LEDGER = dict(self.LED)
        self.assertEqual(FX.fill(self.SPEC, self.F, "合计 {a} 中，"), '合计 <b class="n"><span data-src="fact:a.w">1,290,450</span> 吉瓦时</b>中，')
        self.assertEqual(plain(FX.fill(self.SPEC, self.F, "合计 {e} 中，")), "合计 129.0 万吉瓦时中，")   # a large-number unit
        self.assertEqual(plain(FX.fill(self.SPEC, self.F, "从 {e} 到 {f} 中")), "从 129.0 到 45.0 万吉瓦时中")   # off: 129.0 keeps its space
        self.assertEqual(plain(FX.fill(self.SPEC, self.F, "{b.n} 个")), "45,000 个")   # a bare number
        self.assertEqual(plain(FX.fill(self.SPEC, self.F, "{a}，")), "1,290,450 吉瓦时，")
        FX.LEDGER = None   # without a ledger, the format's own suffix
        spec = {"fmts": {"kt": {"scale": 1, "dec": 0, "suffix": " 千吨油当量"}, "co": {"scale": 1, "dec": 1, "suffix": " 吨二氧化碳当量/人"},
                         "x": {"scale": 1, "dec": 1, "suffix": ""}, "mw": {"scale": 1, "dec": 0, "suffix": " MW"}, "time": {}}}
        F = {"t": {"v": 242424.0, "fmt": "kt"}, "c": {"v": 14.4, "fmt": "co"}, "k": {"v": 3.4, "fmt": "x"}, "s": {"v": 0.28, "fmt": "pct"},
             "m": {"v": 120.0, "fmt": "mw"}, "n": {"v": 24.0, "fmt": "n"}}
        self.assertEqual(plain(FX.fill(spec, F, "去向合计 {t} 中，")), "去向合计 242,424 千吨油当量中，")
        self.assertEqual(plain(FX.fill(spec, F, "人均 {c} 的水平")), "人均 14.4 吨二氧化碳当量/人的水平")
        self.assertEqual(plain(FX.fill(spec, F, "合计 {t} 、")), "合计 242,424 千吨油当量、")   # a CJK mark after it
        self.assertEqual(plain(FX.fill(spec, F, "是它的 {k} 倍")), "是它的 3.4 倍")         # a multiple ends in a digit
        self.assertEqual(plain(FX.fill(spec, F, "占 {s} 的")), "占 28% 的")                 # a percent sign keeps the space
        self.assertEqual(plain(FX.fill(spec, F, "装机 {m} 的")), "装机 120 MW 的")         # a Latin unit
        self.assertEqual(plain(FX.fill(spec, F, "{n} 个成员")), "24 个成员")
        self.assertEqual(plain(FX.fill(spec, F, "合计 {t} Total")), "合计 242,424 千吨油当量 Total")   # Latin after it

    def test_the_large_units_are_layer_one_s(self):
        """The offline pages' mirror of next_facts width_parts (scripts/test_story_findings.py) holds the units next_facts.rs declares."""
        import test_story_findings as SF
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "next_facts.rs"), encoding="utf-8") as fh:
            src = fh.read()
        units = re.search(r"pub const BIG_UNITS: \[\(&str, f64, f64, usize\); 2\] =\s*\[(.*?)\];", src, re.S)[1]
        got = [(w, float(a), float(b), int(p)) for w, a, b, p in re.findall(r'\("(.)",\s*([0-9e.]+),\s*([0-9e.]+),\s*([0-9]+)\)', units)]
        self.assertEqual(got, SF.BIG_UNITS)
        words = re.search(r"pub const MAGNITUDE_WORDS: \[char; 5\] = \[(.*?)\];", src)[1]
        self.assertEqual("".join(re.findall(r"'(.)'", words)), SF.MAGNITUDE_WORDS)
        si = re.search(r"pub const SI_PREFIXED: \[&str; 5\] = \[(.*?)\];", src)[1]
        self.assertEqual(tuple(re.findall(r'"([^"]+)"', si)), SF.SI_PREFIXED)
        self.assertEqual([SF.big_suffix(u, "万") for u in (" 吉瓦时", "", " 千瓦时", "%", " 个百分点", " 千吨油当量", " 百万立方米", " 万人")],
                         [" 万吉瓦时", " 万", " 万千瓦时", None, None, None, None, None])


if __name__ == "__main__":
    unittest.main()
