/* SuperGut UI · Manual section "The economic model in full", written for economists.
   Every number here mirrors docs/economic-model-design.md, docs/sim-variables.md, sim/config.py and
   sim/data/dm_params.json. If you change a parameter there, change it here too. */
const ECON = (() => {
  const eq = (body, note) => '<div class="eq"><div class="eqm">' + body + '</div>' + (note ? '<span class="eqn">' + note + '</span>' : '') + '</div>';
  const h3 = (n, t) => '<h3 class="eh" id="e-' + n + '"><span class="num">' + n + '</span>' + t + '</h3>';
  const ul = items => items.map(x => '<p>' + x + '</p>').join('');
  const tbl = (head, rows, cls = '') => '<div class="tbl"><table class="' + cls + '"><thead><tr>' + head.map(h => '<th>' + h + '</th>').join('') + '</tr></thead><tbody>' +
    rows.map(r => '<tr>' + r.map((c, i) => (i ? '<td>' : '<th>') + c + (i ? '</td>' : '</th>')).join('') + '</tr>').join('') + '</tbody></table></div>';
  const st = k => '<span class="st st-' + k + '">' + {data: 'Data', cal: 'Calibrated', lit: 'Literature', set: 'Set'}[k] + '</span>';
  const ref = (k) => '<a class="cite" href="#e-refs" data-ref="' + k + '">' + k + '</a>';

  // ---- figure 1: the soft capacity curve, MC/c = 1 + u^10 ----
  function capCurve() {
    const W = 300, H = 150, px = u => 34 + u * (W - 46), py = y => H - 24 - (y - 1) / 1 * (H - 40);
    let d = ''; for (let i = 0; i <= 100; i++) { const u = i / 100, y = Math.min(2, 1 + Math.pow(u, 10)); d += (i ? 'L' : 'M') + px(u).toFixed(1) + ' ' + py(y).toFixed(1); }
    const tick = (u, l) => '<line x1="' + px(u) + '" x2="' + px(u) + '" y1="' + (H - 24) + '" y2="' + (H - 20) + '" class="ax"/><text x="' + px(u) + '" y="' + (H - 8) + '" text-anchor="middle">' + l + '</text>';
    return '<figure class="fig"><svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="Marginal cost relative to base cost against plant utilisation: flat until about 75 percent, then rising steeply to double at full use">' +
      '<line x1="34" x2="' + (W - 12) + '" y1="' + (H - 24) + '" y2="' + (H - 24) + '" class="ax"/><line x1="34" x2="34" y1="10" y2="' + (H - 24) + '" class="ax"/>' +
      [0, .2, .4, .6, .8, 1].map(u => tick(u, Math.round(u * 100) + '%')).join('') +
      [1, 1.5, 2].map(y => '<text x="28" y="' + (py(y) + 4) + '" text-anchor="end">' + y.toFixed(1) + '</text>').join('') +
      '<rect x="' + px(.85) + '" y="10" width="' + (px(1) - px(.85)) + '" height="' + (H - 34) + '" class="hot"/>' +
      '<line x1="' + px(.6) + '" x2="' + px(.6) + '" y1="10" y2="' + (H - 24) + '" class="base"/><text x="' + (px(.6) + 4) + '" y="22">start: 60%</text>' +
      '<path d="' + d + '" class="curve"/></svg>' +
      '<figcaption><b>Figure 1.</b> Marginal cost relative to c, against utilisation u = q/K (κ = 1, ρ = 10). Flat below about 75%, double at full use. The shaded band is where the map marks a plant as running hot.</figcaption></figure>';
  }

  // ---- figure 2: d20 outcome odds for a few cases (DC 15, the standard difficulty) ----
  function oddsBars() {
    const pa = (t, m) => Math.min(1, Math.max(0, (21 - t + m) / 20));
    const bands = m => { const s = pa(15, m), c = pa(13, m), p = pa(11, m); return [s, c - s, p - c, 1 - p]; };
    const cases = [['Reference firm, budget = list price', 0], ['Budget 2× list price', Math.log(2)], ['Budget 4× list price (cap)', Math.log(4)],
      ['Knowledge 2× rivals’ (θ = 0.5)', .5 * Math.log(2)], ['Budget 2× headroom (financial strain)', -Math.log(2)]];
    const cols = ['ok', 'cost', 'part', 'fail'], names = ['Success', 'Success with a cost', 'Partial', 'Failure'];
    return '<figure class="fig wide"><div class="obars">' + cases.map(([l, z]) => { const m = 4 + 5 * z, b = bands(m);
      return '<div class="obar"><span class="ol">' + l + '<small class="num">modifier ' + (m >= 0 ? '+' : '−') + Math.abs(m).toFixed(1) + '</small></span><div class="ob">' +
        b.map((x, i) => x > .001 ? '<i class="o-' + cols[i] + '" style="width:' + (100 * x).toFixed(1) + '%" title="' + names[i] + ' ' + Math.round(100 * x) + '%">' + (x >= .08 ? Math.round(100 * x) + '%' : '') + '</i>' : '').join('') + '</div></div>'; }).join('') + '</div>' +
      '<div class="olegend">' + names.map((n, i) => '<span><i class="o-' + cols[i] + '"></i>' + n + '</span>').join('') + '</div>' +
      '<figcaption><b>Figure 2.</b> Outcome probabilities for a move rated standard (DC 15), from equations (12) and (13). Each row changes one thing relative to the reference firm.</figcaption></figure>';
  }

  const facts = [['σ', '3.32', 'demand elasticity'], ['N', '3', 'identical firms'], ['s₀', '5%', 'share per firm'], ['A₀', '85%', 'outside option'], ['margin', '31.6%', 'equipment, from data'], ['Δt', '1 month', 'per round'], ['r', '8%/yr', 'discount rate']];

  const REFS = [
    ['Berry 1994', 'Berry, S. (1994). Estimating discrete-choice models of product differentiation. RAND Journal of Economics 25(2).', 'https://ideas.repec.org/a/rje/randje/v25y1994isummerp242-262.html'],
    ['Besanko et al. 2010', 'Besanko, D., Doraszelski, U., Lu, L. X. & Satterthwaite, M. (2010). Lumpy capacity investment and disinvestment dynamics. Operations Research 58(4).', 'https://www.kellogg.northwestern.edu/faculty/satterthwaite/research/LumpyCapacityDynamics_OR2010.pdf'],
    ['Besanko & Doraszelski 2004', 'Besanko, D. & Doraszelski, U. (2004). Capacity dynamics and endogenous asymmetries in firm size. RAND Journal of Economics 35(1).', 'https://faculty.wharton.upenn.edu/wp-content/uploads/2012/04/Rand-35-2004.pdf'],
    ['Bloom 2009', 'Bloom, N. (2009). The impact of uncertainty shocks. Econometrica 77(3).', ''],
    ['Doraszelski & Judd', 'Doraszelski, U. & Judd, K. Avoiding the curse of dimensionality in dynamic stochastic games (Pakes–McGuire quality ladder). NBER TWP 304.', 'https://www.nber.org/papers/t0304.pdf'],
    ['Doraszelski & Markovich 2007', 'Doraszelski, U. & Markovich, S. (2007). Advertising dynamics and competitive advantage. RAND Journal of Economics 38(3).', 'https://www.kellogg.northwestern.edu/faculty/markovich/advRand38-2007.pdf'],
    ['Dosi et al. 2008', 'Dosi, G., Fagiolo, G. & Roventini, A. (2008). Schumpeter meeting Keynes: a policy-friendly model of endogenous growth and business cycles. LEM WP 2008/21.', 'https://www.lem.sssup.it/WPLem/files/2008-21.pdf'],
    ['Ericson & Pakes 1995', 'Ericson, R. & Pakes, A. (1995). Markov-perfect industry dynamics. Review of Economic Studies 62(1).', 'https://ideas.repec.org/a/oup/restud/v62y1995i1p53-82..html'],
    ['Fajgelbaum et al. 2020', 'Fajgelbaum, P., Goldberg, P., Kennedy, P. & Khandelwal, A. (2020). The return to protectionism. QJE 135(1); NBER WP 25638.', 'https://www.nber.org/papers/w25638.pdf'],
    ['Fish et al. 2024', 'Fish, S., Gonczarowski, Y. & Shorrer, R. (2024). Algorithmic collusion by large language models. arXiv 2404.00806.', 'https://arxiv.org/html/2404.00806v5'],
    ['Flyvbjerg 2006', 'Flyvbjerg, B. (2006). From Nobel Prize to project management: getting risks right. Project Management Journal 37(3); with Budzier & Flyvbjerg (2018) on IT and energy project overruns.', ''],
    ['Furceri et al.', 'Furceri, D. et al. Trade-policy retaliation: about 10% of temporary trade barriers are retaliatory. CEPR DP 17853.', ''],
    ['Green & Porter 1984', 'Green, E. & Porter, R. (1984). Noncooperative collusion under imperfect price information. Econometrica 52(1).', 'https://econometricsociety.org/publications/econometrica/1984/01/01/noncooperative-collusion-under-imperfect-price-information'],
    ['Hall et al. 2010', 'Hall, B., Mairesse, J. & Mohnen, P. (2010). Measuring the returns to R&D. Handbook of the Economics of Innovation; NBER WP 15622.', 'https://nber.org/system/files/working_papers/w15622/w15622.pdf'],
    ['Hendricks & Singhal', 'Hendricks, K. & Singhal, V. (2003, 2005). The effect of supply chain glitches on shareholder wealth. J. Operations Management; Production and Operations Management.', ''],
    ['Knetter & Prusa 2003', 'Knetter, M. & Prusa, T. (2003). Macroeconomic factors and antidumping filings. J. International Economics 61(1); as summarised in USITC WP 2018-10-A.', ''],
    ['Kreps & Scheinkman 1983', 'Kreps, D. & Scheinkman, J. (1983). Quantity precommitment and Bertrand competition yield Cournot outcomes. Bell Journal of Economics 14(2).', 'https://ideas.repec.org/a/rje/bellje/v14y1983iautumnp326-337.html'],
    ['D&D 5e', 'Wizards of the Coast. Dungeon Master’s Guide (2014) and D&D Free Rules (2024): difficulty classes 10–30, ability checks, degrees of failure.', ''],
  ];

  function html() {
    return '<div class="panel" id="m-econ"><p class="lead">This page sets out the model behind the simulation for an economics audience. Prices come from a static Bertrand-Nash game with CES demand and an outside option, solved in code every month. Firms reach that game only through six inputs, which follow from four stocks with build lags and depreciation. Language models propose strategic moves and write scenarios, while code prices every move from list prices derived from the stock laws, sets its odds with a d20 check and conserves money on average. Levels are calibrated to Vireon’s 2025–26 equipment business and to the literature where it exists, and every parameter that is our own choice is marked Set in part 9.</p>' +
      '<div class="facts">' + facts.map(([s, v, l]) => '<div><span class="fs">' + s + '</span><b class="num">' + v + '</b><small>' + l + '</small></div>').join('') + '</div>' +
      '<nav class="etoc">' + [['1', 'Structure'], ['2', 'Demand'], ['3', 'Costs'], ['4', 'Equilibrium'], ['5', 'Stocks'], ['6', 'Cash'], ['7', 'Move pricing'], ['8', 'Outside events'], ['9', 'Calibration'], ['10', 'Limitations'], ['refs', 'References']]
        .map(([n, t]) => '<a href="#manual/econ" data-ejump="e-' + n + '"><span class="num">' + (n === 'refs' ? '§' : n) + '</span>' + t + '</a>').join('') + '</nav>' +

      h3('1', 'Structure and timing') +
      '<p>The model has two layers. A <b>price layer</b> solves a one-shot differentiated-products Bertrand game each month from the firms’ current inputs x<sub>i</sub>. A <b>strategy layer</b> lets each firm make one open-ended move per month; the move shifts x<sub>i</sub> or the firm’s stocks, now or after a lag. This is the split used in dynamic oligopoly models: a static price game each period plus state variables that firms invest in ' + ref('Ericson & Pakes 1995') + ', ' + ref('Besanko et al. 2010') + '.</p>' +
      '<ol class="timeline">' + ['Shocks queued by the game master and drawn outside events take effect.', 'Each firm submits a move and a budget (€M), seeing public data only.', 'Code prices each move, the decision model sets its difficulty without knowing which firm moved, and code rolls the outcome.', 'Language models write 4 scenarios around the fixed outcomes and map each to changes in x and the stocks.', 'The decision model gives scenario probabilities; one scenario is sampled and its changes are booked.', 'Stocks update, x is recomputed from the stocks, and the price game is solved for prices, quantities and profit.'].map(x => '<li>' + x + '</li>').join('') + '</ol>' +
      '<p class="muted">Why prices are not set by language models: LLM pricing agents in repeated Bertrand markets reach supracompetitive, near-monopoly prices ' + ref('Fish et al. 2024') + '. Solving the equilibrium in code keeps price outcomes tied to costs and demand rather than to prompt wording.</p>' +

      h3('2', 'Demand: CES with an outside option') +
      eq('s<sub>i</sub> = <span class="fr"><span>w<sub>i</sub> p<sub>i</sub><sup>1−σ</sup></span><span>A<sub>0</sub> + Σ<sub>j</sub> w<sub>j</sub> p<sub>j</sub><sup>1−σ</sup></span></span>,&emsp; q<sub>i</sub> = s<sub>i</sub> E / p<sub>i</sub>,&emsp; w<sub>i</sub> = a<sub>i</sub> · n<sub>i</sub>', '(1)') +
      '<p>s<sub>i</sub> is firm i’s share of buyer spending E, p<sub>i</sub> its price, a<sub>i</sub> product appeal and n<sub>i</sub> ∈ [0, 1] market access. A<sub>0</sub> is the outside option: other suppliers or not buying. Spending E grows 3% a year (Europe dosing-pump market).</p>' +
      ul(['CES is the standard Armington form in tariff work, and the 2018 US tariff studies estimate it directly ' + ref('Fajgelbaum et al. 2020') + '. It needs only σ and A<sub>0</sub>; a logit’s market-size and outside-good parameters cannot be identified from 24 monthly observations ' + ref('Berry 1994') + '.',
        'The outside option matters because without it total sales are fixed and a joint price rise is free. A<sub>0</sub> is set so each firm has 5% and 85% of spending goes elsewhere.',
        'Appeal and access are kept apart even though only w<sub>i</sub> enters (1). Appeal is quality ' + ref('Doraszelski & Judd') + ' while access is the consideration set ' + ref('Doraszelski & Markovich 2007') + ': they move for different reasons at different speeds.',
        'The elasticity σ = 3.32 is calibrated so the Nash margin equals Vireon’s 31.6% equipment gross margin at 60% utilisation. The optional Vireon calibration on the Setup page re-estimates it from the monthly data (about 3.7).']) +

      h3('3', 'Costs and profit') +
      eq('c<sub>i</sub> = mc<sub>i</sub> · ι · (1 + τ<sub>i</sub>/100) · (fx/fx<sub>0</sub>)<sup>φ</sup>', '(2)') +
      eq('VC<sub>i</sub>(q) = c<sub>i</sub> q (1 + <span class="fr"><span>κ</span><span>ρ+1</span></span> u<sup>ρ</sup>),&emsp; u = q / K<sub>i</sub> &emsp;⇒&emsp; MC<sub>i</sub> = c<sub>i</sub>(1 + κ u<sup>ρ</sup>)', '(3)') +
      eq('π<sub>i</sub> = p<sub>i</sub> q<sub>i</sub> − VC<sub>i</sub>(q<sub>i</sub>) − F<sub>i</sub> + W<sub>i</sub>', '(4)') +
      '<p>mc<sub>i</sub> is unit cost at normal use; ι the input-cost index, τ<sub>i</sub> the ad valorem tariff and φ the FX exposure. K<sub>i</sub> is capacity, F<sub>i</sub> fixed cost and W<sub>i</sub> the wildcard: one-off money with a named cause, capped at twelve months of revenue (about €345M). The soft cap with κ = 1, ρ = 10 follows ' + ref('Besanko et al. 2010') + ', who show it keeps a pure-strategy equilibrium under Bertrand competition; a hard cap can break existence ' + ref('Kreps & Scheinkman 1983') + '.</p>' + capCurve() +

      h3('4', 'Equilibrium') +
      '<p>The key property is that demand is exogenous to the firms. σ, E and A<sub>0</sub> are market parameters that no firm or move can change; only outside shocks can. Each firm’s optimal price is a function of its own inputs x<sub>i</sub> and its rivals’ prices, and the simulation solves for the joint fixed point every month. The price outcome is therefore always a Bertrand-Nash equilibrium of the oligopoly model, given that month’s inputs.</p>' +
      '<p>Each firm maximises (4) over p<sub>i</sub> taking rivals’ prices as given. With the share rule (1) the first-order condition gives the familiar CES-with-outside-good markup:</p>' +
      eq('<span class="fr"><span>p<sub>i</sub> − MC<sub>i</sub></span><span>p<sub>i</sub></span></span> = <span class="fr"><span>1</span><span>σ − (σ − 1) s<sub>i</sub></span></span>', '(5)') +
      '<p>MC<sub>i</sub> depends on q<sub>i</sub> through (3), so the system is solved numerically: damped best-response iteration (damping 0.6) until the largest relative price change is below 10<sup>−9</sup>, at most 300 rounds. Each month’s record stores whether it converged and in how many iterations. With differentiated products and the soft capacity cost a pure-strategy equilibrium exists ' + ref('Besanko et al. 2010') + ', so the price layer never returns a non-equilibrium price. In the symmetric base case the solver matches (5) to 4·10<sup>−11</sup>. At s = 5% and σ = 3.32, (5) gives a Lerner index of 31.2%. Average variable cost lies slightly below marginal cost on the capacity curve, so the gross margin is 31.6%, the calibration target. Tariff pass-through at the 60% start is 0.91, close to Vireon’s 2025 behaviour (a 12% surcharge on about 13 pp of extra duty); at 80% utilisation it would be only 0.30, which is why 60% was chosen.</p>' +

      h3('5', 'Stocks, laws of motion and the input map') +
      '<p>Investments are the only delayed effects. The delay lives in the stocks, so a firm pays today and gains later, which is what makes the discount rate and cash bind ' + ref('Besanko & Doraszelski 2004') + '. Rates are annual and applied monthly.</p>' +
      eq('K<sub>t+1</sub> = (1 − δ<sub>K</sub>) K<sub>t</sub> + I<sup>K</sup><sub>t−1</sub>,&emsp; δ<sub>K</sub> = 10%/yr', '(6)') +
      eq('R<sub>t+1</sub> = (1 − δ<sub>R</sub>) R<sub>t</sub> + ε<sub>t</sub> I<sup>R</sup><sub>t−12</sub>,&emsp; δ<sub>R</sub> = 15%/yr,&emsp; ε ~ (mean 1, sd 0.3)', '(7)') +
      eq('B<sub>t+1</sub> = (1 − χ) B<sub>t</sub> + q<sub>t</sub>,&emsp; χ = 17%/yr', '(8)') +
      '<p>Each month the inputs are recomputed from the stocks, and permanent effects from moves and events sit on top as multipliers and additions:</p>' +
      eq('mc = c<sub>0</sub> (R/R<sub>0</sub>)<sup>−0.08</sup>,&emsp; a = a<sub>0</sub> (R/R<sub>0</sub>)<sup>0.08</sup>,&emsp; n = min(1, 0.9 (B/B<sub>0</sub>)<sup>0.3</sup>),&emsp; x = x(stocks) · mul + add', '(9)') +
      tbl(['Stock', 'Lag', 'Decay', 'Feeds', 'Basis'], [
        ['Capacity K', '1 month', '10%/yr', 'Soft capacity cost (3)', ref('Dosi et al. 2008') + ' for the build lag; equipment depreciation. Plant builds of 12–24 months are an open question'],
        ['Knowledge R', '12 months, noisy', '15%/yr', 'Unit cost and appeal, elasticity 0.08 each', 'R&D pays off after 1–2.5 years ' + ref('Hall et al. 2010') + '; elasticities give a ~20%/yr private return, the low end of their 20–30%'],
        ['Customer base B', 'none (built by sales)', '17%/yr churn', 'Access (elasticity 0.3), service income 0.0056 €M per customer per month', 'Vireon renewals fell from 94% to 84%; no peer-reviewed B2B churn rate found'],
        ['Cash', 'none', 'none (earns 3%/yr)', 'Gates budgets and sets the DM’s headroom', 'An account, not an asset']]) +

      h3('6', 'Cash ledger') +
      eq('cash<sub>t+1</sub> = cash<sub>t</sub> + GP<sub>t</sub> − F<sub>t</sub> + 0.0056 B<sub>t</sub> + <span class="fr"><span>0.03</span><span>12</span></span> max(cash<sub>t</sub>, 0) + W<sub>t</sub> − budgets<sub>t−1</sub>', '(10)') +
      '<p>Start cash is three months of revenue (about €132M). A test checks every month that end cash equals start cash plus booked profit. There is no borrowing and no bankruptcy: cash may go negative and the firm carries on. Move budgets are capped at cash after payments already due. Firms maximise profit discounted at 8% a year, which here equals discounted cash flow.</p>' +

      h3('7', 'Pricing strategic moves') +
      '<p>Moves are free text, so the model prices their <i>effects</i>, not the moves. A mapper model states which inputs the move aims at and by how much on a fixed scale (1, 2, 5, 10 or 20%). Code then does all the arithmetic below.</p>' +
      '<p>List prices come first. Where a stock law exists the price is derived from it, so the rulebook and the engine cannot disagree.</p>' +
      tbl(['Effect', 'List price at the base state', 'Arrives', 'Status'], [
        ['+1% capacity', '≈ €2.0M (6 months of unit cost per unit)', '1 month', st('set') + ' derived from (6)'],
        ['+1% appeal with −1% unit cost, via R&D', '≈ €13M, rising with R', '12 months', st('cal') + ' derived from (7), (9)'],
        ['−1% unit cost by restructuring', '€4.1M (range 3.5–4.7)', '12 months', st('set')],
        ['−1% fixed cost', '€2.45M (range 2.1–2.8)', '12 months', st('set')],
        ['+1% customer base', '€3.2M', '1 month', st('set')],
        ['Market access n<sub>0</sub> → n<sub>1</sub>', 'k ln((1−n<sub>0</sub>)/(1−n<sub>1</sub>)), k = €60M; 0.90 → 0.91 ≈ €6.3M', '3 months', st('set')],
        ['Prices, market size, tariffs', 'not purchasable', '', '']]) +
      '<p>Coverage and the delivered amount follow. With aim value A (the list value of the aimed changes), price multiplier μ ∈ {0.33 … 3} from the decision model’s cost question (the probability-weighted geometric mean, snapped to the menu), and money-conservation uplift u<sub>d</sub>:</p>' +
      eq('L = A μ / u<sub>d</sub>,&emsp; c = B / L,&emsp; V = min(A, u<sub>d</sub> B / μ)', '(11)') +
      '<p>The odds come from a d20 check. Difficulty is a D&amp;D difficulty class DC ∈ {10, 15, 20, 25, 30} set by the decision model, which does not know which firm moved ' + ref('D&D 5e') + '. It gives a probability p<sub>k</sub> to each level, and the move gets the level nearest the expected DC Σ p<sub>k</sub> DC<sub>k</sub>. If the decision model is unavailable, a language-model rater picks the level directly. The modifier converts an economic score into d20 points; one logit equals five points because both move a mid-range chance by about 25 percentage points.</p>' +
      eq('mod = 4 + 5 · [ ln min(max(c, 1), 4) + clip(θ<sub>K</sub> ln(R/R̄) + θ<sub>B</sub> ln(B/B̄), ±1) − θ<sub>g</sub> max(0, g − g*) − θ<sub>F</sub> ln max(1, B/H) ]', '(12)') +
      eq('P(d20 + mod ≥ t) = clip((21 − t + mod) / 20, 0, 1)', '(13)') +
      '<p>R̄ and B̄ are rivals’ averages; θ<sub>K</sub> = θ<sub>B</sub> = 0.5 (only the stock that matches the aim counts), g is the firm’s recent growth with g* = 20%/yr and θ<sub>g</sub> = 1, and H = cash − one month of operating cost is headroom with θ<sub>F</sub> = 1. Meeting the DC is a success; missing by 1–2 a success with a cost overrun; by 3–4 a partial; by 5 or more a failure. The base +4 is a competent professional (ability +2, proficiency +2), giving 50% at DC 15. A small budget does not lower the odds, because coverage enters as max(c, 1); it buys a smaller V instead.</p>' + oddsBars() +
      '<p>Delivery depends on the outcome. A success delivers V; a success with a cost delivers V plus an overrun drawn lognormal (σ 0.2, plant) or Pareto (α 2.3, novel projects) ' + ref('Flyvbjerg 2006') + '; a partial delivers 0.5 V; a failure delivers 0.1 B. The uplift makes the list price the average realised cost for the reference firm at full coverage:</p>' +
      eq('u<sub>d</sub> = min( <span class="fr"><span>1 + ō − 0.1 P<sub>fail</sub></span><span>P<sub>succ</sub> + P<sub>cost</sub> + 0.5 P<sub>partial</sub></span></span>, 3 )', '(14)') +
      '<p>So one euro buys one euro of list value in expectation, however hard the move. The same move in the same state gets the same odds whatever its wording. The decision model then weighs the scenarios; it may start from a code prior that matches each move’s band odds as marginals across the scenario set.</p>' +

      h3('8', 'Outside events') +
      '<p>Events are drawn by code from a written pool with sourced probabilities; a language model only narrates what fired. Each draw is logged with its probability and the uniform drawn.</p>' +
      tbl(['Event', 'Monthly probability', 'Effect', 'Basis'], [
        ['Tariff regime', 'Markov chain over +0 / +10 / +25 pp; leaves the base state with 2.5% a month', 'Tariff on all firms', '2–6 major US tariff announcements a year (USITC 2018) ' + st('set')],
        ['Uncertainty shock', '2.8% (about one per 36 months)', 'Tariff changes twice as likely while it lasts', ref('Bloom 2009') + ' ' + st('lit')],
        ['Anti-dumping petition', '0.3% base, odds ×1.33 per SD of 12-month share growth; 50% end in a duty', 'Duty on that firm after a lag', ref('Knetter & Prusa 2003') + ' ' + st('lit')],
        ['Supply disruption', '0.75% base, odds ×2 when the plant runs hot', 'Capacity −10 to 40% and unit cost +5 to 15% for 1–6 months', ref('Hendricks & Singhal') + ' for size ' + st('set')],
        ['EU retaliation', '10% after a US hike', 'Further US hikes likelier for a while', ref('Furceri et al.') + ' ' + st('lit')]]) +

      h3('9', 'Calibration and set parameters') +
      '<p>The base state is three identical copies of Vireon’s equipment business in one market. ' + st('data') + ' comes from Vireon’s data, ' + st('cal') + ' is fitted to a data target, ' + st('lit') + ' is taken from published work, and ' + st('set') + ' is our own choice, editable in <code>sim-backend/sim/config.py</code> and on the Setup page.</p>' +
      tbl(['Parameter', 'Value', 'Status', 'Basis'], [
        ['Equipment revenue per firm', '€28.82M a month', st('data'), 'Vireon pumps and separators, Dec 2025 – Nov 2026'],
        ['Equipment gross margin', '31.6%', st('data'), 'same'],
        ['Service gross profit', '€7.15M a month', st('data'), 'Vireon lifecycle service line'],
        ['Elasticity σ', '3.32', st('cal'), 'Nash margin = 31.6%'],
        ['Starting utilisation', '60%', st('cal'), 'Tariff pass-through 0.91 ≈ Vireon 2025'],
        ['Knowledge elasticity', '0.08 on cost, 0.08 on appeal', st('cal'), '≈20%/yr return to R&D ' + ref('Hall et al. 2010')],
        ['Capacity curve κ, ρ', '1, 10', st('lit'), ref('Besanko et al. 2010')],
        ['Depreciation: capacity, knowledge', '10%/yr, 15%/yr', st('lit'), 'Equipment; ' + ref('Hall et al. 2010')],
        ['Customer churn', '17%/yr', st('data'), 'Vireon renewal decline'],
        ['Market growth', '3%/yr', st('data'), 'Europe dosing-pump market'],
        ['Firms, markets, share per firm', '3, 1, 5%', st('set'), 'Vireon is about 2–9% by region'],
        ['Fixed cost', '€11.87M a month', st('set'), '10% operating margin; opex not in the data'],
        ['Starting access, access elasticity', '0.9, 0.3', st('set'), 'No B2B estimate found'],
        ['Starting cash, interest', '3 months of revenue, 3%/yr', st('set'), ''],
        ['Discount rate', '8%/yr', st('set'), 'Arbitrary starting value'],
        ['Wildcard cap', '0.25 months of revenue', st('set'), 'Keeps one-off money small'],
        ['DM odds and delivery', 'base +4, 5 points per logit, coverage cap 4×, partial 50%, failure 10%', st('set'), 'D&D 5e conventions; to be fitted to base rates']]) +

      h3('10', 'Limitations') +
      ul(['The price game is static, so building share to harvest later or pricing to deter entry can only come from the strategic moves, not from the price layer.',
        'Firms start identical in one market, so asymmetries arise only from play. Firm-specific tariffs need several markets or per-firm duties, which the code supports.',
        'Set parameters drive levels. Fixed cost, utilisation, access and the price of capacity set absolute profits and the appeal of investing, not whether the mechanics work. Halving and doubling each is the honest robustness check.',
        'The strategy layer is not calibrated. The d20 odds, delivery shares and list prices are defaults until fitted to base rates; scenarios can at best be validated by replaying historical cases such as Vireon’s 2025 tariff shocks.',
        'There is no credit market. Cash can go negative without consequence beyond lost interest and lower odds; a credit line and default rule are designed but not built.',
        'Firms see prices, shares, market size and last month’s moves, not rivals’ costs, cash or current moves. Limited monitoring makes tacit collusion harder to sustain ' + ref('Green & Porter 1984') + ', but the firm models are not trained to optimise.']) +

      h3('refs', 'References') +
      '<ol class="refs">' + REFS.map(([k, t, u]) => '<li id="ref-' + k.replace(/[^A-Za-z0-9]/g, '') + '"><b>' + k + '.</b> ' + (u ? '<a href="' + u + '" target="_blank" rel="noopener">' + t + '</a>' : t) + '</li>').join('') + '</ol>' +
      '<p class="muted">The full design notes, with every choice and the alternatives rejected, are in <code>docs/economic-model-design.md</code> in the repository.</p></div>';
  }
  function wire(v) {
    v.querySelectorAll('[data-ejump]').forEach(a => a.onclick = e => { e.preventDefault(); document.getElementById(a.dataset.ejump)?.scrollIntoView({behavior: 'smooth'}); });
    v.querySelectorAll('[data-ref]').forEach(a => a.onclick = e => { e.preventDefault(); const el = document.getElementById('ref-' + a.dataset.ref.replace(/[^A-Za-z0-9]/g, '')); if (el) { el.scrollIntoView({behavior: 'smooth', block: 'center'}); el.classList.add('hit'); setTimeout(() => el.classList.remove('hit'), 1600); } });
  }
  return {html, wire};
})();
