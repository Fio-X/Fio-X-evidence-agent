"""Every file of the second layer's leaf folder is written into a run's runtime copy (src/runtime.rs lists them);
a leaf file that is not listed is missing in a real run and the page step stops at draw."""
import pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


class Embeds(unittest.TestCase):
    def test_every_leaf_file_is_in_the_runtime_copy_list(self):
        text = (ROOT / "src" / "runtime.rs").read_text(encoding="utf-8")
        missing = [
            f.name
            for f in sorted((ROOT / "runtime" / "leaves_py").iterdir())
            if f.is_file() and f.suffix != ".pyc" and f'"leaves_py/{f.name}"' not in text
        ]
        self.assertEqual(missing, [])

    def test_every_leaf_file_has_its_materialized_runtime_entry_in_groups_json(self):
        text = (ROOT / "runtime" / "pi" / "groups.json").read_text(encoding="utf-8")
        missing = [
            f.name
            for f in sorted((ROOT / "runtime" / "leaves_py").iterdir())
            if f.is_file() and f.suffix != ".pyc" and f'"runtime/leaves_py/{f.name}"' not in text
        ]
        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()
