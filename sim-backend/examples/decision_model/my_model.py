"""Minimal template for the decision model. Plug in with
    python run.py --decision python:examples.decision_model.my_model:MyDecisionModel
or in a config file: {"strategy": {"decision_model": "python:examples.decision_model.my_model:MyDecisionModel"}}
Run from the sim-backend folder so the module path resolves."""


class MyDecisionModel:
    model_id = "my-model-v0"

    def __init__(self, seed=0):
        self.seed = seed          # load weights here

    def evaluate(self, request):
        scenarios = request["scenarios"]
        # Example rule: favour the scenario with the smallest total absolute next-month profit change.
        score = {}
        for s in scenarios:
            impact = sum(abs(v["delta_profit_from_x"]) + abs(v["one_off_money"]) for v in s["impact_preview"].values())
            score[s["scenario_id"]] = 1.0 / (1.0 + impact)
        tot = sum(score.values())
        return {"schema_version": request["schema_version"], "round": request["round"], "model_id": self.model_id,
                "probabilities": {k: v / tot for k, v in score.items()}}
