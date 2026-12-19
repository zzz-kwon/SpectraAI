"""Deterministic model and ranking checks, not external accuracy validation."""
import unittest
from chem import LIBRARY, rank, _assignment


def peaks(*xs):
    return [dict(x=x) for x in xs]


class TestChem(unittest.TestCase):
    def test_reference_integrity(self):
        self.assertGreaterEqual(len(LIBRARY), 40)
        for mol in LIBRARY:
            for a in mol['atoms']:
                self.assertGreaterEqual(a['h'], 0)
            for kind in ('H', 'C'):
                ids = [i for site in mol[kind] for i in site['ids']]
                self.assertEqual(sorted(ids), [a['id'] for a in mol['atoms']
                                 if (a['h'] if kind == 'H' else a['el'] == 'C')])
            # A self-test for wiring regressions, NOT a benchmark.
            out = rank(dict(spectra={k:mol[k] for k in ('H','C')}))
            self.assertEqual(out[0]['name'], mol['name'])
            self.assertLessEqual(len(out), 5)
            self.assertTrue(all(0 <= a['score'] <= 100 for a in out))

    def test_assignment_is_one_to_one_and_global(self):
        self.assertEqual(set(_assignment([[.8, .7], [.75, 0]])), {(1,0), (0,1)})
        self.assertEqual(_assignment([[0], [.5], [.9]]), [(2,0)])

    def test_ethyl_acetate_with_permutation_and_offsets(self):
        spectra = dict(
            H=[dict(x=1.26, n=3, m='t'),dict(x=2.04,n=3,m='s'),dict(x=4.1,n=2,m='q')],
            C=peaks(14, 171.2, 20.5, 60.3), IR=peaks(1742),
            DEPT135=[dict(x=60.3,sign='-'),dict(x=14,sign='+')],
            HSQC=[dict(x=4.10,y=60.3)], COSY=[dict(x=4.1,y=1.26)],
            HMBC=[dict(x=2.04,y=171.2),dict(x=4.10,y=171.2)])
        result = rank(dict(formula='C4H8O2', spectra=spectra))
        best = result[0]
        self.assertEqual(best['name'], '乙酸乙酯')
        self.assertTrue(all(c['formula']=='C4H8O2' for c in result))
        self.assertFalse(best['conflicts'])
        mapped = best['assignments']
        self.assertEqual([a['atoms'] for a in mapped['H']], [[5],[1],[4]])
        self.assertEqual(mapped['HSQC'][0]['atoms'], [4])
        self.assertEqual(mapped['COSY'][0]['atoms'], [4,5])
        self.assertEqual(mapped['HMBC'][1]['atoms'], [2,4])
        self.assertIn('H–C4–O3–C2', mapped['HMBC'][1]['note'])
        self.assertEqual(mapped['DEPT135'][0]['atoms'], [4])

    def test_diagonal_is_not_a_cosy_constraint(self):
        self.assertFalse(rank(dict(spectra=dict(COSY=[dict(x=7.36,y=7.36)]))))

    def test_unknown_formula_merged_aromatic(self):
        s = dict(H=[dict(x=7.21,m='m',n=5),dict(x=2.35,m='s',n=3)])
        best = rank(dict(spectra=s))[0]
        self.assertEqual(best['name'], '甲苯')
        self.assertLess(best['score'], 70)

    def test_wrong_phase(self):
        s = dict(DEPT135=[dict(x=60.4,sign='+')])
        c = next(c for c in rank(dict(formula='C4H8O2', spectra=s)) if c['name']=='乙酸乙酯')
        self.assertFalse(c['assignments']['DEPT135'])
        self.assertTrue(c['conflicts'])

    def test_no_unfounded_hits(self):
        self.assertFalse(rank({}))
        self.assertFalse(rank(dict(formula='C50H96',spectra={'H':peaks(1.2)})))
        self.assertFalse(rank(dict(spectra={'IR':peaks(1740)})))
        self.assertFalse(rank(dict(spectra={'H':peaks(19,20)})))

    def test_mass_constraint(self):
        result = rank(dict(formulas=[dict(formula='C3H6O')],spectra=dict(H=peaks(2.18))))
        self.assertEqual(result[0]['name'],'丙酮')
        self.assertTrue(all(c['formula']=='C3H6O' for c in result))
