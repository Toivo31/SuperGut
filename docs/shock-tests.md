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

## Results

(Added after the run, see below.)
