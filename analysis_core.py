"""Small-molecule teaching rules. Public entry point: analyze(request).

Masses (neutral atoms, most abundant isotope):
https://physics.nist.gov/cgi-bin/Compositions/stand_alone.pl?ascii=ascii2&ele=&isotype=some
Residual solvent positions: Gottlieb et al., J. Org. Chem. 62 (1997), 7512–7515.
https://chemistry.mcmaster.ca/mcnulty/NMRCommonImpurities.pdf
Background on the approximate NMR and IR screening windows:
https://chem.libretexts.org/Bookshelves/Analytical_Chemistry/Instrumental_Analysis_%28LibreTexts%29/19%3A_Nuclear_Magnetic_Resonance_Spectroscopy/19.06%3A_Two-Dimensional_Fourier_Transform_NMR
https://chem.libretexts.org/Bookshelves/Organic_Chemistry/Organic_Chemistry_%28OpenStax%29/12%3A_Structure_Determination_-_Mass_Spectrometry_and_Infrared_Spectroscopy/12.07%3A_Interpreting_Infrared_Spectra
"""
import math
import re
import unicodedata

MASS = {
    "C": 12.0, "H": 1.00782503223, "B": 11.00930536, "Br": 78.9183376,
    "Cl": 34.968852682, "F": 18.998403163, "I": 126.9044719, "N": 14.00307400443,
    "O": 15.99491461957, "P": 30.97376199842, "S": 31.9720711744, "Si": 27.97692653465,
}
ADDUCT = {"M": 0.0, "[M+H]+": 1.007276467, "[M-H]-": -1.007276467, "[M+Na]+": 22.989220702}
SOLVENTS = {
    "cdcl3": (7.26, [77.16]), "dmsod6": (2.50, [39.52]), "cd3od": (3.31, [49]),
    "d2o": (4.79, []), "c6d6": (7.16, [128.06]), "acetoned6": (2.05, [29.84, 206.26]),
    "cd3cn": (1.94, [1.32, 118.26]),
}
TWO_D = {
    "COSY": "氢之间可能存在标量偶合，可结合裂分和 J 值检查。",
    "HSQC": "通常代表直接相连的氢和碳，可用于确定带氢碳的归属。",
    "HMBC": "提示氢与碳间的长程偶合，常跨两到三根键，也可能存在其他路径。",
    "NOESY": "氢之间可能存在空间邻近或交换，单个交叉峰不足以确定构型。",
    "ROESY": "提示氢核间的空间接近，需检查交换和标量偶合造成的干扰。",
    "TOCSY": "提示同一自旋系统中的氢，未必彼此直接偶合。",
}
LIMITS = {
    "H": (-10, 30), "C": (-100, 350), "IR": (1, 5000), "MS": (0.1, 5000),
    "UV": (100, 1500), "DEPT90": (-100, 350), "DEPT135": (-100, 350),
}
NUM = r"(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)"
SIGNED = rf"[-+]?{NUM}"
MULT = r"(?:br\.?\s*)?(?:sept(?:et)?|hept(?:et)?|sext(?:et)?|quint(?:et)?|quin|pent|bs|[sdtqm]{1,5})"


def _norm(s):
    if s is None:
        return ""
    if not isinstance(s, (str, int, float)) or isinstance(s, bool):
        raise ValueError("请用文本或数字填写输入框。")
    if len(str(s)) > 16000:
        raise ValueError("单项输入过长，请控制在 16000 字以内。")
    return unicodedata.normalize("NFKC", str(s)).translate(str.maketrans("−–—‑、。", "----,.")).strip()


def _formula(text):
    text = re.sub(r"\s+", "", text)
    if not text:
        return {}
    elements = {}
    rest = text
    while rest:
        match = re.match(r"([A-Z][a-z]?)([0-9]*)", rest)
        if not match or match[1] not in MASS:
            raise ValueError("请输入中性分子式，如 C4H8O2。支持 C、H、B、Br、Cl、F、I、N、O、P、S、Si，注意大小写。")
        qty = match[2] or "1"
        if len(qty) > 3 or qty.startswith("0"):
            raise ValueError("分子式中的原子个数应为 1 至 999 的整数。")
        elements[match[1]] = elements.get(match[1], 0) + int(qty)
        rest = rest[match.end():]
    if sum(elements.values()) > 999 or not elements.get("C"):
        raise ValueError("请提供含碳小分子的分子式，总原子数不超过 999。")
    return elements


def _hill(elements):
    return "".join(k + (str(elements[k]) if elements[k] > 1 else "")
                   for k in MASS if elements.get(k))


def _dbe(elements):
    return (2 + sum(elements.get(k, 0) * v for k, v in {
        "C": 2, "Si": 2, "H": -1, "F": -1, "Cl": -1, "Br": -1, "I": -1,
        "N": 1, "P": 1, "B": 1,
    }.items())) / 2


def _hrms(mz, adduct, mass, result):
    if adduct not in ADDUCT:
        raise ValueError("请选择有效的 HRMS 离子形式。")
    if not re.fullmatch(NUM, mz) or not 0 < float(mz) <= 5000:
        raise ValueError("请输入 0 到 5000 之间的 HRMS 数值，如 89.0597。")
    measured = float(mz)
    delta = ADDUCT[adduct]
    neutral = measured - delta
    if neutral <= 0:
        raise ValueError("扣除加合离子后质量小于等于零，请检查 m/z 和离子形式。")
    lines = [f"按 {adduct} 换算，中性单同位素质量约 {neutral:.5f} Da。"]
    if mass is not None:
        predicted = mass + delta
        ppm = 1e6 * (measured - predicted) / predicted
        lines.append(f"理论值 {predicted:.5f}，偏差 {ppm:+.2f} ppm。")
        if abs(ppm) > 5:
            result["warnings"].append("HRMS 与输入分子式的质量偏差超过 5 ppm，请核对选峰、离子形式与元素组成。")
    elif neutral > 600:
        result["warnings"].append("分子式枚举仅覆盖中性质量不超过 600 Da 的分子。")
    else:
        options = []
        for c in range(1, min(50, int(neutral / 12)) + 1):
            for n in range(9):
                for o in range(16):
                    heavy = c*12 + n*MASS["N"] + o*MASS["O"]
                    h = round((neutral-heavy)/MASS["H"])
                    if h < 0:
                        break
                    if h > 2*c + 2 + n or (n - h) % 2:
                        continue
                    predicted = heavy + h*MASS["H"] + delta
                    ppm = 1e6 * (measured - predicted) / predicted
                    if abs(ppm) <= 5:
                        options.append({"formula": _hill({"C": c, "H": h, "N": n, "O": o}),
                                        "ppm": round(ppm, 3)})
        result["formulas"] = sorted(options, key=lambda f: abs(f["ppm"]))
        lines.append(f"在 C₁–₅₀、H、N₀–₈、O₀–₁₅ 和 ±5 ppm 范围内找到 {len(options)} 个候选式，仅作质量筛选。")
        if options:
            lines.append("请结合谱图核实后再填写分子式。")
    result["steps"].append({"title": "高分辨质量核对", "body": "".join(lines)})


def _strip_header(kind, raw):
    """Remove acquisition metadata, without turning instrument settings into peaks."""
    s = _norm(raw)
    if kind == "H":
        s = re.sub(r"^(?:1\s*H(?:\s*[- ]?NMR)?|氢谱|H\s*NMR)(?=\s|[:(δ])", "", s, flags=re.I)
    elif kind == "C":
        s = re.sub(r"^(?:13\s*C(?:\s*[- ]?NMR)?|碳谱|C\s*NMR)(?=\s|[:(δ])", "", s, flags=re.I)
    elif kind.startswith("DEPT"):
        s = re.sub(r"^DEPT\s*-?\s*(?:90|135)\b", "", s, flags=re.I)
    else:
        s = re.sub(rf"^(?:{kind})(?:-?vis)?", "", s, flags=re.I)
    s = re.sub(r"^\s*[:=]?\s*\([^()\n]*(?:MHz|KBr|ATR|CDCl3|DMSO|CD3OD|C6D6|D2O|ESI|EI)[^()\n]*\)", "", s, flags=re.I)
    s = re.sub(r"^\s*[0-9.]+\s*MHz\s*,?", "", s, flags=re.I)
    s = re.sub(r"^\s*(?:CDCl3|DMSO-d6|CD3OD|C6D6|D2O)\s*,?", "", s, flags=re.I)
    s = re.sub(r"ppm\b|cm\s*\^?\s*-1\b|nm\b|m/z|[λν]max|δ[HC]?", "", s, flags=re.I)
    return s.strip(" \t\r\n:=,;")


def _check(kind, x):
    lo, hi = LIMITS[kind]
    if not math.isfinite(x) or not lo <= x <= hi:
        raise ValueError(f"{kind} 数据超出当前范围 {lo:g} 至 {hi:g}，请检查单位及表头。")
    return x


def _proton(desc, peak, warnings):
    if len(desc) > 180:
        raise ValueError("单个氢谱信号注释过长，请保留裂分、积分和 J 值。")
    desc = desc.lower()
    m = re.search(rf"(?<![a-z])({MULT})(?![a-z])", desc)
    if m:
        peak["m"] = m[1].replace(".", "").replace(" ", "")
        desc = desc[:m.start()] + " " + desc[m.end():]
    n = re.search(rf"({NUM})\s*h(?![a-z])", desc)
    if n:
        peak["n"] = float(n[1])
        desc = desc[:n.start()] + " " + desc[n.end():]
    j = re.search(rf"(?:\d?j(?:_?\w+)?\s*[=:]?\s*)?({NUM}(?:\s*[,/]\s*{NUM})*)\s*hz\b", desc)
    if not j:
        j = re.search(rf"\d?j\s*[=:]?\s*({NUM}(?:\s*[,/]\s*{NUM})*)", desc)
    if j:
        peak["j"] = ", ".join(re.findall(NUM, j[1]))
        desc = desc[:j.start()] + " " + desc[j.end():]
    rest = desc.strip(" ,;\t")
    if rest and m and re.fullmatch(rf"{NUM}(?:[ ,\t]+{NUM})?", rest):
        nums = re.findall(NUM, rest)
        if "n" not in peak:
            peak["n"] = float(nums.pop(0))
        if nums and "j" not in peak:
            peak["j"] = nums.pop(0)
        if not nums:
            rest = ""
    if rest:
        warnings.append(f"δ {peak['x']:g} 的部分注释未参与计算，请核对积分和 J 值。")
    if peak.get("n", 1) <= 0 or peak.get("n", 1) > 999:
        raise ValueError("氢谱积分应大于零且不超过 999。")
    if "j" in peak and any(float(x) > 1000 for x in peak["j"].split(", ")):
        raise ValueError("请检查 J 值，单位应为 Hz。")


def _parse_1d(kind, s, warnings):
    peaks = []
    for line in re.split(r"[;\n\r]+", s):
        line = line.strip(" ,\t").rstrip(".")
        if not line:
            continue
        if kind == "H" and "(" not in line:
            tab = re.fullmatch(rf"({SIGNED})[ ,\t]+((?:{MULT}\b|{NUM}\s*H\b).*)", line, re.I)
            if tab:
                if len(re.findall(rf"{NUM}\s*H\b", tab[2], re.I)) > 1:
                    raise ValueError("无括号的氢谱峰请每行填写一组。")
                line = f"{tab[1]} ({tab[2]})"
        pos = 0
        while pos < len(line):
            match = re.compile(rf"({SIGNED})(?:\s*[-~]\s*({NUM}))?\s*(?:\(([^()]*)\))?(?=$|[,\s])").match(line, pos)
            if not match:
                raise ValueError(f"{kind} 无法辨认「{line[pos:pos+22]}」，请检查峰位或括号。")
            x, end, desc = match.groups()
            peak = {"x": _check(kind, abs(float(x)) if kind == "DEPT135" else float(x))}
            if end:
                if kind not in ("H", "C"):
                    raise ValueError(f"{kind} 请用逗号或空格分隔峰位。")
                peak["x"] = round((peak["x"] + _check(kind, float(end))) / 2, 5)
                warnings.append(f"{kind} 区间 {x}–{end} 以中点 {peak['x']:g} ppm 参与计算。")
            if kind == "H" and desc:
                _proton(desc, peak, warnings)
            if kind == "DEPT135":
                sign = (desc or "").strip()
                if sign in ("+", "-"):
                    peak["sign"] = sign
                elif x.startswith(("+", "-")):
                    peak["x"] = abs(peak["x"])
                    peak["sign"] = x[0]
                else:
                    warnings.append("DEPT135 有峰缺少相位，请用 +14.2 或 -60.4 表示正负峰。")
            peaks.append(peak)
            pos = match.end()
            while pos < len(line) and line[pos] in " ,\t":
                pos += 1
    return peaks


def _parse_2d(kind, s):
    peaks = []
    ykind = "C" if kind in ("HSQC", "HMBC") else "H"
    s = re.sub(r"\)\s*,\s*\(", ");(", s)
    for pair in re.split(r"[;\n\r]+", s):
        pair = pair.strip()
        if not pair:
            continue
        if pair.startswith("(") and pair.endswith(")"):
            pair = pair[1:-1].strip()
        match = re.fullmatch(rf"({SIGNED})(?:\s*[,/→↔:]\s*|\s+)({SIGNED})", pair)
        if not match:
            raise ValueError(f"{kind} 请每行输入一对位移，如 4.12, " + ("60.4" if ykind == "C" else "1.25"))
        peaks.append({"x": _check("H", float(match[1])), "y": _check(ykind, float(match[2]))})
    return peaks


def _near(x, peaks, tol):
    return any(abs(x - p["x"]) <= tol + 1e-8 for p in peaks)


def _show(values):
    return "、".join(f"{x:.7g}" for x in values[:5]) + (" 等" if len(values) > 5 else "")


def _fragments(h):
    """Return evidence common to multiple molecules. Avoid treating shifts as unique."""
    for a in h:
        if a.get("m") != "t" or a.get("n") != 3:
            continue
        for b in h:
            if b.get("m") != "q" or b.get("n") != 2:
                continue
            both = a.get("j") and b.get("j")
            if both and abs(float(a["j"].split(",")[0]) - float(b["j"].split(",")[0])) > .5:
                continue
            hz = "，J 值接近" if both else "，请用 J 值或 COSY 核实"
            yield ("乙基片段", f"δ {a['x']:g} 的三重峰（3H）与 δ {b['x']:g} 的四重峰（2H）符合 –CH₂CH₃ 模式{hz}。")
            return


def _explain(result, req, elements, frequency):
    sp = result["spectra"]
    warnings = result["warnings"]
    def step(title, body):
        result["steps"].append({"title": title, "body": body})

    h, c, ir = [sp.get(k, []) for k in ("H", "C", "IR")]
    solvent = SOLVENTS.get(re.sub("[^a-z0-9]", "", _norm(req.get("solvent")).lower()))
    if solvent:
        for k, peaks, signals, tol in (("H", h, [solvent[0]], .03), ("C", c, solvent[1], .4)):
            near = [p["x"] for p in peaks if any(abs(p["x"]-x) <= tol for x in signals)]
            if near:
                warnings.append(f"{k} 谱 δ {_show(near)} 接近所选溶剂信号，尚未剔除，请核实。")
    if h:
        parts = [f"共 {len(h)} 组信号。"]
        if frequency and any(p.get("j") for p in h):
            p = next(p for p in h if p.get("j"))
            j = float(p["j"].split(",")[0])
            parts.append(f"按 {frequency} MHz，δ {p['x']:g} 的 J = {j:g} Hz 对应约 {j / float(frequency):.5f} ppm 的线间距。")
        if all("n" in p for p in h):
            total = sum(p["n"] for p in h)
            parts.append(f"给定积分合计 {total:g} H。")
            if elements and abs(total - elements.get("H", 0)) > .1:
                warnings.append("积分总和与分子式的氢数不符，请核对归一化、交换氢、重叠及杂质。")
        else:
            parts.append("部分信号无积分，暂不核对总氢数。")
        for lo, hi, desc in [
            (9, 10.5, "可能为醛氢或可交换氢"), (6.4, 8.6, "可考虑芳香氢或共轭烯氢"),
            (4.6, 6.4, "需考虑烯氢或强去屏蔽的饱和碳上氢"),
            (3.1, 4.6, "可能靠近氧、氮或卤素"), (1.8, 3.1, "可关注羰基、芳环或双键邻位"),
            (0, 1.8, "与脂肪族氢常见范围相符"),
        ]:
            if result["dbe"] == 0 and lo == 6.4:
                continue
            if result["dbe"] == 0 and lo == 4.6:
                hi = 8.6
                desc = "分子式对应零不饱和度，请检查强去屏蔽的饱和碳上氢或其他信号"
            hits = [p["x"] for p in h if lo <= p["x"] < hi]
            if hits:
                parts.append(f"δ {_show(hits)} {desc}。")
        step("氢谱环境", "".join(parts))
        for title, body in _fragments(h):
            step(title, body)

    if c:
        extra = ""
        if elements:
            count = elements["C"]
            if len(c) < count:
                extra = f"少于分子式的 {count} 个碳，可能有等效碳、重叠或漏峰。"
            elif len(c) > count:
                warnings.append("碳谱峰数多于分子式碳数，请检查杂质、溶剂峰、异构体或异核偶合。")
        for lo, hi, desc in [
            (185, 225, "提示醛、酮等羰基"), (160, 185, "可考虑羧酸衍生物或去屏蔽的烯芳碳"),
            (100, 160, "常见于烯烃和芳环"), (50, 85, "可检查与杂原子相连的碳或炔碳"),
            (0, 50, "与脂肪族碳范围相符"),
        ]:
            hits = [p["x"] for p in c if lo <= p["x"] < hi]
            if hits:
                extra += f"δ {_show(hits)} {desc}。"
        step("碳谱环境", f"共 {len(c)} 组信号。" + extra)
    if ir:
        bands = []
        for lo, hi, desc in [(3200, 3740, "检查 O–H、N–H 或末端炔 C–H 峰形"),
                             (2100, 2290, "可考虑腈或炔键"), (1650, 1810, "可能含羰基，需结合峰强和碳谱"),
                             (1500, 1640, "可考虑芳环或烯键伸缩"), (1000, 1300, "可检查 C–O 伸缩，指纹区并不专一")]:
            hits = [p["x"] for p in ir if lo <= p["x"] <= hi]
            if hits:
                bands.append(f"{_show(hits)} cm⁻¹ {desc}。")
        step("红外特征峰", "".join(bands) or "当前峰表未落入已设的诊断区间，请结合峰形和其他谱图判断。")
        if ((not elements or elements.get("O")) and any(1700 <= p["x"] <= 1770 for p in ir)
                and any(165 <= p["x"] <= 180 for p in c)):
            step("羰基交叉核对", "红外与碳谱共同支持羧酸及其衍生物的羰基。可结合元素组成、O–H 和 C–O 信号区分酸、酯等。")
    if "MS" in sp:
        step("质谱信号", f"最大输入 m/z 为 {max(p['x'] for p in sp['MS']):g}。请结合电离方式、同位素包络确认分子离子，不能直接以最高峰位确定中性质量。")
    if "UV" in sp:
        step("紫外可见吸收", f"记录波长 {_show([p['x'] for p in sp['UV']])} nm。共轭、溶剂和取代基均会影响吸收位置。")
    d90, d135 = sp.get("DEPT90", []), sp.get("DEPT135", [])
    if d90 or d135:
        ch = [p["x"] for p in d90]
        neg = [p["x"] for p in d135 if p.get("sign") == "-"]
        pos = [p["x"] for p in d135 if p.get("sign") == "+" and not _near(p["x"], d90, .4)]
        details = ["按常规相位和完整峰表判断。"]
        if ch:
            details.append(f"DEPT90 的 δ {_show(ch)} 提示 CH。")
        if neg:
            details.append(f"DEPT135 的负峰 δ {_show(neg)} 提示 CH₂。")
            if any(_near(x, d90, .4) for x in neg):
                warnings.append("DEPT90 的 CH 与 DEPT135 负峰重合，请检查相位、重叠或峰表。")
        if pos:
            details.append(f"DEPT135 的正峰 δ {_show(pos)} 提示 " + ("CH₃。" if d90 else "CH 或 CH₃。"))
        if d135 and c:
            missing = [p["x"] for p in c if not _near(p["x"], d135+d90, .4)]
            if missing:
                details.append(f"δ {_show(missing)} 未与 DEPT 峰匹配，可检查是否为无氢碳。")
        step("DEPT 碳类型", "".join(details))
    for kind, desc in TWO_D.items():
        if kind not in sp:
            continue
        pairs = sp[kind]
        is_hc = kind in ("HSQC", "HMBC")
        ypeaks = c if is_hc else h
        ytol = .4 if is_hc else .05
        missing = sum(bool((h and not _near(p["x"], h, .05)) or
                           (ypeaks and not _near(p["y"], ypeaks, ytol))) for p in pairs)
        if missing:
            warnings.append(f"{kind} 中 {missing} 对坐标与已输入的一维峰位不一致，请检查坐标顺序及参考峰。")
        if not is_hc and any(abs(p["x"]-p["y"]) < .001 for p in pairs):
            warnings.append(f"{kind} 含对角峰，两端相同的位移不能单独支持两个不同信号间的相关。")
        coords = "、".join(f"{p['x']:g} ↔ {p['y']:g}" for p in pairs[:4])
        step(f"{kind} 相关", f"记录 {len(pairs)} 对坐标（{coords}{' 等' if len(pairs)>4 else ''} ppm）。{desc}")


def analyze(request):
    """Parse and validate a workbench request without assigning a unique structure."""
    if not isinstance(request, dict) or not isinstance(request.get("inputs", {}), dict):
        raise ValueError("请按谱图类型提供数据。")
    elements = _formula(_norm(request.get("formula")))
    mass = sum(MASS[k] * v for k, v in elements.items()) if elements else None
    dbe = _dbe(elements) if elements else None
    result = {"formula": _hill(elements), "mass": round(mass, 6) if mass else None, "dbe": dbe,
              "spectra": {}, "steps": [], "warnings": [], "formulas": []}
    frequency = _norm(request.get("frequency"))
    if frequency and (not re.fullmatch(NUM, frequency) or not 1 <= float(frequency) <= 2000):
        raise ValueError("核磁仪器频率请填写 1 至 2000 之间的 MHz 数值。")
    if elements:
        body = f"{result['formula']} 的中性单同位素质量为 {mass:.5f} Da。按常见中性价态计算，不饱和度 DBE = {dbe:g}。"
        if dbe < 0 or not dbe.is_integer():
            result["warnings"].append("不饱和度为负值或非整数，请核对中性分子式和元素价态。")
        elif set(elements) & {"P", "S", "B", "Si"}:
            body += "按三价 P、二价 S、三价 B 和四价 Si 估算，请核实实际价态。"
        else:
            body += "每个环或双键计 1，三键计 2。"
        result["steps"].append({"title": "分子式与不饱和度", "body": body})
    mz = _norm(request.get("hrms"))
    if mz:
        _hrms(mz, _norm(request.get("adduct")) or "M", mass, result)
    if not elements and not mz:
        result["warnings"].append("未提供分子式和精确质量，暂不计算不饱和度。")
    for kind, data in request.get("inputs", {}).items():
        if not _norm(data):
            continue
        if kind not in LIMITS and kind not in TWO_D:
            raise ValueError("暂不支持该谱图类型。")
        s = _strip_header(kind, data)
        peaks = _parse_2d(kind, s) if kind in TWO_D else _parse_1d(kind, s, result["warnings"])
        if not peaks or len(peaks) > 250:
            raise ValueError(f"{kind} 请提供 1 至 250 组峰位。")
        result["spectra"][kind] = peaks
    if not result["spectra"] and not mz and not elements:
        raise ValueError("请先输入峰表、分子式或 HRMS 数据。")
    if elements and not elements.get("O") and any(1650 <= p["x"] <= 1800 for p in result["spectra"].get("IR", [])):
        result["warnings"].append("分子式不含氧，不能把红外羰基区的峰直接归为 C=O，请核对分子式或考虑其他振动。")
    _explain(result, request, elements, frequency)
    result["warnings"] = list(dict.fromkeys(result["warnings"]))
    return result


# A bare "1H" in a peak annotation is an integration, not a section heading.
_HEADING = re.compile(
    r"(?<![a-zA-Z0-9])(?:"
    r"(?P<H>1\s*H\s*-?\s*NMR|1\s*H(?=\s*[:δ])|H(?=\s*:)|氢谱)|"
    r"(?P<C>13\s*C(?:\{1H\})?\s*-?\s*NMR|13\s*C(?=\s*[:δ])|C(?=\s*:)|碳谱)|"
    r"(?P<DEPT90>DEPT\s*-?\s*90)|(?P<DEPT135>DEPT\s*-?\s*135)|"
    r"(?P<UV>UV(?:\s*-\s*VIS)?|紫外光谱|紫外谱)|(?P<IR>FT-?IR|IR|红外光谱|红外谱)|"
    r"(?P<MS>MS|质谱)|(?P<COSY>COSY)|(?P<HMBC>HMBC)|(?P<HSQC>HSQC)|"
    r"(?P<TOCSY>TOCSY)|(?P<NOESY>NOESY)|(?P<ROESY>ROESY))"
    r"(?=$|[\s:=(δλν,])", re.I)


def split_spectra(text):
    """Split labelled sections from a pasted report. Example:

    ¹H NMR (400 MHz, CDCl₃) δ 4.12 (q, J = 7.1 Hz, 2H), 1.25 (t, 3H)
    ¹³C NMR δ 60.4, 14.2
    IR: 1740, 1240
    HSQC: 4.12, 60.4
    1.25, 14.2

    One header per spectrum. The returned bodies omit frequency, solvent and units.
    HRMS, molecular formula, solvent and frequency use separate sample fields.
    """
    text = _norm(text)
    headings = list(_HEADING.finditer(text))
    if not headings or headings[0].start() != 0:
        raise ValueError("请从谱图标题开始粘贴，例如 ¹H NMR、¹³C NMR 或 IR。分子式和 HRMS 请单独填写。")
    inputs = {}
    for i, heading in enumerate(headings):
        kind = heading.lastgroup
        if kind in inputs:
            raise ValueError(f"{kind} 出现多个标题，请合并同类峰表，或将不同样品分开解析。")
        end = headings[i+1].start() if i+1 < len(headings) else len(text)
        raw = text[heading.end():end].strip(" :=,;\r\n\t")
        # Parse the body once to catch unsupported headings and malformed rows.
        body = _strip_header(kind, raw).rstrip(".")
        if not body:
            raise ValueError(f"{kind} 标题下缺少峰表。")
        peaks = _parse_2d(kind, body) if kind in TWO_D else _parse_1d(kind, body, [])
        if not 1 <= len(peaks) <= 250:
            raise ValueError(f"{kind} 请提供 1 至 250 组峰位。")
        inputs[kind] = body
    return inputs
