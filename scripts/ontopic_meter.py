"""ontopic meter (12-04): how far a published story page strays from its question and its thesis. Measured, never judged by a model.

For each publication folder (index.html + request.json, as run-*/T/out/*/publications/<page>/) it counts
  off_axis    sections whose finding type (title, and a sentence of the section's text that speaks of the simple average) the question's table shape does not allow: a "total over the years" section on a composition or
              flow page (parts of a whole, sources to uses), a "simple average" section on any page whose headline is not about the average;
              the page's first section is its thesis and is never off axis
  repeated    sections after the first that say the same subject x measure again (the same first named code and the same measure kind,
              e.g. the largest use said by the flow section and again by the kinds section), and any section whose title, so line or
              analysis sentence says the page's headline or lead again (says_the_lead, 12-05)
  untied_pic  illustrations that are not tied to the thesis: the page-bottom strip (a domain scene, tied to no finding), an opening scene whose lit
              subject the headline does not name, a band that does not draw its own section's piece
  closing     closing bands that only restate the highest and the lowest member (the end line names both extremes), that speak of the simple
              average, or that say again what a title, the lead or a section's line says (findings.closing_refused, 12-05)
  basis       the same subject printed on two bases (a part of the supply and the same part summed from the final uses: the same series dimensions but
              the balance item) where a section prints one of them with no basis word, the basis's catalogue name (the page's named table), beside it
              (checked for the energy balance's two bases; other pairs of bases, two units or two year windows, are not measured yet)
The finding types are read from the section id, its layer and the words of its title; the code names from the {name.<code>} slots.
Run: python3 -I scripts/ontopic_meter.py <publication folder>... (a folder holding publications/ is searched one level down)"""
import json
import os
import re
import sys

NAME = re.compile(r"\{name\.([A-Za-z0-9_]+)\}")
COMPOSITION_LAYERS = ("part_whole", "stacked100", "sankey")
TOTAL_TIME = re.compile(r"合计自|合计.*(?:降|升|减少|增加)了|合计降幅|合计涨幅|降幅是合计|涨幅是合计")
AVERAGE = re.compile(r"简单平均|平均")
SIMPLE_MEAN = re.compile(r"简单平均")
CHANGE = re.compile(r"升得最多|降得最多|涨得最多|涨了|升了|降了|涨到|降到|升到|涨幅|降幅|缩小|扩大")
LARGEST = re.compile(r"最多|居首|最大|最高|最低|最少|第一")
# the balance item's two bases and the catalogue code whose name is the basis word (the page's knobs.named holds the names)
BASES = (("supply", re.compile(r"^NRGSUP$"), "NRGSUP"), ("consumption", re.compile(r"^FC_[A-Z0-9_]+$"), "FC_E"))
EXTREMES = re.compile(r"最高.*最低|最低.*最高")


SIMILAR = 0.6   # findings.CLOSING_SIMILAR: a closing line whose longest run in common with a printed line is this share of its length or more says it again


def keys_of(text):
    """The fact keys a wording prints ({key}, {key.t}, {key.n}: one fact), the names aside (findings.printed_keys)."""
    return {m.split(".")[0] for m in re.findall(r"\{([A-Za-z0-9_.]+)\}", text or "") if not m.startswith("name.")}


def common_run(a, b):
    """The length of the longest run of characters `a` and `b` share."""
    best, prev = 0, [0] * (len(b) + 1)
    for ca in a:
        cur = [0] * (len(b) + 1)
        for j, cb in enumerate(b, 1):
            if ca == cb:
                cur[j] = prev[j - 1] + 1
                best = max(best, cur[j])
        prev = cur
    return best


def restates(end, spec, secs):
    """Whether the end line says again what the page prints (findings.closing_refused): every fact it prints is one that one section (its title,
    text, "so what" line and analysis) or the headline and lead print, or its longest run in common with a title, the lead or a line is SIMILAR of it."""
    head = [text_of(spec.get("title")), text_of(spec.get("dek"))]
    groups = [head] + [[text_of(s.get(k)) for k in ("title", "text", "so", "analysis")] for s in secs]
    keys = keys_of(end)
    if keys and any(keys <= keys_of(" ".join(g)) for g in groups): return True
    lines = [x for x in head + [text_of(s.get("title")) for s in secs] + [text_of(s.get("so")) for s in secs] if x]
    return any(common_run(end, x) >= SIMILAR * len(end) for x in lines)


RESTATE = 0.5   # a section line whose characters (names, facts and punctuation aside) stand in runs shared with the headline or the lead for this share or more
RUN = 2         # the shortest shared run that counts (one character in common is no restatement)
SLOT = re.compile(r"\{[^}]*\}")
MARKS = re.compile(r"[\s，。、；：！？,.;:!?（）()「」“”\"'·]")


def bare(text):
    """A wording's own words: its name and fact slots and its punctuation taken out."""
    return MARKS.sub("", SLOT.sub("", text or ""))


def shared(a, b):
    """The share of `a`'s characters that stand in a run of RUN characters or more found in `b` (greedy, left to right)."""
    if not a: return 0.0
    got, i = 0, 0
    while i < len(a):
        j = i
        while j < len(a) and a[i:j + 1] in b: j += 1
        if j - i >= RUN: got += j - i; i = j
        else: i += 1
    return got / len(a)


def printed_of(text):
    """What a wording prints of each fact: its value ({key}, {key.n}: "key") or its period ({key.t}...: "key.t"), the names aside."""
    out = set()
    for m in re.findall(r"\{([A-Za-z0-9_.]+)\}", text or ""):
        if m.startswith("name."): continue
        p = m.split(".")
        out.add(p[0] + ".t" if len(p) > 1 and p[1] == "t" else p[0])
    return out


def says_the_lead(line, spec, first=False, copy_only=False):
    """Whether a section's line (its title, its so line or one sentence of its analysis) says the page's headline or lead again (12-05, q5: the rank's
    headline "X is chasing Y, the gap narrows to N" under the h1 "...: X is chasing Y" and the lead "the gap from ... narrows to ..."): it is a copy of one of their sentences, or every fact
    value and period it prints is one the headline and the lead print (one at least) and its own words stand in runs shared with them for RESTATE of
    their length or more. A line of the page's first section that the lead holds whole is the lead quoting its first section (findings.compose_column
    builds the lead's answer from it, 12-04): not counted here. `copy_only` (an analysis sentence, which may print a number the headline prints beside the
    picture it stands over: rules-1130 rule 22): only a copy counts."""
    h1, dek = text_of(spec.get("title")), text_of(spec.get("dek"))
    line = (line or "").strip()
    if not line: return False
    if first and line.rstrip("。；").strip() in dek: return False
    heads = {x.strip() for t in (h1, dek) for x in re.split(r"[。；]", t) if x.strip()}
    if line.rstrip("。；").strip() in heads: return True
    if copy_only: return False
    keys = printed_of(line)
    if not keys or not keys <= printed_of(h1 + " " + dek): return False
    own = bare(line)
    return len(own) >= 2 * RUN and shared(own, bare(h1) + "\0" + bare(dek)) >= RESTATE


def text_of(x):
    """A wording (a string, or a list of segments) as one string."""
    return x if isinstance(x, str) else json.dumps(x, ensure_ascii=False) if x is not None else ""


def basis_of(fact):
    """(subject, {basis classes}) of a fact from the series it reads (series:<table>/<freq>.<balance item>.<fuel>.<unit>.<geo>:<year>:...): the subject is
    the set of fuel codes and the place, the basis the class of the balance item; None where the reads give no such key."""
    items, subj = set(), set()
    for r in fact.get("reads") or []:
        m = re.match(r"series:[^/]+/([^:]+):", r if isinstance(r, str) else "")
        seg = m.group(1).split(".") if m else []
        if len(seg) < 5: continue
        items.add(seg[1]); subj.add((seg[2], seg[-1]))
    cls = {n for it in items for n, rx, _ in BASES if rx.match(it)}
    return (frozenset(subj), cls) if subj and cls else None


def unmarked_bases(req, html):
    """[(fact key, basis class, section id)]: a fact printed beside another fact of the same subject on another basis (a pair) with no basis word beside it.
    A fact in a paragraph (<p>) needs the basis word, the catalogue name of its balance item (knobs.named), in that paragraph; a fact in a chart needs it in
    the chart's unit line (the first italic span of the chart's overlay, where the unit is written once) or in a text of the chart's own svg
    (12-05, 68's order: the sankey says its basis in its svg title, "energy consumption: from sources to uses", and its unit line is an svg italic text; both are the chart's words)."""
    named = (req.get("knobs") or {}).get("named") or {}
    by_subject = {}
    for f in req.get("facts") or []:
        b = basis_of(f)
        if b: by_subject.setdefault(b[0], {})[f["key"]] = b[1]
    pairs = {k: cs for subj in by_subject.values() if len({c for x in subj.values() for c in x}) > 1 for k, cs in subj.items()}
    word_of = lambda cls: named.get("name:zh_names:nrg_bal:" + next(c for n, _, c in BASES if n == cls))
    plain = lambda x: re.sub(r"<[^>]+>", "", x)
    out = []
    for m in re.finditer(r'<section class="sec" data-id="([^"]+)"[^>]*>(.*?)</section>', html, re.S):
        sid, body = m.group(1), m.group(2)
        paras = [x for x in re.findall(r"<p\b[^>]*>.*?</p>", body, re.S) if 'id="desc-' not in x[:40]]
        outside = re.sub(r"<p\b[^>]*>.*?</p>", "", re.sub(r"<h2\b.*?</h2>", "", body, flags=re.S), flags=re.S)
        unit = re.search(r'font-style:italic;">([^<]*)</span>', body)
        svg_words = "".join(plain(x) for x in re.findall(r"<text\b[^>]*>.*?</text>", body, re.S))   # the chart's own svg texts (a title, an italic unit line)
        for key, cs in sorted(pairs.items()):
            for cls in cs:
                w = word_of(cls)
                for x in paras:
                    if f"fact:{key}" in x and not (w and w in plain(x)): out.append((key, cls, sid))
                if f"fact:{key}" in outside and not (w and ((unit and w in unit.group(1)) or w in svg_words)): out.append((key, cls, sid))
    return out


def read(folder):
    """(spec, html) of one publication folder."""
    with open(os.path.join(folder, "request.json"), encoding="utf-8") as f:
        req = json.load(f)
    with open(os.path.join(folder, "index.html"), encoding="utf-8") as f:
        html = f.read()
    spec = (req.get("knobs") or {}).get("spec") or {}
    return {**spec, "_members": (req.get("knobs") or {}).get("members") or [], "_request": {"facts": req.get("facts") or [], "knobs": {"named": (req.get("knobs") or {}).get("named") or {}}}}, html


def kind_of(sec, shape):
    """The finding type of a section: "total_time", "average", "largest" or "other"."""
    title = text_of(sec.get("title"))
    if sec.get("layer") == "pair_bars" or (AVERAGE.search(title) and sec.get("id") == "level" and shape == "member_year"):
        return "average"
    if shape != "member_year" and (sec.get("id") in ("trend", "movers") or TOTAL_TIME.search(title)):
        return "total_time"
    if TOTAL_TIME.search(title): return "total_time"
    if CHANGE.search(title): return "change"
    if LARGEST.search(title): return "largest"
    return "other"


def shape_of(spec):
    layers = {s.get("layer") for s in spec.get("sections") or []}
    return "composition" if layers & set(COMPOSITION_LAYERS) else "member_year"


def count(spec, html):
    """The page's four counts and what each one found: {"off_axis": [...], ...}."""
    secs = [s for s in spec.get("sections") or [] if isinstance(s, dict) and s.get("title") is not None]
    shape = shape_of(spec)
    head = text_of(spec.get("title"))
    out = {"off_axis": [], "repeated": [], "untied_pic": [], "closing": [], "basis": []}
    kinds = [kind_of(s, shape) for s in secs]
    for i, (s, k) in enumerate(zip(secs, kinds)):
        words = " ".join(text_of(s.get(k)) for k in ("text", "so", "analysis"))   # (12-05) the section's own sentences: its text, its so line and its analysis (the paragraphs under the title)
        if i == 0:   # the first section's finding is the thesis; a sentence of its own that speaks of the simple average is still off it where the thesis is not about the average
            if SIMPLE_MEAN.search(words) and not AVERAGE.search(head): out["off_axis"].append(f"{s['id']}: its text speaks of the simple average, the thesis is not about the average")
            continue
        if k == "total_time" and shape == "composition" and kinds[0] != "total_time": out["off_axis"].append(f"{s['id']}: total over the years on a composition page")
        if k == "average" and not AVERAGE.search(head): out["off_axis"].append(f"{s['id']}: simple average, the thesis is not about the average")
        elif SIMPLE_MEAN.search(words) and not AVERAGE.search(head):   # (12-04) the section's own sentence, not only its title
            out["off_axis"].append(f"{s['id']}: its text speaks of the simple average, the thesis is not about the average")
    # one subject x measure once: the codes a "largest" title names (a page of one place does not count that place, it is the frame), as a set
    members = spec.get("_members") or []
    frame = set(members) if len(members) == 1 else set()
    seen = {}
    for s, k in zip(secs, kinds):
        if k != "largest": continue
        sig = frozenset(NAME.findall(text_of(s.get("title")))) - frame
        if not sig: continue
        if sig in seen: out["repeated"].append(f"{s['id']} says {'/'.join(sorted(sig))} x {k} again (first {seen[sig]})")
        else: seen[sig] = s["id"]
    # (12-05) a section says the page's headline or lead again: its title, its so line or a sentence of its analysis (says_the_lead)
    for i, s in enumerate(secs):
        lines = [("title", text_of(s.get("title"))), ("so line", text_of(s.get("so")))] + [("analysis", x + "。") for x in re.split(r"。", text_of(s.get("analysis"))) if x.strip()]
        what = next((w for w, x in lines if says_the_lead(x, spec, i == 0, w == "analysis")), None)
        if what: out["repeated"].append(f"{s['id']}: {what} restates the headline/lead")
    thesis_names = set(NAME.findall(head)) | (set(NAME.findall(text_of(secs[0].get("title")))) if secs else set())
    if 'class="illus-strip"' in html: out["untied_pic"].append("strip: a domain scene at the page bottom, tied to no finding")
    for m in re.finditer(r'<div class="opening"[^>]*data-drawn="([^"]*)"', html):
        drawn = m.group(1)
        pic = next((s.get("picture") for s in secs if isinstance(s.get("picture"), dict)), None) or {}
        lit = set((pic.get("subject") or {}).get("lit") or [])
        if drawn and lit and not lit <= thesis_names: out["untied_pic"].append(f"opening {drawn}: lit {sorted(lit)} not named by the thesis")
    for m in re.finditer(r'<div class="band" [^>]*data-band="([^"]*)"([^>]*)>', html):
        if "data-for" not in m.group(2) or "data-omitted" in m.group(2): out["untied_pic"].append(f"band {m.group(1)}: not its section's own piece")
    out["basis"] = [f"{k} ({c}) printed in {sid} with no basis word" for k, c, sid in unmarked_bases(spec.get("_request") or {}, html)]
    end = text_of(spec.get("end"))
    if end and EXTREMES.search(end): out["closing"].append("end line names the highest and the lowest")
    if end and SIMPLE_MEAN.search(end): out["closing"].append("end line speaks of the simple average")
    if end and restates(end, spec, secs): out["closing"].append("end line says a title, the lead or a section's line again")
    return out


def folders(arg):
    pub = os.path.join(arg, "publications")
    if os.path.isfile(os.path.join(arg, "index.html")): return [arg]
    if os.path.isdir(pub): return sorted(os.path.join(pub, d) for d in os.listdir(pub) if os.path.isfile(os.path.join(pub, d, "index.html")))
    found = []
    for root, _, files in os.walk(arg):
        if "index.html" in files and "request.json" in files and os.path.basename(os.path.dirname(root)) == "publications": found.append(root)
    return sorted(found)


def main(argv):
    total = {"off_axis": 0, "repeated": 0, "untied_pic": 0, "closing": 0, "basis": 0}
    for a in argv:
        for d in folders(a):
            if not os.path.isfile(os.path.join(d, "request.json")): continue
            c = count(*read(d))
            for k in total: total[k] += len(c[k])
            print(d, {k: len(v) for k, v in c.items()})
            for k, v in c.items():
                for x in v: print("   ", k, x)
    print("TOTAL", total)
    return 0 if not any(total.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
