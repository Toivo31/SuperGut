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

This is an interactive prototype wrapper around `Simulation.step()`. It is separate from the run-control API described in [demo-live-hookup.md](demo-live-hookup.md), and it does not enable the dungeon master configuration. For DM-priced human interventions, use the control workflow documented there.
