import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/building-chalk-inverse-workspaces"
sys.path.insert(0, str(SKILL / "scripts"))
import chalk_workspace as chalk


def recipe(*blocks):
    return {"title": "Final", "boards": [{"name": "Practice", "blocks": list(blocks)}]}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


class LayoutTests(unittest.TestCase):
    def test_examples_match_builder_for_every_tab(self):
        pairs = {"workspace-calc-final": "calculus-final", "workspace-nh4cl": "nh4cl-enthalpy"}
        for src, name in pairs.items():
            with self.subTest(workspace=name):
                doc = read(ROOT / f"examples/workspaces/{name}.json")
                expected = chalk.build(read(ROOT / f"examples/recipes/{src}.json"))
                self.assertEqual(chalk.validate(doc, generated=True), [])
                self.assertTrue(doc.pop("updatedAt"))
                expected.pop("updatedAt")
                self.assertEqual(doc, expected)

    def test_text_is_escaped_math_is_editable_and_answers_start_hidden(self):
        blocks = [
            {"kind": "heading", "level": 1, "text": "A & B"},
            {"kind": "text", "text": "<img src=x>"},
            {"kind": "math", "rows": ["x<3", ""], "labels": ["Given", ""]},
            {"kind": "hint", "text": "Try x < 0."},
            {"kind": "next_step", "latex": "x=-1"},
            {"kind": "explanation", "rows": ["y=x", "y=-1"]},
            {"kind": "answer", "text": "One example", "latex": "x=-1"},
        ]
        html = chalk.build(recipe(*blocks))["tabs"][0]["html"]
        root = ET.fromstring("<root>" + html + "</root>")
        self.assertEqual(root[0].get("class"), "board-object text-box")
        self.assertEqual(root.find(".//h2").text, "A & B")
        self.assertEqual(root.find(".//p").text, "<img src=x>")
        self.assertNotIn("<img", html)
        self.assertEqual(root[1].get("class"), "inline-math floating")
        self.assertEqual(root[1][0].get("data-latex"), r"\displaylines{x<3\\ }")
        self.assertEqual(json.loads(root[1].get("data-line-labels")), ["Given", ""])
        self.assertEqual([r.get("data-guide-kind") for r in root[2:]], ["Hint", "Next step", "Explanation", "Answer"])
        for reveal in root[2:]:
            self.assertEqual(reveal.get("data-revealed"), "false")
            self.assertIn("hidden", reveal[0].attrib)

    def test_board_height_expands_and_rounds_or_fails_before_clipping(self):
        item = {"kind": "math", "latex": r"\int_0^1 x\,dx"}
        doc = chalk.build(recipe(item, {"kind": "spacer", "height": 701}, item))
        height = doc["tabs"][0]["height"]
        self.assertGreater(height, 701)
        self.assertEqual(height % 8, 0)
        data = recipe(item)
        data["boards"][0]["height"] = 529
        self.assertEqual(chalk.build(data)["tabs"][0]["height"], 536)
        with self.assertRaisesRegex(ValueError, "Split"):
            chalk.build(recipe(item, {"kind": "spacer", "height": 52800}))

    def test_desktop_layout_only_changes_spacing(self):
        data = recipe({"kind": "text", "text": "A longer explanation. " * 28}, {"kind": "math", "latex": "x"})
        normal = chalk.build(data)["tabs"][0]
        compact = chalk.build(dict(data, layout="desktop"))["tabs"][0]
        self.assertGreater(normal["height"], compact["height"])
        self.assertEqual(normal["id"], compact["id"])
        with self.assertRaisesRegex(ValueError, "layout"):
            chalk.build(dict(data, layout="unknown"))

    def test_catches_overlap_migration_and_exposed_answer(self):
        doc = chalk.build(recipe({"kind": "math", "latex": "x"}, {"kind": "answer", "text": "42"}))
        tab = doc["tabs"][0]
        original = tab["html"]
        for invalid in [
            original.replace("top:104px", "top:24px"), original.replace('data-revealed="false"', 'data-revealed="true"'),
            "<h3>Legacy page</h3><p>Looks fine in an envelope test</p>", "<div>", "",
        ]:
            with self.subTest(html=invalid):
                tab["html"] = invalid
                self.assertEqual(chalk.validate(doc), [])
                self.assertTrue(chalk.validate(doc, generated=True))

    def test_unsafe_or_mistyped_recipes_get_located_errors(self):
        for block in [
            {"kind": "math", "latex": "\frac{1}{2}"},  # literal form feed from a single JSON backslash
            {"kind": "math", "latex": "\tan x"},
            {"kind": "math", "latex": r"\href{https://example.org}{x}"},
            {"kind": "math", "latex": r"\newcommand{\x}{1}"},
            {"kind": "math", "latex": r"\frac{1}{2"},
            {"kind": "math", "latex": "$x$"},
            {"kind": "math", "latex": "y", "rows": ["x"]},
            {"kind": "math", "rows": ["", "x"]},
            {"kind": "math", "rows": ["x", ""], "labels": ["Given"]},
            {"kind": "math", "latex": "x", "labels": ["Made up"]},
            {"kind": "hint"}, {"kind": "bullet", "items": []},
            {"kind": "text", "text": "Good", "html": "Bad"},
            {"kind": "html", "value": "<script>"},
        ]:
            with self.subTest(block=block), self.assertRaisesRegex(ValueError, r"boards\[0\] blocks\[0\]"):
                chalk.build(recipe(block))

    def test_metadata_and_js_lengths(self):
        data = recipe({"kind": "text", "text": "Test"})
        board = data["boards"][0]
        board["name"] = "🟩" * 15
        doc = chalk.build(data)
        board["name"] += "x"
        with self.assertRaisesRegex(ValueError, "UTF-16"):
            chalk.build(data)
        board["name"] = "A"
        data["boards"] = [dict(board, id="repeat")] * 2
        with self.assertRaisesRegex(ValueError, "duplicated"):
            chalk.build(data)
        for broken in [dict(doc, title="x" * 121), dict(doc, activeTabId=[]),
                       dict(doc, tabs=[dict(doc["tabs"][0], height=528.5)]),
                       dict(doc, tags=["🟦" * 16]), dict(doc, tabs=[board] * 101)]:
            self.assertTrue(chalk.validate(broken))
        self.assertIn("recipe", chalk.validate(data)[0])

    def test_encoded_size_checked_before_writing(self):
        data = recipe({"kind": "text", "text": "Δ" * 300})
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "practice.json"
            chalk.save(data, path)
            length = len(path.read_text(encoding="utf-8"))
            self.assertGreater(path.stat().st_size, length)
            path.write_text("original", encoding="utf-8")
            with patch.object(chalk, "MAX_SIZE", length), self.assertRaisesRegex(ValueError, "64 MiB"):
                chalk.save(data, path)
            self.assertEqual(path.read_text(encoding="utf-8"), "original")


class StandaloneTests(unittest.TestCase):
    def test_skill_script_runs_without_repository_or_site_packages(self):
        with tempfile.TemporaryDirectory() as tmp:
            tool = Path(shutil.copy(SKILL / "scripts/chalk_workspace.py", tmp))
            src = ROOT / "examples/recipes/workspace-calc-final.json"
            output = Path(tmp) / "my practice.json"
            cmd = [sys.executable, "-I", "-S", tool]
            for args in [["build", src, output], ["validate", output, "--generated"]]:
                result = subprocess.run(cmd + args, cwd=tmp, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(len(read(output)["tabs"]), 4)
            bad = subprocess.run(cmd + ["validate", src], cwd=tmp, capture_output=True, text=True)
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn("recipe", bad.stderr)
            attach = tool.with_suffix(".txt")
            tool.rename(attach)
            tutor = runpy.run_path(str(attach))
            tutor["save"](recipe({"kind": "math", "rows": [r"\sin x", ""]}), output)
            self.assertEqual(chalk.validate(read(output), generated=True), [])

    def test_recipe_schema_and_plugin_packaging(self):
        schema = read(ROOT / "schemas/workspace-recipe.schema.json")
        kinds = [s["properties"]["kind"] for s in schema["$defs"]["block"]["oneOf"]]
        self.assertEqual({k for s in kinds for k in s.get("enum", [s.get("const")])}, set(chalk.FIELDS))
        manifest = read(ROOT / ".codex-plugin/plugin.json")
        self.assertEqual(manifest["version"], read(ROOT / ".claude-plugin/plugin.json")["version"])
        source = read(ROOT / ".agents/plugins/marketplace.json")["plugins"][0]["source"]
        self.assertEqual((ROOT / source["path"] / manifest["skills"]).resolve(), SKILL.parent)
