"""Evidence calculations and two-step conditional scenarios for all Vireon decisions."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'sim-backend'))
from sim import load_config
from sim.llm import LLMClient
from experiments.persona_run import CappedClient
import requests


def read_data(path):
    with ZipFile(path) as archive:
        return {Path(n).stem: list(csv.DictReader(io.StringIO(archive.read(n).decode('utf-8-sig'))))
                for n in archive.namelist() if n.endswith('.csv')}


def calculate(data):
    financial = [r for r in data['revenue_margin_monthly'] if '2025-12' <= r['month'] <= '2026-11']
    markets = {}
    for market in sorted({r['market'] for r in financial}):
        rows = [r for r in financial if r['market']==market]
        net = sum(float(r['net_revenue_eur']) for r in rows)
        gross = sum(float(r['gross_margin_eur']) for r in rows)
        markets[market] = {'net_revenue_eur': net, 'gross_profit_eur': gross, 'gross_margin': gross/net,
            'dosing_pump_gross_margin': sum(float(r['gross_margin_eur']) for r in rows if r['product_line']=='Dosing pumps')/sum(float(r['net_revenue_eur']) for r in rows if r['product_line']=='Dosing pumps')}
    q3 = next(r for r in data['us_service_renewals_quarterly'] if r['quarter']=='2026-Q3')
    q2 = next(r for r in data['us_service_renewals_quarterly'] if r['quarter']=='2026-Q2')
    service = [r for r in financial if r['market']=='United States' and r['product_line']=='Lifecycle service']
    service_margin = sum(float(r['gross_margin_eur']) for r in service)/sum(float(r['net_revenue_eur']) for r in service)
    due, renewed = float(q3['annual_value_due_eur']), float(q3['annual_value_renewed_eur'])
    discounts = []
    for discount in [.02,.05,.10]:
        discounts.append({'discount':discount,'revenue_retention_break_even': (renewed/due)/(1-discount),
            'gross_profit_retention_break_even': (renewed/due)*service_margin/(service_margin-discount),
            'extra_retained_value_needed_eur': discount*renewed/(service_margin-discount),
            'gross_profit_delta_if_all_q3_lapses_saved_eur': (service_margin-discount)*due-service_margin*renewed})
    orders = data['us_separator_orders_open']
    listed = sum(float(r['order_value_eur_list']) for r in orders)
    revenue = sum(float(r['net_revenue_eur']) for r in orders)
    cost = sum(float(r['cost_of_goods_ex_duty_eur']) for r in orders)
    d5 = sum(float(r['duty_at_5pct_eur']) for r in orders)
    d15 = sum(float(r['duty_at_15pct_eur']) for r in orders)
    commission_rate = 1-revenue/listed
    old_profit = revenue-cost-d5
    # Sensitivity assumes commission and duty both scale with the revised invoice.
    surcharges = [{'surcharge':s,'gross_profit_eur':(1-commission_rate-.15)*listed*(1+s)-cost,
        'gross_margin':((1-commission_rate-.15)*listed*(1+s)-cost)/(revenue*(1+s))}
        for s in [0,.10,.13,.16129032258,.20]]
    hours = sum(float(r['assembly_hours_planned']) for r in orders)
    weekly = [r for r in data['brno_assembly_hours_weekly'] if r['week_start'] <= '2026-11-23']
    recent_actual = [r for r in weekly if r['basis']=='actual'][-2:]
    actual_rate = sum(float(r['assembly_hours_us_orders']) for r in recent_actual)/2
    planned_rate = float(weekly[-1]['assembly_hours_us_orders'])
    pumps = {r['region']:r for r in data['dosing_pump_market_annual'] if r['year']=='2026E'}
    growth = {}
    for market,low,high in [('Southeast Asia',.08,.11),('United States',.05,.06)]:
        base = float(pumps[market]['dosing_pump_market_eur_m'])*1e6
        growth[market] = {'market_eur':base,'growth_range':[low,high],
            'annual_market_growth_eur':[base*low,base*high],
            'vireon_share':float(pumps[market]['vireon_share_pct'])/100,
            'growth_at_unchanged_share_eur':[base*low*float(pumps[market]['vireon_share_pct'])/100,base*high*float(pumps[market]['vireon_share_pct'])/100],
            'budget_to_current_regional_revenue':6e6/markets[market]['net_revenue_eur'],
            'one_year_incremental_revenue_to_cover_6m_at_current_region_gm_eur':6e6/markets[market]['gross_margin'],
            'one_year_incremental_pump_revenue_to_cover_6m_at_pump_gm_eur':6e6/markets[market]['dosing_pump_gross_margin']}
    return {'as_of':'2026-11-23','source_note':'All data fictional except ECB FX; November financials are flash estimates.',
        'markets_ltm_including_november_flash':markets,
        'service':{'q2_count_retention':int(q2['renewed_at_list_price'])/int(q2['contracts_due']),
            'q3_count_retention':int(q3['renewed_at_list_price'])/int(q3['contracts_due']),
            'q3_value_retention':renewed/due,'q3_due_value_eur':due,'q3_lapsed_value_eur':due-renewed,
            'ltm_gross_margin_proxy':service_margin,'discount_sensitivity':discounts,
            'q4_status':data['us_service_renewals_quarterly'][-1]},
        'tariff':{'open_orders':len(orders),'list_value_eur':listed,'net_revenue_eur':revenue,
            'extra_duty_eur':d15-d5,'gross_profit_at_5pct_eur':old_profit,
            'gross_profit_at_15pct_eur':revenue-cost-d15,
            'gross_margin_at_5pct':old_profit/revenue,'gross_margin_at_15pct':(revenue-cost-d15)/revenue,
            'protected_orders':sum(r['price_protection_requested']=='yes' for r in orders),
            'protected_net_revenue_eur':sum(float(r['net_revenue_eur']) for r in orders if r['price_protection_requested']=='yes'),
            'unprotected_net_revenue_eur':sum(float(r['net_revenue_eur']) for r in orders if r['price_protection_requested']!='yes'),
            'unprotected_list_value_eur':sum(float(r['order_value_eur_list']) for r in orders if r['price_protection_requested']!='yes'),
            'protected_list_value_eur':sum(float(r['order_value_eur_list']) for r in orders if r['price_protection_requested']=='yes'),
            'surcharge_sensitivity_fixed_volumes':surcharges,
            'surcharge_to_preserve_old_profit_if_duty_commission_scale':(d15-d5)/((1-commission_rate-.15)*listed),
            'lost_on_price_windows':data['us_lost_deals_price_share_monthly'][-2:]},
        'assembly':{'planned_order_hours_not_remaining_hours':hours,'assumed_weeks':18,'latest_actual_weekly_hours':actual_rate,
            'planned_weekly_hours':planned_rate,'tripwire_hours':400,'tripwire_first_breach':'2026-11-09',
            'capacity_at_actual_rate':18*actual_rate,'capacity_at_plan_rate':18*planned_rate,
            'gap_if_none_of_planned_work_done_actual':hours-18*actual_rate,
            'gap_if_none_of_planned_work_done_plan':hours-18*planned_rate,
            'required_weekly_if_all_hours_remain':hours/18,
            'hours_already_completed_to_remove_gap_at_actual_rate':max(0,hours-18*actual_rate)},
        'growth':growth,'incentives_proposed_2027':data['incentive_plan_2027'],
        'latest_tariff_end_prediction_market':data['us_tariffs_end_probability_daily'][-1],
        'decisions':data['decisions']}


def make_cases(facts):
    common='Vireon is a fictional EUR527m industrial pump/separator company. Case date 23 November 2026. Do not import the persona experiment. '
    service=facts['service'];tariff=facts['tariff'];assembly=facts['assembly']
    families=[('renew-service-contracts','By 31 March 2027',
        f"US service renewals: Q2 17/18, Q3 16/19; tripwire below90% has fired. Q3 annual value due EUR1.966m, renewed EUR1.729m, lost EUR237k after discount requests. Gross margin proxy {service['ltm_gross_margin_proxy']:.3f}. Q4 is incomplete:9 renewed,1 lapsed,10 undecided. Two price-protection customers have EUR291k service renewals in December. US service staffing fell31to27. Discount response is unknown.",
        [('list-price','Renew at list price, with no renewal discounts.'),('targeted-discount','Pilot a 5% discount only for verified at-risk renewals, preserving list price for other customers. A 5% discount is an analysis assumption; no causal retention response is known.')]),
        ('hold-us-prices','By 31 March 2027',
        f"11 open US separator orders: EUR{tariff['list_value_eur']/1e6:.3f}m list, EUR{tariff['net_revenue_eur']/1e6:.3f}m net after23% commission. Duty rose5to15%, extraEUR620k; gross margin falls31to18%. Four orders EUR{tariff['protected_list_value_eur']/1e6:.3f}m request price protection. 12month lost-on-price43%, October30%. Pump surcharge already12%; do not confuse pumps and separators. No US assembly capex, timetable or origin qualification is supplied.",
        [('hold','Hold separator list prices and absorb the tariff.'),('selective-surcharge','Quote a 13% tariff surcharge on new or explicitly renegotiated separator business; negotiate protected orders separately. This is a sensitivity test, not a documented demand forecast.'),('us-assembly','Bring US final assembly forward, subject to verified economics and tariff qualification. Do not assume this removes duties automatically or has zero setup cost.')]),
        ('brno-assembly','By 31 March 2027',
        f"Brno has 372 then368 actual US assembly hours/week,376 planned;400-hour tripwire breached9Nov despite stale armed status.11 orders total8120 PLANNED hours, but completed hours unknown.18weeks at370=6660hours; apparent1460hour gap only if all8120 remain. Tampere is reserved for Europe; spare capacity and transfer costs unknown. Two fitters departed.",
        [('brno','Keep all US separator assembly in Brno, after reconciling genuinely remaining work and restoring any confirmed capacity gap.'),('tampere','Transfer critical US orders to Tampere only after verifying spare capacity, engineering handover and impact on European orders; do not assume unlimited free capacity.')]),
        ('spearhead-southeast-asia','Calendar 2027',
        'EUR6m budget. SEA dosing pump market EUR458.1m,growth8to11%,Vireonshare2.9%;US EUR1695m,growth5to6%,share1.7%. Current tariff US15%,SEA0to5%. US pump prices about10% above locals; trailing price losses43%. SEA group revenue EUR32.099m,GM34.789%;US EUR75.911m,GM29.164%. OctoberSingapore26staff; November27 is a planned flash estimate. Proposed incentives favorUS:60%bonus USbookings,1.5xNA commissions,Americas25%vestingtarget. Investment response unestimated; absolute US market growth exceeds SEA. A future tariff-ending demo event is NOT known history at the case date.',
        [('sea','Allocate the EUR6m spearhead budget to Southeast Asia in gated tranches, with hiring, service capacity and incentives aligned to execution.'),('us','Allocate the EUR6m spearhead budget to the US, while addressing tariffs, pricing and distributor/service constraints.'),('split','Split EUR3m to SEA and EUR3m to the US. This tests the proposal assumption that concentration beats a split; neither response function is measured.')])]
    jobs=[]
    for decision,horizon,context,options in families:
        for option,action in options:
            jobs.append({'decision_id':decision,'option_id':option,'environment':'current-tariffs',
                         'horizon':horizon,'context':common+context,'action':action})
        if decision=='spearhead-southeast-asia':
            for option,action in options:
                jobs.append({'decision_id':decision,'option_id':option,'environment':'tariff-relief-stress',
                    'horizon':horizon,'context':common+context+' HYPOTHETICAL STRESS: US duty falls to0% in February2027; do not treat this as a forecast or observed event.', 'action':action})
    return jobs


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--zip',required=True)
    parser.add_argument('--output',default='experiment_results/vireon_case')
    parser.add_argument('--prepare-only',action='store_true')
    args=parser.parse_args();out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
    facts=calculate(read_data(args.zip));facts['source_archive_sha256']=hashlib.sha256(Path(args.zip).read_bytes()).hexdigest();jobs=make_cases(facts)
    (out/'facts.json').write_text(json.dumps(facts,indent=2));(out/'cases.json').write_text(json.dumps(jobs,indent=2))
    if args.prepare_only:
        print(json.dumps({'decisions':len(facts['decisions']),'policy_options':10,'conditions':len(jobs)}));return
    cfg=load_config(overrides={'llm':{'model':'google/gemini-2.5-flash-lite','role_models':{},'max_tokens':1800,'retries':1,'mock':False,'budget_usd_per_run':.20,'prompt_cache':False}})['llm'];cfg['role_models']={}
    client=LLMClient(cfg);prior_file=out.parent/'accounting.json';previous=json.loads(prior_file.read_text())['openrouter_reservation_usd'] if prior_file.exists() else 0
    cap=CappedClient(client,cap=min(.15,max(0,.50-previous)));client._post=cap.post
    results=[]
    system='You simulate conditional business outcomes from supplied fictional case facts. Return JSON only: {"scenarios":[{"title":"short","outcome":"at most75words","assumptions":["unverified assumptions"]}]}. Exactly3 distinct plausible outcomes: favorable,mixed,adverse in varied order. Do not assign probabilities or invent observations. No free capacity, finance, tariff exemptions or completed work. Do not equate planned and remaining hours. Every future statement is hypothetical. Avoid invented precise financial forecasts.'
    def validate(value):
        sc=value.get('scenarios')
        if not isinstance(sc,list) or len(sc)!=3:raise ValueError('Exactly3 scenarios required')
        for s in sc:
            if not isinstance(s.get('outcome'),str) or not s['outcome'].strip() or len(s['outcome'].split())>100:raise ValueError('Invalid scenario text')
        return sc
    try:
        for job in jobs:
            branch=None;steps=[]
            for step in [1,2]:
                user=json.dumps(dict(job,step=step,previous_hypothetical_branch=branch,
                    step_instruction='Initial implementation and immediate stakeholder reactions.' if step==1 else 'Follow the selected hypothetical implementation through the stated horizon; it is not an observed fact.'))
                scenarios,meta=client.call_json('case_scenario',system,user,validate,{'scenarios':[{'title':'Unavailable','outcome':'Unavailable.','assumptions':[]}]*3})
                if meta.get('fallback'):raise RuntimeError('Scenario generation failed; no fallback results allowed')
                context=job['context']+' Action: '+job['action']
                if branch:context+=' Previous HYPOTHETICAL branch: '+branch
                payload={'context':context,'questions':[{'question':'Which conditional next-stage outcome is most plausible for this action, given the case facts?', 'choices':[s['outcome'] for s in scenarios]}]}
                response=requests.post('http://127.0.0.1:8765/predict',json=payload,timeout=120);response.raise_for_status();scored=response.json()
                probabilities=scored['probabilities'][0]
                if len(probabilities)!=3 or not all(math.isfinite(p) and p>=0 for p in probabilities):raise ValueError('Invalid CALM scores')
                chosen=max(range(3),key=probabilities.__getitem__);branch=scenarios[chosen]['outcome']
                steps.append({'step':step,'scenarios':scenarios,'candidate_relative_scores':probabilities,
                    'branch_for_continuation':chosen,'scorer':scored['bundle_id'],'timing_ms':scored['timing_ms'],
                    'cache':scored['cache'],'interpretation':'Not calibrated probabilities; compare candidates only within this action.'})
            results.append(dict(job,steps=steps))
            (out/'scenarios.json').write_text(json.dumps(results,indent=2))
            print(json.dumps({'completed_conditions':len(results),'total_conditions':len(jobs),'openrouter_usd':client.cost_usd,'reserved_usd':cap.reserved}),flush=True)
    finally:
        (out/'accounting.json').write_text(json.dumps({'openrouter_actual_usd':client.cost_usd,'reservation_usd':cap.reserved,'prior_persona_reservation_usd':previous,'completed_conditions':len(results)},indent=2))
        (out/'llm_calls.json').write_text(json.dumps(client.calls,indent=2))


if __name__=='__main__':main()
