# Market dashboard prototype

`MarketSimulation.html` is a browser dashboard for stepping through monthly firm decisions, scenario probabilities, outcomes and company state. `market_server.py` serves the page and connects each submitted move to the simulator in this checkout. The wrapper enables Project CALM as the scenario scorer; the separate CALM service must be running.

## Start it

Install the backend dependencies if needed:

```bash
cd sim-backend
python3 -m pip install -r requirements.txt
cd ..
```

Start the CALM inference service using the instructions in [Project CALM](project-calm.md), on its default port `8765`. Then, from the repository root, start the dashboard:

```bash
python3 market_server.py
```

Open <http://127.0.0.1:8766/> and leave the server running while using the UI. The dashboard runs the OpenRouter agents; configure `OPENROUTER_API_KEY` or `sim-backend/.openrouter_key` as described in the backend README. For canned firm, generator and evaluator replies, start with `python3 market_server.py --mock`; CALM still needs to be available at `8765`.

`PROJECT_CALM_URL` can point the CALM bridge at another prediction endpoint. The UI server listens on `8766`, separate from CALM's default `8765`.

## How it connects to the simulator

`market_server.py` wraps `Simulation.step()` directly (it does not go through `serve.py`). Each browser session is one run in `sim-backend/runs/ui_<session>/`, with the main dungeon master on (`configs/dm_dynamics.json`: d20 rulebook, rater, code-priced moves, payoff caps, build delays through stocks and the sourced outside-event pool). The player's move replaces F1's firm agent and is priced by the DM like any other move.

- **Budget.** Give the move a budget in EUR million (the Budget field, or an amount such as `40M` in the text). Without one the server asks for it, because the DM prices moves by their budget. Use `0` to hold course.
- **Models.** Pick the firm-agent model and the judge model (scenario writer, mapper, rater, briefing) in the decision panel. `GET /api/models` lists the options with a rough cost per round. The default is Claude Haiku 5.5.
- **Restarts.** The run is checkpointed after every month, so a restarted server continues the same session.
- **Warning.** If a run ever has the DM off, the round outcome shows a warning.
