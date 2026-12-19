import copy
import unittest

from analysis_core import analyze
from chem import rank
from generate import expand
from verify_manual import verify_edits


class TestManualChecks(unittest.TestCase):
    def setUp(self):
        self.result = analyze(dict(formula='C4H8O2', inputs=dict(
            H='4.12(q,2H), 2.05(s,3H), 1.25(t,3H)', C='170.7,60.4,20.8,14.2',
            DEPT135='-60.4,+20.8,+14.2', HSQC='4.12,60.4', HMBC='4.12,170.7',
            COSY='4.12,1.25', NOESY='4.12,1.25', IR='1740')))
        self.candidate = rank(self.result)[0]

    def check(self, edits):
        return verify_edits(self.result, self.candidate, edits)

    def test_no_mutations(self):
        original = copy.deepcopy(self.candidate)
        self.assertEqual(self.check({}), [])
        edits = {'H':{'0':[4]}}
        lines = self.check(edits)
        self.assertTrue(any(line.startswith('通过 · HSQC') for line in lines))
        self.assertFalse(any(line.startswith('复核') for line in lines))
        self.assertEqual(self.candidate,original)
        self.assertEqual(edits, {'H':{'0':[4]}})

    def test_atom_and_integration_check(self):
        lines = self.check({'H':{'0':[1]},'C':{'0':[6]}})
        self.assertIn('积分为 2H',lines[0])
        self.assertIn('同时归入',lines[0])
        self.assertIn('不是碳原子',lines[1])
        self.assertTrue(any(line.startswith('复核 · COSY') for line in lines))
        self.assertTrue(any(line.startswith('复核 · HSQC') for line in lines))
        self.assertIn('未直接连接氢',self.check({'H':{'0':[2]}})[0])

    def test_phase_and_clear(self):
        self.assertIn('负峰对应 CH₂',self.check({'DEPT135':{'0':[1]}})[0])
        self.assertTrue(self.check({'DEPT135':{'0':[4]}})[0].startswith('通过'))
        self.assertIn('已取消归属',self.check({'C':{'0':[]}})[0])
        self.assertIn('仅记录标注',self.check({'IR':{'0':[3]}})[0])

    def test_crosspeak_endpoints(self):
        for kind, ids in [('HSQC',[4]),('HMBC',[4,2]),('COSY',[5,4])]:
            self.assertTrue(self.check({kind:{'0':ids}})[0].startswith('通过'))
            self.assertTrue(self.check({kind:{'0':[6]}})[0].startswith('复核'))
        self.assertIn('未验证空间距离',self.check({'NOESY':{'0':[4,5]}})[0])
        self.assertTrue(self.check({'HMBC':{'0':[4,2,3]}})[0].startswith('复核'))

    def test_generated_structure(self):
        result = analyze(dict(formula='C4H10O',inputs=dict(H='1.25(s,9H),2.8(brs,1H)',C='69.3,31.4')))
        c = expand(result)[0]
        labels = [a['id'] for a in c['atoms'] if a['h']==3]
        lines = verify_edits(result,c,{'H':{'0':labels}})
        self.assertIn('共连 9H',lines[0])
        self.assertTrue(lines[0].startswith('通过'))

    def test_invalid_edits(self):
        for edits in [None, [], {'X':{}}, {'H':[]}, {'H':{'-1':[1]}}, {'C':{'4':[1]}},
                      {'C':{'1':[1,1]}}, {'H':{'1':[77]}}, {'H':{'0':[True]}},
                      {'H':{'0':['3']}}, {'H':{'0':{}}}]:
            with self.assertRaises(ValueError):
                self.check(edits)
