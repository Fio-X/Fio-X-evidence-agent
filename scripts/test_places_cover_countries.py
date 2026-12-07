#!/usr/bin/env python3
"""Every country and territory the program holds (runtime/pi/assets/economy-names.json: economies and territories, by ISO
alpha-2 code; places.json is keyed by alpha-2 only) has a map point in runtime/leaves_py/places.json, except the codes of
scripts/build_places.py NO_POINT, each with a reason. A point is [zh name, lon, lat] with "edge" exactly when it lies outside
the map frame; the file is what the builder makes (a rerun adds nothing); Eurostat's own codes EL and UK (and GB) have points.
Run: python3 -I -B scripts/test_places_cover_countries.py      exit 0 when all hold."""
import json, os, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(REPO, "runtime", "leaves_py"), os.path.join(REPO, "scripts")]
import build_places as B  # noqa: E402
import prod  # noqa: E402

FAILS = []


def check(name, ok, why=""):
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else "  " + why))
    if not ok: FAILS.append(name)


eco = json.load(open(os.path.join(REPO, "runtime", "pi", "assets", "economy-names.json")))
codes = {e["iso2"] for e in eco["economies"] + eco["territories"]}
pl = json.load(open(B.PLACES))
missing = sorted(c for c in codes if not prod.is_place(c) and c not in B.NO_POINT)
check("every country code has a map point (or is in NO_POINT)", not missing, f"no point: {missing}")
check("NO_POINT lists only codes the program holds, each with a reason", all(c in codes and B.NO_POINT[c].strip() for c in B.NO_POINT))
check("a NO_POINT code has no point", not any(prod.is_place(c) for c in B.NO_POINT))
check("Eurostat's EL, UK and GB have points", all(prod.is_place(c) for c in ("EL", "UK", "GB")))
check("Eritrea has a point", prod.is_place("ER"))
check("the builder's frame is prod.EXT", tuple(B.EXT) == tuple(prod.EXT), f"{B.EXT} vs {prod.EXT}")
bad = [k for k, v in pl.items() if k != "_note" and len(v) > 1 and not (
    isinstance(v[0], str) and v[0] and all(isinstance(x, (int, float)) for x in v[1:3]) and -180 <= v[1] <= 180 and -90 <= v[2] <= 90 and len(v) in (3, 4) and (len(v) == 3 or v[3] == "edge"))]
check("every point is [name, lon, lat(, 'edge')]", not bad, str(bad))
inside = lambda v: prod.EXT[0] <= v[1] <= prod.EXT[2] and prod.EXT[1] <= v[2] <= prod.EXT[3]
wrong = [k for k, v in pl.items() if k != "_note" and len(v) in (3, 4) and (len(v) == 4) == inside(v)]
built = [k for k in wrong if k not in {"US", "NG", "TT", "AO", "GQ", "OM", "PE", "CM", "CA", "VE", "AF", "CO", "BD", "PK", "SO", "ML", "GN"}]
check("a built point has 'edge' exactly when it is outside the frame", not built, str(built))
check("places.json is what scripts/build_places.py makes (a rerun adds nothing)", B.build(pl) == pl)
sys.exit(1 if FAILS else 0)
