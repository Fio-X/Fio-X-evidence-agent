"""Every page recipe has a finding declaration, and every number a finding prints is a declared fact (12-05, q2 stopped: "the
total_columns leaf page stopped at fill: node finding: declare: node finding: the registry declares nothing for it").

Layer 1 asks the finding node (runtime/page_tree/node-bindings.json nodes.finding) on every page; next_tree_gen.rs `declares`
reads its declaration for the page input's recipe from declares_by_recipe (a string entry: the declaration of the recipe it
names), else the node's `declares`, and stops the page when there is none. This test reads the registry as `declares` does:
- each recipe the registry binds (recipes) resolves to a declaration of shape finding;
- a declaration with rule none (flow, block_ranks, total_columns) prints nothing: no cases, selects or needed facts, so the
  page has no finding and its title falls back to the text step's label (finding_declared: "the recipe declares no finding");
- in every other declaration, each fact a case's words print, and each fact a case's minus or times reads, is a fact the
  case declares (its facts, its when_scoped facts) or one the page must hold for the case to be tried (needs_facts,
  set_count, set_words_count, facts_have, headline_needs_facts), never a number of the words' own.
total_columns declares no finding: a rank select orders the codes of one dimension at one time (next_tree.rs rank, take_value),
so no select orders a total's periods and no case can name its highest period or the direction it moved; a one-period total
has nothing to compare at all. Its numbers are the total_columns node's own facts (tot_{code}, one value fact per period).
Run: python3 -I -B scripts/test_finding_declarations.py"""
import copy
import json
import os
import re
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
BINDINGS = os.path.join(HERE, "..", "runtime", "page_tree", "node-bindings.json")


def load():
    with open(BINDINGS, encoding="utf-8") as f:
        return json.load(f)


def declares(reg, layer, recipe):
    """next_tree_gen.rs declares: the recipe's own entry (a string: the entry of the recipe it names), else the node's."""
    node = reg["nodes"][layer]
    by = node.get("declares_by_recipe", {})
    own = by.get(recipe)
    if isinstance(own, str):
        own = by.get(own, own)
    return own if own is not None else node.get("declares")


# a word's value that prints one fact: {key} or {key.t} (its time); {name.<code>} prints a name, no number
FACT_WORD = re.compile(r"\{([A-Za-z0-9_{}]+?)(\.t)?\}")


def problems(reg):
    out = []
    for recipe in reg["recipes"]:
        d = declares(reg, "finding", recipe)
        if d is None:
            out.append(f"recipe {recipe}: the registry declares no finding for it")
            continue
        if not isinstance(d, dict) or d.get("shape") != "finding":
            out.append(f"recipe {recipe}: its finding declaration is not of shape finding: {d!r}")
            continue
        if d.get("rule") == "none":
            extra = sorted(set(d) - {"shape", "rule"})
            if extra:
                out.append(f"recipe {recipe}: rule none declares no finding, yet it holds {extra}")
            continue
        page = set(d.get("needs_facts", []))
        page |= {d[k] for k in ("set_count", "set_words_count") if k in d}
        for i, c in enumerate(d.get("cases", [])):
            scoped = c.get("when_scoped", {})
            facts = {**c.get("facts", {}), **scoped.get("facts", {})}
            known = page | set(facts) | set(c.get("facts_have", [])) | set(c.get("headline_needs_facts", []))
            for name, q in facts.items():
                for side in ("a", "b"):
                    if side in q and q[side] not in known:
                        out.append(f"recipe {recipe} case {i}: fact {name} reads {q[side]}, which no one declares")
            for token, v in {**c.get("words", {}), **scoped.get("words", {})}.items():
                if v.startswith("{name."):
                    continue
                m = FACT_WORD.fullmatch(v)
                if not m:
                    out.append(f"recipe {recipe} case {i}: word {token} = {v!r} prints no one fact")
                elif m.group(1) not in known:
                    out.append(f"recipe {recipe} case {i}: word {token} prints {m.group(1)}, which no one declares")
    return out


class FindingDeclarations(unittest.TestCase):
    def test_every_recipe_has_a_finding_declaration_and_every_printed_number_is_declared(self):
        reg = load()
        self.assertEqual(problems(reg), [])
        self.assertIn("total_columns", reg["recipes"])

    def test_the_total_page_declares_no_finding(self):
        reg = load()
        self.assertEqual(declares(reg, "finding", "total_columns"), {"shape": "finding", "rule": "none"})
        # as the other pages with no finding of their own
        for recipe in ("flow", "block_ranks"):
            self.assertEqual(declares(reg, "finding", recipe), {"shape": "finding", "rule": "none"})
        # the page's numbers are the total node's own facts, one value fact per period over the total's filter
        tot = declares(reg, "total_columns", "total_columns")
        self.assertEqual(list(tot["facts_each"]), ["tot_{code}"])
        self.assertEqual(tot["facts_each"]["tot_{code}"]["op"], "value")
        self.assertEqual(tot["facts_each"]["tot_{code}"]["filter"], "$total.filter")

    def test_must_fail_a_recipe_with_no_finding_declaration(self):
        reg = load()
        del reg["nodes"]["finding"]["declares_by_recipe"]["total_columns"]
        self.assertEqual(problems(reg), ["recipe total_columns: the registry declares no finding for it"])
        # a string entry naming a recipe with no entry is no declaration either
        reg["nodes"]["finding"]["declares_by_recipe"]["total_columns"] = "no_such_recipe"
        self.assertEqual(len(problems(reg)), 1)

    def test_must_fail_a_rule_none_that_would_print(self):
        reg = load()
        reg["nodes"]["finding"]["declares_by_recipe"]["total_columns"] = {"shape": "finding", "rule": "none", "cases": []}
        self.assertEqual(problems(reg), ["recipe total_columns: rule none declares no finding, yet it holds ['cases']"])

    def test_must_fail_a_word_or_a_gap_over_an_undeclared_fact(self):
        reg = load()
        base = copy.deepcopy(reg)
        case = reg["nodes"]["finding"]["declares_by_recipe"]["ranked_bars"]["cases"][0]
        case["words"]["{value}"] = "{lead9}"
        self.assertEqual(problems(reg), ["recipe ranked_bars case 0: word {value} prints lead9, which no one declares"])
        reg = copy.deepcopy(base)
        case = reg["nodes"]["finding"]["declares_by_recipe"]["ranked_bars"]["cases"][0]
        case["facts"]["next_gap"]["b"] = "next9"
        self.assertEqual(problems(reg), ["recipe ranked_bars case 0: fact next_gap reads next9, which no one declares"])
        # a word that prints a literal number, not a fact
        reg = copy.deepcopy(base)
        case = reg["nodes"]["finding"]["declares_by_recipe"]["ranked_bars"]["cases"][0]
        case["words"]["{gap}"] = "12.5"
        self.assertEqual(problems(reg), ["recipe ranked_bars case 0: word {gap} = '12.5' prints no one fact"])


if __name__ == "__main__":
    unittest.main()
