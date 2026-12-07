"""total_columns page, through the real leaf child (run.py size phase): the hero's data names the page's year (the registry's
declaration data year: $shape.year), so a one-period total and a multi-period total size; a data with no year, or a column
code that is no period of the table, still refuses.
Run: python3 -I scripts/test_total_columns_year.py"""
import json
import os
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
fails = []


def request(periods, year, code_of=lambda t: t, tbl="t", leaf_table="same"):
    rows = [{"src": f"series:{tbl}/DE:{t}:OBS_VALUE", "table": tbl, "dims": {"geo": "DE"}, "time": t, "value": 100 + 10 * i}
            for i, t in enumerate(periods)]
    rows += [{"src": f"fact:tot_{i}.n", "text": f"{100 + 10 * i}"} for i in range(len(periods))]
    rows += [{"src": f"period:{tbl}:{t}", "text": t} for t in periods] + [{"src": "name:unit_short_zh:GWH", "text": "GWH"}]
    data = {"table": tbl, "filter": {"geo": "DE"}}
    if year: data["year"] = year
    leaf = {"unit": [{"src": "name:unit_short_zh:GWH"}],
            "columns": [{"code": code_of(t), "text": f"fact:tot_{i}.n"} for i, t in enumerate(periods)]}
    spec = {"title": "T", "dek": "D", "kicker": "K", "source": "t", "refs": [tbl], "tables": {tbl: {"id": tbl}},
            "facts": {}, "fmts": {"time": {}}, "hero": {"data": data, "leaves": {"total_columns": leaf}}}
    # the leaf as layer 1 writes it from the registry: the table and the filter beside the columns
    if leaf_table == "same": leaf.update(table=tbl, filter={"geo": "DE"})
    elif leaf_table: leaf.update(table=leaf_table, filter={"geo": "DE"})
    return json.dumps({"node": "total_columns", "phase": "size", "panel": {"w": 1140, "h": 0, "frame": None}, "rows": rows,
                       "knobs": {"spec": spec, "labels": {}}}, ensure_ascii=False)


def size(line):
    out = subprocess.run([sys.executable, "-I", "-B", os.path.join(ROOT, "runtime", "leaves_py", "run.py")], input=line + "\n",
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out.splitlines()[0])


def check(ok, what):
    if not ok: fails.append(what)


for what, periods in (("one period", ["2024"]), ("several periods", ["2022", "2023", "2024"])):
    got = size(request(periods, periods[-1]))
    check("refused" not in got and got.get("w") and got.get("h"), f"{what} with the page's year sizes: {got}")
got = size(request(["2024"], None))
check(got.get("refused") == ["size: the module names no year"], f"no year refuses: {got}")
got = size(request(["2024"], "2024", code_of=lambda t: "total"))
check("refused" in got and "no cell" in got["refused"][0], f"a column code that is no period refuses: {got}")
got = size(request(["2024"], "2024", tbl="nrg_bal_c"))
check("refused" not in got and got.get("w"), f"a table named like the block's (nrg_bal_c) sizes: {got}")
got = size(request(["2022", "2023", "2024"], "2024", tbl="nrg_bal_c"))
check("refused" not in got and got.get("w"), f"several periods of nrg_bal_c size: {got}")
got = size(request(["2024"], "2024", leaf_table=None))
check("refused" in got and "no table None" in got["refused"][0], f"a leaf with no table refuses: {got}")
got = size(request(["2024"], "2024", leaf_table="other"))
check("refused" in got and "no table other" in got["refused"][0], f"a table not in the request refuses: {got}")
reg = json.load(open(os.path.join(ROOT, "runtime", "page_tree", "node-bindings.json")))
data = reg["nodes"]["total_columns"]["declares_by_recipe"]["total_columns"]["data"]
leafd = reg["nodes"]["total_columns"]["declares_by_recipe"]["total_columns"]["leaf"]
check(leafd.get("table") == data.get("table") == "$shape.main" and leafd.get("filter") == data.get("filter") == "$total.filter", f"the leaf names the table and filter: {leafd}")
check(data.get("year") == "$shape.year", f"the registry names the year: {data}")

if fails:
    print("FAIL:\n  " + "\n  ".join(fails)); sys.exit(1)
print("total_columns year ok")
