"""Print the economic sanity table: python sanity_checks.py"""
from sim import Simulation, load_config
from sim.checks import pass_through, shock_table

sim = Simulation(load_config(None, {"llm": {"mock": True}, "output_dir": "/tmp/sanity"}))
sim.step()
t = shock_table(sim)
print(f"{'shock':28s} {'F1 price':>9s} {'rival price':>11s} {'F1 share':>9s} {'F1 volume':>10s}")
for k, v in t.items():
    print(f"{k:28s} {v['F1_price_change']:+9.2%} {v['rival_price_change']:+11.2%} {v['F1_share']:9.4f} {v['F1_volume_change']:+10.1%}")
pt = pass_through(t)
print(f"\ntariff pass-through: own firm only {pt['own_firm_only']:.2f}, all firms {pt['all_firms']:.2f} "
      f"(target ~0.9: Vireon's 12% surcharge on ~13 pp extra duty, 2025 pumps)")
print(f"sigma {sim.cal['sigma']:.2f}, base gross margin {sim.cal['base_gross_margin']:.3f}")
