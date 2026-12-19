/* Read-only benchmark. Labels are used for scoring only, after the analysis. */
(() => {
  const by = (id) => document.getElementById(id);
  const tags = { IR: '红外', MS: '质谱', H: '氢谱', C: '碳谱', 'H+C': '氢谱 + 碳谱', combined: '多图联合' };
  const groups = {
    audit: '最后新增 12 种',
    dev: '开发',
    holdout: '预留复测',
    external: '芳香族',
    blind: '新增复测',
    outside: '早期库外对照',
    unknown: '所有库外样品',
  };
  const success = (r) => r.complete && r.rank === 1 && !r.tie;
  const escape = (s) =>
    String(s)
      .replaceAll('&', '&amp;')
      .replaceAll('<', '&lt;')
      .replaceAll('>', '&gt;')
      .replaceAll('"', '&quot;');
  function title(r) {
    if (!r.complete) return '谱区不全';
    if (success(r)) return '首位命中';
    if (!r.first) return '无候选';
    if (r.rank === 1 && r.tie) return '首位并列';
    return r.rank ? '第 ' + r.rank + ' 位' : '未进前五';
  }

  function draw(rows) {
    const filter = by('subgroup').value,
      what = by('category').value,
      failed = by('failed').checked;
    const scope = rows
      .map((r, i) => ({ ...r, ...(by('jpegTest').checked ? r.jpeg : {}), i }))
      .filter(
        (r) =>
          (!filter || r.split === filter || (filter === 'unknown' && !r.known)) &&
          ((what === 'single' && r.kind !== 'combined') ||
            what === r.kind ||
            (what === 'NMR' && r.kind.startsWith('H'))),
      );
    const sum = (key) => scope.reduce((n, r) => n + (r[key] || 0), 0);
    by('benchNum').textContent =
      '独占首位 ' +
      scope.filter(success).length +
      ' / ' +
      scope.length +
      '　·　进入前五 ' +
      scope.filter((r) => r.complete && r.rank > 0).length +
      ' / ' +
      scope.length;
    by('peakNum').textContent = sum('ref')
      ? '有数字谱的图中，匹配到 ' +
        sum('matched') +
        ' / ' +
        sum('ref') +
        ' 个参考峰，共提取 ' +
        sum('found') +
        ' 个峰。'
      : '本组只比较候选结构排名。';
    by('benchList').innerHTML =
      scope
        .filter((r) => !failed || !success(r))
        .map(
          (r) =>
            '<div class="caseLine"><div><b>' +
            escape(r.name) +
            '</b> <small>' +
            tags[r.kind] +
            (r.known ? '' : ' · 库外') +
            '</small><p>首项 ' +
            escape(r.first || '—') +
            (r.tie ? '（并列）' : '') +
            '</p></div><span class="' +
            (success(r) ? 'pill' : 'pill pending') +
            '">' +
            title(r) +
            '</span>' + (window.browserSolve ?
              '<a class="btn" rel="noreferrer" target="_blank" href="'+escape(r.urls[0])+'">来源</a>' :
              '<button class="btn" data-case="' + r.i + '">复测</button>')+'</div>',
        )
        .join('') || '<p>没有符合条件的记录。</p>';
  }

  async function run(r, jpeg) {
    const inputs = {},
      charts = [];
    for (const [i, name] of r.files.entries()) {
      const res = await fetch('/test-image/' + encodeURIComponent(name));
      if (!res.ok) throw Error('本机没有找到原图，请按 benchmark/README.md 恢复测试缓存。');
      const img = await createImageBitmap(await res.blob());
      const canvas = document.createElement('canvas');
      const scale =
        Math.min(1, 3200 / img.width, 3400 / img.height, Math.sqrt(6800000 / (img.width * img.height))) *
        (jpeg ? 0.75 : 1);
      canvas.width = Math.round(img.width * scale);
      canvas.height = Math.round(img.height * scale);
      const ctx = canvas.getContext('2d');
      ctx.fillStyle = 'white';
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
      img.close();
      if (jpeg) {
        const compressed = await createImageBitmap(
          await new Promise((resolve) => canvas.toBlob(resolve, 'image/jpeg', 0.7)),
        );
        ctx.drawImage(compressed, 0, 0);
        compressed.close();
      }
      const panels = window.analyzePixels(ctx.getImageData(0, 0, canvas.width, canvas.height));
      if (!window.panelsReady(panels)) throw Error('本次未能自动识别完整谱区。');
      for (const panel of panels) {
        if (inputs[panel.type]) throw Error('自动读出了两张同类谱，已停止合并。');
        inputs[panel.type] = panel.text;
      }
      charts.push(
        '<details><summary>查看 ' +
          panels.map((p) => tags[p.type]).join('、') +
          (jpeg ? ' 压缩图' : ' 原图') +
          '</summary><img src="' +
          canvas.toDataURL() +
          '" alt="本次读图数据"><a target="_blank" rel="noreferrer" href="' +
          escape(r.urls[i]) +
          '">原始来源 ↗</a></details>',
      );
    }
    const res = await fetch('/api/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ inputs }),
    });
    if (!res.ok) throw Error('解析失败，请确认本地服务已启动。');
    const result = await res.json(),
      c = result.candidates;
    const first = c[0]?.name || '',
      rank = c.findIndex((v) => v.name === r.name) + 1,
      tie = c.length > 1 && c[0].score === c[1].score;
    const ok = Object.keys(inputs).sort().join('+') === r.detected.split('+').sort().join('+');
    const verdict = title({ rank, first, tie, complete: ok });
    return (
      '<b>' +
      escape(r.name) +
      ' · ' +
      tags[r.kind] +
      '　' +
      verdict +
      '</b><p>本次重新读取' +
      (jpeg ? '压缩图' : '原图') +
      '，未提供分子式或名称。' +
      (r.known ? '' : '目标物在教学库外。') +
      '</p>' +
      assessmentNote(result) +
      charts.join('') +
      '<pre>' +
      Object.entries(inputs)
        .map(([k, t]) => tags[k] + '　' + escape(t))
        .join('\n') +
      '</pre>' +
      (c.map((a, i) => '<p>' + (i + 1) + '　' + escape(a.name) + '　' + a.score + ' 分</p>').join('') ||
        '<p>没有候选</p>')
    );
  }

  const content = (rows) =>
    '<div class="bench"><p>' +
    new Set(rows.map((r) => r.cas)).size +
    ' 种化合物 · ' +
    rows.filter((r) => r.kind !== 'combined').length +
    ' 张原图，另组 ' +
    rows.filter((r) => r.kind === 'combined').length +
    ' 个联合任务。包含开发样品。并列不计独占首位。' + (window.browserSolve ? '原图复测仅在本地服务版可用。' : '复测不会修改工作台数据。') + '</p>' +
    '<div class="benchFilters"><select id="category" aria-label="测试类型"><option value="single">单图测试</option><option value="combined">多图联合</option><option value="NMR">核磁</option><option value="IR">红外</option><option value="MS">质谱</option></select><select id="subgroup" aria-label="测试分组"><option value="">全部分组</option>' +
    Object.entries(groups)
      .map(([k, v]) => '<option value="' + k + '">' + v + '</option>')
      .join('') +
    '</select><label><input type="checkbox" id="failed">仅看未独占首位</label><label><input type="checkbox" id="jpegTest">压缩图</label></div><b id="benchNum"></b><p id="peakNum"></p><div id="benchList"></div><div id="benchResult" hidden></div></div>';

  window.benchOpen = async () => {
    const rows = await (await fetch('./cases.json')).json();
    modal('真实谱图测试集', content(rows));
    const root = by('benchResult'),
      list = by('benchList');
    let token = 0;
    const reset = () => {
      token++;
      list.hidden = false;
      root.hidden = true;
      draw(rows);
    };
    for (const key of ['failed', 'category', 'subgroup', 'jpegTest'])
      by(key).onchange = () => {
        reset();
        list.scrollTop = 0;
      };
    list.onclick = async (e) => {
      const btn = e.target.closest('[data-case]');
      if (!btn) return;
      const current = ++token;
      root.hidden = false;
      list.hidden = true;
      root.textContent = '正在重新读取谱图…';
      let details;
      try {
        details = await run(rows[+btn.dataset.case], by('jpegTest').checked);
      } catch (e) {
        details = '<p>' + escape(e.message) + '</p>';
      }
      if (current !== token || !root.isConnected) return;
      root.innerHTML = '<button class="link" id="backBench">← 回到列表</button><div>' + details + '</div>';
      root.querySelector('#backBench').onclick = reset;
      root.scrollTop = 0;
    };
    draw(rows);
  };
  function direct() {
    if (location.hash === '#tests') {
      history.replaceState(null, '', location.pathname + location.search);
      window.benchOpen().catch(() => toast('请重启工作台以载入测试集'));
    }
  }
  window.addEventListener('DOMContentLoaded', direct);
  window.addEventListener('hashchange', direct);
})();
