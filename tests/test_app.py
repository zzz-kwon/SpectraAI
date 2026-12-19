"""Integration smoke tests. All input fixtures are synthetic."""
import unittest
from server import solve


class Workflow(unittest.TestCase):
    def test_mixed(self):
        data = {"multi": """1H NMR (400 MHz, CDCl3)
        4.12 (q, J = 7.1 Hz, 2H), 2.05 (s, 3H), 1.25 (t, J = 7.1 Hz, 3H)
        13C NMR: 170.7, 60.4, 20.8, 14.2
        IR: 1740, 1240
        COSY: 4.12, 1.25
        HSQC: 4.12, 60.4
        HMBC: 4.12, 170.7""", "preview": True}
        peak_text = solve(data)["inputs"]
        request = {"inputs":peak_text, "hrms":"89.0597","adduct":"[M+H]+"}
        result = solve(request)
        self.assertEqual(result["formulas"][0]["formula"],"C4H8O2")
        top = result["candidates"][0]
        self.assertEqual(top["name"], "乙酸乙酯")
        self.assertIn("H–C4–O3–C2", top["assignments"]["HMBC"][0]["note"])
        request["edits"]={top["smiles"]:{"H":{"0":[1]}}}
        revised = solve(request)["candidates"][0]
        self.assertTrue(any(t.startswith("复核") for t in revised["checks"]))
        self.assertEqual(revised["score"],top["score"])

    def test_generated(self):
        top=solve({"formula":"C4H10O","inputs":{"H":"1.25(s,9H), 2.8(br s,1H)","C":"69.3,31.4"}})["candidates"][0]
        self.assertTrue(top["generated"])
        self.assertEqual(top["name"],"叔丁醇")

    def test_no_structure_without_signals(self):
        self.assertFalse(solve({"formula":"C3H6O"})["candidates"])

    def test_mass_without_formula_match(self):
        result=solve({"hrms":"88.77777","inputs":{"H":"1.25,4.12,2.05"}})
        self.assertFalse(result["candidates"])
        self.assertTrue(result["warnings"])

    def test_old_or_invalid_data(self):
        for value in ({"inputs":{"H":[]}},{"inputs":{"C":"1,2,"*500}},
                      {"formula":"C4H9O2","inputs":"H"}, {"hrms":"!43"}):
            with self.assertRaises(ValueError):
                solve(value)
