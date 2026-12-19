import unittest
from collections import Counter

from analysis_core import _formula
from server import solve


class FluorinatedEtherTests(unittest.TestCase):
    def test_split_methine(self):
        s = solve(dict(formula='C4H6ClF3O', frequency='80', inputs={'H':'1.28,6.54,5.96,4.08'}))
        a, b = s['candidates']
        self.assertEqual(s['assessment']['level'], 'ambiguous')
        self.assertEqual(a['score'], b['score'])
        self.assertNotEqual(a['smiles'], b['smiles'])
        for row in [a,b]:
            atoms = row['atoms']
            count = Counter(atom['el'] for atom in atoms)
            count['H'] = sum(atom['h'] for atom in atoms)
            self.assertEqual(count,_formula(row['formula']))
            for atom in atoms:
                valence = sum(w for i,j,w in row['bonds'] if atom['id'] in (i,j))
                self.assertEqual(valence+atom['h'], {'C':4, 'O':2}.get(atom['el'],1))
            mapping={m['peak']:m['atoms'] for m in row['assignments']['H']}
            self.assertEqual(mapping[1],mapping[2])
            self.assertEqual(len(mapping),4)
            self.assertEqual(atoms[mapping[1][0]-1]['h'],1)

    def test_explicit_couplings(self):
        s = solve(dict(formula='C3H4OF3Br', inputs={'H':'6.11 (dt, J=50, 4 Hz, 1H), 3.61 (s, 3H)'}))
        self.assertEqual(len(s['candidates']),2)
        self.assertTrue(all(r.get('haloether') for r in s['candidates']))

    def test_no_assertion_without_support(self):
        for freq,peaks in [('', '6.5,5.8,3.94,1.29'), ('400','6.5,5.8,3.94,1.29'),
                           ('60','6.5(1H),5.8(1H),3.94,1.29'), ('60','6.5,5.8,3.94,1.29(s,3H)')]:
            result = solve(dict(formula='C4H6BrF3O',frequency=freq,inputs={'H':peaks}))
            self.assertFalse(result['candidates'])
