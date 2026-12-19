"""Independent checks of manual assignments, leaving auto ranking untouched.

Each selected atom represents a heavy atom. 2D labels denote the endpoints
of a correlation, not all intervening atoms on the coupling path.
"""
from chem import _distances
from patterns import LIBRARY
from generate import _models

_LABELS = {'H':'¹H', 'C':'¹³C', 'DEPT90':'DEPT-90', 'DEPT135':'DEPT-135'}
_HC = ('HSQC','HMBC')
_HH = ('COSY','NOESY','ROESY','TOCSY')


def _validated(spectra, atoms, edits):
    if not isinstance(edits, dict):
        raise ValueError('手动归属格式不正确。')
    out = {}
    for kind, mapping in edits.items():
        if kind not in spectra or not isinstance(mapping, dict):
            raise ValueError('手动归属对应的谱图不存在或格式不正确。')
        for key, ids in mapping.items():
            if (not isinstance(key, str) or len(key)>4 or not key.isascii()
                    or not key.isdecimal() or str(int(key)) != key
                    or int(key) >= len(spectra[kind])):
                raise ValueError('手动归属的峰编号无效。')
            if (not isinstance(ids,list) or len(ids)>len(atoms)
                    or any(type(i) is not int or i not in atoms for i in ids)
                    or len(ids) != len(set(ids))):
                raise ValueError('手动归属含有无效或重复的原子编号。')
            out[kind,int(key)] = set(ids)
    return out


def _shift_issues(model, kind, ids, x):
    if not model:
        return []
    sites = model['H' if kind=='H' else 'C']
    issues = []
    for site in sites:
        if not ids.intersection(site['ids']) or site['exchange']:
            continue
        scale = site.get('scale', .4 if kind=='H' else 4.5)
        if abs(site['x']-x) > 1.7*scale:
            issues.append(f"与模型 δ {site['x']:g} 相差较大")
    return list(dict.fromkeys(issues))


def verify_edits(result, candidate, edits):
    """Return Chinese evidence checks, grouped by affected peak.

    Validate JSON keys before indexing. Re-evaluate related 2D constraints
    when an endpoint's 1D assignment changes. Never mutate client edits,
    the original assignments, or the original score.
    """
    spectra = result['spectra']
    atoms = {a['id']:a for a in candidate['atoms']}
    changed = _validated(spectra, atoms, edits)
    if not changed:
        return []
    assignments = {(k,a['peak']):set(a['atoms'])
                   for k, rows in candidate['assignments'].items() for a in rows}
    assignments.update(changed)
    templates = _models(candidate['formula']) if candidate.get('generated') else LIBRARY
    model = next((m for m in templates if m['smiles']==candidate['smiles']), None)
    d = _distances(candidate)
    checks = []

    def label(ids):
        return '、'.join(atoms[i]['el']+str(i) for i in sorted(ids))

    def linked(kind, x):
        limit = .05 if kind == 'H' else .4
        keys = [(kind,i) for i,p in enumerate(spectra.get(kind,[])) if abs(p['x']-x)<=limit]
        group = set()
        for key in keys:
            group.update(assignments.get(key, ()))
        return group, any(k in changed for k in keys)

    for (kind, i), ids in changed.items():
        p = spectra[kind][i]
        x = p['x']
        title = f"{_LABELS.get(kind,kind)} {x:g}"
        if 'y' in p:
            title += f" ↔ {p['y']:g}"
        if not ids:
            checks.append(f"提示 · {title} 已取消归属。")
            continue
        if kind in _HC + _HH:
            continue
        title += f" → {label(ids)}"
        if kind not in _LABELS:
            checks.append(f"提示 · {title} 仅记录标注，未验证该谱图的原子归属。")
            continue
        issues = []
        total = sum(atoms[j]['h'] for j in ids)
        if kind == 'H':
            bare = {j for j in ids if not atoms[j]['h']}
            if bare:
                issues.append(f"{label(bare)} 未直接连接氢")
            if p.get('n') and abs(p['n']-total)>.5:
                issues.append(f"积分为 {p['n']:g}H，所选原子共连 {total}H，需检查不等价氢或积分归一化")
            evidence = f"所选原子共连 {total}H"
        else:
            wrong = {j for j in ids if atoms[j]['el'] != 'C'}
            if wrong:
                issues.append(f"{label(wrong)} 不是碳原子")
            evidence = '所选位点均为碳'
            if kind == 'DEPT90':
                if any(atoms[j]['h'] != 1 for j in ids):
                    issues.append('常规 DEPT-90 只显示 CH')
                evidence = '符合 CH 条件'
            elif kind == 'DEPT135':
                phase = p.get('sign')
                allowed = {'+':(1,3), '-':(2,)}.get(phase,(1,2,3))
                if any(atoms[j]['h'] not in allowed for j in ids):
                    issues.append('常规 DEPT-135 正峰对应 CH 或 CH₃，负峰对应 CH₂')
                evidence = '符合输入相位' if phase else '符合带氢碳条件，未提供相位'
            if kind.startswith('DEPT'):
                carbon, _ = linked('C',x)
                if carbon and not ids.intersection(carbon):
                    issues.append(f"与同位置的碳谱归属 {label(carbon)} 不符")
        reused = set()
        for (k,j), other in assignments.items():
            if k==kind and j != i:
                reused.update(ids.intersection(other))
        if reused:
            issues.append(f"{label(reused)} 同时归入该谱其他信号，请核对")
        issues += _shift_issues(model,kind,ids,x)
        if issues:
            checks.append(f"复核 · {title}，{'。'.join(issues)}。")
        else:
            checks.append(f"通过 · {title}，{evidence}。")

    for kind in _HC + _HH:
        for i,p in enumerate(spectra.get(kind, [])):
            key = (kind,i)
            explicit = key in changed
            selected = changed.get(key, set())
            left, lx = linked('H',p['x'])
            right, ry = linked('C' if kind in _HC else 'H',p['y'])
            if not (explicit or lx or ry) or (explicit and not selected):
                continue
            title = f"{kind} {p['x']:g} ↔ {p['y']:g}"
            if kind in _HH and abs(p['x']-p['y']) < .001:
                checks.append(f"提示 · {title} 可能为对角峰，不能单独验证连接。")
                continue
            if explicit:
                title += f" → {label(selected)}"
                left = (left or selected) & selected
                right = (right or selected) & selected
            elif not left or not right:
                checks.append(f"提示 · {title} 缺少一维端点归属，无法交叉核对。")
                continue
            left = {a for a in left if atoms[a]['h']}
            right = {b for b in right if (atoms[b]['el']=='C' if kind in _HC else atoms[b]['h'])}
            pairs = [(a,b) for a in left for b in right]
            if kind == 'HSQC':
                valid = [(a,b) for a,b in pairs if a==b]
                rule = '直接相连的氢和碳应标在同一带氢碳上'
            elif kind == 'HMBC':
                valid = [(a,b) for a,b in pairs if d[a][b] in (1,2)]
                rule = '常见氢碳路径跨两至三根键'
            elif kind == 'COSY':
                valid = [(a,b) for a,b in pairs if d[a][b]==1 or (a==b and atoms[a]['h']>=2)]
                rule = '常见邻位或偕位偶合路径'
            else:
                valid = pairs
                rule = '两端应为带氢原子'
            covered = {j for pair in valid for j in pair}
            if not valid or not selected.issubset(covered):
                checks.append(f"复核 · {title} 与一维归属或常见路径不符，{rule}。")
            elif kind in ('NOESY','ROESY','TOCSY'):
                checks.append(f"提示 · {title} 两端均可连接氢，未验证空间距离或完整自旋系统。")
            else:
                subject = '' if explicit else label(covered) + ' '
                checks.append(f"通过 · {title}，{subject}符合常见相关路径。")
    return checks
