> **Superseded (2026-11-28):** this is the earlier Cournot design. The current model is a Bertrand-Nash price game plus an LLM strategy layer. See the economics design doc (https://claude.ai/artifact/XdY3n4ZesSUwHTUaRt5nMP), the backend spec (https://claude.ai/artifact/R9659x9Dg4MdTChtArkGLg) and /mnt/project-files/sim-backend/.

# Simulation design (agreed with Tuomas, 2026-11-28)

Design agreed with Tuomas (2026-11-28) for Atenos, Vireon case [[vireon-dataset]]:
- Market: N symmetric 1:1 copies of Vireon as competitors (base case: non-differentiated firms, competitive stable market). N and agents-per-firm are arbitrary modelling choices.
- Each firm: ~4 department LLM agents (prompts loosely microeconomic, then calibrated) + an in-world leader/CEO agent that sees only what a real CEO would and can adjust strategy.
- Separate out-of-world calibration tuner edits department prompts/weights to fit next-month series. Must never act in the test year (leakage).
- Market clears via simple short-run partial equilibrium. Agents output numeric decisions.
- Calibration: train Dec2024-Nov2025, test Dec2025-Nov2026; test error = calibration accuracy metric. Then replay test year with one firm's strategy changed (prompt change) and watch rivals adjust.
- Goal: show the engine can be calibrated to any data, not to predict reality.

ASSUMPTIONS (recorded as modelling choices):
- A1 Cournot competition (firms choose quantity/capacity; price from demand). Chosen because Bertrand with identical firms gives zero margins; Vireon margins ~30%. Symmetric markup ~1/(N*elasticity) -> with N=4, elasticity ~0.8.
- A2 US tariffs (and FX) are exogenous variables, like interest rates, taken from the data.
- Demo move: US tariff response (proposed by Claude, not yet confirmed).

PITCH (Tuomas's three main points, 2026-11-28): (1) the sim can be calibrated to any data; (2) simple, clear economics-based modelling assumptions, explicitly highlighted; (3) rivals assumed similar to us, so internal data models competitor behaviour. Pitch deck: https://claude.ai/artifact/SXbEF1EL8hBW9BapQadvAw

RESEARCH (2026-11-28): report at /mnt/project-files/research/reports/Partial equilibrium model for firm sim.md. Recommends linear-demand Cournot (Kreps-Scheinkman reading), firms choose quantity, code clears price; demand intercept shifted by industrial production + lagged user cost; tariffs/FX as cost shifters, commission grosses cost to c/0.77; N=4 & 30% margin -> elasticity ~0.83, pass-through 0.8; partial-adjustment needed (naive BR unstable N>=4); LLM collusion risk -> report Nash/monopoly benchmarks, show agents only aggregates. Data check: Vireon's ~30% US margin is already on net revenue after the 23% commission (not below gross profit).
