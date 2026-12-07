#!/usr/bin/env python3
"""Cuts whole sentences out of an archived page, so a registered quote is never typed by hand.

Run (offline, reads only the files named):
  python3 -I -B scripts/doc_quote_cut.py <archive.html> <value phrase>
      prints every whole sentence of the page's text that holds the phrase, numbered from 1
  python3 -I -B scripts/doc_quote_cut.py --write <entry id> <n> [--registry <doc-quotes.json>]
      cuts the entry's own archive by the entry's own value phrase and writes sentence n, verbatim, as the entry's quote

The text is the page as src/next_docquote.rs reads it (html_text): script, style and comments dropped, a tag that breaks a
line read as a space and an inline tag as nothing (a superscript opens with ^ and a subscript with _, so 10<sup>25</sup>
reads 10^25), entities decoded, white space squeezed. A sentence never crosses a
line-breaking tag, and ends at . ! or ? followed by white space and a capital, a digit or an opening quote (a few
abbreviations excepted), or at the end of its block. Every sentence printed is a piece of that text, so the check finds it.
"""
import hashlib
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "runtime/pi/assets/doc-quotes.json"
# The archived third-party pages are not in the public repository: the folder PJ004_DOC_SOURCES names, else the source tree's own
# folder where a local checkout has it.
SOURCES = Path(os.environ.get("PJ004_DOC_SOURCES") or ROOT / "runtime/pi/assets/doc-sources")

# The same lists as next_docquote.rs.
INLINE = {"a", "abbr", "b", "code", "em", "i", "mark", "small", "span", "strong", "sub", "sup", "time"}
NAMED = {"amp": "&", "lt": "<", "gt": ">", "quot": '"', "apos": "'", "nbsp": " ", "ndash": "–",
         "mdash": "—", "lsquo": "‘", "rsquo": "’", "ldquo": "“", "rdquo": "”",
         "hellip": "…", "times": "×"}
ABBREVIATIONS = {"e.g", "i.e", "al", "vs", "fig", "no", "mr", "mrs", "ms", "dr", "st", "u.s", "u.k", "approx", "etc"}
# Rust's char::is_whitespace (the Unicode White_Space property), which squeeze splits on.
WHITE = "\t\n\u000b\u000c\r \u0085             " \
        "    　"
WHITE_RUN = re.compile(f"[{WHITE}]+")


def squeeze(text):
    return WHITE_RUN.sub(" ", text).strip(" ")


def decode(text):
    def one(m):
        body = m.group(1)
        try:
            if body[:2] in ("#x", "#X"):
                return chr(int(body[2:], 16))
            if body[:1] == "#":
                return chr(int(body[1:]))
        except (ValueError, OverflowError):
            pass
        return NAMED.get(body, m.group(0))
    return re.sub(r"&([^;&]{0,9});", one, text)


def tag_end(html, i):
    """Where the tag starting at i ends, just past its >: a > inside a quoted attribute value (a quote right after =)
    does not end it (the same rule as tag_end in next_docquote.rs)."""
    quote, after_eq = None, False
    for k in range(i + 1, len(html)):
        c = html[k]
        if quote is not None:
            if c == quote:
                quote = None
                after_eq = False
            continue
        if c == ">":
            return k + 1
        if after_eq and c in "\"'":
            quote = c
            continue
        if c not in WHITE:
            after_eq = c == "="
    return len(html)


def blocks(html):
    """The page's text as next_docquote.rs reads it, split at every tag that breaks a line: a list of raw pieces."""
    lower, out, cur, i, n = html.lower(), [], [], 0, len(html)
    while i < n:
        rest = html[i:i + 4]
        if rest.startswith("<!--"):
            e = html.find("-->", i)
            i = n if e < 0 else e + 3
            continue
        if html[i] != "<":
            e = html.find("<", i)
            e = n if e < 0 else e
            cur.append(html[i:e])
            i = e
            continue
        end = tag_end(html, i)
        name = re.match(r"[A-Za-z0-9]*", html[i + 1:end].lstrip("/")).group(0).lower()
        closing = html.startswith("</", i)
        i = end
        if name in ("script", "style") and not closing:
            c = lower.find("</" + name, i)
            i = n if c < 0 else c + len(name) + 2
            g = html.find(">", i)
            i = n if g < 0 else g + 1
            name = ""
        if name == "sup" and not closing:
            cur.append("^")
        elif name == "sub" and not closing:
            cur.append("_")
        elif name not in INLINE:
            out.append("".join(cur))
            cur = []
    out.append("".join(cur))
    return out


def html_text(html):
    return squeeze(decode(" ".join(blocks(html))))


END = re.compile(r"[.!?][\"'”’)\]]*(?= [A-Z0-9\"'“‘(\[])")


def sentences(html):
    """Every whole sentence of the page's text, in page order."""
    out = []
    for block in blocks(html):
        text = squeeze(decode(block))
        start = 0
        for m in END.finditer(text):
            word = text[start:m.start()].rsplit(" ", 1)[-1].lower()
            if word in ABBREVIATIONS or re.fullmatch(r"[a-z]", word):
                continue
            out.append(text[start:m.end()])
            start = m.end() + 1
        if text[start:]:
            out.append(text[start:])
    return out


def cut(html, phrase):
    phrase = squeeze(phrase)
    return [s for s in sentences(html) if phrase and phrase in s]


def read_archive(registry, archive_id):
    a = next(a for a in registry["archives"] if a["id"] == archive_id)
    raw = (SOURCES / a["file"]).read_bytes()
    if len(raw) != a["bytes"] or hashlib.sha256(raw).hexdigest() != a["sha256"]:
        raise SystemExit(f"archive {archive_id}: the bytes do not hash to the recorded sha256")
    return raw.decode("utf-8")


def write(path, entry_id, n):
    src = path.read_text(encoding="utf-8")
    registry = json.loads(src)
    e = next((e for e in registry["entries"] if e["id"] == entry_id), None)
    if e is None or not e.get("archive"):
        raise SystemExit(f"entry {entry_id}: no such entry, or it has no archive to cut from")
    found = cut(read_archive(registry, e["archive"]), e["value_phrase"])
    if not 1 <= n <= len(found):
        raise SystemExit(f"entry {entry_id}: {len(found)} sentences hold {e['value_phrase']!r}; there is no {n}")
    at = src.index(f'"id": "{entry_id}"')
    q = src.index('"quote": ', at)
    q_end = src.index("\n", q)
    line = '"quote": ' + json.dumps(found[n - 1], ensure_ascii=False) + ("," if src[q_end - 1] == "," else "")
    out = src[:q] + line + src[q_end:]
    check = next(x for x in json.loads(out)["entries"] if x["id"] == entry_id)
    assert check["quote"] == found[n - 1]
    path.write_text(out, encoding="utf-8")
    print(f"{entry_id}: {found[n - 1]}")


def main(argv):
    if argv[:1] == ["--write"]:
        if len(argv) not in (3, 5) or (len(argv) == 5 and argv[3] != "--registry"):
            raise SystemExit("usage: doc_quote_cut.py --write <entry id> <n> [--registry <doc-quotes.json>]")
        write(Path(argv[4]) if len(argv) == 5 else REGISTRY, argv[1], int(argv[2]))
        return
    if len(argv) != 2:
        raise SystemExit("usage: doc_quote_cut.py <archive.html> <value phrase>")
    found = cut(Path(argv[0]).read_bytes().decode("utf-8"), argv[1])
    if not found:
        raise SystemExit(f"no sentence holds {argv[1]!r}")
    for k, s in enumerate(found, 1):
        print(f"{k}\t{s}")


if __name__ == "__main__":
    main(sys.argv[1:])
