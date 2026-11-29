/* SuperGut UI · the two map views.
   Territory: a flat hex board; land = market share (a metaphor: area grows with share relative to month 1),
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
  const R0 = 19, cols = 30, ox = 100, oy = 236, rows = Math.floor((VH - oy - 60) / (R0 * Math.sqrt(3))), hw = R0 * 1.5, hh = R0 * Math.sqrt(3);
  const C = (c, w) => [ox + c * hw, oy + w * hh + (c % 2 ? hh / 2 : 0)];
  const caps = {F1: [5, rows - 5], F2: [24, rows - 5], F3: [14, Math.max(3, Math.round(rows * .28))]}, capG = {};
  FIRMS.forEach(f => capG[f] = C(...caps[f]));
  const reachAt = rr => {
    const out = {}; const b = FIRMS.map(f => base(log, f));
    FIRMS.forEach((f, i) => {
      const d = firmAt(log, rr, f);
      const rel = d.start || !b[i] ? 1 : d.share / b[i].share;
      const cust = d.start || !b[i] ? 1 : d.stocks.customer_base / b[i].stocks.customer_base;
      out[f] = hh * 3.9 * Math.pow(rel, 1.6) * Math.pow(cust, .5);
    });
    return out;
  };
  const reach = reachAt(r), prev = reachAt(r - 1);
  const own = (x, y, RR) => { let o = null, bst = 1e9; FIRMS.forEach(f => { const dd = Math.hypot(x - capG[f][0], y - capG[f][1]) / RR[f]; if (dd < bst) { bst = dd; o = f; } }); return [bst <= 1 ? o : null, bst]; };
  const D = {}; FIRMS.forEach(f => D[f] = firmAt(log, r, f));
  let s = '<defs><pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line class="hatch-line" x1="0" y1="0" x2="0" y2="6"/></pattern></defs>';
  const hex = (x, y, rr) => P2([0,1,2,3,4,5].map(k => { const a = Math.PI / 3 * k; return [x + rr * Math.cos(a), y + rr * Math.sin(a)]; }));
  for (let w = 0; w < rows; w++) for (let c = 0; c < cols; c++) {
    const [x, y] = C(c, w); const [o, b] = own(x, y, reach); const [op] = own(x, y, prev);
    const isCap = FIRMS.find(f => caps[f][0] === c && caps[f][1] === w);
    const cls = o ? (o === 'F1' ? 'hx-you' : 'hx-rival') : 'hx-open';
    s += '<polygon class="' + cls + '" stroke-width=".8" points="' + hex(x, y, R0 - 1.2) + '"' + (o ? ' data-tip="land:' + o + '"' : '') + '/>';
    if (o && D[o].util > .85 && b > .7) s += '<polygon class="hx-hatch" points="' + hex(x, y, R0 - 1.2) + '"/>';
    if (r > 0 && o !== op && !isCap) s += '<polygon class="' + (o ? 'hx-won' : 'hx-lost') + '" points="' + hex(x, y, (R0 - 1.2) * .78) + '"/>';
  }
  const mid = C(14.5, rows - 1.4);
  s += '<text class="m-dim" font-size="12" letter-spacing="1.5" x="' + mid[0] + '" y="' + mid[1] + '" text-anchor="middle" style="font-family:var(--font-display)">BUYERS NOT YET WON</text>';
  FIRMS.forEach(f => {
    const [x, y] = capG[f], d = D[f]; const cw = 200, ch = 152, left = {F1: 24, F3: 450, F2: 876}[f], top = 62;
    s += '<line class="m-link" x1="' + x + '" y1="' + y + '" x2="' + (left + cw / 2) + '" y2="' + (top + ch) + '"/>';
    s += '<g data-tip="card:' + f + '"><rect class="m-card' + (f === 'F1' ? ' you' : '') + '" x="' + left + '" y="' + top + '" width="' + cw + '" height="' + ch + '" rx="' + 8 + '"/>';
    s += '<text class="m-disp" font-size="16" x="' + (left + 12) + '" y="' + (top + 23) + '">' + (f === 'F1' ? 'Vireon (you)' : FIRM_NAME[f]) + '</text>';
    s += '<text class="m-num" font-size="13" x="' + (left + cw - 12) + '" y="' + (top + 23) + '" text-anchor="end">' + (d.start ? '—' : (100 * d.share).toFixed(1) + '%') + '</text>';
    s += radar(left + 56, top + 90, 42, spokes(log, r, f), f, false);
    stockBars(log, r, f).forEach((v, i) => {
      const k = STOCK_KEYS[i], bx = left + 112, by = top + 56 + i * 24;
      s += '<text class="m-dim" font-size="11" x="' + bx + '" y="' + (by - 4) + '">' + VARS[k].name + '</text>';
      s += '<rect class="m-track" x="' + bx + '" y="' + by + '" width="76" height="6" rx="3"/><rect class="f-' + VARS[k].hue + '" x="' + bx + '" y="' + by + '" width="' + (76 * v).toFixed(1) + '" height="6" rx="3"/>';
    });
    s += '</g>';
    // capital marker
    s += '<polygon class="' + (f === 'F1' ? 'hx-you' : 'hx-rival') + '" stroke-width="2.4" points="' + hex(x, y, R0 - 1.2) + '"/>';
    s += '<text class="m-disp" font-size="12" x="' + x + '" y="' + (y + 4) + '" text-anchor="middle" style="fill:' + (f === 'F1' ? 'var(--page)' : 'var(--map-text)') + '">★</text>';
    s += bubble(x, y, f, d, f === 'F2' ? 'l' : f === 'F3' ? 'c' : 'r');
  });
  s += '<text class="m-dim" font-size="12" x="1088" y="' + (VH - 44) + '" text-anchor="end">Area roughly follows market share · dashed outline: changed hands this month · red stripes: plant more than 85% busy</text>';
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
  s += '<text class="m-dim" font-size="14" x="' + ((L + Rr) / 2) + '" y="' + (B + 40) + '" text-anchor="middle">Price → cheaper on the left</text>';
  s += '<text class="m-dim" font-size="14" transform="translate(30 ' + ((T + B) / 2) + ') rotate(-90)" text-anchor="middle">Demand pull = appeal × access</text>';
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
