'use strict';
const $ = (id) => document.getElementById(id);
const paths = {
  grid: 'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
  history: 'M3 11a9 9 0 1 1 2 7M3 5v6h6M12 7v5l3 2',
  book: 'M12 6Q7 3 2 5v15q5-2 10 1 5-3 10-1V5q-5-2-10 1v15',
  help: 'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M9 9a3 3 0 1 1 5 2c-1 1-2 1-2 3M12 17h.1',
  edit: 'M15 5l4 4M4 16 17 3q1-1 2 0l2 2q1 1 0 2L8 20l-5 1zM13 21h8',
  plus: 'M5 12h14M12 5v14',
  download: 'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
  play: 'M6 4q0-2 2-1l13 8q1 1 0 2L8 21q-2 1-2-1z',
  flask: 'M9 3h6M10 3v7L4 19q-1 2 1 2h14q2 0 1-2l-6-9V3M7 15h10',
  erase: 'M3 13 14 2l8 8-11 11H9L3 15zM8 8l8 8M10 21h11',
  layers: 'm2 7 10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5',
  upload: 'M6 18a5 5 0 0 1 0-10 6.5 6.5 0 0 1 12.5 1 4.5 4.5 0 0 1 0 9M12 21V11m-4 4 4-4 4 4',
  text: 'M4 7V4h16v3M12 4v16M8 20h8',
  pulse: 'M1 13h5l3-9 5 16 3-11 2 4h4',
  zoom: 'M18 10a8 8 0 1 1-16 0 8 8 0 1 1 16 0m-2 6 5 5M6.5 10h7M10 6.5v7',
  minuszoom: 'M18 10a8 8 0 1 1-16 0 8 8 0 1 1 16 0m-2 6 5 5M6.5 10h7',
  reset: 'M3 11a9 9 0 1 1 2 7M3 5v6h6',
  expand: 'M3 9V3h6m6 0h6v6m0 6v6h-6M9 21H3v-6',
  table: 'M4 3h16q1 0 1 1v16q0 1-1 1H4q-1 0-1-1V4q0-1 1-1M3 9h18M3 15h18M10 9v12',
  molecule:
    'M15 5a3 3 0 1 1-6 0 3 3 0 1 1 6 0M8 18a3 3 0 1 1-6 0 3 3 0 1 1 6 0M22 18a3 3 0 1 1-6 0 3 3 0 1 1 6 0M6 15l5-7m2 0 5 7M8 18h8',
  list: 'M6 5h15M6 12h15M6 19h15M2 5h.1M2 12h.1M2 19h.1',
  check: 'M12 2 3 6v5q0 7 9 11 9-4 9-11V6zM8 12l3 3 5-6',
  close: 'M5 5l14 14M5 19 19 5',
  left: 'M15 5l-7 7 7 7',
  right: 'M9 5l7 7-7 7',
  down: 'M5 9l7 7 7-7',
  copy: 'M8 8h13v13H8zM4 16H3V3h13v1',
  trash: 'M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15M10 10v7m4-7v7',
  cursor: 'M4 3l6 18 3-8 8-3z',
  image: 'M3 3h18v18H3zM3 17l6-6 4 4 3-3 5 5M15 7h1',
};
const icon = (k) =>
  '<svg class="ic" width="18" height="18" viewBox="0 0 24 24" fill="' +
  (k === 'play' ? 'currentColor' : 'none') +
  '" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' +
  paths[k] +
  '"/></svg>';
document
  .querySelectorAll('[data-icon]')
  .forEach((el) => el.insertAdjacentHTML('afterbegin', icon(el.dataset.icon)));
const esc = (s) =>
  String(s ?? '').replace(
    /[&<>"']/g,
    (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
  );
const types = {
  H: '¹H NMR',
  C: '¹³C NMR',
  IR: 'IR',
  MS: 'MS',
  DEPT90: 'DEPT-90',
  DEPT135: 'DEPT-135',
  COSY: 'COSY',
  HSQC: 'HSQC',
  HMBC: 'HMBC',
  NOESY: 'NOESY',
  ROESY: 'ROESY',
  TOCSY: 'TOCSY',
  UV: 'UV-Vis',
};
const hints = {
  H: '4.12 (q, J = 7.1 Hz, 2H), 2.05 (s, 3H), 1.25 (t, J = 7.1 Hz, 3H)',
  C: '170.7, 60.4, 20.8, 14.2',
  IR: '2980, 1740, 1240, 1045',
  MS: '43, 61, 70, 88',
  DEPT90: '68.2, 72.4',
  DEPT135: '-60.4, +20.8, +14.2',
  UV: '212, 254',
  HSQC: '4.12, 60.4\n2.05, 20.8\n1.25, 14.2',
  HMBC: '4.12, 170.7\n1.25, 60.4',
};
hints.multi = '¹H NMR δ ' + hints.H + '\n¹³C NMR δ ' + hints.C + '\nIR: ' + hints.IR;
const is2D = (k) => ['COSY', 'HSQC', 'HMBC', 'NOESY', 'ROESY', 'TOCSY'].includes(k);
const examples = [
  {
    name: '未知样品 01',
    desc: '酯类 · 基础综合解析',
    formula: 'C4H8O2',
    inputs: { H: hints.H, C: hints.C, IR: hints.IR },
  },
  {
    name: '芳香族样品 02',
    desc: '芳香酮 · 芳环与羰基',
    formula: 'C8H8O',
    inputs: {
      H: '7.95 (d, J = 7.8 Hz, 2H), 7.56 (t, J = 7.4 Hz, 1H), 7.46 (t, J = 7.6 Hz, 2H), 2.60 (s, 3H)',
      C: '198.0, 137.2, 133.1, 128.7, 128.3, 26.6',
      IR: '1685, 1600',
    },
  },
  {
    name: '未知样品 03',
    desc: '二维核磁 · 连接关系与 HRMS 推式',
    formula: '',
    hrms: '89.0597',
    adduct: '[M+H]+',
    inputs: {
      H: hints.H,
      C: hints.C,
      DEPT135: hints.DEPT135,
      COSY: '4.12, 1.25',
      HSQC: hints.HSQC,
      HMBC: hints.HMBC,
    },
  },
  {
    name: '醇类样品 04',
    desc: '等效甲基 · 交换氢与对称性',
    formula: 'C3H8O',
    inputs: {
      H: '3.96 (sept, J = 6.1 Hz, 1H), 2.20 (br s, 1H), 1.18 (d, J = 6.1 Hz, 6H)',
      C: '64.5, 25.4',
      IR: '3350, 1100',
      DEPT90: '64.5',
    },
  },
  {
    name: '链状样品 05',
    desc: '开链结构枚举 · 等效氢与支链',
    formula: 'C4H10O',
    inputs: { H: '1.25 (s, 9H), 2.8 (br s, 1H)', C: '69.3, 31.4' },
  },
];
const fields = ['formula', 'solvent', 'frequency', 'hrms', 'adduct'],
  storeKey = 'spectraAI.records.v1',
  draftKey = 'spectraAI.draft.v1';
const get = (key, fallback) => {
  try {
    return JSON.parse(localStorage.getItem(key)) ?? fallback;
  } catch {
    return fallback;
  }
};
function save(key, obj) {
  try {
    localStorage.setItem(key, JSON.stringify(obj));
  } catch {
    toast('浏览器存储空间不足，本次修改未保存');
  }
}
const blank = () => ({ name: '未命名样品', inputs: {}, adduct: 'M', edits: {}, id: crypto.randomUUID() });
let temporaryImages = {};
let sample,
  result,
  kind = 'H',
  pick = 0,
  page = 0,
  why = 'steps',
  domain = null,
  view,
  dirty = false,
  requestId = 0,
  timer;
const current = () => result?.candidates[page],
  rows = () => result?.spectra[kind] || [];
const read = () => fields.forEach((k) => (sample[k] = $(k).value.trim()));
function persist() {
  read();
  save(draftKey, { ...sample, dirty });
}
function record() {
  if (!sample.demo && !dirty && result) {
    let list = get(storeKey, []).filter((s) => s.id !== sample.id);
    save(storeKey, [{ ...sample, time: Date.now() }, ...list].slice(0, 40));
  }
}
function toast(msg) {
  clearTimeout(timer);
  $('toast').textContent = msg;
  timer = setTimeout(() => ($('toast').textContent = ''), 2700);
}
function modal(title, html) {
  $('modalTitle').textContent = title;
  $('content').innerHTML = html;
  $('modal').showModal();
}
const closeBox = () => $('modal').close();
function changed() {
  ++requestId;
  $('run').disabled = false;
  $('notice').hidden = true;
  if (sample.demo) {
    sample.demo = false;
    sample.id = crypto.randomUUID();
  }
  sample.edits = {};
  result = null;
  dirty = true;
  page = pick = 0;
  domain = null;
  persist();
  render();
}
$('info').addEventListener('input', changed);
function load(data, run = true) {
  temporaryImages = {};
  clearTimeout(timer);
  $('toast').textContent = '';
  closeBox();
  requestId++;
  $('run').disabled = false;
  $('notice').hidden = true;
  sample = { ...blank(), ...JSON.parse(JSON.stringify(data)) };
  kind = Object.keys(sample.inputs)[0] || 'H';
  page = pick = 0;
  result = null;
  domain = null;
  why = 'steps';
  dirty = !!sample.dirty;
  fields.forEach((k) => ($(k).value = sample[k] || ''));
  $('extra').open = !!sample.hrms;
  persist();
  render();
  window.scrollTo(0, 0);
  if (run && !dirty && (Object.keys(sample.inputs).length || sample.formula || sample.hrms))
    analyzeNow(false);
}
function example(i) {
  load({ ...examples[i], solvent: 'CDCl3', frequency: '400', demo: true });
}
async function api(payload) {
  if (window.browserSolve) return window.browserSolve(payload);
  let res;
  try {
    res = await fetch('/api/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
  } catch {
    throw Error('本地服务未连接，请重新启动工作台。');
  }
  const r = await res.json();
  if (!res.ok) throw Error(r.error || '无法解析');
  return r;
}
async function analyzeNow(track = true) {
  read();
  const id = ++requestId;
  $('run').disabled = true;
  $('notice').hidden = true;
  try {
    const r = await api(sample);
    if (id !== requestId) return;
    const auto = Object.entries(sample.imageInfo || {}).filter(([k]) => sample.inputs[k]);
    if (auto.length) {
      if (sample.photoAxis && sample.imageInfo.H) {
        r.warnings.push(
          '照片双横轴估算约 ' +
            sample.photoAxis +
            ' MHz。请核对题面分子式、频率与合并的峰簇，零点附近已屏蔽。',
        );
      }
      if (sample.microns && sample.imageInfo.IR)
        r.warnings.push('红外横轴判为波长 μm，已按 10000 / λ 换算至 cm⁻¹，请确认原图单位。');
      if (auto.some(([k]) => k === 'C') && r.spectra.C.some((p) => Math.abs(p.x - 77) < 0.85))
        r.warnings.push('碳谱约 77 ppm 信号可能来自氘代氯仿，已保留，请核实。');
      if (sample.partial && sample.imageInfo.H && sample.imageInfo.C)
        r.warnings.push('同页检测到额外图区，当前仅导入氢谱与碳谱。');
      r.steps.unshift({
        title: '截图自动识别',
        body:
          auto
            .map(
              ([k, n]) => types[k] + ' 根据 ' + n + ' 个刻度校准，提取 ' + r.spectra[k].length + ' 组峰位。',
            )
            .join(' ') + '请对照原图检查重叠和杂质。未自动测量积分或裂分类型。',
      });
    }
    if (auto.length) {
      $('scanInfo').hidden = false;
      $('scanText').textContent =
        auto.map(([k, n]) => types[k] + ' · ' + r.spectra[k].length + ' 组峰').join('　') +
        (sample.photoAxis && sample.imageInfo.H
          ? '　双横轴约 ' + sample.photoAxis + ' MHz · 请核对分子式与分裂峰'
          : '　请核对弱峰、溶剂及零点附近信号');
      $('scanInfo').querySelector('button').hidden =
        !temporaryImages[kind] && !Object.keys(temporaryImages).length;
    }
    result = r;
    dirty = false;
    page = pick = 0;
    domain = null;
    why = 'steps';
    if (!rows().length) kind = Object.keys(r.spectra)[0] || 'H';
    persist();
    if (track) record();
    render();
    if (track)
      toast('解析完成 · ' + r.candidates.length + ' 个候选结构' + (sample.demo ? '' : ' · 已存至本地记录'));
  } catch (e) {
    if (id !== requestId) return;
    $('notice').hidden = false;
    $('notice').textContent = e.message;
    result = null;
    render();
  } finally {
    if (id === requestId) $('run').disabled = false;
  }
}
function empty(ic, txt, act = '') {
  return '<div class="empty">' + icon(ic) + '<p>' + esc(txt) + '</p>' + act + '</div>';
}
function glyph(k) {
  const i = Object.keys(types).indexOf(k) % 6;
  const pattern =
    k === 'IR'
      ? 'M1 5h3l2 3 2-3h3l2 13 2-12 2 6 2-7h4'
      : k === 'C'
        ? 'M1 18h3V9v9h5V4v14h6V7v11h4V3v15h4'
        : is2D(k)
          ? 'M4 6l1 1m3 5 1 1m3-6 1 1m3 8 1 1m3-12 1 1'
          : 'M1 18h3l1-5 1 5h2l1-14 1 14h3l1-8 1 8h2l1-11 1 11h4';
  return (
    '<span class="glyph" style="' +
    tone(i) +
    '"><svg viewBox="0 0 24 24"><path d="' +
    pattern +
    '" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linejoin="round" stroke-linecap="round"/></svg></span>'
  );
}
const at = (op, i) => ' data-do="' + op + '" data-i="' + i + '"';
function render() {
  if (!result || !Object.keys(sample.imageInfo || {}).length) $('scanInfo').hidden = true;
  $('scanInfo').querySelector('button').hidden = !temporaryImages[kind];
  $('title').textContent = sample.name;
  $('badge').textContent = dirty ? '待解析' : sample.demo ? '示例数据' : result ? '已解析' : '新样品';
  $('badge').classList.toggle('pending', dirty);
  $('export').disabled = !result;
  $('stats').innerHTML =
    '<div><small>精确质量</small><b>' +
    (result?.mass?.toFixed(4) ?? '—') +
    '</b></div><div><small>不饱和度</small><b>' +
    (result?.dbe ?? '—') +
    '</b></div>';
  const keys = Object.keys(sample.inputs);
  $('files').innerHTML = keys
    .map(
      (k) =>
        '<div class="file ' +
        (k === kind ? 'active' : '') +
        '"><button' +
        at('tab', k) +
        '>' +
        glyph(k) +
        '<span><b>' +
        types[k] +
        '</b><small>' +
        (result ? result.spectra[k]?.length + ' 组信号' : '待解析') +
        '</small></span></button><button class="tiny" title="编辑 ' +
        types[k] +
        '"' +
        at('edit', k) +
        '>' +
        icon('edit') +
        '</button></div>',
    )
    .join('');
  $('tabs').innerHTML = keys
    .map(
      (k) =>
        '<button class="' + (k === kind ? 'active' : '') + '"' + at('tab', k) + '>' + types[k] + '</button>',
    )
    .join('');
  const active = $('tabs').querySelector('.active');
  if (active) {
    const offset = active.getBoundingClientRect().left - $('tabs').getBoundingClientRect().left;
    if (offset < 0 || offset + active.offsetWidth > $('tabs').clientWidth) $('tabs').scrollLeft += offset;
  }
  const valid = rows().length;
  $('plotfoot').innerHTML = valid
    ? '<span>' +
      icon('pulse') +
      (is2D(kind) ? '峰表坐标图' : '峰表示意图 · 非实测强度') +
      '</span>' +
      (temporaryImages[kind]
        ? '<button class="link" data-do="original">' + icon('image') + ' 对照截图</button>'
        : '') +
      '<span>' +
      icon('cursor') +
      '点击选峰 · 横向拖动放大</span>'
    : '';
  document
    .querySelectorAll('.tools button')
    .forEach((b) => (b.disabled = !valid && b.dataset.do !== 'expand'));
  renderActive();
  explain();
  $('steps').scrollTop = 0;
}
function plot() {
  if (!rows().length) {
    $('graph').innerHTML = empty(
      'pulse',
      dirty ? '数据已更新，点击「开始解析」查看新结果。' : '添加峰表或上传一维谱图截图，开始分析。',
      '<button class="link" data-do="' +
        (dirty ? 'run' : 'add') +
        '">' +
        (dirty ? '开始解析' : '输入波谱数据') +
        '</button>',
    );
    return;
  }
  view = drawPlot(
    $('graph'),
    kind,
    rows(),
    pick,
    domain,
    Number(sample.frequency) || 400,
    (i) => select(i, true),
    (d) => {
      domain = d;
      plot();
    },
  );
}
new ResizeObserver(plot).observe($('graph'));
function assignments(k = kind, c = current()) {
  if (!c) return [];
  let auto = c.assignments[k] || [],
    edits = sample.edits[c.smiles]?.[k] || {};
  return [
    ...auto.filter((a) => !(a.peak in edits)),
    ...Object.entries(edits).map(([p, ids]) => ({ peak: +p, atoms: ids, note: '手动归属', manual: true })),
  ];
}
const tag = (i) => '<span class="tag" style="' + tone(i) + '">' + letter(i) + '</span>';
function atomNames(a, c = current()) {
  return a?.atoms.map((id) => c.atoms.find((t) => t.id === id).el + id).join('、') || '未归属';
}
function assignmentLabel(a) {
  if (!a?.atoms.length) return '未归属';
  if (a.manual || is2D(kind)) return atomNames(a) + (a.manual ? ' *' : '');
  return subscript(a.note.split(' · ')[0]);
}
function headers(k) {
  if (k === 'H') return ['δ (ppm)', '裂分', '积分', 'J (Hz)'];
  if (is2D(k)) return ['¹H (ppm)', (['HSQC', 'HMBC'].includes(k) ? '¹³C' : '¹H') + ' (ppm)'];
  return [unit(k) === 'ppm' ? 'δ (ppm)' : unit(k), ...(k === 'DEPT135' ? ['相位'] : [])];
}
function cells(k, p) {
  if (k === 'H') return [prec(k, p.x), p.m, p.n != null ? p.n + 'H' : null, p.j];
  if (is2D(k)) return [p.x, p.y];
  return [prec(k, p.x), ...(k === 'DEPT135' ? [p.sign] : [])];
}
function table(k, print = false) {
  const vals = result?.spectra[k] || [],
    maps = assignments(k);
  if (!vals.length) return empty('table', '解析后可查看峰位与原子归属。');
  return (
    '<table><thead><tr>' +
    ['峰', ...headers(k), '原子归属'].map((t) => '<th>' + t + '</th>').join('') +
    '</tr></thead><tbody>' +
    vals
      .map((p, i) => {
        const a = maps.find((a) => a.peak === i);
        return (
          '<tr ' +
          (print ? '' : at('select', i) + ' class="' + (i === pick ? 'selected' : '') + '" tabindex="0"') +
          '><td>' +
          tag(i) +
          '</td>' +
          cells(k, p)
            .map((t) => '<td>' + esc(t ?? '—') + '</td>')
            .join('') +
          '<td>' +
          (print
            ? atomNames(a) + (a?.manual ? ' *' : '')
            : current()
              ? '<button title="' +
                esc((a?.note || '') + ' ' + atomNames(a) + ' · 编辑归属') +
                '" class="mapbtn"' +
                at('map', i) +
                '><span>' +
                esc(assignmentLabel(a)) +
                '</span>' +
                icon('down') +
                '</button>'
              : '—') +
          '</td></tr>'
        );
      })
      .join('') +
    '</tbody></table>'
  );
}
function renderActive() {
  $('scanInfo').querySelector('button').hidden = !temporaryImages[kind];
  plot();
  $('count').textContent = rows().length;
  $('table').innerHTML = table(kind);
  const c = current(),
    n = result?.candidates.length || 0;
  const note = assignments().find((a) => a.peak === pick);
  $('peaknote').hidden = !rows().length || !c;
  $('peaknote').innerHTML =
    rows().length && c
      ? '<span>' +
        tag(pick) +
        ' ' +
        esc(note?.note || '未自动归属 · 可在峰表中选择原子') +
        '</span><button class="link" ' +
        at('map', pick) +
        '>调整归属</button>'
      : '';
  $('pages').innerHTML = n
    ? '<button class="tiny" data-do="prev" title="上一候选" ' +
      (page === 0 ? 'disabled' : '') +
      '>' +
      icon('left') +
      '</button>' +
      '<button data-do="compare" class="link" title="对比候选结构">对比 ' +
      (page + 1) +
      ' / ' +
      n +
      '</button><button class="tiny" data-do="next" title="下一候选" ' +
      (page === n - 1 ? 'disabled' : '') +
      '>' +
      icon('right') +
      '</button>'
    : '';
  if (!c) {
    $('compound').innerHTML = empty(
      'molecule',
      result ? result.assessment.reason : '解析后将在这里显示候选分子。',
    );
    return;
  }
  const maps = assignments(),
    a = maps.find((v) => v.peak === pick);
  $('compound').innerHTML =
    assessmentNote(result) +
    '<div class="identity flex"><div><h3>' +
    esc(c.name) +
    '</h3><small>' +
    subscript(esc(c.formula)) +
    (c.generated ? ' · 开链枚举' : '') +
    '</small></div><span class="score ' +
    (c.score < 60 ? 'low' : '') +
    '" title="启发式匹配分，满分 100，不代表正确概率">匹配分 ' +
    c.score +
    '</span></div><div id="mol">' +
    molecule(c, maps, pick) +
    '</div><div class="molcaption flex">' +
    (a?.atoms.length
      ? tag(pick) +
        esc(prec(kind, rows()[pick].x)) +
        (is2D(kind) ? ' / ' + rows()[pick].y : '') +
        ' ' +
        unit(kind) +
        '　↔　' +
        atomNames(a) +
        (a.manual ? '（手动）' : '')
      : '点击原子查看关联谱峰') +
    '</div><div class="smiles flex">SMILES<code>' +
    esc(c.smiles) +
    '</code><button class="tiny" title="复制 SMILES" data-do="copy">' +
    icon('copy') +
    '</button></div>';
}
function assessmentNote(r) {
  const a = r.assessment;
  return a.level === 'candidate'
    ? ''
    : '<div class="assessment"><strong>' + esc(a.title) + '</strong>　' + esc(a.reason) + '</div>';
}
function select(i, scroll = false) {
  pick = i;
  let x = rows()[i].x;
  if (domain && (x < domain[0] || x > domain[1])) domain = null;
  renderActive();
  if (scroll) $('table').querySelector('.selected')?.scrollIntoView({ block: 'nearest' });
}
function evidence(title, arr, warn = false) {
  return arr.length
    ? '<section class="evidence ' +
        (warn ? 'warn' : '') +
        '"><b>' +
        title +
        '</b>' +
        arr.map((t) => '<p>' + esc(t) + '</p>').join('') +
        '</section>'
    : '';
}
function verification(c) {
  if (!c) return empty('check', '暂无候选结构可供验证。');
  return (
    evidence(
      '手动归属核对',
      c.checks || [],
      c.checks?.some((v) => v.startsWith('复核')),
    ) +
    evidence('支持证据', c.support) +
    evidence(
      '需复核',
      c.conflicts.length ? c.conflicts : ['当前规则未发现冲突，仍需核对原始实验数据。'],
      true,
    ) +
    evidence('评分说明', [
      '按参考峰位、裂分、积分和已提供的辅助证据评分。分数并非正确概率。手动归属单独核对，不改变自动评分。',
    ])
  );
}
function explain() {
  document
    .querySelectorAll('.whytabs button')
    .forEach((b) => b.classList.toggle('active', b.dataset.do === why));
  if (!result) {
    $('steps').innerHTML = empty('list', '等待样品数据。');
    return;
  }
  const options = result.formulas
    .map(
      (f) =>
        '<button class="btn" ' +
        at('adopt', f.formula) +
        '>' +
        subscript(f.formula) +
        ' · ' +
        f.ppm +
        ' ppm</button>',
    )
    .join(' ');
  $('steps').innerHTML =
    evidence('请核对', result.warnings, true) +
    (why === 'verify'
      ? verification(current())
      : (options
          ? '<div class="evidence"><b>采用候选分子式</b><div class="choices">' + options + '</div></div>'
          : '') +
        result.steps
          .map(
            (s, i) =>
              '<div class="step"><i>' +
              (i + 1) +
              '</i><b>' +
              esc(s.title) +
              '</b><p>' +
              esc(s.body) +
              '</p></div>',
          )
          .join('') +
        (current()
          ? '<button class="link" data-do="verify">查看结构验证 ' + icon('right') + '</button>'
          : ''));
}
function editSample(k, initial = null, picture = null, printed = null) {
  const imageKind = k;
  const add = !k;
  k = k || 'multi';
  const labels = { multi: '多谱文本 · 自动分段', ...types };
  modal(
    printed ? '核对印刷峰表' : add ? '输入波谱数据' : '编辑波谱数据',
    (printed
      ? '<p>请对照截图检查读数，仅保留同一题的数据。确认后独立解析，不合并已有谱图。请另行填写分子式。</p>' +
        evidence('疑似文字识别错误', printed.warnings, true) +
        '<details><summary>查看识别原文</summary><pre>' +
        esc(printed.original.join('\n')) +
        '</pre></details>'
      : '') +
      '<label>谱图类型<select id="entrytype">' +
      Object.entries(labels)
        .map(
          ([id, v]) =>
            '<option value="' +
            id +
            '" ' +
            (id === k ? 'selected' : '') +
            '>' +
            v +
            (sample.inputs[id] ? '　· 已有数据' : '') +
            '</option>',
        )
        .join('') +
      '</select></label>' +
      '<div><div class="row"><b id="format"></b><span class="grow"></span><button class="link" id="toggle"></button></div><p id="hint"></p></div>' +
      (printed ? '<div id="printedPreview" tabindex="0" aria-label="可滚动查看截图中的原始峰表">' : '') +
      '<img id="inlinepic" hidden alt="输入截图预览">' +
      (printed ? '</div>' : '') +
      '<textarea id="values" aria-label="峰表文本" spellcheck="false"></textarea><div id="grid" hidden></div>' +
      '<div id="entryError" class="error"></div><footer><button class="link danger" id="remove">' +
      icon('trash') +
      '移除此谱</button><div class="grow"></div><button class="btn" data-do="close">取消</button><button class="btn primary" id="apply">保存并解析</button></footer>',
  );
  if (printed) {
    $('entrytype').parentElement.hidden = true;
    $('inlinepic').onload = () => {
      const box = $('printedPreview');
      if (!box) return;
      box.scrollTo(
        box.scrollWidth * printed.left - 12,
        box.scrollHeight * printed.y - box.clientHeight * 0.4,
      );
    };
  }
  const input = $('values'),
    panel = $('grid'),
    error = $('entryError'),
    drafts = {};
  let mode = 'text';
  function reset(val) {
    mode = 'text';
    input.hidden = false;
    panel.hidden = true;
    const src = k === imageKind && picture ? picture : temporaryImages[k];
    $('inlinepic').hidden = !src;
    if (src) $('inlinepic').src = src;
    $('format').textContent = k === 'multi' ? '每段以谱图名称开头' : types[k] + ' · ' + unit(k);
    $('hint').textContent = printed
      ? '可在下方修正位移、积分和裂分。'
      : (k === 'multi'
          ? '可粘贴多种谱图，按名称覆盖已有同类数据。'
          : is2D(k)
            ? '每行一对坐标，先填氢，再填' + (['HSQC', 'HMBC'].includes(k) ? '碳' : '氢') + '，用逗号分隔。'
            : k === 'DEPT135'
              ? '用 + / − 表示峰相位。'
              : k === 'H'
                ? '可只填位移，或补充裂分、偶合常数、积分。'
                : '用逗号、空格或换行分隔峰位。') +
        (sample.demo ? ' 编辑时保留其余示例数据，独立样品请先新建分析。' : '');
    $('toggle').hidden = k === 'multi';
    $('toggle').textContent = '切换到表格';
    $('remove').hidden = !sample.inputs[k];
    input.placeholder = hints[k] || '4.12, 1.25';
    input.value = val ?? drafts[k] ?? sample.inputs[k] ?? '';
    error.textContent = '';
  }
  const keys = () =>
    k === 'H' ? ['x', 'm', 'n', 'j'] : is2D(k) ? ['x', 'y'] : k === 'DEPT135' ? ['x', 'sign'] : ['x'];
  function fromGrid() {
    return [...panel.querySelectorAll('tbody tr')]
      .map((tr) => {
        const v = [...tr.querySelectorAll('input')].map((t) => t.value.trim());
        if (!v.some(Boolean)) return '';
        if (!v[0] || (is2D(k) && !v[1])) throw Error('请补全峰位。');
        if (k === 'H') {
          const parts = [
            v[1],
            v[3] ? 'J = ' + v[3].replace(/hz$/i, '') + ' Hz' : '',
            v[2] ? v[2].replace(/h$/i, '') + 'H' : '',
          ].filter(Boolean);
          return v[0] + (parts.length ? ' (' + parts.join(', ') + ')' : '');
        }
        return is2D(k) ? v.join(', ') : k === 'DEPT135' ? v[1] + v[0] : v[0];
      })
      .filter(Boolean)
      .join('\n');
  }
  function newRow(p = {}) {
    const tr = document.createElement('tr');
    tr.innerHTML =
      keys()
        .map((key, i) => '<td><input aria-label="' + headers(k)[i] + '" value="' + esc(p[key]) + '"></td>')
        .join('') +
      '<td><button class="tiny" title="删除此行">' +
      icon('close') +
      '</button></td>';
    tr.querySelector('button').onclick = () => tr.remove();
    panel.querySelector('tbody').append(tr);
  }
  function text() {
    return mode === 'text' ? input.value : fromGrid();
  }
  $('entrytype').onchange = (e) => {
    try {
      drafts[k] = text();
    } catch (ex) {
      error.textContent = ex.message;
      e.target.value = k;
      return;
    }
    k = e.target.value;
    reset();
  };
  $('toggle').onclick = async () => {
    try {
      error.textContent = '';
      if (mode === 'text') {
        const parsed = input.value.trim()
          ? (await api({ inputs: { [k]: input.value }, preview: true })).spectra[k]
          : [{}];
        panel.innerHTML =
          '<div class="editorgrid"><table><thead><tr>' +
          headers(k)
            .map((h) => '<th>' + h + '</th>')
            .join('') +
          '<th></th></tr></thead><tbody></tbody></table></div><button class="link" id="moreRow">＋ 添加一行</button>';
        parsed.forEach(newRow);
        $('moreRow').onclick = () => {
          newRow();
          panel.querySelector('tbody tr:last-child input').focus();
        };
        panel.hidden = false;
        input.hidden = true;
        mode = 'grid';
        $('toggle').textContent = '切换到文本';
      } else reset(fromGrid());
    } catch (e) {
      error.textContent = e.message;
    }
  };
  $('apply').onclick = async () => {
    try {
      const raw = text().trim();
      if (!raw) throw Error('请填写波谱数据。');
      const checked = await api(
        k === 'multi' ? { multi: raw, preview: true } : { inputs: { [k]: raw }, preview: true },
      );
      if (printed && (sample.demo || Object.keys(sample.inputs).length)) {
        load({ ...blank(), name: '印刷峰表 ' + (get(storeKey, []).length + 1) }, false);
      }
      Object.assign(sample.inputs, checked.inputs);
      kind = Object.keys(checked.inputs)[0];
      for (const key of Object.keys(checked.inputs)) if (sample.imageInfo) delete sample.imageInfo[key];
      if (k === imageKind && picture) temporaryImages[k] = picture;
      if (k === 'multi')
        for (const key of Object.keys(checked.inputs)) {
          if (printed) temporaryImages[key] = picture;
          else delete temporaryImages[key];
        }
      closeBox();
      changed();
      analyzeNow();
    } catch (e) {
      error.textContent = e.message;
    }
  };
  $('remove').onclick = () => {
    delete sample.inputs[k];
    if (sample.imageInfo) delete sample.imageInfo[k];
    delete temporaryImages[k];
    kind = Object.keys(sample.inputs)[0] || 'H';
    closeBox();
    changed();
    if (Object.keys(sample.inputs).length || sample.hrms || sample.formula) analyzeNow();
  };
  reset(initial);
  input.focus();
}
function assign(i) {
  const c = current(),
    assigned = assignments().find((a) => a.peak === i),
    auto = c.assignments[kind]?.find((a) => a.peak === i);
  modal(
    '峰 ' + letter(i) + ' · 手动归属',
    '<p>自动归属　' +
      esc(atomNames(auto)) +
      '<br>' +
      esc(auto?.note) +
      '</p><div class="choices">' +
      c.atoms
        .map(
          (a) =>
            '<label><input type="checkbox" value="' +
            a.id +
            '" ' +
            (assigned?.atoms.includes(a.id) ? 'checked' : '') +
            '>' +
            a.el +
            a.id +
            ' · ' +
            subscript(a.label) +
            '</label>',
        )
        .join('') +
      '</div><p>选择对应的原子编号，可多选。氢谱按所连重原子标注。手动结果标 *，作为本地批注保存。更改波谱或样品条件后将重新自动归属。保存后可在结构验证中查看核对结果。</p><div id="assignmentError" class="error"></div><footer><button id="restore" class="link">恢复自动归属</button><div class="grow"></div><button class="btn primary" id="manual">保存归属</button></footer>',
  );
  async function set(auto) {
    const ids = [...$('content').querySelectorAll('input:checked')].map((b) => +b.value);
    const changes = structuredClone(sample.edits),
      edits = ((changes[c.smiles] ??= {})[kind] ??= {});
    if (auto) delete edits[i];
    else edits[i] = ids;
    $('manual').disabled = $('restore').disabled = true;
    try {
      const updated = await api({ ...sample, edits: changes });
      if (!$('modal').open || !$('manual')) return;
      sample.edits = changes;
      result = updated;
      if (sample.demo) {
        sample.demo = false;
        sample.id = crypto.randomUUID();
      }
      closeBox();
      persist();
      record();
      why = 'verify';
      pick = i;
      render();
      toast(auto ? '已恢复自动归属' : '已核对手动归属，请查看结构验证');
    } catch (e) {
      if ($('manual')) {
        $('manual').disabled = $('restore').disabled = false;
        $('assignmentError').textContent = e.message;
      }
    }
  }
  $('restore').onclick = () => set(true);
  $('manual').onclick = () => set(false);
}
function locate(id) {
  const matches = [];
  for (const k of [kind, ...Object.keys(result.spectra).filter((k) => k !== kind)]) {
    for (const a of assignments(k)) if (a.atoms.includes(id)) matches.push([k, a.peak]);
  }
  if (!matches.length) {
    toast('该原子暂无自动归属，可在峰表中手动指定');
    return;
  }
  let idx = matches.findIndex(([k, i]) => k === kind && i === pick);
  const [k, i] = matches[(idx + 1) % matches.length];
  if (k !== kind) {
    kind = k;
    domain = null;
    render();
  }
  select(i, true);
  toast(
    '原子 ' +
      id +
      ' · ' +
      types[k] +
      ' 峰 ' +
      letter(i) +
      (matches.length > 1 ? ' · 再次点击切换关联峰' : ''),
  );
}
function nameDialog(fresh) {
  modal(
    fresh ? '新建分析' : '修改样品名称',
    '<label>样品名称<input id="newname" maxlength="50" value="' +
      esc(fresh ? '未知样品 ' + String(get(storeKey, []).length + 1).padStart(2, '0') : sample.name) +
      '"></label>' +
      (fresh && dirty ? '<p>当前未解析的修改将被替换。</p>' : '') +
      '<footer><button class="btn" data-do="close">取消</button><button id="confirmName" class="btn primary">' +
      (fresh ? '创建样品' : '保存') +
      '</button></footer>',
  );
  $('newname').select();
  $('newname').onkeydown = (e) => {
    if (e.key === 'Enter') $('confirmName').click();
  };
  $('confirmName').onclick = () => {
    const name = $('newname').value.trim() || '未命名样品';
    if (fresh) load({ ...blank(), name }, false);
    else {
      sample.name = name;
      sample.demo = false;
      persist();
      record();
      closeBox();
      render();
    }
  };
}
function compare() {
  modal(
    '候选结构对比',
    '<p>点击候选查看对应归属。分数综合已提供的信号，无法排除搜索范围之外的结构。</p>' +
      result.candidates
        .map(
          (c, i) =>
            '<button class="box comparison ' +
            (page === i ? 'selected' : '') +
            '"' +
            at('choose', i) +
            '><span class="mini">' +
            molecule(c, [], null)
              .replaceAll('data-atom=', 'data-preview=')
              .replaceAll('tabindex="0" role="button"', '') +
            '</span><span><b>' +
            esc(c.name) +
            '　' +
            c.score +
            ' 分</b><small>' +
            subscript(c.formula) +
            ' · ' +
            (c.generated ? '开链枚举' : '参考模型') +
            '</small><small>' +
            esc(
              c.conflicts.find((t) => !t.includes('上限')) ||
                c.support.find((t) => t.includes('归属')) ||
                '请结合实验复核。',
            ) +
            '</small></span>' +
            icon('right') +
            '</button>',
        )
        .join(''),
  );
}
function listExamples() {
  modal(
    '示例库',
    '<p>以下是用于演示的模拟峰表。打开示例会替换当前工作台内容，已解析的个人样品可从分析记录恢复。</p>' +
      examples
        .map(
          (s, i) =>
            '<button class="box"' +
            at('example', i) +
            '><span><b>' +
            s.desc +
            '</b><small>' +
            Object.keys(s.inputs)
              .map((k) => types[k])
              .join(' · ') +
            '</small></span>' +
            icon('right') +
            '</button>',
        )
        .join(''),
  );
}
function historyDialog() {
  const rec = get(storeKey, []);
  modal(
    '分析记录',
    '<p>最近 40 个已解析样品保存在本机当前浏览器。打开记录后会按当前规则重新计算。</p>' +
      (rec
        .map(
          (s, i) =>
            '<div class="row"><button class="box"' +
            at('reopen', i) +
            '><span><b>' +
            esc(s.name) +
            '</b>　' +
            subscript(esc(s.formula)) +
            '<small>' +
            new Date(s.time).toLocaleString('zh-CN') +
            '　' +
            Object.keys(s.inputs)
              .map((k) => types[k])
              .join(' · ') +
            '</small></span>' +
            icon('right') +
            '</button><button class="tiny" title="移除记录"' +
            at('discard', i) +
            '>' +
            icon('trash') +
            '</button></div>',
        )
        .join('') || empty('history', '还没有保存的分析。示例数据不会自动加入记录。')),
  );
}
function guide() {
  modal(
    '使用指南',
    [
      [
        '01　创建独立样品',
        '初次打开显示模拟数据。请先点「新建分析」，再填写自己的条件。分子式可留空，有 HRMS 时选择离子形式后可尝试推式。当前枚举限中性质量不超过 600 Da 的 CHNO 分子，质量容差 ±5 ppm。',
      ],
      [
        '02　输入数据',
        '粘贴一张谱图，系统尝试读取线性横轴、定位主谱并提取峰位。识别不可靠时用两个刻度手动校准。Mac 本地服务版会尝试读取长截图中的印刷峰表，请分题核对后导入。多张同一样品的谱图可同时拖入。识别后请对照原图核对弱峰、溶剂、零点附近被屏蔽的信号和自动合并的多重峰，另行补充积分、裂分与 J。二维谱请输入坐标。',
      ],
      [
        '03　读取结果',
        '查看器按峰表重绘，峰形与高度仅用于示意。氢谱的分裂间距按 J 和频率绘制，未填频率时按 400 MHz。拖动横向区间放大。点击峰、表格行或原子可联动，重复点击原子可切换不同谱图中的归属。',
      ],
      [
        '04　理解候选',
        '先按分子式筛选教学参考结构，再对核磁峰做一对一匹配。部分开链含氧分子支持额外枚举（1–6 个碳、1–2 个氧，不含其他杂原子，饱和或仅有一个羰基，无过氧键）。另可对少数含氟醚氢谱检验氢氟偶合假设。最多显示 5 项。分数用于相对比较，不能用来确认未知物身份。',
      ],
      [
        '05　核对证据',
        '结构验证使用氢谱、碳谱、DEPT、COSY、HSQC、HMBC 和部分 IR、MS 信息。其他谱图提供基础解读。暂不自动确定立体构型。手动归属会单独核对，保留原始匹配分。编辑输入后会重置。',
      ],
      [
        '06　保存与隐私',
        '截图在浏览器中读峰，印刷峰表文字识别仅在 Mac 本地服务版可用。不调用云端模型。峰表、样品信息和归属保存在当前浏览器的本地存储，原始截图不保存。导出报告可打印或另存 PDF。',
      ],
    ]
      .map(([title, body]) => '<article><b>' + title + '</b><p>' + body + '</p></article>')
      .join('') +
      '<footer><button class="btn" data-do="examples">查看示例</button><button class="btn primary" data-do="close">知道了</button></footer>',
  );
}
function report() {
  const c = current(),
    r = result;
  if (!r) return;
  $('print').innerHTML =
    '<b>SpectraAI　/　波谱解析报告</b><h1>' +
    esc(sample.name) +
    '</h1><p>' +
    new Date().toLocaleString('zh-CN') +
    (sample.demo ? ' · 模拟示例' : '') +
    '</p><p>输入分子式　' +
    (subscript(esc(r.formula)) || '未知') +
    '　精确质量 ' +
    (r.mass ?? '—') +
    ' Da　DBE ' +
    (r.dbe ?? '—') +
    '　溶剂 ' +
    esc(sample.solvent || '—') +
    '　频率 ' +
    esc(sample.frequency || '—') +
    ' MHz</p>' +
    (sample.hrms ? '<p>HRMS ' + esc(sample.hrms) + '　' + esc(sample.adduct) + '</p>' : '') +
    assessmentNote(r) +
    evidence('请核对', r.warnings, true) +
    (r.formulas.length
      ? '<p>质量候选　' + r.formulas.map((f) => f.formula + ' (' + f.ppm + ' ppm)').join('、') + '</p>'
      : '') +
    (c
      ? '<article><h2>选中候选　' +
        esc(c.name) +
        ' · ' +
        c.formula +
        '　匹配分 ' +
        c.score +
        '</h2>' +
        molecule(c, [], null) +
        '<p>SMILES　' +
        esc(c.smiles) +
        '</p></article>' +
        verification(c) +
        '<h2>候选比较</h2>' +
        r.candidates
          .map((t) => '<p>' + esc(t.name) + '　' + esc(t.smiles) + '　' + t.score + ' 分</p>')
          .join('')
      : '<p>无可用候选结构。</p>') +
    Object.keys(r.spectra)
      .map((k) => '<h2>' + types[k] + ' 峰归属</h2>' + table(k, true))
      .join('') +
    '<p>* 为手动归属。氢信号标注其所连重原子。</p><h2>解析过程</h2>' +
    r.steps.map((s) => '<article><b>' + esc(s.title) + '</b><p>' + esc(s.body) + '</p></article>').join('') +
    '<p>本报告由有限教学模型和规则生成，需对照原始实验数据复核。</p>';
  window.print();
}
function acceptScans(panels) {
  if (!sample.demo && (panels.some((d) => sample.inputs[d.type]) || Object.keys(sample.edits).length))
    return false;
  if (sample.demo)
    load({ ...blank(), name: '截图样品 ' + String(get(storeKey, []).length + 1).padStart(2, '0') }, false);
  sample.imageInfo ||= {};
  if (panels.some((d) => d.type === 'IR')) sample.microns = panels.some((d) => d.microns);
  if (panels.some((d) => d.skipped)) sample.partial = true;
  for (const d of panels) {
    if (d.type === 'H') sample.photoAxis = d.frequency || null;
    if (panels.length === 1 && !Object.keys(sample.inputs).length) {
      if (d.formula && !$('formula').value.trim()) $('formula').value = d.formula;
      if (d.frequency && !$('frequency').value) $('frequency').value = d.frequency;
    }
    sample.inputs[d.type] = d.text;
    temporaryImages[d.type] = d.preview;
    sample.imageInfo[d.type] = d.labels;
  }
  kind = panels[0].type;
  changed();
  analyzeNow();
  return true;
}

async function multiple(files) {
  if (files.length === 1) {
    digitize(files[0]);
    return;
  }
  if (files.length > 4) {
    toast('同一样品最多合并四张图');
    return;
  }
  modal('同一样品 · 多图联合解析', '<p>正在识别坐标与峰位…</p>');
  const token = $('content').firstChild;
  const drafts = [],
    lines = [];
  let valid = true;
  for (const file of files) {
    if (!$('modal').open || $('content').firstChild !== token) return;
    try {
      if (!/^image\/(png|jpeg|webp|bmp)$/i.test(file.type) || file.size > 25 * 1024 * 1024) throw Error();
      const img = await createImageBitmap(file);
      const canvas = document.createElement('canvas');
      const scale = Math.min(
        1,
        3200 / img.width,
        3400 / img.height,
        Math.sqrt(6800000 / (img.width * img.height)),
      );
      canvas.width = Math.round(img.width * scale);
      canvas.height = Math.round(img.height * scale);
      const ctx = canvas.getContext('2d');
      ctx.fillStyle = '#fff';
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
      img.close();
      const results = window.analyzePixels(ctx.getImageData(0, 0, canvas.width, canvas.height));
      if (!panelsReady(results)) throw Error();
      const preview = canvas.toDataURL();
      drafts.push(...results.map((p) => ({ ...p, preview })));
      lines.push(
        '<article><b>' +
          esc(file.name) +
          '</b><p>' +
          results
            .map((d) => types[d.type] + ' · ' + d.values.length + ' 组峰 · ' + d.labels + ' 个刻度')
            .join('，') +
          '</p></article>',
      );
    } catch {
      valid = false;
      lines.push('<article><b>' + esc(file.name) + '</b><p>自动读图失败，请单独上传并校准。</p></article>');
    }
  }
  if (!$('modal').open || $('content').firstChild !== token) return;
  let msg = '';
  if (new Set(drafts.map((d) => d.type)).size !== drafts.length)
    msg = '存在相同类型的谱图，请只保留一张同类谱。';
  else if (!sample.demo && (drafts.some((d) => sample.inputs[d.type]) || Object.keys(sample.edits).length))
    msg = '与当前数据冲突，请新建分析后再合并。';
  $('content').innerHTML =
    '<p>请确认图片属于同一样品。不同化合物的峰表不能合并。</p>' +
    lines.join('') +
    '<div class="error">' +
    msg +
    '</div><footer><button class="btn" data-do="close">取消</button><button class="btn primary" id="combine" ' +
    (msg || !valid ? 'disabled' : '') +
    '>确认并解析</button></footer>';
  $('combine').onclick = () => {
    closeBox();
    acceptScans(drafts);
  };
}
$('many').onchange = () => {
  const files = [...$('many').files];
  $('many').value = '';
  if (files.length) multiple(files);
};

function digitize(file, reviewOnly = false) {
  window.openDigitizer({
    type: ['H', 'C', 'IR', 'MS'].includes(kind) ? kind : 'H',
    file,
    reviewOnly,
    onPrinted: (block, preview) => {
      const text = Object.entries(block.inputs)
        .map(([k, s]) => (k === 'H' ? '¹H' : '¹³C') + ' NMR ' + s)
        .join('\n');
      editSample('multi', text, preview, block);
    },
    onAutomatic: (drafts, preview) =>
      (sample.demo || !Object.keys(sample.inputs).length) &&
      acceptScans(drafts.map((d) => ({ ...d, preview }))),
    onConfirm: (k, txt, preview, labelCount, microns, photo) => {
      if (!sample.demo && (Object.keys(sample.edits).length || sample.inputs[k])) return false;
      return acceptScans([{ type: k, text: txt, preview, labels: labelCount || 2, microns, ...photo }]);
    },
    onImport: (k, txt, preview) => {
      if (sample.demo) load(blank(), false);
      editSample(k, txt, preview);
    },
  });
}
document.addEventListener('paste', (e) => {
  if (document.querySelector('dialog[open]')) return;
  if (e.clipboardData.files.length > 1) {
    e.preventDefault();
    multiple([...e.clipboardData.files]);
    return;
  }
  let f = [...e.clipboardData.files].find((f) => f.type.startsWith('image/'));
  if (f) {
    e.preventDefault();
    digitize(f);
  }
});
document.addEventListener('dragover', (e) => {
  if (!document.querySelector('dialog[open]') && e.dataTransfer.types.includes('Files')) {
    e.preventDefault();
    document.body.classList.add('drag');
  }
});
document.addEventListener('dragleave', (e) => {
  if (!e.relatedTarget) document.body.classList.remove('drag');
});
document.addEventListener('drop', (e) => {
  document.body.classList.remove('drag');
  if (document.querySelector('dialog[open]')) return;
  e.preventDefault();
  if (e.dataTransfer.files.length > 1) {
    multiple([...e.dataTransfer.files]);
    return;
  }
  const f = e.dataTransfer.files[0];
  if (f?.type.startsWith('image/')) digitize(f);
  else toast('请拖入一张谱图图片');
});
function zoomBy(ratio) {
  if (!view || !rows().length) return;
  const [low, high] = view.full,
    span = Math.max(0.002, (view.max - view.min) * ratio);
  if (span >= high - low) domain = null;
  else {
    const center = rows()[pick].x,
      a = Math.max(low, Math.min(high - span, center - span / 2));
    domain = [a, a + span];
  }
  plot();
}
document.addEventListener('click', async (e) => {
  const atom = e.target.closest('#mol [data-atom]');
  if (atom) {
    locate(+atom.dataset.atom);
    return;
  }
  const btn = e.target.closest('[data-do]');
  if (!btn || btn.disabled) return;
  const { do: op, i } = btn.dataset;
  switch (op) {
    case 'desk':
      window.scrollTo(0, 0);
      break;
    case 'new':
      nameDialog(true);
      break;
    case 'rename':
      nameDialog(false);
      break;
    case 'bench':
      window.benchOpen().catch(() => toast('请重启工作台以载入测试集'));
      break;
    case 'examples':
      listExamples();
      break;
    case 'compare':
      compare();
      break;
    case 'choose':
      page = +i;
      closeBox();
      renderActive();
      why = 'verify';
      explain();
      $('steps').scrollTop = 0;
      break;
    case 'recalibrate':
      closeBox();
      digitize(temporaryImages[kind], true);
      break;
    case 'original':
      modal(
        types[kind] + ' · 截图对照',
        '<img id="originalshot" alt="谱图截图"><p>仅供本次对照。刷新页面后保留峰表，清除截图。</p><pre>' +
          esc(sample.inputs[kind]) +
          '</pre><footer><button class="btn primary" data-do="recalibrate">重新校准</button><button class="btn primary" data-do="edit">编辑峰表</button></footer>',
      );
      $('originalshot').src = temporaryImages[kind];
      break;
    case 'example':
      example(+i);
      break;
    case 'history':
      historyDialog();
      break;
    case 'reopen':
      load(get(storeKey, [])[+i]);
      break;
    case 'discard': {
      const list = get(storeKey, []);
      if (confirm('从历史记录中移除「' + list[+i].name + '」？')) {
        list.splice(+i, 1);
        save(storeKey, list);
        historyDialog();
      }
      break;
    }
    case 'help':
      guide();
      break;
    case 'clearInfo':
      fields.forEach((k) => ($(k).value = k === 'adduct' ? 'M' : ''));
      changed();
      break;
    case 'add':
      editSample();
      break;
    case 'edit':
      editSample(i || kind);
      break;
    case 'multiimage':
      $('many').click();
      break;
    case 'image':
      digitize();
      break;
    case 'tab':
      kind = i;
      pick = 0;
      domain = null;
      render();
      break;
    case 'run':
      analyzeNow();
      break;
    case 'select':
      select(+i);
      break;
    case 'map':
      assign(+i);
      break;
    case 'prev':
    case 'next':
      page += op === 'prev' ? -1 : 1;
      renderActive();
      explain();
      $('steps').scrollTop = 0;
      break;
    case 'steps':
    case 'verify':
      why = op;
      explain();
      $('steps').scrollTop = 0;
      break;
    case 'adopt':
      $('formula').value = i;
      changed();
      analyzeNow();
      break;
    case 'copy':
      try {
        await navigator.clipboard.writeText(current().smiles);
        toast('已复制 SMILES');
      } catch {
        toast('请选中 SMILES 文本复制');
      }
      break;
    case 'reset':
      domain = null;
      plot();
      break;
    case 'expand':
      $('viewer').classList.toggle('expanded');
      break;
    case 'zoomin':
      zoomBy(0.48);
      break;
    case 'zoomout':
      zoomBy(2.1);
      break;
    case 'export':
      report();
      break;
    case 'close':
      closeBox();
      break;
  }
});
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && !document.querySelector('dialog[open]')) $('viewer').classList.remove('expanded');
  if (['Enter', ' '].includes(e.key) && e.target.matches('tr[data-do],[data-atom]')) {
    e.preventDefault();
    e.target.dispatchEvent(new MouseEvent('click', { bubbles: true }));
  }
});
const saved = get(draftKey, null);
if (saved) load(saved);
else example(0);
