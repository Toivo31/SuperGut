"""Summarize observed persona moves; retain exact source moves and numeric traces."""
import csv
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'sim-backend'))
from sim import load_config
from sim.llm import LLMClient
from experiments.persona_run import CappedClient


def main():
    root=ROOT/'experiment_results';out=root/'persona_timelines';out.mkdir(exist_ok=True)
    names={'F1':'Rocket Man','F2':'The Gekko','F3':'Scrooge'}
    records=[json.loads(p.read_text()) for p in sorted((root/'personas').glob('round_*.json'))]
    events=[]
    for record in records:
        scenario=next(s for s in record['scenarios'] if s['scenario_id']==record['chosen_scenario'])
        for index,firm in enumerate(names):
            events.append({'month':record['round'],'firm_id':firm,'persona':names[firm],
                'phase':'baseline' if record['round']<3 else 'persona active',
                'source_move':record['moves'][firm]['move'],
                'declared_budget_eur_m':record['moves'][firm]['budget_eur_m'],
                'move_outcome_tag':scenario.get('tags',{}).get(firm),
                'routine_no_roll':bool(record['moves'][firm].get('no_roll')),
                'difficulty':record['dm']['moves'][firm].get('level'),
                'cash_eur_m':round(record['stocks_after_update'][firm]['cash'],3),
                'profit_eur_m':round(record['profit'][firm]['total'],3),
                'price':round(record['markets']['M1']['prices'][index],5)})
    cfg=load_config(overrides={'llm':{'model':'google/gemini-2.5-flash-lite','role_models':{},'max_tokens':4500,'retries':1,'mock':False,'budget_usd_per_run':.02,'prompt_cache':False}})['llm'];cfg['role_models']={}
    client=LLMClient(cfg);cap=CappedClient(client,cap=.02);client._post=cap.post
    def validate(value):
        summaries=value.get('events')
        if not isinstance(summaries,list) or len(summaries)!=len(events):raise ValueError('Need every source event exactly once')
        keys={(e['month'],e['firm_id']) for e in events}
        if {(e.get('month'),e.get('firm_id')) for e in summaries}!=keys:raise ValueError('Wrong event IDs')
        for item in summaries:
            if not isinstance(item.get('summary'),str) or not 2<=len(item['summary'].split())<=16:raise ValueError('Summary needs2to16words')
        return summaries
    rows,meta=client.call_json('timeline_summary',
        f'Summarize each supplied observed fictional simulation move in2to12words. Return JSON {{"events":[{{"month":1,"firm_id":"F1","summary":"short faithful move description"}}]}}. Include all{len(events)}events exactly once. Describe what was attempted, not claimed final goal completion. Never invent a completed Moon base or airline purchase. Do not add causal claims or metrics.',
        json.dumps([{'month':e['month'],'firm_id':e['firm_id'],'move':e['source_move']} for e in events]),validate,{'events':[]})
    if meta.get('fallback'):raise RuntimeError('No timeline fallback permitted')
    summaries={(e['month'],e['firm_id']):e['summary'] for e in rows}
    for event in events:event['summary']=summaries[event['month'],event['firm_id']]
    data={'schema_version':1,'months':len(records),'persona_activation_month':3,'personas':names,
        'units':{'cash_eur_m':'simulated EUR million','profit_eur_m':'simulated EUR million per month','declared_budget_eur_m':'proposed move budget, not verified cumulative cash spend','price':'normalized equipment price'},
        'timing':'Month t profit precedes that month strategic move; selected effects first affect month t+1 or later. A success tag is not completion of the persona long-term goal. Negative cash is model cash pressure; no bankruptcy mechanism is simulated.',
        'events':events}
    (out/'timelines.json').write_text(json.dumps(data,indent=2))
    with (out/'timelines.csv').open('w',newline='') as handle:
        writer=csv.DictWriter(handle,fieldnames=list(events[0]));writer.writeheader();writer.writerows(events)
    (out/'accounting.json').write_text(json.dumps({'openrouter_actual_usd':client.cost_usd,'reservation_usd':cap.reserved},indent=2))
    (out/'llm_call.json').write_text(json.dumps(client.calls,indent=2))
    print(json.dumps({'events':len(events),'cost_usd':client.cost_usd,'reservation_usd':cap.reserved}))


if __name__=='__main__':main()
