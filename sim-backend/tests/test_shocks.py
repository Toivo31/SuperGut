"""Dynamic shock tests. Predictions were written and committed first in docs/testing/shock-tests.md; each test
checks one prediction. No LLM: effects are scripted in the evaluator's format and applied at month 3."""
import pytest

from sim import Simulation, load_config
from sim.checks import compare, run_scripted

T, H = 3, 30   # shock at end of month 3 (takes hold from month 4); run 30 months


def new_sim(tmp_path, growth=0.0, **ov):
    m = {**load_config()["markets"][0], "growth_pct_yr": growth}
    cfg = {"llm": {"mock": True}, "output_dir": str(tmp_path), "markets": [m],
           "stocks": {"knowledge_noise_sd": 0.0}}
    cfg.update(ov)
    return Simulation(load_config(None, cfg), run_id="shock")


def eff(target, value, op="add", firm="F1", note="scripted test shock"):
    return {"firm_id": firm, "market_id": "M1", "target": target, "op": op, "value": value, "note": note}


@pytest.fixture(scope="module")
def base(tmp_path_factory):
    return run_scripted(new_sim(tmp_path_factory.mktemp("b")), H)


def shocked(tmp_path, effects):
    return run_scripted(new_sim(tmp_path), H, {T: effects})


def F(tr, month, firm="F1"):
    return tr[month - 1]["firms"][firm]


def test_A_wildcard_moves_only_cash(base, tmp_path):
    s = shocked(tmp_path, [eff("wildcard", -2.0, note="one-off legal settlement payment")])
    for b, x in zip(base, s):
        for f in ("F1", "F2", "F3"):
            assert abs(x["firms"][f]["price"] - b["firms"][f]["price"]) < 1e-9
        assert x["firms"]["F2"]["cash_end"] == pytest.approx(b["firms"]["F2"]["cash_end"], abs=1e-9)
    gap = [F(base, m)["cash_end"] - F(s, m)["cash_end"] for m in range(1, H + 1)]
    assert gap[T - 1] == pytest.approx(0, abs=1e-9)
    assert gap[T] == pytest.approx(2.0, abs=1e-9)                   # month 4
    assert gap[-1] == pytest.approx(2.0 * (1 + 0.03 / 12) ** (H - T - 1), rel=1e-3)   # only forgone interest


def test_B_capacity_investment(base, tmp_path):
    s = shocked(tmp_path, [eff("invest_capacity", 10.0)])
    assert F(base, 4)["cash_end"] - F(s, 4)["cash_end"] == pytest.approx(10.0, rel=1e-6)
    assert F(s, 4)["capacity"] == pytest.approx(F(base, 4)["capacity"])          # not yet arrived
    assert F(s, 5)["capacity"] - F(base, 5)["capacity"] == pytest.approx(10 / 6, rel=1e-6)
    later = F(s, H)["capacity"] - F(base, H)["capacity"]
    assert 0 < later < 10 / 6                                                     # extra decays at 10%/yr
    dp = compare(base, s)[5 - 1]
    # slack capacity: small effect. Pre-registered bound was > -0.1%; the hand derivation
    # (mc multiplier 1 + 0.6^10 falls from 1.0060 to about 1.0036, -0.24%, x pass-through 0.9) gives
    # about -0.2%, which the run confirms. See docs/testing/shock-tests.md, result B.
    assert -0.003 < dp < -0.001
    ds = F(s, 5)["share"] / F(base, 5)["share"] - 1
    assert 0 <= ds < 0.01


def test_C_rnd_investment_lag_and_effect(base, tmp_path):
    s = shocked(tmp_path, [eff("invest_knowledge", 10.0)])
    assert F(base, 4)["cash_end"] - F(s, 4)["cash_end"] == pytest.approx(10.0, rel=1e-6)
    for m in range(4, 16):                                                        # nothing during the lag
        assert F(s, m)["price"] == pytest.approx(F(base, m)["price"], abs=1e-9)
        assert F(s, m)["mc"] == pytest.approx(F(base, m)["mc"], abs=1e-12)
    assert F(s, 16)["knowledge"] - F(base, 16)["knowledge"] > 9.0
    mc = F(s, 16)["mc"] / F(base, 16)["mc"] - 1
    ap = F(s, 16)["appeal"] / F(base, 16)["appeal"] - 1
    assert -0.009 < mc < -0.006 and 0.006 < ap < 0.009
    dp = compare(base, s)[16 - 1]
    assert -0.008 < dp < -0.005
    ds = F(s, 16)["share"] / F(base, 16)["share"] - 1
    assert 0.01 < ds < 0.03
    assert F(s, 16, "F2")["share"] < F(base, 16, "F2")["share"]
    assert abs(compare(base, s)[H - 1]) < abs(dp)                                 # fades as knowledge depreciates


def test_D_permanent_cost_cut(base, tmp_path):
    s = shocked(tmp_path, [eff("marginal_cost", 0.95, op="mul")])
    for m in range(4, H + 1):
        assert F(s, m)["mc"] / F(base, m)["mc"] == pytest.approx(0.95, rel=1e-9)
    for m in (4, H):
        assert -0.045 < compare(base, s)[m - 1] < -0.030
        assert 0.052 < F(s, m)["share"] < 0.056


def test_E_permanent_tariff_on_one_firm(base, tmp_path):
    s = shocked(tmp_path, [eff("tariff_pct", 10.0)])
    for m in (4, H):
        assert 0.08 < compare(base, s)[m - 1] < 0.10
        assert 0.039 < F(s, m)["share"] < 0.043
        assert F(s, m, "F2")["share"] > F(base, m, "F2")["share"]


def test_F_demand_growth(tmp_path):
    tr = run_scripted(new_sim(tmp_path, growth=3.0), 13)
    a, b = tr[0], tr[12]
    assert b["expenditure"] / a["expenditure"] - 1 == pytest.approx(0.03, rel=1e-6)
    dv = b["firms"]["F1"]["volume"] / a["firms"]["F1"]["volume"] - 1
    dp = b["firms"]["F1"]["price"] / a["firms"]["F1"]["price"] - 1
    assert 0.025 < dv < 0.032 and 0 <= dp < 0.005


def test_G_symmetric_shock_keeps_symmetry(tmp_path):
    s = run_scripted(new_sim(tmp_path), 8, {T: [eff("tariff_pct", 10.0, firm=f) for f in ("F1", "F2", "F3")]})
    for row in s:
        p = [row["firms"][f]["price"] for f in ("F1", "F2", "F3")]
        assert max(p) - min(p) < 1e-6


def test_H_customer_loss_and_recovery(base, tmp_path):
    s = shocked(tmp_path, [eff("customer_base", 0.8, op="mul")])
    acc = F(s, 4)["access"] / F(base, 4)["access"] - 1
    assert acc == pytest.approx(0.8 ** 0.3 - 1, rel=0.05)
    ds = F(s, 4)["share"] / F(base, 4)["share"] - 1
    assert -0.08 < ds < -0.04
    assert F(s, 4)["service_income"] / F(base, 4)["service_income"] == pytest.approx(0.8, rel=1e-6)
    gap0 = 1 - F(s, 4)["customer_base"] / F(base, 4)["customer_base"]
    gap24 = 1 - F(s, 28)["customer_base"] / F(base, 28)["customer_base"]
    assert 0.5 * gap0 < gap24 < 0.85 * gap0                                       # partial, not full, recovery
