# Cash/liquidity as a firm state variable, and how many state variables firm simulations carry

Scope: (A) cash/financing constraints in firm and IO models, with the evidence on investment and pricing under liquidity constraints; (B) curse of dimensionality and parsimony in dynamic oligopoly state spaces, plus the stocks that agent-based models, business simulation games and LLM-agent market papers actually carry. Claims were checked against abstracts or full text where marked. Paraphrases come from abstract pages (IDEAS/RePEc, NBER) unless a full text is named.

## (A1) Does investment depend on internal funds? (FHP 1988 vs. Kaplan–Zingales 1997, plus structural follow-ups)

### Takeaway
Investment is correlated with internal cash flow, and the correlation is larger in firms likely to face costly external finance (FHP). But the *size* of that sensitivity does not reliably measure how constrained a firm is (KZ). Structural work puts a price on external finance: equity flotation costs of roughly 5–11% at the margin, and bankruptcy costs of about 8–15% of capital. "Cash matters for investment" is well supported. A specific functional form is a modelling choice.

### Cited Findings
- Fazzari, Hubbard & Petersen, "Financing Constraints and Corporate Investment" (NBER WP 2387, 1987; *BPEA* 1988:1, pp. 141–195/206). They start from a "financing hierarchy" in which internal funds cost less than external funds. They compare fast-growing firms that pay no dividends with mature dividend payers, using panel data on U.S. manufacturing. Investment is more sensitive to cash flow in the firms most likely to face external-finance constraints, and q stays high for long periods at non-dividend payers. — [NBER w2387](https://www.nber.org/papers/w2387); [Brookings BPEA page](https://www.brookings.edu/bpea-articles/financing-constraints-and-corporate-investment/)
- Kaplan & Zingales (1997, *QJE* 112(1):169–215) re-examine FHP's low-dividend firms that showed high sensitivities. They find that "firms that appear less financially constrained exhibit significantly greater sensitivities". The pattern holds over the whole period, in subperiods and in individual years. Their conclusion: higher sensitivity cannot be read as tighter constraints, and this "call[s] into question the interpretation of most previous research that uses this methodology." — [IDEAS/RePEc](https://ideas.repec.org/a/oup/qjecon/v112y1997i1p169-215..html); follow-up [NBER w7659 "Investment-Cash Flow Sensitivities are not Valid Measures of Financing Constraints"](https://www.nber.org/papers/w7659)
- Hennessy & Whited (2007, *J. Finance* 62(4):1705–1745), "How Costly Is External Financing?" Their dynamic model makes investment, payouts, leverage and default all endogenous, with corporate taxes, costly bankruptcy and linear-quadratic equity flotation costs, and they estimate it by simulated method of moments. Estimated marginal flotation costs start at about 5.0% for large firms and 10.7% for small firms. Bankruptcy costs are about 8.4% and 15.1% of capital. In simulated data, many common constraint proxies *fall* as financing costs rise. — [IDEAS/RePEc](https://ideas.repec.org/a/bla/jfinan/v62y2007i4p1705-1745.html)
- Riddick & Whited (2009, *J. Finance* 64(4):1729–1766), "The Corporate Propensity to Save". Optimal cash holdings come from trading off taxes on interest income against the cost of external finance. Controlling for q, saving and cash flow are *negatively* related: firms run down cash to invest after positive cash-flow shocks and rebuild it after negative ones. Income uncertainty matters more for saving than external-finance constraints do. (Note: the task called this paper "cash holdings"; its actual title is "The Corporate Propensity to Save".) — [IDEAS/RePEc](https://ideas.repec.org/a/bla/jfinan/v64y2009i4p1729-1766.html)

### Inferences
- In the simulation, the cleanest mechanism with empirical backing is a **cost wedge on external funds**: spending beyond cash on hand costs more, as with Hennessy–Whited flotation costs or Capsim's emergency-loan penalty. Using cash-flow sensitivity as a calibration target would be shaky (KZ).
- A hard "no cash, no investment" rule is a modelling simplification. Real firms can borrow at a premium.

### Gaps
- I did not read the full FHP text for coefficient sizes. Only the abstract-level claims were verified.

## (A2) Liquidity, predation and pricing: the "long purse" and evidence that constrained firms raise prices

### Takeaway
Two mechanisms are well established. (1) Predation: a rival with a deeper purse, or a rival who knows its target's finance can be cut off, has an incentive to push that target's performance down (Telser 1966; Bolton–Scharfstein 1990). (2) Liquidity-constrained firms **raise** prices, giving up future market share to raise current cash. Chevalier–Scharfstein 1996 show this for supermarkets in recessions. Gilchrist–Schoenle–Sim–Zakrajšek 2017 show it for U.S. firms in 2008, using producer-price micro data.

### Cited Findings
- Telser, "Cutthroat Competition and the Long Purse," *Journal of Law and Economics* 9 (Oct 1966), starting p. 259. This is the classic "long purse" / deep-pocket predation reference. I verified the citation only; no abstract or full text was available. — [Chicago Unbound](https://chicagounbound.uchicago.edu/jle/vol9/iss1/15)
- Bolton & Scharfstein (1990, *AER* 80(1):93–106), "A Theory of Predation Based on Agency Problems in Financial Contracting". "By committing to terminate funding if a firm's performance is poor, investors can mitigate managerial incentive problems." Those constraints "encourage rivals to ensure that a firm's performance is poor". The optimal contract balances deterring predation, by loosening the constraint, against worse incentive problems. — [IDEAS/RePEc](https://ideas.repec.org/a/aea/aecrev/v80y1990i1p93-106.html)
- Chevalier (1995, *AER* 85(3):415–435), "Capital Structure and Product-Market Competition: Empirical Evidence from the Supermarket Industry". An LBO announcement raises the market value of the LBO chain's local rivals. Rival chains were more likely to enter and expand in local markets where many incumbents had done LBOs. Her conclusion: higher leverage in the late 1980s *softened* competition. (Caution: this abstract is about leverage, rival value and entry. It is not a direct price-level finding. The price evidence is in Chevalier's companion 1995 *J. Finance* paper, which I did not verify.) — [IDEAS/RePEc](https://ideas.repec.org/a/aea/aecrev/v85y1995i3p415-35.html)
- Chevalier & Scharfstein (1996, *AER* 86(4):703–725), "Capital-Market Imperfections and Countercyclical Markups". Markups are countercyclical because "liquidity-constrained firms boost short-run profits by raising prices to cut their investments in market share." In regional and national recessions, more financially constrained supermarket chains raised prices relative to less constrained chains. — [IDEAS/RePEc](https://ideas.repec.org/a/aea/aecrev/v86y1996i4p703-25.html); [NBER w4614](https://www.nber.org/papers/w4614)
- Gilchrist, Schoenle, Sim & Zakrajšek (2017, *AER* 107(3):785–823; NBER w22827), "Inflation Dynamics During the Financial Crisis". "liquidity constrained firms increased prices in 2008, while their unconstrained counterparts cut prices." "Financial distortions create an incentive for firms to raise prices in response to adverse financial or demand shocks." The mechanism is that firms protect internal liquidity and avoid external finance, which makes markups more countercyclical. — [NBER w22827](https://www.nber.org/papers/w22827)

### Inferences
- **Directly relevant to a Bertrand price game.** Theory and evidence give a sign to aim for: a low-cash firm in this setup should lean toward higher prices and less spending on market share, and a cash-rich rival is a credible predation threat. The judge can use this as context. The Nash price game itself is static and has no cash term, so the effect has to enter through the judge/decision layer or through investment feasibility. Otherwise it simply will not happen.
- The underlying "customer-market" logic (low price as investment in future share) needs some persistent demand stock, such as appeal or customer base, so that a price cut today pays off later. In the six-input design that stock is product appeal.

### Gaps
- I did not verify the size of the price effects in either paper.

## (A3) Cash law of motion and ways to impose the budget constraint

### Takeaway
Cash is an accounting stock, not a depreciating asset: cash' = cash + operating profit − investment − payouts + net new borrowing/equity (− interest). Published models impose it through (i) a borrowing cap, (ii) a premium or flotation cost on external funds, and (iii) exit when net worth goes negative. Which one to use is a modelling choice.

### Cited Findings
- K+S agent-based model (Dosi, Fagiolo & Roventini, LEM WP 2008/21, "Schumpeter Meeting Keynes"). Liquid assets follow NW_j(t) = NW_j(t−1) + Π_j(t) − cI_j(t), where cI is internal funds spent on investment. Profit is Π_j = S_j − c_jQ_j − r·Deb_j, so interest on debt is netted out. Firms pay for production from liquid assets first and borrow the rest at rate r, up to a maximum debt/sales ratio Λ. Investment draws on leftover liquid assets, then leftover borrowing capacity. If funds fall short, expansion comes before replacing old machines. Firms with "(quasi) zero market shares or negative net assets die" and are replaced by entrants, which start with a random 10–90% of the incumbents' average capital and liquid assets. — [LEM WP 2008-21 (full text)](https://www.lem.sssup.it/WPLem/files/2008-21.pdf)
- Hennessy–Whited impose the constraint through equity flotation costs, endogenous default and bankruptcy costs. — [IDEAS/RePEc](https://ideas.repec.org/a/bla/jfinan/v62y2007i4p1705-1745.html)
- Capsim/Capstone (business simulation game) has a soft constraint. When cash runs out, "Big Al gives you a loan exactly equal to the shortfall". The firm pays a year of current-debt interest plus a 7.5% penalty, and "Emergency loans depress stock prices, even when you are profitable." — [Capstone guide PDF](https://ww2.capsim.com/PDF/Capstone_English.pdf)
- Riddick–Whited: in their model, interest income on cash is taxed, which is one reason firms do not hold unlimited cash. — [IDEAS/RePEc](https://ideas.repec.org/a/bla/jfinan/v64y2009i4p1729-1766.html)

### Inferences
- **Depreciation:** none of the sources depreciates cash. The only adjustments are interest earned or paid, plus taxes on interest income in Riddick–Whited. If the simulation adds a carrying cost, that is a choice made for gameplay.
- Menu of options for this simulation, roughly from softest to hardest:
  1. **Emergency loan with penalty** (Capsim style): the shortfall is covered automatically and an interest premium is charged.
  2. **External-finance premium:** each unit of spending beyond cash costs (1+λ), with λ around 0.05–0.11 if anchored to Hennessy–Whited flotation costs (a loose analogy).
  3. **Borrowing cap:** debt ≤ Λ × sales (K+S).
  4. **Exit/bankruptcy** when cash or net worth goes below zero (K+S).
- In the six-input setup, cash would not be a seventh input to the price game. It would act as a gate on investment proposals and as context for the judge/decision model, which fits the task framing. Note that K+S also counts *production* costs against liquid assets. A per-period fixed cost (input 5) can therefore drain cash and trigger exit, which is the "long purse" setting.

### Gaps
- I did not find a standard dynamic-oligopoly (Ericson–Pakes-type) model in which cash is the firm state alongside a quality stock. See B1: this is likely because it adds a dimension.

## (B1) Curse of dimensionality and parsimony in Markov-perfect dynamic oligopoly

### Takeaway
Applied Ericson–Pakes-style models usually give each firm **one** discrete state variable, typically quality, capacity or productivity, that moves up with stochastic investment success and down with depreciation shocks. The computational burden grows exponentially in the total number of state coordinates. That is why the literature developed symmetry/anonymity reductions, stochastic algorithms, continuous-time formulations and oblivious-equilibrium approximations.

### Cited Findings
- Ericson & Pakes (1995, *REStud* 62(1):53–82) present a model of firm and industry dynamics with entry, exit and firm-specific uncertainty from investment in research and exploration. Firms' optimal policies, including exit, aggregate into a "Markov-perfect industry equilibrium" that they prove is ergodic. — [IDEAS/RePEc](https://ideas.repec.org/a/oup/restud/v62y1995i1p53-82..html)
- Doraszelski & Pakes (2007), "A Framework for Applied Dynamic Analysis in IO," *Handbook of IO* vol. 3, ch. 30, pp. 1887–1966 (earlier version: Pakes 2000, NBER WP 8024). The chapter reviews the EP framework and its computation: iterative algorithms, what drives the computational burden, equilibrium selection, ways to cut computation, and applications. I verified the abstract only. — [IDEAS/RePEc](https://ideas.repec.org/h/eee/indchp/3-30.html)
- Doraszelski & Judd, "Avoiding the Curse of Dimensionality in Dynamic Stochastic Games" (NBER TWP 304, full text read):
  - A typical EP-style application lets firms differ in "either their production capacity or their product quality", i.e. one coordinate each.
  - Their example law of motion is ω'_i = ω_i + τ_i − η, with investment success τ ∈ {0,1} and an industry depreciation shock η ∈ {0,1}.
  - Computing expectations over K successor states per player takes K^N terms in discrete time, but only (K−1)N in continuous time.
  - With N = 14 state variables, one discrete-time iteration takes over 84 hours versus 4.27 seconds in continuous time. Solving the 14-firm model would take over a year in discrete time versus about 20 minutes.
  - Symmetry/anonymity cuts the state count from M^N to (N+M−1)!/(N!(M−1)!).
  - The paper notes that what matters is the total number of coordinates. With D coordinates per firm the discrete burden scales like K^{ND}.
  — [NBER t0304](https://www.nber.org/papers/t0304.pdf)
- Pakes & McGuire (2001, *Econometrica* 69(5):1261–1281) propose a stochastic algorithm that avoids computing the continuation-value integral, averaging past outcomes instead. It updates only one state per iteration, at states visited by random draws, and reports large speed and memory gains. — [IDEAS/RePEc](https://ideas.repec.org/a/ecm/emetrp/v69y2001i5p1261-81.html)
- Weintraub, Benkard & Van Roy (2008, *Econometrica* 76(6):1375–1411) introduce "oblivious equilibrium". Each firm conditions on its own state and the *long-run average* industry state rather than rivals' current states. In large markets with a light-tailed state distribution it closely approximates MPE. — [IDEAS/RePEc](https://ideas.repec.org/a/ecm/emetrp/v76y2008i6p1375-1411.html)

### Inferences
- The simulation does not solve for MPE: the LLM agents are not optimizing value functions. The curse of dimensionality therefore does **not** bind computationally. What carries over is the interpretability and identification argument. Each extra stock is something the judge and agents have to track and reason about. Each one also creates more channels through which outcomes can drift or contradict each other. The parsimony norm in IO (one stock per firm, plus entry and exit) is a sensible anchor, but here it is a design argument, not a computational necessity.
- The EP template maps neatly onto "stocks map into inputs". A quality stock with stochastic up/down moves maps to appeal; a capacity stock maps to capacity.

### Gaps
- I did not read the Doraszelski–Pakes handbook full text (paywalled), so its exact wording on typical state choices is not quoted. The "one coordinate per firm" claim is sourced to Doraszelski & Judd's description of EP applications.

## (B2) What stocks do agent-based firm models, business games and LLM-agent market papers carry?

### Takeaway
Richer simulations carry more stocks than IO models. K+S carries capital vintages, inventories, liquid assets, debt, market share and technology. Capsim carries cash, capacity, automation, inventory, product attributes/age, awareness (decays a third a year), accessibility, debt and equity. LLM-agent pricing papers mostly carry **no economic stock at all**: only price and profit history plus the agent's own notes.

### Cited Findings
- **K+S (Dosi, Fagiolo, Roventini):**
  - Consumption-good firms carry capital stock as a set of machine vintages, inventories N_j (desired level = ι × expected demand), adaptive demand expectations, liquid assets NW_j, debt Deb_j, unit cost/productivity, markup, market share f_j (quasi-replicator dynamics) and unfilled demand.
  - Capital-good firms carry technology (A_i, B_i), an R&D budget set as a fraction of past sales, and a client base. The paper does not give them an explicit net-worth balance, although the exit rule mentions negative net assets for both sectors.
  — [LEM WP 2008-21](https://www.lem.sssup.it/WPLem/files/2008-21.pdf)
- **Capsim/Capstone:**
  - Plant capacity and automation persist; changes take a year to take effect, and plant depreciates straight-line over 15 years.
  - Unsold inventory carries over.
  - Product age keeps increasing, and repositioning halves it.
  - Awareness decays: "a third of those who knew about a sensor forget about it" each year.
  - Accessibility persists and loses a third a year if the sales budget is zero.
  - Debt is one-year notes and ten-year bonds; equity is shares plus retained earnings.
  - Cash carries over, with the emergency loan described in A3.
  — [Capstone guide PDF](https://ww2.capsim.com/PDF/Capstone_English.pdf)
- **Fish, Gonczarowski & Shorrer, "Algorithmic Collusion by Large Language Models"** (arXiv 2404.00806):
  - Market: repeated logit-demand Bertrand pricing following Calvano et al., with monopoly and duopoly runs of 300 periods.
  - Each prompt contains the firm's marginal cost, a price ceiling, the last 100 periods of own quantity, own profit and all firms' prices, and the agent's own "plans and insights" from the previous period.
  - That text is the only carried-over state: "LLM calls are independent computations with no persistent memory between them."
  - No cash, capital or inventory is tracked.
  — [arXiv HTML v3](https://arxiv.org/html/2404.00806v3)
- **CompeteAI** (Zhao et al., ICML 2024, arXiv 2310.17512):
  - Two LLM restaurant agents get "a certain number of starting funds" (amount not stated in the text I read) and face daily housing and facilities costs.
  - They see "daybooks recording the history of income, expenses, and customer flow", rival information and comments, and keep a memory summary.
  - Their actions cover menu, chefs (salary feeds dish quality) and ads.
  - No bankruptcy rule is described. The run lasts 15 days or ends if one restaurant quits.
  — [arXiv HTML v2](https://arxiv.org/html/2310.17512v2)
- **EconAgent** (Li et al., ACL 2024, arXiv 2310.10436):
  - Only households are LLM agents. They carry savings (earning interest), wage and a profile.
  - Firms are not simulated: "we leave the simulation of firms as future work".
  - Prices and wages follow rule-based updates driven by supply/demand imbalance.
  — [arXiv HTML v4](https://arxiv.org/html/2310.10436v4)

### Inferences
- **Cash + one or two real stocks is a defensible middle ground.** It carries much more than the LLM-collusion papers (nothing) and much less than Capsim or K+S (8+ stocks). CompeteAI's starting funds plus daily fixed costs are the nearest LLM precedent to cash with a per-period fixed cost.
- **Decay rules are a precedent for appeal/brand.** Capsim's one-third annual awareness decay is a concrete gameplay precedent for a depreciating appeal stock. The EP depreciation shock η is the IO analogue. Cash, by contrast, does not decay.
- **Inventory:** both K+S and Capsim carry inventory, but mainly because production happens before demand is known. In a static Bertrand game that clears at Nash prices with capacity as an input, inventory adds little. Leaving it out is reasonable; this is a judgment, not a sourced finding.

### Gaps
- Not verified in this pass: Nelson & Winter (1982), Chang & Harrington (2006, *Handbook of Computational Economics* vol. 2), and Markstrat's state variables. I make no claims about them.
- I did not check whether later versions of the LLM papers, or other 2025–26 LLM firm simulations, add cash or bankruptcy.
