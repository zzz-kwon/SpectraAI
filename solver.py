"""Shared entry point for local Python and browser workers."""
from analysis_core import analyze, split_spectra
from generate import expand
from chem import rank
from haloether import propose

def assess(result):
    """Explain when to withhold a recommendation. Never change the raw ranking."""
    ranked, spectra = result['candidates'], result['spectra']
    if not ranked:
        return dict(level='none', title='暂无候选', reason='没有找到匹配的结构。请核对输入，也可能超出当前谱库范围。')
    best = ranked[0]
    if best.get('haloether'):
        return dict(level='ambiguous', title='含氟醚候选 · 待核对', reason='按氢氟偶合假设枚举。请核对积分和氟谱，当前氢谱不足以确认取代位置。')
    if set(spectra) == {'IR'}:
        return dict(level='weak', title='仅作官能团初筛', reason='单张红外通常无法区分相近结构。请补充核磁或质谱。')
    if set(spectra) == {'MS'}:
        return dict(level='weak', title='仅作碎片初筛', reason='不能仅凭标称质量判断分子离子。请补充核磁或分子式。')
    if best['score'] < 35:
        return dict(level='weak', title='证据不足', reason='首项匹配分偏低，目标物可能在谱库外。请核对峰表并补充其他谱图。')
    for k, label in [('C','碳谱'), ('H','氢谱')]:
        count = len(spectra.get(k, []))
        missed = count - len(best['assignments'].get(k, []))
        if count and 3 * missed >= count:
            return dict(level='weak', title='存在未解释的信号',
                        reason=f'首项未归属 {missed}/{count} 组{label}信号。请检查溶剂峰、杂质或谱库外结构。')
    if len(ranked) > 1 and best['score'] - ranked[1]['score'] <= 3:
        return dict(level='ambiguous', title='候选难以区分', reason='前两项分差不超过 3 分。请对比结构并补充独立证据。')
    if set(spectra) in ({'H'}, {'C'}) and len(next(iter(spectra.values()))) == 1 and not result['formula']:
        return dict(level='weak', title='信号过少', reason='仅有一组核磁信号。请补充分子式和其他谱图。')
    if set(spectra) <= {'IR','MS'}:
        return dict(level='screen', title='初筛候选', reason='红外和质谱可用于初筛。请用核磁验证连接关系。')
    return dict(level='candidate', title='候选结构', reason='当前为有限模型的匹配排序，仍需核对原谱和归属。')

def solve(data):
    if not isinstance(data,dict) or not isinstance(data.get('inputs',{}),dict):
        raise ValueError("请求格式不正确")
    if not all(isinstance(v,str) and len(v)<=15000 for v in data.get('inputs',{}).values()):
        raise ValueError("请将每种谱图控制在 15000 字以内")
    if any(not isinstance(data.get(k,''),str) or len(data.get(k,''))>120 for k in ('formula','hrms','adduct','solvent','frequency')):
        raise ValueError("请检查样品信息")
    if data.get("multi"):
        if not isinstance(data["multi"],str): raise ValueError("请提供多谱文本")
        data["inputs"]=split_spectra(data["multi"])
    result = analyze(data)
    if data.get("preview"):
        result["inputs"] = data.get("inputs",{})
        return result
    if any(len(rows)>250 for rows in result['spectra'].values()):
        raise ValueError("单张谱图最多支持 250 个信号，请减少噪声峰")
    candidates = []
    if data.get('hrms','').strip() and not result["formula"] and not result["formulas"]:
        result["warnings"].append("当前精确质量未匹配到范围内的分子式，暂停结构筛选。请核对离子形式或补充已知分子式。")
    elif any(result['spectra'].values()):
        candidates = sorted(rank(result)+expand(result)+propose(result,data.get('frequency','')),key=lambda c:-c["score"])[:5]
    result["candidates"] = candidates
    result["assessment"] = assess(result)
    edits = data.get('edits', {})
    if not isinstance(edits,dict):
        raise ValueError("归属数据格式有误")
    for candidate in candidates:
        notes = edits.get(candidate["smiles"])
        if notes:
            from verify_manual import verify_edits
            candidate["checks"] = verify_edits(result, candidate, notes)
    if candidates and len(candidates)>1 and candidates[0]['score']-candidates[1]['score']<=3:
        result['warnings'].append('前两项匹配分相近，排名无法区分。请对比候选并补充独立谱图。')
    if result['spectra'] and set(result['spectra'])<= {'IR','MS'}:
        result['warnings'].append('仅据红外或质谱作初筛。质谱按 EI 标称碎片估计，红外区间通常不能确定唯一结构。')
    if candidates and candidates[0]["score"] < 35:
        result["warnings"].append("现有证据对首选结构支持较弱。请补充数据，勿仅依据排名确定结构。")
    return result

