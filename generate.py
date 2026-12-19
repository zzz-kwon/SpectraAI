"""Optional CHO tree isomer generator, no network calls or third-party packages.

For a fixed formula enumerate acyclic saturated alcohols/ethers and their
monocarbonyl analogues (also acids & esters). No peroxides, rings, alkenes,
stereochemistry, radicals, formal charges or polycarbonyls. Molecular
equivalence uses rooted-tree signatures, *not* stereochemical equivalence.
Chemical shifts here are hand-built coarse environment guesses. They are
not measured values or predictions from a trained model. General ranges:
https://www2.chemistry.msu.edu/faculty/reusch/OrgPage/nmr.htm
https://webspectra.chem.ucla.edu/irtable.html
"""
from functools import lru_cache
from itertools import permutations
import math
import re

from chem import _score
from patterns import LIBRARY


class Tree:
    """Vertices 0..nc-1 are carbons. Subsequent vertices are oxygens."""
    def __init__(self, nc, edges, elements=None):
        self.nc = nc
        self.edges = tuple(edges)
        self.el = elements or 'C'*nc + 'O'*(len(self.edges)+1-nc)
        self.n = len(self.el)
        self.adj = [[] for _ in self.el]
        for u, v, order in self.edges:
            self.adj[u].append((v,order))
            self.adj[v].append((u,order))
        self.h = [(4 if self.el[i]=='C' else 2) - sum(w for _,w in ns)
                  for i,ns in enumerate(self.adj)]
        self.ids = [self.signature(i) for i in range(self.n)]
        self.key = min(self.ids)

    def signature(self, i, parent=-1):
        words = [str(order)+self.signature(j,i) for j,order in self.adj[i] if j != parent]
        return self.el[i] + '(' + ''.join(sorted(words)) + ')'

    def adjacent(self, i):
        return [j for j, _ in self.adj[i]]

    def add_oxygen(self, order):
        for i in range(self.nc):
            if self.h[i] >= order:
                yield Tree(self.nc, self.edges + ((i,self.n,order),))
        if order == 1:
            for k, (i,j,w) in enumerate(self.edges):
                if i < self.nc and j < self.nc:
                    # Insert O into an existing C–C edge to obtain C–O–C.
                    yield Tree(self.nc, self.edges[:k] + self.edges[k+1:]
                               + ((i,self.n,1),(self.n,j,1)))

    def smiles(self, i, parent=-1):
        tails = [('=' if order==2 else '')+self.smiles(j,i)
                 for j,order in self.adj[i] if j != parent]
        if not tails:
            return self.el[i]
        tails.sort(key=lambda t: (len(t), t))
        return self.el[i] + ''.join('('+t+')' for t in tails[:-1]) + tails[-1]


def _known():
    keys = set()
    for model in LIBRARY:
        el = ''.join(a['el'] for a in model['atoms'])
        bonds = model['bonds']
        if len(bonds)==len(el)-1 and set(el) <= {'C','O'}:
            keys.add(Tree(el.count('C'), [(a-1,b-1,w) for a,b,w in bonds], el).key)
    return keys


KNOWN = _known()

# Readable labels for common enumerated structures. Keys use this module's
# traversal order. Names do not affect generation, filtering or scoring.
COMMON_NAMES = {
    'C=O':'甲醛', 'OCO':'甲二醇', 'O=CO':'甲酸', 'CC(O)O':'1,1-乙二醇',
    'COCO':'甲氧基甲醇', 'O=CCO':'羟基乙醛', 'COC=O':'甲酸甲酯',
    'CC(O)CO':'1,2-丙二醇', 'OCCCO':'1,3-丙二醇', 'COCCO':'2-甲氧基乙醇',
    'COCOC':'二甲氧基甲烷', 'CC(=O)CO':'羟基丙酮', 'CC(O)C=O':'2-羟基丙醛',
    'O=CCCO':'3-羟基丙醛', 'COCC=O':'甲氧基乙醛',
    'CC(C)(C)O':'叔丁醇', 'CC(C)OC':'2-甲氧基丙烷', 'CCC(C)O':'2-丁醇',
    'CCCOC':'1-甲氧基丙烷', 'CC(C)(O)C=O':'2-羟基-2-甲基丙醛',
    'CC(O)C(C)=O':'3-羟基-2-丁酮', 'CC(=O)CCO':'4-羟基-2-丁酮',
    'CCC(=O)CO':'1-羟基-2-丁酮', 'CC(O)CC=O':'3-羟基丁醛',
    'CCC(O)C=O':'2-羟基丁醛', 'O=CC(C)CO':'3-羟基-2-甲基丙醛',
    'COCC(C)=O':'1-甲氧基丙酮', 'CCCOC=O':'甲酸正丙酯',
    'COC(C)C=O':'2-甲氧基丙醛', 'CCOCC=O':'乙氧基乙醛',
    'O=CCCCO':'4-羟基丁醛', 'COCCC=O':'3-甲氧基丙醛',
    'CC(C)(C)CO':'新戊醇', 'CC(C)(C)OC':'甲基叔丁基醚', 'CC(C)(O)CC':'叔戊醇',
    'CC(C)C(C)O':'3-甲基-2-丁醇', 'CC(C)CCO':'异戊醇', 'CC(C)COC':'甲基异丁基醚',
    'CC(C)OCC':'乙基异丙基醚', 'CCC(C)CO':'2-甲基-1-丁醇', 'COC(C)CC':'2-甲氧基丁烷',
    'CCCC(C)O':'2-戊醇', 'CCC(O)CC':'3-戊醇', 'CCCCCO':'正戊醇',
    'CCCCOC':'1-甲氧基丁烷', 'CCCOCC':'1-乙氧基丙烷',
    'CC(C)(C)C=O':'新戊醛', 'CC(C)C(C)=O':'3-甲基-2-丁酮',
    'CC(C)CC=O':'异戊醛', 'CCC(C)C=O':'2-甲基丁醛', 'CCCCC=O':'正戊醛',
    'CCCCC(C)O':'2-己醇', 'CCCC(O)CC':'3-己醇', 'CCCCCCO':'正己醇',
    'CCCOCCC':'二正丙醚', 'CC(C)OC(C)C':'二异丙醚', 'CC(C)(C)C(C)=O':'频哪酮',
    'CCCCC(C)=O':'2-己酮', 'CCCC(=O)CC':'3-己酮', 'CCCCCC=O':'正己醛',
}


@lru_cache(maxsize=6)
def _skeletons(n):
    if n == 1:
        return [Tree(1, ())]
    trees = {}
    for old in _skeletons(n-1):
        for pos, h in enumerate(old.h):
            if h:
                new = Tree(n, old.edges+((pos, n-1, 1),))
                trees[new.key] = new
    return list(trees.values())


def _trees(n, no, dbe):
    trees = _skeletons(n)
    # Add the carbonyl first where applicable. Every remaining oxygen is
    # either a pendant OH or an inserted ether bridge. Contracting the
    # latter back to C–C always recovers a valence-valid alkane tree.
    for order in [2]*dbe + [1]*(no-dbe):
        unique = {t.key:t for old in trees for t in old.add_oxygen(order)}
        trees = [unique[key] for key in sorted(unique)]
    return trees


def _layout(t):
    # Grow from a terminal atom on a longest path; enumerate local angle
    # choices and select an uncluttered, mostly horizontal conformation.
    def depth(i, parent):
        return 1 + max((depth(j,i) for j in t.adjacent(i) if j!=parent), default=0)
    root = max(range(t.n), key=lambda i: (depth(i,-1), i < t.nc))
    order = []
    def visit(i, parent):
        kids = [j for j in t.adjacent(i) if j!=parent]
        if kids:
            order.append((i,kids))
            for j in kids:
                visit(j,i)
    visit(root,-1)
    xy = {root:(0.,0.)}
    angle = {root:0}
    best = [math.inf, None]
    def grow(k):
        if k == len(order):
            xs, ys = zip(*xy.values())
            score = (max(ys)-min(ys)) - .4*(max(xs)-min(xs))
            if score < best[0]:
                best[:] = [score, xy.copy()]
            return
        i, kids = order[k]
        x, y = xy[i]
        turns = [1] if i==root else [-3,0,3] if len(kids)==3 else [-2,2]
        for offsets in permutations(turns, len(kids)):
            valid = True
            for j, a in zip(kids,offsets):
                angle[j] = angle[i]+a
                rad = angle[j]*math.pi/6
                pos = (x+math.cos(rad), y+math.sin(rad))
                if any(math.dist(pos, p) < .83 for p in xy.values()):
                    valid = False
                    break
                xy[j] = pos
            if valid:
                grow(k+1)
            for j in kids:
                xy.pop(j, None)
    grow(0)
    return root,best[1]


def _estimate(t):
    """Choose rough group centres by local environment, with wide windows.
    Includes optional J-independent first-order n+1 approximations only
    when adjacent C–H sites are equivalent. Diastereotopic H are merged.
    """
    oxo = next((a for a,b,w in t.edges if w==2), None)
    is_acyl_o = oxo is not None and sum(j >= t.nc for j in t.adjacent(oxo)) == 2
    is_acid = is_acyl_o and any(t.h[j] for j in t.adjacent(oxo) if j>=t.nc)
    is_aldehyde = oxo is not None and not is_acyl_o and t.h[oxo]
    hydroxyl = any(t.h[j] for j in range(t.nc,t.n))
    if is_acyl_o:
        label, ir = ('羧酸', [1710,3000]) if is_acid else ('酯', [1740,1210])
    elif oxo is not None:
        label, ir = ('醛',[1730,2720]) if is_aldehyde else ('酮',[1715])
        if t.n - t.nc == 2:
            label = ('羟基' if hydroxyl else '醚基') + label
    else:
        label, ir = ('醇', [1060]) if hydroxyl else ('醚', [1110])
        if t.n - t.nc == 2:
            label = ['二醚','醚醇','二醇'][sum(t.h[t.nc:])]
    if hydroxyl and not is_acid:
        ir.append(3350)

    def shifts(i):
        n = t.h[i]
        ns = t.adjacent(i)
        if i >= t.nc:
            return (11.5 if is_acid else 2.4), None
        if i == oxo:
            if is_acyl_o:
                return 8.05, 161 if n else 181 if is_acid else 173
            return 9.75, 202 if n else 209
        oxy = [j for j in ns if j>=t.nc]
        if len(oxy) == 2:  # acetal-like environment
            return 4.65, 98
        if oxy:
            if is_acyl_o and oxo in t.adjacent(oxy[0]):
                return [0,5.,4.12,3.67][n], [81,69,63,52][n]
            if t.h[oxy[0]]:
                return [0,3.85,3.62,3.45][n], [72,68,63,50][n]
            return [0,3.65,3.45,3.33][n], [75,72,69,58][n]
        if oxo in ns:
            if is_acyl_o:
                return [0,2.52,2.32,2.05][n], [42,35,32,21][n]
            return [0,2.55,2.42,2.15][n], [48,43,42,30][n]
        beta_oxy = any(k>=t.nc and j != oxo for j in ns for k in t.adjacent(j))
        if n == 3:
            beta = ns[0]
            if t.h[beta] == 1:
                return (1.18,23) if beta_oxy else (.95,20)
            if t.h[beta] == 0:
                return 1.08,28
            if oxo in t.adjacent(beta):
                return 1.07,9
            return (1.23,16) if beta_oxy else (.92,14)
        if n == 2:
            if beta_oxy:
                return 1.58,30
            if any(oxo in t.adjacent(j) for j in ns):
                return 1.6,19
            return 1.35,23 if any(t.h[j]==3 for j in ns) else 30
        return 1.65,30 if n else 34

    hsites, csites = [], []
    for i, sig in enumerate(t.ids):
        if sig in t.ids[:i]:
            continue
        ids = [j+1 for j, s in enumerate(t.ids) if s == sig]
        h, c = shifts(i)
        if c is not None:
            csites.append(dict(x=c, ids=ids, exchange=False, m='', n=None, scale=8))
        if not t.h[i]:
            continue
        coupled = [j for j in t.adjacent(i) if j<t.nc and t.h[j] and sig != t.ids[j]]
        mult = 'm'
        if len({t.ids[j] for j in coupled}) <= 1:
            mult = {0:'s',1:'d',2:'t',3:'q',6:'sept'}.get(sum(t.h[j] for j in coupled), 'm')
        hsites.append(dict(x=h, ids=ids, exchange=i>=t.nc, m='brs' if i>=t.nc else mult,
                           n=t.h[i]*len(ids), scale=.46))
    return label, hsites, csites, ir


def _build(t, formula, index):
    root, coords = _layout(t)
    name, hsites, csites, ir = _estimate(t)
    atoms = []
    for i, el in enumerate(t.el):
        n = t.h[i]
        label = el+('H' if n else '')+(str(n) if n>1 else '')
        x,y = coords[i]
        atoms.append(dict(id=i+1, el=el, h=n, label=label, x=round(x,4), y=round(y,4)))
    smiles = t.smiles(root)
    return dict(name=COMMON_NAMES.get(smiles, f'{name} · {index:02d}'), atoms=atoms,
                bonds=[[i+1,j+1,w] for i,j,w in t.edges],
                H=hsites, C=csites, IR=ir, formula=formula, smiles=smiles)


@lru_cache(maxsize=24)
def _models(formula):
    match = re.fullmatch(r'C([2-6]?)H([0-9]{0,2})O(2?)', formula)
    if not match:
        return []
    n, h, no = (int(x or 1) for x in match.groups())
    deficiency = 2*n+2-h
    if deficiency not in (0, 2):
        return []
    trees = _trees(n,no,deficiency//2)
    return [_build(t, formula, i) for i,t in enumerate(trees,1) if t.key not in KNOWN]


def expand(data):
    """Up to five *additional* candidates; cross-sort with rank() if desired."""
    formula = data.get('formula') or ''
    formulas = [formula] if formula else [f['formula'] for f in data.get('formulas', [])]
    spectra = data.get('spectra', {})
    if not any(spectra.get(k) for k in ('H','C','HSQC','HMBC','COSY','DEPT135','DEPT90')):
        return []
    rows = []
    for f in formulas:
        for m in _models(f):
            candidate = _score(m, spectra, formula, not formula)
            if not any(candidate['assignments'].values()):
                continue
            candidate['generated'] = True
            candidate['score'] = min(82, round(.85*candidate['score']))
            candidate['support'].insert(0,'由分子式枚举的开链结构，按局部环境粗估峰位。')
            candidate['conflicts'].insert(0,'枚举模型仅供筛查，评分上限 82。未区分立体异构及同一碳上的不等价氢。')
            for matches in candidate['assignments'].values():
                for match in matches:
                    match['note'] = match['note'].replace('参考 δ','粗估 δ')
            rows.append(candidate)
    return sorted(rows, key=lambda c: -c['score'])[:5]
