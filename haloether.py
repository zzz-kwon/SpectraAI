"""Tentative methyl/ethyl haloether fragment enumeration for 1H NMR.

For R-O-C(X)(Y)-C(U)(V)(W) distribute four halogens and one H. Only a
single geminal F is compatible with the proposed large doublet. Individual
line positions are retained and mapped to the same methine carbon. This
is a hypothesis, not a measured spectrum or an exhaustive isomer search.
For examples of 2J(H,F) and 3J(H,F) see the discussion of H-F couplings:
https://lac.dicp.ac.cn/1216.pdf
"""
from collections import Counter
from itertools import combinations
from analysis_core import _formula, _norm
from chem import _score


def _sites(halogens):
    # The oxy-substituted carbon has two free valences, the terminal has three.
    slots = ['H'] + halogens
    for left in sorted(set(tuple(sorted(v)) for v in combinations(slots, 2))):
        right = tuple(sorted((Counter(slots)-Counter(left)).elements()))
        hydrogen_side = left if 'H' in left else right
        if hydrogen_side.count('F') == 1:
            yield left, right


def _model(formula, ethyl, left, right):
    atoms, bonds = [], []
    def append(el, h, x, y, parent=None):
        idx = len(atoms)+1
        label = el + ('H' if h else '') + (str(h) if h>1 else '')
        atoms.append(dict(id=idx, el=el, h=h, label=label, x=x, y=y))
        if parent:
            bonds.append([parent,idx,1])
        return idx
    start = append('C',3,-3,.45) if ethyl else None
    anchor = append('C',2 if ethyl else 3,-2,0,start)
    oxygen = append('O',0,-1,.45,anchor)
    first = append('C',int('H' in left),0,0,oxygen)
    last = append('C',int('H' in right),1.25,0,first)
    methine = first if 'H' in left else last
    for i,group,coords in [(first,left,[(0,1.1),(0,-1.1)]),
                           (last,right,[(1.5,1.1),(1.5,-1.1),(2.35,0)])]:
        for el,(x,y) in zip((a for a in group if a!='H'),coords):
            append(el,0,x,y,i)
    def smiles_part(group, terminal=False):
        attached = [el for el in group if el!='H']
        tail = attached.pop(0) if terminal else ''
        return 'C'+''.join('('+el+')' for el in attached)+tail
    def label_part(group):
        return 'C'+''.join(el+(str(group.count(el)) if group.count(el)>1 else '')
                          for el in ('H','F','Cl','Br') if el in group)
    name=('CH₃CH₂O' if ethyl else 'CH₃O')+'–'+label_part(left)+'–'+label_part(right)
    name=name.translate(str.maketrans('23','₂₃'))
    smiles=('CCO' if ethyl else 'CO')+smiles_part(left)+smiles_part(right, terminal=True)
    def ref(atom,x,m,scale):
        return dict(ids=[atom], x=x, m=m, scale=scale, n=atoms[atom-1]['h'], exchange=False)
    refs=[ref(methine,6.0,'m',1.1), ref(anchor,3.9 if ethyl else 3.6,'q' if ethyl else 's',.5)]
    if ethyl:
        refs.append(ref(start,1.25,'t',.32))
    return dict(atoms=atoms,bonds=bonds,smiles=smiles,name=name,formula=formula,H=refs,C=[],IR=[])


def propose(result, frequency):
    """Only try coupling hypotheses on a saturated formula and compatible 1H input."""
    frequency = _norm(frequency)
    if not result['formula'] or set(result['spectra']) != {'H'} or result['dbe']!=0:
        return []
    elements = _formula(result['formula'])
    if (set(elements)-{'C','H','F','Cl','Br','O'} or elements.get('O')!=1
            or elements['C'] not in (3,4) or not elements.get('F')):
        return []
    halogens = [a for a in ('F','Cl','Br') for _ in range(elements.get(a,0))]
    if len(halogens)!=4:
        return []
    ethyl = elements['C']==4
    peaks = result['spectra']['H']
    ordered = sorted(range(len(peaks)), key=lambda i: -peaks[i]['x'])
    n = 2 if ethyl else 1
    if len(peaks) not in (n+1,n+2):
        return []
    high, alkyl = ordered[:-n],ordered[-n:]
    if not all(4.7<=peaks[i]['x']<=8.0 for i in high):
        return []
    if not 3.1<=peaks[alkyl[0]]['x']<=4.65 or (ethyl and not .7<=peaks[alkyl[1]]['x']<=1.85):
        return []
    if ethyl and (peaks[alkyl[0]].get('m') not in (None,'q','m') or
                  peaks[alkyl[1]].get('m') not in (None,'t','m')):
        return []
    if any(abs(peaks[i].get('n',count)-count)>.25 for i,count in zip(alkyl,[2,3] if ethyl else [3])):
        return []
    if sum(peaks[i].get('n',0) for i in high)>1.25:
        return []
    x = sum(peaks[i]['x'] for i in high)/len(high)
    if len(high)==2:
        if not frequency:
            return []
        j = (peaks[high[0]]['x']-peaks[high[1]]['x'])*float(frequency)
        explanation = f"δ {peaks[high[0]]['x']:g} 与 {peaks[high[1]]['x']:g} 两簇中心间隔约 {j:.1f} Hz，可能来自同一个氢。"
    else:
        p = peaks[high[0]]
        if not p.get('m','').startswith('d') or not p.get('j'):
            return []
        j = max(float(v) for v in str(p['j']).split(','))
        explanation = f"该峰标注的较大偶合常数为 {j:g} Hz。"
    if not 35<=j<=85:
        return []
    fragment = '乙氧基' if ethyl else '甲氧基'
    result['steps'].insert(1,dict(title='检验氢氟偶合假设',body=explanation+
        f"若把 δ {x:.2f} 视为受同碳氟偶合的 1H，其余位移与{fragment}相符。请核对积分及裂分。"))
    result['warnings'].append('仅枚举与该假设相符的四卤代乙基醚。两侧氟和其他卤素的位置仍需 ¹⁹F 或 ¹³C NMR 验证。')
    candidates=[]
    groups=[high]+[[i] for i in alkyl]
    merged=[dict(x=x)]+[peaks[i] for i in alkyl]
    for left, right in _sites(halogens):
        model=_model(result['formula'],ethyl,left,right)
        row=_score(model,{'H':merged},result['formula'],False)
        if not row or len(row['assignments']['H'])!=len(groups):
            continue
        mapped=[]
        for a in row['assignments']['H']:
            note='CHF 假设 · 中心 δ %.2f，同碳氢氟偶合约 %.1f Hz'%(x,j) if a['peak']==0 else fragment+'假设'
            for i in groups[a['peak']]:
                mapped.append(dict(a,peak=i,note=note))
        row['assignments']['H']=mapped
        row['generated']=True
        row['haloether']=True
        row['support']=['与输入分子式一致。',explanation,'位移支持检验'+fragment+'片段。']
        row['conflicts']=['同一氢的裂分可能形成多个峰簇。核对积分后再进行归属。','本次只比较片段和氢谱，未区分立体异构体。']
        candidates.append(row)
    return candidates
