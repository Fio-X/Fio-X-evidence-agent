"""The name row's geometry: the opening picture drawn as one tile per code (the row a scene that has no picture falls back to, the places its headline
names, at most MAX_TILES: runtime/illus_hero/run_hero.py build_lead_scene). One module, two readers: the picture child draws each tile's landmark or dot
(runtime/illus_hero/lead_scene.py tpl_identity_row, which loads this file), and the page (story.py opening_names, a sibling import) prints each tile's
name where this geometry puts it, since the picture holds no text. A pure function of the subject's codes: it reads no file, no fact, no value."""

CW = 1440      # the picture's own width (its units)
MAX_TILES = 2      # the places the headline names: the red one and the two-subject page's second (12-04: eight members in code order said nothing)
ROW_COLS, ROW_M, ROW_GAP, ROW_H, ROW_PAD, ROW_LM, ROW_LM_W, ROW_DOT = 4, 60, 24, 92, 28, 64, 64, 9      # at most ROW_COLS tiles a line; a landmark ROW_LM high in a ROW_LM_W box
TEXT_GAP = 18      # between a tile's mark box and its name


def row_codes(sub):
    """The codes the name row draws, in the page's order: the lit ones, then the others (a fallen-back subject's others are its contrast alone:
    fell_back); the picture child draws no row of more than MAX_TILES (lead_scene.pick)."""
    return list(dict.fromkeys(list(sub["lit"]) + list(sub["others"])))


def role_of(sub, code):
    """A code's role, so its one colour: target (the page-red object), contrast (the headline's second named object), other."""
    return "target" if code in sub["lit"] else "contrast" if code in (sub.get("contrast") or []) else "other"


def fell_back(subject):
    """The subject the opening is drawn from when its template has no picture for it (run_hero build_lead_scene, 12-03): the name row (identity_row) of the
    places the headline names (the red one and the two-subject page's second, its contrast: 12-04, no other member), no direction, no columns, the countries'
    landmarks."""
    out = dict(subject, template="identity_row", direction=None, identity="landmarks", others=list(subject.get("contrast") or []))
    out.pop("columns", None)
    return out


def row_layout(sub, kind_of=None):
    """{"W", "H", "tiles": [{"code", "role": target|contrast|other, "landmark": kind | None (kind_of(code): the picture child's landmark of the code; None
    without kind_of), "mark": [x0, y0, x1, y1] (the landmark, or the small dot of a code with none, centred in the landmark's box), "text": [x, y] (where the
    page's name of the code starts, its line's middle), "box": [x0, y0, x1, y1] (the tile: the name ends inside it)}]}.
    Tiles stand ROW_COLS a line at most, the lines balanced and each centred; nothing is scaled or counted from a value. "text" and "box" do not depend on
    kind_of, so the page (which knows no landmark) and the picture child place every name alike."""
    codes = row_codes(sub); n = len(codes)
    lines = max(1, -(-n // ROW_COLS)); per = -(-n // lines) if n else 0
    tw = (CW - 2 * ROW_M - (ROW_COLS - 1) * ROW_GAP) / ROW_COLS
    H = 2 * ROW_PAD + lines * ROW_H; tiles = []
    for li in range(lines):
        row = codes[li * per:(li + 1) * per]
        x = (CW - (len(row) * tw + (len(row) - 1) * ROW_GAP)) / 2; yc = ROW_PAD + li * ROW_H + ROW_H / 2
        for code in row:
            kind = kind_of(code) if kind_of else None
            cx = x + ROW_LM_W / 2
            mark = ([round(x, 1), round(yc - ROW_LM / 2, 1), round(x + ROW_LM_W, 1), round(yc + ROW_LM / 2, 1)] if kind
                    else [round(cx - ROW_DOT, 1), round(yc - ROW_DOT, 1), round(cx + ROW_DOT, 1), round(yc + ROW_DOT, 1)])
            tiles.append({"code": code, "role": role_of(sub, code), "landmark": kind, "mark": mark, "text": [round(x + ROW_LM_W + TEXT_GAP, 1), round(yc, 1)],
                          "box": [round(x, 1), round(yc - ROW_H / 2, 1), round(x + tw, 1), round(yc + ROW_H / 2, 1)]})
            x += tw + ROW_GAP
    return {"W": CW, "H": H, "tiles": tiles}
