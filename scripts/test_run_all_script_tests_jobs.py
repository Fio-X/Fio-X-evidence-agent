#!/usr/bin/env python3
"""run_all_script_tests.py --jobs N: same verdict and summary as one after another, whole-test output, serial and
exclusive lanes honoured, slowest tests first. Runs tiny fake tests in a scratch folder; touches no repo file."""
import contextlib
import io
import re
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_all_script_tests as runner  # noqa: E402

PASSING = "import time\ntime.sleep({s})\n"
FAILING = ("import sys, time\n"
           "for i in range(20):\n    print('{name} line', i, flush=True)\n    time.sleep(0.02)\n"
           "sys.exit(1)\n")
SPAN = ("import time, pathlib\n"  # records [start, end] so a test can check that two of them never overlapped
        "t0 = time.time(); time.sleep({s}); t1 = time.time()\n"
        "pathlib.Path('{name}.span').write_text(f'{{t0}} {{t1}}')\n")


def run(tmp, names, argv, rules=None):
    """Run main() on fake tests `names` in `tmp`; return (exit code, stdout, seconds)."""
    saved = (runner.ROOT, runner.plan, runner.SERIAL_RULES)
    runner.ROOT = tmp
    runner.plan = lambda root=None: (names, set(), {}, names, [])
    if rules is not None:
        runner.SERIAL_RULES = rules
    out = io.StringIO()
    start = time.time()
    try:
        with contextlib.redirect_stdout(out):
            code = runner.main(argv)
    finally:
        runner.ROOT, runner.plan, runner.SERIAL_RULES = saved
    return code, out.getvalue(), time.time() - start


def summary(text):
    return [l for l in text.splitlines() if l.startswith(("ran=", "FAILED "))]


def verdict_lines(text):
    return sorted(re.sub(r" \([0-9.]+s\)$", "", l) for l in text.splitlines() if l.startswith(("PASS ", "FAIL ")))


def main():
    # --- the table: every glob matches a real test, no test is in two rows, the slow ones start first ---
    tests = runner.all_tests()
    seen = {}
    for globs, mode, reason in runner.SERIAL_RULES:
        assert mode in ("serial", "exclusive") and reason.strip(), (mode, reason)
        for g in globs:
            hit = [t for t in tests if runner.fnmatch.fnmatchcase(t, g)]
            assert hit, f"SERIAL_RULES names no test: {g}"
            for t in hit:
                assert t not in seen, f"{t} is in two SERIAL_RULES rows"
                seen[t] = mode
    assert runner.lane_of("scripts/test_page_build_wiring_mutants_7.mjs") == "pool"
    assert runner.lane_of("scripts/test_browser_publication_v19.mjs") == "serial"
    assert runner.lane_of("scripts/test_rpc_waits.py") == "exclusive"
    assert runner.lane_of("scripts/test_speed_switch_gates.mjs") == runner.lane_of("scripts/test_speed_switch_gates_mutants.mjs") == "serial"
    order = sorted(["scripts/test_zz.py", "scripts/test_claim_candidates_mutants.mjs", "scripts/test_page_build_wiring_mutants_2.mjs", "scripts/test_aa.py"],
                   key=lambda t: (runner.start_rank(t), t))
    assert order == ["scripts/test_page_build_wiring_mutants_2.mjs", "scripts/test_claim_candidates_mutants.mjs", "scripts/test_aa.py", "scripts/test_zz.py"], order
    print("ok table")

    # --- --jobs parsing ---
    assert runner.parse_jobs([]) == 1 and runner.parse_jobs(["--jobs", "4"]) == 4 and runner.parse_jobs(["--jobs=3"]) == 3
    assert runner.parse_jobs(["--jobs", "0"]) is None and runner.parse_jobs(["--jobs"]) is None and runner.parse_jobs(["--jobs", "x"]) is None
    code, text, _ = run(Path("."), [], ["--jobs", "0"])
    assert code == 2 and "--jobs needs" in text
    print("ok parse")

    with tempfile.TemporaryDirectory(prefix="run-jobs-test-") as d:
        tmp = Path(d)
        (tmp / "scripts").mkdir()
        names = []
        for i in range(6):
            n = f"scripts/test_fake_{i}.py"
            (tmp / n).write_text(FAILING.format(name=n) if i in (1, 4) else PASSING.format(s=0.05))
            names.append(n)

        # --- same verdict, same summary, same FAILED order as serial ---
        c1, t1, _ = run(tmp, names, [], rules=())
        c4, t4, _ = run(tmp, names, ["--jobs", "4"], rules=())
        assert c1 == c4 == 1, (c1, c4)
        assert summary(t1) == summary(t4) == ["ran=6 failed=2", "FAILED scripts/test_fake_1.py", "FAILED scripts/test_fake_4.py"], (summary(t1), summary(t4))
        assert verdict_lines(t1) == verdict_lines(t4)
        # --jobs 1 prints in name order, as before
        assert [l.split()[1] for l in t1.splitlines() if l.startswith(("PASS ", "FAIL "))] == names
        # a failing test's tail is printed whole, never split by another test's lines
        for n in ("scripts/test_fake_1.py", "scripts/test_fake_4.py"):
            lines = t4.splitlines()
            at = [i for i, l in enumerate(lines) if l.startswith(f"FAIL {n} ")]
            assert len(at) == 1
            block = lines[at[0] + 1:at[0] + 21]
            assert block == [f"{n} line {i}" for i in range(20)], block
        print("ok verdict and whole-test output")

        # --- all green: exit 0 ---
        c0, t0, _ = run(tmp, [n for n in names if n not in ("scripts/test_fake_1.py", "scripts/test_fake_4.py")], ["--jobs", "3"], rules=())
        assert c0 == 0 and summary(t0) == ["ran=4 failed=0"], (c0, t0)

        # --- it really runs several at a time ---
        slow = []
        for i in range(4):
            n = f"scripts/test_slow_{i}.py"
            (tmp / n).write_text(PASSING.format(s=0.6))
            slow.append(n)
        _, _, serial_secs = run(tmp, slow, [], rules=())
        _, _, par_secs = run(tmp, slow, ["--jobs", "4"], rules=())
        assert par_secs < serial_secs * 0.7, (serial_secs, par_secs)
        print(f"ok parallel ({serial_secs:.1f}s serial, {par_secs:.1f}s with 4)")

        # --- serial lane: two tests of the lane never overlap, even next to a busy pool ---
        lane = []
        for i in range(2):
            n = f"scripts/test_lane_{i}.py"
            (tmp / n).write_text(SPAN.format(s=0.4, name=f"lane_{i}"))
            lane.append(n)
        rules = ((("scripts/test_lane_*.py",), "serial", "fixture"),)
        code, _, _ = run(tmp, lane + slow, ["--jobs", "4"], rules=rules)
        assert code == 0
        spans = [tuple(map(float, (tmp / f"lane_{i}.span").read_text().split())) for i in range(2)]
        spans.sort()
        assert spans[0][1] <= spans[1][0] + 1e-3, spans

        # --- exclusive lane: runs alone, before the pool ---
        for i in range(2):
            (tmp / f"scripts/test_excl_{i}.py").write_text(SPAN.format(s=0.3, name=f"excl_{i}"))
        rules = ((("scripts/test_excl_*.py",), "exclusive", "timing"),)
        code, _, _ = run(tmp, ["scripts/test_excl_0.py", "scripts/test_excl_1.py"] + slow, ["--jobs", "4"], rules=rules)
        assert code == 0
        excl = [tuple(map(float, (tmp / f"excl_{i}.span").read_text().split())) for i in range(2)]
        # the pool tests wrote no span; check ordering through the printed order instead
        code, text, _ = run(tmp, slow + ["scripts/test_excl_0.py", "scripts/test_excl_1.py"], ["--jobs", "4"], rules=rules)
        firsts = [l.split()[1] for l in text.splitlines() if l.startswith(("PASS ", "FAIL "))][:2]
        assert sorted(firsts) == ["scripts/test_excl_0.py", "scripts/test_excl_1.py"], firsts
        assert excl[0][1] <= excl[1][0] + 1e-3 or excl[1][1] <= excl[0][0] + 1e-3, excl
        print("ok serial and exclusive lanes")

        # --- a timeout is a failure in both modes ---
        (tmp / "scripts/test_hang.py").write_text(PASSING.format(s=30))
        for argv in (["--timeout", "1"], ["--timeout", "1", "--jobs", "2"]):
            code, text, _ = run(tmp, ["scripts/test_hang.py"], argv, rules=())
            assert code == 1 and "FAIL scripts/test_hang.py" in text and "FAILED scripts/test_hang.py" in text, text
        print("ok timeout")
    print("PASS test_run_all_script_tests_jobs")


main()
