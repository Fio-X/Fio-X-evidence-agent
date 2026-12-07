#!/usr/bin/env python3
"""A code with no map point on the scmp page (runtime/leaves_py/scmp.py anchor, sq_map): the map refuses by name (the code and
the reason, FX.Refused) and never raises a bare KeyError. Two data shapes: a Eurostat-style code (geo, two letters) and a
World Bank-style code (iso3). A code with a point still anchors, and an aggregate that has a name only is refused too.
Run: python3 -I -B scripts/test_scmp_unplaced_code.py      exit 0 when all hold."""
import os, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "runtime", "leaves_py"))
import facts as FX  # noqa: E402
import prod  # noqa: E402
import scmp  # noqa: E402

FAILS = []
EXT = (-30.0, 20.0, 60.0, 75.0)


def check(name, ok, why=""):
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else "  " + why))
    if not ok: FAILS.append(name)


def refuses(fn, code):
    try: fn()
    except FX.Refused as e: return code in str(e) and "no map point" in str(e)
    except Exception: return False
    return False


class Frame:
    def __init__(f, code):
        f.notes, f.ext, f.wrap, f.mapout, f.h = [{"code": code}], EXT, False, {}, {}
        f.d = {"chart": "none", "hub": [10.0, 50.0]}
        f.MW = f.MH = 100; f.ox = 0


for shape, code in (("eurostat geo code", "ZZ"), ("world bank iso3 code", "ERI")):
    assert code not in prod.PL
    check(f"{shape}: anchor refuses by name", refuses(lambda: scmp.anchor(code, EXT), code))
    check(f"{shape}: sq_map refuses by name, no KeyError", refuses(lambda: scmp.sq_map(Frame(code), None), code))
check("an aggregate with a name but no point is refused", refuses(lambda: scmp.anchor("NSP", EXT), "NSP"))
check("a placed code still anchors", len(scmp.anchor("RU", EXT)) == 2)
check("an explicit [lon, lat] still anchors", scmp.anchor([1.0, 2.0], EXT) == (1.0, 2.0))
sys.exit(1 if FAILS else 0)
