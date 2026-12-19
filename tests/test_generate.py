import math
import unittest

from generate import expand, _models, _skeletons, _trees, KNOWN, Tree
from chem import rank


class TestGenerator(unittest.TestCase):
    def test_small_tree_counts(self):
        self.assertEqual([len(_skeletons(i)) for i in range(1,7)], [1,1,1,2,3,5])
        # C4H10O: four alcohols and three ethers; three are curated.
        self.assertEqual(len(_trees(4,1,0)), 7)
        self.assertEqual(len(_models('C4H10O')), 4)
        # C3H6O in the acyclic monocarbonyl subset is exhaustively curated.
        self.assertEqual(len(_trees(3,1,1)), 2)
        self.assertFalse(_models('C3H6O'))

    def test_formula_scope(self):
        for formula in ['C7H16O','C4H10','C5H8O','C3H5N','C2H6O3','C6H12','C4H4O2']:
            self.assertFalse(_models(formula))
        self.assertFalse(expand(dict(formula='C4H10O',spectra={'IR':[{'x':3300}]})))
        self.assertFalse(expand(dict(spectra={'H':[{'x':1.25}]})))

    def test_all_generated_models(self):
        keys = set()
        for n in range(1, 7):
            for o in (1,2):
                for dbe in (0,1):
                    nh = 2*n + 2 - 2*dbe
                    formula = ('C' + (str(n) if n>1 else '') + 'H' + str(nh)
                               + 'O' + ('2' if o==2 else ''))
                    for model in _models(formula):
                        atoms = model['atoms']
                        edges = [(a-1,b-1,w) for a,b,w in model['bonds']]
                        tree = Tree(n, edges)
                        self.assertNotIn(tree.key, keys | KNOWN)
                        keys.add(tree.key)
                        self.assertEqual(sum(tree.h), nh)
                        self.assertTrue(all(h >= 0 for h in tree.h))
                        self.assertEqual(sum(s['n'] for s in model['H']), nh)
                        self.assertEqual(sum(len(s['ids']) for s in model['C']), n)
                        self.assertEqual(len(atoms), n+o)
                        self.assertEqual(model['smiles'].count('='), dbe)
                        self.assertEqual(model['smiles'].count('C'), n)
                        self.assertEqual(model['smiles'].count('O'), o)
                        self.assertTrue(all(a < n or b < n for a,b,w in edges))
                        coords = [(a['x'], a['y']) for a in atoms]
                        for i,p in enumerate(coords):
                            for q in coords[i+1:]:
                                self.assertGreater(math.dist(p,q), .82)
        self.assertGreater(len(keys), 400)

    def test_tert_butanol(self):
        data = dict(formula='C4H10O', spectra={
            'H':[dict(x=1.25,m='s',n=9),dict(x=2.8,m='brs',n=1)],
            'C':[dict(x=69.3),dict(x=31.4)]})
        rows = expand(data)
        self.assertEqual(rows[0]['smiles'], 'CC(C)(C)O')
        self.assertGreater(rows[0]['score'], rank(data)[0]['score'])
        self.assertEqual(len(rows[0]['assignments']['H'][0]['atoms']), 3)
        self.assertTrue(rows[0]['generated'])
        self.assertLessEqual(rows[0]['score'], 82)

    def test_pivaldehyde_from_inferred_formula(self):
        data = dict(formulas=[dict(formula='C5H10O')], spectra={
            'H':[dict(x=9.45,m='s',n=1),dict(x=1.08,m='s',n=9)],
            'C':[dict(x=204),dict(x=43),dict(x=24)]})
        rows = expand(data)
        self.assertEqual(rows[0]['smiles'], 'CC(C)(C)C=O')
        self.assertLessEqual(len(rows),5)
