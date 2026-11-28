# Vireon US market simulation: spec

> **Archived.** Snapshot of the Claude Doc https://claude.ai/artifact/9N3xYpAYFEy7JqnJSLHGTc (spec v2, 2026-11-28). Superseded by [technical-spec.md](../technical-spec.md) and [economic-model-design.md](../economic-model-design.md): its LLM price-setting agents and the tariffed-twin / US-rival setup were dropped for the Bertrand-Nash price layer with LLM strategy moves.

## The simulation on one page

The simulation is a monthly price game between three suppliers in the US market for dosing pumps, process pumps and separators. Customers split their orders by relative price and switch suppliers slowly. It uses the standard model of price competition with differentiated products from industrial organisation and trade-policy research, calibrated to Vireon's data.

**This document specifies the base case only.** The first goal is a simulation that runs on its own from the first month of the test period (December 2025) and produces data like the real data. That means similar prices, volumes, margins and rival behaviour over 12 months, with no outside intervention beyond the actual tariff path. Strategic moves and shocks come later and are listed separately at the end, with their mechanisms still open.

### The structure in brief

1. **Players:** Vireon and an EU-made rival, which both pay the US tariff, and a US-made rival, which doesn't.
2. **Decisions:** each month, firms (LLM agents) set prices, and customers decide what to order.
3. **Demand:** customers shift orders to the relatively cheaper supplier, gradually over several months.
4. **Costs:** the tariff hits EU-made products only, so it changes who is cheaper.
5. **Feedback:** each firm sees its profit and its rivals' prices, then sets next month's prices.

|  | What | Source |
| --- | --- | --- |
| **Endogenous** (model works it out) | Prices, orders, shares, profits | Agents' decisions plus the rules in code |
| **Exogenous** (input) | Tariffs, market growth, tariff-end probability | Vireon data, then scenario paths |
| **Fixed parameters** | Costs, commission, how easily customers switch supplier, response speed | Vireon data, checked against literature (Appendix B) |

**Demand function:** the standard Armington (CES) model from trade economics, also used to measure the 2018 US tariffs ([Fajgelbaum et al. 2020](https://academic.oup.com/qje/article/135/1/1/5626442)). Its key number, how easily customers switch supplier (about 3), is backed by Vireon's margins, its 2025 sales drop and published estimates.

### 1. Players and their options

| Player | Who it represents | Decided by | Choice each month |
| --- | --- | --- | --- |
| Vireon | EU-made supplier, about 2% of the US market, sells through a distributor, pays the US import tariff | LLM leadership agent | US list price per product line (base price plus any surcharge) |
| EU importer rival | Another EU-made supplier with Vireon's cost structure and the same tariff | LLM agent, same prompt as Vireon | Its own list prices |
| US domestic rival | The local US makers combined, about 70% of the market | LLM agent, same playbook prompt, its own costs | Its own list prices |
| Customers | US water utilities and food processors | Code | How much to order, and from whom |
| Distributor (Harbor Ridge) | Vireon's US channel | Code, fixed terms | None: takes 23% of list, plus a 3% rebate if yearly volume grows |

In the base case, price is the only decision. No firm can build plants, change capacity, or enter or leave the market. The firm agents share one decision prompt and differ only in their cost position. That is how internal data stands in for rivals: they reason like us, but face their own costs and tariffs.

### 2. How the players interact each month

1. **Firms set prices; customers decide how much to buy.** Each firm agent sees its own last-month P&L, rivals' public list prices and the news, then posts its list prices. Quantities are not chosen: they follow from what customers order at those prices. This matches how made-to-order equipment is sold (price lists and quotes) and the levers Vireon actually used (surcharges of 8% and 12% in 2025).
2. **The market sets total demand.** The US market grows 5.5% a year. If every supplier raises prices together, the total shrinks only a little (market elasticity 0.5), because pumps are a small, necessary part of customers' plants.
3. **Customers split orders by relative price.** A supplier 10% dearer than the others gets about 25% fewer orders (substitution elasticity 3, checked against Vireon's data in Appendix B).
4. **Customers react with a delay.** A US deal takes about 5.5 months from first contact to signature, so a price change today mostly affects deals that close in the coming months. The model captures this by moving each month's orders only 20% of the way toward the new price-driven level. After a price rise, about half the eventual loss shows up within 3 months and nearly all within a year.
5. **Orders ship and each firm books its profit.** For every €100 of list price on an EU-made pump, the distributor takes €23 and the US tariff takes €15 (it is charged on list value), leaving €62 to cover the unit cost. A US-made pump keeps €77 because it pays no tariff. That gap is the tariff disadvantage the whole simulation is about.
6. **Results are posted** and the next month starts.

Three dynamics come out of this. A cost shock that hits only some suppliers moves share to the others. Rivals gain room to raise their own prices a little, since prices are strategic complements. And because customers move slowly, losses build over several months rather than at once.

### 3. The economics it rests on

| Element | Standard model or research | What it implies here |
| --- | --- | --- |
| Firms set prices, not quantities | Price competition with differentiated products (Bertrand-Nash), standard for branded, made-to-order goods and in tariff studies such as [Fajgelbaum et al. 2020](https://academic.oup.com/qje/article/135/1/1/5626442). Quantity competition (Cournot) fits when firms commit output or capacity first and goods are interchangeable ([Kreps and Scheinkman 1983](https://ideas.repec.org/a/rje/bellje/v14y1983iautumnp326-337.html)) | Each firm's margin is set by how easily customers switch away; for a small firm the margin is about 1 divided by the substitution elasticity |
| Substitution elasticity of 3 | About 2.5 to 3 for import goods ([Broda and Weinstein 2006](https://academic.oup.com/qje/article/121/2/541/1884025); Fajgelbaum et al.) | Matches Vireon's pre-tariff margins and its 2025 volume drop (Appendix B) |
| Low market elasticity | Derived demand for capital equipment | Industry-wide price rises cost little volume |
| Delayed customer response | Switching costs ([Klemperer 1995](https://academic.oup.com/restud/article/62/4/515/1566720)) and the observed sales cycle | Share responds over months, not instantly |
| How firms pass on costs | Firms pass on about 65% of their own cost increase and move about 35% with competitors' prices ([Amiti, Itskhoki and Konings 2019](https://academic.oup.com/restud/article/86/6/2356/5260868)) | The benchmark pricing rule for all firms; it predicts Vireon's 2025 surcharge at about 15% against the actual 12% |

### 4. How to read results: three runs

Code holds the world, the LLM agents hold behaviour, and data or scenarios hold the shocks. Every result is shown three ways so modelling choices can be told apart from agent behaviour:

1. **Mechanical:** nobody reacts and prices stay put. This is the raw effect of the shock.
2. **Economic benchmark:** every firm prices by the textbook best-response formula. The gap from run 1 is what the economic assumptions produce.
3. **LLM agents:** the same world, with agents deciding. The gap from run 2 is what agent behaviour adds.

### 5. Exogenous variables

| Variable | Source | What it affects |
| --- | --- | --- |
| US tariff on EU-made goods, per product line | Tariff schedule data (actual path) | Importers' costs only (Vireon and the EU rival) |
| Market growth | Data, 5.5% a year | Total demand |
| Tariff-end probability | Prediction-market series | What agents know; it does not move demand |
| USD/EUR rate | Held at the November 2026 value | Nothing in the base case; sensitivity only |

### 6. Left out for simplicity

Entry and exit of firms, rivals' capacity investment, FX movements, regulators as actors (tariffs come in as scenario paths), cash and financing, the Southeast Asia market, macroeconomic demand drivers, deal-by-deal tenders, staff turnover, and the link from equipment prices to service-contract renewals. Appendix E says what each would change.

### 7. Base-case test: does it reproduce the data?

1. **Calibrate** the fixed parameters on December 2024 to November 2025, the period that includes the 2025 pump tariff.
2. **Start** in December 2025, with every firm's prices, volumes and costs set to their November 2025 values. Agents see the history up to that point.
3. **Run 12 months** to November 2026 with only the actual tariff path as input. That path includes the separator tariff rising to 5% in August and 15% in November.
4. **Compare** the simulated series with the real ones: Vireon's units and list prices per product line, its margin, the local rivals' price index, win rate and lost-on-price share.

The base case passes if the agent firms behave like the real data. In practice that means Vireon keeps its pump surcharge roughly stable, volumes stay near about 320 pumps a month, and rivals raise prices modestly (about 2% in the real data).

### 8. Outside changes (later, kept separate)

These are imposed on the simulation from outside, one at a time, once the base case passes. How each is modelled is not decided yet.

- **Vireon's strategic moves:** hold list price, add a surcharge, grant price protection on booked orders, bring US final assembly forward.
- **Rival moves:** for example the EU rival building a US plant, or the US rival cutting prices.
- **Tariff shocks:** paths other than the actual one, such as tariffs ending in February 2027 or rising to 25%.
- **Customer and distributor events:** for example customers demanding price protection, or the distributor changing terms.

## Appendix A: Why not symmetric Cournot with identical copies

The obvious alternative is N identical copies of Vireon competing on quantity (Cournot), all paying the tariff. A pre-mortem shows why that design would fail, and what an economist would object to.

### Why it would give useless results

1. **It assumes away the question.** If every copy pays the tariff, nobody can lose share. In the data, after the 2025 pump tariff and the 12% surcharge, Vireon's monthly US dosing-pump units fell from about 395 to 320 (−19%). Its win rate fell from 53% to 37%, and losses blamed on price rose from about 13% to 45%. Local rivals raised prices only 3.5%.
2. **The answer is fixed before agents act.** With N = 4, a 30% margin and linear demand, the engine returns +8% price, −7% volume and flat revenue for any tariff. Agents only add noise.
3. **Leadership's options aren't choices in it.** The live decision is hold the price, surcharge, or move assembly. Cournot firms choose quantities, which no one at Vireon sets.
4. **Agent noise swamps differences between options.** Profit is flat near the optimum: a 12% and a 21% pump surcharge differ by about 2.5% in benchmark profit. LLM runs vary by up to 15% across seeds.
5. **Tuning prompts to 12 months of data hides causes.** A prompt tuner fitted to the series makes agent behaviour the modeller's choice, so results can't be traced to a layer.

### What an economics professor would object to

1. **Market versus firm elasticity.** Lerner = 1/(Nε) holds for symmetric Cournot with market elasticity ε. Vireon's margin reflects its *own* demand elasticity. With a 2% share, Cournot's Lerner = s/ε would imply a market elasticity of about 0.06, which is absurd. The margin comes from differentiation: brand, service, installed base.
2. **Common versus firm-specific cost shocks.** Cournot's N/(N+1) pass-through is for a shock that hits every firm. The tariff hits only EU-made goods. A firm-specific shock predicts share loss and a margin squeeze, while rivals gain room to raise prices a little ([Amiti, Itskhoki and Konings 2019](https://academic.oup.com/restud/article/86/6/2356/5260868)).
3. **The strategic variable.** Kreps-Scheinkman delivers Cournot only with homogeneous goods, binding capacity and efficient rationing. None holds for a 2% importer of differentiated equipment. Orders booked are a demand outcome, not a supply choice.
4. **Accounting margin versus economic markup.** The Lerner index uses marginal cost. Gross margin includes allocated overhead and differs by product line, so inferring elasticity from it is a stated assumption ([Fisher and McGowan 1983](https://www.jstor.org/stable/1802237)).
5. **Circular conduct.** Assuming Cournot conduct to calibrate, then "measuring" collusion against it, while a tuner penalises margins above target, trains agents back to the assumed answer.
6. **Unidentified parameters.** About 10 economic parameters plus prompt knobs fitted to 12 points. Demand shifters such as industrial production aren't in the data. LLMs also know the 2018 to 2019 tariff history, so a backtest partly measures memory ([Horton 2023](https://arxiv.org/abs/2301.07543)).
7. **Symmetry in the wrong place.** "Rivals resemble us" holds for EU importers who share our tariff. It fails for the US makers we actually lose deals to (Tallgrass, Keelson and Bramwell in the pipeline data).

## Appendix B: Parameters and where each comes from

Nine numbers carry the economics, and each is tagged by origin: **Data** (Vireon files), **Lit** (empirical literature) or **Choice** (ours, to vary in sensitivity runs).

| Parameter | Value | Origin | Basis and cross-check |
| --- | --- | --- | --- |
| σ, substitution elasticity between suppliers | 3 (test 2 and 4) | Data + Lit | From Vireon's pre-tariff margin: 1/σ = 0.25/0.753 ≈ 0.33, so σ ≈ 3. The 2025 surcharge episode gives about 2.8 independently (units −19%, about −26% after market growth, against a \~10% relative price rise). Literature: about 2.5 across import sources ([Fajgelbaum et al. 2020](https://academic.oup.com/qje/article/135/1/1/5626442)); median near 3 for detailed import goods ([Broda and Weinstein 2006](https://academic.oup.com/qje/article/121/2/541/1884025)). |
| η, whole-market elasticity | 0.5 (test 0.2 to 1) | Lit + Choice | Derived demand for capital equipment is inelastic; the cross-nest import–domestic elasticity is about 1.2 in Fajgelbaum et al. No Vireon data identify it. |
| λ, customer adjustment speed | 0.2 a month (test 0.5) | Data | Median US deal cycle is 165 days in us\_pipeline\_deals.csv. The 2025 data show a faster drop, hence the test value. Switching costs justify inertia ([Klemperer 1995](https://academic.oup.com/restud/article/62/4/515/1566720)). |
| Commission and duty base | 23% of list; duty on list value | Data | company\_profile.csv and README: delivered duty paid, Vireon is importer of record. A 10-point tariff costs 13 points of margin. |
| Domestic rival's price response to import prices | about 0.35 (benchmark run) | Lit + Data | Firms' prices respond about 0.35 to competitors' prices ([Amiti, Itskhoki and Konings 2019](https://academic.oup.com/restud/article/86/6/2356/5260868)). US washer makers raised prices alongside tariffed imports ([Flaaen, Hortaçsu and Tintelnot 2020](https://www.aeaweb.org/articles?id=10.1257/aer.20190611)). Data: local rivals +3.5% against Vireon's +12%, a ratio of about 0.3. |
| Base shares | Vireon 2%, EU twin 28%, US domestic 70% | Data + Choice | Vireon 1.9% from dosing\_pump\_market\_annual.csv. The EU-versus-domestic split is not in the data: a choice to vary (15% to 45%). |
| Market growth | 5.5% a year | Data | dosing\_pump\_market\_annual.csv, 2025–2026E. |
| Unit cost, before duty | Pumps about €4,400; process pumps about €18,000 | Data | us\_equipment\_margin\_monthly.csv, flat over 24 months. |
| Same σ for separators | 3 | Choice | Too few separator sales (1 to 5 a month) to estimate. Transferring the pump value is a stated assumption. |

**Realism check on the substitution elasticity.** Dosing pumps: the margin implies 3.0, and the 2025 episode implies 2.5 to 3.2 (units fell 21% in logs against an 8.6% relative price rise; the higher figure adjusts for 5.5% market growth). Process pumps: the margin implies 3.3, but the episode implies only 1.6 to 2.4, so customers there switch less than their margin suggests. Use 3 as the default and run 2 and 4 as sensitivities. Separators have too few sales to check and borrow the pump value.

## Appendix C: Equations for the builder

All of this runs in code, once a month per product line (dosing pumps, process pumps, separators). Firms are j ∈ {Vireon, EU twin, US domestic}; p is the US list price including any surcharge.

**Demand (nested CES).** Market size grows, shrinks a little when all prices rise, and splits by relative price:

```latex
P_t = \Big(\sum_k w_k\, p_{kt}^{1-\sigma}\Big)^{1/(1-\sigma)}, \qquad Q_t = M_0 (1+g)^{t/12} \Big(\frac{P_t}{P_0}\Big)^{-\eta}
```

```latex
q^{*}_{jt} = Q_t\, w_j \Big(\frac{p_{jt}}{P_t}\Big)^{-\sigma}
```

The weights w\_j are set once so that base-period prices reproduce base shares (Appendix B).

**Customer inertia.** Orders close the gap to the target gradually:

```latex
q_{jt} = q_{j,t-1} + \lambda\,(q^{*}_{jt} - q_{j,t-1})
```

**Profit.** Importers keep (0.77 − τ) of list price after commission and duty; the domestic rival has τ = 0:

```latex
\pi_{jt} = \big[(0.77 - \tau_{jt})\,p_{jt} - c_j\big]\, q_{jt}
```

**Benchmark price (run 2).** Each firm follows the empirical pricing rule: it passes on 65% of its own cost change and moves 35% with its competitors' average price (Amiti, Itskhoki and Konings 2019). Cost here means unit cost grossed up for commission and tariff, c/(0.77 − τ):

```latex
\Delta \ln p^{*}_{jt} = 0.65\, \Delta \ln \frac{c_j}{0.77 - \tau_{jt}} + 0.35\, \Delta \ln \bar p_{-j,t}
```

We use this rule instead of the textbook CES optimum because the CES optimum passes on 100% of cost, which the evidence rejects. Backtest: the 2025 pump tariff (1.7% to 15%) raises Vireon's grossed-up cost by about 21%, so the rule predicts a surcharge of about 15%. Vireon actually chose 12%.

Mechanics for outside changes (price protection, cancellations, US assembly) are not part of the base case and are not specified yet.

**Reported indicators.** Win rate scales with q/q₀. Lost-on-price share = 13% + 3.2 percentage points per 1% that Vireon's price sits above the domestic rival's, a straight-line fit to the 2025 move from 13% to 45% at a 10% price gap (**Data**, rough).

**Distributor.** Harbor Ridge receives 23% of list and a 3% rebate on list value when the quarter's volume grows year on year.

## Appendix D: Calibration and the base-case test

Calibrate the fixed parameters on the first 12 months, freeze the prompts, then let the simulation run alone through the next 12 and compare with the data. There is no LLM prompt tuner, because fitting prompts to 12 data points would make agent behaviour a modelling choice.

**Calibration period: December 2024 to November 2025.**

1. Set the substitution elasticity from the pre-tariff pump margins, and check it against the 2025 surcharge episode (Appendix B).
2. Set the supplier weights so that November 2025 prices reproduce November 2025 shares.
3. Set customer response speed from the sales cycle, market elasticity from the literature, and costs and commission from the files.
4. Write the agents' prompts once and publish them verbatim. Any behavioural setting is named in advance and tagged **Choice**.

**Test period: December 2025 to November 2026.**

- **Start state:** November 2025 prices, volumes, costs and the 12 months of history before it.
- **Inputs:** only the actual tariff path and market growth. No moves are injected.
- **Hide identity:** rename the firm, products and dates in prompts so the LLM can't recall real tariff history.
- **Seeds:** at least five runs. Report the spread, not a single path.

**What to compare with the data, month by month**

| Series | Real value in the test period | File |
| --- | --- | --- |
| Vireon pump surcharge | Held at 12% all year | price\_position\_monthly.csv |
| Vireon dosing-pump units | About 250 to 410 a month, average about 310 | us\_equipment\_margin\_monthly.csv |
| Vireon US pump margin | About 21.5% to 24% | us\_equipment\_margin\_monthly.csv |
| Local rivals' price index | +2% in March 2026, otherwise flat | price\_position\_monthly.csv |
| Separator list prices | Held flat through the August and November tariff rises | price\_position\_monthly.csv |
| Lost-on-price share | About 30% to 50% a month | us\_lost\_deals\_price\_share\_monthly.csv |

**Pass criteria.** Run 2 (benchmark rule) and run 3 (LLM agents) both stay within the real ranges above on average across seeds. They should also beat a naive forecast that repeats the November 2025 value for every month. The comparison between run 2 and run 3 then shows how much of any mismatch comes from agent behaviour rather than from the economic rules.

## Appendix E: Design choices and what is left out

| Topic | Chosen | Alternative not taken | Why |
| --- | --- | --- | --- |
| Competition | Price-setting with differentiated products (CES) | Cournot quantity competition | Vireon's levers are prices and terms; a 2% share is not capacity-bound |
| Rivals | One tariffed EU importer plus one untariffed US domestic rival | Several identical tariffed copies | The tariff is a firm-specific shock, and the data show share loss |
| Margin calibration | Margin gives the firm's own elasticity, σ ≈ 3 | Lerner = 1/(Nε) with market elasticity | Cross-checked against the 2025 surcharge (≈ 2.8) |
| Agents per firm | One leadership agent | Department agents plus a CEO | Departments add freedom without a market mechanism |
| Prompt tuning | None; prompts frozen and published | An LLM tuner fitting prompts to data | Keeps behaviour separate from modeller choices |
| Benchmark | Three runs: mechanical, economic, LLM | A single Nash benchmark | Attributes each effect to a layer |
| Demand drivers | Market growth trend only | Industrial production, interest rates | Not in the data; their elasticities cannot be fitted |

**Left out, and what it would change if added**

- **Regulators and tariff politics:** tariffs are scenario paths. A policy actor mostly widens the scenario set.
- **FX movements:** the euro rose from about 1.05 to 1.14 USD. Evidence says FX pass-through to import prices is low, so run it as a sensitivity only.
- **Service contracts:** renewals fell from 94% to 84%. A link from equipment price to renewals is plausible but has no estimate.
- **Brno assembly hours and staff turnover:** relevant to the assembly option, not to pricing. Could enter later as a capacity cap.
- **Entry, exit and rivals' capacity:** 12 months is too short for these to matter much.
- **Tacit collusion:** with three asymmetric firms and public list prices, worth logging, but not a calibrated outcome.
- **Southeast Asia and the spearhead budget:** a second market on the same engine later.
- **Per-deal tenders and buyer negotiation:** a better fit for separators, but there is no data to calibrate win probabilities per bid.
