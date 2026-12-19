"""Local, heuristic ranking of synthetic reference patterns.

This is a transparent teaching aid: scores measure agreement and coverage
under approximate windows. They are not probabilities or an exhaustive
search over constitutional isomers. Peak numbers are zero-based, atom ids
are one-based. A proton assignment points to the parent heavy atom.
"""
import math
from patterns import LIBRARY
from diagnostics import ms_evidence, ir_evidence


def _assignment(weights):
    """Maximum-weight one-to-one matching via rectangular Hungarian algorithm.
    Rows are reference sites (few), columns are peaks (many) plus nulls.
    """
    if not weights:
        return []
    n, m = len(weights), len(weights[0])
    size = max(n, m)
    a = [[0] + [-w for w in row] + [0]*(size-m) for row in weights]
    u, v = [0]*(n+1), [0]*(size+1)
    src, prev = [0]*(size+1), [0]*(size+1)
    for i in range(1, n+1):
        src[0] = i
        distance, seen = [math.inf]*(size+1), set()
        j = 0
        while src[j]:
            seen.add(j)
            ii, step, new = src[j], math.inf, None
            for k in range(1, size+1):
                if k in seen:
                    continue
                cost = a[ii-1][k] - u[ii] - v[k]
                if cost < distance[k]:
                    distance[k], prev[k] = cost, j
                if distance[k] < step:
                    step, new = distance[k], k
            for k in range(size+1):
                if k in seen:
                    u[src[k]] += step
                    v[k] -= step
                else:
                    distance[k] -= step
            j = new
        while j:
            src[j] = src[prev[j]]
            j = prev[j]
    return [(src[j]-1, j-1) for j in range(1, m+1)
            if src[j] and weights[src[j]-1][j-1] > 0]


def _match(ref, p, kind):
    h = kind == 'H'
    scale = 4.5 if not h else .32 if ref['x'] < 6 else .4
    scale = ref.get('scale', scale)
    if ref['exchange']:
        scale = 1.7
    d = abs(ref['x'] - p['x'])/scale
    if d > 1.7:
        return 0
    w = math.exp(-.7*d*d)
    if h:
        if p.get('n'):
            w *= .45 + .55*min(p['n'], ref['n'])/max(p['n'], ref['n'])
        mult = p.get('m', '').replace('hept', 'sept').replace('septet','sept')
        if mult and mult != ref['m'] and not ref['exchange']:
            w *= .88 if 'm' in (mult, ref['m']) or mult.startswith(ref['m']) else .54
        if ref['exchange']:
            w *= .75
    if kind == 'DEPT135' and p.get('sign') and ref['sign'] != p['sign']:
        return 0
    return w if w >= .22 else 0


def _references(model, kind, peaks):
    if kind.startswith('DEPT'):
        result = []
        for site in model['C']:
            h = model['atoms'][site['ids'][0]-1]['h']
            if h and (kind == 'DEPT135' or h == 1):
                result.append(dict(site, sign='-' if h == 2 else '+'))
        return result
    refs = model[kind]
    # An unresolved aromatic multiplet can represent the entire ring.
    if kind == 'H' and any(p.get('m') == 'm' and p.get('n', 0) >= 5
                           and 6 < p['x'] < 8.5 for p in peaks):
        ar = [s for s in refs if 6 < s['x'] < 8.5 and not s['exchange']]
        if len(ar) >= 2:
            n = sum(s['n'] for s in ar)
            refs = [s for s in refs if s not in ar] + [
                dict(ids=sum([s['ids'] for s in ar], []), n=n, m='m', exchange=False,
                     x=sum(s['n']*s['x'] for s in ar)/n)]
    return refs


def _note(model, site, kind):
    atom = model['atoms'][site['ids'][0]-1]
    lab = atom['label']
    if atom['el'] == 'C':
        neighbors = [(model['atoms'][a+b-atom['id']-1], order)
                     for a, b, order in model['bonds'] if atom['id'] in (a, b)]
        if any(t['el'] == 'O' and order == 2 for t, order in neighbors):
            lab = '羰基 ' + lab
        elif any(t['el'] == 'C' and order == 2 for t, order in neighbors):
            lab = '芳环 ' + lab
        elif any(t['el'] == 'O' for t, _ in neighbors):
            lab = '连氧 ' + lab
        elif any(t['el'] == 'N' and order == 3 for t, order in neighbors):
            lab = '氰基 ' + lab
        elif any(t['el'] == 'C' and any(t['id'] in (a, b) and order == 2 and
                 model['atoms'][a+b-t['id']-1]['el'] == 'O'
                 for a, b, order in model['bonds']) for t, _ in neighbors):
            lab = '羰基 α 位 ' + lab
    detail = f" · {site['m']}, {site['n']}H" if kind == 'H' else ''
    return f"{lab} · 参考 δ {site['x']:g}{detail}"


def _one_d(model, peaks, kind, candidate):
    refs = _references(model, kind, peaks)
    weights = [[_match(site, p, kind) for p in peaks] for site in refs]
    pairs = _assignment(weights)
    matched = {i for i, j in pairs}
    missed = [s for i, s in enumerate(refs) if i not in matched and not s['exchange']]
    assignments = candidate['assignments'][kind] = []
    for i, j in pairs:
        site = refs[i]
        assignments.append(dict(peak=j, atoms=site['ids'], note=_note(model, site, kind)))
        p = peaks[j]
        if kind == 'H' and p.get('n') and abs(p['n']-site['n']) > .5:
            candidate['conflicts'].append(f"δ {p['x']:g} 的积分为 {p['n']:g}H，模型预计 {site['n']}H。")
        if (kind == 'H' and p.get('m') in ('s','d','t','q') and
            site['m'] in ('s','d','t','q') and p['m'] != site['m']):
            candidate['conflicts'].append(f"δ {p['x']:g} 的裂分为 {p['m']}，模型预计 {site['m']}。")
    label = {'H':'氢谱','C':'碳谱'}.get(kind, kind)
    if pairs:
        candidate['support'].append(f"{label}有 {len(pairs)}/{len(peaks)} 组信号可初步归属。")
    if len(pairs) < len(peaks):
        candidate['conflicts'].append(f"{label}有 {len(peaks)-len(pairs)} 组信号未归属。")
    if missed and kind in ('H','C'):
        missing = '、'.join(f"{s['x']:g}" for s in missed)
        candidate['conflicts'].append(f"{label}未匹配到模型中的 δ {missing}，请核对漏峰或重叠。")
    # Exchangeable hydrogens have a variable chemical shift. A missing
    # exchangeable site and an observed one should not have identical support.
    missing_lab = sum(s['exchange'] for i,s in enumerate(refs) if i not in matched)
    return sum(weights[i][j] for i, j in pairs)/(len(peaks) + .65*len(missed) + .45*missing_lab)


def _distances(model):
    n = len(model['atoms']) + 1
    d = [[0 if i == j else math.inf for j in range(n)] for i in range(n)]
    for i, j, _ in model['bonds']:
        d[i][j] = d[j][i] = 1
    for k in range(1, n):
        for i in range(1, n):
            for j in range(1, n):
                d[i][j] = min(d[i][j], d[i][k]+d[k][j])
    return d


def _nearest(model, spectra, candidate, kind, x):
    # Prefer observed assignments with tight tolerance. Fallback to nearest
    # approximate model site only if no corresponding 1D peak was supplied.
    rows = [(abs(spectra[kind][a['peak']]['x'] - x), a['atoms'])
            for a in candidate['assignments'][kind]]
    if rows and min(rows)[0] <= (.08 if kind == 'H' else .75):
        return min(rows)[1]
    d, ids = min((abs(s['x']-x), s['ids']) for s in model[kind] if not s['exchange'])
    return ids if d <= (.3 if kind == 'H' else 4.0) else []


def _two_d(model, spectra, kind, candidate, distances):
    rows = candidate['assignments'][kind] = []
    n = 0
    for j, p in enumerate(spectra[kind]):
        if 'y' not in p:
            continue
        if kind == 'COSY' and abs(p['x']-p['y']) < .001:
            continue
        n += 1
        left = _nearest(model, spectra, candidate, 'H', p['x'])
        right = _nearest(model, spectra, candidate, 'H' if kind == 'COSY' else 'C', p['y'])
        allowed = {'HSQC':(0,), 'COSY':(1,), 'HMBC':(1,2)}[kind]
        pairs = [(a,b) for a in left for b in right if distances[a][b] in allowed]
        if not pairs:
            continue
        ids = sorted({i for pair in pairs for i in pair})
        a,b = pairs[0]
        path = ['H', model['atoms'][a-1]['el']+str(a)]
        if distances[a][b] == 2:
            mid = next(v for v in model['atoms'] if
                       distances[a][v['id']] == distances[v['id']][b] == 1)
            path.append(mid['el']+str(mid['id']))
        if a != b:
            path.append(model['atoms'][b-1]['el']+str(b))
        if kind == 'COSY':
            path.append('H')
        label = {'HSQC':'直接氢碳相关', 'COSY':'相邻位偶合', 'HMBC':'远程氢碳相关'}[kind]
        note = label + ' · 可能路径 ' + '–'.join(path)
        if len(pairs) > 1:
            note += '（仅列一例）'
        rows.append(dict(peak=j, atoms=ids, note=note))
    if not n:
        return None
    if rows:
        candidate['support'].append(f"{kind} 的 {len(rows)}/{n} 个相关峰符合常见连接路径。")
    if len(rows) < n:
        candidate['conflicts'].append(f"{kind} 有 {n-len(rows)} 个相关峰无法按常见路径解释。")
    return len(rows)/n


def _score(model, spectra, formula, inferred):
    row = {k:model[k] for k in ('formula','name','atoms','bonds','smiles')}
    row.update(assignments={'H':[], 'C':[]}, support=[], conflicts=[])
    evidence, total = 0, 0
    if formula:
        row['support'].append('与输入分子式一致。')
    elif inferred:
        row['support'].append('分子式在 HRMS 枚举结果中，仍需核对。')
    for kind, weight in [('H',42), ('C',37), ('DEPT90',7), ('DEPT135',11)]:
        if spectra.get(kind):
            evidence += weight * _one_d(model, spectra[kind], kind, row)
            total += weight
    d = None
    for kind in ('HSQC','COSY','HMBC'):
        if spectra.get(kind):
            d = d or _distances(model)
            weight = min(12, 5*len(spectra[kind]))
            fraction = _two_d(model, spectra, kind, row, d)
            if fraction is None:
                continue
            evidence += weight * fraction
            total += weight
    ms = spectra.get('MS',[])
    ir = spectra.get('IR',[])
    separate = not total and not (formula or inferred)
    if ir:
        weight = 12 if len(ir)>=3 else 4
        if len(ir)>=3:
            evidence += weight*ir_evidence(model,ir,row)
            total += weight
        else:
            hits=[p['x'] for p in ir if any(abs(p['x']-x)<=(350 if x>=3300 else 55) for x in model['IR'])]
            if hits:
                row['support'].append('IR '+ '、'.join(f'{x:g}' for x in hits)+' cm⁻¹ 接近模型特征吸收。')
                total+=weight
                evidence+=weight
            if len(hits)<len(ir) and any(1650<=p['x']<=1810 and p['x'] not in hits for p in ir):
                row['conflicts'].append('IR 羰基区域存在未解释的吸收。')
                total+=weight
    if ms:
        weight=20 if len(ms)>=3 else 4
        evidence+=weight*ms_evidence(model,ms,row)
        total+=weight
    if separate and not ms and ir:
        row['conflicts'].append('仅用 IR 筛选官能团，不能区分多数同分异构体。')
    if separate and ms:
        row['conflicts'].append('按 EI 单电荷离子假设粗筛，不能直接用于 ESI 或加合离子谱。')
    prior = 16 if formula else 10 if inferred else 0
    if not formula and not inferred and (total == 0 or evidence/total < .34):
        return None
    if not total:
        row['conflicts'].append('只有组成约束，缺少可用的结构验证信号。')
    if not formula and not inferred:
        row['conflicts'].append('分子式未经核实，其他结构也可能产生类似信号。')
    # Reward diversity of input; a single spectrum cannot produce a high score.
    ceiling = min(100-prior, 21 + .75*total) if total else 0
    row['score'] = round(prior + ceiling*evidence/(total or 1))
    if separate and not ms: row['score']=min(row['score'],25)
    return row


def rank(data):
    """Return up to five candidate patterns in order of decreasing agreement."""
    spectra = data.get('spectra', {})
    formula = data.get('formula') or ''
    inferred = {item['formula'] for item in data.get('formulas', [])}
    if not (formula or inferred or len(spectra.get('MS',[]))>=3 or len(spectra.get('IR',[]))>=3 or any(spectra.get(k) for k in ('H','C','HSQC','COSY','HMBC','DEPT135','DEPT90'))):
        return []
    results = []
    for model in LIBRARY:
        if formula and formula != model['formula']:
            continue
        if not formula and inferred and model['formula'] not in inferred:
            continue
        row = _score(model, spectra, formula, inferred)
        if row is not None:
            results.append(row)
    return sorted(results, key=lambda row: -row['score'])[:5]
