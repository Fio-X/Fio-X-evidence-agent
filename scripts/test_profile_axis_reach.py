"""The scmp strip (profile) plots up to its axis' last tick: a peak on a step and a peak just past one both leave the top
tick inside the plot, under the note rows (y >= 54), never above it."""
import os, re, sys, types, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "runtime", "leaves_py"))
import facts as FX  # noqa: E402
import prod  # noqa: E402


class ProfileAxisReach(unittest.TestCase):
    def render(self, peak, ticks):
        months = [f"2024-{m:02d}" for m in range(1, 13)]
        one = {t: peak * (0.4 + 0.6 * (i == 5)) for i, t in enumerate(months)}
        c = types.SimpleNamespace(T=None, F={"pk": {"v": peak, "t": "2024-06", "fmt": "f"}}, spec={"fmts": {"f": {"scale": 1}}}, n=str)
        saved = (prod.series, prod.axis_ticks, FX.entry, FX.LEDGER)
        prod.series = lambda T, q: {"_": one}
        prod.axis_ticks = lambda c, d: [(v, f"fact:pk.tick{i + 1}") for i, v in enumerate(ticks)]
        FX.entry = lambda src, tag, x: "t"
        FX.LEDGER = {}
        try:
            return prod.profile(c, {"q": {"table": "t"}, "axis": "pk", "marks": []}, 600)
        finally:
            prod.series, prod.axis_ticks, FX.entry, FX.LEDGER = saved

    def top_tick_y(self, svg):
        ys = [float(m) for m in re.findall(r'stroke="#e6e3dd"[^>]*>|y1="([\d.]+)"[^>]*stroke="#e6e3dd"', svg) if m]
        return min(ys)

    def test_a_peak_on_a_step_and_just_past_one_keep_the_top_tick_in_the_plot(self):
        for peak, ticks in [(30.0, [10, 20, 30]), (30.1, [10, 20, 30, 40]), (29.9, [10, 20, 30])]:
            y = self.top_tick_y(self.render(peak, ticks))
            self.assertGreaterEqual(y, 54, (peak, ticks, y))


if __name__ == "__main__":
    unittest.main()
