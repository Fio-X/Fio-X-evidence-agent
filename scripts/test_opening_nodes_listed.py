"""Consistency of the opening nodes with the recipes they can land on (12-04, q3 stopped: "a section names the layer tier_map_open, which
the page's recipe does not list"). findings.py opening_pick puts an opening node over the lead chart of a story page; layer 1 refuses a
section that names a layer its recipe (runtime/leaves_py/knobs.json "recipes", the lists next_run.rs checks) does not list.
The nodes findings.py can choose are read from findings.py itself (every node its opening_* functions return) and from scene_pick.json
(opening_thesis: slope, dumbbell, level); the recipes they can land on are the ones that open on a picture (knobs.json "opening": true),
as the story pages are (run.STORY_KINDS) and both the story kinds go through findings.compose.
Run: python3 -I -B scripts/test_opening_nodes_listed.py"""
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
LEAVES = os.path.join(HERE, "..", "runtime", "leaves_py")
sys.path.insert(0, LEAVES)


def read(name):
    with open(os.path.join(LEAVES, name), encoding="utf-8") as f:
        return f.read()


def chosen_nodes():
    """Every opening node findings.py can return: a literal `("x_open", ...` of an opening_* function, or the level nodes its
    opening_level_shape names, and the one scene_pick.json's opening_thesis names (slope, dumbbell: <name>_open; level: both level nodes)."""
    src = read("findings.py")
    nodes = set(re.findall(r'return \(\s*"([a-z_]+_open)"', src)) | set(re.findall(r'\("([a-z_]+_open)", y[01]', src))
    scene = json.loads(read("scene_pick.json"))
    for kind in scene["opening_thesis"]:
        if kind != "level": nodes.add(kind + "_open")
    return nodes


class OpeningNodesListed(unittest.TestCase):
    def test_every_opening_node_findings_can_choose_is_listed_by_each_recipe_it_can_land_in(self):
        nodes = chosen_nodes()
        self.assertEqual(nodes, {"slope_open", "dumbbell_open", "tier_map_open", "ladder_open"}, "the opening nodes findings.py can choose changed: register the new one in every opening recipe and here")
        recipes = json.loads(read("knobs.json"))["recipes"]
        landing = [r for r in recipes if r.get("opening")]
        self.assertEqual({r["name"] for r in landing}, {"page_story", "composition_story"})   # the story kinds that place an opening picture (run.OPENING_SLOT; page_short3 draws none)
        for r in landing:
            self.assertEqual(sorted(nodes - set(r["layers"])), [], f"{r['name']} does not list the opening nodes findings.py can choose")

    def test_the_story_layer_list_holds_the_opening_nodes_too(self):
        import story
        self.assertTrue(chosen_nodes() <= set(story.STORY_LAYERS))
        self.assertTrue(chosen_nodes() <= set(story.COMPOSITION_LAYERS))
        self.assertTrue(chosen_nodes() <= set(story.SERIES_LAYERS))


if __name__ == "__main__":
    unittest.main()
