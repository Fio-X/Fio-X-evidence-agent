"""The bars' external node (P4a, signed since P4a-2): one bar per item down a rows frame, by the column page's own arithmetic
(column.py cl_change_bars, operation for operation: a zero line z between the room the value texts need on each side a bar
runs to, each bar's length its value's size over the span from the lowest (or 0) to the highest (or 0), right of z for a
value of 0 or more, left of it below 0; its row at top + i * row, the bar inset from the row's top and bottom; the name 8 px
before the bars' column, right-aligned; the value 6 px past the bar's end on its side). On values of 0 or more this is the
level bars' arithmetic bit for bit (cl_bars as it was), so the leaf that prints the numbers it sends back prints what it
printed before.

In, one line: the core's request (src/next_tree.rs issue): {"node", "frame": {"w", "h"}, "plot", "rows": {"x0", "lw", "vw",
"bw" (the whole width after x0), "top", "row", "inset"}, "encode", "marks": [{"id", "shape", "item", "value"}], "texts":
[{"id", "w", "h", "size", ...}]}.
Out, one line: {"marks": {id: {"shape": "rect", "x", "y", "w", "h"}}, "texts": {id: {"x", "y", "anchor"}}}, or
{"refused": "no_room"} when every value is 0 (no span to scale by). It reads nothing else and writes nothing else; the core
checks every number it sends (B0-B7, K2, K11).

A reference line the core issues (a mark with "ref" and its value, no item; the registry's refs: a page fact such as the
drawn places' mean) is no bar: it does not widen the span. It stands at its value on the bars' own scale (z plus the
value's size over the span, either side of z by its sign), rising from the rows' foot (y1) to their top (y2); its label
(<id>/ref_label, its w and size issued) on the line under the rows (REF_BASE label sizes under the foot), centred on the
line, or from the picture's left edge (2 px in) or to its right edge when centred it would leave the picture, as
column.py's labels stood. Coordinates only: the core recomputes the line and checks the label (B2, B5, B6)."""
import json

NAME_GAP, VALUE_GAP = 8, 6  # the name's right edge before the bars' column, the value's start past its bar's end
REF_BASE, REF_EDGE = 1.3, 2  # a reference label's baseline under the rows' foot (label sizes); its room from the picture's edge


def _span(t, w):
    """A placed label's left and right edges by its anchor (as the core boxes a text, src/next_tree.rs tbox)."""
    x0 = t["x"] - w / 2 if t["anchor"] == "middle" else t["x"] - w if t["anchor"] == "end" else t["x"]
    return x0, x0 + w


def reply(req):
    r = req["rows"]
    x0, lw, vw, whole, top, row, inset = r["x0"], r["lw"], r["vw"], r["bw"], r["top"], r["row"], r["inset"]
    marks = [m for m in req["marks"] if "ref" not in m]
    refs = [m for m in req["marks"] if "ref" in m]
    if not marks:
        return {"refused": "no_room"}
    lo, hi = min(0.0, min(m["value"] for m in marks)), max(0.0, max(m["value"] for m in marks))
    if not hi - lo > 0:
        return {"refused": "no_room"}
    neg, pos = (vw if lo < 0 else 0), (vw if hi > 0 else 0)
    left, names = x0 + lw + neg, x0 + lw  # as cl_change_bars: left, lw = f.x0 + f.lw + neg, f.x0 + f.lw
    bw = whole - lw - neg - pos
    z = left + -lo / (hi - lo) * bw
    out, texts = {}, {}
    for m in marks:
        i, v = m["item"], m["value"]
        y, w = top + i * row, abs(v) / (hi - lo) * bw
        mid, x = y + row / 2, z if v >= 0 else z - w
        tx, anchor = (z + w + VALUE_GAP, "start") if v >= 0 else (z - w - VALUE_GAP, "end")
        out[m["id"]] = {"shape": "rect", "x": x, "y": y + inset, "w": w, "h": row - 2 * inset}
        texts[f"{m['id']}/label"] = {"x": names - NAME_GAP, "y": mid, "anchor": "end"}
        texts[f"{m['id']}/value_text"] = {"x": tx, "y": mid, "anchor": anchor}
    foot, sized = top + row * len(marks), {t["id"]: t for t in req["texts"]}
    labels = []  # (line x, label id, w) of each reference label placed, for the pairs below
    for m in refs:
        x = z + m["value"] / (hi - lo) * bw
        out[m["id"]] = {"shape": "line", "x1": x, "y1": foot, "x2": x, "y2": top}
        t = sized.get(f"{m['id']}/ref_label")
        if t is None: continue
        w, size = t["w"], t["size"]
        if x0 + w / 2 + REF_EDGE <= x <= x0 + whole - w / 2 - REF_EDGE: lx, anchor = x, "middle"
        elif x < x0 + whole / 2: lx, anchor = x0 + REF_EDGE, "start"
        else: lx, anchor = x0 + whole - REF_EDGE, "end"
        texts[t["id"]] = {"x": lx, "y": foot + size * REF_BASE, "anchor": anchor}
        labels.append((x, t["id"], w))
    # two labels that would stand over each other (two lines near on the scale, as a mean beside a threshold): each turns
    # away from the other at its own line, the lower line's ending at it and the higher's starting from it, when both then
    # stay inside the picture's edges; otherwise they stand as placed above (the core's B6 refuses an overlap)
    labels.sort()
    for (xa, ia, wa), (xb, ib, wb) in zip(labels, labels[1:]):
        if _span(texts[ia], wa)[1] > _span(texts[ib], wb)[0] and xa - wa >= x0 + REF_EDGE and xb + wb <= x0 + whole - REF_EDGE:
            texts[ia] = {**texts[ia], "x": xa, "anchor": "end"}
            texts[ib] = {**texts[ib], "x": xb, "anchor": "start"}
    issued = {t["id"] for t in req["texts"]}
    return {"marks": out, "texts": {k: v for k, v in texts.items() if k in issued}}


def main():
    line = input()  # the one request line on stdin (no module of the host is imported)
    print(json.dumps(reply(json.loads(line))), flush=True)


if __name__ == "__main__":
    main()
