"""Low-specificity screening for peak lists of small organic molecules.

Only use nominal fragment masses. A peak matching a graph cut is not evidence
of a unique fragmentation mechanism. No library of measured spectra is used.
"""
from collections import Counter

MASS = {'C':12, 'O':16, 'N':14, 'Cl':35, 'Br':79}


def topology(model):
    atoms = {a['id']:a for a in model['atoms']}
    graph = {i:{} for i in atoms}
    for i,j,w in model['bonds']:
        graph[i][j] = graph[j][i] = w
    mass = {i:MASS[a['el']]+a['h'] for i,a in atoms.items()}
    molecular = sum(mass.values())
    carbonyl = {i for i,a in atoms.items() if a['el']=='C' and
                any(w==2 and atoms[j]['el']=='O' for j,w in graph[i].items())}
    aromatic = len(model['bonds'])>=len(atoms) and sum(w==2 for i,j,w in model['bonds'])>=3
    return atoms,graph,mass,molecular,carbonyl,aromatic


def ms_evidence(model, peaks, row):
    atoms,graph,mass,m,carbonyl,aryl=topology(model)
    observed={round(p['x']) for p in peaks if abs(p['x']-round(p['x']))<.39}
    if not observed:
        return 0
    likely=Counter()
    # Nominal masses on both sides of a non-cyclic single bond.
    for i,neigh in graph.items():
        for j,order in neigh.items():
            if order!=1: continue
            group={i}
            todo=[i]
            while todo:
                u=todo.pop()
                for v in graph[u]:
                    if (u==i and v==j) or v in group: continue
                    group.add(v)
                    todo.append(v)
            if j in group: continue
            ion=sum(mass[v] for v in group)
            if ion<14: continue
            alpha=any(atoms[k]['el'] in ('O','N') for k in graph[i] if k!=j)
            weight=3 if i in carbonyl or alpha else 1
            if ion<27: weight*=.45
            likely[ion]=max(likely[ion],weight)
    for i in carbonyl:
        if atoms[i]['h'] and m>=58:
            likely[44]=2
    if aryl:
        likely[77]=2
        if any(atoms[i]['h']>=2 and any(j<=6 for j in graph[i]) and atoms[i]['el']=='C' for i in atoms if i>6):
            likely[91]=3
    if any(a['el']=='O' and a['h'] for a in atoms.values()) and m>40:
        likely[m-18]=1.4
    if any(a['el'] in ('Br','Cl') for a in atoms.values()):
        likely[m+2]=3
    if any(atoms[i]['h'] for i in carbonyl): likely[m-1]=1.7
    hits=sorted(set(likely)&observed)
    if hits:
        row['support'].append('以下 m/z 与简单断键或常见碎片的标称质量相符：'+'、'.join(map(str,hits[:6]))+'。')
    if m in observed: row['support'].append(f'MS 出现标称分子质量 {m} 对应的峰，分子离子身份待核实。')
    if max(observed)>m+2:
        row['conflicts'].append(f'存在高于 {m+2} 的离子，请排查加合离子、杂质或候选错误。')
    cov=sum(likely[i] for i in hits)/max(1,sum(likely.values()))
    # Soft support only. EI molecular ions can be weak or absent.
    score=.46*(m in observed)+.43*cov+.11*min(1,len(hits)/2)
    if max(observed)>m+2: score*=.15
    return score


def ir_evidence(model, peaks, row):
    atoms,graph,mass,m,carbonyl,aryl=topology(model)
    xs=[p['x'] for p in peaks]
    def band(lo,hi):return any(lo<=v<=hi for v in xs)
    oh=any(a['el'] in ('N','O') and a['h'] for a in atoms.values())
    nitrile=any(w==3 for i,j,w in model['bonds'])
    aldehyde=any(atoms[i]['h'] for i in carbonyl)
    rules=[('羰基',bool(carbonyl),band(1650,1810),3),
           ('羟基或氨基',oh,band(3220,3740),2.5),
           ('腈基',nitrile,band(2200,2290),2.5),
           ('芳环',aryl,band(1570,1620) or (band(3020,3110) and band(670,815)),1.5),
           ('醛氢',aldehyde,band(2670,2760),2)]
    hits=[name for name,need,seen,_ in rules if need and seen]
    conflicts=[name for name,need,seen,_ in rules if seen and not need]
    if hits:row['support'].append('IR 区间支持'+'、'.join(hits)+'，仍需核对峰形。')
    if conflicts:row['conflicts'].append('IR 有可能对应'+'、'.join(conflicts)+'的额外吸收。')
    expected=sum(w for _,need,seen,w in rules if need or seen)
    match=sum(w for _,need,seen,w in rules if need and seen)
    # Absences are only meaningful for reasonably complete spectra.
    frac=match/expected if expected else .32
    refs=model['IR']
    n=sum(any(abs(x-r)<(360 if r>=3300 else 55) for x in xs) for r in refs)
    if n: row['support'].append(f'红外有 {n} 个模型特征区间得到覆盖。')
    return .62*frac+.38*n/max(1,len(refs))
