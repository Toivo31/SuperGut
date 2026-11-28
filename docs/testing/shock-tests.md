# Shock tests: predictions first, then results

This file is written in two steps. The **predictions** section was written and committed to git before the dynamic shock tests were run, so the commit history shows the predictions were not adjusted to fit the results. The **results** section was added afterwards. Each shock is also an automated test in `sim-backend/tests/test_shocks.py`, so a later code change that breaks the expected behaviour fails the test suite.

All shocks run without any LLM. A scripted effect (the same format the effect evaluator produces) is applied in month 3, so it takes hold from month 4, and the simulation then runs month by month with the price layer and the stock updates only. Each shocked run is compared with an unshocked baseline run from the same start. Market growth is switched off so the baseline is flat, and R&D success noise is switched off so the R&D numbers are exact.

Starting values used in the predictions (from calibration, set parameters in `sim/config.py`): price 1.463, volume 19.7 units/month, capacity 32.8 units/month (60% utilisation), knowledge stock 97.9, base R&D 1.32 EUR M/month, customer base 1,279, capacity costs 6 EUR M per unit/month, sigma 3.32, share 5% per firm.

## Predictions (written before running)

**A. One-off money (wildcard) of -2 EUR M on firm F1.**
Prices, shares and volumes of every firm are identical to the baseline in every month (money is not an input to pricing). F1's cash is exactly 2 lower in month 4, and the gap then grows only by the forgone interest (3%/yr on 2, about 0.005 per month). Rivals are exactly unchanged.

**B. Capacity investment of 10 EUR M by F1.**
Cash falls by 10 in month 4. Capacity is unchanged in month 4 and rises by 10 / 6 = 1.67 units (+5.1%) from month 5 (one-round build lag), then the extra decays at 10%/yr. Because F1 runs at 60% utilisation, the capacity curve is almost flat there, so the price falls only very slightly (less than 0.1%) and share rises by less than 0.5% relative. In other words: at this calibration, adding capacity without a demand reason is a money-losing move, and the long-run preview should show a negative NPV for it.

**C. R&D investment of 10 EUR M by F1.**
Cash falls by 10 in month 4. Nothing else changes until the 12-month lag has passed: the knowledge stock, marginal cost, appeal and price are identical to the baseline in months 4 to 15. From month 16 the knowledge stock is 10 higher (+10.2%), so marginal cost falls by about 0.77% (1.102^-0.08) and appeal rises by about 0.78%. F1's price falls by about 0.6 to 0.7% (cost pass-through of about 0.9 minus a small appeal premium), and its share rises by about 2% relative (to about 0.051). Rivals lose a little share. After month 16 the effect shrinks slowly as the extra knowledge depreciates at 15%/yr.

**D. Permanent marginal cost cut of 5% for F1 (op mul 0.95).**
From month 4, F1's marginal cost is exactly 0.95 times the baseline in every later month (permanent, not one-off). Price falls about 3.8% and share rises to about 0.054, and both stay there.

**E. Permanent tariff of 10% on F1 only.**
F1's price rises about 9% (pass-through about 0.9) from month 4 and stays; F1's share falls to about 0.041 and its rivals' shares rise.

**F. Market demand growth of 3%/yr, 12 months, no shock.**
Market expenditure is 3.0% higher after 12 months; volumes rise about 3% (shares stay put when prices barely move); prices rise only slightly (less than 0.5%) because utilisation goes up a little on the capacity curve.

**G. Symmetry.** When the same shock hits all three firms (a 10% tariff on everyone), all three prices stay identical to each other.

**H. Loss of 20% of F1's customer base.**
Market access falls immediately by about 6.5% (0.8^0.3), so F1's share falls by roughly 6% relative, and service income falls by 20%. The customer base then recovers gradually toward its steady state through new sales and churn (17%/yr): after 24 months roughly a third of the gap has closed, not all of it.

## Results (added after the run)

Run on 2026-11-28 with `python -m pytest sim-backend/tests/test_shocks.py` (8 tests, about 9 seconds, no LLM). Six of eight predictions held as written, one held but slightly off in size, and one was wrong in size because of an arithmetic slip in the prediction. In every case the direction, timing and persistence were as predicted.

| Shock | Prediction | Result | Verdict |
|---|---|---|---|
| A. One-off money -2 | Prices unchanged; cash -2 in month 4, gap grows only by interest | Max price difference 0.0; cash gap 2.000 in month 4 and 2.134 in month 30 (exactly 2 x 1.0025^26) | Held |
| B. Capacity investment 10 | Cash -10 in month 4; capacity +1.67 from month 5, decaying; price down less than 0.1% | Cash -10.0; capacity +0.00 in month 4, +1.667 in month 5, +1.34 in month 30; price **-0.20%**, share +0.45%; monthly profit -0.02 | Timing held, **price size missed** (see note) |
| C. R&D investment 10 | Nothing for 12 months; from month 16 mc -0.77%, appeal +0.78%, price -0.6 to -0.7%, share to about 0.051 | Months 4 to 15 identical to baseline; month 16 mc -0.78%, appeal +0.78%, price -0.57%, share 0.0510, rival share 0.04995; fades to -0.47% by month 30 | Held (price change a touch smaller) |
| D. Cost -5% permanent | mc exactly 0.95 x baseline every month; price about -3.8%; share about 0.054 | Ratio 0.95 in every month; price -3.6% (month 4) and -3.4% (month 30); share 0.0542 to 0.0547 | Held |
| E. Tariff 10% on F1 | Price about +9% and stays; share to about 0.041; rivals gain | Price +9.07% (month 4) and +9.02% (month 30); share 0.0413; rival 0.0504 | Held |
| F. Demand growth 3%/yr | Expenditure +3.0%; volume about +3%; price up less than 0.5% | Expenditure +3.00%; volume +2.54%; price +0.17% | Held (volume a bit below 3%, because higher utilisation nudges cost and price up) |
| G. Same tariff on all firms | Prices stay identical | Largest price gap between firms 1e-8 | Held |
| H. Lose 20% of customers | Access -6.5%, share about -6%, service income -20%; about a third of the gap closed after 24 months | Access -6.5%, share -5.5%, service income exactly -20%; **24%** of the gap closed after 24 months | Held, recovery slower than predicted |

**Note on B.** The prediction said the price would fall by less than 0.1%. Redoing the arithmetic: at 60% utilisation the capacity curve adds 0.6^10 = 0.60% to marginal cost; 5.1% more capacity lowers utilisation to about 57%, where the curve adds about 0.36%, so marginal cost falls about 0.24% and, with pass-through of about 0.9, price falls about 0.2%. That is what the simulation produced, so the code was right and the prediction was not. The test now checks for a fall of 0.1 to 0.3%. The economic message stands: with capacity slack at 60% utilisation, a capacity investment costs 10 and changes monthly profit by about -0.02 (the cost saving of about +0.005 a month is smaller than the 0.025 a month of interest lost on the 10 spent), so it only pays off when demand is growing into it.

**Note on H.** The predicted third assumed new sales stay at the baseline level while the base rebuilds. But a smaller base also lowers market access and therefore sales, which slows the rebuild to about a quarter of the gap in 24 months. This is the intended feedback (customer base drives access, access drives sales), just stronger than the back-of-envelope estimate.

**Re-check of the two misses (2026-11-28, 14:45).** Both are now explained exactly by hand formulas, so neither points to a code error.

- *H, customer recovery.* The gap g to the steady-state base closes as g' = (1 - d + 0.3 (1 - s) d) g, because a smaller base lowers access (elasticity 0.3) and therefore new sales. With churn d = 1.54%/month and share s = 5%, that closes 1 - 0.98896^24 = 23.3% of the gap in 24 months. The simulation gave 24.3%; the remaining 1 point comes from the gap shrinking (the formula is a linearisation). My prediction of about a third (31%) left out that feedback.
- *C, R&D price effect, and D.* The predictions assumed the 0.9 pass-through measured for tariffs. Cost pass-through in this model is asymmetric: about 0.91 for a 10% cost increase but about 0.72 for a 5% cost cut. A cut raises volume and pushes utilisation up the convex capacity curve (u^10), and the higher share raises the markup, so prices fall less than costs; an increase moves the other way, into the flat part of the curve. For the small R&D shock the slope is about 0.8, so -0.78% x 0.8 + 0.05% appeal premium = -0.57%, exactly the result. Prices that rise faster than they fall are a documented pattern in real markets (Peltzman 2000, from memory, not re-checked here), so this is a feature, but it is worth knowing when reading results.
- *Found during the re-check:* the "same seed, same run" test failed once when run together with the shock tests. Cause: in mock mode the three firm calls run in parallel threads and drew from one shared random generator, so which firm got which canned move depended on thread timing. Fixed by deriving the mock choice from the call's own content; the test then passed 3 times in a row. Live LLM runs were not affected (they do not use that generator).

**Note on C.** 10 EUR M of R&D raises monthly profit by about 0.20 from month 16, a gross return of about 24%/yr before the knowledge depreciates. That matches the 20%/yr private return the elasticity was calibrated to.

## What these tests do and don't prove

They prove the code does what the design says: money moves only cash, permanent effects persist, investments arrive on their lag and then decay, symmetric shocks keep symmetry, and the sizes match hand calculations from the formulas. They do not prove the model matches reality; that is the job of the calibration checks (tariff pass-through 0.91 against Vireon's roughly 0.9) and, later, a backtest against Vireon's history.
