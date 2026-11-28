# State-dependent outside events and action-reaction chains between rival firms

Scope: monthly simulation of 3 firms (Bertrand-Nash, CES differentiated demand). Firm stocks are capacity, knowledge, customer base and cash. The focal firm is an EU industrial-equipment maker exporting to the US under tariffs. For each mechanism these notes give the functional form, parameter values with sources, and an auditable event-pool implementation. Items marked **[unverified this session]** come from standard literature I could not re-fetch in this session. The report writer should treat them as needing a check, or move them to caveats.

Suggested common event-pool schema (an inference used throughout; see each section):
`event_id | cause (text) | base monthly p0 | hazard form, e.g. logit(p) = logit(p0) + Σ β_k·(x_k − x̄_k) | covariates (state variables) | size distribution (range) | affected stocks | duration/decay | source`.
Every month, log the realised p for each event and firm, the uniform draw, and the outcome. That log makes each event traceable to its cause.

---

## 1. Hazard models for firm-level credit distress / default (leverage, cash)

### Takeaway
Use a monthly discrete-time logit hazard: Shumway (2001) form with Campbell-Hilscher-Szilagyi (2008, JF) coefficients. CHS's published 1-month coefficients sit on a base rate of about 0.095% per firm-month, and they load mainly on profitability, leverage, cash and recent returns/volatility. Map simulated stocks onto those covariates (cash → CASHMTA, debt/assets → TLMTA, profit/assets → NIMTAAVG), and re-centre the intercept so an average firm gets the base rate.

### Cited Findings
- CHS "best model" logit for failure, 1963–2003. 1-month horizon coefficients: NIMTAAVG −29.672; TLMTA +3.360; EXRETAVG −7.350; SIGMA +1.482; RSIZE +0.082; CASHMTA −2.401; MB +0.054; PRICE −0.937; constant −9.079; pseudo-R² 0.312. 12-month horizon: NIMTAAVG −20.264; TLMTA 1.416; EXRETAVG −7.129; SIGMA 1.411; RSIZE −0.045; CASHMTA −2.132; MB 0.075; PRICE −0.058; constant −9.164; pseudo-R² 0.114 — [Campbell, Hilscher & Szilagyi, NBER w12362 / JF 2008](https://www.nber.org/papers/w12362.pdf)
- Variable definitions in CHS: NIMTAAVG is a geometrically weighted average of net income / market-valued total assets over months t−1..t−12. TLMTA is total liabilities / (market equity + book liabilities). CASHMTA is cash and short-term investments / market-valued total assets. SIGMA is the annualised daily return s.d. over 3 months. EXRETAVG is a weighted average of log excess returns over the S&P 500 — [CHS NBER w12362](https://www.nber.org/papers/w12362.pdf)
- Base rates in CHS: 1,614 failures in 1,695,036 firm-months, about 0.095% per month (about 1.1% per year). The 12-month-ahead sample gives about 0.126% per firm-month — [CHS NBER w12362](https://www.nber.org/papers/w12362.pdf)
- Shumway (2001) specification re-estimated by CHS on the same sample: NITA −12.782; TLTA +3.744; EXRET −2.319; SIGMA +2.763; RSIZE −0.374; constant −16.576; pseudo-R² 0.270 against 0.312 for the CHS model — [CHS NBER w12362](https://www.nber.org/papers/w12362.pdf); journal record [JF 63(6) 2899–2939](https://econpapers.repec.org/RePEc:bla:jfinan:v:63:y:2008:i:6:p:2899-2939)
- Rating-based monthly PDs: S&P publishes annual global corporate default and transition studies with long-run one-year default rates by rating — [S&P 2024 Annual Global Corporate Default and Rating Transition Study](https://www.spglobal.com/ratings/en/research/articles/250327-default-transition-and-recovery-2024-annual-global-corporate-default-and-rating-transition-study-13452126). The page did not render for me, so its numbers are not quoted here (see Gaps).

### Inferences
- **Implementation (distress event).** logit(p_t) = a + β_L·TL/TA_t + β_C·Cash/TA_t + β_π·NI/TA_avg,t (+ optional β_σ·demand volatility). Take β_L ≈ 3.4, β_C ≈ −2.4, β_π ≈ −30 (monthly NI/TA, so a firm earning 1%/month of assets cuts the log-odds by 0.3). Set a so that a reference firm (e.g. TL/TA = 0.5, Cash/TA = 0.08, NI/TA = 0.5%/month) gets p0 ≈ 0.1%/month. Example: going from TL/TA 0.5 to 0.8 multiplies the odds by e^(3.36·0.3) ≈ 2.7; going from Cash/TA 0.08 to 0.0 multiplies the odds by e^(2.4·0.08) ≈ 1.2. Market variables (EXRET, PRICE, MB) have no counterpart in a simulation without a stock market and should be dropped. Because they are dropped, the remaining coefficients are somewhat mis-specified.
- **Graded outcomes instead of binary default.** A good monthly design uses a tiered pool: "covenant breach / credit-line cut" (p0 ≈ 0.5–1%/month, same covariates), "distress" (forced price cut / fire-sale of capacity) and "default/exit" (p0 ≈ 0.1%/month). The tier-1 base rate is an assumption; I found no peer-reviewed covenant-violation monthly rate in this session.
- **Converting annual PDs.** p_month = 1 − (1 − PD_annual)^(1/12).
- **Merton distance-to-default** (DD = [ln(V/D) + (μ − σ_V²/2)T] / (σ_V√T), PD = N(−DD)) is a credible alternative if the simulation tracks asset value and its volatility. Bharath & Shumway (2008, RFS) found the functional form useful but the iterative Merton solution not essential **[unverified this session]**.
- **Altman Z** (1.2·WC/TA + 1.4·RE/TA + 3.3·EBIT/TA + 0.6·MVE/TL + 1.0·Sales/TA; distress zone < 1.81) **[unverified this session]** works as a transparent dashboard indicator but is not a hazard. Prefer the logit for event draws.

### Gaps
- S&P/Moody's one-year default rates by rating could not be retrieved (the page rendered empty). From memory, roughly: BBB ~0.15–0.2%, BB ~0.6–0.7%, B ~3%, CCC/C ~25–27% per year **[unverified this session — verify before use]**.
- No peer-reviewed estimate was found for European mid-cap private industrial firms specifically. CHS covers US listed firms.

---

## 2. Regulatory and antitrust scrutiny; anti-dumping; trade-policy events

### Takeaway
The evidence that antitrust scrutiny rises with price wars or margins at the firm level is thin. Aggregate US criminal antitrust cases (about 35/year) are counter-cyclical and follow downturns with a lag of about 2 years. Anti-dumping filings are much better modelled: a count/hazard model whose triggers are domestic currency appreciation (the importer's), weak domestic growth and import surges. For an EU exporter to the US, a US AD/CVD petition against its product is the main state-dependent "regulatory" event. Its hazard should rise with the exporter's US market share growth, low US prices relative to rivals, and dollar strength.

### Cited Findings
- US criminal antitrust prosecutions average about 35 cases per year. A 1979 structural break added about 37 cases per year. Criminal enforcement is counter-cyclical, with cases rising about 2 years after a downturn (a combined 7–8 additional cases). Mergers and civil cases also predict later criminal cases (+6 and +5–6) — [Ghosal, cartel enforcement paper (ZEW)](https://ftp.zew.de/pub/zew-docs/veranstaltungen/rnic/papers/VivekGhosal.pdf); see also [Ghosal & Sokol, "The Evolution of U.S. Cartel Enforcement", J. Law & Econ.](https://ideas.repec.org/a/ucp/jlawec/doi10.1086-676070.html)
- Cartel durations, as cited by Ghosal from Levenstein & Suslow: typically 3–8 years; 1990s cartels averaged about 5.4 years (s.d. 4.7). The Ghosal paper does not estimate detection probability — [Ghosal (ZEW)](https://ftp.zew.de/pub/zew-docs/veranstaltungen/rnic/papers/VivekGhosal.pdf)
- Anti-dumping filing model (USITC): a negative binomial count of quarterly US AD filings on lagged domestic growth and external variables. Real-exchange-rate incidence rate ratios (IRRs) range 5.66–11.65 across specifications (positive and significant). GDP growth IRRs are about 0.96–1.00 (not significant). Relative import growth IRR is about 0.98. Most quarters see 1–2 filings, and the 2018 forecasts were 13–17 filings — [Ahmad, Gamache & Thomsen, USITC WP 2018-10-A](https://www.usitc.gov/publications/332/working_papers/ecwp-18-10-antidumping.html)
- Knetter & Prusa (2003), as cited by USITC: a one s.d. drop in real GDP growth raises AD filings by about 23%, and a one s.d. real appreciation of the petitioning country's currency raises them by about 33% (RER IRR 3.67). Sample: Australia, Canada, EU and US, annual data 1980–1998 — [USITC WP 2018-10-A](https://www.usitc.gov/publications/332/working_papers/ecwp-18-10-antidumping.html); original [NBER w8010](https://www.nber.org/papers/W8010)
- Temporary trade barriers (AD, CVD, safeguards), daily bilateral data for 25 economies, 1989–2019. Probability of at least one new domestic TTB in a year: 3.9% sample-wide, 58% for the 12 largest users (including the US). US median retaliation response lag is 81 days (EU 100, China 63, whole sample 165). About 10% of TTBs are retaliatory. A new investigation covers about 9 HS6 products on average. A one s.d. rise in partner TTBs raises new domestic TTBs by about 1% — [Furceri, Ostry, Papageorgiou & Wibaux, CEPR DP17853](https://repec.cepr.org/repec/cpr/ceprdp/DP17853.pdf)
- Data sources: the World Bank Temporary Trade Barriers Database (successor to Bown's Global Antidumping Database) — [World Bank TTB database](https://worldbank.org/en/data/interactive/2021/03/02/temporary-trade-barriers-database); the USITC summary of the 2018 Section 232/301 actions — [USITC, Section 232 and 301 Trade Actions in 2018](https://usitc.gov/node/41823)

### Inferences
- **Anti-dumping/CVD petition against the focal firm (US market).** Use a monthly logit: logit(p) = logit(p0) + β1·Δ(import share of EU firm, 12m) + β2·(rival-relative price gap, negative = undercutting) + β3·ln(USD real effective rate) − β4·(US sector demand growth). Set p0 ≈ 0.2–0.5%/month per product line. This is an assumption: about 13–17 US filings per year are spread over thousands of HS lines, and machinery is a minor AD user compared with steel and chemicals. Scale β3 so that a one s.d. dollar appreciation multiplies the odds by about 1.3 (Knetter-Prusa's 33%) and a one s.d. GDP-growth drop by about 1.2. **Size:** if affirmative, an AD duty of 10–100%+ ad valorem, applied after a lag of about 6–12 months (preliminary determination), as a tariff wedge in the CES price. The duty range is an assumption, as no source was retrieved; affirmative rates are roughly half of petitions **[unverified this session]**.
- **Retaliatory TTB/tariff cascade.** After a "US raises tariff on EU" event, add a conditional event "EU counter-measure", median lag about 3 months (81–100 days). This feeds back into rival costs only if a rival exports to the EU.
- **Antitrust scrutiny event.** No firm-level hazard estimates were found. A defensible implementation uses a low base rate (e.g. 0.1–0.3%/month) multiplied by indicators: (a) HHI > 2,500, which is automatic in a 3-firm market, so the trigger should be *conduct-based*; (b) sustained parallel price increases (prices above the Bertrand-Nash benchmark for more than 6 months), which signals tacit collusion; (c) a merger/acquisition action, which triggers review with p ≈ 1. Since price wars lower prices, they are not plausible triggers for cartel investigations. They are plausible triggers for predatory-pricing complaints or AD petitions (the EU exporter pricing low in the US). Flag this as theory-based, not estimated.
- **Exogenous trade-policy events (tariff changes, Section 232/301).** These are mostly political and not state-dependent at firm level. Model them as a regime-switching Markov chain over tariff levels, e.g. tariff states {baseline, +10pp, +25pp, rollback}, with monthly transition probabilities calibrated to recent history. 2018 saw several major 232/301 actions within 12 months and 2025 several more. That implies about 2–6 major US tariff announcements per year in the current regime, against about 0–1 in 2000–2016. This is an inference from the USITC summary and general knowledge; the transition probabilities themselves are not estimated in any source found.

### Gaps
- I found no peer-reviewed estimate of P(antitrust investigation | concentration, margin) at firm/industry level. The literature on whether price wars trigger scrutiny is essentially absent. Treat this as a design assumption.
- AD affirmative-determination rates and average duty margins for machinery (HS 84) were not retrieved.
- Monthly transition probabilities for US tariff regimes (Section 232/301) were not found in peer-reviewed form.

---

## 3. Macro and supply shocks: FX, supply-chain disruption, key-customer loss, entry

### Takeaway
Hendricks & Singhal give the size of a disruption *once it happens*: about −7% abnormal return on announcement, −40% over 3 years, and +13.5% equity volatility. They do not give its frequency. Entry should be a margin-sensitive hazard. Standard manufacturing entry rates are about 5–10% of firms per year, but entrants are small and fewer than half survive 7 years. In a 3-firm equipment market, "entry" should therefore be a rare, profit-triggered event that adds a small 4th variety.

### Cited Findings
- Supply-chain disruptions: 827 announcements, 1989–2000. Mean abnormal return −7.18% over days −1..0. Year before −13.68%, year after −10.45%, second year −1.77% (not significant). Total about −40.7% (mean) / −59.9% (median) over the 3-year window. Equity volatility rises 13.5% from year −1 to year 1 — [Hendricks & Singhal, long-term stock price effects of supply chain glitches](https://questrompublish.bu.edu/ren/Seminar/Vinod%20Singhal/hendricks-singhal%20glitches%20long-term%20stock1.pdf)
- The same paper cites Hendricks & Singhal (2003b): disruptions lower revenue growth and raise total costs. Exact operating numbers were not in the fetched document — [Hendricks & Singhal (BU copy)](https://questrompublish.bu.edu/ren/Seminar/Vinod%20Singhal/hendricks-singhal%20glitches%20long-term%20stock1.pdf)
- Entry/exit, cross-country: annual entry and exit rates of about 5–10% of the business population, and fewer than half of new firms survive to year 7 — [Dunne, Jensen & Roberts (eds.), Producer Dynamics, NBER intro](https://www.nber.org/chapters/c0479.pdf)
- Dunne, Roberts & Samuelson (1988) study US manufacturing entry/exit 1963–1982 by entrant type (new firms, diversifying firms building new plants, diversifying firms switching product mix) and post-entry performance — [DRS 1988, RAND J. Econ 19(4)](https://ideas.repec.org/a/rje/randje/v19y1988iwinterp495-515.html)

### Inferences
- **Supply disruption event.** p0 ≈ 0.5–1%/month per firm. This is an assumption: no frequency is published in H&S, whose 827 announcements across all US listed firms over 12 years imply a low *announced-and-material* rate. Covariates: capacity utilisation above 90% (odds ×2) and single-sourcing (a design flag). Size: capacity available drops 10–40% for 1–6 months, unit cost rises 5–15%, and customer base takes a hit via delivery failures. Scale these so the PV loss is consistent with about 7–10% of firm value on impact.
- **FX shock.** Model EUR/USD as a log random walk with monthly σ ≈ 2.5–3%, plus a jump component (e.g. λ ≈ 0.5–1 jumps per year of ±5–10%). The volatility figures are typical of EUR/USD **[unverified this session]**. For pass-through, the dollar-price CES demand and euro costs mean appreciation directly compresses margin. Couple FX with the AD hazard (section 2) through β3.
- **Key-customer loss.** Model it as a churn hazard per major account: logit(p) = logit(p0) + β·(own price − mean rival price)/mean price + γ·delivery-failure flag + δ·(1 − quality/knowledge relative). Set p0 ≈ 0.3–0.8%/month (annual retention of about 90–96% for B2B equipment). This is an assumption; no peer-reviewed B2B churn rates were found in this session.
- **Entry of a new rival.** Use a monthly hazard λ_entry = λ0 · exp(θ·(industry margin − m*)) · 1[demand growth > 0]. Set λ0 ≈ 0.1–0.4%/month, i.e. about one entry per 20–80 years at normal margins, chosen because concentrated capital-goods markets have high sunk costs. θ is set so that margins 10pp above normal raise entry odds about 3×. The DRS framework supports entry rising with industry profitability and growth, but I did not retrieve exact elasticities. Entrant size: 2–10% initial share, with exit hazard about 8–10%/year for the first 5 years, consistent with the <50% 7-year survival above.

### Gaps
- The DRS (1988) headline numbers (entrant 5-year share, entry rates per census period) could not be retrieved this session. From memory, about 39–52% entry rates per 5-year period with entrant market share of about 14–20% **[unverified — verify]**.
- No peer-reviewed monthly frequency of supply-chain disruptions per firm was found.
- No peer-reviewed rates of key-customer loss for B2B industrial equipment were found.

---

## 4. Competitive dynamics: action-response chains, price wars, multimarket contact

### Takeaway
Rival response depends on action type and on the responder's dependence on the attacked market. Price/tactical moves are answered more often and faster. Strategic, hard-to-reverse moves (capacity, new products, M&A) are answered less often and later. Chen & MacMillan (1992) found that market dependence raises the likelihood of response but makes it slower and more deliberate. Busse (2002) shows that financially weak, highly leveraged firms are more likely to *start* price wars, and that firms with more traffic exposed to the initiator are more likely to *join*. Multimarket contact softens rivalry: fares are about 3–8% higher at higher contact.

### Cited Findings
- Chen & MacMillan (1992, Management Science 38(3):439–455), US airlines: competitor dependence on the attacked market has a significant positive effect on the likelihood of response, but responses in key markets are slower, "with determination but also with deliberation and caution". Action irreversibility reduces and delays response — [Chen & MacMillan 1992 (IDEAS)](https://ideas.repec.org/a/inm/ormnsc/v38y1992i3p439-455.html); summary in [Gatignon, Robertson & Fein 1995 (UPenn repository)](https://repository.upenn.edu/server/api/core/bitstreams/3c4288db-a08d-4b8b-861c-0dc2e5ad4913/content)
- Smith et al. (1991), US domestic airlines: a significant negative relationship between response time and profitability (faster responders were more profitable) — as summarised in [Gatignon, Robertson & Fein 1995](https://repository.upenn.edu/server/api/core/bitstreams/3c4288db-a08d-4b8b-861c-0dc2e5ad4913/content)
- Survey of incumbents' reactions to a new competitor (346 US marketing executives, 1993): 90% of incumbents reacted. Of those reacting, 56% used communication, 27% cut price and 82% changed or introduced products. Faster reaction raised perceived defence success (β = 0.121); broader reaction reduced it (β = −0.228); price-cut intensity did not help (β = −0.042, n.s.) — [Gatignon, Robertson & Fein 1995](https://repository.upenn.edu/server/api/core/bitstreams/3c4288db-a08d-4b8b-861c-0dc2e5ad4913/content)
- Busse (2002, RAND 33(2):298–318), 14 major US airlines 1985–1992: firms in worse financial condition, especially highly leveraged ones, are more likely to start price wars. A firm is more likely to join an existing price war the larger the share of its passengers on routes served by the initiator — [Busse 2002 (IDEAS)](https://ideas.repec.org/a/rje/randje/v33y2002isummerp298-318.html)
- Multimarket contact and fares. In a Ciliberto & Williams replication of Evans & Kessides (1994), the MMC coefficient is 0.246–0.291 with market FE, so a 0.128 rise in contact (25th → 75th percentile) raises fares about 3–4%. The IV estimates are 0.52–0.67 (about 6.5–8.5%). EK's own coefficient is 0.398 (about 5%). Structural estimates show near-perfect coordination for heavily overlapping pairs (American–Delta conduct parameter 0.88) and none for low-overlap pairs (American–JetBlue 0.067) — [Ciliberto & Williams, MPRA 24888](https://mpra.ub.uni-muenchen.de/24888/1/MPRA_paper_24888.pdf)
- Trade-policy retaliation as an action-response analogue: the US median response lag is 81 days and about 10% of TTBs are retaliatory — [CEPR DP17853](https://repec.cepr.org/repec/cpr/ceprdp/DP17853.pdf)

### Inferences
- **Response event (rival j to action a by firm i).**
  - P(respond within horizon) = logistic(α_type + β_dep·D_j + β_threat·|Δshare_j| + β_vis·visibility_a − β_irr·irreversibility_a).
  - The response lag is geometric/exponential with monthly hazard h_type.
  - D_j is j's revenue dependence on the attacked segment, here the US export market.
  - Suggested calibration (assumption, consistent with the direction of Chen-MacMillan and Smith-Grimm, but magnitudes not retrieved):
    - Price cut > 5%: P(respond) ≈ 0.6–0.8, median lag 1–2 months, response = match 50–100% of the cut.
    - Marketing/sales push: P ≈ 0.4–0.6, lag 2–3 months.
    - New product / knowledge jump: P ≈ 0.3–0.5, lag 6–12 months.
    - Capacity expansion: P ≈ 0.2–0.4, lag 9–18 months.
    - M&A: P ≈ 0.1–0.2.
  - Raise P with D_j, but also lengthen the lag with D_j (the Chen-MacMillan "deliberation" result).
- **Price-war initiation (Busse).** logit(p_war,i) = a + β_lev·TL/TA_i − β_cash·Cash/TA_i + β_slack·(1 − utilisation_i) + β_share·(−Δshare_i). Use p0 ≈ 0.5%/month in normal times. Joining: rival j joins with P ∝ overlap of j's customer base with i's. In a 3-firm market with full overlap, joining should be likely (≈ 0.7). Exit from the war is a hazard rising with cumulative cash burn (war duration median a few months). This is a design assumption, since Busse's durations were not retrieved.
- **Turning one firm's outcome into a rival opportunity or threat.** When an event hits firm i (distress, disruption, AD duty, customer loss), generate conditional events for rivals j:
  - (a) "Customer poaching opportunity": churned customers redistribute by CES choice probabilities. This happens automatically if customer base is a stock.
  - (b) "Predation opportunity": P(j cuts price | i distressed) rises with j's cash advantage. This is a deep-pocket logic, consistent with Busse's mirror result that weak firms *start* wars; the evidence is indirect.
  - (c) "Capacity acquisition": distressed i sells capacity at a discount, and j's buy probability rises with j's cash.
  - (d) "Contagion threat": a credit shock at i raises the lending spread for j via a Hawkes-style kick (section 5).
  - Log each conditional event with parent_event_id for auditability.
- **Multimarket contact.** With one export market there is little MMC. If the simulation has several segments (EU home, US export, aftermarket), add a conduct parameter or a lower response threshold. Higher contact produces softer responses (smaller matched cuts) and markups about 3–8% above Bertrand in high-contact pairs.

### Gaps
- Exact response percentages and mean lags by action type in Chen & MacMillan (1992), Smith, Grimm, Gannon & Chen (1991) and Chen & Miller (1994) were not retrieved. Only directions are cited. From memory, the airline datasets show tactical (price) actions drawing responses far more often and within days to weeks, against months for strategic actions **[unverified]**.
- Busse (2002) coefficient magnitudes and price-war durations were not retrieved.
- Gimeno & Woo (multimarket contact in airlines) was not retrieved.
- All action-response evidence is from airlines (high-frequency, posted prices). Transfer to industrial equipment, with quoted or negotiated prices and long lead times, is an inference: response lags should be longer.

---

## 5. Self-exciting / clustered events (Hawkes processes, contagion)

### Takeaway
Self-exciting intensities are established in credit risk. Azizpour, Giesecke & Schwenkler (JFE 2018) find that US corporate default clustering is not fully explained by observable or latent common factors, and that contagion is a significant source. Hawkes-type models of business events beyond defaults (competitive moves, trade remedies) are rare. TTB retaliation offers a related, discrete example of trade measures triggering more trade measures.

### Cited Findings
- Azizpour, Giesecke & Schwenkler (2018, JFE 129(1):154–183): U.S. corporate default clustering is not fully explained by exposure to observable and latent systematic factors. Contagion, where one default directly affects others, is a significant source of clustering, and the clustering left after contagion and systematic factors is negligible — [Azizpour, Giesecke & Schwenkler, "Exploring the sources of default clustering", JFE](https://econpapers.repec.org/RePEc:eee:jfinec:v:129:y:2018:i:1:p:154-183)
- Further self-exciting/contagion credit models: [Default clustering in large portfolios (arXiv 1104.1773)](https://arxiv.org/pdf/1104.1773); [Multi-dimensional self-exciting NBD process and default portfolios (arXiv 2205.14146)](https://arxiv.org/pdf/2205.14146); [Contagion process with self-exciting jumps in credit risk (arXiv 2202.12946)](https://arxiv.org/pdf/2202.12946)
- Trade-measure contagion: partner TTBs raise domestic TTBs (+1% per s.d.), with about 10% of TTBs retaliatory — [CEPR DP17853](https://repec.cepr.org/repec/cpr/ceprdp/DP17853.pdf)

### Inferences
- **Discrete monthly Hawkes implementation.** λ_k,t = μ_k(state_t) + Σ_{events e of type m at s<t} α_{k←m}·exp(−(t−s)/τ_{k←m}), and p_k,t = 1 − exp(−λ_k,t).
  - μ_k(state) is the logit/state-dependent baseline from sections 1–4.
  - The excitation matrix α is small and auditable, e.g.:
    - Price cut → rival price cut: α ≈ 0.3–0.6, τ ≈ 1–2 months.
    - Distress at i → price war: α ≈ 0.1, τ ≈ 3 months.
    - Disruption → customer loss: α ≈ 0.05–0.1, τ ≈ 3–6 months.
    - US tariff hike → EU counter-measure: α ≈ 0.2, τ ≈ 3 months.
    - AD petition → further petitions on related products: α ≈ 0.1, τ ≈ 6 months.
  - All α values are design assumptions; only the existence of contagion (defaults) and retaliation (TTBs) is evidenced.
  - Stability requires the spectral radius of the branching matrix (α·τ summed) to be below 1. Check this explicitly to avoid explosive cascades.
- For auditability, log each event's baseline share and each parent's excitation contribution. Every event can then be decomposed into "own state" and "triggered by event X".

### Gaps
- I found no peer-reviewed application of Hawkes processes to competitive action-response sequences between firms or to anti-dumping filings. The approach is credible as a modelling device, but its parameters must be set by design or calibrated to simulated plausibility. Flag this as thin evidence.
- Magnitudes of the contagion excitation (jump sizes and decay) in Azizpour et al. were not retrieved.
