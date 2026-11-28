# Persistent story assets and state-dependent move prices (monthly Bertrand-CES strategy sim; EU dosing-pump/separator maker under US tariffs)

Conventions used below. Time step t = 1 month. Annual rate r_a converts to monthly retention rho_m = (1 - r_a)^(1/12). Example: 40%/yr depreciation gives rho_m = 0.958. 50%/yr gives 0.944. 97% loss/yr (Liberty ships) gives about 0.75. Every mechanism is written as (state variable, law of motion, mapping into the firm inputs {c, appeal a, capacity K, access A, fixed cost F, wildcard}). For auditability, each mechanism should be a pure function with a parameter record that carries `source`, `estimate`, `range`, `confidence` and `monthly_conversion` fields, plus an event log entry for every stochastic draw (seed, p, outcome).

Evidence status: items marked [V] were verified in sources fetched this session. Items marked [R] are my recollection of the cited paper and were NOT re-verified this session. The report writer should treat [R] values as provisional.

## Q1. Story assets: alliances, patents, litigation, reputation/recall shocks, key contracts/certifications

### Takeaway
Alliances are coin flips by default. Without a dedicated alliance function about 50% succeed; with one, about 63% [V]. Patent value is extremely skewed: the mean is over 3M EUR, the median about a tenth of that, the mode a few thousand EUR [V]. Litigation is rare per patent (about 1.9% of patents are ever sued on), and about 95% of suits settle [V]. Being sued as an alleged infringer is a hazard that scales with R&D: about 0.19 suits per firm-year, about 2.5 per $bn of R&D [V]. Filing a patent suit destroys 2-3% of combined plaintiff-plus-defendant market value [V]. Recalls hit the recalled category hard (about -30% sales) and spill over to similar products of non-recalling rivals (about -25%) [V]. Durations and decay rates are the thinnest part of the evidence.

### Cited Findings
**(a) Alliances**
- Firms with a dedicated alliance function earned an average abnormal stock return of 1.35% on alliance announcements, and 63% of their alliances were reported successful long-term. Firms without one earned 0.18%, with a 50% success rate (Kale, Dyer & Singh 2002, SMJ) [V] — [BYU ScholarsArchive abstract](https://scholarsarchive.byu.edu/facpub/9229)
- Related management-practice summary of the same research — [MIT Sloan Management Review, "How To Make Strategic Alliances Work"](https://sloanreview.mit.edu/?p=3174)
- Alliance portfolios and new product development in biotech (Rothaermel & Deeds; Rothaermel 2005 AMJ PDF), for alliance-to-innovation links [found, numbers not extracted] — [Rothaermel AMJ PDF](https://www.scheller.gatech.edu/directory/research/strategy-innovation/rothaermel/pdf/05amj.pdf)

**(b) Patents**
- PatVal-EU (Gambardella, Harhoff & Verspagen 2008) [V]: the mean value of a European patent is above 3 million euros (a lower bound), the median is about one-tenth of the mean, and the mode is "a few thousand euros". The distribution is highly skewed. — [CEPR DP6848](https://www.cepr.org/publications/dp6848); [PatVal final report](https://www.lem.sssup.it/projects/resfiles/Patval_Final_Report_July_2005FINAL.pdf)
- Lanjouw & Schankerman (US patents, 1978-95 cohorts) [V]:
  - Suits per 1,000 patents: 19.0 overall, 16.9 in mechanical, 11.8 in chemicals, 15.4 in electronics, 22.2 in drugs, 25.6 in computers, 27.9 in biotech.
  - By owner type: domestic unlisted firms 46.0, individuals 35.2, domestic listed firms 10.4, foreign firms 4.2.
  - Litigation probability falls with portfolio size: 1.71% for 0-10 patents, 1.20% for 11-100, 0.52% for 101-200, 0.26% for more than 900.
  - About 95% of suits settle after filing, and about 80% of settlements come before the pretrial hearing.
  - More valuable patents (more claims and citations) are more likely to be litigated.
  - Source: [National Academies, Patents in the Knowledge-Based Economy, ch. 7](https://www.nationalacademies.org/read/10770/chapter/7)
- Foreign owners face a much lower litigation rate (4.2 per 1,000) [V], which matters for an EU firm holding US patents. Same source as above.

**(c) Litigation**
- Bessen & Meurer (patent suits, US firms) [V]:
  - Event studies put the loss in joint plaintiff-plus-defendant market value at about 2-3% when a suit is filed.
  - Expected suits per firm-year as alleged infringer: 0.185 on average (0.116 in 1987, 0.256 in 1999). That is about 2.5 suits per $bn of R&D.
  - Small firms (under 500 employees): 0.064 suits per year, but 12.3 per $bn of R&D. Large firms: 0.254 per year, 2.2 per $bn of R&D.
  - Elasticity of suit hazard with respect to R&D per employee: about 0.25-0.26.
  - The paper does not report legal costs.
  - Source: [Bessen & Meurer, ZEW conference paper](https://www.zew.de/fileadmin/FTP/veranstaltungen/inno_patenting_conf/BessenMeurer.PDF)
- Bhagat, Brickley & Coles (1994, JFE), "The shareholder wealth implications of corporate lawsuits": found, but numbers not extracted this session. — [CU Boulder record](https://vivo.colorado.edu/display/pubid_23405)
- Patent-litigation trends — [Hall & Ziedonis 2007 AEA](https://eml.berkeley.edu/~bhhall/papers/HallZiedonis07_PatentLitigation_AEA.pdf); [Lanjouw & Schankerman, NBER w8656](https://www.nber.org/papers/w8656)

**(d) Reputation, recall and scandal shocks**
- 2007 toy recalls (Freedman, Kearney & Lederman 2012, REStat) [V]:
  - Christmas-2007 sales of the recalled product categories fell about 30% relative to the same manufacturer's other toys.
  - Sufficiently dissimilar toys from the same maker were not hurt.
  - Toy sales of firms with no recalls fell about 25% versus 2005, which is an industry spillover.
  - Stock index from May to December 2007: recall-facing toy firms -25.6%, non-recall toy firms -7.6%.
  - Sources: [NBER Digest summary](https://www.nber.org/index%2Ephp/digest/dec09/consumer-response-2007-toy-recalls); [NBER w15183](https://www.nber.org/papers/w15183)
- Jarrell & Peltzman (1985, JPE) on drug and auto recalls: located, numbers not extracted — [EconPapers](https://econpapers.repec.org/RePEc:ucp:jpolec:v:93:y:1985:i:3:p:512-36)
- Medical-device recall financial consequences (Thirumalai & Sinha 2011, Management Science): located, numbers not extracted. This is the most B2B-like recall setting found. — [INFORMS](https://pubsonline.informs.org/doi/references/10.1287/mnsc.1100.1267)

**(e) Key customer contracts and certifications**
- No sources found this session (see Gaps).

### Inferences
- Alliance module:
  - Draw success at formation with `p_success = 0.50`, rising to 0.63 if the firm has invested in an "alliance capability" asset [V].
  - On success, the alliance supplies a persistent bonus to market access (A) or cost (c), plus an R&D hazard multiplier. On failure, the firm pays a sunk cost and the bonus is zero.
  - I found no verified magnitude for the cost or access benefit of a successful alliance. Treat it as a design parameter, for example a 2-5% cost reduction or +10-20% of access weight in the partner's region. For an EU firm facing US tariffs, a US distribution or assembly partner is the natural "access" alliance.
  - The announcement stock effect (+0.2% to +1.35%) is small. It is useful only if the sim reports firm value.
  - Alliance dissolution hazard: [R] common figures say 30-70% of alliances fail, and many end within about 5 years. If used, a monthly dissolution hazard of about 1% (roughly 11%/yr, about 45% over 5 years) is consistent with the "about half fail" folklore.
- Patent module:
  - Draw each patent's value from a lognormal with median ≈ 0.1 × mean. If mean/median = 10, then exp(σ²/2) = 10, so σ ≈ 2.15. That σ is my derivation from [V] numbers.
  - The mode of "a few thousand euros" implies most patents do nothing. Model a patent as rarely moving rivals' costs. Instead, a patent raises a rival's cost of matching the firm's appeal (an imitation-cost wedge), with a heavy-tailed effect size.
  - Patent term: up to 20 years. Effective value decays through obsolescence. [R] Pakes & Schankerman put patent-value depreciation at about 25%/yr, which gives monthly retention ≈ 0.976.
- Litigation module, as a Poisson hazard:
  - Monthly suit hazard as alleged infringer: λ_m = (2.5 / $bn R&D per yr) × R&D_annual / 12. Apply a scale elasticity of about 0.25 on R&D intensity [V].
  - Example: a mid-size machinery firm with €40M of R&D gives about 0.1 suits/yr, or λ_m ≈ 0.008.
  - Outcome on filing: P(settle) = 0.95 [V].
  - Value shock: split the joint 2-3% value loss, mostly onto the defendant (the split is unverified).
  - Settlement cost: a design parameter, for example 1-3 months of the disputed product's margin.
  - Mechanical patents, at 16.9 suits per 1,000, sit near the overall average. That makes them reasonable for pumps and separators.
- Recall/reputation module:
  - The shock is a multiplicative hit to appeal in the affected category, about -30% in demand terms [V, B2C].
  - Spillover is about -25% to similar rival products if the shock is an industry-wide safety scare [V, B2C]. For an industrial firm, apply spillover only when the scandal is category-level, such as a contamination class. Do not apply it to firm-specific quality failures.
  - Recovery should be geometric: appeal_t = appeal_base × (1 - s × ρ^(t - t0)).
  - Decay rates were not verified this session. A plausible design default is a half-life of 6-12 months, i.e. ρ_m ≈ 0.89-0.94.
  - B2B buyers with qualification processes may react more slowly but more persistently, through vendor de-listing.
- Implementation pattern for all story assets:
  - Represent each asset as a record: `{type, owner, start_t, strength, decay_rho_m, effect_on: {c|a|K|A|F}, effect_size, hazard_params, source_ids}`.
  - The effective input is input_base × Π(1 + effect_i × strength_i,t), with strength_{t+1} = ρ_i × strength_t.
  - Log each asset's contribution to each input every month, so a price or share change can be decomposed and audited.

### Gaps
- Effect sizes of a successful alliance on unit cost, R&D success odds or market access: no peer-reviewed quantitative estimate retrieved. The Kale/Dyer/Singh numbers cover success and returns only.
- Bhagat, Brickley & Coles (1994) defendant/plaintiff abnormal returns by suit type: not extracted. [R] My recollection is that defendants lose about 1% on filing, with environmental and product-liability suits worse. Not verified.
- Litigation cost per case: the AIPLA survey is the usual source, not retrieved. Lanjouw & Schankerman give no dollar costs in the part read.
- Jarrell & Peltzman and Thirumalai & Sinha recall magnitudes: not extracted. [R] Jarrell & Peltzman found shareholder losses exceeding direct recall costs, and spillover losses for auto rivals.
- Reputation and recall decay rates (half-lives): no verified estimate. B2B evidence is very thin.
- Key customer contracts (lock-in, switching costs) and certifications (ISO 9001, ATEX, API 675 for dosing pumps, FDA/3-A for hygienic separators) and their effects on sales or win rates: not researched successfully. No sources.

## Q2. Learning curves (Wright's law), forgetting, spillovers

### Takeaway
Use Wright's law on a depreciating experience stock: c_t = c_0 × (E_t / E_0)^(-b), with E_{t+1} = λ × E_t + q_t. The progress ratio is PR = 2^(-b). It typically falls around 80%, with a wide firm-level spread, and Dutton & Thomas show firms can move it ("managerial opportunity"). Benkard (2000) shows experience depreciates and only partly transfers across product generations [V qualitatively]. Wright's and Moore's laws forecast about equally well across many technologies (Nagy et al. 2013).

### Cited Findings
- Dutton & Thomas (1984), "Treating progress functions as a managerial opportunity," AMR. A source record was located, but numbers were not fetched. — [Scilit record](https://scilit.com/publications/7382fed72addd59958ec898191ebaf97); [history of progress functions, Business History Review 1984](https://ideas.repec.org/a/cup/buhirw/v58y1984i02p204-233_05.html)
- Benkard (2000, AER), Lockheed L-1011 [V qualitative]:
  - The data reject the simple cumulative-output learning model.
  - They strongly support "organizational forgetting": experience depreciates over time.
  - Some, but not all, experience carries over to the next aircraft generation.
  - Sources: [NBER w7127](https://www.nber.org/papers/w7127); [AER record](https://ideas.repec.org/a/aea/aecrev/v90y2000i4p1034-1054.html)
- Nagy, Farmer, Bui & Trancik (2013, PLoS ONE) test Wright, Moore, Goddard, Sinclair-Klepper-Cohen and Nordhaus forms on a large historical cost database. Wright's and Moore's laws perform similarly and best. — [arXiv 1207.1463](https://arxiv.org/abs/1207.1463); [MIT PDF](https://web.mit.edu/mitssrc/nsf/papers/Nagy_Farmer_Bui_Trancik_2013.pdf). The numbers were not fetched because PMC was captcha-blocked.

### Inferences
- [R] Parameter values from the literature, not re-verified this session:
  - Dutton & Thomas: about 100 firm-level progress ratios, modal around 80-82%, range roughly 55% to above 100% (some firms show no learning).
  - Argote, Beckman & Epple (1990, Management Science) and Argote & Epple (1990, Science), Liberty-ship yards: monthly retention λ ≈ 0.75 to 0.85. Argote's well-known illustration says only about 3% of a knowledge stock remains after a year. They found limited spillovers across yards after a yard's start-up.
  - Benkard: learning rate ≈ 18% (PR ≈ 0.82). Annual depreciation of experience is roughly 40-60%, i.e. λ_m ≈ 0.94-0.96. Generation spillover is partial.
  - Lieberman (1984, RAND), chemicals: PR around 70-80% on cumulative output. Lieberman (1987) found intra-industry spillovers to be modest.
  - Nagy et al.: 62 technologies. Wright exponents vary widely, many in the 0.2-0.5 range.
  - Irwin & Klenow (1994, AER), semiconductors: learning rate about 20%, with spillovers within the same chip generation and from abroad about as large as domestic ones, and limited across generations.
- Recommended implementation for a "repeated move type" k, for example "lean programme", "line automation" or "US localisation sprint":
  - Price of the move: price_{k,t} = P_k0 × (1 + E_{k,t} / E_k*)^(-b_k), with E_{k,t+1} = λ × E_{k,t} + 1[move taken] + σ × Σ_rivals 1[rival took k].
  - Use the (1 + E/E*) form instead of E^(-b) so the first use is finite and the price is well defined at E = 0.
  - Defaults:
    - b = 0.32, so PR = 0.80, plausible for manufacturing cost per unit.
    - For "organisational" moves, PR = 0.85-0.90 (b ≈ 0.15-0.23).
    - λ_m = 0.95 (≈ 46%/yr depreciation), between the Benkard and Argote values.
    - Rival spillover σ = 0-0.3. Literature on intra-industry spillovers is mixed. Set σ at 0 for proprietary process moves and 0.2-0.3 for imitable public practice.
  - For marginal cost of production: c_t = c_floor + (c_0 - c_floor) × (E_t / E_0)^(-b). Use a floor so 15 years of monthly steps cannot drive cost toward zero.
- Audit rule: store E_k, λ, b, σ per firm and move. Each month, log price_k and its decomposition: base, own experience, rival spillover.

### Gaps
- None of the numerical progress ratios or forgetting rates above were re-verified this session ([R]). The fetch of the Benkard abstract gave no numbers, and PMC was blocked. Priority to verify: Benkard λ and learning rate, the Argote/Epple retention figure, the Dutton & Thomas histogram.
- No industry-specific progress ratios for pumps, separators or industrial machinery were found. The evidence base is aircraft, ships, chemicals, semiconductors and energy technologies.

## Q3. Crowding and congestion when rivals chase the same goal

### Takeaway
Research productivity in the US economy falls about 5.3% per year, so research effort must double about every 13 years to sustain growth [V]. This is the best-documented "ideas get harder to find" estimate and supports a rising price for repeated innovation moves. Within a period, rivals racing for the same prize should share a Poisson hazard (Loury-type). That creates both duplication (lower expected payoff per firm) and business stealing.

### Cited Findings
- Bloom, Jones, Van Reenen & Webb (2020, AER) [V]:
  - Aggregate US research productivity: -5.3%/yr. Effort must double every 13 years to keep growth constant.
  - Moore's law: -6.8%/yr. It is about 18x harder than in 1971.
  - Crop yields: -4% to -6%/yr. FDA drug approvals: -3.5%/yr. Heart-disease trials: -7.2%/yr. Cancer trials: -5.2%/yr.
  - Firms shifted toward "defensive" R&D. No firm-level numbers in the summary.
  - Sources: [NBER Digest](https://www.nber.org/index%2ephp/digest/nov17/bang-rd-buck-long-steady-decline); [NBER w23782](https://www.nber.org/papers/w23782)

### Inferences
- [R] Theory, not re-verified this session:
  - Loury (1979, QJE) models success as a Poisson hazard h(x) in R&D spend. With n racers the prize goes to the first success, and more rivals mean more aggregate overinvestment.
  - Dasgupta & Stiglitz (1980) show excess duplication in free-entry R&D.
  - Bloom, Schankerman & Van Reenen (2013, Econometrica) separate technology spillovers (positive, large) from product-market rivalry, or business stealing (negative on rivals' value). They find net social returns to R&D about twice private returns.
- Recommended functional forms:
  1. Rising difficulty, across time and within a firm: the success hazard for an R&D move is h_{i,t} = θ × x_{i,t}^α / (1 + Z_t)^β. Here Z_t is the cumulative number of successes on this "frontier" across all firms, α ≈ 0.5 (diminishing returns to spend), and β is calibrated so that hazard per € falls about 5%/yr at a steady state. A simpler option: a monthly drift factor of (1 - 0.053)^(1/12) ≈ 0.9955 on R&D productivity [V-based].
  2. Patent race within a month: each firm's success hazard is h_i. Probability that firm i wins first = h_i / Σh × (1 - e^(-Σh)). This reproduces duplication: two racers each get less than half the stand-alone odds of being first. It is auditable as one uniform draw per month.
  3. Crowded moves, for example two firms both chasing the same US OEM key account or the same scarce automation engineers: price_{k,t} = P_k0 × (1 + γ × N_{k,t}^-i), where N^-i is the number of rivals taking move k in the same or previous month. γ is a design parameter, for example 0.2-0.5. No peer-reviewed estimate of γ was found. Alternatively, use a Tullock contest for a single prize: P(win_i) = e_i^r / Σ e_j^r, with r ≈ 1.
- In Bertrand-CES, a successful appeal move by i already lowers rivals' shares endogenously, so business stealing is built in. Do not add a second explicit business-stealing penalty, or it will be double counted.

### Gaps
- No firm- or industry-level estimate of how a rival's simultaneous pursuit raises costs (for example, wage premia for scarce engineers, or bid-price erosion) was retrieved. γ is unsourced.
- The Bloom, Schankerman & Van Reenen magnitudes were not fetched.

## Q4. Diminishing returns to repeated moves within a firm

### Takeaway
Use concave, saturating response curves with carryover. Advertising and marketing effects are small and decay within months. Repeated cost-cutting should face a floor, or a declining remaining-gap rule. Evidence fetched this session is limited, and most numbers here are [R].

### Cited Findings
- Bloom et al.'s declining research productivity provides one verified basis for diminishing returns to repeated innovation effort (-5.3%/yr aggregate) — [NBER w23782](https://www.nber.org/papers/w23782)
- Lanjouw & Schankerman's portfolio-size gradient in litigation probability (1.71% for 0-10 patents down to 0.26% for more than 900) shows diminishing marginal exposure per added patent, i.e. a concave defensive benefit — [National Academies ch. 7](https://www.nationalacademies.org/read/10770/chapter/7)

### Inferences
- [R] Advertising meta-analyses:
  - Sethuraman, Tellis & Briesch (2011, JMR): mean short-term advertising elasticity ≈ 0.12, long-term ≈ 0.24, lower in recent decades and for mature or industrial goods.
  - Assmus, Farley & Lehmann (1984) report a carryover coefficient around 0.5 per quarter in many models. For monthly use, Clarke (1976) puts 90% of the effect as gone in about 3-9 months, i.e. ρ_m ≈ 0.6-0.8.
  - Sales-force elasticities are higher, about 0.3 (Albers et al. 2010 meta-analysis). That is more relevant for B2B equipment.
- Recommended forms:
  - Marketing or appeal stock (adstock-type): G_{t+1} = ρ × G_t + m_t. Appeal multiplier: a_t = a_0 × (1 + G_t / G*)^η, with η ≈ 0.1-0.25 for advertising and about 0.3 for sales force. Concavity comes from η < 1. If a hard ceiling is wanted, use a saturating alternative a_t = a_0 × [1 + s_max × (1 - e^(-G_t / G*))].
  - Successive cost-cutting: each move removes a fraction φ of the remaining gap to a technical floor. c_{t+1} = c_floor + (1 - φ) × (c_t - c_floor), with φ ≈ 0.1-0.3 per programme. Optionally raise the move price with the number of prior uses n: P = P_0 × (1 + n)^κ, κ ≈ 0.3-0.5. These are design values, not estimates.
  - Distinguish the two sources of repeated-move pricing. Learning (Q2) makes repeated execution of a move cheaper. Diminishing returns (Q4) makes each repetition worth less. Both can apply, and the net "price per unit effect" is P(E) / Δeffect(n). Expose both terms in the log so designers can see which dominates.

### Gaps
- None of the advertising or sales-force elasticities or carryover values above were fetched or verified this session.
- No B2B industrial-equipment estimates of marketing saturation, or of returns to successive cost-reduction programmes, were found.
