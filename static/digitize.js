/* Browser digitizer. Optional printed-text recognition runs on localhost. */
(() => {
  'use strict';
  const kinds = {
    H: ['¹H NMR', 'ppm', 2, 10, 0],
    C: ['¹³C NMR', 'ppm', 1, 200, 0],
    IR: ['IR', 'cm⁻¹', 0, 4000, 400],
    MS: ['MS', 'm/z', 2, 0, 200],
  };
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

  // Retain long connected traces and slender sticks, excluding ordinary labels.
  // A user-drawn crop can separate the trace from legends, axes or annotations.
  function envelope({ data, width: w, height: h }, dips) {
    const n = w * h,
      mask = new Uint8Array(n);
    const colors = [0, 1, 2].map(() => new Uint32Array(256));
    for (let i = 0; i < n; i += 13) {
      for (let c = 0; c < 3; c++) colors[c][data[4 * i + c]]++;
    }
    const [r, g, b] = colors.map((hist) => hist.indexOf(Math.max(...hist)));
    for (let i = 0, j = 0; i < n; i++, j += 4)
      mask[i] =
        Math.max(Math.abs(data[j] - r), Math.abs(data[j + 1] - g), Math.abs(data[j + 2] - b)) > 72 ? 1 : 0;
    const y = new Float32Array(w),
      queue = new Int32Array(n);
    for (let i = 0; i < n; i++) {
      if (!mask[i]) continue;
      let head = 0,
        tail = 1,
        l = w,
        t = h,
        right = 0,
        bottom = 0;
      mask[i] = 0;
      queue[0] = i;
      while (head < tail) {
        const idx = queue[head++],
          x = idx % w,
          row = Math.floor(idx / w);
        l = Math.min(l, x);
        right = Math.max(right, x);
        t = Math.min(t, row);
        bottom = Math.max(bottom, row);
        for (let dy = -w; dy <= w; dy += w) {
          for (let dx = x === 0 ? 0 : -1; dx <= (x === w - 1 ? 0 : 1); dx++) {
            const p = idx + dx + dy;
            if (mask[p]) {
              mask[p] = 0;
              queue[tail++] = p;
            }
          }
        }
      }
      const sw = right - l + 1,
        sh = bottom - t + 1;
      if (sh < 3 || (sw < w * 0.07 && (sh < Math.max(6, h * 0.04) || sh < sw * 2))) continue;
      for (let j = 0; j < tail; j++) {
        const x = queue[j] % w,
          row = Math.floor(queue[j] / w);
        y[x] = Math.max(y[x], dips ? row + 1 : h - row);
      }
    }
    // Interpolate between pieces of an interrupted line; leave isolated sticks separate.
    const populated = y.reduce((count, v) => count + (v > 0), 0);
    if (populated > w * 0.45) {
      let left = -1;
      for (let x = 0; x < w; x++) {
        if (!y[x]) continue;
        for (let j = left + 1; j < x; j++)
          y[j] = left < 0 ? y[x] : y[left] + ((y[x] - y[left]) * (j - left)) / (x - left);
        left = x;
      }
      y.fill(y[left], left + 1);
    }
    return y;
  }

  window.combineLines = function (values, frequency) {
    const clusters = [];
    for (const x of values) {
      if (frequency && Math.abs(x) < 0.075) continue;
      const last = clusters.at(-1);
      const near =
        frequency &&
        last &&
        Math.abs(x - last.at(-1)) * frequency < 10.5 &&
        Math.abs(x - last[0]) * frequency <= 30;
      if (last && (near || Math.abs(x - last[0]) <= 0.105)) last.push(x);
      else clusters.push([x]);
    }
    return clusters.map((c) => (c[0] + c.at(-1)) / 2);
  };

  function maxima(y, threshold) {
    let low = Infinity,
      high = 0;
    for (const v of y) {
      low = Math.min(low, v);
      high = Math.max(high, v);
    }
    const min = Math.max(3, ((high - low) * threshold) / 100);
    const out = [];
    for (let i = 1; i < y.length - 1; i++) {
      if (y[i] <= y[i - 1]) continue;
      let j = i;
      while (y[j + 1] === y[i]) j++;
      if (y[j + 1] >= y[i] || j === y.length - 1) {
        i = j;
        continue;
      }
      // A local maximum must fall far enough on both sides.
      let l = i - 1,
        r = j + 1;
      while (l > 0 && y[l] <= y[i] && y[i] - y[l] < min) l--;
      while (r < y.length - 1 && y[r] <= y[i] && y[i] - y[r] < min) r++;
      if (y[i] - Math.max(y[l], y[r]) >= min) out.push((i + j) / 2);
      i = j;
    }
    return out;
  }

  function example() {
    const c = document.createElement('canvas');
    c.width = 1400;
    c.height = 420;
    const ctx = c.getContext('2d');
    ctx.fillStyle = 'white';
    ctx.fillRect(0, 0, c.width, c.height);
    ctx.strokeStyle = '#67798b';
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.moveTo(50, 362);
    ctx.lineTo(1350, 362);
    ctx.textAlign = 'center';
    ctx.font = '22px sans-serif';
    ctx.fillStyle = '#43556e';
    for (let k = 0; k <= 50; k++) {
      const x = 50 + k * 26;
      ctx.moveTo(x, 362);
      ctx.lineTo(x, k % 5 ? 368 : 374);
      if (!(k % 5)) ctx.fillText(String(10 - k / 5), x, 400);
    }
    ctx.stroke();
    ctx.fillText('¹H NMR  ·  ppm', 165, 56);
    ctx.strokeStyle = '#204e81';
    ctx.lineWidth = 2;
    ctx.beginPath();
    for (let x = 50; x <= 1350; x++) {
      let y = 340 + 0.45 * Math.sin(7 * x);
      for (const [d, a, width] of [
        [4.12, 171, 2],
        [2.05, 305, 1.45],
        [1.25, 225, 2.1],
      ])
        y -= a / (1 + ((x - (1350 - d * 130)) / width) ** 2);
      ctx.lineTo(x, y);
    }
    ctx.stroke();
    return c;
  }

  window.analyzePixels = (image) => window.readPanels(image, maxima);
  window.openDigitizer = ({
    type = 'H',
    file,
    onImport,
    onConfirm,
    onAutomatic,
    onPrinted,
    reviewOnly = false,
  } = {}) => {
    if (document.querySelector('#digitizer[open]')) return;
    const dlg = document.createElement('dialog');
    dlg.id = 'digitizer';
    dlg.lang = 'zh-CN';
    dlg.setAttribute('aria-labelledby', 'dg-title');
    dlg.innerHTML = `
      <header class="dg-header">
        <div><h2 id="dg-title">从截图提取峰位</h2><p>本机处理 · 上传后自动尝试校准和解析。仅支持线性轴，结果需复核</p></div>
        <button type="button" data-close class="dg-close" aria-label="关闭截图识别">×</button>
      </header>
      <div class="dg-body">
        <div class="dg-row">
          <label>谱图类型 <select id="dg-type">${Object.entries(kinds)
            .map(([key, k]) => '<option value="' + key + '">' + k[0] + '</option>')
            .join('')}</select></label>
          <span class="dg-spacer"></span>
          <button id="dg-demo">试用模拟氢谱</button>
          <button id="dg-file-btn" hidden>更换图片</button>
          <input type="file" id="dg-file" accept="image/png,image/jpeg,image/webp,image/bmp" hidden>
        </div>
        <button id="dg-drop" type="button">
          <svg width="40" height="40" viewBox="0 0 40 40" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true">
            <rect x="4" y="5" width="32" height="30" rx="6"/><path d="M8 25h5l3-8 3 11 4-18 3 15h6"/>
          </svg>
          <strong>选择或拖入谱图截图</strong>
          <span>可粘贴 PNG、JPG、WebP 或 BMP，建议一图一个样品</span>
        </button>
        <div id="dg-status" hidden></div>
        <div id="dg-printed" hidden aria-live="polite"></div>
          <section id="dg-work" hidden>
          <div class="dg-row dg-tools">
            <label><button id="dg-A" title="在截图上重新选取刻度 A">刻度 A</button>
              <input id="dg-a-val" type="number" step="any" aria-label="刻度 A 数值"></label>
            <label><button id="dg-B" title="在截图上重新选取刻度 B">刻度 B</button>
              <input id="dg-b-val" type="number" step="any" aria-label="刻度 B 数值"></label>
            <span id="dg-unit"></span><span class="dg-spacer"></span>
            <label id="dg-um-label" hidden><input type="checkbox" id="dg-um">横轴为 μm</label><label id="dg-abs-label" hidden><input type="checkbox" id="dg-abs">吸光度（向上）</label>
            <button id="dg-crop">框选谱线</button><button id="dg-full" hidden>取消框选</button>
            <button id="dg-auto" class="dg-primary">识别峰位</button>
          </div>
          <div id="dg-hint" role="status"></div>
          <div id="dg-view">
            <div id="dg-stage" tabindex="0" aria-label="在谱图上点击两个已知刻度以校准横轴">
              <canvas id="dg-canvas"></canvas>
              <div id="dg-marks"></div><div id="dg-cursor" hidden></div>
            </div>
          </div>
          <div id="dg-review" hidden>
            <div class="dg-row">
              <b id="dg-count"></b>
              <button id="dg-add">＋ 手动添加</button>
              <label id="dg-group-label"><input type="checkbox" id="dg-group" checked><span id="dg-group-name">合并邻峰 ≤ 0.105 ppm</span></label>
              <span class="dg-spacer"></span>
              <label>最低突出度 <input type="range" id="dg-thresh" min="3" max="75" value="15"> <output id="dg-pct">15%</output></label>
            </div>
            <div id="dg-peaks"></div>
            <p id="dg-note"></p>
          </div>
        </section>
        <p id="dg-error" role="alert" hidden></p>
      </div>
      <footer class="dg-footer">
        <button data-close>取消</button>
        <button id="dg-save" disabled>编辑峰表</button><button id="dg-run" class="dg-primary" disabled>确认并解析</button>
      </footer>`;
    document.body.appendChild(dlg);
    const $ = (key) => dlg.querySelector('#dg-' + key);
    const canvas = $('canvas'),
      stage = $('stage'),
      ctx = canvas.getContext('2d', { willReadFrequently: true });
    let imageReady = false,
      mode = 'A',
      A = null,
      B = null,
      crop = null,
      drag = null;
    let nLabels = 2,
      photo = null;
    let rows = [],
      profile = null,
      offset = 0,
      demo = false,
      requestId = 0,
      truncated = false;
    if (!Object.hasOwn(kinds, type)) type = 'H';
    $('type').value = type;
    const kind = () => kinds[type];
    const precision = () => kind()[2];
    const av = () => $('a-val').valueAsNumber,
      bv = () => $('b-val').valueAsNumber;
    const valid = () =>
      A !== null &&
      B !== null &&
      Math.abs(B - A) >= canvas.width * 0.04 &&
      Number.isFinite(av()) &&
      Number.isFinite(bv()) &&
      av() !== bv() &&
      (!$('um').checked || (av() > 0 && bv() > 0));
    const convert = (v) => (type === 'IR' && $('um').checked ? 10000 / v : v);
    const at = (x) => convert(av() + ((x - A) * (bv() - av())) / (B - A));
    const pos = (v) => A + ((convert(v) - av()) * (B - A)) / (bv() - av());
    const error = (msg) => {
      $('error').textContent = msg;
      $('error').hidden = !msg;
    };
    const point = (e) => {
      const r = canvas.getBoundingClientRect();
      return {
        x: clamp((e.clientX - r.left) / r.width, 0, 1) * canvas.width,
        y: clamp((e.clientY - r.top) / r.height, 0, 1) * canvas.height,
      };
    };

    function draw() {
      const marks = $('marks');
      marks.replaceChildren();
      if (crop) {
        const c = document.createElement('div');
        c.className = 'dg-crop';
        Object.assign(c.style, {
          left: (crop.x / canvas.width) * 100 + '%',
          top: (crop.y / canvas.height) * 100 + '%',
          width: (crop.w / canvas.width) * 100 + '%',
          height: (crop.h / canvas.height) * 100 + '%',
        });
        marks.append(c);
      }
      const line = (x, label) => {
        if (x === null || !(x >= 0 && x <= canvas.width)) return;
        const marker = document.createElement('i');
        marker.className = label ? 'dg-tick' : 'dg-signal';
        marker.style.left = (x / canvas.width) * 100 + '%';
        if (label) marker.dataset.label = label;
        marks.append(marker);
      };
      line(A, 'A');
      line(B, 'B');
      if (valid())
        rows.forEach((v) => {
          if (v !== '') line(pos(+v));
        });
    }
    function buttons() {
      $('auto').disabled = !valid();
      $('full').hidden = !crop;
      $('save').disabled = !valid() || !rows.length || rows.some((v) => v === '' || !Number.isFinite(+v));
      $('run').disabled = $('save').disabled;
      $('run').hidden = !onConfirm || demo || reviewOnly;
      for (const id of ['A', 'B', 'crop']) $(id).setAttribute('aria-pressed', String(id === mode));
      const msg =
        mode === 'crop'
          ? '在图上拖出矩形，仅保留谱线，排除坐标轴和文字。再次点击「框选谱线」退出。'
          : mode === 'A' || mode === 'B'
            ? '点击横轴上的已知刻度 ' + mode + '，在上方填入对应数值。两个刻度尽量相隔较远。'
            : !valid()
              ? '请填写两个不同的刻度数值，两个标记间距至少为图宽的 4%。'
              : profile
                ? '点击谱图添加峰位，点击下方数值可修改。调整识别设置将重新计算峰位。'
                : '核对 A、B 的数值后点击「识别峰位」。如有文字干扰，可先框选谱线。';
      $('hint').textContent = (demo ? '模拟氢谱 · ' : '') + msg;
      $('cursor').hidden = true;
    }

    function review() {
      $('review').hidden = !profile;
      $('count').textContent = rows.length + ' 个峰位';
      $('peaks').replaceChildren();
      rows.forEach((value, i) => {
        const pill = document.createElement('div');
        const input = document.createElement('input'),
          del = document.createElement('button');
        input.type = 'number';
        input.step = 'any';
        input.value = value;
        input.setAttribute('aria-label', '第 ' + (i + 1) + ' 个峰位');
        del.textContent = '×';
        del.setAttribute('aria-label', '删除第 ' + (i + 1) + ' 个峰位');
        input.oninput = () => {
          rows[i] = input.value;
          buttons();
          draw();
        };
        del.onclick = () => {
          rows.splice(i, 1);
          review();
        };
        pill.append(input, del);
        $('peaks').append(pill);
      });
      $('note').textContent =
        (truncated ? '仅列出前 200 个峰位，请框选谱线或提高阈值。' : '') +
        (rows.length ? '仅导入横轴数值。' : '未选中峰位，可点击谱图补峰或降低阈值。') +
        {
          H: '请核对峰组中心，并另行补充积分、裂分和 J 值。',
          C: '请排除溶剂、杂质与标注造成的假峰。',
          IR: $('abs').checked ? '按吸光度谱的向上吸收峰识别。' : '按透过率谱的向下吸收峰识别。',
          MS: '请另行核对离子类型及相对强度。',
        }[type];
      draw();
      buttons();
    }

    function reset() {
      rows = [];
      nLabels = 2;
      photo = null;
      $('group-name').textContent = '合并邻峰 ≤ 0.105 ppm';
      profile = null;
      truncated = false;
      error('');
      mode = A === null ? 'A' : B === null ? 'B' : '';
      review();
    }

    function recalculate() {
      if (!profile || !valid()) return;
      const found = maxima(profile, +$('thresh').value).map((x) => at(x + offset + 0.5));
      const groups =
        type === 'H' && $('group').checked ? window.combineLines(found, photo?.frequency) : found;
      truncated = groups.length > 200;
      rows = groups.slice(0, 200).map((v) => v.toFixed(precision()));
      review();
    }
    $('auto').onclick = () => {
      if (!valid()) return;
      const c = crop || { x: 0, y: 0, w: canvas.width, h: canvas.height };
      offset = Math.floor(c.x);
      profile = envelope(
        ctx.getImageData(offset, Math.floor(c.y), Math.floor(c.w), Math.floor(c.h)),
        type === 'IR' && !$('abs').checked,
      );
      mode = '';
      recalculate();
    };
    $('abs').onchange = reset;
    $('um').onchange = () => {
      $('unit').textContent = $('um').checked ? 'μm → cm⁻¹' : kind()[1];
      reset();
    };
    $('group').onchange = recalculate;
    $('thresh').oninput = () => {
      $('pct').textContent = $('thresh').value + '%';
      recalculate();
    };
    $('add').onclick = () => {
      rows.push('');
      review();
      $('peaks').lastElementChild.firstChild.focus();
    };
    $('type').onchange = () => {
      type = $('type').value;
      A = B = crop = null;
      $('a-val').value = $('b-val').value = '';
      $('a-val').placeholder = kind()[3];
      $('b-val').placeholder = kind()[4];
      $('abs-label').hidden = type !== 'IR';
      $('abs').checked = false;
      $('um-label').hidden = type !== 'IR';
      $('um').checked = false;
      $('group-label').hidden = type !== 'H';
      $('unit').textContent = kind()[1];
      reset();
    };
    $('a-val').oninput = $('b-val').oninput = reset;
    for (const id of ['A', 'B', 'crop'])
      $(id).onclick = () => {
        mode = mode === id ? '' : id;
        if (!mode && !valid()) mode = A === null ? 'A' : B === null ? 'B' : '';
        buttons();
      };
    $('full').onclick = () => {
      crop = null;
      reset();
    };
    stage.onpointerdown = (e) => {
      if (e.button !== 0 || !e.isPrimary) return;
      const p = point(e);
      if (mode === 'crop') {
        drag = p;
        stage.setPointerCapture(e.pointerId);
      } else if (mode === 'A' || mode === 'B') {
        const input = mode === 'A' ? $('a-val') : $('b-val');
        if (mode === 'A') A = p.x;
        else B = p.x;
        reset();
        input.focus({ preventScroll: true });
        input.select();
      } else if (valid() && profile) {
        rows.push(at(p.x).toFixed(precision()));
        review();
        $('peaks').scrollTop = $('peaks').scrollHeight;
      }
    };
    stage.onpointermove = (e) => {
      const p = point(e);
      if (drag) {
        crop = {
          x: Math.min(drag.x, p.x),
          y: Math.min(drag.y, p.y),
          w: Math.abs(p.x - drag.x),
          h: Math.abs(p.y - drag.y),
        };
        draw();
        return;
      }
      $('cursor').hidden = false;
      $('cursor').style.left = (p.x / canvas.width) * 100 + '%';
      $('cursor').dataset.value = valid() ? at(p.x).toFixed(precision()) : '';
    };
    stage.onpointerleave = () => {
      $('cursor').hidden = true;
    };
    stage.onpointercancel = stage.onpointerup = (e) => {
      if (!drag) return;
      drag = null;
      if (crop && (crop.w < 16 || crop.h < 12)) crop = null;
      reset();
    };

    function snapshot() {
      const small = document.createElement('canvas');
      const scale = Math.min(1, 2400 / canvas.width, 2400 / canvas.height);
      small.width = Math.round(canvas.width * scale);
      small.height = Math.round(canvas.height * scale);
      small.getContext('2d').drawImage(canvas, 0, 0, small.width, small.height);
      return small.toDataURL('image/png');
    }
    function printedTables(automatic) {
      const box = $('printed'),
        ticket = requestId;
      box.replaceChildren();
      box.hidden = !!window.browserSolve || demo || !onPrinted || !/Mac/.test(navigator.platform);
      if (box.hidden) return;
      const action = document.createElement('button');
      action.textContent = '识别题中印刷峰表';
      box.append(action);
      action.onclick = async () => {
        action.disabled = true;
        action.textContent = '正在本机读取峰表文字…';
        const active = () => ticket === requestId && dlg.open && box.contains(action);
        try {
          const body = await new Promise((resolve) => canvas.toBlob(resolve, 'image/png'));
          if (!active()) return;
          const reply = await fetch('/api/read-text', {
            method: 'POST',
            headers: { 'Content-Type': 'image/png' },
            body,
          });
          const data = await reply.json();
          if (!active()) return;
          if (!reply.ok) throw Error(data.error);
          if (!data.blocks.length) throw Error('未找到带 NMR 标题的印刷峰表。可继续读取曲线或输入文字。');
          action.remove();
          box.append('印刷峰表与上方谱区分开处理，请按题选择。');
          for (const block of data.blocks) {
            const btn = document.createElement('button');
            btn.textContent =
              '核对峰表 · ' +
              Object.keys(block.inputs)
                .map((k) => (k === 'H' ? '氢谱' : '碳谱'))
                .join(' + ') +
              '　' +
              Object.values(block.inputs)[0].slice(0, 13) +
              '…';
            btn.onclick = () => {
              dlg.close();
              onPrinted(block, snapshot());
            };
            box.append(btn);
          }
        } catch (e) {
          if (active()) box.textContent = e.message || '未能读取峰表文字。';
        }
      };
      if (automatic) action.click();
    }
    function display(img, isExample = false) {
      const w = img.naturalWidth || img.width,
        h = img.naturalHeight || img.height;
      const scale = Math.min(1, 3200 / w, 3400 / h, Math.sqrt(6800000 / (w * h)));
      if (w * scale < 50 || h * scale < 18) {
        error('图片太小，请使用更清晰的截图。');
        return;
      }
      canvas.width = Math.round(w * scale);
      canvas.height = Math.round(h * scale);
      ctx.fillStyle = 'white';
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
      demo = isExample;
      imageReady = true;
      $('drop').hidden = true;
      $('work').hidden = $('file-btn').hidden = false;
      $('type').onchange();
      const status = $('status');
      status.hidden = demo;
      status.replaceChildren();
      $('printed').hidden = true;
      if (!demo && window.locateSpectra) {
        let drafts = [];
        try {
          drafts = window.analyzePixels(ctx.getImageData(0, 0, canvas.width, canvas.height));
        } catch (e) {
          console.warn(e);
        }
        const unique = new Set(drafts.map((p) => p.type)).size === drafts.length;

        const show = (p) => {
          $('type').value = p.type;
          $('type').onchange();
          A = p.A;
          B = p.B;
          crop = p.crop;
          nLabels = p.labels;
          photo = p.frequency ? { frequency: p.frequency, formula: p.formula } : null;
          if (photo) $('group-name').textContent = '按约 ' + p.frequency + ' MHz 合并邻峰';
          $('um').checked = !!p.microns;
          if (p.microns) $('unit').textContent = 'μm → cm⁻¹';
          profile = p.profile;
          offset = crop.x;
          $('a-val').value = p.av;
          $('b-val').value = p.bv;
          $('thresh').value = p.threshold;
          $('pct').textContent = p.threshold + '%';
          $('group').checked = true;
          mode = '';
          recalculate();
        };
        status.textContent = drafts.some((p) => p.long)
          ? '长图可能有多道题，仅展示检测到的谱区，请核对后单独导入。'
          : !drafts.length
            ? '未能可靠读出横轴。请选择谱图类型，手动校准两个刻度。'
            : !unique
              ? '存在多张同类谱，请逐张核对，避免混合不同样品。'
              : '已识别横轴和谱区，请复核弱峰与溶剂峰。';
        for (const p of drafts) {
          const btn = document.createElement('button');
          btn.textContent = kinds[p.type][0] + ' · ' + p.values.length + ' 峰 / ' + p.labels + ' 刻度';
          btn.onclick = () => show(p);
          status.append(btn);
        }
        if (drafts.length) show(drafts.find((p) => p.type === type) || drafts[0]);
        if (window.panelsReady(drafts) && onAutomatic && !reviewOnly) {
          if (onAutomatic(drafts, snapshot())) dlg.close();
        }
        if (dlg.open) printedTables(h > 1.8 * w);
      }
      if (demo) {
        A = 50;
        B = 1350;
        $('a-val').value = 10;
        $('b-val').value = 0;
        reset();
        $('auto').click();
      }
    }
    function load(f) {
      if (!f) return;
      if (!/^image\/(png|jpeg|webp|bmp)$/i.test(f.type) || f.size > 25 * 1024 * 1024) {
        error('请提供 25 MB 以内的 PNG、JPG、WebP 或 BMP 图片。');
        return;
      }
      const ticket = ++requestId;
      const img = new Image(),
        url = URL.createObjectURL(f);
      img.onload = () => {
        URL.revokeObjectURL(url);
        if (ticket === requestId && dlg.open) display(img);
      };
      img.onerror = () => {
        URL.revokeObjectURL(url);
        if (ticket === requestId) error('无法读取图片，请更换截图。');
      };
      img.src = url;
    }
    $('drop').onclick = $('file-btn').onclick = () => $('file').click();
    $('file').onchange = () => {
      load($('file').files[0]);
      $('file').value = '';
    };
    $('demo').onclick = () => {
      requestId++;
      $('type').value = 'H';
      display(example(), true);
    };
    dlg.ondragover = (e) => {
      e.preventDefault();
      e.stopPropagation();
    };
    dlg.ondrop = (e) => {
      e.preventDefault();
      e.stopPropagation();
      load(e.dataTransfer.files[0]);
    };
    const paste = (e) => {
      if (e.clipboardData.files.length && dlg.open) {
        e.preventDefault();
        e.stopPropagation();
        load(e.clipboardData.files[0]);
      }
    };
    document.addEventListener('paste', paste, true);
    dlg.querySelectorAll('[data-close]').forEach((el) => (el.onclick = () => dlg.close()));
    dlg.onclose = () => {
      document.removeEventListener('paste', paste, true);
      dlg.remove();
    };
    $('run').onclick = () => {
      const values = [...new Set(rows.map(Number))].sort((a, b) => (type === 'MS' ? a - b : b - a));
      if (!values.length || !valid()) return;
      if (onConfirm(type, values.join(', '), snapshot(), nLabels, type === 'IR' && $('um').checked, photo))
        dlg.close();
      else $('save').click();
    };
    $('save').onclick = () => {
      if (!imageReady || $('save').disabled) return;
      const small = document.createElement('canvas');
      const scale = Math.min(1, 1600 / canvas.width, 900 / canvas.height);
      small.width = Math.round(canvas.width * scale);
      small.height = Math.round(canvas.height * scale);
      small.getContext('2d').drawImage(canvas, 0, 0, small.width, small.height);
      const text = [...new Set(rows.map(Number))].sort((a, b) => (type === 'MS' ? a - b : b - a)).join(', ');
      dlg.close();
      onImport(type, text, small.toDataURL('image/jpeg', 0.85));
    };
    dlg.showModal();
    if (typeof file === 'string' && file.startsWith('data:image/')) {
      const img = new Image();
      img.onload = () => display(img);
      img.src = file;
    } else if (file) load(file);
  };
})();
