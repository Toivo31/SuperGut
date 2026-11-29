/* SuperGut UI · app logic.
   Pages and what each one owns (one job per page, no duplicate actions):
   - Command:     play your firm this month. Only actions: End month, Skip.
   - Round report: explains one month (overlay). Analysis → History reopens it for past months.
   - Analysis:    read-only history, comparison and exports.
   - Game master: changes what happens next: auto-run, stop, inject rival decisions, inject shocks, engine and models.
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
const glyph = (k, sm) => { const V = VARS[k]; return '<span class="g ' + (sm ? 'sm ' : '') + (V.kind === 'stock' ? 'stock' : 'input') + (V.ic ? ' ci-' + V.ic : ' c-' + V.hue) + '">' + ic(V.icon) + '</span>'; };
const tierTag = t => t ? '<span class="tier ' + t + '">' + TIER[t][0] + '</span>' : '';
const uuid = () => (crypto.randomUUID ? crypto.randomUUID() : 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, c => { const r = Math.random() * 16 | 0; return (c === 'x' ? r : (r & 3 | 8)).toString(16); }));
const words = t => t.trim() ? t.trim().split(/\s+/).length : 0;
const HOLD = 'Hold course this month: no new spending.';

/* ---------- state ---------- */
function loadJSON(k, d) { try { return Object.assign(d, JSON.parse(localStorage.getItem(k) || '{}')); } catch { return d; } }
const S = loadJSON(KEY, {session: '', log: [], mode: 'sample', models: {}, queued: {}, shocks: [], draft: '', budget: 0, mapView: 'territory', autoN: 6});
let setup = loadJSON(SETUP_KEY, {run: {}, params: {}, events_off: [], calibrate: false});
const R = {busy: false, auto: null, replay: null, present: false, notice: '', setupDefaults: null, modelList: null, report: null, confirmNew: false, gmTab: 'decision', ledger: 'F1'};
function save() { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) { R.notice = 'Could not save the run in this browser: ' + e.message; } }
function saveSetup() { try { localStorage.setItem(SETUP_KEY, JSON.stringify(setup)); } catch {} }
const last = () => S.log[S.log.length - 1];
const month = () => S.log.length + 1;
const sigma = () => R.setupDefaults?.calibration?.theta?.sigma || R.setupDefaults?.calibration?.theta?.['demand.sigma'] || 3.71;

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
    return '<div class="res" data-tip="v:' + k + '">' + glyph(k, true) + '<div><div class="v">' + (v == null ? '—' : fmt(v, VARS[k].d)) + '</div><div class="d' + (d < 0 ? ' bad' : '') + '">' + (d == null ? VARS[k].name : sgn(d, VARS[k].d) + ' ' + VARS[k].name.toLowerCase()) + '</div></div></div>';
  }).join('');
  const prof = F?.profit?.total, kpi = (k, label, v, alert) => '<div class="kpi' + (alert ? ' alert' : '') + '" data-tip="v:' + k + '"><small>' + label + '</small><span>' + v + '</span></div>';
  const status = R.auto ? 'auto-run ' + R.auto.done + '/' + R.auto.n : R.busy ? 'running…' : 'your orders';
  $('#hud').innerHTML =
    '<div class="round"><b class="num">' + month() + '</b><small>Month<br>' + esc(status) + '</small></div>' + res + '<div class="sp"></div>' +
    (R.auto ? '<a class="kpi" href="#gm" style="text-decoration:none;color:inherit"><small>Auto-run</small><span>' + R.auto.done + ' of ' + R.auto.n + ' ›</span></a>' : '') +
    kpi('profit', 'Profit', prof != null ? fmt(prof, 2) : '—', prof < 0) + kpi('share', 'Share', F?.share != null ? fmt(100 * F.share, 1) + '%' : '—') + kpi('price', 'Price', F?.price != null ? fmt(F.price, 3) : '—') +
    '<nav class="modes" aria-label="Pages">' + [['command', 'Command'], ['analysis', 'Analysis'], ['gm', 'Game master'], ['setup', 'Setup'], ['manual', 'Manual']]
      .map(([k, l]) => '<button data-go="' + k + '"' + (page === k ? ' aria-current="page"' : '') + '>' + l + '</button>').join('') + '</nav>' +
    '<div class="modes"><select id="theme" aria-label="Theme" class="btn" style="padding:4px 6px">' + THEMES.map(([k, l]) => '<option value="' + k + '"' + (document.documentElement.dataset.theme === k ? ' selected' : '') + '>' + l + '</option>').join('') + '</select></div>';
  $$('[data-go]', $('#hud')).forEach(b => b.onclick = () => location.hash = b.dataset.go);
  $('#theme').onchange = e => { document.documentElement.dataset.theme = e.target.value; try { localStorage.setItem(THEME_KEY, e.target.value); } catch {} render(); };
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
    return '<div class="dial" data-tip="v:' + k + '">' + glyph(k, true) + '<div class="lab">' + VARS[k].name + '</div><div class="val">' + (now == null ? '—' : fmt(now, VARS[k].d)) + '<small>' + esc(VARS[k].unit) + '</small></div>' + pip + '</div>';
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
  const qn = Object.keys(S.queued).filter(f => f !== 'F1').length + S.shocks.length;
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
     (S.log.length > 1 ? '<label class="replay">Replay <input type="range" id="replay" min="0" max="' + (S.log.length - 1) + '" value="' + r + '"><span class="num">M' + (r + 1) + '</span></label>' : '') + '</div>' +
    '<form class="orders" id="orders" autocomplete="off">' +
     '<div class="sheet"><label for="move">Your orders · month ' + month() + '</label><textarea id="move" maxlength="1000" placeholder="Write your move in plain words, e.g. “Open two distributors in Germany and train their sales teams.” Leave empty to hold course.">' + esc(S.draft) + '</textarea>' +
      '<small id="wc"></small></div>' +
     '<div class="sheet"><label for="budget">Budget · €M <button type="button" class="optbtn" data-tip="help:budget" onclick="location.hash=\'manual/budget\'">help</button></label><input type="number" id="budget" min="0" max="' + maxB + '" step="1" value="' + Math.min(S.budget || 0, maxB) + '"><input type="range" id="budgetR" min="0" max="' + maxB + '" step="1" value="' + Math.min(S.budget || 0, maxB) + '" aria-label="Budget slider">' +
      '<small>Cash on hand €' + fmt(cash, 0) + 'M. The budget is paid next month whatever the result.</small></div>' +
     '<div class="endcol"><button class="cta" id="end" type="submit"' + (R.busy || R.auto ? ' disabled' : '') + '>End month<small>' + (R.auto ? 'auto-run in progress' : qn ? qn + ' game-master item(s) queued' : 'the dungeon master resolves it') + '</small></button>' +
      '<button class="btn" id="skip" type="button"' + (R.busy || R.auto ? ' disabled' : '') + '>Skip · hold course</button></div>' +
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
  ['Narrator', '3–6 possible stories', 16], ['Mapper', 'turns stories into changes', 14], ['JEV pick & market', 'story chosen, prices set', 1]];
function stepOf(p) {
  if (!p || !p.active_stage) return 0;
  const d = (p.detail || '').toLowerCase();
  if (p.active_stage === 'firm_agents') return 0;
  if (p.active_stage === 'scenario_generation') return d.includes('rating') ? 1 : 3;
  if (p.active_stage === 'effect_evaluation') return 4;
  return 5;
}
function renderProgress(p) {
  const st = stepOf(p), el = $('#prog'); if (!el) return;
  el.innerHTML = '<div class="prog" style="grid-template-columns:repeat(6,minmax(0,1fr))">' + DM_STEPS.map(([n, s, t], i) =>
    '<div class="pstep ' + (i < st || p?.complete ? 'done' : i === st ? 'now' : '') + '"><span class="label">' + (i + 1) + ' · ' + (t ? '~' + t + ' s' : '0 s') + '</span><b>' + n + '</b><span>' + s + '</span></div>').join('') + '</div>' +
    '<div class="pbar"><i style="width:' + (p?.percent ?? Math.round(100 * (st + .5) / 6)) + '%"></i></div>' +
    '<p class="muted">' + esc(p?.detail || 'Starting the round…') + (p?.eta_seconds ? ' · about ' + Math.round(p.eta_seconds) + ' s left' : '') + (p?.fallbacks ? ' · ' + p.fallbacks + ' model fallback(s)' : '') + '</p>';
}
async function runRound(o, auto = false) {
  if (R.busy) return;
  R.busy = true; R.notice = ''; R.bad = false; S.session ||= uuid(); save();
  const overrides = {}; Object.entries(S.queued).forEach(([f, q]) => { if (f !== 'F1' || auto) overrides[f] = q; });
  const body = {session: S.session, round: month(), decision: auto ? '' : o.decision, mode: S.mode, setup,
    ...(auto ? {auto: true} : {budget: o.budget}), ...(S.models.firm || S.models.judge ? {models: S.models} : {}), ...(Object.keys(overrides).length ? {overrides} : {})};
  showLive(month());
  let timer = setInterval(async () => { try { renderProgress(await api('/api/progress?session=' + S.session)); } catch {} }, 700);
  try {
    const rec = await api('/api/round', body);
    S.log.push(rec); Object.keys(overrides).forEach(f => delete S.queued[f]); S.shocks = [];
    if (!auto) { S.draft = ''; S.budget = 0; }
    save(); R.replay = null;
    clearInterval(timer); R.busy = false;
    if (auto) closeReport(); else openReport(S.log.length, 'moves');
    return rec;
  } catch (e) {
    clearInterval(timer); R.busy = false; closeReport();
    R.notice = 'The month did not run: ' + e.message; R.bad = true; render(); throw e;
  } finally { renderHud(); }
}
function showLive(m) {
  R.report = {live: true, round: m};
  $('#overlay').innerHTML = '<div class="overlay" style="grid-template-columns:1fr"><section class="stage"><header><span class="label">Month ' + m + ' · the dungeon master is resolving it</span><h1>One month, step by step</h1>' +
    '<p class="muted">The three firms decide at the same time. The remaining steps run one after another, and the whole month takes about 40 seconds. <a href="#manual/dm" style="color:var(--accent)">How this works</a></p></header><div id="prog"></div></section></div>';
  renderProgress(null);
}

/* ---------- Round report (one month; also used for past months) ---------- */
const REPORT_STEPS = [['moves', 'Moves', 'what each firm ordered'], ['rolls', 'Rolls', 'difficulty and d20'], ['scenarios', 'Scenarios', 'possible stories, JEV pick'], ['effects', 'Effects', 'what changed, and when']];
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
      '<div class="row" style="align-items:center;gap:14px"><span class="die big' + (r.outcome === 'failure' ? ' fail' : '') + '">' + r.d20 + '</span><div class="num" style="font-size:14px">' + r.d20 + ' + ' + fmt(r.modifier, 1) + ' = <b>' + fmt(r.total, 1) + '</b><br><span class="muted">vs DC ' + r.dc + ' (' + esc(r.level) + ') · margin ' + sgn(r.margin, 1) + '</span></div></div>' +
      '<span class="label">Odds before the roll</span>' + ['success', 'success_with_cost', 'partial', 'failure'].map(k => '<div class="fxrow" style="grid-template-columns:110px 1fr 44px"><span class="muted">' + TIER[k][0] + '</span><div class="bar"><i class="' + (k === r.outcome ? 'on' : '') + '" style="width:' + Math.round(100 * (o[k] || 0)) + '%"></i></div><span class="when">' + Math.round(100 * (o[k] || 0)) + '%</span></div>').join('') +
      (r.source && r.source !== 'd20' ? '<small class="muted">Outcome from ' + esc(r.source) + '</small>' : '') + '</div>';
  }).join('') + '</div>';
}
function rowsHtml(rows) {
  if (!rows?.length) return '<p class="empty">No changes in this story.</p>';
  return rows.map(x => '<div class="fxrow">' + glyph(varForWhat(x.what) || 'wildcard', true) + '<span><b>' + esc(x.firm) + '</b> · ' + esc(x.what) + ' <span class="num">' + esc(x.change) + '</span>' + (x.clipped ? ' <span class="risk">(capped)</span>' : '') + '</span><span class="when">' + esc(x.when || '') + '</span>' +
    '<span class="why">' + esc([x.tier ? TIER[x.tier]?.[0] : '', x.reason, x.funding, x.causedBy ? 'caused by ' + x.causedBy : ''].filter(Boolean).join(' · ')) + '</span></div>').join('');
}
function repScenarios(L) {
  return '<header><span class="label">Steps 4–6</span><h1>Possible stories, and the one that happened</h1><p class="muted">The narrator wrote these possible versions of the month based on the dice results. Each one was turned into concrete changes, and ' + (L.warning ? 'a fallback rule (JEV was not running)' : 'JEV') + ' picked the one that happened.</p></header>' +
    '<div class="cols2">' + L.scenarios.map((sc, i) => '<div class="panel' + (i === L.selected ? ' picked' : '') + '"><div class="row" style="justify-content:space-between;align-items:center"><h3>' + esc(sc.title) + '</h3>' + (i === L.selected ? '<span class="tier success">Happened</span>' : '') + '</div>' +
      '<div class="fxrow" style="grid-template-columns:70px 1fr 44px"><span class="label">Odds</span><div class="bar"><i class="' + (i === L.selected ? 'on' : '') + '" style="width:' + Math.round(100 * sc.probability) + '%"></i></div><span class="when">' + Math.round(100 * sc.probability) + '%</span></div>' +
      '<p>' + esc(sc.impact) + '</p>' + (sc.moves?.length ? '<ul class="muted" style="margin:0;padding-left:18px;font-size:13px">' + sc.moves.map(m => '<li>' + esc(m) + '</li>').join('') + '</ul>' : '') +
      (sc.preview?.F1 ? '<div class="kv"><span>Your profit this month if this happens</span><b class="num">€' + fmt(sc.preview.F1.profit, 2) + 'M</b></div>' : '') +
      '<details class="fold"' + (i === L.selected ? ' open' : '') + '><summary>' + (sc.rows?.length || 0) + ' changes</summary>' + rowsHtml(sc.rows) + '</details></div>').join('') + '</div>';
}
function repEffects(L) {
  const sc = L.scenarios[L.selected] || {}, rows = sc.rows || [];
  const groups = [['Your firm', rows.filter(x => x.firm === 'F1' && x.kind !== 'outside')], ['Rivals', rows.filter(x => x.firm !== 'F1' && x.kind !== 'outside')], ['Outside the firms', rows.filter(x => x.kind === 'outside')]];
  const tbl = '<div class="tbl"><table><thead><tr><th>Firm</th><th class="n">Price before</th><th class="n">after</th><th class="n">Sales before</th><th class="n">after</th><th class="n">Profit before</th><th class="n">after</th></tr></thead><tbody>' +
    FIRMS.map((f, i) => '<tr><th>' + FIRM_NAME[f] + '</th>' + [0, 1, 2].map(j => '<td class="n">' + fmt(L.before[i][j], j ? 2 : 3) + '</td><td class="n">' + fmt(L.after[i][j], j ? 2 : 3) + '</td>').join('') + '</tr>').join('') + '</tbody></table></div>';
  return '<header><span class="label">Result</span><h1>' + esc(sc.title || 'Effects') + '</h1><p class="muted">These are the changes from the version of the month that happened, and when each one takes effect. Changes listed under a firm come from its own move. Changes under “Outside the firms” come from market events.</p></header>' +
    (L.warning ? '<p class="notice" title="' + esc(L.warning) + '">JEV, the model that picks which story happens, could not be reached this month, so a fallback rule picked it. Details are on the Game master page.</p>' : '') + (L.llmFallbacks ? '<p class="notice">' + L.llmFallbacks + ' model call(s) fell back to defaults this month.</p>' : '') +
    '<div class="cols3">' + groups.map(([n, g]) => '<div class="panel"><span class="label">' + n + '</span>' + rowsHtml(g) + '</div>').join('') + '</div>' +
    '<h2>Price game: before and after the changes</h2>' + tbl;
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
  if (sub === 'exports') body = '<header><h1>Exports and raw data</h1><p>Round logs, the folder export and every LLM call stay in the classic page, which reads the same run on the server.</p></header>' +
    '<div class="panel"><a class="btn primary" href="/legacy" target="_blank" rel="noopener" style="width:max-content;text-decoration:none">Open the classic page ›</a><p class="muted">Your run in this browser: session <code>' + esc(S.session || 'not started') + '</code>, ' + n + ' month(s).</p>' +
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
async function startAuto(n) {
  R.auto = {n, done: 0, stop: false}; render();
  try { while (R.auto.done < R.auto.n && !R.auto.stop) { await runRound({}, true); R.auto.done++; render(); } R.notice = 'Auto-run finished ' + R.auto.done + ' of ' + n + ' month(s).'; R.bad = false; }
  catch (e) { R.notice = 'Auto-run stopped after ' + R.auto.done + ' month(s): ' + e.message; R.bad = true; }
  R.auto = null; render();
}
function renderGM(v) {
  const L = last(), models = R.modelList?.models || [];
  const opt = (list, cur) => '<option value="">Server default</option>' + list.map(m => '<option value="' + esc(m.id) + '"' + (m.id === cur ? ' selected' : '') + '>' + esc(m.label) + '</option>').join('');
  const queued = [...Object.entries(S.queued).map(([f, q]) => '<div class="ivl"><span class="tier none">Decision</span><b>' + FIRM_NAME[f] + ': ' + esc(q.move) + '</b><button class="btn" data-unq="' + f + '">Remove</button><span class="sub">€' + fmt(q.budget ?? 0, 0) + 'M · ' + (f === 'F1' ? 'used only by auto-run' : 'replaces the firm AI next month') + '</span></div>'),
    ...S.shocks.map(q => '<div class="ivl"><span class="tier failure">Shock</span><b>' + esc(q.headline || q.target) + '</b><button class="btn" data-cancel="' + esc(q.id) + '">Cancel</button><span class="sub">' + esc(q.target + ' ' + q.op + ' ' + q.value + (q.firm ? ' · ' + q.firm : '') + (q.duration ? ' · ' + q.duration + ' months' : '')) + '</span></div>')].join('');
  const decision = '<div class="cols2">' + ['F2', 'F3', 'F1'].map(f => '<div class="sheet"><label>' + FIRM_NAME[f] + (f === 'F1' ? ' · auto-run only' : '') + '</label><textarea data-qm="' + f + '" maxlength="1000" placeholder="' + (f === 'F1' ? 'Your own orders go on Command. This one is used when auto-run plays Vireon.' : 'Write this firm’s next move. Leave empty to let its AI decide.') + '"></textarea>' +
    '<div class="field"><span>Budget €M</span><input type="number" data-qb="' + f + '" min="0" max="1000" value="0"></div><button class="btn" data-q="' + f + '" type="button">Queue for month ' + month() + '</button></div>').join('') + '</div>';
  const shock = '<div class="sheet"><div class="row"><label class="field" style="flex:2;min-width:220px"><span>What changes</span><select id="shTarget">' + SHOCK_TARGETS.map(([a, b]) => '<option value="' + a + '">' + esc(b) + '</option>').join('') + '</select></label>' +
    '<label class="field" id="shFirmWrap"><span>Firm</span><select id="shFirm"><option value="*">All firms</option>' + FIRMS.map(f => '<option value="' + f + '">' + FIRM_NAME[f] + '</option>').join('') + '</select></label>' +
    '<label class="field"><span>How</span><select id="shOp"><option value="add">Add</option><option value="mul">Multiply by</option><option value="set">Set to</option></select></label>' +
    '<label class="field"><span>Value</span><input id="shValue" type="number" step="any" value="10" style="width:7em"></label>' +
    '<label class="field" id="shDurWrap"><span>Months (blank = permanent)</span><input id="shDur" type="number" min="1" step="1" style="width:7em"></label></div>' +
    '<label class="field"><span>Headline (shown to the firm AIs)</span><input id="shHead" maxlength="200" placeholder="e.g. US raises tariffs by 10 points"></label>' +
    '<div class="row"><button class="btn" id="shRandom" type="button">Random shock</button><button class="btn primary" id="shQueue" type="button">Queue shock for month ' + month() + '</button></div>' +
    '<small id="shStatus">Firm-input shocks are permanent; market shocks can last a set number of months. One-off money needs a headline and is capped at a quarter of monthly revenue.</small></div>';
  v.innerHTML = '<div class="gm"><aside class="side l"><div class="ribbon">Run</div>' +
    '<div class="state"><span class="dot' + (R.auto || R.busy ? ' live' : '') + '"></span><div><b>' + (R.auto ? 'Auto-running · ' + R.auto.done + ' of ' + R.auto.n : R.busy ? 'Resolving month ' + month() : S.log.length ? 'Paused before month ' + month() : 'Ready for month 1') + '</b><span>Every firm, including Vireon, is played by its AI during auto-run.</span></div></div>' +
    '<label class="field"><span>Months to auto-run</span><input type="number" id="autoN" min="1" max="60" value="' + S.autoN + '"></label>' +
    (R.auto ? '<button class="btn warn" id="stopAuto">' + ic('pause') + ' Stop after this month</button>' : '<button class="btn primary" id="startAuto"' + (R.busy ? ' disabled' : '') + '>' + ic('play') + ' Start auto-run</button>') +
    '<p class="muted" style="font-size:12px">The run always pauses between months: nothing happens until you press End month or start auto-run. Stopping mid-month (after the moves, or before the market update) needs the control server (docs/control-protocol.md) and is not available on this page.</p>' +
    (R.notice ? '<p class="notice' + (R.bad ? ' bad' : '') + '">' + esc(R.notice) + '</p>' : '') + '</aside>' +
    '<section class="mid"><header><span class="label">Game master</span><h1>Change what happens next</h1><p class="muted">Everything queued here applies to month ' + month() + ' only, then shows up in Analysis → Event log.</p></header>' +
    '<div class="tabs"><button data-gt="decision" aria-pressed="' + (R.gmTab === 'decision') + '">Inject a decision</button><button data-gt="shock" aria-pressed="' + (R.gmTab === 'shock') + '">Inject a shock</button></div>' + (R.gmTab === 'decision' ? decision : shock) + '</section>' +
    '<aside class="side r"><div class="ribbon">Queued for month ' + month() + '</div>' + (queued || '<p class="empty">Nothing queued.</p>') +
    '<div class="ribbon">Engine</div>' +
    '<label class="field"><span>Effects mode</span><select id="mode"><option value="sample"' + (S.mode === 'sample' ? ' selected' : '') + '>Sample one story (default)</option><option value="ev"' + (S.mode === 'ev' ? ' selected' : '') + '>Expected value of all stories</option></select></label>' +
    '<label class="field"><span>Firm AI model</span><select id="mFirm">' + opt(models, S.models.firm) + '</select></label>' +
    '<label class="field"><span>Dungeon master model</span><select id="mJudge">' + opt(models, S.models.judge) + '</select></label>' +
    '<div class="ribbon">Status</div>' +
    '<div class="kv"><span>Dungeon master</span><b>' + (L ? (L.dmOff ? 'off' : 'on') : '—') + '</b></div>' +
    '<div class="kv"><span>Story picker</span><b>' + (L ? (L.warning ? 'fallback' : 'JEV') : '—') + '</b></div>' +
    (L?.warning ? '<p class="muted" style="font-size:12px">' + esc(L.warning) + '</p>' : '') +
    '<div class="kv"><span>Models last month</span><b>' + esc(L ? (L.models?.firm || '') : '—') + '</b></div>' +
    '<div class="kv"><span>New run</span><a href="#setup" style="color:var(--accent)">Setup ›</a></div></aside></div>';
  $$('[data-gt]', v).forEach(b => b.onclick = () => { R.gmTab = b.dataset.gt; render(); });
  $('#autoN').onchange = e => { S.autoN = Math.max(1, Math.min(60, +e.target.value || 1)); save(); };
  const sa = $('#startAuto'); if (sa) sa.onclick = () => startAuto(S.autoN);
  const so = $('#stopAuto'); if (so) so.onclick = () => { R.auto.stop = true; so.disabled = true; so.textContent = 'Stopping after this month…'; };
  $('#mode').onchange = e => { S.mode = e.target.value; save(); };
  $('#mFirm').onchange = e => { S.models.firm = e.target.value || undefined; save(); };
  $('#mJudge').onchange = e => { S.models.judge = e.target.value || undefined; save(); };
  $$('[data-unq]', v).forEach(b => b.onclick = () => { delete S.queued[b.dataset.unq]; save(); render(); });
  $$('[data-q]', v).forEach(b => b.onclick = () => { const f = b.dataset.q, t = $('[data-qm="' + f + '"]').value.trim();
    if (!t || words(t) > 60) { R.notice = 'A queued decision needs 1 to 60 words.'; R.bad = true; return render(); }
    S.queued[f] = {move: t, budget: Math.max(0, Math.min(1000, +$('[data-qb="' + f + '"]').value || 0))}; R.notice = ''; R.bad = false; save(); render(); });
  $$('[data-cancel]', v).forEach(b => b.onclick = async () => { try { S.shocks = (await api('/api/shock', {session: S.session, cancel: b.dataset.cancel})).queued; save(); render(); } catch (e) { R.notice = e.message; R.bad = true; render(); } });
  if (R.gmTab === 'shock') wireShock(v);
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
    try { S.session ||= uuid(); const d = await api('/api/shock', {session: S.session, shock, setup, ...(S.models.firm || S.models.judge ? {models: S.models} : {})}); S.shocks = d.queued; save(); render(); }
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

/* ---------- Manual: how the sim works ---------- */
const MAN = [['dm', 'One month, step by step'], ['budget', 'How your budget works'], ['vars', 'The ten variables'], ['prices', 'How prices are set'], ['who', 'Who decides what'], ['map', 'Reading the map'], ['glossary', 'Glossary']];
function dmDiagram() {
  const box = (t, s, time, cls = '') => '<div class="flowbox ' + cls + '"><b>' + t + '</b><span>' + s + '</span><i class="num">' + time + '</i></div>';
  return '<div class="flow" role="img" aria-label="Round flow: firm moves in parallel, then rater, d20 roll, narrator, mapper, JEV pick and market update in sequence">' +
    '<div class="flowpar"><span class="label">In parallel · 4.5 s</span>' + ['Firm 1 move', 'Firm 2 move', 'Firm 3 move'].map(x => '<div class="flowbox sm"><b>' + x + '</b></div>').join('') + '</div><span class="flowarrow">→</span>' +
    box('Rater DC', 'blind difficulty', '5 s') + '<span class="flowarrow">→</span>' + box('d20 roll', 'code', '0 s', 'code') + '<span class="flowarrow">→</span>' +
    box('Narrator', '3–6 scenarios', '16 s') + '<span class="flowarrow">→</span>' + box('Mapper', 'x and stock changes', '14 s') + '<span class="flowarrow">→</span>' +
    box('JEV pick', 'picks a scenario', '') + '<span class="flowarrow">→</span>' + box('Market update', 'price game', '~1 s', 'code') + '</div>' +
    '<p class="muted" style="font-size:12px">A month takes about 40 seconds. The three firms decide at the same time, and the other steps run one after another. Boxes with a highlighted edge are run by the simulation code; the others use a language model.</p>';
}
function renderManual(v, sub) {
  const nav = '<nav class="nav"><span class="grp">Manual</span>' + MAN.map(([k, l]) => '<a href="#manual/' + k + '" data-jump="m-' + k + '"' + (k === (sub || 'dm') ? ' aria-current="page"' : '') + '>' + l + '</a>').join('') + '</nav>';
  const steps = [
    ['Firm moves', 'Each firm’s LLM (or the player) writes this month’s strategy in free text.'],
    ['Rater DC', 'Blind to which firm made the move, it rates how hard this month’s step is (DC 10–30), so difficulty stays fair.'],
    ['d20 roll', 'Code turns the DC, the firm’s stocks and its budget into odds, then rolls success, partial or failure for each move. No move is forgotten, and success rates match the odds.'],
    ['Narrator', 'Writes 3–6 possible stories of the month around the fixed results, with interactions, outside events and wild side effects.'],
    ['Mapper', 'Turns each story into concrete changes to the 6 inputs and 4 stocks, so words become numbers.'],
    ['JEV pick and market', 'JEV (or equal odds if it isn’t running) picks the most plausible story. Its changes are applied, and the price game sets prices, sales and profit.']];
  const varCard = k => { const V = VARS[k]; return '<div class="card"><div class="row" style="align-items:center">' + glyph(k) + '<div><b style="font-family:var(--font-display)">' + V.name + '</b><br><small class="muted">' + (V.kind === 'stock' ? 'Stock' : 'Input') + ' · ' + esc(V.unit) + '</small></div></div><span>' + esc(V.what) + '</span><span class="muted" style="font-size:12.5px"><b>Fed by:</b> ' + esc(V.fed) + '</span><span class="muted" style="font-size:12.5px"><b>Moves that change it:</b> ' + esc(V.moves) + '</span></div>'; };
  v.innerHTML = '<div class="ws">' + nav + '<section class="page" id="manPage">' +
    '<header><span class="label">Manual</span><h1>How the simulation works</h1><p>Three firms sell water-treatment equipment in one market. Each month every firm writes a move in plain words. A dungeon master turns the moves into dice, stories and numbers; a price game then sets prices, sales and profit. You play Vireon.</p></header>' +
    '<div class="panel" id="m-dm"><h2>One month, step by step: the dungeon master</h2><p>The dungeon master works like the game master in a tabletop game. It rates how hard each move is, rolls dice to see how each move turns out, and writes a few possible versions of the month around those results. A separate model, JEV, then picks the version that seems most plausible.</p>' + dmDiagram() +
     '<ol class="loop">' + steps.map(([b, s]) => '<li><b>' + b + '</b><span>' + s + '</span></li>').join('') + '</ol>' +
     '<p class="muted">The same six steps light up in the progress view while a month runs, and the round report shows each one afterwards: Moves (step 1), Rolls (2–3), Scenarios (4–6) and Effects.</p></div>' +
    '<div class="panel" id="m-budget"><h2>How your budget works</h2>' +
     '<p>Every move comes with a budget in € million. The budget decides three things: how big the change can be, how likely the move is to work, and how much cash leaves the firm.</p>' +
     '<div class="tbl"><table><tbody>' +
     [['What the money buys', 'Each kind of change has a list price, based on what such changes cost real firms. For example, cutting unit cost by 1% costs about €4.1M, cutting overhead by 1% about €2.5M, adding 1% more customers about €3.2M, and raising market access from 0.90 to 0.91 about €6.3M. The rater can make a move dearer if it is new and untested, or cheaper if firms do it often.'],
      ['What you get back', 'A success delivers everything the budget pays for, up to what the move aimed at. A success with a cost delivers the same but overruns, so extra cash is spent. A partial result delivers half. A failure still delivers about a tenth of the budget’s worth.'],
      ['When you pay', 'The full budget leaves your cash next month, whatever the dice say.'],
      ['How it changes the odds', 'A small budget doesn’t lower the odds; it just buys a smaller change. A budget larger than the price of what the move aims for improves the odds, up to four times that price. Spending close to all your cash lowers the odds: the firm keeps one month of operating costs as a buffer, and spending beyond it counts as financial strain. Having more knowledge or customers than your rivals also helps, while growing very fast hurts.'],
      ['Limits', 'The budget can’t exceed the cash you have left after payments already due. Anything under €0.5M counts as routine work and needs no roll. A budget of 0 with no move holds course.'],
      ['When the effect arrives', 'New plant capacity and customers arrive after about a month, market access after three months, and lower unit cost, better appeal and lower overhead after about a year. The Coming up list on the Command page shows what is on its way.']]
       .map(([a, b]) => '<tr><th style="width:190px">' + a + '</th><td>' + b + '</td></tr>').join('') + '</tbody></table></div>' +
     '<p class="muted">You can change these numbers on the Setup page, under Dungeon master rulebook.</p></div>' +
    '<div class="panel" id="m-vars"><h2>The ten variables</h2><p>Four <b>stocks</b> (filled square) build up over time and change with a delay. Six <b>inputs</b> (ring) are what the price game uses this month. Each of the six inputs has its own colour, and that colour is the same on the input icons, on the radar on each firm card, and in the Manual. Stocks are coloured by area: <span class="c-money" style="color:var(--c)">money</span>, <span class="c-know" style="color:var(--c)">knowledge</span>, <span class="c-market" style="color:var(--c)">customers</span> and <span class="c-prod" style="color:var(--c)">production</span>. Red is used only for bad news, such as a failed move or a loss.</p>' +
     '<span class="label">Stocks</span><div class="vars">' + STOCK_KEYS.map(varCard).join('') + '</div><span class="label">Inputs</span><div class="vars">' + INPUT_KEYS.map(varCard).join('') + '</div>' +
     '<p class="muted">Each input is calculated from the firm’s stocks and then adjusted by the effects of moves and events. You can’t set an input directly; it changes through your moves.</p></div>' +
    '<div class="panel" id="m-prices"><h2>How prices are set</h2><p>Firms don’t choose their prices. Each month the simulation finds the Bertrand-Nash equilibrium: every firm’s price is the best answer to the others’ prices, given everyone’s inputs.</p>' +
     '<div class="quote"><span class="label">Demand (CES, differentiated products)</span><p class="num">share_i = w_i · p_i^(1−σ) / (A₀ + Σ_j w_j · p_j^(1−σ)),  w_i = appeal_i × access_i</p></div>' +
     '<p>σ (about ' + fmt(sigma(), 2) + ') is the price elasticity: higher σ means buyers switch more on price. A₀ is the buyers who buy from no one here. Unit cost rises as a firm runs near its capacity; profit = (price − unit cost) × sales − overhead + wildcard.</p></div>' +
    '<div class="panel" id="m-who"><h2>Who decides what</h2><div class="tbl"><table><thead><tr><th>Who</th><th>Decides</th><th>Never decides</th></tr></thead><tbody>' +
     [['You (or the firm AIs)', 'The move text and its budget', 'Prices, inputs, dice'], ['Rater', 'How hard a move is (DC)', 'Which firm it is, or the outcome'], ['Simulation code', 'The odds, the dice roll, which outside events happen (from a list with researched probabilities), prices, sales and profit, and the limits on every change', 'How a story is worded'], ['Narrator', 'Possible stories around the fixed results', 'The results themselves'], ['Mapper', 'How big each change in a story is, within the code’s limits', 'Which story happens'], ['JEV', 'Which story happens', 'Its content'], ['Price game', 'Prices, sales, profit', 'Anything strategic'], ['Game master (you, on that page)', 'Rival moves, shocks, auto-run', 'Past months']].map(r => '<tr>' + r.map((c, i) => i ? '<td>' + c + '</td>' : '<th>' + c + '</th>').join('') + '</tr>').join('') + '</tbody></table></div></div>' +
    '<div class="panel" id="m-map"><h2>Reading the map</h2><p>In the <b>Territory</b> view, the size of each firm’s area roughly follows its market share compared with month 1, and its customer base. It is an illustration, so read exact figures from the cards and the Analysis page. Dashed hexes were won or lost this month; red hatching means the plant runs above 85%. Firm cards show the six inputs as a radar (dashed ring = month 1, outward = stronger, so lower cost points outward) and the four stocks as bars. Bubbles show each move and its d20 result.</p>' +
     '<p><b>Strategy space</b> plots price (left = cheaper) against demand pull (appeal × access). The curved lines are equal-share lines: moving up-left wins share. Trails show past months; circle size is capacity and its arc is plant use.</p>' +
     '<p>Firms are told apart by line style: you are solid and bright, Firm 2 dashed, Firm 3 dotted.</p></div>' +
    '<div class="panel" id="m-glossary"><h2>Glossary</h2><div class="tbl"><table><tbody>' +
     [['DC', 'Difficulty class, 10–30: how hard a move is this month.'], ['d20', 'A twenty-sided die rolled in code; roll + modifier vs DC sets the result.'], ['Success / with a cost / partial / failure', 'The four results; each delivers a different share of the planned change.'], ['Hold course', 'No new move and no spending; no roll needed.'], ['JEV', 'The decision model (Project CALM) that picks which story happens.'], ['Scenario', 'One possible story of the month, with its changes.'], ['Shock', 'A game-master change to the market or a firm, applied at the start of a month.'], ['Wildcard', 'One-off money with a named cause, capped at about a quarter of monthly revenue.']].map(([a, b]) => '<tr><th>' + a + '</th><td>' + b + '</td></tr>').join('') + '</tbody></table></div></div>' +
    '</section></div>';
  if (sub) setTimeout(() => { const el = $('#m-' + sub); if (el) el.scrollIntoView(); }, 0);
}

/* ---------- tooltips ---------- */
function tipHtml(key) {
  const [kind, a] = key.split(':'), L = last();
  if (kind === 'v') { const V = VARS[a]; const F = L?.firms.F1; const now = !F ? null : V.kind === 'stock' ? F.stocks[stockKey(a)] : V.kind === 'input' ? F.x[a] : a === 'profit' ? F.profit.total : a === 'share' ? 100 * F.share : F.price;
    return '<header>' + glyph(a) + '<div><b>' + V.name + '</b><small>' + (V.kind === 'stock' ? 'Stock' : V.kind === 'input' ? 'Input' : 'Result') + ' · ' + esc(V.unit) + '</small></div></header>' + esc(V.what) +
      '<dl><dt>Now</dt><dd class="now">' + (now == null ? '—' : fmt(now, V.d)) + '</dd><dt>Fed by</dt><dd>' + esc(V.fed) + '</dd><dt>Changed by</dt><dd>' + esc(V.moves) + '</dd></dl>'; }
  if (key === 'help:budget') return '<header><div><b>Your budget</b><small>€ million, paid next month</small></div></header>A bigger budget buys a bigger change. Spending more than the change costs also improves the odds, up to four times its price. Spending close to all your cash lowers the odds. Even a failure delivers about a tenth of the budget’s worth. Click for the full explanation in the Manual.';
  if (kind === 'help') return '<header><div><b>Your inputs</b><small>Read only</small></div></header>These values can’t be edited directly. They change when your moves succeed, when investments arrive, or when the market changes. A line below a value shows what it will be next month. The Manual explains each one.';
  if (kind === 'spoke') { const k = key.split(':')[2], V = VARS[k], r = R.replay ?? S.log.length - 1;
    const now = S.log[r] ? S.log[r].firms[a].x[k] : R.start?.firms[a]?.x[k], base = S.log[0] ? S.log[0].firms[a].x[k] : now;
    const ch = base && now != null && k !== 'wildcard' ? (now / base - 1) * 100 : null;
    return '<header>' + glyph(k) + '<div><b>' + V.name + '</b><small>' + (a === 'F1' ? 'Vireon (you)' : FIRM_NAME[a]) + ' · ' + esc(V.unit) + '</small></div></header>' + esc(V.what) +
      '<dl><dt>Now</dt><dd class="now">' + (now == null ? '—' : fmt(now, V.d)) + '</dd><dt>Month 1</dt><dd>' + (base == null ? '—' : fmt(base, V.d)) + (ch != null && Math.abs(ch) >= .05 ? ' (' + sgn(ch, 1) + '% since)' : '') + '</dd></dl>' +
      '<p class="muted" style="margin:8px 0 0">The dashed ring is month 1. A point further out means the firm is stronger on this input' + (V.better === 'down' ? '. For this one a lower value is better, so a lower value points outward.' : '.') + '</p>'; }
  if (kind === 'card' || kind === 'move' || kind === 'land') { const d = L ? SGMap.firmAt(S.log, R.replay ?? S.log.length - 1, a) : null;
    return '<header><div><b>' + (a === 'F1' ? 'Vireon (you)' : FIRM_NAME[a]) + '</b><small>' + (kind === 'land' ? 'Area roughly follows market share' : 'The shape shows the six inputs compared with month 1; the bars show the four stocks') + '</small></div></header>' +
      (kind === 'card' ? '<div style="display:grid;grid-template-columns:1fr 1fr;gap:3px 10px;margin:6px 0">' + INPUT_KEYS.map(k => '<span style="display:flex;gap:6px;align-items:center"><i style="width:9px;height:9px;border-radius:50%;background:var(--i-' + VARS[k].ic + ')"></i>' + VARS[k].name + '</span>').join('') + '</div>' : '') + (d && !d.start ? '<dl><dt>Share</dt><dd class="now">' + fmt(100 * d.share, 2) + '%</dd><dt>Price</dt><dd>' + fmt(d.price, 3) + '</dd><dt>Plant use</dt><dd>' + fmt(100 * d.util, 0) + '%</dd><dt>Move</dt><dd>' + esc(d.move || 'Holds course') + '</dd><dt>Result</dt><dd>' + (d.tier ? TIER[d.tier][0] : '—') + '</dd></dl>' : 'All firms start identical.'); }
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
function render() {
  renderHud();
  const [page, sub] = (location.hash.slice(1) || 'command').split('/'), v = $('#view');
  v.classList.remove('present');
  if (page === 'analysis') renderAnalysis(v, sub);
  else if (page === 'gm') renderGM(v);
  else if (page === 'setup') renderSetup(v);
  else if (page === 'manual') renderManual(v, sub);
  else renderCommand(v);
  if (R.report && !R.report.live) drawReport();
}
let rz; addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(drawMap, 120); });
addEventListener('hashchange', () => { if (R.report && !R.report.live) { R.report = null; $('#overlay').innerHTML = ''; } render(); });
render();
api('/api/models').then(m => { R.modelList = m; if ((location.hash || '').startsWith('#gm')) render(); }).catch(() => {});
api('/api/setup').then(d => { R.setupDefaults ||= d; }).catch(() => {});
