"""Regression tests for reporting, local OCR, and the frozen evaluation index."""
import hashlib
from pathlib import Path
import unittest

from benchmark.index_cases import build, rows, here
from server import CASES, IMAGES, solve, assess
from ocr import parse_lines, recognize


class AssessmentTest(unittest.TestCase):
    def test_single_spectrum_caution(self):
        for data in [{'IR':'1735, 1200, 2980'}, {'MS':'43, 58, 15'}, {'H':'2.1'}]:
            result = solve({'inputs':data})
            self.assertIn(result['assessment']['level'], ('weak','ambiguous'))
            self.assertTrue(result['candidates'])
        self.assertEqual(solve({'formula':'C12H24'})['assessment']['level'], 'none')

    def test_coverage_and_margin(self):
        result = dict(spectra={'C':[{}, {}, {}]}, candidates=[
            {'score':60,'assignments':{'C':[{},{}]}}, {'score':51}])
        self.assertEqual(assess(result)['level'], 'weak')
        result['candidates'][0]['assignments']['C'].append({})
        result['candidates'][1]['score']=57
        self.assertEqual(assess(result)['level'], 'ambiguous')
        result['candidates'][1]['score']=56
        self.assertEqual(assess(result)['level'], 'candidate')

    def test_screening_only(self):
        s = solve({'inputs':{'IR':'1748, 1225, 2880', 'MS':'43, 61, 70, 88'}})
        self.assertNotEqual(s['assessment']['level'],'candidate')


class WorksheetTest(unittest.TestCase):
    def test_separate_blocks_and_review(self):
        observed = [
            ("1H-NMR 3.40(2H,t),82.3(2H,m)", .1, .12, .02),
            ("13C-NMR 42.5(t),30.8(t)", .1, .14, .02),
            ("4. Next compound", .1, .18, .02),
            ("¹H NMR: 2.11 (s,6H)", .1, .21, .02),
            ("¹H NMR: 2.14 (s,6H)", .1, .23, .02),
            ("13C NMR 160.2", .1, .75, .02),
        ]
        blocks=parse_lines(observed)
        self.assertEqual(len(blocks),4)
        self.assertEqual(set(blocks[0]['inputs']),{'C','H'})
        self.assertIn('82.3', blocks[0]['warnings'][0])
        self.assertIn('82.3', blocks[0]['original'][0])
        self.assertIn('2.3(2H',blocks[0]['inputs']['H'])
        self.assertFalse(blocks[1]['warnings'])

    def test_no_guesses(self):
        self.assertEqual(parse_lines([("C10H12O 99.7 88.9",.2,.8,.03)]),[])
        self.assertRaises(ValueError,recognize,b'not PNG')

    def test_lactam(self):
        s=solve({'multi':'¹H NMR 7.5(1H,s), 3.43(2H,t), 2.06(2H,m), 2.30(2H,m)\n¹³C NMR 21.1(t),30.2(t),42.3(t),179.2(s)'})
        best=s['candidates'][0]
        self.assertEqual(best['formula'],'C4H7NO')
        self.assertEqual(len(best['assignments']['C']),4)


class ReleaseTest(unittest.TestCase):
    def test_viewer_matches_snapshot(self):
        self.assertEqual(build(), CASES)
        self.assertEqual(len(IMAGES),105)
        self.assertEqual(len({r['cas'] for r in CASES}),50)
        audit=[r for r in CASES if r['split']=='audit' and r['kind']=='combined']
        self.assertEqual(len(audit),12)
        self.assertEqual(sum(not r['known'] for r in audit),4)
        for kind, count, wins in [('single',105,40),('combined',44,33)]:
            subset=[r for r in CASES if (r['kind']=='combined')==(kind=='combined')]
            self.assertEqual(len(subset),count)
            self.assertEqual(sum(r['complete'] and r['rank']==1 and not r['tie'] for r in subset),wins)

    def test_local_cache_if_present(self):
        cache=here/'cache'
        if not cache.exists():
            self.skipTest('Raw spectra are not bundled')
        for f in IMAGES:
            self.assertTrue((cache/f).is_file(),f)
            self.assertEqual(Path(f).name,f)
        for r in rows('manifest.csv'):
            if r['sha256']=='unavailable' or r['file']=='78842IR.png':
                continue
            self.assertEqual(hashlib.sha256((cache/r['file']).read_bytes()).hexdigest(),r['sha256'],r['file'])
