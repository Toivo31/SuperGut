# Vireon dataset guide

Snapshot of the Claude Doc https://claude.ai/artifact/WKVkt7aj8VST6i8DdMrvo5 (2026-11-28). The case data itself (31 CSV files and a README) is not in this repo; it is in the hackathon project files under `vireon-data/`.

## The story in one minute

It is 23 November 2026. Vireon, a Finnish pump and separator maker with about €527M revenue, must decide where its 2027 €6M spearhead budget goes. The sales director proposes Southeast Asia and not the US, because a 15% US tariff makes Vireon expensive there.

The data is built so that the proposal looks right on the surface and gets complicated underneath. US tariffs have been stepping up since May 2025, and on 1 November 2026 even separators lost their carve-out. Three earlier leadership decisions are now under strain, and the company's own incentive plan pays people to push the US.

| Market | Net revenue, last 12 months | Gross margin | Notes |
| --- | --- | --- | --- |
| Rest of Europe | €245.4M | 38.6% | Core business |
| Nordics | €173.3M | 38.6% | Core business |
| United States | €75.9M (14% of group) | 29.2% | Paid about €9M in import duty; sold only through distributor Harbor Ridge |
| Southeast Asia | €32.1M (6% of group) | 34.8% | Singapore team of 27; no tariff to speak of |

The US dosing-pump market is €1.7B growing 5-6% a year; Southeast Asia is €458M growing 8-11%. So SEA grows faster in percent, but the US adds about twice as many euros of new demand each year (roughly €95M vs €43M). Vireon's share is tiny in both: 1.7% in the US (falling) and 2.9% in SEA (flat).

The time frame is December 2024 to November 2026. All money is in euros. Everything is fictional except the ECB dollar rate file.

## Key tensions and hidden traps

The central trap is that nobody's incentives match the proposal, and several "safe" signals are already out of date.

1. **The incentive plan pays for the opposite of the proposal.** The sales director (who wrote the SEA proposal) gets 60% of their bonus on US bookings growth, plus three months' salary if Vireon opens a US sales office in 2027. Regional sales get a 1.5x accelerator only in North America. SEA quotas get no accelerator, and new SEA hires get no commission for six months. Executive share awards vest only if the Americas reach 25% of group revenue by 2028, and SEA does not count. The US is at 14% today. Expect the leadership team and sales force to resist SEA quietly.
2. **The Brno tripwire has already fired, but the record says "armed".** The decision says revisit when Brno gives fewer than 400 hours a week to US orders. The last official reading was 410 on 19 October. The weekly file shows 372 and 368 hours after two fitters left, and 376 planned for this week. The 11 open US separator orders need about 8,120 hours by end of March, while 18 weeks at about 370 hours gives roughly 6,700 (assuming none of the planned hours are done yet).
3. **The separator margin cliff.** From 1 November separators pay 15% instead of 5%. On the 11 open orders (€6.2M) that is €620k more duty and margin drops from 31% to 18%. Four customers (€2.25M) want price protection. The "hold US prices" decision fired on 21 October and its response is still open.
4. **Service renewals are cracking, and they link to the tariff.** Renewals fell from 94% (Q2) to 84% (Q3) as customers asked for discounts and walked. Q4 so far: one more lapse and one in negotiation. Two of the four price-protection customers, Brindlemoor (€108k, 4 Dec) and Rushholt (€183k, 20 Dec), have service contracts up for renewal next month. A US hiring freeze since October 2025 has cut US field service from 31 to 27 people.
5. **Tariff-end probability is low, but the case is scripted to flip.** The prediction market says 27-31% that US tariffs end within 12 months. The README says the demo's time leap has a tariff deal in January 2027 and tariffs ending in February 2027, left out of the data on purpose. The proposal's own tripwire (duty rate below 5%) would then fire. This is the natural "round 2" shock for a simulation.
6. **The lost-on-price figure depends on the window.** The proposal says 40-45% of lost US deals are lost on price (12-month figure: 43%). The October reading was only 30%, an outlier, and November to date is back at 43%.
7. **The Harbor Ridge rebate is a dead letter, and it comes out of the same budget.** The 3% growth rebate paid out once (€32k, Q2 2025) because US volume has shrunk since. It is "paid from the international growth budget", which may overlap with the €6M. November US volume is down 27% year on year. Harbor Ridge has little reason to stay loyal.
8. **The US is shrinking even before the separator hit.** US win rate fell from 50% to 41% year on year, dosing-pump wins fell from 64 to 42, and US pump prices sit 10% above local rivals after the 12% surcharge. Tallgrass Pump Works opened a second US plant with 8-week lead times. In SEA, won value grew from €5.1M to €6.9M.
9. **The scale problem in SEA.** €6M is about 19% of SEA's yearly revenue, concentrated on a 27-person team. The "one market focus" and "SEA demand grows 8%+" assumptions have no owner, and the demand assumption has no instrument watching it.
10. **The euro got stronger.** Real ECB data: the dollar rate moved from 1.04-1.06 in early 2025 to 1.12-1.16 since. That makes US prices about 8-10% worse on top of the tariff. Nothing in the proposal mentions it.

## Files that matter most for a simulation demo

For a stakeholder-reaction demo, start from the decision layer and the six people, then use the series files as the "world" that moves between rounds.

| Role in the demo | Files | Why |
| --- | --- | --- |
| The move being tested | spearhead\_market\_comparison, spearhead\_budget, decisions (spearhead row), assumptions | The proposal, its €6M split and its stated assumptions |
| The stakeholders | people, incentive\_plan\_2027, meetings, follow\_ups | Who owns what and what each is paid to want; open actions show who is behind |
| External actors | harbor\_ridge\_monthly, us\_pipeline\_deals (competitors Tallgrass, Keelson, Bramwell), us\_service\_contract\_renewals, us\_separator\_orders\_open, customers | Distributor, rival and customer reactions with real names and euro amounts |
| Regulator and market signals | tariff\_schedule, us\_duty\_rate\_eu\_dosing\_pumps\_monthly, us\_tariffs\_end\_probability\_daily, events\_log | The tariff shocks and the probability the next one comes |
| Early warnings | instruments, instrument\_readings, brno\_assembly\_hours\_weekly, us\_service\_renewals\_quarterly, us\_lost\_deals\_price\_share\_monthly | Tripwires with thresholds: ready-made "what would make us change our mind" |
| Background numbers | revenue\_margin\_monthly, deals\_closed\_monthly, dosing\_pump\_market\_annual, price\_position\_monthly, headcount\_monthly | Sizing and sanity checks |

The richest single file is events\_log: a dated timeline of every tariff move, competitor move, decision and reading. It is the skeleton for a round-by-round replay.

## Inconsistencies and gaps

Most of these look deliberate (stale readings for the AI to catch); a few are just mock-data seams.

- **Brno status is stale.** decisions.csv says "armed" and assumptions.csv says "holding", but weekly hours have been below 400 since 9 November.
- **Jakarta and Ho Chi Minh City teams don't exist.** The incentive plan and the budget name sales teams there, but sites.csv and headcount only have Singapore.
- **The incentive plan is dated December 2026,** after the case's "today" of 23 November. It is effectively already decided and is only changed at fiscal-year start.
- **Duty-rate reading 15.1% vs file 15.0%.** The 4 November reading doesn't match the monthly series.
- **Thresholds don't line up with tripwires.** The duty-rate instrument calls below 6% "not holding" but the proposal revisits below 5%. Lost-on-price calls below 25% "not holding" but revisits below 20%.
- **"15% on everything from Europe"** is only true since 1 November 2026. Before that separators paid 2% then 5%, which is why separator wins held steady while pump wins fell.
- **Overdue follow-ups.** Both follow-ups from the 20 October meeting (due 25 and 28 October) are still "in progress", and the 26 October tariff-response meeting has no outcome.
- **November is partial.** Financials are a flash estimate and deals are month to date, so November dips (e.g. zero separator shipments) partly reflect October pull-forward.
- **Two spearhead assumptions have no owner,** and "SEA demand grows 8%+" has no instrument.

## Full file map

All 31 data files plus the README are in the project folder under vireon-data/.

| File | What it is | Rows |
| --- | --- | --- |
| README.md | Explains every file and how they reconcile | - |
| company\_profile | Company facts | 15 |
| sites | 11 countries and site roles | 11 |
| people | CEO Elina, CFO Mikko, CCO Jonas, COO Aino, EVP Services Oskari, plus the sales director (presenter) | 6 |
| decisions | 3 adopted decisions + the SEA proposal, each with tripwire status | 4 |
| assumptions | Load-bearing assumptions behind each decision | 6 |
| instruments | Indicators and thresholds watching each assumption | 6 |
| instrument\_readings | Every reading taken, July-November 2026 | 10 |
| meetings | Three October leadership meetings | 3 |
| follow\_ups | Two open actions | 2 |
| incentive\_plan\_2027 | Bonus and commission terms | 8 |
| spearhead\_budget | The €6M split | 5 |
| spearhead\_market\_comparison | The proposal's SEA vs US table | 5 |
| tariff\_schedule | Tariffs by country and product over time | 12 |
| events\_log | Dated timeline of everything | 36 |
| revenue\_margin\_monthly | Revenue and margin by market and product line | 384 |
| deals\_closed\_monthly | Won and lost deals with reasons, by market | 96 |
| dosing\_pump\_market\_annual | Market size, growth and Vireon share | 9 |
| price\_position\_monthly | Vireon price vs local competitors | 192 |
| headcount\_monthly | Hires, leavers, headcount by site | 264 |
| brno\_assembly\_hours\_weekly | Weekly Brno hours on US orders | 104 |
| harbor\_ridge\_monthly | Distributor volumes, commission, rebate | 24 |
| us\_equipment\_margin\_monthly | US margin by product line incl. duty | 72 |
| us\_separator\_orders\_open | The 11 open orders hit by the 15% tariff | 11 |
| us\_pipeline\_deals | 430 closed US deals with loss reason and competitor | 430 |
| us\_lost\_deals\_price\_share\_monthly | Lost-on-price indicator | 24 |
| us\_service\_contract\_renewals | Each US service renewal and outcome | 168 |
| us\_service\_renewals\_quarterly | Quarterly renewal rate | 9 |
| us\_duty\_rate\_eu\_dosing\_pumps\_monthly | Effective US duty indicator | 24 |
| us\_tariffs\_end\_probability\_daily | Prediction-market probability | 572 |
| fx\_usd\_eur\_ecb | Real ECB dollar rate, month-end | 25 |
| customers | 180 fictional customers (110 in the US) | 180 |
