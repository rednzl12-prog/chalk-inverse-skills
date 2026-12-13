import json
import re
from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/building-chalk-inverse-workspaces/scripts"))
import chalk_workspace as chalk

GRAPH = {"kind": "graph", "id": "curve", "plots": ["x^2", "2*x"], "x": [-3, 3], "y": [-4, 9]}
LIVE = {"kind": "table", "graph": "curve", "from": -1, "to": 1, "step": 0.5}
TABLE = {"kind": "table", "id": "samples", "headers": ["t", "s"], "rows": [[0, "0.00"], [1, None], [2, 4]]}
SERIES = {"table": "samples", "x": "t", "y": "s", "connected": True}
SLIDER = {"name": "a", "min": -3, "max": 3, "value": 1, "step": 0.5}


def build(*blocks):
    return chalk.build({"boards": [{"blocks": list(blocks)}]})


def objects(doc):
    return ET.fromstring("<root>" + doc["tabs"][0]["html"] + "</root>")


def configs(*blocks):
    return [json.loads(node.get("data-config")) for node in objects(build(*blocks))]


class GraphAndTableTests(unittest.TestCase):
    def test_documented_native_blocks_build(self):
        reference = ROOT / "skills/building-chalk-inverse-workspaces/references/workspace-format.md"
        section = reference.read_text(encoding="utf-8").split("## Graphs and tables")[1]
        examples = re.findall(r"```json\n(.*?)\n```", section, re.S)
        self.assertEqual(len(examples), 3)
        for example in examples:
            blocks = json.loads(example)
            build(*(blocks if isinstance(blocks, list) else [blocks]))

    def test_fixture_and_cross_board_isolation(self):
        data = json.loads((ROOT / "tests/fixtures/cards.json").read_text(encoding="utf-8"))
        self.assertEqual(chalk.validate(chalk.build(data), generated=True), [])
        with self.assertRaisesRegex(ValueError, "same board"):
            chalk.build({"boards": [{"blocks": [GRAPH]}, {"blocks": [LIVE]}]})

    def test_native_link_and_curve_identity(self):
        doc = build(GRAPH, LIVE)
        graph, table = objects(doc)
        for node, kind in zip((graph, table), ("graph", "table")):
            self.assertEqual(node.tag, "span")
            self.assertEqual(node.get("class"), "board-object")
            self.assertEqual(node.get("data-kind"), kind)
            self.assertEqual(node[0].get("class"), "object-body")
        g, t = configs(GRAPH, LIVE)
        self.assertEqual(t["sourceMode"], "live")
        self.assertEqual(t["sourceGraphId"], graph.get("data-object-id"))
        self.assertEqual(t["headers"], ["x", "f(x)", "g(x)"])
        self.assertEqual(t["plots"], g["plots"])
        self.assertEqual(len({p["curveId"] for p in g["plots"]}), 2)
        self.assertEqual(t["rows"], [])  # Chalk evaluates the graph on import.
        self.assertEqual(chalk.validate(doc, generated=True), [])

    def test_series_preserves_source_display_and_missing_observation(self):
        table, graph = configs(TABLE, {"kind": "graph", "series": [SERIES]})
        series = graph["dataSeries"][0]
        self.assertEqual(series["points"], [[0, 0], [1, None], [2, 4]])
        self.assertEqual(series["source"]["columnIds"], table["columnIds"])
        self.assertEqual(series["source"]["tableId"], "samples")
        self.assertTrue(series["connected"])
        self.assertEqual(series["rawRows"], [["0", "0.00"], ["1", ""], ["2", "4"]])
        self.assertLess(graph["ymin"], 0)
        self.assertGreater(graph["ymax"], 4)

    def test_ranges_names_domains_and_modes(self):
        graph, = configs(dict(GRAPH, plots=[{"name": "h", "expr": "a*x", "domain": {"min": 0, "minClosed": False}}],
                              parameters=[SLIDER], xLabel="time", yLabel="distance", equalAxes=True))
        self.assertEqual(graph["plots"][0]["functionName"], "h")
        self.assertEqual(graph["plots"][0]["domain"]["min"], "0")
        self.assertFalse(graph["plots"][0]["domain"]["minClosed"])
        self.assertEqual(graph["parameters"][0]["value"], 1)
        self.assertEqual(graph["xmin"], -3)
        self.assertTrue(graph["equalAxes"])
        polar, = configs({"kind": "graph", "mode": "polar", "plots": ["2*cos(3*t)"]})
        self.assertEqual(polar["mode"], "polar")
        param, = configs({"kind": "graph", "mode": "parametric", "plots": [{"x": "cos(t)", "y": "sin(t)"}],
                          "t": [0, 3.14]})
        self.assertEqual(param["plots"][0]["yExpr"], "sin(t)")
        self.assertEqual(param["tmax"], 3.14)

    def test_values_escape_as_data(self):
        dangerous = '<img src=x onerror="x()"> & 💡'
        doc = build(dict(TABLE, rows=[[dangerous, 2]]))
        self.assertNotIn("<img", doc["tabs"][0]["html"])
        self.assertEqual(json.loads(objects(doc)[0].get("data-config"))["rows"][0][0], dangerous)

    def test_decimal_grid_and_limits(self):
        for start, end, step in [(0, 19.9, 0.1), (1, -1, -0.25), (5, 5, 1)]:
            build(GRAPH, dict(LIVE, **{"from": start, "to": end, "step": step}))
        for start, end, step in [(0, 20, 0.1), (1, -1, 0.5), (0, 1, 0), (1, 1.0000000000000002, 1e-17)]:
            with self.subTest(grid=(start, end, step)), self.assertRaises(ValueError):
                build(GRAPH, dict(LIVE, **{"from": start, "to": end, "step": step}))

    def test_invalid_or_ambiguous_inputs(self):
        for bad in [
            dict(GRAPH, x=[2, 1]), dict(GRAPH, y=[-1, float("inf")]), dict(GRAPH, plots=[]),
            dict(GRAPH, plots=["x"] * 201), dict(GRAPH, plots=[r"\href{a}{x}"]),
            dict(GRAPH, plots=["x" * 501]), dict(GRAPH, plots=[{"name": "x", "expr": "1"}]),
            dict(GRAPH, plots=[{"name": "f", "expr": "x"}, {"name": "f", "expr": "x^2"}]),
            dict(GRAPH, parameters=[dict(SLIDER, step=0)]), dict(GRAPH, parameters=[SLIDER, SLIDER]),
            dict(GRAPH, parameters=[dict(SLIDER, value=8)]), dict(GRAPH, mode="parametric"),
            dict(GRAPH, config={}), dict(GRAPH, plots=[{"expr": "x", "domain": {"min": 1, "max": 0}}]),
            dict(TABLE, headers=["x", "x"]), dict(TABLE, headers=["h"] * 13), dict(TABLE, rows=[[1]]),
            dict(TABLE, rows=[[1, True]]), dict(TABLE, rows=[[1, float("nan")]]),
            dict(TABLE, rows=[[1, "x" * 1001]]), dict(TABLE, rows=[[0, 1]] * 2001),
        ]:
            with self.subTest(block=bad["kind"]), self.assertRaisesRegex(ValueError, r"blocks\[0\]"):
                build(bad)

    def test_link_refusals(self):
        for blocks in [
            (LIVE,), (GRAPH, GRAPH), (GRAPH, dict(LIVE, rows=[])),
            (dict(GRAPH, parameters=[SLIDER]), LIVE), (dict(GRAPH, plots=["x=1"]), LIVE),
            (dict(GRAPH, plots=["x"] * 12), LIVE), (dict(GRAPH, mode="polar"), LIVE),
            (TABLE, {"kind": "graph", "series": [dict(SERIES, x="q")]}),
            (TABLE, {"kind": "graph", "series": [dict(SERIES, x="s")]}),
            (dict(TABLE, rows=[[1, ""]]), {"kind": "graph", "series": [SERIES]}),
        ]:
            with self.subTest(count=len(blocks)), self.assertRaises(ValueError):
                build(*blocks)

    def test_validator_catches_damaged_configs_and_links(self):
        doc = build(GRAPH, LIVE)
        tab = doc["tabs"][0]
        original = tab["html"]
        for broken in [
            original.replace('data-object-id="curve"', 'data-object-id="other"'),
            original.replace("data-config=", "lost-config=", 1),
            original.replace("x^2", "x^3", 1),
            original.replace("data-kind=\"graph\"", "data-kind=\"tool\""),
        ]:
            self.assertNotEqual(original, broken)
            tab["html"] = broken
            self.assertTrue(chalk.validate(doc, generated=True))
