/* SuperGut UI · app logic.
   Pages and what each one owns (one job per page, no duplicate actions):
   - Command:     play your firm this month. Only actions: End month, Skip.
   - Round report: explains one month (overlay). Analysis → History reopens it for past months.
   - Analysis:    read-only history, comparison and exports.
   - Game master: a pull-up drawer on Command (rival moves, shocks, auto-run, engine and status). Nothing is injected unless added there.
   - Setup:       settings for a new run; the only place that starts a new run.
   - Manual:      how the sim works, incl. the dungeon master diagram and the variable reference.
   The theme switcher in the top bar is a display preference, not a sim control. */
const THEMES = [['parchment', 'War room'], ['signal', 'Signal'], ['daylight', 'Daylight']];
const KEY = 'supergut-ui-v1', SETUP_KEY = 'market-simulation-setup-v1', THEME_KEY = 'supergut-theme';
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const fmt = (v, d = 2) => v == null || !isFinite(v) ? '—' : Number(v).toLocaleString('en-GB', {minimumFractionDigits: d, maximumFractionDigits: d});
const sgn = (v, d = 2) => { const r = Number(Number(v).toFixed(d)); return r === 0 ? fmt(0, d) : (r > 0 ? '+' : '') + fmt(r, d); };
const ic = n => '<svg class="ic"><use href="#i-' + n + '"/></svg>';
const FAMILIES = [['cash', ['wildcard']], ['knowledge', ['marginal_cost', 'appeal']], ['customer_base', ['market_access']], ['capacity_stock', ['capacity', 'fixed_cost']]];
const colClass = k => VARS[k].ic ? 'ci-' + VARS[k].ic : 'c-' + VARS[k].hue;
function colourKey() {   // the colour rule as a picture: each stock, and the inputs it feeds in shades of its colour
  return '<div class="ckey" role="img" aria-label="Colour key: each stock has its own colour; the inputs it feeds use shades of that colour">' + FAMILIES.map(([s, ins]) =>
    '<div class="fam c-' + VARS[s].hue + '"><div class="fs">' + glyph(s, true) + '<b>' + VARS[s].name + '</b><small>stock</small></div>' +
    ins.map(k => '<div class="fi">' + glyph(k, true) + '<span>' + VARS[k].name + '</span><small>input' + (VARS[k].alt ? ', hollow on radar' : '') + '</small></div>').join('') + '</div>').join('') + '</div>';
}
const glyph = (k, sm) => { const V = VARS[k]; return '<span class="g ' + (sm ? 'sm ' : '') + (V.kind === 'stock' ? 'stock' : 'input') + (V.ic ? ' ci-' + V.ic : ' c-' + V.hue) + '">' + ic(V.icon) + '</span>'; };
const tierTag = t => t ? '<span class="tier ' + t + '">' + TIER[t][0] + '</span>' : '';
const uuid = () => (crypto.randomUUID ? crypto.randomUUID() : 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, c => { const r = Math.random() * 16 | 0; return (c === 'x' ? r : (r & 3 | 8)).toString(16); }));
const words = t => t.trim() ? t.trim().split(/\s+/).length : 0;
const HOLD = 'Hold course this month: no new spending.';

/* ---------- state ---------- */
function loadJSON(k, d) { try { return Object.assign(d, JSON.parse(localStorage.getItem(k) || '{}')); } catch { return d; } }
const S = loadJSON(KEY, {session: '', log: [], mode: 'sample', models: {}, queued: {}, shocks: [], draft: '', budget: 0, mapView: 'territory', autoN: 6});
let setup = loadJSON(SETUP_KEY, {run: {}, params: {}, events_off: [], calibrate: false});
const R = {busy: false, auto: null, replay: null, present: false, notice: '', setupDefaults: null, modelList: null, report: null, confirmNew: false, gmTab: 'moves', ledger: 'F1'};
function save() { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) { R.notice = 'Could not save the run in this browser: ' + e.message; } }
function saveSetup() { try { localStorage.setItem(SETUP_KEY, JSON.stringify(setup)); } catch {} }
const last = () => S.log[S.log.length - 1];
const month = () => S.log.length + 1;
const sigma = () => last()?.setup?.calibrated ? (R.setupDefaults?.calibration?.theta?.sigma || R.setupDefaults?.calibration?.theta?.['demand.sigma'] || 3.71) : 3.32;

async function api(path, body) {
  const res = await fetch(path, body === undefined ? {} : {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
  let data; try { data = await res.json(); } catch { data = {}; }
  if (!res.ok) throw new Error(data.error || 'The server answered ' + res.status + '.');
  return data;
}

/* ---------- top bar ---------- */
function renderHud() {
  const L = last(), P = S.log[S.log.length - 2], F = L?.firms.F1 || R.start?.firms.F1, Fp = P?.firms.F1;
  const page = (location.hash.slice(1) || 'command').split('/')[0];
  const res = STOCK_KEYS.map(k => {
    const v = F?.stocks[stockKey(k)], d = Fp ? v - Fp.stocks[stockKey(k)] : null;
    return '<div class="res c-' + VARS[k].hue + '" data-tip="v:' + k + '">' + glyph(k, true) + '<div><div class="v">' + (v == null ? '—' : fmt(v, VARS[k].d)) + '</div><div class="d' + (d < 0 ? ' bad' : '') + '">' + (d == null ? VARS[k].name : sgn(d, VARS[k].d) + ' ' + VARS[k].name.toLowerCase()) + '</div></div></div>';
  }).join('');
  const prof = F?.profit?.total, kpi = (k, label, v, alert) => '<div class="kpi' + (alert ? ' alert' : '') + '" data-tip="v:' + k + '"><small>' + label + '</small><span>' + v + '</span></div>';
  const status = R.auto ? 'auto-run ' + R.auto.done + '/' + R.auto.n : R.busy ? 'running…' : 'your orders';
  $('#hud').innerHTML =
    '<div class="round"><b class="num">' + month() + '</b><small>Month<br>' + esc(status) + '</small></div>' + res + '<div class="sp"></div>' +
    (R.auto ? '<a class="kpi" href="#gm/auto" style="text-decoration:none;color:inherit"><small>Auto-run</small><span>' + R.auto.done + ' of ' + R.auto.n + ' ›</span></a>' : '') +
    kpi('profit', 'Profit', prof != null ? fmt(prof, 2) : '—', prof < 0) + kpi('share', 'Share', F?.share != null ? fmt(100 * F.share, 1) + '%' : '—') + kpi('price', 'Price', F?.price != null ? fmt(F.price, 3) : '—') +
    '<nav class="modes" aria-label="Pages">' + [['command', 'Command'], ['analysis', 'Analysis'], ['setup', 'Setup'], ['manual', 'Manual']].filter(([k]) => !window.EMBED || k === 'command' || k === 'manual')
      .map(([k, l]) => '<button data-go="' + k + '"' + (page === k ? ' aria-current="page"' : '') + '>' + l + '</button>').join('') + '</nav>' +
    (window.EMBED ? '' : '<div class="modes"><select id="theme" aria-label="Theme" class="btn" style="padding:4px 6px">' + THEMES.map(([k, l]) => '<option value="' + k + '"' + (document.documentElement.dataset.theme === k ? ' selected' : '') + '>' + l + '</option>').join('') + '</select></div>');
  $$('[data-go]', $('#hud')).forEach(b => b.onclick = () => location.hash = b.dataset.go);
  if ($('#theme')) $('#theme').onchange = e => { document.documentElement.dataset.theme = e.target.value; try { localStorage.setItem(THEME_KEY, e.target.value); } catch {} render(); };
}

/* Model texts call the player's firm F1 or Firm 1; players read it as VIREON. */
const vir = t => String(t ?? '').replace(/\b(?:F|Firm )1\b/g, 'VIREON');
/* ---------- Snippet (?embed=1): Vireon's figures, a move box and the live round ---------- */
const SNIP_BUDGET = 30;   // every move in the snippet spends €30M; the full sim lets the player choose
function renderSnippet(v) {
  ensureStart();
  const L = last(), P = S.log[S.log.length - 2], F = L?.firms.F1 || R.start?.firms.F1, Fp = P?.firms.F1;
  const due = k => { const m = L?.firms.F1.arrivals?.[k]; return m ? '<small class="due" title="A funded change reaches this in month ' + m + '">change due M' + m + '</small>' : ''; };
  const stocks = STOCK_KEYS.map(k => {
    const x = F?.stocks[stockKey(k)], d = Fp && x != null ? x - Fp.stocks[stockKey(k)] : null;
    return '<div class="sst c-' + VARS[k].hue + '" data-tip="v:' + k + '">' + glyph(k, true) + '<span class="n">' + VARS[k].name + '</span><span class="v">' + (x == null ? '—' : fmt(x, VARS[k].d)) +
      (d != null && Math.abs(d) >= Math.pow(10, -VARS[k].d) / 2 ? '<small class="' + (d < 0 ? 'bad' : '') + '">' + sgn(d, VARS[k].d) + '</small>' : '') + due(k) + '</span></div>';
  }).join('');
  const dials = INPUT_KEYS.filter(k => k !== 'wildcard').map(k => { const now = F?.x[k];
    return '<div class="dial ci-' + VARS[k].ic + '" data-tip="v:' + k + '">' + glyph(k, true) + '<div class="lab">' + VARS[k].name + '</div><div class="val">' + (now == null ? '—' : fmt(now, VARS[k].d)) + '<small>' + esc(VARS[k].unit) + '</small></div>' + (due(k) ? '<div class="dialdue">' + due(k) + '</div>' : '') + '</div>'; }).join('');
  v.innerHTML = '<div class="snip">' +
    '<aside class="side l"><div class="ribbon">Vireon’s stocks</div><div class="ssts">' + stocks + '</div>' +
      '<div class="ribbon">Vireon’s inputs</div><div class="dials">' + dials + '</div>' +
      '<div class="ribbon">One-off this month</div><div class="ssts">' +
        '<div class="sst c-' + VARS.wildcard.hue + '" data-tip="v:wildcard">' + glyph('wildcard', true) + '<span class="n">One-off payments (wildcard)</span><span class="v">' + (F?.x.wildcard == null ? '—' : fmt(F.x.wildcard, VARS.wildcard.d)) + '</span></div></div></aside>' +
    '<section class="snmain"><header class="snhead"><b>Month ' + (R.busy ? S.log.length + 1 : month()) + '</b><span class="snlinks">' + (R.auto ? '<span class="snauto" role="status">Auto-running ' + Math.min(R.auto.done + 1, R.auto.n) + ' of ' + R.auto.n + '</span><button type="button" id="snAutoStop"' + (R.auto.stop ? ' disabled' : '') + '>' + (R.auto.stop ? 'Stopping…' : 'Stop') + '</button>'
      : '<span class="snauto"><button type="button" id="snAuto"' + (R.busy ? ' disabled' : '') + ' title="The firm models play every firm, Vireon included, for this many months">Auto-run</button><input id="snAutoN" type="number" min="1" max="60" value="' + (S.autoN || 6) + '" aria-label="Months to auto-run"' + (R.busy ? ' disabled' : '') + '></span>') +
      (S.log.length && !R.busy && !R.auto ? '<button type="button" id="snNew">Start over</button>' : '') + '<a href="/sim" target="_blank" rel="noopener">Open full sim ↗</a></span></header>' +
      '<form class="snorders" id="orders" autocomplete="off"><div class="sheet"><label for="move">What should Vireon do this month?</label>' +
        '<textarea id="move" maxlength="1000" placeholder="For example: open two distributors in Germany and train their sales teams.">' + esc(S.draft) + '</textarea></div>' +
        '<button class="cta" id="end" type="submit"' + (R.busy || R.auto ? ' disabled' : '') + '>' + (R.busy ? 'Running…' : 'Run month') + '</button>' +
        (R.notice ? '<p class="notice' + (R.bad ? ' bad' : '') + '" style="grid-column:1/-1" role="status">' + esc(R.notice) + '</p>' : '') + '</form>' +
      '<div id="prog" class="snprog"></div></section></div>';
  renderSnipProgress(R.lastProg, !R.busy && !R.lastProg);
  const mv = $('#move');
  mv.oninput = () => { S.draft = mv.value; save(); };
  const ab = $('#snAuto'); if (ab) ab.onclick = () => { const n = Math.round(Number($('#snAutoN').value)); if (!(n >= 1 && n <= 60)) { $('#snAutoN').focus(); return; } S.autoN = n; save(); startAuto(n); };
  const sb = $('#snAutoStop'); if (sb) sb.onclick = () => { if (R.auto) { R.auto.stop = true; keepAuto(); render(); } };
  const an = $('#snAutoN'); if (an) { an.oninput = () => { const n = Math.round(Number(an.value)); if (n >= 1 && n <= 60) { S.autoN = n; save(); } }; an.onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); $('#snAuto')?.click(); } }; }
  const nb = $('#snNew'); if (nb) nb.onclick = () => { S.log = []; S.session = ''; R.start = null; S.shocks = []; S.queued = {}; S.draft = ''; R.lastProg = null; R.notice = ''; save(); render(); };
  $('#orders').onsubmit = e => { e.preventDefault(); const t = mv.value.trim();
    if (words(t) > 60) { R.notice = 'Keep the move under 60 words.'; R.bad = true; return render(); }
    const cash = F?.stocks.cash ?? 136;
    runRound(t ? {decision: t, budget: Math.max(0, Math.min(SNIP_BUDGET, Math.floor(cash)))} : {decision: HOLD, budget: 0}).catch(() => {}); };
}

/* The snippet's live round: the four steps, then the firms' decisions (left) beside the scenario that happened (right),
   a button for the other scenarios, and the price changes. All texts are shown in full. */
const tailTag = sc => sc?.tail && sc.tail !== 'none' ? '<span class="tailtag ' + (sc.tail === 'positive' ? 'pos' : 'neg') + '" title="A rare, high-impact outcome (' + esc(sc.tail) + ' tail)">Tail event</span>' : '';
function vireonFx(sc) {   // the changes a scenario makes for Vireon (its own rows and outside events), folded
  const mine = (sc.rows || []).filter(x => x.firm === 'F1' || x.kind === 'outside');
  return '<details class="fold"><summary>Effects for Vireon</summary>' + (mine.length ? rowsHtml(mine) : '<p class="muted">Nothing changes for Vireon in this scenario.</p>') + '</details>';
}
const SNIP_STEPS = ['Firm decisions', 'Scenarios', 'Decision model', 'Optimize prices'];
function renderSnipProgress(p, idle = false) {
  const el = $('#prog'); if (!el) return;
  const done = !idle && p?.complete, s0 = stepOf(p), st = idle ? -1 : done ? 4 : s0 === 0 ? 0 : s0 <= 4 ? 1 : 2;
  const ev = p?.events || [], moves = {}, jev = ev.find(e => e.k === 'jev');
  ev.filter(e => e.k === 'move').forEach(e => { moves[e.firm] = e; });
  const L = done ? last() : null;
  const steps = '<ol class="snsteps">' + SNIP_STEPS.map((n, i) => '<li class="' + (i < st ? 'done' : i === st ? 'now' : '') + '"><span class="k">' + (i === st ? '<span class="spin" aria-hidden="true"></span>' : i < st ? '✓' : i + 1) + '</span>' + n + '</li>').join('') + '</ol>';
  // say plainly when the models were not reached, so canned output is never mistaken for a real run
  const llmFb = L ? L.llmFallbacks : p?.fallbacks, dmFb = L ? !!L.warning : !!jev?.fallback;
  const warn = (llmFb ? '<p class="snwarn">The language models did not answer (' + llmFb + ' fallback' + (llmFb > 1 ? 's' : '') + '), so canned moves and scenarios were used. Check that the OpenRouter key is set.</p>' : '') +
    (dmFb ? '<p class="snwarn">The decision model was not reachable, so every scenario got equal odds.</p>' : '');
  if (idle) { el.innerHTML = steps + '<p class="muted">Write a move and press Run month. The steps fill in as they finish, which takes about 40 seconds.</p>'; return; }
  // left: one bubble per firm, stacked, appearing as each decision comes in
  const bubbles = FIRMS.map(f => { const m = moves[f] || (L ? {text: L.firms[f].move || L.dm?.[f]?.paraphrase} : null);
    return m ? '<div class="snbub' + (f === 'F1' ? ' you' : '') + '"><b>' + (f === 'F1' ? 'VIREON' : FIRM_NAME[f]) + '</b><p>' + esc(vir(m.text || 'Holds course this month.')) + '</p></div>' : ''; }).join('') ||
    '<p class="wait">The firms are deciding<i>.</i><i>.</i><i>.</i></p>';
  // right: the scenario that happened, with Vireon's effects in a dropdown
  let story;
  if (L) {
    const pick = L.scenarios[L.selected] || {};
    const evs = (L.events || []).map(e => typeof e === 'string' ? e : e.headline || e.title || e.narration || '').filter(Boolean);
    story = '<div class="snpick"><div class="snpt"><h3>' + esc(vir(pick.title || 'The month')) + tailTag(pick) + '</h3>' + (pick.probability != null ? '<span class="snodds">' + Math.round(100 * pick.probability) + '% odds</span>' : '') + '</div><p>' + esc(vir(pick.impact || '')) + '</p>' +
      (evs.length ? '<p class="muted">Outside event: ' + evs.map(e => esc(vir(e))).join(' ') + '</p>' : '') +
      vireonFx(pick) + '</div>';
  } else story = '<p class="wait">' + (st >= 1 ? 'The dungeon master is writing what happens' : 'Waiting for the decisions') + '<i>.</i><i>.</i><i>.</i></p>';
  let alts = '', prices = '';
  if (L) {
    const others = L.scenarios.map((sc, i) => [sc, i]).filter(([, i]) => i !== L.selected).sort((a, b) => b[0].probability - a[0].probability);
    if (others.length) alts = '<button type="button" class="btn snaltbtn" id="snAlt" aria-expanded="' + !!R.snAlt + '">' + (R.snAlt ? 'Hide' : 'Show') + ' alternative scenarios (' + others.length + ')</button>' +
      (R.snAlt ? '<div class="snalts">' + others.map(([sc]) => '<div class="snalt"><div class="snpt"><h3>' + esc(vir(sc.title)) + tailTag(sc) + '</h3><span class="snodds">' + Math.round(100 * (sc.probability || 0)) + '% odds</span></div><p>' + esc(vir(sc.impact || '')) + '</p>' + vireonFx(sc) + '</div>').join('') + '</div>' : '');
    // three small bar columns side by side: price, profit and market share, each with its change from last month
    const P = S.log[S.log.length - 2];
    const col = (title, get, d, unit) => { const vals = FIRMS.map((f, i) => get(f, i)), mx = Math.max(...vals.map(v => Math.abs(v[1]))) || 1;
      return '<div class="sncolm"><h4>' + title + '</h4>' + FIRMS.map((f, i) => { const [a, b] = vals[i], dd = b - a, flat = Math.abs(dd) < Math.pow(10, -d) / 2;
        return '<div class="snpr' + (f === 'F1' ? ' you' : '') + '"><span>' + (f === 'F1' ? 'Vireon' : FIRM_NAME[f]) + '</span><span class="bar"><i class="' + (b < 0 ? 'neg' : '') + '" style="width:' + Math.round(100 * Math.abs(b) / mx) + '%"></i></span>' +
          '<span class="num">' + fmt(b, d) + unit + '</span><small class="num ' + (flat ? '' : dd < 0 ? 'dn' : 'up') + '">' + (flat ? '–' : sgn(dd, d)) + '</small></div>'; }).join('') + '</div>'; };
    prices = '<h3 class="snh">The market this month</h3><div class="snprices">' +
      col('Price', (f, i) => [L.before[i][0], L.after[i][0]], 3, '') +
      col('Profit, €M', (f, i) => [L.before[i][2], L.after[i][2]], 2, '') +
      col('Market share', f => [100 * (P ? P.firms[f].share : L.firms[f].share), 100 * L.firms[f].share], 1, '%') + '</div>';
  }
  el.innerHTML = steps + warn + '<div class="sntwo"><div class="sncol"><h3 class="snh">Strategic decisions</h3>' + bubbles + '</div><div class="sncol"><h3 class="snh">What happened</h3>' + story + '</div></div>' + alts + prices;
  const ab = $('#snAlt'); if (ab) ab.onclick = () => { R.snAlt = !R.snAlt; renderSnipProgress(R.lastProg); };
}

/* ---------- Command ---------- */
function ensureStart() {   // starting inputs and stocks, so month 1 shows numbers instead of dashes
  if (S.log.length || R.start || R.startLoading) return;
  R.startLoading = true; S.session ||= uuid(); save();
  api('/api/start', {session: S.session, setup, ...(S.models.firm || S.models.judge ? {models: S.models} : {})})
    .then(d => { R.start = d; render(); }).catch(() => {}).finally(() => { R.startLoading = false; });
}
function renderCommand(v) {
  ensureStart();
  const L = last(), F = L?.firms.F1 || R.start?.firms.F1;
  const dials = INPUT_KEYS.map(k => {
    const now = F?.x[k], next = F?.xNext?.[k];
    const pip = F && next != null && Math.abs(next - now) > Math.abs(now) * 1e-3 + 1e-9 ? '<div class="pip" style="--c:var(--i-' + VARS[k].ic + ')">→ ' + fmt(next, VARS[k].d) + ' next month</div>' : '';
    return '<div class="dial ci-' + VARS[k].ic + '" data-tip="v:' + k + '">' + glyph(k, true) + '<div class="lab">' + VARS[k].name + '</div><div class="val">' + (now == null ? '—' : fmt(now, VARS[k].d)) + '<small>' + esc(VARS[k].unit) + '</small></div>' + pip + '</div>';
  }).join('');
  const coming = comingUp(L);
  const lastCard = L ? (() => {
    const sc = L.scenarios[L.selected] || {}, dm = L.dm?.F1, t = dm ? (dm.level === 'no_roll' ? 'none' : dm.roll?.outcome) : null;
    return '<div class="card click" id="openReport"><div class="row" style="justify-content:space-between;align-items:center">' + (dm?.roll ? '<span class="die' + (t === 'failure' ? ' fail' : '') + '">' + dm.roll.d20 + '</span>' : '') + tierTag(t) + '</div>' +
      '<b style="font-family:var(--font-display)">' + esc(sc.title || 'Month ' + S.log.length) + '</b><span class="muted" style="font-size:13px">' + esc(sc.impact || '') + '</span><span class="label">Open round report ›</span></div>';
  })() : '<p class="empty">No months played yet. Write your first orders below.</p>';
  const rivals = ['F2', 'F3'].map(f => {
    const X = L?.firms[f], dm = L?.dm?.[f], t = dm ? (dm.level === 'no_roll' ? 'none' : dm.roll?.outcome) : null;
    return '<div class="card rival" data-tip="card:' + f + '"><header><b><span class="ln ' + f + '"></span>' + FIRM_NAME[f] + '</b>' + tierTag(t) + '</header>' +
      '<div class="mini"><div><small>Share</small><span>' + (X ? fmt(100 * X.share, 1) + '%' : '—') + '</span></div><div><small>Price</small><span>' + (X ? fmt(X.price, 3) : '—') + '</span></div><div><small>Profit</small><span>' + (X ? fmt(X.profit.total, 1) : '—') + '</span></div></div>' +
      '<p>' + esc(X ? (X.move || dm?.paraphrase || 'Holds course') : 'Waiting for the first month.') + '</p></div>';
  }).join('');
  const qn = gmCount();
  const cash = F?.stocks.cash ?? 136, maxB = Math.max(0, Math.min(1000, Math.floor(cash)));
  const r = R.replay ?? S.log.length - 1;
  v.innerHTML =
  '<div class="cc">' +
   '<aside class="side l"><div class="ribbon">Your inputs this month <button data-tip="help:inputs">help</button></div><div class="dials">' + dials + '</div>' +
    '<div class="ribbon">Coming up</div>' + coming +
    '<div class="ribbon">Last month</div>' + lastCard + '</aside>' +
   '<section class="center"><div class="map" id="map"><svg id="mapsvg" role="img" aria-label="Market map"></svg>' +
     '<div class="maptools"><div class="seg" role="group" aria-label="Map view"><button data-mv="territory" aria-pressed="' + (S.mapView === 'territory') + '">Territory</button><button data-mv="strategy" aria-pressed="' + (S.mapView === 'strategy') + '">Strategy space</button></div>' +
     '<span class="chip">' + (S.log.length ? 'Month ' + (r + 1) + (r < S.log.length - 1 ? ' · replay' : ' · latest') : 'Start · identical firms') + '</span><span style="flex:1"></span>' +
     '<button class="chip" id="present" title="Presentation mode (P)">' + (R.present ? 'Exit presentation' : 'Present') + '</button></div>' +
     (S.log.length > 1 ? '<label class="replay">Replay <input type="range" id="replay" min="0" max="' + (S.log.length - 1) + '" value="' + r + '"><span class="num">M' + (r + 1) + '</span></label>' : '') + (R.gmOpen ? gmDrawer() : '') + '</div>' +
    '<form class="orders" id="orders" autocomplete="off">' +
     '<div class="sheet"><label for="move">Your orders · month ' + month() + '</label><textarea id="move" maxlength="1000" placeholder="Write your move in plain words, e.g. “Open two distributors in Germany and train their sales teams.” Leave empty to hold course.">' + esc(S.draft) + '</textarea>' +
      '<small id="wc"></small></div>' +
     '<div class="sheet"><label for="budget">Budget · €M <button type="button" class="optbtn" data-tip="help:budget" onclick="location.hash=\'manual/budget\'">help</button></label><input type="number" id="budget" min="0" max="' + maxB + '" step="1" value="' + Math.min(S.budget || 0, maxB) + '"><input type="range" id="budgetR" min="0" max="' + maxB + '" step="1" value="' + Math.min(S.budget || 0, maxB) + '" aria-label="Budget slider">' +
      '<small>Cash on hand €' + fmt(cash, 0) + 'M. The budget is paid next month whatever the result.</small></div>' +
     '<div class="endcol"><button class="cta" id="end" type="submit"' + (R.busy || R.auto ? ' disabled' : '') + '>End month<small>' + (R.auto ? 'auto-run in progress' : qn ? 'with ' + qn + ' game-master change' + (qn > 1 ? 's' : '') : 'the dungeon master resolves it') + '</small></button>' +
      '<button class="btn" id="skip" type="button"' + (R.busy || R.auto ? ' disabled' : '') + '>Skip · hold course</button>' +
      '<button class="btn gmt' + (R.gmOpen ? ' on' : '') + '" id="gmToggle" type="button" aria-expanded="' + !!R.gmOpen + '">' + (R.gmOpen ? 'Hide game master ▾' : 'Game master ▴') + (qn ? ' <em>' + qn + '</em>' : '') + '</button></div>' +
     (R.notice ? '<p class="notice' + (R.bad ? ' bad' : '') + '" style="grid-column:1/-1" role="status">' + esc(R.notice) + '</p>' : '') + '</form></section>' +
   '<aside class="side r"><div class="ribbon">Rivals</div>' + rivals + '<div class="ribbon">News this month</div>' + news(L) + '</aside>' +
  '</div>';
  v.classList.toggle('present', R.present);
  drawMap();
  $$('[data-mv]', v).forEach(b => b.onclick = () => { S.mapView = b.dataset.mv; save(); render(); });
  $('#present').onclick = () => { R.present = !R.present; render(); };
  const rp = $('#replay'); if (rp) rp.oninput = () => { R.replay = +rp.value === S.log.length - 1 ? null : +rp.value; drawMap(); $('.replay .num').textContent = 'M' + (+rp.value + 1); $('.maptools .chip').textContent = 'Month ' + (+rp.value + 1) + (R.replay == null ? ' · latest' : ' · replay'); };
  const or = $('#openReport'); if (or) or.onclick = () => openReport(S.log.length, 'scenarios');
  const mv = $('#move'), wc = $('#wc'), b = $('#budget'), br = $('#budgetR');
  const count = () => { const n = words(mv.value); wc.textContent = n ? n + ' / 60 words' : 'Empty = hold course, budget 0'; wc.style.color = n > 60 ? 'var(--risk)' : ''; };
  count(); mv.oninput = () => { S.draft = mv.value; save(); count(); };
  b.oninput = () => { br.value = b.value; S.budget = +b.value; save(); }; br.oninput = () => { b.value = br.value; S.budget = +br.value; save(); };
  $('#orders').onsubmit = e => { e.preventDefault(); const t = mv.value.trim();
    if (words(t) > 60) { R.notice = 'Keep the move under 60 words.'; R.bad = true; return render(); }
    const bud = Math.max(0, Math.min(maxB, +b.value || 0));
    runRound(t ? {decision: t, budget: bud} : {decision: HOLD, budget: 0}); };
  $('#skip').onclick = () => runRound({decision: HOLD, budget: 0});
  $('#gmToggle').onclick = () => { R.gmOpen = !R.gmOpen; render(); };
  wireGM(v);
}
function drawMap() {
  const svg = $('#mapsvg'); if (!svg) return; const r = R.replay ?? S.log.length - 1;
  const box = svg.parentElement.getBoundingClientRect(), aspect = box.width > 50 ? box.height / box.width : 600 / 1100;
  if (S.mapView === 'strategy') SGMap.drawStrategy(svg, S.log, r, sigma(), aspect); else SGMap.drawTerritory(svg, S.log, r, aspect);
}
function comingUp(L) {
  if (!L) return '<p class="empty">Funded changes appear here with the month they arrive.</p>';
  const sc = L.scenarios[L.selected] || {}, rows = (sc.rows || []).filter(x => x.firm === 'F1' && x.kind !== 'cost' && x.when && !/^now|this month/i.test(x.when));
  const pipe = L.firms.F1.pipeline || {}, out = [];
  if (pipe.capacity_units > 0) out.push(['capacity_stock', 'Plant +' + fmt(pipe.capacity_units, 1) + ' units', 'in build']);
  if (pipe.knowledge_eur_m > 0) out.push(['knowledge', 'R&D €' + fmt(pipe.knowledge_eur_m, 1) + 'M', 'in the lab']);
  rows.forEach(x => { const m = /\(([^)]*)\)/.exec(x.when); out.push([varForWhat(x.what) || 'cash', x.what + ' ' + x.change, m ? m[1] : x.when.replace(/^from /, '')]); });
  return out.length ? out.slice(0, 6).map(([k, t, w]) => '<div class="pl">' + glyph(k, true) + '<span>' + esc(t) + '</span><span class="when">' + esc(w) + '</span></div>').join('') : '<p class="empty">Nothing in the pipeline.</p>';
}
function eventText(e) { return typeof e === 'string' ? e : e.headline || e.title || e.narration || e.cause || e.event_id || JSON.stringify(e); }
function news(L) {
  if (!L) return '<p class="empty">Outside events and market news appear here.</p>';
  const items = [];
  (L.events || []).forEach(e => items.push(['bad', eventText(e), 'Outside event']));
  (L.shocks || []).forEach(s => items.push(['bad', (s.kind === 'shock_end' ? 'Ended: ' : '') + (s.headline || s.target), 'Game-master shock' + (s.status && s.status !== 'applied' ? ' · ' + s.status : '')]));
  const names = {expenditure: ['Market size', '€M/month', 1], growth_pct_yr: ['Market growth', '%/yr', 1], input_cost_index: ['Input costs', 'index', 3], fx_usd_per_eur: ['USD per EUR', '', 3], interest_rate_pct_yr: ['Interest rate', '%/yr', 1]};
  Object.entries(L.market || {}).forEach(([k, o]) => { if (names[k] && Math.abs(o.next - o.now) > 1e-6 * Math.max(1, Math.abs(o.now))) items.push([o.next < o.now && k !== 'input_cost_index' ? 'bad' : '', names[k][0] + ' ' + fmt(o.now, names[k][2]) + ' → ' + fmt(o.next, names[k][2]) + ' ' + names[k][1], 'Next month']); });
  return items.length ? items.map(([c, t, s]) => '<div class="event ' + c + '"><b>' + esc(t) + '</b><span>' + esc(s) + '</span></div>').join('') : '<p class="empty">A quiet month: no outside events.</p>';
}

/* ---------- running a month ---------- */
const DM_STEPS = [
  ['Firm moves', '3 firms in parallel', 4.5], ['Rater DC', 'scores how hard each move is', 5], ['d20 roll', 'code, instant', 0],
  ['Narrator', '4 possible stories', 16], ['Mapper', 'turns stories into changes', 14], ['Decision model', 'picks the story, prices set', 1]];
function stepOf(p) {
  if (!p || !p.active_stage) return 0;
  const ks = (p.events || []).map(e => e.k);
  if (ks.includes('jev')) return 5; if (ks.includes('mapped')) return 5; if (ks.includes('scenarios')) return 4; if (ks.includes('roll')) return 3; if (ks.includes('rate')) return 2;
  const d = (p.detail || '').toLowerCase();
  if (p.active_stage === 'firm_agents') return 0;
  if (p.active_stage === 'scenario_generation') return d.includes('rating') ? 1 : 3;
  if (p.active_stage === 'effect_evaluation') return 4;
  return 5;
}
const LEVEL_NAME = {routine: 'routine', standard: 'standard', hard: 'hard', very_hard: 'very hard', near_impossible: 'near impossible'};
function renderProgress(p, idle = false) {
  const st = idle ? -1 : p?.complete ? 6 : stepOf(p), el = $('#prog'); if (!el) return;
  const ev = p?.events || [], moves = {}, rate = ev.find(e => e.k === 'rate'), roll = ev.find(e => e.k === 'roll'),
    scen = [...ev].reverse().find(e => e.k === 'scenarios'), mapped = ev.find(e => e.k === 'mapped'), jev = ev.find(e => e.k === 'jev');
  ev.filter(e => e.k === 'move').forEach(e => { moves[e.firm] = e; });
  const srcTag = m => m.src === 'human' ? 'Your orders' : m.src === 'game_master' ? 'Game master' : 'Firm AI';
  const firmCard = f => { const m = moves[f], rt = rate?.ratings?.[f], rl = roll?.rolls?.[f];
    let h = '<div class="lf' + (m ? ' in' : '') + '"><header><b>' + (f !== 'F1' ? '<span class="ln ' + f + '"></span>' : '') + (f === 'F1' ? 'Vireon (you)' : FIRM_NAME[f]) + '</b>' + (m ? '<span class="pill">' + srcTag(m) + '</span>' : '') + '</header>';
    h += m ? '<p class="lmv">“' + esc(m.text || 'Holds course') + '”</p><small class="muted">Budget €' + fmt(+m.budget || 0, 1) + 'M</small>' : (idle ? '<p class="muted">Waiting for the month to start.</p>' : '<p class="wait">Deciding its move<i>.</i><i>.</i><i>.</i></p>');
    if (rt) h += '<div class="lstep">Rated ' + (LEVEL_NAME[rt.level] || rt.level) + ', DC ' + ({routine: 10, standard: 15, hard: 20, very_hard: 25, near_impossible: 30}[rt.level] ?? '') + '</div>';
    if (rl && rl.d20 != null) h += '<div class="lstep roll"><span class="die' + (rl.outcome === 'failure' ? ' fail' : '') + '">' + rl.d20 + '</span><span>' + rl.d20 + (rl.modifier >= 0 ? ' + ' : ' − ') + fmt(Math.abs(rl.modifier), 1) + ' = ' + fmt(rl.total, 1) + ' against DC ' + rl.dc + '</span>' + tierTag(rl.outcome) + '</div>';
    else if (roll && m) h += '<div class="lstep">No roll needed</div>';
    return h + '</div>'; };
  const story = '<div class="lstory"><b>Versions of the month</b>' +
    (scen ? '<ol>' + scen.titles.map(t => { const pr = jev?.probs?.find(x => x.title === t), top = jev && jev.probs[0]?.title === t;
      return '<li class="' + (top ? 'top' : '') + '"><span>' + esc(t || 'Untitled') + '</span>' + (pr ? '<span class="pb"><i style="width:' + Math.round(100 * pr.p) + '%"></i><em>' + Math.round(100 * pr.p) + '%</em></span>' : '') + '</li>'; }).join('') + '</ol>'
      : idle ? '<p class="muted">The narrator writes three to six versions of the month after the dice are rolled.</p>' : '<p class="wait">' + (st >= 3 ? 'The narrator is writing them' : 'Written after the dice are rolled') + '<i>.</i><i>.</i><i>.</i></p>') +
    (mapped ? '<p class="muted">The mapper turned them into ' + mapped.lines + ' concrete changes.</p>' : '') +
    (jev ? '<p class="muted">' + (jev.fallback ? 'The decision model was not reachable, so every version had equal odds.' : 'The decision model gave each version a probability, and one was drawn.') + '</p>' : '') + '</div>';
  const left = p?.eta_seconds ? 'About ' + Math.round(p.eta_seconds) + ' seconds left' : p?.complete ? 'Done' : 'About 40 seconds in all';
  const head = idle ? '<div class="lhead"><div><b>Waiting for your move</b><span>Write what Vireon should do and press Run month. Each step below fills in as it finishes, which takes about 40 seconds.</span></div></div>'
    : p?.complete && window.EMBED ? '<div class="lhead"><div><b>Month ' + (p.round || S.log.length) + ' resolved</b><span>Your figures on the left are updated. Write the next move to play another month.</span></div></div>'
    : '<div class="lhead"><span class="spin" aria-hidden="true"></span><div><b>' + (p?.complete ? 'Month resolved, opening the report' : 'Loading the month: please wait') + '</b><span>' + left + '. Results appear below as each step finishes. ' + esc(p?.detail || '') + (p?.fallbacks ? ' · ' + p.fallbacks + ' model fallback(s)' : '') + '</span></div></div>';
  el.innerHTML = head +
    '<div class="pbar"><i style="width:' + (idle ? 0 : p?.complete ? 100 : p?.percent ?? Math.round(100 * (st + .5) / 6)) + '%"></i></div>' +
    '<div class="prog" style="grid-template-columns:repeat(6,minmax(0,1fr))">' + DM_STEPS.map(([n, sub], i) =>
      '<div class="pstep ' + (i < st ? 'done' : i === st ? 'now' : '') + '"><b>' + (i < st ? '✓ ' : '') + n + '</b><span>' + sub + '</span></div>').join('') + '</div>' +
    '<div class="live"><div class="lfirms">' + FIRMS.map(firmCard).join('') + '</div>' + story + '</div>';
}
async function runRound(o, auto = false) {
  if (R.busy) return;
  R.busy = true; R.notice = ''; R.bad = false; S.session ||= uuid(); save();
  const overrides = {}; Object.entries(S.queued).forEach(([f, q]) => { if (f !== 'F1' || auto) overrides[f] = q; });
  const body = {session: S.session, round: month(), decision: auto ? '' : o.decision, mode: S.mode, setup,
    ...(auto ? {auto: true} : {budget: o.budget}), ...(S.models.firm || S.models.judge ? {models: S.models} : {}), ...(Object.keys(overrides).length ? {overrides} : {})};
  const m0 = month();
  if (window.EMBED) { R.lastProg = null; R.snAlt = false; render(); } else showLive(m0);
  let timer = setInterval(async () => { try { const p = await api('/api/progress?session=' + S.session); if (window.EMBED) { R.lastProg = p; renderSnipProgress(p); } else renderProgress(p); } catch {} }, 700);
  try {
    const rec = await api('/api/round', body);
    S.log.push(rec); Object.keys(overrides).forEach(f => delete S.queued[f]); S.shocks = [];
    if (!auto) { S.draft = ''; S.budget = 0; }
    save(); R.replay = null;
    clearInterval(timer); R.busy = false;
    if (window.EMBED) { try { R.lastProg = await api('/api/progress?session=' + S.session); } catch {} R.lastProg = {...(R.lastProg || {}), complete: true, round: m0}; render(); }
    else if (auto) closeReport(); else openReport(S.log.length, 'moves');
    return rec;
  } catch (e) {
    clearInterval(timer); R.busy = false; closeReport();
    R.notice = 'The month did not run: ' + e.message; R.bad = true; render(); throw e;
  } finally { renderHud(); }
}
function showLive(m) {
  R.report = {live: true, round: m};
  $('#overlay').innerHTML = '<div class="overlay" style="grid-template-columns:1fr"><section class="stage"><header><h1>Resolving month ' + m + '</h1>' +
    '<p class="muted">The three firms decide at the same time, then the dungeon master rates, rolls and writes the possible versions of the month. <a href="#manual/dm" style="color:var(--accent)">How this works</a></p></header><div id="prog"></div></section></div>';
  renderProgress(null);
}

/* ---------- Round report (one month; also used for past months) ---------- */
const REPORT_STEPS = [['moves', 'Moves', 'what each firm ordered'], ['rolls', 'Rolls', 'difficulty and d20'], ['scenarios', 'Scenarios', 'possible stories, decision model pick'], ['effects', 'Effects', 'what changed, and when']];
function openReport(m, step = 'moves') { R.report = {round: m, step}; drawReport(); }
function closeReport() { R.report = null; $('#overlay').innerHTML = ''; render(); }
function drawReport() {
  const {round: m, step} = R.report, L = S.log[m - 1]; if (!L) return closeReport();
  const nav = REPORT_STEPS.map(([k, n, s], i) => '<button data-step="' + k + '"' + (k === step ? ' aria-current="step"' : '') + '><span class="s">' + (i + 1) + '</span><span>' + n + '<small>' + s + '</small></span></button>').join('');
  const body = {moves: repMoves, rolls: repRolls, scenarios: repScenarios, effects: repEffects}[step](L);
  const i = REPORT_STEPS.findIndex(x => x[0] === step);
  $('#overlay').innerHTML = '<div class="overlay" role="dialog" aria-label="Round report"><nav class="steps"><span class="label">Round report</span><h2 style="margin-bottom:8px">Month ' + m + '</h2>' + nav +
    '<div class="row" style="margin-top:12px"><button class="btn" id="prevM"' + (m <= 1 ? ' hidden' : '') + '>‹ Month ' + (m - 1) + '</button><button class="btn" id="nextM"' + (m >= S.log.length ? ' hidden' : '') + '>Month ' + (m + 1) + ' ›</button></div>' +
    '<button class="btn primary close" id="closeR">Close report</button></nav><section class="stage">' + body +
    '<div class="row">' + (i > 0 ? '<button class="btn" data-step="' + REPORT_STEPS[i - 1][0] + '">‹ ' + REPORT_STEPS[i - 1][1] + '</button>' : '') + (i < 3 ? '<button class="btn primary" data-step="' + REPORT_STEPS[i + 1][0] + '">' + REPORT_STEPS[i + 1][1] + ' ›</button>' : '') + '</div></section></div>';
  $$('[data-step]', $('#overlay')).forEach(b => b.onclick = () => { R.report.step = b.dataset.step; drawReport(); });
  $('#closeR').onclick = closeReport;
  $('#prevM').onclick = () => { R.report.round--; drawReport(); }; $('#nextM').onclick = () => { R.report.round++; drawReport(); };
}
const srcName = s => ({human: 'you', llm: 'firm AI', game_master: 'game master', override: 'game master'}[s] || s || 'firm AI');
function repMoves(L) {
  return '<header><span class="label">Step 1</span><h1>What each firm ordered</h1><p class="muted">Free-text moves, as written and as the dungeon master read them.</p></header><div class="cols3">' + FIRMS.map(f => {
    const F = L.firms[f], dm = L.dm?.[f] || {};
    return '<div class="panel' + (f === 'F1' ? ' picked' : '') + '"><div class="row" style="justify-content:space-between"><b style="font-family:var(--font-display)"><span class="ln ' + (f === 'F1' ? 'you' : f) + '"></span> ' + FIRM_NAME[f] + '</b><span class="label">' + esc(srcName(F.moveSource)) + '</span></div>' +
      '<div class="quote"><span class="label">Orders</span><p>' + esc(F.move || 'Hold course') + '</p></div>' +
      (dm.paraphrase ? '<div class="kv"><span>Read as</span><b>' + esc(dm.paraphrase) + '</b></div>' : '') +
      '<div class="kv"><span>Budget</span><b class="num">€' + fmt(dm.budget_eur_m ?? 0, 1) + 'M</b></div>' +
      (dm.aim?.length ? '<div class="kv"><span>Aims at</span><b>' + dm.aim.map(a => esc((VARS[a.input]?.name || a.input) + ' ' + (a.direction === 'down' ? '↓' : '↑'))).join(', ') + '</b></div>' : '') + '</div>';
  }).join('') + '</div>';
}
function repRolls(L) {
  return '<header><span class="label">Steps 2–3</span><h1>Difficulty and the d20</h1><p class="muted">A rater that doesn’t know which firm made the move scores how hard it is (the DC). The simulation then works out the odds from the DC, the firm’s stocks and its budget, and rolls a 20-sided die for each move.</p></header><div class="cols3">' + FIRMS.map(f => {
    const dm = L.dm?.[f] || {}, r = dm.roll;
    if (!r) return '<div class="panel"><b style="font-family:var(--font-display)">' + FIRM_NAME[f] + '</b>' + tierTag('none') + '<p class="muted">No roll this month, because the firm kept its current course.</p></div>';
    const o = dm.odds || {};
    return '<div class="panel"><div class="row" style="justify-content:space-between;align-items:center"><b style="font-family:var(--font-display)">' + FIRM_NAME[f] + '</b>' + tierTag(r.outcome) + '</div>' +
      '<div class="row" style="align-items:center;gap:14px"><span class="die big' + (r.outcome === 'failure' ? ' fail' : '') + '">' + r.d20 + '</span><div class="num rolltip" style="font-size:14px" data-tip="roll:' + f + ':' + S.log.indexOf(L) + '">' + r.d20 + ' + ' + fmt(r.modifier, 1) + ' = <b>' + fmt(r.total, 1) + '</b><br><span class="muted">vs DC ' + r.dc + ' (' + esc(LEVEL_NAME[r.level] || r.level) + ') · margin ' + sgn(r.margin, 1) + '</span></div></div>' +
      '<span class="label">Odds before the roll</span>' + ['success', 'success_with_cost', 'partial', 'failure'].map(k => '<div class="fxrow" style="grid-template-columns:110px 1fr 44px"><span class="muted">' + TIER[k][0] + '</span><div class="bar"><i class="' + (k === r.outcome ? 'on' : '') + '" style="width:' + Math.round(100 * (o[k] || 0)) + '%"></i></div><span class="when">' + Math.round(100 * (o[k] || 0)) + '%</span></div>').join('') +
      (r.source && r.source !== 'd20' ? '<small class="muted">Outcome from ' + esc(r.source) + '</small>' : '') + '</div>';
  }).join('') + '</div>';
}
function rowsHtml(rows) {
  if (!rows?.length) return '<p class="empty">No changes in this story.</p>';
  const when = w => { const m = /\(in (\d+) months?\)/.exec(w || ''); return m ? 'in ' + m[1] + ' month' + (m[1] === '1' ? '' : 's') : (w || 'now'); };
  const groups = {}; rows.forEach(x => (groups[x.kind === 'outside' ? 'Outside the firms' : x.firm || 'Market'] ||= []).push(x));
  return '<div class="chg">' + Object.entries(groups).map(([f, list]) => {
    const tier = list.find(x => x.tier)?.tier, name = FIRM_NAME[f] ? (f === 'F1' ? 'Vireon (you)' : FIRM_NAME[f]) : f;
    return '<div class="chgf"><header>' + (FIRM_NAME[f] && f !== 'F1' ? '<span class="ln ' + f + '"></span>' : '') + '<b>' + esc(name) + '</b>' + (tier ? tierTag(tier) : '') + '</header>' +
      list.map(x => { const k = varForWhat(x.what) || 'wildcard', why = [x.reason, x.funding ? String(x.funding).replace(/^€/, 'It delivered €') : '', x.causedBy ? 'Caused by ' + x.causedBy : ''].filter(Boolean).map(t => /[.!?]$/.test(t) ? t : t + '.').join(' ');
        return '<div class="chgr">' + glyph(k, true) + '<span class="cw">' + esc(vir(String(x.what).replace(/: /g, ', '))) + '</span><span class="cv num ' + colClass(k) + '">' + esc(x.change) + (x.clipped ? ' <small class="risk">capped</small>' : '') + '</span><span class="cwhen">' + esc(when(x.when)) + '</span>' +
          (why ? '<span class="cwhy">' + esc(vir(why)) + '</span>' : '') + '</div>'; }).join('') + '</div>'; }).join('') + '</div>';
}
function repScenarios(L) {
  const by = L.warning ? 'fallback' : 'jev', pick = L.scenarios[L.selected] || {}, idx = S.log.indexOf(L);
  const odds = (sc, i) => '<div class="fxrow oddsrow" style="grid-template-columns:110px 1fr 44px" data-tip="odds:' + idx + ':' + i + '"><span class="muted">Odds</span><div class="bar"><i class="' + (i === L.selected ? 'on' : '') + '" style="width:' + Math.round(100 * sc.probability) + '%"></i></div><span class="when">' + Math.round(100 * sc.probability) + '%</span></div>';
  const body = (sc, i) => '<p>' + esc(sc.impact) + '</p>' + (sc.moves?.length ? '<p class="muted" style="font-size:13px">' + sc.moves.map(esc).join(' ') + '</p>' : '') +
    (sc.preview?.F1 ? '<div class="kv"><span>Your profit this month if this happens</span><b class="num">€' + fmt(sc.preview.F1.profit, 2) + 'M</b></div>' : '') +
    '<details class="fold"' + (i === L.selected ? ' open' : '') + '><summary>' + (sc.rows?.length || 0) + ' changes</summary>' + rowsHtml(sc.rows) + '</details>';
  const others = L.scenarios.map((sc, i) => [sc, i]).filter(([, i]) => i !== L.selected).sort((x, y) => y[0].probability - x[0].probability);
  return '<header><h1>What happened this month</h1><p class="muted">The narrator wrote several possible versions of the month around the dice results, and each was turned into concrete changes. ' + (by === 'jev' ? 'The decision model gave each version a probability and this one was drawn.' : 'The decision model was not running, so every version had equal odds and this one was drawn.') + '</p></header>' +
    '<div class="panel picked chosen"><div class="row" style="justify-content:space-between;align-items:center"><h2>' + esc(pick.title || 'The month') + tailTag(pick) + '</h2><span class="tier success">This happened</span></div>' + odds(pick, L.selected) + body(pick, L.selected) + '</div>' +
    (others.length ? '<h2 class="mh" style="margin-top:22px">What could also have happened</h2><p class="muted">These versions were equally consistent with the dice, but were not drawn. The odds show how likely ' + (by === 'jev' ? 'the decision model' : 'the fallback rule') + ' judged each one; hover them for details.</p>' +
      '<div class="cols2">' + others.map(([sc, i]) => '<div class="panel alt"><h3>' + esc(sc.title) + tailTag(sc) + '</h3>' + odds(sc, i) + body(sc, i) + '</div>').join('') + '</div>' : '');
}
function repEffects(L) {
  const sc = L.scenarios[L.selected] || {}, rows = [...(sc.rows || [])].sort((x, y) => (x.kind === 'outside') - (y.kind === 'outside') || String(x.firm).localeCompare(String(y.firm)));
  const cell = (a, b, d) => { const ch = b - a, small = Math.abs(ch) < Math.pow(10, -d) / 2; return '<td class="n">' + fmt(a, d) + ' <span class="arr">→</span> <b>' + fmt(b, d) + '</b>' + (small ? '' : ' <small class="' + (ch < 0 ? 'dn' : 'up') + '">' + sgn(ch, d) + '</small>') + '</td>'; };
  const tbl = '<div class="tbl"><table><thead><tr><th>Firm</th><th class="n">Price</th><th class="n">Sales, units</th><th class="n">Profit, €M</th></tr></thead><tbody>' +
    FIRMS.map((f, i) => '<tr><th>' + (f === 'F1' ? 'Vireon (you)' : FIRM_NAME[f]) + '</th>' + cell(L.before[i][0], L.after[i][0], 3) + cell(L.before[i][1], L.after[i][1], 2) + cell(L.before[i][2], L.after[i][2], 2) + '</tr>').join('') + '</tbody></table></div>';
  return '<header><h1>' + esc(sc.title || 'Effects') + '</h1><p class="muted">These are the changes from the version of the month that happened, grouped by firm, with when each one takes effect. Changes under a firm come from its own move; changes under “Outside the firms” come from market events.' +
    (L.warning ? ' The decision model could not be reached this month, so every version had equal odds.' : '') + (L.llmFallbacks ? ' ' + L.llmFallbacks + ' model call(s) fell back to defaults.' : '') + '</p></header>' +
    rowsHtml(rows) +
    '<h2 class="mh" style="margin-top:22px">The market before and after these changes</h2><p class="muted">The price game was solved again with the new numbers. Changes that arrive later will show up in the month they land.</p>' + tbl;
}

/* ---------- Analysis (read only) ---------- */
const AN = [['overview', 'Overview'], ['compare', 'Compare firms'], ['ledger', 'Firm ledger'], ['history', 'History'], ['market', 'Market'], ['events', 'Event log'], ['exports', 'Exports and raw data']];
function chart(title, get, d = 2) {
  const W = 560, H = 220, l = 46, r = 12, t = 26, b = 26, n = S.log.length;
  if (!n) return '';
  const ser = FIRMS.map(f => S.log.map(L => get(L.firms[f]))), all = ser.flat().filter(isFinite);
  let lo = Math.min(...all), hi = Math.max(...all); d = Math.max(d, Math.min(5, Math.ceil(-Math.log10(Math.max(hi - lo, 1e-6))) + 1)); if (hi - lo < 1e-9) { lo -= 1; hi += 1; } const pad = (hi - lo) * .1; lo -= pad; hi += pad;
  const X = i => l + (W - l - r) * (n === 1 ? .5 : i / (n - 1)), Y = v => t + (H - t - b) * (1 - (v - lo) / (hi - lo));
  let s = '<svg class="chart" viewBox="0 0 ' + W + ' ' + H + '"><text class="c-lbl" x="' + l + '" y="14" style="font-family:var(--font-display);font-size:13px;fill:var(--fg)">' + esc(title) + '</text>';
  for (let k = 0; k <= 3; k++) { const v = lo + (hi - lo) * k / 3; s += '<line class="c-axis" x1="' + l + '" x2="' + (W - r) + '" y1="' + Y(v) + '" y2="' + Y(v) + '"/><text class="c-lbl" x="' + (l - 6) + '" y="' + (Y(v) + 3) + '" text-anchor="end">' + fmt(v, d) + '</text>'; }
  for (let i = 0; i < n; i += Math.ceil(n / 8)) s += '<text class="c-lbl" x="' + X(i) + '" y="' + (H - 8) + '" text-anchor="middle">M' + (i + 1) + '</text>';
  ser.forEach((a, k) => { const f = FIRMS[k]; s += '<polyline class="' + (f === 'F1' ? 'c-you' : 'c-rival c-' + f) + '" points="' + a.map((v, i) => X(i).toFixed(1) + ',' + Y(v).toFixed(1)).join(' ') + '"/>'; if (n === 1) s += '<circle cx="' + X(0) + '" cy="' + Y(a[0]) + '" r="3" style="fill:var(--' + (f === 'F1' ? 'you' : 'rival') + ')"/>'; });
  return s + '</svg>';
}
const legend = '<div class="legend"><span><span class="ln you"></span>Vireon (you)</span><span><span class="ln F2"></span>Firm 2</span><span><span class="ln F3"></span>Firm 3</span></div>';
function renderAnalysis(v, sub) {
  sub = AN.find(a => a[0] === sub) ? sub : 'overview';
  const nav = '<nav class="nav"><span class="grp">Analysis</span>' + AN.map(([k, l]) => '<a href="#analysis/' + k + '"' + (k === sub ? ' aria-current="page"' : '') + '>' + l + '</a>').join('') + '</nav>';
  const empty = '<p class="empty">Play a month first: Analysis shows the run’s history.</p>';
  let body = '';
  const n = S.log.length;
  if (sub === 'overview') body = '<header><h1>Overview</h1><p class="muted">' + n + ' month(s) played.</p></header>' + (n ? legend + '<div class="cols2">' +
    ['<div class="panel">' + chart('Market share, %', F => 100 * F.share, 2) + '</div>', '<div class="panel">' + chart('Profit, €M/month', F => F.profit.total, 1) + '</div>',
     '<div class="panel">' + chart('Price', F => F.price, 3) + '</div>', '<div class="panel">' + chart('Cash, €M', F => F.stocks.cash, 0) + '</div>'].join('') + '</div>' : empty);
  if (sub === 'compare') body = '<header><h1>Compare firms</h1><p class="muted">Latest month, with the change since month 1.</p></header>' + (n ? (() => {
    const L = last(), Z = S.log[0], row = (k, get) => '<tr><th>' + glyph(k, true) + ' ' + VARS[k].name + ' <span class="faint">' + esc(VARS[k].unit) + '</span></th>' + FIRMS.map(f => { const a = get(L.firms[f]), z = get(Z.firms[f]); return '<td class="n">' + fmt(a, VARS[k].d) + ' <span class="' + (a < z ? 'down' : 'faint') + '">' + (n > 1 ? sgn(a - z, VARS[k].d) : '') + '</span></td>'; }).join('') + '</tr>';
    return '<div class="tbl"><table><thead><tr><th>Variable</th>' + FIRMS.map(f => '<th class="n">' + FIRM_NAME[f] + '</th>').join('') + '</tr></thead><tbody>' +
      '<tr class="grp"><th colspan="4">Results</th></tr>' + row('profit', F => F.profit.total) + row('share', F => 100 * F.share) + row('price', F => F.price) +
      '<tr class="grp"><th colspan="4">Stocks</th></tr>' + STOCK_KEYS.map(k => row(k, F => F.stocks[stockKey(k)])).join('') +
      '<tr class="grp"><th colspan="4">Inputs</th></tr>' + INPUT_KEYS.map(k => row(k, F => F.x[k])).join('') + '</tbody></table></div>';
  })() : empty);
  if (sub === 'ledger') body = '<header><h1>Firm ledger</h1><div class="seg" style="width:max-content">' + FIRMS.map(f => '<button data-led="' + f + '" aria-pressed="' + (R.ledger === f) + '">' + FIRM_NAME[f] + '</button>').join('') + '</div></header>' + (n ? '<div class="tbl"><table><thead><tr><th>Month</th><th>Move</th><th>Result</th><th class="n">Price</th><th class="n">Share %</th><th class="n">Profit</th>' + STOCK_KEYS.map(k => '<th class="n">' + VARS[k].name + '</th>').join('') + INPUT_KEYS.map(k => '<th class="n">' + VARS[k].name + '</th>').join('') + '</tr></thead><tbody>' +
    S.log.map((L, i) => { const F = L.firms[R.ledger], dm = L.dm?.[R.ledger]; return '<tr><td>M' + (i + 1) + '</td><td style="min-width:220px">' + esc(F.move || '') + '</td><td>' + tierTag(dm ? (dm.level === 'no_roll' ? 'none' : dm.roll?.outcome) : null) + '</td><td class="n">' + fmt(F.price, 3) + '</td><td class="n">' + fmt(100 * F.share, 2) + '</td><td class="n">' + fmt(F.profit.total, 2) + '</td>' +
      STOCK_KEYS.map(k => '<td class="n">' + fmt(F.stocks[stockKey(k)], VARS[k].d) + '</td>').join('') + INPUT_KEYS.map(k => '<td class="n">' + fmt(F.x[k], VARS[k].d) + '</td>').join('') + '</tr>'; }).join('') + '</tbody></table></div>' : empty);
  if (sub === 'history') body = '<header><h1>History</h1><p class="muted">Every month’s moves, results and the story that happened. Open a month to see its full round report.</p></header>' + (n ? '<div class="tbl"><table><thead><tr><th>Month</th>' + FIRMS.map(f => '<th>' + FIRM_NAME[f] + '</th>').join('') + '<th>What happened</th><th></th></tr></thead><tbody>' +
    S.log.map((L, i) => '<tr><td>M' + (i + 1) + '</td>' + FIRMS.map(f => { const dm = L.dm?.[f]; return '<td style="min-width:170px">' + esc(L.firms[f].move || '') + '<br>' + tierTag(dm ? (dm.level === 'no_roll' ? 'none' : dm.roll?.outcome) : null) + '</td>'; }).join('') +
      '<td>' + esc(L.scenarios[L.selected]?.title || '') + '</td><td><button class="btn" data-rep="' + (i + 1) + '">Report</button></td></tr>').reverse().join('') + '</tbody></table></div>' : empty);
  if (sub === 'market') body = '<header><h1>Market</h1><p class="muted">Market-wide conditions each month (values in force that month).</p></header>' + (n ? '<div class="tbl"><table><thead><tr><th>Month</th><th class="n">Market size €M</th><th class="n">Growth %/yr</th><th class="n">Input costs</th><th class="n">USD/EUR</th><th class="n">Interest %/yr</th><th class="n">Tariff F1</th></tr></thead><tbody>' +
    S.log.map((L, i) => { const m = L.market || {}; return '<tr><td>M' + (i + 1) + '</td><td class="n">' + fmt(m.expenditure?.now, 1) + '</td><td class="n">' + fmt(m.growth_pct_yr?.now, 1) + '</td><td class="n">' + fmt(m.input_cost_index?.now, 3) + '</td><td class="n">' + fmt(m.fx_usd_per_eur?.now, 3) + '</td><td class="n">' + fmt(m.interest_rate_pct_yr?.now, 1) + '</td><td class="n">' + fmt(100 * (L.firms.F1.tariff || 0), 1) + '%</td></tr>'; }).join('') + '</tbody></table></div>' : empty);
  if (sub === 'events') { const rows = []; S.log.forEach((L, i) => { (L.events || []).forEach(e => rows.push([i + 1, 'Outside event', eventText(e)])); (L.shocks || []).forEach(s => rows.push([i + 1, 'Game-master shock', (s.headline || s.target) + ' · ' + s.target + ' ' + s.op + ' ' + s.value + (s.status && s.status !== 'applied' ? ' (' + s.status + ')' : '')])); Object.entries(L.moveSources || {}).forEach(([f, src]) => { if (src !== 'llm' && src !== 'human') rows.push([i + 1, 'Game-master decision', FIRM_NAME[f] + ': ' + (L.firms[f].move || '')]); }); });
    body = '<header><h1>Event log</h1><p class="muted">Everything that came from outside the firms: drawn outside events, and game-master shocks and decisions once applied.</p></header>' + (rows.length ? '<div class="tbl"><table><thead><tr><th>Month</th><th>Kind</th><th>What</th></tr></thead><tbody>' + rows.reverse().map(r => '<tr><td>M' + r[0] + '</td><td>' + r[1] + '</td><td>' + esc(r[2]) + '</td></tr>').join('') + '</tbody></table></div>' : '<p class="empty">No outside events or interventions yet.</p>'); }
  if (sub === 'exports') body = '<header><h1>Exports and raw data</h1><p>Round logs, the folder export and every LLM call are on the round log page, which reads the same run on the server.</p></header>' +
    '<div class="panel"><a class="btn primary" href="/#brief" target="_blank" rel="noopener" style="width:max-content;text-decoration:none">Open the round log ›</a><p class="muted">Your run in this browser: session <code>' + esc(S.session || 'not started') + '</code>, ' + n + ' month(s).</p>' +
    (n ? '<details class="fold"><summary>Latest month, raw JSON</summary><pre>' + esc(JSON.stringify(last(), null, 1)) + '</pre></details>' : '') + '</div>';
  v.innerHTML = '<div class="ws">' + nav + '<section class="page">' + body + '</section></div>';
  $$('[data-rep]', v).forEach(b => b.onclick = () => openReport(+b.dataset.rep, 'moves'));
  $$('[data-led]', v).forEach(b => b.onclick = () => { R.ledger = b.dataset.led; render(); });
}

/* ---------- Game master: change what happens next ---------- */
const SHOCK_TARGETS = [['tariff_pct', 'Tariff (% on unit cost)', 'firm-or-all'], ['input_cost_index', 'Input-cost index (all firms)', 'market'], ['expenditure', 'Market size, €M/month', 'market'], ['growth_pct_yr', 'Market growth, %/yr', 'market'], ['fx_usd_per_eur', 'USD per EUR', 'market'], ['interest_rate_pct_yr', 'Interest rate, %/yr', 'market'],
  ['marginal_cost', 'Unit cost of a firm (permanent)', 'firm'], ['appeal', 'Product appeal of a firm (permanent)', 'firm'], ['capacity', 'Capacity of a firm (permanent)', 'firm'], ['market_access', 'Market access of a firm (permanent)', 'firm'], ['fixed_cost', 'Fixed cost of a firm (permanent)', 'firm'], ['wildcard', 'One-off money for a firm (€M, capped)', 'firm']];
const RANDOM_SHOCKS = [
  {target: 'tariff_pct', op: 'add', value: 10, firm_id: '*', duration_rounds: 6, headline: 'US raises its tariff on EU equipment by 10 points for six months'},
  {target: 'tariff_pct', op: 'add', value: 25, firm_id: 'F1', headline: 'Anti-dumping duty of 25 points hits Vireon'},
  {target: 'input_cost_index', op: 'mul', value: 1.1, duration_rounds: 3, headline: 'Steel and electronics prices jump 10% for a quarter'},
  {target: 'expenditure', op: 'mul', value: 0.85, duration_rounds: 4, headline: 'Municipal water budgets freeze: demand drops 15%'},
  {target: 'growth_pct_yr', op: 'add', value: 4, headline: 'New EU water directive speeds up market growth'},
  {target: 'interest_rate_pct_yr', op: 'add', value: 2, headline: 'Central bank raises rates by 2 points'},
  {target: 'capacity', op: 'mul', value: 0.7, firm_id: 'F2', headline: 'Fire at Firm 2’s main plant cuts capacity by 30%'},
  {target: 'appeal', op: 'mul', value: 1.08, firm_id: 'F3', headline: 'Firm 3 wins a design award and buyers take notice'},
  {target: 'marginal_cost', op: 'mul', value: 1.06, firm_id: 'F1', headline: 'Key supplier to Vireon raises component prices 6%'},
  {target: 'wildcard', op: 'add', value: -5, firm_id: 'F2', headline: 'Firm 2 pays a warranty settlement to a utility customer'}];
const AUTO_KEY = 'supergut-auto-v1';   // per tab, so an auto-run carries on when the host page reloads the snippet
const keepAuto = () => { try { R.auto && !R.auto.stop ? sessionStorage.setItem(AUTO_KEY, JSON.stringify({n: R.auto.n, done: R.auto.done, session: S.session})) : sessionStorage.removeItem(AUTO_KEY); } catch {} };
async function startAuto(n, done = 0) {
  if (R.auto) return;
  R.auto = {n, done, stop: false}; keepAuto(); render();
  try {
    while (R.auto.done < R.auto.n && !R.auto.stop) {
      if (R.busy) { await new Promise(r => setTimeout(r, 500)); continue; }   // a month is still running: wait for it, do not count it
      const rec = await runRound({}, true);
      if (rec) { R.auto.done++; keepAuto(); render(); }
    }
    R.notice = 'Auto-run finished ' + R.auto.done + ' of ' + n + ' month(s).'; R.bad = false;
  } catch (e) { R.notice = 'Auto-run stopped after ' + R.auto.done + ' month(s): ' + e.message; R.bad = true; }
  R.auto = null; keepAuto(); render();
}
/* Game master drawer: pulled up from the Command page. Nothing is injected unless you add it here. */
function gmCount() { return Object.keys(S.queued).length + S.shocks.length; }
function gmDrawer() {
  const L = last(), models = R.modelList?.models || [], m = month(), tab = ['moves', 'shocks', 'auto', 'engine'].includes(R.gmTab) ? R.gmTab : 'moves';
  R.gmEdit ||= {}; R.gmDraft ||= {};
  const opt = (list, cur) => '<option value="">Server default</option>' + list.map(x => '<option value="' + esc(x.id) + '"' + (x.id === cur ? ' selected' : '') + '>' + esc(x.label) + '</option>').join('');
  const firmBox = (f, aiText, writeText) => {
    const q = S.queued[f], ed = R.gmEdit[f], d = R.gmDraft[f] || {};
    const head = '<header><b>' + (f !== 'F1' ? '<span class="ln ' + f + '"></span>' : '') + (f === 'F1' ? 'Vireon during auto-run' : FIRM_NAME[f]) + '</b>' + (q ? '<span class="pill on">Your move</span>' : '<span class="pill">AI decides</span>') + '</header>';
    if (q) return '<div class="gmf set">' + head + '<p class="qm">“' + esc(q.move) + '”</p><div class="row"><span class="muted">€' + fmt(q.budget ?? 0, 0) + 'M · month ' + m + (f === 'F1' ? ' · first auto-run month only' : '') + '</span><span style="flex:1"></span><button class="btn" data-edq="' + f + '" type="button">Edit</button><button class="btn" data-unq="' + f + '" type="button">Remove</button></div></div>';
    if (!ed) return '<div class="gmf">' + head + '<p class="muted">' + aiText + '</p><button class="btn" data-ed="' + f + '" type="button">' + writeText + '</button></div>';
    return '<div class="gmf open">' + head + '<div class="sheet"><textarea data-qm="' + f + '" maxlength="1000" placeholder="Write the move in plain words, 1 to 60 words.">' + esc(d.move || '') + '</textarea>' +
      '<div class="row" style="align-items:end"><label class="field"><span>Budget €M</span><input type="number" data-qb="' + f + '" min="0" max="1000" value="' + (d.budget ?? 0) + '" style="width:7em"></label><span style="flex:1"></span>' +
      '<button class="btn" data-cx="' + f + '" type="button">Cancel</button><button class="btn primary" data-q="' + f + '" type="button">Use for month ' + m + '</button></div></div></div>';
  };
  const shocks = S.shocks.map(q => '<div class="ivl"><span class="tier failure">Shock</span><b>' + esc(q.headline || q.target) + '</b><button class="btn" data-cancel="' + esc(q.id) + '" type="button">Cancel</button><span class="sub">' + esc(q.target + ' ' + q.op + ' ' + q.value + (q.firm ? ' · ' + q.firm : '') + (q.duration ? ' · ' + q.duration + ' months' : '')) + '</span></div>').join('');
  const shockForm = '<div class="sheet"><div class="row"><label class="field" style="flex:2;min-width:220px"><span>What changes</span><select id="shTarget">' + SHOCK_TARGETS.map(([a, b]) => '<option value="' + a + '">' + esc(b) + '</option>').join('') + '</select></label>' +
    '<label class="field" id="shFirmWrap"><span>Firm</span><select id="shFirm"><option value="*">All firms</option>' + FIRMS.map(f => '<option value="' + f + '">' + FIRM_NAME[f] + '</option>').join('') + '</select></label>' +
    '<label class="field"><span>How</span><select id="shOp"><option value="add">Add</option><option value="mul">Multiply by</option><option value="set">Set to</option></select></label>' +
    '<label class="field"><span>Value</span><input id="shValue" type="number" step="any" value="10" style="width:7em"></label>' +
    '<label class="field" id="shDurWrap"><span>Months (blank = permanent)</span><input id="shDur" type="number" min="1" step="1" style="width:7em"></label></div>' +
    '<label class="field"><span>Headline (shown to the firm AIs)</span><input id="shHead" maxlength="200" placeholder="e.g. US raises tariffs by 10 points"></label>' +
    '<div class="row"><button class="btn" id="shRandom" type="button">Fill in a random shock</button><span style="flex:1"></span><button class="btn" id="shClose" type="button">Cancel</button><button class="btn primary" id="shQueue" type="button">Add shock for month ' + m + '</button></div>' +
    '<small id="shStatus">Firm-input shocks are permanent; market shocks can last a set number of months. One-off money needs a headline and is capped at twelve months of revenue.</small></div>';
  const rivalsN = ['F2', 'F3'].filter(f => S.queued[f]).length;
  const tabs = [['moves', 'Rival moves', rivalsN], ['shocks', 'Shocks', S.shocks.length], ['auto', 'Auto-run', R.auto ? '▶' : (S.queued.F1 ? 1 : 0)], ['engine', 'Engine & status', 0]];
  let body = '';
  if (tab === 'moves') body = '<p class="muted gmi">By default each rival’s AI decides its own move. Write a move here only if you want to take over a firm for month ' + m + '. Your own orders stay in the form below.</p><div class="gmgrid">' +
    ['F2', 'F3'].map(f => firmBox(f, 'Its AI will write this firm’s move for month ' + m + '.', 'Write its move instead')).join('') + '</div>';
  else if (tab === 'shocks') body = '<p class="muted gmi">Shocks change the market or a firm at the start of month ' + m + '. None are added unless you add one here. Outside events from the event pool still happen on their own.</p>' +
    (shocks || '<p class="empty">No shocks for month ' + m + '.</p>') + (R.shockOpen ? shockForm : '<div class="row"><button class="btn" id="shOpen" type="button">Add a shock</button></div>');
  else if (tab === 'auto') body = '<div class="gmgrid"><div class="gmf"><header><b>Auto-run</b><span class="pill' + (R.auto ? ' on' : '') + '">' + (R.auto ? 'Running ' + R.auto.done + ' of ' + R.auto.n : 'Off') + '</span></header>' +
    '<p class="muted">Plays several months in a row with every firm, including Vireon, run by its AI. Rival moves and shocks you added are used in the first month. Auto-run is separate from End month: End month plays one month with your orders.</p>' +
    '<div class="row" style="align-items:end"><label class="field"><span>Months</span><input type="number" id="autoN" min="1" max="60" value="' + S.autoN + '" style="width:6em"></label><span style="flex:1"></span>' +
    (R.auto ? '<button class="btn warn" id="stopAuto" type="button">' + ic('pause') + ' Stop after this month</button>' : '<button class="btn primary" id="startAuto" type="button"' + (R.busy ? ' disabled' : '') + '>' + ic('play') + ' Start auto-run</button>') + '</div>' +
    '<small class="muted">The run always pauses between months. Stopping in the middle of a month needs the control server (docs/control-protocol.md).</small></div>' +
    firmBox('F1', 'During auto-run the AI plays Vireon. You can give it a fixed move for the first auto-run month.', 'Give Vireon a fixed move') + '</div>';
  else body = '<div class="gmgrid"><div class="gmf"><header><b>Engine</b></header>' +
    '<label class="field"><span>Effects mode</span><select id="mode"><option value="sample"' + (S.mode === 'sample' ? ' selected' : '') + '>Sample one story (default)</option><option value="ev"' + (S.mode === 'ev' ? ' selected' : '') + '>Expected value of all stories</option></select></label>' +
    '<label class="field"><span>Firm AI model</span><select id="mFirm">' + opt(models, S.models.firm) + '</select></label>' +
    '<label class="field"><span>Dungeon master model</span><select id="mJudge">' + opt(models, S.models.judge) + '</select></label></div>' +
    '<div class="gmf"><header><b>Status</b></header>' +
    '<div class="kv"><span>Run</span><b>' + (R.auto ? 'Auto-running' : R.busy ? 'Resolving month ' + m : S.log.length ? 'Paused before month ' + m : 'Ready for month 1') + '</b></div>' +
    '<div class="kv"><span>Dungeon master</span><b>' + (L ? (L.dmOff ? 'off' : 'on') : '—') + '</b></div>' +
    '<div class="kv"><span>Story picker</span><b>' + (L ? (L.warning ? 'fallback' : 'Decision model') : '—') + '</b></div>' +
    (L?.warning ? '<p class="muted" style="font-size:12px">' + esc(L.warning) + '</p>' : '') +
    '<div class="kv"><span>Models last month</span><b>' + esc(L ? (L.models?.firm || '') : '—') + '</b></div>' +
    '<div class="kv"><span>New run or rules</span><a href="#setup" style="color:var(--accent)">Setup ›</a></div></div></div>';
  const qn = gmCount();
  return '<div class="gmd" id="gmd" role="dialog" aria-label="Game master controls"><header class="gmh"><div><span class="label">Game master · month ' + m + '</span><b>' + (qn ? qn + ' change' + (qn > 1 ? 's' : '') + ' added for month ' + m : 'Nothing added: the AIs and the event pool decide month ' + m) + '</b></div>' +
    '<button class="btn" id="gmClose" type="button">Close ▾</button></header>' +
    '<div class="tabs">' + tabs.map(([k, l, n]) => '<button type="button" data-gt="' + k + '" aria-pressed="' + (tab === k) + '">' + l + (n ? ' <em>' + n + '</em>' : '') + '</button>').join('') + '</div><div class="gmb">' + body + '</div></div>';
}
function wireGM(v) {
  if (!R.gmOpen) return;
  $('#gmClose').onclick = () => { R.gmOpen = false; render(); };
  $$('[data-gt]', v).forEach(b => b.onclick = () => { R.gmTab = b.dataset.gt; render(); });
  $$('[data-ed]', v).forEach(b => b.onclick = () => { R.gmEdit[b.dataset.ed] = true; render(); $('[data-qm="' + b.dataset.ed + '"]')?.focus(); });
  $$('[data-edq]', v).forEach(b => b.onclick = () => { const f = b.dataset.edq; R.gmDraft[f] = {...S.queued[f]}; delete S.queued[f]; R.gmEdit[f] = true; save(); render(); });
  $$('[data-cx]', v).forEach(b => b.onclick = () => { delete R.gmEdit[b.dataset.cx]; delete R.gmDraft[b.dataset.cx]; render(); });
  $$('[data-qm]', v).forEach(t => t.oninput = () => { (R.gmDraft[t.dataset.qm] ||= {}).move = t.value; });
  $$('[data-qb]', v).forEach(t => t.oninput = () => { (R.gmDraft[t.dataset.qb] ||= {}).budget = +t.value || 0; });
  $$('[data-unq]', v).forEach(b => b.onclick = () => { delete S.queued[b.dataset.unq]; save(); render(); });
  $$('[data-q]', v).forEach(b => b.onclick = () => { const f = b.dataset.q, t = $('[data-qm="' + f + '"]').value.trim();
    if (!t || words(t) > 60) { R.notice = 'A firm move needs 1 to 60 words.'; R.bad = true; return render(); }
    S.queued[f] = {move: t, budget: Math.max(0, Math.min(1000, +$('[data-qb="' + f + '"]').value || 0))}; delete R.gmEdit[f]; delete R.gmDraft[f]; R.notice = ''; R.bad = false; save(); render(); });
  $$('[data-cancel]', v).forEach(b => b.onclick = async () => { try { S.shocks = (await api('/api/shock', {session: S.session, cancel: b.dataset.cancel})).queued; save(); render(); } catch (e) { R.notice = e.message; R.bad = true; render(); } });
  const so2 = $('#shOpen'); if (so2) so2.onclick = () => { R.shockOpen = true; render(); };
  const sc = $('#shClose'); if (sc) sc.onclick = () => { R.shockOpen = false; render(); };
  if ($('#shTarget')) wireShock(v);
  const an = $('#autoN'); if (an) an.onchange = e => { S.autoN = Math.max(1, Math.min(60, +e.target.value || 1)); save(); };
  const sa = $('#startAuto'); if (sa) sa.onclick = () => startAuto(S.autoN);
  const so = $('#stopAuto'); if (so) so.onclick = () => { R.auto.stop = true; keepAuto(); so.disabled = true; so.textContent = 'Stopping after this month…'; };
  const md = $('#mode'); if (md) md.onchange = e => { S.mode = e.target.value; save(); };
  const mf = $('#mFirm'); if (mf) mf.onchange = e => { S.models.firm = e.target.value || undefined; save(); };
  const mj = $('#mJudge'); if (mj) mj.onchange = e => { S.models.judge = e.target.value || undefined; save(); };
}
function wireShock(v) {
  const t = $('#shTarget'), kind = () => SHOCK_TARGETS.find(x => x[0] === t.value)[2];
  const sync = () => { const k = kind(); $('#shFirmWrap').hidden = k === 'market'; $('#shFirm option[value="*"]').disabled = k === 'firm';
    if (k === 'firm' && $('#shFirm').value === '*') $('#shFirm').value = 'F1'; $('#shDurWrap').hidden = k === 'firm'; if (t.value === 'wildcard') $('#shOp').value = 'add'; };
  t.onchange = sync; sync();
  $('#shRandom').onclick = () => { const r = RANDOM_SHOCKS[Math.floor(Math.random() * RANDOM_SHOCKS.length)]; t.value = r.target; sync();
    if (r.firm_id) $('#shFirm').value = r.firm_id; $('#shOp').value = r.op; $('#shValue').value = r.value; $('#shDur').value = r.duration_rounds || ''; $('#shHead').value = r.headline;
    $('#shStatus').textContent = 'A random shock is filled in. Edit it or press Queue shock.'; };
  $('#shQueue').onclick = async () => {
    const shock = {target: t.value, op: $('#shOp').value, value: Number($('#shValue').value), headline: $('#shHead').value.trim()};
    if (kind() !== 'market') shock.firm_id = $('#shFirm').value;
    const dur = $('#shDur').value; if (dur && kind() !== 'firm') shock.duration_rounds = Number(dur);
    try { S.session ||= uuid(); const d = await api('/api/shock', {session: S.session, shock, setup, ...(S.models.firm || S.models.judge ? {models: S.models} : {})}); S.shocks = d.queued; R.shockOpen = false; save(); render(); }
    catch (e) { $('#shStatus').textContent = e.message; }
  };
}

/* ---------- Setup: settings for a new run ---------- */
const setupChanges = () => Object.keys(setup.run).length + Object.keys(setup.params).length + setup.events_off.length + (setup.calibrate ? 1 : 0);
async function renderSetup(v) {
  if (!R.setupDefaults) { v.innerHTML = '<div class="ws"><nav class="nav"></nav><section class="page"><p class="muted">Loading parameters…</p></section></div>';
    try { R.setupDefaults = await api('/api/setup'); } catch (e) { v.querySelector('.page').innerHTML = '<p class="notice bad">Could not load the parameters: ' + esc(e.message) + '. Run python3 market_server.py and open http://127.0.0.1:8766/.</p>'; return; } }
  const d = R.setupDefaults, cal = d.calibration;
  const val = (n, def) => Object.hasOwn(setup.params, n) ? setup.params[n] : def;
  const prm = p => { const ch = Object.hasOwn(setup.params, p.name); return '<div class="prm"><span><code>' + esc(p.name) + '</code> <span class="src" title="' + esc(d.labels[p.label] || '') + '">' + esc(p.label) + '</span></span><div class="field"><input class="' + (ch ? 'changed' : '') + '" data-param="' + esc(p.name) + '" value="' + esc(JSON.stringify(val(p.name, p.value))) + '" aria-label="' + esc(p.name) + '"></div><span class="s">' + esc(p.source) + '</span></div>'; };
  const runF = p => { const has = Object.hasOwn(setup.run, p.path), x = has ? setup.run[p.path] : p.value, ch = has ? ' class="changed"' : '';
    const input = p.kind === 'bool' ? '<select data-run="' + p.path + '"' + ch + '><option value="true"' + (x ? ' selected' : '') + '>On</option><option value="false"' + (!x ? ' selected' : '') + '>Off</option></select>'
      : '<input data-run="' + p.path + '"' + ch + ' type="number" step="any"' + (p.min != null ? ' min="' + p.min + '"' : '') + (p.max != null ? ' max="' + p.max + '"' : '') + ' value="' + (x == null ? '' : x) + '"' + (p.kind === 'float_or_null' ? ' placeholder="calibrated"' : '') + '>';
    return '<label class="field"><span>' + esc(p.label) + '</span>' + input + (p.help ? '<small class="muted">' + esc(p.help) + '</small>' : '') + '</label>'; };
  const theta = Object.entries(cal.theta || {}).map(([k, x]) => '<tr><th>' + esc(k) + '</th><td class="n">' + fmt(x, 4) + '</td><td class="n">' + (cal.se?.[k] != null ? '± ' + fmt(cal.se[k], 4) : '') + '</td></tr>').join('');
  const overlay = Object.entries(cal.overlay || {}).flatMap(([g, o]) => Object.entries(o).map(([k, x]) => g + '.' + k + ' = ' + fmt(x, 4))).join(', ');
  const n = setupChanges();
  const nav = '<nav class="nav"><span class="grp">Setup</span>' + [['cal', 'Calibration'], ['run', 'Run parameters'], ['events', 'Outside-event pool'], ['rules', 'Dungeon master rulebook'], ['config', 'Full config']].map(([k, l]) => '<a href="#setup" data-jump="s-' + k + '">' + l + '</a>').join('') + '</nav>';
  v.innerHTML = '<div class="ws">' + nav + '<section class="page" id="setupPage"><header><span class="label">New run</span><h1>Setup</h1><p class="muted">These settings apply when a new run starts. The current run keeps the settings it started with.</p></header>' +
    '<div class="panel" id="s-cal"><h2>Calibration</h2><label class="row" style="align-items:center"><input type="checkbox" id="calToggle"' + (setup.calibrate ? ' checked' : '') + '> Calibrate the starting state to the Vireon data</label>' +
     '<p class="muted">Dataset: ' + esc(cal.dataset) + '. Fit ' + esc((cal.fit_window || []).join(' to ')) + ', checked on ' + esc((cal.test_window || []).join(' to ')) + '. The fit runs with the strategy layer off, so only the price layer is matched. When on, a new run starts with ' + esc(overlay) + '. Edited run parameters below still win.</p>' +
     '<div class="tbl"><table><thead><tr><th>Fitted parameter</th><th class="n">Value</th><th class="n">Std. error</th></tr></thead><tbody>' + theta + '</tbody></table></div>' +
     (cal.data_available ? '<button class="btn" id="calRerun" style="width:max-content">Re-run calibration (about 20 s)</button>' : '<p class="muted">The Vireon CSVs are not on this computer, so the cached fit is used.</p>') + '</div>' +
    '<div class="panel" id="s-run"><h2>Run parameters</h2><div class="cols3">' + d.run.map(runF).join('') + '</div></div>' +
    '<div class="panel" id="s-events"><h2>Outside-event pool</h2><p class="muted">Each month the simulation checks every event against its probability. When one happens, the narrator describes it in that month’s stories. Labels: S sourced, S-dir sourced direction, U unverified lead, D design value.</p>' +
     d.events.map(e => { const off = setup.events_off.includes(e.event_id); return '<article class="evc' + (off ? ' off' : '') + '"><header><b>' + esc(e.event_id.replaceAll('_', ' ')) + '</b><span class="muted">' + esc(e.cause) + '</span><span style="flex:1"></span><label class="row" style="align-items:center;gap:6px"><input type="checkbox" data-event="' + e.event_id + '"' + (off ? '' : ' checked') + '> On</label></header><small class="faint">Affects ' + esc(e.affects) + '</small>' + e.params.map(prm).join('') + '</article>'; }).join('') + '</div>' +
    '<div class="panel" id="s-rules"><h2>Dungeon master rulebook</h2><details class="fold"><summary>' + d.rulebook.length + ' parameters</summary>' + d.rulebook.map(prm).join('') + '</details></div>' +
    '<div class="panel" id="s-config"><h2>Full default config</h2><details class="fold"><summary>Read only</summary><pre>' + esc(JSON.stringify(d.config, null, 1)) + '</pre></details></div>' +
    '<div class="subar"><span id="setupStatus">' + (n ? '<b>' + n + '</b> setting(s) changed (highlighted).' : 'All settings are at their defaults.') + '</span><span style="flex:1"></span>' +
     '<button class="btn" id="resetSetup">Reset to defaults</button>' +
     (R.confirmNew ? '<span class="risk">This clears ' + S.log.length + ' month(s) of the current run.</span><button class="btn" id="cancelNew">Keep playing</button><button class="btn primary" id="confirmNew">Yes, start the new run</button>'
       : '<button class="btn primary" id="newRun">Start a new run</button>') + '</div></section></div>';
  $$('[data-jump]', v).forEach(a => a.onclick = e => { e.preventDefault(); $('#' + a.dataset.jump).scrollIntoView({behavior: 'smooth'}); });
  const mark = () => { saveSetup(); const k = setupChanges(); $('#setupStatus').innerHTML = k ? '<b>' + k + '</b> setting(s) changed (highlighted).' : 'All settings are at their defaults.'; };
  $('#calToggle').onchange = e => { setup.calibrate = e.target.checked; mark(); };
  $$('[data-run]', v).forEach(el => el.onchange = () => { const p = d.run.find(x => x.path === el.dataset.run);
    const x = p.kind === 'bool' ? el.value === 'true' : el.value === '' ? (p.kind === 'float_or_null' ? null : p.value) : Number(el.value);
    if (JSON.stringify(x) === JSON.stringify(p.value)) delete setup.run[p.path]; else setup.run[p.path] = x; el.classList.toggle('changed', Object.hasOwn(setup.run, p.path)); mark(); });
  const all = [...d.events.flatMap(e => e.params), ...d.rulebook];
  $$('[data-param]', v).forEach(el => el.onchange = () => { const p = all.find(x => x.name === el.dataset.param);
    try { const x = JSON.parse(el.value); if (JSON.stringify(x) === JSON.stringify(p.value)) delete setup.params[p.name]; else setup.params[p.name] = x; el.classList.toggle('changed', Object.hasOwn(setup.params, p.name)); mark(); }
    catch { $('#setupStatus').textContent = 'Not valid: ' + p.name + ' needs a number or a list like [0, 10, 25].'; } });
  $$('[data-event]', v).forEach(el => el.onchange = () => { const id = el.dataset.event; setup.events_off = setup.events_off.filter(x => x !== id); if (!el.checked) setup.events_off.push(id); el.closest('.evc').classList.toggle('off', !el.checked); mark(); });
  $('#resetSetup').onclick = () => { setup = {run: {}, params: {}, events_off: [], calibrate: false}; saveSetup(); render(); };
  const rr = $('#calRerun'); if (rr) rr.onclick = async () => { rr.disabled = true; rr.textContent = 'Calibrating…'; try { R.setupDefaults.calibration = await api('/api/calibrate', {}); render(); } catch (e) { $('#setupStatus').textContent = e.message; rr.disabled = false; } };
  const start = () => { S.log = []; S.session = ''; R.start = null; S.shocks = []; S.queued = {}; S.draft = ''; S.budget = 0; R.confirmNew = false; R.replay = null; R.notice = setupChanges() ? 'New run: your setup applies from month 1.' : 'New run with default settings.'; save(); location.hash = 'command'; render(); };
  const nr = $('#newRun'); if (nr) nr.onclick = () => { if (S.log.length) { R.confirmNew = true; render(); } else start(); };
  const cn = $('#confirmNew'); if (cn) cn.onclick = start;
  const kc = $('#cancelNew'); if (kc) kc.onclick = () => { R.confirmNew = false; render(); };
}

/* ---------- Manual: see manual.js ---------- */
/* ---------- tooltips ---------- */
function tipHtml(key) {
  const [kind, a] = key.split(':'), L = last();
  if (kind === 'v') { const V = VARS[a]; const F = L?.firms.F1; const now = !F ? null : V.kind === 'stock' ? F.stocks[stockKey(a)] : V.kind === 'input' ? F.x[a] : a === 'profit' ? F.profit.total : a === 'share' ? 100 * F.share : F.price;
    return '<header>' + glyph(a) + '<div><b>' + V.name + '</b><small>' + (V.kind === 'stock' ? 'Stock' : V.kind === 'input' ? 'Input' : 'Result') + ' · ' + esc(V.unit) + '</small></div></header>' + esc(V.what) +
      '<dl><dt>Now</dt><dd class="now ' + colClass(a) + '">' + (now == null ? '—' : fmt(now, V.d)) + '</dd><dt>How it changes each month</dt><dd>' + esc(V.fed) + '</dd><dt>Moves that affect it</dt><dd>' + esc(V.moves) + '</dd></dl>'; }
  if (key === 'help:budget') return '<header><div><b>Your budget</b><small>€ million, paid next month</small></div></header>A bigger budget buys a bigger change. Spending more than the change costs also improves the odds, up to four times its price. Spending close to all your cash lowers the odds. Even a failure delivers about a tenth of the budget’s worth. Click for the full explanation in the Manual.';
  if (kind === 'help') return '<header><div><b>Your inputs</b><small>Read only</small></div></header>' + colourKey() + 'These values can’t be edited directly. They change when your moves succeed, when investments arrive, or when the market changes. A line below a value shows what it will be next month. The Manual explains each one.';
  if (kind === 'spoke') { const k = key.split(':')[2], V = VARS[k], r = R.replay ?? S.log.length - 1;
    const now = S.log[r] ? S.log[r].firms[a].x[k] : R.start?.firms[a]?.x[k], base = S.log[0] ? S.log[0].firms[a].x[k] : now;
    const ch = base && now != null && k !== 'wildcard' ? (now / base - 1) * 100 : null;
    return '<header>' + glyph(k) + '<div><b>' + V.name + '</b><small>' + (a === 'F1' ? 'Vireon (you)' : FIRM_NAME[a]) + ' · ' + esc(V.unit) + '</small></div></header>' + esc(V.what) +
      '<dl><dt>Now</dt><dd class="now ' + colClass(k) + '">' + (now == null ? '—' : fmt(now, V.d)) + '</dd><dt>Month 1</dt><dd>' + (base == null ? '—' : fmt(base, V.d)) + (ch != null && Math.abs(ch) >= .05 ? ' (' + sgn(ch, 1) + '% since)' : '') + '</dd></dl>' +
      '<p class="muted" style="margin:8px 0 0">The dashed ring is month 1. A point further out means the firm is stronger on this input' + (V.better === 'down' ? '. For this one a lower value is better, so a lower value points outward.' : '.') + '</p>'; }
  if (kind === 'odds') { const [, i, j] = key.split(':'), L2 = S.log[+i], sc = L2?.scenarios[+j]; if (!sc) return '';
    return '<header><div><b>' + Math.round(100 * sc.probability) + '% odds</b><small>' + esc(sc.title) + '</small></div></header>' +
      (L2.warning ? 'The decision model could not be reached this month, so every version got equal odds. One was then drawn at random.' : 'The decision model came up with these odds. It read the market and all the versions the narrator wrote, and judged how plausible each one is. The simulation then drew one version using these odds.') +
      (+j === L2.selected ? '<p class="muted" style="margin:8px 0 0">This is the version that was drawn.</p>' : '<p class="muted" style="margin:8px 0 0">This version was not drawn.</p>'); }
  if (kind === 'roll') { const idx = +key.split(':')[2], dm = S.log[idx]?.dm?.[a] || {}, r = dm.roll; if (!r) return '';
    const md = dm.modifiers, pt = x => (x >= 0 ? '+' : '−') + fmt(Math.abs(x), 1);
    const parts = md ? [['Competent firm (base)', 4 + 5 * ((md.proficiency || 0) - 0.4)], ['Knowledge or customers compared with rivals', 5 * (md.stocks || 0)], ['Growing faster than 20% a year', -5 * (md.growth_penalty || 0)], ['Spending beyond headroom', -5 * (md.financing_penalty || 0)]].filter(([, x], i) => i === 0 || Math.abs(x) >= .05) : null;
    const miss = -r.margin, oc = r.outcome, res = oc === 'success' ? 'It met the DC, so the move is a success.' : oc === 'success_with_cost' ? 'It missed by ' + fmt(miss, 1) + ', which still counts as a success but with a cost overrun.' : oc === 'partial' ? 'It missed by ' + fmt(miss, 1) + ', which gives a partial result: half the planned change.' : 'It missed by ' + fmt(miss, 1) + ', which is a failure: about a tenth of the budget’s worth is delivered.';
    return '<header><div><b>How this roll worked</b><small>' + (a === 'F1' ? 'Vireon (you)' : FIRM_NAME[a]) + ' · month ' + (idx + 1) + '</small></div></header>' +
      'The die showed ' + r.d20 + '. The firm’s modifier of ' + pt(r.modifier) + ' was added, for a total of ' + fmt(r.total, 1) + '. The rater judged the move ' + (LEVEL_NAME[r.level] || r.level) + ', which means it needs ' + r.dc + ' or more. ' + res +
      (parts ? '<dl>' + parts.map(([l, x]) => '<dt>' + l + '</dt><dd>' + pt(x) + '</dd>').join('') + '<dt>Modifier</dt><dd class="now">' + pt(r.modifier) + '</dd></dl>' : '') +
      '<p class="muted" style="margin:8px 0 0">The margin is the total minus the DC. Missing by 1–2 is a success with a cost, 3–4 a partial result, 5 or more a failure.</p>'; }
  if (kind === 'card' || kind === 'move' || kind === 'land') { const d = L ? SGMap.firmAt(S.log, R.replay ?? S.log.length - 1, a) : null;
    return '<header><div><b>' + (a === 'F1' ? 'Vireon (you)' : FIRM_NAME[a]) + '</b><small>' + (kind === 'land' ? 'Area roughly follows market share' : 'The shape shows the six inputs compared with month 1; the bars show the four stocks') + '</small></div></header>' +
      (kind === 'card' ? '<div style="display:grid;grid-template-columns:1fr 1fr;gap:3px 10px;margin:6px 0">' + INPUT_KEYS.map(k => '<span style="display:flex;gap:6px;align-items:center"><i style="width:9px;height:9px;border-radius:50%;' + (VARS[k].alt ? 'border:2px solid var(--i-' + VARS[k].ic + ')' : 'background:var(--i-' + VARS[k].ic + ')') + '"></i>' + VARS[k].name + '</span>').join('') + '</div>' : '') + (d && !d.start ? '<dl><dt>Share</dt><dd class="now">' + fmt(100 * d.share, 2) + '%</dd><dt>Price</dt><dd>' + fmt(d.price, 3) + '</dd><dt>Plant use</dt><dd>' + fmt(100 * d.util, 0) + '%</dd><dt>Move</dt><dd>' + esc(d.move || 'Holds course') + '</dd><dt>Result</dt><dd>' + (d.tier ? TIER[d.tier][0] : '—') + '</dd></dl>' : 'All firms start identical.'); }
  return '';
}
document.addEventListener('mouseover', e => { const el = e.target.closest?.('[data-tip]'), tip = $('#tip'); if (!el) { tip.hidden = true; return; } const h = tipHtml(el.dataset.tip); if (!h) return; tip.innerHTML = h; tip.hidden = false; });
document.addEventListener('mousemove', e => { const tip = $('#tip'); if (tip.hidden) return; const w = 320, x = e.clientX + 16 + w > innerWidth ? e.clientX - w - 12 : e.clientX + 16; tip.style.left = x + 'px'; tip.style.top = Math.min(e.clientY + 14, innerHeight - tip.offsetHeight - 8) + 'px'; });
document.addEventListener('keydown', e => {
  if (e.target.matches('input,textarea,select')) return;
  if (e.key === 'Escape' && R.report && !R.report.live) closeReport();
  if ((e.key === 'p' || e.key === 'P') && (location.hash || '#command').startsWith('#command')) { R.present = !R.present; render(); }
});

/* ---------- router ---------- */
// embed mode: send each firm's cash stock to the host page, which sets the city's tower heights
let lastCashKey = '';
function postCash() {
  if (window.parent === window) return;
  const prof = L => L ? FIRMS.map(f => L.firms[f]?.stocks?.cash ?? 0) : null;
  const msg = {type: 'supergut-sim-cash', month: S.log.length, now: prof(last()), prev: prof(S.log[S.log.length - 2]), base: prof(S.log[0])};
  const key = S.session + ':' + JSON.stringify(msg.now);
  if (key === lastCashKey) return;
  lastCashKey = key; window.parent.postMessage(msg, '*');
}
function render() {
  renderHud();
  const [page, sub] = (location.hash.slice(1) || 'command').split('/'), v = $('#view');
  v.classList.remove('present');
  if (window.EMBED) { renderSnippet(v); postCash(); return; }
  if (page === 'analysis') renderAnalysis(v, sub);
  else if (page === 'gm') { R.gmOpen = true; R.gmTab = sub || R.gmTab; location.replace('#command'); return; }
  else if (page === 'setup') renderSetup(v);
  else if (page === 'manual') renderManual(v, sub);
  else renderCommand(v);
  if (R.report && !R.report.live) drawReport();
}
let rz; addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(drawMap, 120); });
addEventListener('hashchange', () => { if (R.report && !R.report.live) { R.report = null; $('#overlay').innerHTML = ''; } render(); });
render();
// embed mode: tell the host page how tall the snippet is, so it can size the iframe without an inner scrollbar
if (window.EMBED && window.parent !== window && 'ResizeObserver' in window) {
  let lastH = 0;
  new ResizeObserver(() => { const h = Math.ceil(document.documentElement.scrollHeight); if (h !== lastH) { lastH = h; window.parent.postMessage({type: 'supergut-sim-height', height: h}, '*'); } }).observe(document.getElementById('app'));
}
try { const a = JSON.parse(sessionStorage.getItem(AUTO_KEY) || 'null'); if (a && a.session === S.session && a.done < a.n) startAuto(a.n, a.done); } catch {}
api('/api/models').then(m => { R.modelList = m; if (R.gmOpen) render(); }).catch(() => {});
api('/api/setup').then(d => { R.setupDefaults ||= d; }).catch(() => {});
