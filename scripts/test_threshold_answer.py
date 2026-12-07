#!/usr/bin/env python3
"""A threshold question's column page (runtime/leaves_py/column.py: hero.data.threshold), drawn end to end by the leaf child
(run.py, the lines layer 1 sends) from a request built here the way layer 1 will build it (see the interface note: the
threshold, N and M are layer 1's facts, here made up in the ledger; the leaf invents none):
  1 many above: the members past the line are the accent (and bold), the rest the bars' grey; the line stands at the
    threshold, labelled with the ledger's entry; the head says how many, from the ledger's N;
  2 few above (one) and none above (the line lies off the bars' span: no line, the head says none);
  3 a missing member: the head leads with the members that have data (M), the member with no data is named, never dropped;
  4 a request with no threshold draws the same page it drew before (no head, no extra mark, the accent as the request's);
  5 the refusals: N that differs from the bars' own count, M that differs from the bars drawn, a missing member with no M or
    with no name, an op outside gt/ge/lt/le, a threshold on change bars, a threshold fact the ledger lacks;
  6 a World Bank shape (three-letter codes, a dollar unit) and a Eurostat-like shape (two-letter codes, a euro unit, a
    month-free year): both answer the same way; a value exactly on the line is past it only for ge/le.
Run: python3 -I -B scripts/test_threshold_answer.py      exit 0 when all hold."""
import copy, json, os, re, subprocess, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(REPO, "scripts")
LEAVES = os.path.join(REPO, "runtime", "leaves_py")
sys.path.insert(0, SCRIPTS)
import test_leaf_placed as TP  # noqa: E402  (its placed_lines: the geometry the core places the bars at)
sys.path.insert(0, LEAVES)
from words import word  # noqa: E402  (the page's own words: the test spells no Chinese)

FAILS = []


def check(ok, what):
    if not ok: FAILS.append(what)


def commas(v, dec=2):
    return f"{v:,.{dec}f}"


def request(values, table, unit_suffix, year, thr=None, missing=(), op="gt", n_text=None, m_text=None, thr_text=None, plain_text=None, marks=("A",), accent="A"):
    """A column page's leaf request for `values` {code: value} (the order given is the bars' order), as layer 1 sends it.
    thr: the threshold's number; with it the ledger holds fact:thr (request constant), fact:thr_n (N) and, with `missing`,
    fact:thr_m (M), each as layer 1 would print it; n_text, m_text and thr_text override them (the refusal cases)."""
    codes = list(values)
    labels = {c: f"Place {c}" for c in list(codes) + list(missing)}
    rows = [{"src": f"series:{table}/{c}:{year}:value", "table": table, "dims": {"country": c}, "time": year, "value": v} for c, v in values.items()]
    ledger = {f"period:{table}:{year}": year}
    for c, v in values.items():
        ledger[f"fact:val.{c}"] = commas(v) + unit_suffix
        ledger[f"fact:val.{c}.n"] = commas(v)
        ledger[f"fact:val.{c}.t.y"] = year
    for c, nm in labels.items(): ledger[f"name:zh_names:iso3:{c}"] = nm
    data = {"by": "country", "chart": "bars", "family": "val", "ranked": sorted(codes, key=lambda c: -values[c]), "year": year, "table": table}
    if marks: data["marks"] = list(marks)
    if accent: data["accent"] = accent
    facts = [["val", {"each": "country", "fmt": "usd", "table": table, "time": year}]]
    if thr is not None:
        above = [c for c, v in values.items() if {"gt": v > thr, "ge": v >= thr, "lt": v < thr, "le": v <= thr}[op]]
        shown = thr_text or commas(thr, 0)  # the form the question writes: no decimals added
        ledger["fact:thr"] = shown + unit_suffix
        ledger["fact:thr.n"] = shown
        ledger["fact:thr.v"] = f"{thr:g}" if plain_text is None else plain_text
        ledger["fact:thr_n"] = ledger["fact:thr_n.n"] = n_text if n_text is not None else str(len(above))
        facts += [["thr", {"op": "request_const", "fmt": "usd"}], ["thr_n", {"op": "count_past", "fmt": "n"}]]
        data["threshold"] = {"thr": "thr", "op": op, "n": "thr_n"}
        if missing:
            ledger["fact:thr_m"] = ledger["fact:thr_m.n"] = m_text if m_text is not None else str(len(values))
            facts.append(["thr_m", {"op": "count_have", "fmt": "n"}])
            data["threshold"].update(m="thr_m", missing=list(missing))
    spec = {"title": "Answer on the line", "kicker": "Kicker", "dek": "Dek words", "hero": {"data": data, "leaves": {}, "unit": "Unit words"},
            "fmts": {"time": {}, "usd": {"dec": 2, "scale": 1, "suffix": unit_suffix}, "n": {}},
            "tables": {table: {"id": table}}, "source": "Source words", "refs": [table],
            "facts": {k: v for k, v in facts}, "measure_name": [{"src": f"name:catalogue:{table}:title"}]}
    ledger[f"name:catalogue:{table}:title"] = "Measure"
    knobs = {"spec": spec, "labels": labels, "named": {f"name:catalogue:{table}:title": "Measure"}, "comparisons": {}, "external": ["bars"],
             "segs": {"unit": [{"w": "Unit words"}]}}
    return {"rows": rows + [{"src": k, "text": v} for k, v in ledger.items()], "knobs": knobs, "facts": [{"key": k, "op": q.get("op", "value")} for k, q in facts]}


def run_page(req, notes=False):
    """The two exchanges replay_page.py makes with the leaf child: the layers, then the page. -> (html, None) or (None, refusal)."""
    node = "column"
    line = lambda **kv: json.dumps({"node": node, "panel": {"w": 1140, "h": 0, "frame": None}, "rows": req["rows"], "knobs": req["knobs"], **kv}, ensure_ascii=False)
    layers = ["bars"] + (["leader_notes"] if notes else [])
    lines = [line(phase="size")] + [line(layer=n) for n in layers]
    try: lines = TP.placed_lines(lines)
    except Exception as e: return None, f"placing: {type(e).__name__}: {e}"
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "LANG": "en_US.UTF-8"}
    go = lambda text: subprocess.run([sys.executable, "-I", "-B", os.path.join(LEAVES, "run.py")], input=text, capture_output=True, text=True, timeout=120, env=env)
    p = go("\n".join(lines) + "\n")
    got = [json.loads(x) for x in p.stdout.splitlines() if x.strip()]
    if len(got) != len(lines): return None, f"child: {p.stderr.strip().splitlines()[-1:]}"
    for g in got:
        if g.get("refused") or g.get("error"): return None, str(g.get("refused") or g.get("error"))
    ask = json.dumps({"phase": "page", "layers": {n: g["svg"] for n, g in zip(layers, got[1:])}, "sizes": {}, "drawn_as": {}, "claim_words": {"max": ["x"], "off": ["y"], "verb": ["z"]}})
    p = go("\n".join(lines + [ask]) + "\n")
    last = [json.loads(x) for x in p.stdout.splitlines() if x.strip()][-1]
    if "html" not in last: return None, str(last.get("refused") or last)
    return last["html"], None


def rects(html):
    """[(code order, fill)] of the bars, top to bottom."""
    return [m for m in re.findall(r'<rect x="[\d.]+" y="[\d.]+" width="[\d.]+" height="18" fill="([^"]+)"', html)]


def head_of(html):
    m = re.search(r'<div class="thr-head"[^>]*>(.*?)</div>', html, re.S)
    return re.sub(r"<[^>]+>", "", m.group(1)) if m else None


def lines_of(html):
    return re.findall(r'<line x1="([\d.]+)" x2="[\d.]+" y1="[\d.]+" y2="[\d.]+" stroke="var\(--t-title\)" stroke-width="1.8" data-line="ref-0"', html)


def head(n, thr, op="gt", m=None):
    """The head a page prints: the word table's, filled with the ledger's entries as layer 1 prints them."""
    kw = dict(n=str(n), op=word("column.thr_op." + op), thr=thr)
    return word("column.thr_head.part", m=str(m), **kw) if m is not None else word("column.thr_head", **kw)


def note_point(html, code):
    """(x of the leader's dot, x where the code's value text starts, the width it prints at) for the top bar's note."""
    cx = float(re.search(r'<circle cx="([\d.]+)"', html[html.find('data-layer="leader_notes"'):]).group(1))
    m = re.search(rf'<text x="([\d.]+)" y="[\d.]+" dominant-baseline="middle"[^>]*><tspan class="n" data-src="fact:val\.{code}\.n">([^<]*)<', html) or \
        re.search(rf'<text x="([\d.]+)" y="[\d.]+"[^>]*><tspan[^>]*data-src="fact:val\.{code}\.n">([^<]*)<', html)
    return cx, float(m.group(1)), prod_tw(m.group(2))


def prod_tw(text):
    import prod
    return prod.tw(text, 13)


def with_note(req, code):
    """The request with one leader note on the place `code`, as layer 1's notes for the bars are given."""
    req = copy.deepcopy(req)
    req["knobs"]["spec"]["hero"]["leaves"] = {"leader_notes": {"notes": [{"name": code, "text": [{"word": "column.note.whole_above"}], "value_text": f"fact:val.{code}"}]}}
    return req


def expect_refusal(req, words, what):
    html, why = run_page(req)
    if html is not None: FAILS.append(f"{what}: not refused"); return
    if words not in (why or ""): FAILS.append(f"{what}: refused for another reason: {why}")


WB = {"AAA": 98813.98, "BBB": 32234.64, "CCC": 13124.56, "DDD": 8056.56, "EEE": 5065.99, "FFF": 5059.63, "GGG": 4170.72, "HHH": 2872.43, "III": 1340.96}
EU = {"LU": 130000.0, "IE": 105000.0, "DK": 72000.0, "NL": 58000.0, "DE": 50000.0, "FR": 40000.0, "BG": 15000.0}


def main():
    # 1 many above (World Bank shape): 3 of 9 past 10,000 (a share of the bars like the ASEAN question)
    wb = request(WB, "NY.GDP.PCAP.CD@2", " USD/head", "2025", thr=10000.0, marks=(), accent="")
    html, why = run_page(wb)
    check(html is not None, f"1 wb page refused: {why}")
    if html:
        fills = rects(html)
        check(fills == ["var(--accent)"] * 3 + ["var(--bar)"] * 6, f"1 wb fills {fills}")
        check(head_of(html) == head(3, "10,000 USD/head"), f"1 wb head {head_of(html)!r}")
        xs = lines_of(html)
        check(len(xs) >= 1, "1 wb: no threshold line")
        check('data-src="fact:thr.n">10,000</tspan>' in html and word("column.thr_line") in html, "1 wb: the line is not labelled with its entry")
        check("data-src=\"fact:thr_n.n\"" in html, "1 wb: N not printed from the ledger")
        check(html.count('font-weight="700"') >= 6, "1 wb: the members past the line are not bold")
    # 2 few above (Eurostat-like shape, two-letter codes, euro): one past 120,000, none past 200,000 (line off the span)
    one = request(EU, "nama_10_pc", " EUR/head", "2024", thr=120000.0, marks=(), accent="")
    html, why = run_page(one)
    check(html is not None, f"2 one-above page refused: {why}")
    if html:
        check(rects(html) == ["var(--accent)"] + ["var(--bar)"] * 6, f"2 one-above fills {rects(html)}")
        check(head_of(html) == head(1, "120,000 EUR/head"), f"2 one-above head {head_of(html)!r}")
    none = request(EU, "nama_10_pc", " EUR/head", "2024", thr=200000.0, marks=(), accent="")
    html, why = run_page(none)
    check(html is not None, f"2 none-above page refused: {why}")
    if html:
        check(rects(html) == ["var(--bar)"] * 7, f"2 none-above fills {rects(html)}")
        check(head_of(html) == head(0, "200,000 EUR/head"), f"2 none-above head {head_of(html)!r}")
        check(not lines_of(html), "2 none-above: a line was drawn off the bars' span")
    # 3 a missing member: named, and the head leads with the members that have data
    part = request(WB, "NY.GDP.PCAP.CD@2", " USD/head", "2025", thr=10000.0, missing=("ZZZ",), marks=(), accent="")
    html, why = run_page(part)
    check(html is not None, f"3 partial page refused: {why}")
    if html:
        check(head_of(html) == head(3, "10,000 USD/head", m=9), f"3 partial head {head_of(html)!r}")
        check(re.search(r'class="thr-missing"[^>]*>' + re.escape(word("column.thr_missing", names="")) + r'<span data-src="name:zh_names:iso3:ZZZ">Place ZZZ</span></div>', html) is not None, "3 the member with no data is not named")
        check('data-src="fact:thr_m.n"' in html, "3 M not printed from the ledger")
    # 4 no threshold: no head, no threshold line, the request's own accent and marks
    plain = request(WB, "NY.GDP.PCAP.CD@2", " USD/head", "2025", marks=("AAA",), accent="AAA")
    html, why = run_page(plain)
    check(html is not None, f"4 plain page refused: {why}")
    if html:
        check("thr-head" not in html and "thr-missing" not in html and word("column.thr_line") not in html, "4 a page with no threshold carries a threshold mark")
        check(rects(html) == ["var(--accent)"] + ["var(--bar)"] * 8, f"4 plain fills {rects(html)}")
    # 5 refusals
    expect_refusal(request(WB, "NY.GDP.PCAP.CD@2", " USD/head", "2025", thr=10000.0, n_text="4"), "counts 4 past the threshold", "5 N differs")
    expect_refusal(request(WB, "NY.GDP.PCAP.CD@2", " USD/head", "2025", thr=10000.0, missing=("ZZZ",), m_text="8"), "with data", "5 M differs")
    r = request(WB, "NY.GDP.PCAP.CD@2", " USD/head", "2025", thr=10000.0, missing=("ZZZ",))
    del r["knobs"]["spec"]["hero"]["data"]["threshold"]["m"]
    expect_refusal(r, "gives no m", "5 missing with no M")
    r = request(WB, "NY.GDP.PCAP.CD@2", " USD/head", "2025", thr=10000.0, missing=("ZZZ",))
    r["rows"] = [x for x in r["rows"] if x.get("src") != "name:zh_names:iso3:ZZZ"]; r["knobs"]["labels"].pop("ZZZ")
    expect_refusal(r, "no name in the request's labels", "5 missing with no name")
    r = request(WB, "NY.GDP.PCAP.CD@2", " USD/head", "2025", thr=10000.0)
    r["knobs"]["spec"]["hero"]["data"]["threshold"]["op"] = "near"
    expect_refusal(r, "threshold op", "5 op")
    r = request(WB, "NY.GDP.PCAP.CD@2", " USD/head", "2025", thr=10000.0)
    r["rows"] = [x for x in r["rows"] if x.get("src") != "fact:thr.n"]
    expect_refusal(r, "fact:thr.n", "5 no threshold fact")
    r = request(WB, "NY.GDP.PCAP.CD@2", " USD/head", "2025", thr=10000.0)
    r["knobs"]["spec"]["hero"]["data"]["threshold"]["n"] = "nothing"
    expect_refusal(r, "fact:nothing.n", "5 no N fact")
    # 6 a value exactly on the line: past it for ge and le only
    edge = dict(WB, CCC=10000.0)
    for op, want in (("gt", 2), ("ge", 3), ("lt", 6), ("le", 7)):
        html, why = run_page(request(edge, "NY.GDP.PCAP.CD@2", " USD/head", "2025", thr=10000.0, op=op, marks=(), accent=""))
        check(html is not None and rects(html).count("var(--accent)") == want, f"6 edge op {op}: {why or rects(html)}")
        if html: check(head_of(html) == head(want, "10,000 USD/head", op), f"6 edge op {op} head {head_of(html)!r}")
    # 7 the leader of the longest bar's note points at its printed number (under its middle), not at the empty space out to the picture's edge
    #   (a threshold page and a page with none, two unit shapes)
    for what, req, code in (("wb", wb, "AAA"), ("eu", one, "LU"), ("plain", plain, "AAA")):
        html, why = run_page(with_note(req, code), notes=True)
        check(html is not None, f"7 {what} page with a note refused: {why}")
        if html:
            cx, x, w = note_point(html, code)
            check(x <= cx <= x + w, f"7 {what}: the leader's dot at {cx} is not on the number ({x}..{x + w})")
    # 8 the threshold prints as the request writes it (a word and no added decimals), the line stands where the plain number says
    wd = request(WB, "NY.GDP.PCAP.CD@2", " USD/head", "2025", thr=10000.0, thr_text="10k", marks=(), accent="")
    html, why = run_page(wd)
    check(html is not None and head_of(html) == head(3, "10k USD/head") and 'data-src="fact:thr.n">10k<' in html and "10,000" not in html.split('data-layer="bars"')[0], f"8 display form: {why or head_of(html)}")
    for plain_text, words in (("10k", "no number"), ("", "no number"), ("1,0", "not digits")):
        r = request(WB, "NY.GDP.PCAP.CD@2", " USD/head", "2025", thr=10000.0, plain_text=plain_text)
        expect_refusal(r, words, f"8 plain number {plain_text!r}")
    print("threshold answer: " + ("all hold" if not FAILS else f"{len(FAILS)} FAIL: {FAILS}"))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
