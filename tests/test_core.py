"""Tests for the input grammar and evidence shown in the workbench."""
import json
import unittest
from analysis_core import analyze, split_spectra


REPORT = """¹H NMR (400 MHz, CDCl₃)
δ 4.12 (q, J = 7.1 Hz, 2H),
2.05 (s, 3H),
1.25 (t, J = 7.1 Hz, 3H).
¹³C NMR (100 MHz, CDCl₃)
δ 170.7, 60.4, 20.8, 14.2.
IR (KBr): 1740, 1250 cm⁻¹
DEPT-135: -60.4, +20.8, 14.2(+)
HSQC: 1.25, 14.2
4.12, 60.4
HMBC: 2.05, 170.7
COSY: (4.12, 1.25)
"""


class CoreTests(unittest.TestCase):
    def test_spectra(self):
        data = analyze({"formula": "C₄H₈O₂", "inputs": split_spectra(REPORT)})
        spectra = data["spectra"]
        self.assertEqual(data["formula"], "C4H8O2")
        self.assertAlmostEqual(data["mass"], 88.05243, places=5)
        self.assertEqual(data["dbe"], 1)
        self.assertEqual(data["warnings"], [])
        self.assertEqual(spectra["H"][0], {"x": 4.12, "m": "q", "n": 2, "j": "7.1"})
        self.assertEqual([p["x"] for p in spectra["C"]], [170.7, 60.4, 20.8, 14.2])
        self.assertEqual(spectra["DEPT135"][0], {"sign": "-", "x": 60.4})
        self.assertEqual(spectra["HSQC"][1], {"x": 4.12, "y": 60.4})
        self.assertIn("乙基片段", [s["title"] for s in data["steps"]])
        json.dumps(data, allow_nan=False)

    def test_formula(self):
        self.assertEqual(analyze({"formula": "CH3CH2OH"})["formula"], "C2H6O")
        self.assertEqual(analyze({"formula": "C6H5Cl"})["dbe"], 4)
        self.assertEqual(analyze({"formula": "C6H5Br"})["dbe"], 4)
        self.assertTrue(analyze({"formula": "C2H9"})["warnings"])
        for formula in ("H2O", "C2H5+", "C0H2", "Fe", "(CH3)2CO", "C00001"):
            with self.subTest(formula=formula), self.assertRaises(ValueError):
                analyze({"formula": formula})

    def test_unknown_and_known_hrms(self):
        for mz, adduct in (("88.05243", "M"), ("89.0597", "[M+H]+"),
                           ("87.04515", "[M-H]-"), ("111.04165", "[M+Na]+")):
            data = analyze({"hrms": mz, "adduct": adduct})
            self.assertEqual(data["formulas"][0]["formula"], "C4H8O2")
            self.assertFalse(data["formula"])
            self.assertIsNone(data["mass"])
            self.assertIsNone(data["dbe"])
        self.assertTrue(analyze({"formula": "C4H8O2", "hrms": "87"})["warnings"])
        self.assertTrue(analyze({"hrms": "710.0000"})["warnings"])

    def test_mixed_headers(self):
        data = split_spectra("1H: 2.05 (s, 1H) 13C: 20.8; IR: 1715; MS: m/z 43 (100), 58 (30)")
        self.assertEqual(set(data), {"H", "C", "IR", "MS"})
        self.assertEqual(analyze({"inputs": data})["spectra"]["MS"], [{"x": 43}, {"x": 58}])
        self.assertEqual(split_spectra("氢谱：2, 3；碳谱：50, 40"), {"H": "2, 3", "C": "50, 40"})
        for bad in ("", "2.2, 3", "HRMS: 125.600", "¹H NMR 2.3\n氢谱 3.2",
                    "¹H NMR 2.3\n³¹P NMR: 15", "¹H NMR\nIR: 1720", "¹H NMR: 20.0\nIR: bad"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                split_spectra(bad)

    def test_details(self):
        h = analyze({"inputs": {"H": "δ 7.4–7.2 (m,5H), 3.7 (dd, J=10.2, 1.8 Hz, 1H)\n"
                                          "2.02 (br s, 1H)\n1.25 t 3H 7.1"}})["spectra"]["H"]
        self.assertEqual(h[0]["x"], 7.3)
        self.assertEqual(h[1]["j"], "10.2, 1.8")
        self.assertEqual(h[2]["m"], "brs")
        self.assertEqual(h[3], {"x": 1.25, "m": "t", "n": 3, "j": "7.1"})

    def test_2d_solvent_and_dept_alerts(self):
        result = analyze({"solvent": "CDCl₃", "inputs": {
            "H": "7.26, 1.25", "C": "77.1, 14.2", "HSQC": "4.12,60.4",
            "DEPT90": "120", "DEPT135": "-120", "COSY": "7.26, 7.26",
            "NOESY": "1.25/7.26", "TOCSY": "1.25 ↔ 7.26", "ROESY": "7.26 1.25",
        }})
        for text in ("溶剂", "HSQC", "DEPT90", "对角峰"):
            self.assertIn(text, "".join(result["warnings"]))
        self.assertEqual(result["spectra"]["DEPT135"], [{"x": 120, "sign": "-"}])

    def test_malformed(self):
        for inputs in ({}, {"H": "NaN"}, {"H": "1.0(0H)"}, {"H": "7.2 (m, 2H"},
                       {"IR": "1740, abc"}, {"UV": "50"}, {"H": "1 " * 251},
                       {"H": "400 MHz"}, {"HSQC": "202, 9.9"}, {"COSY": "1.23"},
                       {"H": "<b>3</b>"}, {"N": "30"}):
            with self.subTest(inputs=inputs), self.assertRaises(ValueError):
                analyze({"inputs": inputs})

    def test_frequency_and_missing_oxygen(self):
        result = analyze({"frequency": "400", "formula": "C4H8", "inputs": {
            "H": "4.12, q, 2, 7.1", "IR": "1740", "C": "170.7",
        }})
        self.assertIn("0.0177", " ".join(x["body"] for x in result["steps"]))
        self.assertIn("不含氧", " ".join(result["warnings"]))
        self.assertNotIn("羰基交叉核对", [x["title"] for x in result["steps"]])
        with self.assertRaises(ValueError):
            analyze({"frequency": "0", "inputs": {"H": "3.4"}})

    def test_max_peaks(self):
        self.assertEqual(len(analyze({"inputs": {"H": "1 " * 250}})["spectra"]["H"]), 250)


if __name__ == "__main__":
    unittest.main()
