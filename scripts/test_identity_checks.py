"""Unit tests for the identity pixel helpers (moved from the lead-scene prototype; stdlib only, NO Chrome, NO files: images are built in memory; the pure checks live in
scripts/scene_pixel_checks.py). Images are (w, h, ch, rows) like scene_pixel_checks.load_png returns. The flag checks 9 (small flags clear) and 10 (focus against the
flag backdrop) went with the flags (user 12-03 22:40: no flag is drawn any more). Run: python3 -I -B scripts/test_identity_checks.py"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene_pixel_checks as C
W, H = 40, 20
def img(fill=(240, 240, 232), rects=()):
    rows = []
    for y in range(H):
        r = bytearray(fill * W)
        for (x0, y0, x1, y1, col) in rects:
            if y0 <= y <= y1:
                for x in range(x0, x1 + 1): r[x * 3:x * 3 + 3] = bytes(col)
        rows.append(r)
    return (W, H, 3, rows)
RED, GREY, GREEN, BLUE, AMBER = (200, 16, 46), (150, 150, 150), (110, 130, 90), (40, 60, 160), (212, 160, 23)
class Painted(unittest.TestCase):
    def test_bbox_none_when_identical(self): self.assertIsNone(C.painted_bbox(img(), img()))
    def test_bbox_of_one_rect(self): self.assertEqual(C.painted_bbox(img(rects=[(3, 4, 8, 9, RED)]), img()), (3, 4, 8, 9))
    def test_bbox_column_window(self): self.assertIsNone(C.painted_bbox(img(rects=[(3, 4, 8, 9, RED)]), img(), 20, 40))
    def test_below_threshold_is_ignored(self): self.assertIsNone(C.painted_bbox(img(rects=[(3, 4, 8, 9, (236, 240, 232))]), img()))
    def test_px_in_box_counts_with_pad(self):
        a = img(rects=[(10, 5, 10, 5, GREY)]); b = img()
        self.assertEqual(C.painted_px_in_box(a, b, (12, 5, 14, 5), pad=3), 1); self.assertEqual(C.painted_px_in_box(a, b, (12, 5, 14, 5), pad=1), 0)
class NoFlagChecks(unittest.TestCase):
    def test_the_flag_checks_are_gone_with_the_flags(self):      # user 12-03 22:40: no flag is drawn, so no flag area, clearance or backdrop check
        self.assertFalse(hasattr(C, "check9")); self.assertFalse(hasattr(C, "check10"))
if __name__ == "__main__": unittest.main(verbosity=1)
