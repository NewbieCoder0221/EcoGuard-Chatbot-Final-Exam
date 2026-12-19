"""Extra offline tests (no API key needed). Run: python -m unittest -v
Plain English: these check that EVERY allowed tool input works, and that Tagalog/Bisaya
questions still find the right knowledge passage."""

import unittest
from itertools import product

from tools.registry import TOOLS
from tools.retrieval import search


def run_tool(tool_name, /, **args):
    tool = TOOLS[tool_name]
    return tool.run(**tool.inputs.model_validate(args).model_dump())


class EveryAllowedInputTests(unittest.TestCase):
    def test_all_reporting_concerns_work(self):
        for concern in ("illegal_logging", "wildlife_trade", "injured_wildlife", "forest_fire", "other"):
            with self.subTest(concern=concern):
                self.assertIn(run_tool("find_reporting_channel", concern=concern)["status"], ("ok", "not_found"))

    def test_all_action_combinations_never_crash(self):
        for setting, focus in product(("home", "school", "community", "travel"),
                                      ("forest", "wildlife", "waste", "general")):
            with self.subTest(setting=setting, focus=focus):
                self.assertIn(run_tool("get_eco_actions", setting=setting, focus=focus)["status"],
                              ("ok", "no_match"))

    def test_every_sdg_target_exists(self):
        for target in [f"15.{n}" for n in range(1, 10)] + ["15.a", "15.b", "15.c", "Target 15.1", "15.A"]:
            with self.subTest(target=target):
                self.assertEqual(run_tool("get_sdg15_target", target=target)["status"], "ok")


class LocalLanguageTests(unittest.TestCase):
    def test_tagalog_and_bisaya_filler_words_are_ignored(self):
        cases = {
            "Ano ang deforestation?": "deforestation",
            "Unsa ang deforestation?": "deforestation",
            "ano ang parusa sa pagpatay ng hayop": "Wildlife Act: penalties",
            "Bakit mahalaga ang mga pollinator": "pollinators",
            "ano ang SDG 15": "What SDG 15 Life on Land is about",
        }
        for query, expected in cases.items():
            with self.subTest(query=query):
                titles = [p["title"] for p in search(query)]
                self.assertTrue(titles, "nothing found")
                self.assertTrue(any(expected in t for t in titles), titles)


if __name__ == "__main__":
    unittest.main()
