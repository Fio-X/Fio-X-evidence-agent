#!/usr/bin/env python3
"""Every registered quote in runtime/pi/assets/doc-quotes.json is a whole sentence cut from its archive by
scripts/doc_quote_cut.py: a paraphrased, retyped or shortened quote fails here.

Run: python3 -I -B scripts/test_doc_quote_cut.py   (offline; reads the registry and the archived pages only)
"""
import importlib.util
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("doc_quote_cut", ROOT / "scripts/doc_quote_cut.py")
cut = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cut)

checks = []

registry = json.loads(cut.REGISTRY.read_text(encoding="utf-8"))
HAVE = all((cut.SOURCES / a["file"]).is_file() for a in registry["archives"])
if not HAVE:
    print("skipped (archived pages): the pages are not in the doc sources folder (set PJ004_DOC_SOURCES); the checks that need them are not run")
if HAVE:
    archived = 0
    for e in registry["entries"]:
        if not e.get("archive"):
            # Nothing to cut from: such an entry is refused by the check (next_docquote.rs), and stays only as a record.
            assert e["class"] == "secondary" or e["archive"] is None, e["id"]
            continue
        archived += 1
        html = cut.read_archive(registry, e["archive"])
        found = cut.cut(html, e["value_phrase"])
        assert e["quote"] in found, f"{e['id']}: the quote is not a sentence the tool cuts from {e['archive']}"
        text = cut.html_text(html)
        assert all(s in text for s in found), f"{e['id']}: a cut sentence is not a piece of the page's text"
        assert e["value_phrase"] in e["quote"], e["id"]
    checks.append(f"{archived} registered quotes are whole sentences cut from their archives")

    # A quote retyped, shortened or paraphrased is not a cut.
    e = next(x for x in registry["entries"] if x["id"] == "pq13")
    found = cut.cut(cut.read_archive(registry, e["archive"]), e["value_phrase"])
    for bad in (e["quote"].replace("×", "x"), e["quote"][:-1], e["quote"].split("; ")[-1],
                "Claude improved the best attacks on AES by 200-800×."):
        assert bad not in found, bad
    assert cut.cut(cut.read_archive(registry, e["archive"]), "200-800x") == [], "a letter x is not the page's sign"
    checks.append("a retyped, shortened or paraphrased quote is not a cut")

    # A superscript reads as a power: the Willow page's 10<sup>25</sup> is 10^25, and "1025" is no number it prints.
    e = next(x for x in registry["entries"] if x["id"] == "pq02")
    willow = cut.read_archive(registry, e["archive"])
    assert "10^25 or 10 septillion years" in e["quote"], e["quote"]
    assert cut.cut(willow, "1025") == [] and "1025" not in cut.html_text(willow)
    checks.append("a superscript opens with ^ and a subscript with _; 1025 is not on the Willow page")
assert cut.html_text("<p>10<sup>25</sup> and H<sub>2</sub>O</p>") == "10^25 and H_2O"

# An attribute value holding ">" never reads as text.
assert cut.html_text("<p><a title=\"a > b means more\" data-x='5 > 4' href=x>60 hours</a> of work.</p><img alt=\"x>y\">") \
    == "60 hours of work."
assert cut.tag_end("<p it's>x", 0) == len("<p it's>") and cut.tag_end('<a title="open>x', 0) == len('<a title="open>x')
checks.append("an attribute value holding > is not text")

# The text and the sentence rules on a small page.
page = ("<html><head><script>var a = 'In just 70 hours.';</script><style>p{}</style></head><body><!-- 80 hours. -->"
        "<h1>Title:A 98-qubit computer</h1><p>We used e.g. 60&nbsp;hours. It took <em>just</em> 60 hours\n of work&mdash;so "
        "fast. Then a U.S. lab agreed.</p><p>The end 60 hours</p></body></html>")
assert cut.html_text(page) == ("Title:A 98-qubit computer We used e.g. 60 hours. It took just 60 hours of work—so fast. "
                               "Then a U.S. lab agreed. The end 60 hours"), cut.html_text(page)
assert cut.cut(page, "60 hours") == ["We used e.g. 60 hours.", "It took just 60 hours of work—so fast.",
                                     "The end 60 hours"], cut.cut(page, "60 hours")
assert cut.cut(page, "70 hours") == [] and cut.cut(page, "80 hours") == [], "script and comment text is not the page's"
assert cut.cut(page, "98-qubit") == ["Title:A 98-qubit computer"], "a sentence never crosses a line-breaking tag"
assert cut.cut(page, "") == []
checks.append("script, style and comments dropped; entities decoded; sentences end at their stop or their block")

print(f"doc quote cut: PASS ({len(checks)} checks)")
for c in checks:
    print(f"  - {c}")
