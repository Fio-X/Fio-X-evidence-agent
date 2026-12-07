"""Every file of the opening illustration child's folder (runtime/illus_hero/, subfolders included) is written into a run's runtime copy (src/runtime.rs lists them) and has
its materialized_runtime row in runtime/pi/groups.json, as scripts/test_runtime_embeds_leaves.py holds for runtime/leaves_py. A child file that is not listed is missing in a real
run: the lead scene (lead_scene.py and its scene_gate, identity, identity.json, scene_parts) then fails at its first import and the page falls back to the strip.
NOTE: until src/runtime.rs lists the lead scene's files (the entries are in the hand-over of the commit that added them) the Rust-list test fails on purpose.
Run: python3 -I -B scripts/test_runtime_embeds_illus_hero.py"""
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
HERO = ROOT / "runtime" / "illus_hero"
SKIP_SUFFIX = {".pyc", ".tsv", ".txt", ".md"}      # licence and note files are not run files (the existing list leaves them out too)
SKIP_DIRS = {"__pycache__"}
OFFLINE = {"runtime/illus_hero/make_textures.py"}      # the texture builder: run by hand, never in a run


def files():
    return sorted(f.relative_to(ROOT).as_posix() for f in HERO.rglob("*") if f.is_file() and f.suffix not in SKIP_SUFFIX and not (set(f.relative_to(HERO).parts) & SKIP_DIRS) and f.relative_to(ROOT).as_posix() not in OFFLINE)


class Embeds(unittest.TestCase):
    def test_every_hero_file_is_in_the_runtime_copy_list(self):
        text = (ROOT / "src" / "runtime.rs").read_text(encoding="utf-8")
        missing = [f for f in files() if f'"{f[len("runtime/"):]}"' not in text]
        self.assertEqual(missing, [], "src/runtime.rs materialize_extension must list these (runtime_dir.join(\"illus_hero/...\") with include_str! or include_bytes!); the Rust list is edited by the commander, not by the lead scene's author")

    def test_every_hero_file_has_its_materialized_runtime_entry_in_groups_json(self):
        text = (ROOT / "runtime" / "pi" / "groups.json").read_text(encoding="utf-8")
        missing = [f for f in files() if f'"exact": "{f}"' not in text]
        self.assertEqual(missing, [])

    def test_every_hero_subfolder_is_created_and_owned(self):
        text = (ROOT / "runtime" / "pi" / "groups.json").read_text(encoding="utf-8"); rs = (ROOT / "src" / "runtime.rs").read_text(encoding="utf-8")
        for d in sorted({pathlib.PurePosixPath(f).parent.as_posix() for f in files()} - {"runtime/illus_hero"}):
            if d.startswith("runtime/illus_hero/scene/people_lib"): continue
            self.assertIn(f'"exact": "{d}/"', text, d); self.assertIn(f'"{d[len("runtime/"):]}"', rs, f"{d}: runtime.rs must create the folder (create_dir_all)")


if __name__ == "__main__":
    unittest.main()
