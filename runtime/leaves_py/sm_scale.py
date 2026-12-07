"""The small multiples' shared scale and index, with no drawing and no file read: the shared scale's domain, whether a series can be
drawn as an index, whether the cells drawn are to be (wants_index) and the points as their index. small_multiples.py draws with these;
findings.py decides the index with wants_index (the producer declares every number the index prints), and imports this module, not the
leaf, so the producer's imports read no file (scripts/test_node_file_reads_pinned.mjs)."""


# The index (11-29): a blind review read three pages' cells as flat lines (a few members many times the size of the rest, all on one
# scale: "trends cannot be read at a glance"). FLAT_SHARE is our own setting; no newsroom or guide we found publishes a number for when
# to switch (ONS says only "consider using an index or a derived variable"; Datawrapper's index charts set the base period to 100).
FLAT_SHARE = 0.1    # a cell whose own range (its highest less its lowest drawn value) is under this share of the shared scale's span draws flat
NEAR_ZERO = 0.01    # our own setting too: a first value under this share of its series' highest is no base (its index would run past 10,000)
INDEX_BASE = 100    # the first period's index (Datawrapper's and the statistics offices' base)


def domain(vals):
    """(base, top) of the shared scale over every value drawn: from 0 when none is below 0 and the lowest is at most half the highest,
    else from the lowest less a tenth of the range."""
    lo, hi = min(vals), max(vals)
    zero = lo >= 0 and lo <= hi / 2
    base = 0.0 if zero else lo - 0.1 * ((hi - lo) or abs(lo) or 1)
    if hi <= base: hi = base + 1
    return base, hi


def indexable(vals):
    """Whether a series' values (in period order) can be drawn as an index: none below 0, the first above 0 and not near 0."""
    return bool(vals) and min(vals) >= 0 and vals[0] > 0 and vals[0] >= NEAR_ZERO * max(vals)


def wants_index(cells, ref=None, target=None):
    """Whether the cells drawn (each a list of values in period order) are to be drawn as an index: one of them draws flat on the shared
    scale (its own range under FLAT_SHARE of the span the scale takes over the cells, the whole's line `ref` and the `target` value),
    no target is drawn, and every cell and the whole are indexable. The producer decides with this over the cells the leaf draws."""
    if target is not None or not cells: return False
    base, hi = domain([v for c in cells for v in c] + list(ref or []))
    if not any(max(c) - min(c) < FLAT_SHARE * (hi - base) for c in cells): return False
    return all(indexable(list(c)) for c in cells) and (ref is None or indexable(list(ref)))


def as_index(pts):
    """The points [(time, value, period)] as their index: each value over the first's, times INDEX_BASE."""
    v0 = pts[0][1]
    return [(t, INDEX_BASE * v / v0, p) for t, v, p in pts]
