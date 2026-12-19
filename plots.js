// Draw only from an input peak list. Line widths and amplitudes are schematic.
const shades = [
  ['#008b80', '#def6ef'],
  ['#416cce', '#e9efff'],
  ['#be7314', '#fff0d9'],
  ['#9051c7', '#f4ebff'],
  ['#c34965', '#ffe6ec'],
  ['#247fa3', '#e2f5fd'],
];
const tone = (i) => '--col:' + shades[i % 6][0] + ';--tone:' + shades[i % 6][1];
const letter = (i) => (i < 26 ? String.fromCharCode(65 + i) : String(i + 1));
const subscript = (s) => String(s).replace(/\d/g, (n) => '₀₁₂₃₄₅₆₇₈₉'[n]);
const unit = (k) => (k === 'IR' ? 'cm⁻¹' : k === 'MS' ? 'm/z' : k === 'UV' ? 'nm' : 'ppm');
const prec = (k, x) => (k === 'H' ? x.toFixed(2) : k === 'C' ? x.toFixed(1) : String(x));
function mulLines(p, hz) {
  const m = { s: 1, d: 2, t: 3, q: 4, quint: 5, quin: 5, sext: 6, sept: 7, hept: 7 };
  let a = [[0, 1]],
    j = String(p.j || '')
      .split(',')
      .map(Number),
    groups = m[p.m] ? [p.m] : [...(p.m || '')];
  for (let i = 0; i < groups.length; i++) {
    if (!j[i] || !m[groups[i]]) continue;
    const n = m[groups[i]],
      b = [];
    for (let [dx, r] of a) {
      let intensity = r / Math.pow(2, n - 1);
      for (let k = 0; k < n; k++) {
        b.push([dx + ((k - (n - 1) / 2) * j[i]) / hz, intensity]);
        intensity *= (n - 1 - k) / (k + 1);
      }
    }
    a = b;
  }
  return a;
}
function ticks(min, max, count) {
  const raw = (max - min) / count,
    u = 10 ** Math.floor(Math.log10(raw)),
    step = u * [1, 2, 2.5, 5, 10].find((n) => n >= raw / u - 1e-6),
    values = [];
  for (let x = Math.ceil(min / step - 1e-7) * step; x <= max + step / 1000 && values.length < 60; x += step)
    values.push(+x.toPrecision(9));
  return values;
}
function drawPlot(root, k, rows, current, domain, hz, choose, zoom) {
  const w = root.clientWidth,
    h = root.clientHeight;
  if (!w || !rows.length) return;
  const two = rows[0].y != null,
    ir = k === 'IR',
    ms = k === 'MS',
    uv = k === 'UV',
    rev = !(ms || uv),
    neg = k === 'DEPT135';
  const left = two ? 48 : 14,
    right = w - 14,
    base = neg ? h * 0.53 : ir ? 36 : h - 44,
    top = 34,
    end = h - 39;
  const xs = rows.map((p) => p.x),
    lo = Math.min(...xs),
    hi = Math.max(...xs);
  const pad = k === 'H' || two ? 0.5 : ir ? 150 : ms ? 10 : uv ? 20 : 12;
  const full = [
    Math.min(lo - pad, ir ? 400 : uv ? 200 : 0) < 0 && lo >= 0
      ? ir
        ? Math.min(400, lo * 0.95)
        : 0
      : Math.min(lo - pad, ir ? 400 : uv ? 200 : 0),
    Math.max(ir ? 4000 : uv ? 400 : k === 'H' || two ? 5 : 0, Math.ceil((hi + pad) / pad) * pad),
  ];
  let [min, max] = domain || full;
  const X = (x) => left + ((right - left) * (rev ? max - x : x - min)) / (max - min),
    delta = (x) =>
      rev
        ? max - ((x - left) / (right - left)) * (max - min)
        : min + ((x - left) / (right - left)) * (max - min);
  const ymax = two ? Math.max(...rows.map((p) => p.y)) : 1,
    ymin = two ? Math.min(0, ...rows.map((p) => p.y)) : 0,
    yhi = Math.max(ymax * 1.1, ymin + 1);
  const Y = (y) => top + ((y - ymin) / (yhi - ymin)) * (end - top);
  const line = (a, b, c, d, col = '#e8edf2', width = 1, attr = '') =>
    '<path d="M' +
    a +
    ' ' +
    b +
    'L' +
    c +
    ' ' +
    d +
    '" stroke="' +
    col +
    '" stroke-width="' +
    width +
    '" ' +
    attr +
    '/>';
  const label = (x, y, t, attr = '') =>
    '<text x="' +
    x +
    '" y="' +
    y +
    '" text-anchor="middle" fill="#687b91" font-size="11.5" ' +
    attr +
    '>' +
    t +
    '</text>';
  let grid = '',
    marks = '',
    curve = '';
  const ticksX = ticks(min, max, (right - left) / (w > 500 ? 51 : 44));
  for (const x of ticksX) {
    grid +=
      line(X(x), top - 7, X(x), end, '#edf1f5') +
      line(X(x), end, X(x), end + 4, '#c3ced8') +
      label(X(x), end + 18, x);
  }
  if (two) {
    for (const y of ticks(ymin, yhi, 6)) grid += line(left, Y(y), right, Y(y)) + label(left - 20, Y(y), y);
    grid += label(left - 19, 14, ['HSQC', 'HMBC'].includes(k) ? '¹³C' : '¹H');
  } else
    for (let i = 0; i <= 4; i++) {
      const y = top + ((end - top) * i) / 4;
      grid += line(left, y, right, y, '#e9eff3', 1, 'stroke-dasharray="3 4"');
    }
  grid +=
    line(left, end, right, end, '#c7d2de') +
    label(w / 2, h - 1, ms ? 'm/z' : ir ? '波数 (cm⁻¹)' : uv ? 'λ (nm)' : two ? 'δ ¹H (ppm)' : 'δ (ppm)');
  const lines = rows.map((p) => (k === 'H' ? mulLines(p, hz || 400) : [[0, 1]]));
  const heights = rows.map((p, i) => Math.max(...lines[i].map((t) => t[1])) * (p.n || 1));
  const highest = Math.max(...heights);
  const positions = rows.map((p, i) => {
    const height =
      (ir ? end - base - 38 : base - top - 21) *
      Math.pow(heights[i] / highest, 0.47) *
      (p.sign === '-' ? -1 : 1);
    return { x: X(p.x), y: two ? Y(p.y) : base + (ir ? 1 : -1) * height, idx: i };
  });
  if (!two) curve += line(left, base, right, base, '#168d85', 1.4);
  let occupied = [];
  for (const { x, y, idx: i } of [...positions].sort((a, b) => (b.idx === current) - (a.idx === current))) {
    const p = rows[i],
      selected = current === i,
      [color, pale] = shades[i % 6];
    if (x < left - 1 || x > right + 1) continue;
    if (selected && !two)
      grid +=
        '<rect x="' +
        (x - 16) +
        '" y="' +
        (top - 8) +
        '" width="32" height="' +
        (end - top + 8) +
        '" rx="5" fill="' +
        pale +
        '" opacity=".62"/>';
    if (two) {
      curve +=
        '<ellipse cx="' +
        x +
        '" cy="' +
        y +
        '" rx="8" ry="5" fill="' +
        pale +
        '" stroke="' +
        color +
        '" stroke-width="' +
        (selected ? 2 : 1) +
        '"/><ellipse cx="' +
        x +
        '" cy="' +
        y +
        '" rx="4" ry="2.5" fill="' +
        color +
        '"/>';
    } else if (ms) curve += line(x, base, x, y, selected ? color : '#0b887e', 2);
    else {
      const maxWeight = Math.max(...lines[i].map((l) => l[1]));
      const peaks = lines[i].map(([d, m]) => [X(p.x + d), m / maxWeight]);
      const wid = ir
        ? Math.max(2, ((right - left) * 18) / (max - min))
        : uv
          ? 11
          : Math.max(0.44, ((right - left) * (k === 'H' ? 0.0019 : 0.08)) / (max - min));
      const r = Math.min(wid * 14, w),
        a = Math.max(left, Math.min(...peaks.map((t) => t[0])) - r),
        b = Math.min(right, Math.max(...peaks.map((t) => t[0])) + r);
      const pts = [];
      for (let px = a; px <= b; px += Math.max(0.17, (b - a) / 1200)) {
        const val = peaks.reduce((s, [pos, v]) => s + v / (1 + ((pos - px) / wid) ** 2), 0);
        pts.push([px, val]);
      }
      let high = Math.max(0.00001, ...pts.map((t) => t[1]));
      const d =
        'M' +
        a +
        ' ' +
        base +
        pts
          .map(([px, v]) => 'L' + px.toFixed(2) + ' ' + (base + ((y - base) * v) / high).toFixed(2))
          .join(' ') +
        'L' +
        b +
        ' ' +
        base;
      curve +=
        '<path d="' +
        d +
        '" fill="' +
        color +
        '" fill-opacity=".075" stroke="' +
        (rows.length <= 6 ? color : '#098d80') +
        '" stroke-width="1.55" stroke-linejoin="round"/>';
    }
    const tx = Math.max(left + 18, Math.min(right - 20, x)),
      ty = two ? y - 18 : ir || p.sign === '-' ? y + 19 : y - 19;
    const show =
      selected ||
      (!occupied.some((q) => Math.abs(q[0] - tx) < 68 && Math.abs(q[1] - ty) < 31) &&
        rows.length < 25 &&
        w > 270);
    if (show) {
      occupied.push([tx, ty]);
      const t = letter(i) + '  ' + prec(k, p.x),
        bw = t.length * 6.7 + 14;
      marks +=
        '<g data-pk="' +
        i +
        '"><rect x="' +
        (tx - bw / 2) +
        '" y="' +
        (ty - 12) +
        '" rx="6" width="' +
        bw +
        '" height="23" fill="' +
        (selected ? color : pale) +
        '"/>' +
        label(tx, ty + 3.5, t, 'style="font-weight:600;fill:' + (selected ? 'white' : color) + '"') +
        '</g>';
    }
  }
  root.innerHTML =
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' +
    w +
    ' ' +
    h +
    '" role="img" aria-label="依据输入峰表重建的谱图">' +
    grid +
    curve +
    marks +
    '<rect id="rubber" y="20" height="' +
    (end - 20) +
    '" fill="#119884" opacity=".14" pointer-events="none"/><path id="tracker" stroke="#8298a8" stroke-dasharray="3 3" pointer-events="none"/></svg><div class="tooltip" hidden></div>';
  let start, pressed;
  const svg = root.firstChild,
    tip = root.lastChild,
    rubber = svg.querySelector('#rubber'),
    tracker = svg.querySelector('#tracker');
  const point = (e) => Math.max(left, Math.min(right, e.clientX - svg.getBoundingClientRect().left));
  const nearest = (e) => {
    const x = point(e),
      y = e.clientY - svg.getBoundingClientRect().top;
    return positions
      .map((a) => ({ ...a, dist: Math.hypot(x - a.x, two ? y - a.y : 0) }))
      .sort((a, b) => a.dist - b.dist)[0];
  };
  svg.onpointerdown = (e) => {
    if (e.button !== 0) return;
    start = point(e);
    pressed = e.target.closest('[data-pk]')?.dataset.pk;
    svg.setPointerCapture(e.pointerId);
  };
  svg.onpointermove = (e) => {
    const x = point(e),
      p = nearest(e),
      v = rows[p.idx];
    if (start != null) {
      rubber.setAttribute('x', Math.min(x, start));
      rubber.setAttribute('width', Math.abs(x - start));
      tip.hidden = true;
      return;
    }
    tracker.setAttribute('d', 'M' + x + ' 20V' + end);
    tip.hidden = false;
    tip.style.left = Math.max(78, Math.min(w - 78, x)) + 'px';
    tip.style.top = Math.max(50, e.clientY - svg.getBoundingClientRect().top - 10) + 'px';
    tip.textContent =
      p.dist < 12
        ? [letter(p.idx), v.x, two ? '↔ ' + v.y : '', unit(k), v.m, v.n ? v.n + 'H' : '']
            .filter(Boolean)
            .join(' ')
        : delta(x).toFixed(2) + ' ' + unit(k);
  };
  svg.onpointerleave = () => {
    tip.hidden = true;
    tracker.removeAttribute('d');
  };
  svg.onpointercancel = () => {
    start = null;
    rubber.setAttribute('width', 0);
  };
  svg.onpointerup = (e) => {
    if (start == null) return;
    let x = point(e),
      a = start;
    start = null;
    rubber.setAttribute('width', 0);
    if (Math.abs(x - a) > 10 && max - min > 0.005) zoom([delta(a), delta(x)].sort((a, b) => a - b));
    else if (pressed != null || nearest(e).dist < 22)
      choose(pressed != null ? Number(pressed) : nearest(e).idx);
  };
  return { full, min, max };
}
function molecule(cand, assignments, pick) {
  const { atoms, bonds } = cand;
  const minX = Math.min(...atoms.map((a) => a.x)),
    maxX = Math.max(...atoms.map((a) => a.x)),
    minY = Math.min(...atoms.map((a) => a.y)),
    maxY = Math.max(...atoms.map((a) => a.y));
  const W = (maxX - minX) * 80 + 98,
    H = Math.max(118, (maxY - minY) * 80 + 70);
  const xy = (id) => {
    let a = atoms.find((a) => a.id === id);
    return [(a.x - minX) * 80 + 49, H / 2 + ((maxY + minY) / 2 - a.y) * 80];
  };
  let drawing = '';
  for (let [i, j, order] of bonds) {
    const [x, y] = xy(i),
      [u, v] = xy(j),
      len = Math.hypot(x - u, y - v);
    for (let q = 0; q < order; q++) {
      const d = 6 * (q - (order - 1) / 2),
        dx = ((y - v) * d) / len,
        dy = ((u - x) * d) / len;
      drawing +=
        '<path stroke="#243952" stroke-width="2.5" stroke-linecap="round" d="M' +
        (x + dx) +
        ' ' +
        (y + dy) +
        ' L' +
        (u + dx) +
        ' ' +
        (v + dy) +
        '"/>';
    }
  }
  for (const a of atoms) {
    const [x, y] = xy(a.id),
      matches = assignments.filter((s) => s.atoms.includes(a.id)),
      active = matches.find((s) => s.peak === pick),
      idx = (active || matches[0])?.peak;
    const [color, bg] = idx != null ? shades[idx % 6] : ['#536176', '#fff'];
    let txt = subscript(a.label || a.el);
    if (a.x === minX && a.h > 0 && txt.startsWith(a.el + 'H')) txt = txt.slice(a.el.length) + a.el;
    const fg = a.el === 'O' ? '#db4b42' : a.el === 'N' ? '#315aba' : idx != null ? color : '#132b44';
    const r = txt.length === 1 ? 13 : txt.length === 2 ? 19 : 24;
    drawing +=
      '<g data-atom="' +
      a.id +
      '" transform="translate(' +
      x +
      ',' +
      y +
      ')" tabindex="0" role="button" aria-label="' +
      a.el +
      a.id +
      '"><title>' +
      a.el +
      a.id +
      ' ' +
      txt +
      '</title><circle r="' +
      r +
      '" fill="white"/><circle r="' +
      r +
      '" fill="' +
      (active ? bg : 'white') +
      '" stroke="' +
      (active ? color : 'none') +
      '" stroke-width="1.6"/><text text-anchor="middle" y="6.5" font-size="19" font-weight="600" fill="' +
      fg +
      '">' +
      txt +
      '</text><text font-size="12" fill="' +
      color +
      '" font-weight="500" x="' +
      (r - 4) +
      '" y="' +
      (-r + 3) +
      '">' +
      a.id +
      '</text></g>';
  }
  return (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' +
    W +
    ' ' +
    H +
    '" aria-label="带原子编号的候选结构">' +
    drawing +
    '</svg>'
  );
}
