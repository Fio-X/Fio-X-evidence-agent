#!/usr/bin/env python3
"""Fills runtime/leaves_py/places.json with the countries and territories it has no point for. The file stays the hand-kept
lookup (existing points are never touched; a code held with a name only gets its point under that name); this script only adds what is missing, so a rerun changes nothing.
  name   zh of runtime/pi/assets/economy-names.json (Unicode CLDR zh-Hans), by ISO 3166-1 alpha-2 code
  point  the Natural Earth 50m label point of the country (runtime/pi/assets/naturalearth-admin0-50m-attributes.json, by iso3),
         rounded to one decimal, as [name, lon, lat]; a point outside the map frame (EXT, the same as prod.EXT) gets the
         fourth field "edge": the source enters the map where its line to the frame centre crosses the frame
  codes  Eurostat writes Greece EL and the United Kingdom UK: EL takes GR's point, GB takes UK's (UK is hand-set)
  by hand BY_HAND, one entry with its published coordinate
  left out (no point, see NO_POINT): codes with no admin-0 polygon of their own in Natural Earth 50m, and Antarctica
Run: python3 -I -B scripts/build_places.py        (writes the file; --check exits 1 when the file is not what this makes)"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLACES = os.path.join(ROOT, "runtime", "leaves_py", "places.json")
ASSETS = os.path.join(ROOT, "runtime", "pi", "assets")
EXT = (-42, 20, 60, 72)  # lon0, lat0, lon1, lat1 of prod.EXT (scripts/test_places_cover_countries.py holds them equal)
NO_POINT = {
    "JG": "World Bank pseudo-code for the Channel Islands; JE and GG have their own points",
    "AQ": "Antarctica: no citizenship, no source of people or goods",
}
ALIAS = {"GB": "UK"}  # EL takes GR's point after the loop
BY_HAND = {"GI": (-5.4, 36.1)}  # Gibraltar (36 08 N, 5 21 W, CIA World Factbook): Natural Earth 50m has no polygon for it


def build(pl):
    eco = json.load(open(os.path.join(ASSETS, "economy-names.json")))
    ne = {f["iso3"]: f for f in json.load(open(os.path.join(ASSETS, "naturalearth-admin0-50m-attributes.json")))["features"] if f["iso3"]}
    out = dict(pl)
    for a, b in ALIAS.items():
        if a not in out and b in out: out[a] = list(out[b])
    for e in eco["economies"] + eco["territories"]:
        c = e["iso2"]
        if len(out.get(c, [])) > 1 or c in NO_POINT or e["iso3"] not in ne: continue
        lo, la = (round(v, 1) for v in ne[e["iso3"]]["label"])
        out[c] = [out[c][0] if c in out else e["zh"], lo, la] + ([] if EXT[0] <= lo <= EXT[2] and EXT[1] <= la <= EXT[3] else ["edge"])
    if "XK" not in out and "XKX" in ne:
        lo, la = (round(v, 1) for v in ne["XKX"]["label"]); out["XK"] = ["科索沃", lo, la]
    for e in eco["economies"]:
        if e["iso2"] in BY_HAND and e["iso2"] not in out: out[e["iso2"]] = [e["zh"], *BY_HAND[e["iso2"]]]
    if "EL" not in out: out["EL"] = list(out["GR"])
    return out


def dump(d): return json.dumps(d, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    cur = json.load(open(PLACES)); new = build(cur)
    if "--check" in sys.argv: sys.exit(0 if dump(new) == open(PLACES).read() else 1)
    open(PLACES, "w").write(dump(new)); print(f"{len(new) - len(cur)} added")
