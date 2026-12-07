#!/usr/bin/env python3
"""Run every scripts/test_* file that CI does not already name and that is not excluded.

Usage: run_all_script_tests.py [--list] [--known-red] [--timeout SECONDS] [--jobs N]
  --list        print what would run and the counts, run nothing.
  --known-red   run only the known-red entries (for a continue-on-error CI step that reports them).
  --jobs N      run up to N tests at a time (default 1: one after another, in name order). With N > 1 each
                test's output is printed whole when it finishes, the slowest tests start first, and the tests
                in SERIAL_RULES below are kept off the parallel pool (see there). The exit code, the
                `ran=.. failed=..` line and the `FAILED <path>` lines are the same as with --jobs 1.

A file counts as already run when .github/workflows/ci.yml names it. Excluded files live in
ci/test-exclusions.txt, one `path | category | reason` line each. The step is meant to run with
NEWSROOM_REQUIRE_NO_SKIP=1 and NEWS_BIN pointing at the built debug binary.
"""
import fnmatch
import os
import re
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CI_YML = ROOT / ".github" / "workflows" / "ci.yml"
EXCLUSIONS = ROOT / "ci" / "test-exclusions.txt"
CATEGORIES = ("known-red", "local-only", "needs-built-binary")
# These tests take the binary as argv[1]; the rest read NEWS_BIN or find the debug build themselves.
ARGV_BINARY = {
    "test_compose_answer.py", "test_env_loading.py", "test_interactive_cli.py",
    "test_output_location.py", "test_plan_progress.py", "test_rpc_waits.py",
}
INTERPRETERS = {".mjs": ["node"], ".py": ["python3"], ".sh": ["bash"]}

# Tests that must not share the parallel pool (only matters with --jobs > 1). One row per reason:
#   (path globs relative to the repo root, mode, reason)
# mode "serial":    runs one at a time on a side lane next to the pool (they write the same fixed folder, or read what
#                   a sibling wrote there, so they keep today's alphabetical order among themselves).
# mode "exclusive": runs alone, before the pool starts (millisecond timeouts that a loaded machine would trip).
# Surveyed and NOT listed, because they are safe in the pool: tests that work in mkdtemp/makeTestTmp/TemporaryDirectory
# folders (scripts/tmp_helper.*), the *_mutants tests (each copies the tree into its own temp folder), the tests that
# only read git history (git show/diff/rev-parse), and the tests that run target/debug/news with --out in a temp folder.
# The tests that can rewrite tracked files (test_explanatory, test_spatial_explanatory_viz, test_group_flow_ratchet,
# test_refusal_fields) do so only behind a flag (--write-fixtures, --lower, --write) that this runner never passes.
SERIAL_RULES = (
    (("scripts/test_advanced_systems_v110.mjs", "scripts/test_nature_scientific_map_v110.mjs"),
     "serial", "each deletes and rebuilds its own fixed outputs/v110-* folder"),
    (("scripts/test_advanced_visual_engines_v19.mjs", "scripts/test_browser_publication_v19.mjs",
      "scripts/test_cold_advanced_topologies_v19.mjs", "scripts/test_d3_fail_closed_v19.mjs",
      "scripts/test_webgl_fail_closed_v19.mjs"),
     "serial", "all write the shared outputs/v19-browser folder; the cold-advanced test also reads runtime-health.json there"),
    (("scripts/test_cartographic_flow_v15.mjs", "scripts/test_cartographic_magazine_v15.mjs"),
     "serial", "write the fixed outputs/v15-carto folders"),
    (("scripts/test_ais_local_cartography_v16.mjs", "scripts/test_ais_local_cartography_v17.mjs",
      "scripts/test_trajectory_cartography_v16.mjs", "scripts/test_trajectory_magazine_v16.mjs"),
     "serial", "write fixed outputs/v16-* and v17-ais folders (the two trajectory tests share outputs/v16-flight)"),
    (("scripts/test_cold_behavioral_cases.mjs", "scripts/test_magazine_realdata.mjs",
      "scripts/test_nasa_magazine_realdata.mjs", "scripts/test_small_multiples_outlier.mjs",
      "scripts/test_trusted_publication_v112.mjs", "scripts/test_v09_realdata_viz.mjs",
      "scripts/test_visual_synthesis_v18.mjs"),
     "serial", "write fixed names under outputs/ (infographic, nasa-gistemp-realdata, v112-trusted, v09-realdata, v18-monsoon, ...)"),
    (("scripts/test_speed_switch_gates.mjs", "scripts/test_speed_switch_gates_mutants.mjs"),
     "serial", "CPU-bound near its time limit (343 cells, 150 s idle); the mutants test starts a gates process per cell, so "
               "the two side by side push the gates test past the limit"),
    (("scripts/test_compose_answer.py","scripts/test_env_loading.py", "scripts/test_interactive_cli.py",
      "scripts/test_orphan_agent.py", "scripts/test_output_location.py", "scripts/test_phase_env_plumbing.py",
      "scripts/test_plan_progress.py", "scripts/test_recipes_prompt.py", "scripts/test_rpc_waits.py",
      "scripts/test_step_lines.py", "scripts/test_verify_json.py"),
     "exclusive", "drive the news binary against a mock child with millisecond-level RPC/startup timeouts or elapsed-time bounds"),
)

# Known slow tests start first when --jobs > 1 (a long test started last would stretch the whole run). Static, from the
# serial run of 2026-11: the page-build wiring mutants are about 180 s each, the other mutant sets are the next heaviest.
LONG_FIRST = ("scripts/test_page_build_wiring_mutants*.mjs", "scripts/test_*_mutants.mjs")


def lane_of(path):
    """'serial', 'exclusive' or 'pool' for one test path."""
    for globs, mode, _reason in SERIAL_RULES:
        if any(fnmatch.fnmatchcase(path, g) for g in globs):
            return mode
    return "pool"


def start_rank(path):
    for i, g in enumerate(LONG_FIRST):
        if fnmatch.fnmatchcase(path, g):
            return i
    return len(LONG_FIRST)


def all_tests(root=ROOT):
    return sorted(p.relative_to(root).as_posix() for p in (root / "scripts").glob("test_*")
                  if p.suffix in INTERPRETERS)


def named_in_ci(root=ROOT):
    text = "\n".join(l for l in (root / ".github" / "workflows" / "ci.yml").read_text().splitlines()
                     if not l.lstrip().startswith("#"))
    return set(re.findall(r"scripts/test_[A-Za-z0-9_]+\.(?:mjs|py|sh)", text))


def read_exclusions(root=ROOT):
    entries, problems = {}, []
    for n, line in enumerate((root / "ci" / "test-exclusions.txt").read_text().splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        parts = [x.strip() for x in line.split("|", 2)]
        if len(parts) != 3 or not all(parts):
            problems.append(f"line {n}: need `path | category | reason`")
            continue
        path, category, reason = parts
        if category not in CATEGORIES:
            problems.append(f"line {n}: unknown category {category!r}")
        if category == "known-red" and not re.search(r"\bK\d+", reason):
            problems.append(f"line {n}: known-red must name a board item (K<number>)")
        if path in entries:
            problems.append(f"line {n}: {path} listed twice")
        entries[path] = (category, reason)
    return entries, problems


def plan(root=ROOT):
    tests, named = all_tests(root), named_in_ci(root)
    excluded, problems = read_exclusions(root)
    to_run = [t for t in tests if t not in named and t not in excluded]
    return tests, named, excluded, to_run, problems


def parse_jobs(argv):
    """The --jobs N (or --jobs=N) value, 1 when absent; None when it is not a whole number of at least 1."""
    for i, a in enumerate(argv):
        if a == "--jobs" or a.startswith("--jobs="):
            raw = a.split("=", 1)[1] if "=" in a else (argv[i + 1] if i + 1 < len(argv) else "")
            return int(raw) if raw.isdigit() and int(raw) >= 1 else None
    return 1


def main(argv):
    if "-h" in argv or "--help" in argv:
        print(__doc__)
        return 0
    jobs = parse_jobs(argv)
    if jobs is None:
        print("--jobs needs a whole number of at least 1")
        return 2
    tests, named, excluded, to_run, problems = plan()
    if problems:
        print("\n".join(problems))
        return 2
    if "--known-red" in argv:
        to_run = [t for t in tests if t in excluded and excluded[t][0] == "known-red"]
    by_cat = {c: sum(1 for v in excluded.values() if v[0] == c) for c in CATEGORIES}
    print(f"total={len(tests)} named_in_ci={len(named & set(tests))} run_here={len(to_run)} "
          f"excluded={len(excluded)} {by_cat}")
    if "--list" in argv:
        print("\n".join(to_run))
        return 0
    timeout = int(argv[argv.index("--timeout") + 1]) if "--timeout" in argv else 600
    binary = os.environ.get("NEWS_BIN") or str(ROOT / "target" / "debug" / "news")
    binary = str(Path(binary).resolve())
    env = dict(os.environ, NEWS_BIN=binary, NEWSROOM_REQUIRE_NO_SKIP="1")
    # World-map mode is off by default and changes the plan tool's definition, which several tests pin
    # byte for byte. The tests that need it set it themselves; ci.yml sets it on the steps that name it.
    env.pop("NEWSROOM_MAP_WORLD", None)
    def run_one(t):
        """Run one test; return (path, status, seconds, tail) where tail is the last 30 output lines on a failure."""
        cmd = INTERPRETERS[Path(t).suffix] + [t]
        if Path(t).name in ARGV_BINARY:
            cmd.append(binary)
        start = time.time()
        try:
            rc = subprocess.run(cmd, cwd=ROOT, env=env, timeout=timeout,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            out, code = rc.stdout, rc.returncode
        except subprocess.TimeoutExpired as e:
            out, code = (e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or ""), "timeout"
        status = "PASS" if code == 0 else "FAIL"
        tail = "\n".join(out.splitlines()[-30:]) if code != 0 else None
        return t, status, time.time() - start, tail

    print_lock = threading.Lock()

    def report(result):
        t, status, secs, tail = result
        with print_lock:  # one write per test: a test's lines are never split by another's
            print(f"{status} {t} ({secs:.1f}s)", flush=True)
            if tail is not None:
                print(tail, flush=True)

    results = {}
    if jobs <= 1:
        for t in to_run:
            results[t] = run_one(t)
            report(results[t])
    else:
        def run_and_report(t):
            results[t] = run_one(t)
            report(results[t])

        lanes = {"exclusive": [], "serial": [], "pool": []}
        for t in to_run:
            lanes[lane_of(t)].append(t)
        for t in lanes["exclusive"]:  # alone, before the pool starts
            run_and_report(t)
        pool_order = sorted(lanes["pool"], key=lambda t: (start_rank(t), t))
        pool_size = max(1, jobs - 1) if lanes["serial"] else jobs  # the serial lane takes one of the N slots
        with ThreadPoolExecutor(max_workers=pool_size) as pool, ThreadPoolExecutor(max_workers=1) as lane:
            futures = [lane.submit(run_and_report, t) for t in lanes["serial"]]
            futures += [pool.submit(run_and_report, t) for t in pool_order]
            for f in futures:
                f.result()
    failed = [t for t in to_run if results[t][1] != "PASS"]
    print(f"ran={len(to_run)} failed={len(failed)}")
    for t in failed:
        print(f"FAILED {t}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
