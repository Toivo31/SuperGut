/* SuperGut UI · the two map views.
   Territory: an isometric grid of plots; each firm's raised cluster = market share (a metaphor: area grows with share relative to month 1),
   firm cards = six-input radar + four stock bars, bubbles = this month's move and its d20 result.
   Strategy space: price (x) against demand pull = appeal × access (y), with equal-share lines.
   Every colour comes from CSS classes in app.css, so the map reskins with the theme. */
(() => {
const P2 = a => a.map(p => p[0].toFixed(1) + ',' + p[1].toFixed(1)).join(' ');
const esc = s => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const style = {F1: 'you', F2: 'rival', F3: 'rival'};
const dash = {F1: '0', F2: '5 4', F3: '1.5 3'};

/* One firm at one month, as the map needs it. r = index into log; r < 0 = start (identical firms). */
function firmAt(log, r, f) {
  if (r < 0 || !log.length) return {share: 1, price: 1, x: null, stocks: null, util: .6, move: '', tier: null, start: true};
  const rec = log[r], F = rec.firms[f], dm = rec.dm?.[f];
  const tier = dm ? (dm.level === 'no_roll' ? 'none' : dm.roll?.outcome || null) : null;
  return {share: F.share, price: F.price, x: F.x, stocks: F.stocks, util: F.utilisation, move: F.move || dm?.paraphrase || '', tier, src: F.moveSource};
}
const base = (log, f) => log.length ? log[0].firms[f] : null;

/* six radar spokes, "outward = stronger", relative to month 1 */
function spokes(log, r, f) {
  const d = firmAt(log, r, f), b = base(log, f);
  if (!d.x || !b) return INPUT_KEYS.map(() => .75);
  const k = v => clamp(.75 + (v - 1) * 2.5, .2, 1.25);
  const rel = key => {
    const now = d.x[key], s = b.x[key];
    if (key === 'wildcard') return 1 + (now - s) / Math.max(5, Math.abs(s));
    if (!s) return 1;
    return VARS[key].better === 'down' ? s / now : now / s;
  };
  return INPUT_KEYS.map(key => k(rel(key)));
}
function stockBars(log, r, f) {
  const d = firmAt(log, r, f), b = base(log, f);
  return STOCK_KEYS.map(k => {
    if (!d.stocks || !b) return .5;
    const s = b.stocks[stockKey(k)], v = d.stocks[stockKey(k)];
    return clamp(.5 + (s ? (v / s - 1) : 0) * 1.5, .04, 1);
  });
}

function radar(cx, cy, R, vals, f, labels) {
  const P = (i, rr) => { const a = -Math.PI / 2 + i * Math.PI / 3; return [cx + rr * Math.cos(a), cy + rr * Math.sin(a)]; };
  let s = '<polygon class="m-radar-bg" points="' + P2([0,1,2,3,4,5].map(i => P(i, R))) + '"/>';
  s += '<polygon class="m-radar-ref" points="' + P2([0,1,2,3,4,5].map(i => P(i, R * .75))) + '"/>';
  for (let i = 0; i < 6; i++) { const e = P(i, R); s += '<line class="m-radar-axis" x1="' + cx + '" y1="' + cy + '" x2="' + e[0] + '" y2="' + e[1] + '"/>'; }
  s += '<polygon class="m-radar ' + style[f] + '" points="' + P2(vals.map((v, i) => P(i, R * v))) + '"/>';
  // each input has its own colour: a tinted spoke out to a coloured point, and a larger invisible target for the hover label
  vals.forEach((v, i) => { const p = P(i, R * v), e = P(i, R), c = 'fi-' + VARS[INPUT_KEYS[i]].ic;
    s += '<line class="m-spoke ' + c + '" x1="' + cx + '" y1="' + cy + '" x2="' + e[0] + '" y2="' + e[1] + '"/>';
    s += '<circle class="' + c + (VARS[INPUT_KEYS[i]].alt ? ' alt' : '') + '" cx="' + p[0] + '" cy="' + p[1] + '" r="4.2"/>';
    s += '<circle class="m-hit" data-tip="spoke:' + f + ':' + INPUT_KEYS[i] + '" cx="' + p[0] + '" cy="' + p[1] + '" r="10"/>'; });
  if (labels) INPUT_KEYS.forEach((key, i) => { const p = P(i, R + 10); s += '<text class="m-dim" font-size="9" x="' + p[0] + '" y="' + (p[1] + 3) + '" text-anchor="middle">' + VARS[key].name + '</text>'; });
  return s;
}

function bubble(x, y, f, d, side) {
  if (d.start) return '';
  const txt = (f === 'F1' ? 'You: ' : FIRM_NAME[f] + ': ') + (d.move || 'holds course');
  const short = txt.length > 42 ? txt.slice(0, 41) + '…' : txt;
  const w = clamp(short.length * 6.2 + 22, 120, 270), h = d.tier ? 40 : 26;
  const bx = side === 'l' ? x - w + 30 : side === 'c' ? x - w / 2 : x - 30, by = y + 18;
  const cls = 'm-bubble' + (f === 'F1' ? ' you' : '');
  let s = '<g data-tip="move:' + f + '"><path class="' + cls + '" d="M' + (x - 7) + ' ' + (by + .5) + ' L' + x + ' ' + (y + 6) + ' L' + (x + 7) + ' ' + (by + .5) + '"/>';
  s += '<rect class="' + cls + '" x="' + bx + '" y="' + by + '" width="' + w + '" height="' + h + '" rx="8"/>';
  s += '<text class="m-text" font-size="12" x="' + (bx + 10) + '" y="' + (by + 17) + '">' + esc(short) + '</text>';
  if (d.tier) s += '<text class="' + TIER[d.tier][1] + '" font-size="11" font-weight="600" x="' + (bx + 10) + '" y="' + (by + 33) + '" style="font-family:var(--font-display)">' + TIER[d.tier][0] + '</text>';
  return s + '</g>';
}

function drawTerritory(svg, log, r, aspect = 600 / 1100) {
  const VH = clamp(Math.round(1100 * aspect), 560, 900);
  // an isometric grid of square plots; a firm's plots rise as raised blocks in its muted player colour
  const cols = 22, rows = 14, top0 = 250, avail = VH - top0 - 70, half = (cols + rows) / 2;
  const th = Math.min(avail / (half + 1.2), 1000 / half / 2.6), tw = th * 2.6, bh = th * .55;
  const ox = 550 - (cols - rows) / 2 * tw / 2, oy = top0;
  const C = (i, j) => [ox + (i - j) * tw / 2, oy + (i + j) * th / 2];        // centre of plot (i, j) on the ground
  const caps = {F1: [4, 10], F2: [18, 3], F3: [6, 2]}, capG = {};
  FIRMS.forEach(f => capG[f] = C(...caps[f]));
  const reachAt = rr => {
    const out = {}; const b = FIRMS.map(f => base(log, f));
    FIRMS.forEach((f, k) => {
      const d = firmAt(log, rr, f);
      const rel = d.start || !b[k] ? 1 : d.share / b[k].share;
      const cust = d.start || !b[k] ? 1 : d.stocks.customer_base / b[k].stocks.customer_base;
      out[f] = 3.6 * Math.pow(rel, 1.6) * Math.pow(cust, .5);
    });
    return out;
  };
  const reach = reachAt(r), prev = reachAt(r - 1);
  const own = (i, j, RR) => { let o = null, bst = 1e9; FIRMS.forEach(f => { const dd = Math.hypot(i - caps[f][0], j - caps[f][1]) / RR[f]; if (dd < bst) { bst = dd; o = f; } }); return [bst <= 1 ? o : null, bst]; };
  const D = {}; FIRMS.forEach(f => D[f] = firmAt(log, r, f));
  const dia = (x, y, k = 1) => P2([[x, y - th / 2 * k], [x + tw / 2 * k, y], [x, y + th / 2 * k], [x - tw / 2 * k, y]]);
  let s = '<defs><pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line class="hatch-line" x1="0" y1="0" x2="0" y2="6"/></pattern></defs>';
  // painter's order: back plots first
  const cells = []; for (let i = 0; i < cols; i++) for (let j = 0; j < rows; j++) cells.push([i, j]);
  cells.sort((a, b) => (a[0] + a[1]) - (b[0] + b[1]) || a[0] - b[0]);
  for (const [i, j] of cells) {
    const [x, y] = C(i, j); const [o, dist] = own(i, j, reach); const [op] = own(i, j, prev);
    const capOf = FIRMS.find(f => caps[f][0] === i && caps[f][1] === j);
    const tip = o ? ' data-tip="land:' + o + '"' : '';
    let ty = y;
    if (o) {
      const h = bh * (capOf ? 2.4 : 1), t = y - h, g = 'gb ' + o;
      // left and right faces, then the top
      s += '<g class="' + g + '"' + tip + '><polygon class="sl" points="' + P2([[x - tw / 2, y], [x, y + th / 2], [x, t + th / 2], [x - tw / 2, t]]) + '"/>';
      s += '<polygon class="sr" points="' + P2([[x + tw / 2, y], [x, y + th / 2], [x, t + th / 2], [x + tw / 2, t]]) + '"/>';
      s += '<polygon class="st" points="' + dia(x, t) + '"/></g>';
      ty = t;
      if (D[o].util > .85 && dist > .7) s += '<polygon class="hx-hatch" points="' + dia(x, t) + '"/>';
    } else s += '<polygon class="hx-open" stroke-width=".8" points="' + dia(x, y, .96) + '"/>';
    if (r > 0 && o !== op && !capOf) s += '<polygon class="' + (o ? 'hx-won' : 'hx-lost') + '" points="' + dia(x, ty, .62) + '"/>';
    if (capOf) s += '<text class="m-disp" font-size="12" x="' + x + '" y="' + (ty + 4) + '" text-anchor="middle" style="fill:var(--map-text)">★</text>';
  }
  const mid = C(cols - 1, rows - 1);
  s += '<text class="m-dim" font-size="12" letter-spacing="1.5" x="' + mid[0] + '" y="' + (mid[1] + th + 8) + '" text-anchor="middle" style="font-family:var(--font-display)">BUYERS NOT YET WON</text>';
  FIRMS.forEach(f => {
    const [x, y0] = capG[f], y = y0 - bh * 2.4, d = D[f]; const cw = 200, ch = 152, left = {F1: 24, F3: 450, F2: 876}[f], top = 62;
    s += '<line class="m-link" x1="' + x + '" y1="' + (y - th / 2) + '" x2="' + (left + cw / 2) + '" y2="' + (top + ch) + '"/>';
    s += '<g data-tip="card:' + f + '"><rect class="m-card' + (f === 'F1' ? ' you' : '') + '" x="' + left + '" y="' + top + '" width="' + cw + '" height="' + ch + '" rx="' + 8 + '"/>';
    s += '<rect class="gk ' + f + '" x="' + (left + 12) + '" y="' + (top + 12) + '" width="10" height="10" rx="2"/>';
    s += '<text class="m-disp" font-size="16" x="' + (left + 28) + '" y="' + (top + 23) + '">' + (f === 'F1' ? 'Vireon (you)' : FIRM_NAME[f]) + '</text>';
    s += '<text class="m-num" font-size="13" x="' + (left + cw - 12) + '" y="' + (top + 23) + '" text-anchor="end">' + (d.start ? '—' : (100 * d.share).toFixed(1) + '%') + '</text>';
    s += radar(left + 56, top + 90, 42, spokes(log, r, f), f, false);
    stockBars(log, r, f).forEach((v, i) => {
      const k = STOCK_KEYS[i], bx = left + 112, by = top + 56 + i * 24;
      s += '<text class="m-dim" font-size="11" x="' + bx + '" y="' + (by - 4) + '">' + VARS[k].name + '</text>';
      s += '<rect class="m-track" x="' + bx + '" y="' + by + '" width="76" height="6" rx="3"/><rect class="f-' + VARS[k].hue + '" x="' + bx + '" y="' + by + '" width="' + (76 * v).toFixed(1) + '" height="6" rx="3"/>';
    });
    s += '</g>';
    s += bubble(x, y - th / 2, f, d, f === 'F2' ? 'l' : f === 'F3' ? 'c' : 'r');
  });
  s += '<text class="m-dim" font-size="12" x="1088" y="' + (VH - 24) + '" text-anchor="end">Each firm holds the raised plots in its colour, and its cluster grows with market share · dashed outline: changed hands this month · red stripes: plant more than 85% busy</text>';
  svg.setAttribute('viewBox', '0 0 1100 ' + VH);
  svg.innerHTML = s;
}

function drawStrategy(svg, log, r, sigma, aspect = 600 / 1100) {
  const VH = clamp(Math.round(1100 * aspect), 560, 900);
  const L = 100, Rr = 1060, T = 80, B = VH - 120;
  svg.setAttribute('viewBox', '0 0 1100 ' + VH);
  if (!log.length || r < 0) {
    svg.innerHTML = '<text class="m-dim" font-size="15" x="550" y="' + VH / 2 + '" text-anchor="middle">The strategy space appears after the first month: it plots each firm’s price against its demand pull.</text>';
    return;
  }
  const pts = []; for (let i = 0; i <= r; i++) FIRMS.forEach(f => { const F = log[i].firms[f]; pts.push([F.price, F.x.appeal * F.x.market_access]); });
  let px0 = Math.min(...pts.map(p => p[0])), px1 = Math.max(...pts.map(p => p[0]));
  let wy0 = Math.min(...pts.map(p => p[1])), wy1 = Math.max(...pts.map(p => p[1]));
  const padP = Math.max((px1 - px0) * .25, px0 * .02), padW = Math.max((wy1 - wy0) * .25, wy0 * .03);
  px0 -= padP; px1 += padP; wy0 -= padW; wy1 += padW;
  const X = p => L + (Rr - L) * (p - px0) / (px1 - px0), Y = w => B - (B - T) * (w - wy0) / (wy1 - wy0);
  let s = '<rect class="m-grid" fill="none" x="' + L + '" y="' + T + '" width="' + (Rr - L) + '" height="' + (B - T) + '"/>';
  for (let k = 0; k <= 4; k++) { const p = px0 + (px1 - px0) * k / 4; s += '<line class="m-grid" x1="' + X(p) + '" x2="' + X(p) + '" y1="' + T + '" y2="' + B + '"/><text class="m-gridtext" font-size="13" x="' + X(p) + '" y="' + (B + 18) + '" text-anchor="middle">' + p.toFixed(3) + '</text>'; }
  for (let k = 0; k <= 3; k++) { const w = wy0 + (wy1 - wy0) * k / 3; s += '<line class="m-grid" x1="' + L + '" x2="' + Rr + '" y1="' + Y(w) + '" y2="' + Y(w) + '"/><text class="m-gridtext" font-size="13" x="' + (L - 10) + '" y="' + (Y(w) + 4) + '" text-anchor="end">' + w.toFixed(3) + '</text>'; }
  // solid axes with arrowheads, so they read as axes and not as more grid lines
  s += '<path class="m-axis" fill="none" d="M' + L + ' ' + (T - 14) + ' L' + L + ' ' + B + ' L' + (Rr + 14) + ' ' + B + '"/>' +
    '<path class="m-axis-head" d="M' + (L - 6) + ' ' + (T - 4) + ' L' + L + ' ' + (T - 16) + ' L' + (L + 6) + ' ' + (T - 4) + 'Z"/>' +
    '<path class="m-axis-head" d="M' + (Rr + 4) + ' ' + (B - 6) + ' L' + (Rr + 16) + ' ' + B + ' L' + (Rr + 4) + ' ' + (B + 6) + 'Z"/>';
  s += '<text class="m-axis-title" font-size="16" x="' + ((L + Rr) / 2) + '" y="' + (B + 44) + '" text-anchor="middle">Price → cheaper on the left</text>';
  s += '<text class="m-axis-title" font-size="16" transform="translate(28 ' + ((T + B) / 2) + ') rotate(-90)" text-anchor="middle">Demand pull = appeal × access ↑</text>';
  // equal-share lines: share depends on w · p^(1-σ), so equal share means w = k · p^(σ-1)
  const F0 = log[0].firms.F1, k0 = F0.x.appeal * F0.x.market_access / Math.pow(F0.price, sigma - 1);
  [-.1, -.05, 0, .05, .1].forEach(dk => {
    const k = k0 * (1 + dk), line = [];
    for (let i = 0; i <= 80; i++) { const p = px0 + (px1 - px0) * i / 80, w = k * Math.pow(p, sigma - 1); if (w >= wy0 && w <= wy1) line.push([X(p), Y(w)]); }
    if (line.length > 1) {
      s += '<polyline class="m-grid" fill="none" stroke-width="' + (dk === 0 ? 1.6 : 1) + '" stroke-dasharray="' + (dk === 0 ? '0' : '5 5') + '" style="stroke:var(--line2)" points="' + P2(line) + '"/>';
      s += '<text class="m-gridtext" font-size="12" x="' + (line[0][0] + 6) + '" y="' + (line[0][1] - 6) + '">' + (dk === 0 ? 'month-1 share' : (dk > 0 ? '+' : '') + Math.round(dk * 100) + '% share') + '</text>';
    }
  });
  s += '<text class="m-dim" font-size="13" letter-spacing="1.2" x="' + (L + 12) + '" y="' + (T + 20) + '" style="font-family:var(--font-display)">MORE SHARE ↖</text>';
  FIRMS.forEach(f => {
    const pos = i => [X(log[i].firms[f].price), Y(log[i].firms[f].x.appeal * log[i].firms[f].x.market_access)];
    const tr = []; for (let i = 0; i <= r; i++) tr.push(pos(i));
    s += '<polyline class="m-trail ' + style[f] + '" stroke-dasharray="' + dash[f] + '" points="' + P2(tr) + '"/>';
    for (let i = 0; i < r; i++) { const [a, b] = pos(i); s += '<circle class="m-dim" cx="' + a + '" cy="' + b + '" r="2.5"/>'; }
  });
  // label positions, nudged apart so firms at the same spot stay readable
  const lab = FIRMS.map(f => ({f, y: Y(log[r].firms[f].x.appeal * log[r].firms[f].x.market_access)})).sort((p, q) => p.y - q.y);
  for (let i = 1; i < lab.length; i++) if (lab[i].y - lab[i - 1].y < 32) lab[i].y = lab[i - 1].y + 32;
  const labY = Object.fromEntries(lab.map(o => [o.f, o.y]));
  FIRMS.forEach(f => {
    const F = log[r].firms[f], x = X(F.price), y = Y(F.x.appeal * F.x.market_access), ly = labY[f];
    const rc = clamp(14 * Math.sqrt(F.x.capacity / log[0].firms[f].x.capacity), 9, 26), u = F.utilisation;
    s += '<g data-tip="card:' + f + '"><circle class="m-glyph ' + style[f] + '" cx="' + x + '" cy="' + y + '" r="' + rc + '" stroke-dasharray="' + dash[f] + '"/>';
    const a1 = -Math.PI / 2 + 2 * Math.PI * Math.min(u, .999), ri = rc - 5;
    s += '<path fill="none" stroke-width="3" class="' + (u > .85 ? 'f-risk' : 'f-prod') + '" style="fill:none" d="M' + x + ' ' + (y - ri) + ' A' + ri + ' ' + ri + ' 0 ' + (u > .5 ? 1 : 0) + ' 1 ' + (x + ri * Math.cos(a1)) + ' ' + (y + ri * Math.sin(a1)) + '"/>';
    if (Math.abs(ly - y) > 2) s += '<line class="m-link" x1="' + (x + rc) + '" y1="' + y + '" x2="' + (x + rc + 6) + '" y2="' + (ly - 8) + '"/>';
    s += '<text class="m-disp" font-size="13" x="' + (x + rc + 8) + '" y="' + (ly - 4) + '">' + (f === 'F1' ? 'Vireon (you)' : FIRM_NAME[f]) + '</text>';
    s += '<text class="m-num" font-size="11" x="' + (x + rc + 8) + '" y="' + (ly + 11) + '">' + (100 * F.share).toFixed(1) + '% · plant ' + Math.round(100 * u) + '% used</text></g>';
  });
  svg.innerHTML = s;
}

window.SGMap = {drawTerritory, drawStrategy, firmAt};
})();
