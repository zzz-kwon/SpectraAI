// Optical axis calibration. Input is pixels only; no filenames or compound metadata.
(() => {
  const mean = (a) => a.reduce((s, v) => s + v, 0) / Math.max(1, a.length);

  function feature(pixels, width, l, t, r, b) {
    let v = new Float32Array(12 * 18);
    for (let j = t; j <= b; j++)
      for (let i = l; i <= r; i++)
        if (pixels[j * width + i]) {
          const x = ((i - l + 0.5) * 12) / (r - l + 1) - 0.5,
            y = ((j - t + 0.5) * 18) / (b - t + 1) - 0.5;
          for (let q = Math.max(0, Math.floor(y) - 1); q <= Math.min(17, Math.ceil(y) + 1); q++)
            for (let p = Math.max(0, Math.floor(x) - 1); p <= Math.min(11, Math.ceil(x) + 1); p++)
              v[p + 12 * q] += Math.max(0, 2 - Math.abs(x - p)) * Math.max(0, 2 - Math.abs(y - q));
        }
    const m = Math.hypot(...v) || 1;
    return v.map((x) => x / m);
  }
  let templates;
  function train(symbols = '0123456789', bold = false) {
    const c = document.createElement('canvas');
    c.width = c.height = 72;
    const g = c.getContext('2d', { willReadFrequently: true }),
      out = [];
    for (const font of [
      'Arial',
      'Times New Roman',
      'Verdana',
      'Helvetica Neue',
      'Courier New',
      'Georgia',
      'Arial Narrow',
      'Helvetica',
    ]) {
      for (const size of [15, 26]) {
        for (let n of symbols) {
          g.clearRect(0, 0, 72, 72);
          g.font = (bold ? 'bold ' : '') + size + 'px ' + font;
          g.fillText(String(n), 6, 48);
          const d = g.getImageData(0, 0, 72, 72).data,
            mask = new Uint8Array(72 * 72);
          let l = 72,
            t = 72,
            r = 0,
            b = 0;
          for (let i = 0; i < mask.length; i++)
            if (d[i * 4 + 3] > 80) {
              mask[i] = 1;
              l = Math.min(l, i % 72);
              r = Math.max(r, i % 72);
              t = Math.min(t, Math.floor(i / 72));
              b = Math.max(b, Math.floor(i / 72));
            }
          out.push({ n, v: feature(mask, 72, l, t, r, b), ratio: (r - l + 1) / (b - t + 1) });
        }
      }
    }
    return out;
  }
  function digit(mask, w, a, choices) {
    templates ||= train();
    const f = feature(mask, w, a.l, a.t, a.r, a.b);
    let best = 0,
      num = '?';
    for (const { n, v, ratio } of choices || templates) {
      let corr = 0;
      for (let i = 0; i < v.length; i++) corr += v[i] * f[i];
      corr -= 0.08 * Math.abs(ratio - a.width / a.height);
      if (corr > best) {
        best = corr;
        num = String(n);
      }
    }
    return best > 0.74 ? num : '?';
  }
  // Conservative title reader. Recognize explicit subscripts separately
  // from element glyphs. The result is only a draft for human review.
  let letters, subscripts;
  function titleFormula(mask, w, limit, debug) {
    const rows = [];
    let start = -1;
    for (let y = 0; y < limit; y++) {
      let n = 0;
      for (let x = 0; x < w; x++) n += mask[y * w + x];
      if (n > w * 0.009) {
        if (start < 0) start = y;
      } else if (start >= 0) {
        if (y - start >= 14 && y - start < w * 0.1) rows.push([start, y - 1]);
        start = -1;
      }
    }
    const hits = new Set();
    for (const [t, b] of rows.slice(0, 8)) {
      let cur = null;
      const chars = [];
      for (let x = 0; x < w; x++) {
        let occupied = false;
        for (let y = t; y <= b; y++)
          if (mask[y * w + x]) {
            occupied = true;
            cur ||= { l: x, t: y, b: y };
            cur.t = Math.min(cur.t, y);
            cur.b = Math.max(cur.b, y);
          }
        if (!occupied && cur) {
          chars.push({ ...cur, r: x - 1, width: x - cur.l, height: cur.b - cur.t + 1 });
          cur = null;
        }
      }
      if (chars.length > 160) continue;
      letters ||= train('CHNOFPSIBrl', true);
      subscripts ||= train('0123456789', true);
      for (let i = 0; i < chars.length - 3; i++) {
        const first = chars[i],
          size = first.height;
        if (size < 12 || size < (b - t) * 0.43 || digit(mask, w, first, letters) !== 'C') continue;
        let text = 'C';
        for (let j = i + 1; j < Math.min(i + 26, chars.length); j++) {
          const a = chars[j];
          if (a.l - chars[j - 1].r > size * 0.42) break;
          const lower = a.b > first.b + size * 0.15;
          if (
            lower
              ? a.height > size * 0.91 || a.height < size * 0.4
              : a.height > size * 1.24 || a.height < size * 0.63 || Math.abs(a.b - first.b) > size * 0.17
          )
            break;
          text += digit(mask, w, a, lower ? subscripts : letters);
        }
        if (debug) console.log('title', text);
        if (!/^C\d*H\d*(?:Br|Cl|[ONFISP])(?:[1-9]\d?)?(?:(?:Br|Cl|[ONFISP])\d*)*$/.test(text)) continue;
        if (!/\d/.test(text)) continue;
        const elements = Array.from(text.matchAll(/([A-Z][a-z]?)(\d*)/g));
        if (new Set(elements.map((m) => m[1])).size !== elements.length) continue;
        const d = elements.reduce(
          (s, [, sym, n]) =>
            s + (sym === 'C' ? 2 : sym === 'N' ? 1 : ['O', 'S', 'P'].includes(sym) ? 0 : -1) * Number(n || 1),
          2,
        );
        if (d >= 0 && d % 2 === 0) hits.add(text);
      }
    }
    return hits.size === 1 ? [...hits][0] : '';
  }
  function labels(mask, w, h, line) {
    // Isolate printed numbers below a horizontal axis and split decimal digits.
    const blocks = [];
    const end = Math.min(h, line.y + Math.max(28, Math.round(w * 0.054)));
    let start = -1;
    for (let y = line.y + 1; y <= end; y++) {
      let filled = 0;
      for (let i = line.l; i <= line.r; i++) filled += mask[y * w + i] || 0;
      if (filled > Math.max(5, (line.r - line.l) * 0.013) && y < end) {
        if (start < 0) start = y;
        continue;
      }
      if (start >= 0 && y - start >= 5 && y - start < w * 0.04) blocks.push([start, y - 1]);
      start = -1;
    }
    let best = [];
    for (const [t, b] of blocks) {
      const ht = b - t + 1,
        chars = [];
      let l = -1,
        top,
        bottom;
      for (let i = Math.max(0, line.l - 2 * ht); i <= Math.min(w - 1, line.r + 2 * ht); i++) {
        let hit = false;
        for (let j = t; j <= b; j++)
          if (mask[j * w + i]) {
            hit = true;
            if (l < 0) {
              l = i;
              top = j;
              bottom = j;
            }
            top = Math.min(top, j);
            bottom = Math.max(bottom, j);
          }
        if (!hit && l >= 0) {
          chars.push({ l, r: i - 1, t: top, b: bottom, width: i - l, height: bottom - top + 1 });
          l = -1;
        }
      }
      if (chars.length < 3 || chars.length > 180) continue;
      const groups = [];
      const sliced = [];
      for (const a of chars) {
        if (line.upper && a.width > a.height * 1.25 && a.width < a.height * 2.8) {
          const count = Math.round(a.width / (a.height * 0.78));
          for (let k = 0; k < count; k++) {
            const l = a.l + Math.round((k * a.width) / count),
              r = a.l + Math.round(((k + 1) * a.width) / count) - 1;
            sliced.push({ ...a, l, r, width: r - l + 1 });
          }
        } else sliced.push(a);
      }
      for (let a of sliced) {
        const last = groups.at(-1);
        let txt =
          a.height < ht * 0.45
            ? a.b >= b - 0.25 * ht
              ? '.'
              : '-'
            : a.width > ht * 1.04
              ? '?'
              : digit(mask, w, a);
        if (last && a.l - last.r - 1 <= Math.max(2, ht * 0.38)) {
          last.txt += txt;
          last.r = a.r;
        } else groups.push({ txt, l: a.l, r: a.r });
      }
      const nums = groups
        .filter((g) => /^-?\d{1,4}(\.\d{1,3})?$/.test(g.txt))
        .map((g) => ({ v: Number(g.txt), x: (g.l + g.r + 1) / 2, y: t }));

      const count = (a) => new Set(a.map((t) => t.v)).size;
      if (count(nums) > count(best) && count(nums) >= 3) best = nums;
    }
    return best;
  }
  function fit(nums, line) {
    let best = null;
    const width = line.r - line.l;
    for (let i = 0; i < nums.length; i++)
      for (let j = i + 1; j < nums.length; j++) {
        const a = nums[i],
          b = nums[j];
        if (b.x - a.x < width * 0.38 || b.v === a.v) continue;
        const k = (b.v - a.v) / (b.x - a.x);
        const tol = Math.max(2.2, width * (line.skew ? 0.008 : 0.004));
        const used = nums.filter((p) => Math.abs((p.v - a.v) / k + a.x - p.x) <= tol);
        if (used.length < 3 || used.length < nums.length * 0.48) continue;
        const x0 = mean(used.map((p) => p.x)),
          v0 = mean(used.map((p) => p.v));
        const slope =
          used.reduce((s, p) => s + (p.x - x0) * (p.v - v0), 0) /
          used.reduce((s, p) => s + (p.x - x0) ** 2, 0);
        const at = (x) => v0 + (x - x0) * slope;
        const span = Math.abs(slope) * width;
        const type = slope > 0 ? 'MS' : span > 460 ? 'IR' : span > 28 ? 'C' : 'H';
        if (
          (type === 'MS' && span < 18) ||
          span < 0.7 ||
          span > 5400 ||
          Math.min(at(line.l), at(line.r)) < -span * 0.25
        )
          continue;
        const err = mean(used.map((p) => Math.abs((p.v - at(p.x)) / slope)));
        const score = used.length - err / width;
        if (!best || score > best.score) best = { type, score, used, at, slope, span, err };
      }
    return best;
  }
  function locate({ data, width: w, height: h }, debug = false) {
    const mask = new Uint8Array(w * h),
      ink = new Uint8Array(w * h);
    let strong = 0,
      coloredCount = 0;
    const counts = new Int32Array(h),
      lines = [];
    for (let i = 0; i < mask.length; i++) {
      const r = data[i * 4],
        g = data[i * 4 + 1],
        b = data[i * 4 + 2];
      const hi = Math.max(r, g, b),
        lo = Math.min(r, g, b);
      if (r + 2 * g + b < 750 && hi - lo < 175) mask[i] = 1;
      // JPEG chroma subsampling can wash out single-pixel coloured traces.
      // Keep moderately coloured strokes while rejecting pale background noise.
      if (hi - lo > 35 && lo < 190) {
        coloredCount++;
        ink[i] = 1;
        if (hi - lo > 95 && lo < 145) {
          ink[i] = 2;
          strong++;
        }
      }
    }
    if (coloredCount) {
      const cutoff = strong > 0.65 * coloredCount ? 2 : 1;
      for (let i = 0; i < ink.length; i++) ink[i] = +(ink[i] >= cutoff);
    }
    for (let y = 0; y < h; y++) {
      let l = -1,
        r = 0,
        best = 0,
        row;
      for (let x = 0; x < w; x++) {
        if (!mask[y * w + x]) continue;
        counts[y]++;
        if (l < 0 || x - r > 4) l = x;
        r = x;
        if (r - l > best) {
          best = r - l;
          row = { l, r, y };
        }
      }
      if (best < w * 0.276) continue;
      let prev = lines.at(-1);
      if (prev && y - prev.y <= 2 && Math.abs(prev.l - row.l) < w * 0.05) lines.pop();
      lines.push(row);
    }
    // A long, slightly tilted frame appears as overlapping strokes on successive
    // rows. Join only adjoining, overlapping pieces, never side-by-side plots.
    for (let i = lines.length - 1; i > 0; i--) {
      const a = lines[i - 1],
        b = lines[i];
      if ((b.firstY ?? b.y) - a.y > 3 || b.y - a.y > w * 0.018) continue;
      const shared = Math.min(a.r, b.r) - Math.max(a.l, b.l);
      if (shared < 0.22 * Math.min(a.r - a.l, b.r - b.l)) continue;
      lines.splice(i - 1, 2, {
        l: Math.min(a.l, b.l),
        r: Math.max(a.r, b.r),
        firstY: a.y,
        y: b.y,
        skew: !!b.skew || Math.abs(a.l - b.l) > w * 0.06 || Math.abs(a.r - b.r) > w * 0.06,
      });
    }
    let results = [],
      dark;
    if (lines.some((v) => v.skew)) {
      dark = Uint8Array.from(mask, (v, i) => +(v && data[i * 4 + 1] < 100));
    }
    for (const line of lines.slice(0, 110)) {
      let nums = labels(mask, w, h, line);
      let model = fit(nums, line);
      if (line.skew) {
        const alt = labels(dark, w, h, line),
          fitAlt = fit(alt, line);
        if (fitAlt && (!model || fitAlt.score > model.score)) {
          nums = alt;
          model = fitAlt;
        }
      }
      if (debug) console.log('axis', line.y, nums.map((a) => a.v).join(','), model?.type || '-');
      if (
        !model ||
        lines.some(
          (other) =>
            other.y > line.y + 3 &&
            other.y < model.used[0].y &&
            other.r - other.l >= (line.r - line.l) * 0.72,
        )
      )
        continue;
      let { type, at, slope, used } = model;
      if ((type === 'C' || type === 'H') && model.span < 1) continue;
      const width = line.r - line.l;
      let l = line.l + 3,
        r = line.r - 3;
      const topLine = lines
        .filter(
          (a) =>
            a.y < line.y - width * 0.09 &&
            Math.abs(a.r - line.r) < w * 0.04 &&
            Math.abs(a.l - line.l) < w * 0.05,
        )
        .at(-1);
      let top = Math.max(0, topLine ? topLine.y + 2 : line.y - Math.round(width * 0.89)),
        base = line.y - 2;
      // Some older IR charts are linear in micrometres. A continuous
      // coloured trace across the plot, positive axis endpoints and no
      // zero reference distinguish these from typical NMR sticks.
      let microns = false;
      if (type === 'H' && model.span > 8 && at(line.r) > 1 && at(line.l) > 11 && at(line.l) < 30) {
        let covered = 0;
        for (let x = l; x <= r; x++)
          for (let y = top; y <= base; y++) {
            if (ink[y * w + x]) {
              covered++;
              break;
            }
          }
        if (covered > width * 0.84) {
          type = 'IR';
          microns = true;
        }
      }
      if (type === 'H' || type === 'C') {
        let best = 0;
        for (let y = line.y - 5; y >= Math.max(top, line.y - Math.ceil(width * 0.145)); y--) {
          let n = 0;
          for (let x = l; x <= r; x++) if (mask[w * y + x]) n++;
          const weighted = n / (1 + ((line.y - y) / width / 0.08) ** 2);
          if (weighted > best) {
            best = weighted;
            base = y;
          }
        }
        if (best < width * 0.105) base = line.y - 1;
      }
      if (type === 'C' && topLine && base <= top + 8) {
        // A shared scale below the DEPT panel: take the preceding broadband trace.
        let upper = 0;
        for (let j = Math.max(1, Math.floor(topLine.y - 0.23 * width)); j < topLine.y - 0.06 * width; j++) {
          if (counts[j] > width * 0.7 && counts[j] > counts[upper]) upper = j;
        }
        if (upper > 0) {
          base = upper;
          top =
            (lines.filter((a) => a.y < base - width * 0.06 && a.r - a.l > width * 0.8).at(-1)?.y ||
              Math.max(0, base - Math.round(width * 0.23))) + 3;
        }
      }
      if (base <= top + 8) continue;
      let colored = 0;
      for (let y = top; y <= base; y++) for (let x = l; x <= r; x++) colored += ink[y * w + x];
      const useColor = (type === 'IR' || type === 'MS') && colored > width * 0.24;
      const dips = type === 'IR';
      const profile = new Float32Array(r - l + 1);
      if (dips || type === 'MS') {
        const pixels = useColor ? ink : mask;
        for (let x = l; x <= r; x++)
          for (let y = top; y <= base; y++)
            if (pixels[y * w + x]) {
              profile[x - l] = Math.max(profile[x - l], dips ? y - top + 1 : base - y + 1);
            }
        if (dips) {
          let last = -1;
          for (let i = 0; i < profile.length; i++)
            if (profile[i]) {
              for (let j = last + 1; j < i; j++)
                profile[j] =
                  last < 0
                    ? profile[i]
                    : profile[last] + ((profile[i] - profile[last]) * (j - last)) / (i - last);
              last = i;
            }
          if (last >= 0) profile.fill(profile[last], last + 1);
        }
      } else {
        // Follow narrow vertical signals near the main baseline, ignoring insets and integrals.
        for (let x = l; x <= r; x++) {
          let best = 0,
            run = 0,
            gap = 0;
          for (let y = base; y >= top; y--) {
            if (mask[y * w + x] || mask[y * w + x + 1] || mask[y * w + x - 1]) {
              if (++run > best && base - y - run < Math.max(8, width * 0.014)) best = run;
              gap = 0;
            } else if (++gap > 2) {
              run = 0;
              if (base - y > width * 0.09) break;
            }
          }
          profile[x - l] = best;
        }
      }
      const A = used[0],
        B = used.at(-1);
      if (type === 'H' || type === 'C') {
        // Mask the immediate zero reference window, not the rest of the sample.
        for (let i = 0; i < profile.length; i++)
          if (Math.abs(at(l + i + 0.5)) < (type === 'H' ? 0.045 : 0.6)) profile[i] = 0;
      }
      let frequency;
      if (type === 'H' && line.skew && topLine) {
        const header = { ...topLine, y: Math.max(0, topLine.y - Math.round(width * 0.05)), upper: true };
        const upper = labels(dark, w, h, header),
          hz = fit(upper, header);
        if (debug) console.log('upper labels', upper.map((n) => n.v).join(','), hz?.slope / slope);
        if (
          hz &&
          hz.used.length >= 3 &&
          Math.abs(hz.at(line.r) / hz.slope - at(line.r) / slope) < width * 0.025
        ) {
          const ratio = hz.slope / slope;
          if (ratio >= 30 && ratio <= 1200) frequency = Math.round(ratio);
        }
      }
      const p = {
        type,
        skew: line.skew,
        frequency,
        formula: frequency && !(h > 1.8 * w) ? titleFormula(dark, w, topLine.y, debug) : '',
        microns,
        long: h > 1.8 * w,
        A: A.x + (A.v - at(A.x)) / slope,
        B: B.x + (B.v - at(B.x)) / slope,
        av: A.v,
        bv: B.v,
        crop: { x: l, y: top, w: r - l + 1, h: base - top + 1 },
        profile,
        threshold: { H: 7, C: 6, IR: 10, MS: 6 }[type],
        labels: used.length,
        score: model.score,
        err: model.err,
      };
      if (debug) console.log('fit', type, top, base, l, r, p.av, p.bv, Math.round(p.A), Math.round(p.B));
      const dup = results.findIndex((v) => Math.abs(v.crop.y + v.crop.h - base) < width * 0.055);
      if (dup < 0) results.push(p);
      else if (results[dup].score < p.score) results[dup] = p;
    }
    return results;
  }
  window.locateSpectra = locate;
})();

// Combine overlapping lines into an editable draft. Relative heights are not integrals.
window.readPanels = function (image, maxima) {
  const all = window.locateSpectra(image);
  // Nonlinear or gridded IR insets below a paired NMR worksheet need separate review.
  const useNmr = all.some((p) => p.type === 'H') && all.some((p) => p.type === 'C');
  const panels = useNmr ? all.filter((p) => ['H', 'C'].includes(p.type)) : all;
  return panels.map((p) => {
    p.skipped = panels.length < all.length;
    const slope = (p.bv - p.av) / (p.B - p.A),
      at = (x) => {
        const value = p.av + (p.crop.x + x + 0.5 - p.A) * slope;
        return p.microns ? 10000 / value : value;
      };
    const found = maxima(p.profile, p.threshold).map((x) => ({ x: at(x), height: p.profile[Math.floor(x)] }));
    const xs = found.map((f) => f.x);
    p.values = (p.type === 'H' ? window.combineLines(xs, p.frequency) : xs)
      .filter((x) =>
        p.type === 'IR' || p.type === 'MS'
          ? x > 0 && x < 5000
          : p.type === 'C'
            ? x >= -100 && x <= 350
            : x >= -10 && x <= 30,
      )
      .map((x) => Number(x.toFixed(p.type === 'IR' ? 0 : p.type === 'C' ? 1 : 2)));
    p.values = [...new Set(p.values)];
    p.text = p.values.join(', ');
    p.ready =
      p.values.length > 0 &&
      p.values.length <= 100 &&
      p.labels >= 3 &&
      p.err < Math.max(2.2, image.width * 0.003);
    return p;
  });
};
window.panelsReady = (panels) =>
  panels.length > 0 &&
  panels.length <= 2 &&
  new Set(panels.map((x) => x.type)).size === panels.length &&
  panels.every((x) => x.ready && !x.long) &&
  (panels.length === 1 || panels.every((p) => ['H', 'C'].includes(p.type)));
