import json, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_workspace, validate_workspace, build_deck, validate_deck, lint_deck_quality

class WorkspaceTests(unittest.TestCase):
    def test_build_workspace_round_trip(self):
        recipe = json.loads((ROOT/"examples/recipes/workspace-nh4cl.json").read_text(encoding="utf-8"))
        doc = build_workspace.build(recipe)
        self.assertEqual(validate_workspace.validate(doc), [])
        self.assertEqual(doc["backupVersion"], 2)
        self.assertEqual(doc["tabs"][0]["boardVersion"], 1)
        self.assertIn("math-field", doc["tabs"][0]["html"])

    def test_workspace_rejects_bad_height(self):
        recipe = {"title":"x","boards":[{"height":52900,"blocks":[]}]}
        with self.assertRaises(ValueError):
            build_workspace.build(recipe)

    def test_workspace_validator_rejects_duplicate_ids(self):
        doc = {
            "title":"x","tags":[],"activeTabId":"a","tabs":[
                {"id":"a","name":"A","html":"<p>x</p>","ink":{"version":2,"objects":[]},"height":528,"boardVersion":1},
                {"id":"a","name":"B","html":"<p>y</p>","ink":{"version":2,"objects":[]},"height":528,"boardVersion":1},
            ]
        }
        self.assertTrue(any("duplicated" in x for x in validate_workspace.validate(doc)))

class DeckTests(unittest.TestCase):
    def test_build_deck_round_trip(self):
        recipe = json.loads((ROOT/"examples/recipes/deck-thermochemistry.json").read_text(encoding="utf-8"))
        deck = build_deck.build(recipe)
        self.assertEqual(validate_deck.validate(deck), [])
        self.assertEqual(deck["type"], "chalk-inverse-deck")
        self.assertEqual(deck["schema"], 1)

    def test_deck_rejects_duplicate_card_ids(self):
        deck = {
            "type":"chalk-inverse-deck","schema":1,"id":"deck-a","title":"x","description":"","subject":"",
            "created":"","updated":"","cards":[
                {"id":"card-a","front":[],"back":[]},
                {"id":"card-a","front":[],"back":[]},
            ]
        }
        self.assertTrue(any("duplicated" in x for x in validate_deck.validate(deck)))

    def test_quality_lint_flags_duplicate_cues(self):
        deck = {"cards":[
            {"front":[{"kind":"text","value":"What is entropy?"}],"back":[{"kind":"text","value":"A thermodynamic state function."}]},
            {"front":[{"kind":"text","value":"What is entropy?"}],"back":[{"kind":"text","value":"A measure tied to multiplicity."}]},
        ]}
        warnings = lint_deck_quality.lint(deck)
        self.assertTrue(any("duplicate cue" in x for x in warnings))

    def test_example_deck_quality_passes(self):
        deck = json.loads((ROOT/"examples/decks/thermochemistry-essentials.json").read_text(encoding="utf-8"))
        self.assertEqual(lint_deck_quality.lint(deck), [])

class PackagingTests(unittest.TestCase):
    def test_json_metadata_parses(self):
        for path in [
            ROOT/".codex-plugin/plugin.json",
            ROOT/".agents/plugins/marketplace.json",
            ROOT/".claude-plugin/plugin.json",
            ROOT/".claude-plugin/marketplace.json",
            ROOT/"schemas/workspace.schema.json",
            ROOT/"schemas/deck.schema.json",
        ]:
            json.loads(path.read_text(encoding="utf-8"))

    def test_skill_frontmatter_names(self):
        for path in [
            ROOT/"skills/building-chalk-inverse-workspaces/SKILL.md",
            ROOT/"skills/building-chalk-inverse-study-decks/SKILL.md",
        ]:
            text = path.read_text(encoding="utf-8")
            self.assertTrue(text.startswith("---\nname: "))
            self.assertIn("\ndescription: Use when", text)

if __name__ == "__main__":
    unittest.main()
