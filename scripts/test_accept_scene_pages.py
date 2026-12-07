import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import accept_scene_pages as A


def page(inner, drawn="wind.tally"):
    return (f'<html><div class="opening" data-drawn="{drawn}"><svg><g data-layer="illus_hero">{inner}</g></svg></div></html>')

GREY = '<rect fill="#888888"/><g><path stroke="#333"/></g><text>hello</text>'
RED = '<rect fill="#c0392b"/>'


class T(unittest.TestCase):
    def test_clean_pair_passes(self):
        rows, notes, ok = A.check_set([("a", page(GREY + RED, "x.a")), ("b", page(GREY, "y.b"))])
        self.assertTrue(ok); self.assertEqual(notes, [])

    def test_duplicate_hash_detected(self):
        rows, notes, ok = A.check_set([("a", page(GREY)), ("b", page(GREY))])
        self.assertFalse(ok); self.assertTrue(any("same hero hash" in n for n in notes))

    def test_data_uri_detected(self):
        r = A.check_page(page('<image href="data:image/png;base64,AAAA"/>'))
        self.assertGreaterEqual(r["images"], 1); self.assertTrue(r["fails"])

    def test_digit_in_text_detected(self):
        r = A.check_page(page('<text x="1">up 12 %</text>'))
        self.assertEqual(r["digits"], 2); self.assertTrue(r["fails"])

    def test_digits_outside_text_ignored(self):
        self.assertEqual(A.check_page(page('<rect width="10"/>'))["digits"], 0)

    def test_two_accent_families_fail(self):
        r = A.check_page(page('<rect fill="#c0392b"/><rect fill="#2e86c1"/>'))
        self.assertEqual(r["families"], 2); self.assertTrue(r["fails"])

    def test_one_family_shades_ok(self):
        self.assertEqual(A.check_page(page('<rect fill="#c0392b"/><rect fill="#e74c3c"/>'))["families"], 1)

    def test_missing_hero_reported_not_crashed(self):
        r = A.check_page("<html><body>nothing</body></html>", event={"fell_back": False})
        self.assertFalse(r["hero"]); self.assertIn("no hero layer", r["fails"])

    def test_scene_name_and_nested_groups(self):
        self.assertEqual(A.check_page(page(GREY, "a.b.c"))["scene"], "a.b.c")
        h = A.hero_layer(page(GREY) + "<g>after</g>")
        self.assertNotIn("after", h)

    def test_same_scene_name_flagged_but_not_fatal(self):
        rows, notes, ok = A.check_set([("a", page(GREY + "<i/>", "s")), ("b", page(GREY, "s"))])
        self.assertTrue(ok); self.assertTrue(any("same scene name" in n for n in notes))

    def test_exit_codes(self):
        with tempfile.TemporaryDirectory() as d:
            for name, html in (("r1", page(GREY, "a")), ("r2", page(GREY + "<i/>", "b")), ("r3", page(GREY, "c"))):
                p = os.path.join(d, name, "T", "out", "x", "publications", "p"); os.makedirs(p)
                open(os.path.join(p, "index.html"), "w").write(html)
            j = lambda *n: [os.path.join(d, x) for x in n]
            self.assertEqual(A.main(j("r1", "r2")), 0)
            self.assertEqual(A.main(j("r1", "r3")), 1)
            self.assertEqual(A.main([]), 2)

NONE = "<html><body>nothing</body></html>"


class T2(unittest.TestCase):
    def test_no_event_is_no_opening_by_design(self):
        r = A.check_page(NONE)
        self.assertEqual(r["status"], "no opening"); self.assertEqual(r["fails"], []); self.assertEqual(r["warns"], [])

    def test_fell_back_is_warn_without_before(self):
        r = A.check_page(NONE, event={"fell_back": True, "reason": "no_set"})
        self.assertEqual(r["status"], "fell back: no_set"); self.assertEqual(r["fails"], []); self.assertEqual(len(r["warns"]), 1)

    def test_fell_back_is_fail_when_before_had_picture(self):
        r = A.check_page(NONE, event={"fell_back": True, "reason": "no_set"}, before_had_hero=True)
        self.assertEqual(len(r["fails"]), 1); self.assertIn("regression", r["fails"][0])

    def test_warn_does_not_fail_set(self):
        rows, notes, ok = A.check_set([("a", NONE, dict(event={"fell_back": True, "reason": "x"}))])
        self.assertTrue(ok); self.assertIn("WARN", A.format_report(rows, notes, ok))

    def test_a_flag_s_colours_count_like_any_other_paint(self):
        """(user 12-03 22:40: no flag is drawn any more) the flag-zone exemption is gone: a flag-coloured shape in the opening counts as a colour."""
        try: import colour_meaning as CM
        except Exception: self.skipTest("colour_meaning not importable")
        self.assertFalse(hasattr(CM, "scene_zones")); self.assertFalse(hasattr(CM, "flag_marks")); self.assertFalse(hasattr(A, "chromatic_outside_flags"))
        flag = '<path d="M 10 10 L 30 10 L 30 20 L 10 20 Z" fill="#006aa7"/>'
        stray = '<path d="M 500 10 L 520 10 L 520 20 L 500 20 Z" fill="#fecc00"/>'
        self.assertEqual(A.chromatic_opening(page(GREY + flag + stray), {}), (2, 2))      # the Swedish blue and the stray yellow both count
        self.assertEqual(A.chromatic_opening(page(GREY + flag), {}), (1, 1))
        self.assertEqual(A.chromatic_opening(page(GREY), {}), (0, 0))

    def test_load_plan_and_events(self):
        with tempfile.TemporaryDirectory() as d:
            pub = os.path.join(d, "T", "out", "x", "publications", "p"); os.makedirs(pub)
            open(os.path.join(pub, "request.json"), "w").write('{"knobs": {"spec": {"sections": []}}}')
            open(os.path.join(d, "T", "out", "x", "events.jsonl"), "w").write('{"request":"other"}\nnot json illus_hero\n{"request":"illus_hero","fell_back":true,"reason":"r"}\n')
            self.assertEqual(A.load_plan(pub), {"sections": []})
            self.assertEqual(A.opening_event(d)["reason"], "r")
            self.assertIsNone(A.load_plan(d))

    def test_before_flag_regression_via_main(self):
        with tempfile.TemporaryDirectory() as d:
            def mk(run, html, ev=None):
                pub = os.path.join(d, run, "T", "out", "x", "publications", "p"); os.makedirs(pub)
                open(os.path.join(pub, "index.html"), "w").write(html)
                if ev: open(os.path.join(d, run, "T", "out", "x", "events.jsonl"), "w").write(ev)
            mk("run-q1-1", page(GREY), None)
            mk("run-q1-2", NONE, '{"request":"illus_hero","fell_back":true,"reason":"no_set"}')
            mk("run-q3-1", NONE)
            mk("run-q3-2", NONE, '{"request":"illus_hero","fell_back":true,"reason":"no_set"}')
            j = lambda n: os.path.join(d, n)
            self.assertEqual(A.main(["--before", j("run-q1-1"), j("run-q1-2")]), 1)
            self.assertEqual(A.main(["--before", j("run-q3-1"), j("run-q3-2")]), 0)


if __name__ == "__main__":
    unittest.main()
