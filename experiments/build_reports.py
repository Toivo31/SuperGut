"""Build the evidence-led case study and visualization-ready persona phase data."""
import csv
import html
import io
import json
from pathlib import Path
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'experiment_results'


def build():
    case=OUT/'vireon_case';facts=json.loads((case/'facts.json').read_text())
    results=json.loads((case/'scenarios.json').read_text())
    timeline=OUT/'persona_timelines';data=json.loads((timeline/'timelines.json').read_text())
    for event in data['events']:
        record=json.loads((OUT/'personas'/f"round_{event['month']:03d}.json").read_text())
        move=record['moves'][event['firm_id']]
        event['routine_no_roll']=bool(move.get('no_roll'))
        event['difficulty']=record['dm']['moves'][event['firm_id']].get('level')
    phases=[
        ('F1',1,2,'Ordinary R&D and market-access moves'),('F1',3,5,'Lunar-pump R&D: failures and partial delivery'),
        ('F1',6,9,'Core-product pivot, then more lunar R&D'),('F1',10,12,'Market reach improves; lunar R&D stalls'),
        ('F1',13,15,'Repeated R&D failures drain cash'),('F1',16,18,'Commercial moves; cash turns negative'),
        ('F2',1,2,'Ordinary R&D and customer-base investment'),('F2',3,5,'Airline diligence and financing attempts'),
        ('F2',6,8,'Returns to distribution and core R&D'),('F2',9,10,'Retries airline financing and diligence'),
        ('F2',11,14,'Refocuses on reach and product development'),('F2',15,18,'Core growth; preserves most cash'),
        ('F3',1,2,'Ordinary R&D and capacity investment'),('F3',3,5,'Premium-product R&D and restructuring'),
        ('F3',6,10,'Customer expansion followed by R&D'),('F3',11,14,'Restructuring and R&D consume cash'),
        ('F3',15,18,'Cost cuts; brief negative cash, then recovery')]
    data['phases']=[{'firm_id':firm,'persona':data['personas'][firm],'start_month':start,'end_month':end,'summary':summary} for firm,start,end,summary in phases]
    (timeline/'timelines.json').write_text(json.dumps(data,indent=2))
    with (timeline/'timelines.csv').open('w',newline='') as handle:
        writer=csv.DictWriter(handle,fieldnames=list(data['events'][0]));writer.writeheader();writer.writerows(data['events'])
    (timeline/'phases.json').write_text(json.dumps(data['phases'],indent=2))
    zip_path=ROOT.parent/'Vireon-mock-data-LxOMle6R5Jk4rOOb7YoTHYZd4NXY8x.zip'
    source=(case/'source').resolve();source.mkdir(exist_ok=True)
    with ZipFile(zip_path) as archive:
        for item in archive.infolist():
            target=(source/item.filename).resolve()
            if not target.is_relative_to(source):raise ValueError('Unsafe ZIP path')
            if item.is_dir():target.mkdir(parents=True,exist_ok=True)
            else:target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(archive.read(item))
    recommendations=[
        {'decision_id':'renew-service-contracts','recommendation':'Modify: targeted renewal concessions, not a blanket discount',
         'action':'Pilot 2–5% concessions only for demonstrably at-risk accounts; preserve list price elsewhere. Coordinate December renewals with equipment price-protection negotiations.',
         'why':'The <90% renewal tripwire has fired. A blanket 5% discount needs 98.87% value retention to preserve gross profit under the observed service-margin proxy; the current value retention is 87.95%.',
         'owner':'Oskari Laine, with Jonas Lehto','gate':'Measure incremental retained gross profit, discount leakage and service capacity before expanding.',
         'sources':['decisions.csv','us_service_renewals_quarterly.csv','revenue_margin_monthly.csv','us_service_contract_renewals.csv']},
        {'decision_id':'hold-us-prices','recommendation':'Modify: selective repricing of new business; negotiate the backlog',
         'action':'End blanket absorption for new or renegotiated separator quotes. Price by customer and margin floor; negotiate the four protected orders separately. Treat 13% as a sensitivity, not a universal recommended surcharge.',
         'why':'The tariff tripwire already fired. The 11 orders lose EUR620,000 of gross profit as duty rises from5%to15%. If duty and commission scale with price, a 13% uplift recovers only EUR499,720; about16.13% preserves old gross-profit euros at unchanged volume.',
         'owner':'Jonas Lehto and Mikko Saar','gate':'Track contribution after demand loss and negotiated protection. Require a costed, qualified business case before accelerating US assembly.',
         'sources':['decisions.csv','us_separator_orders_open.csv','us_equipment_margin_monthly.csv','us_lost_deals_price_share_monthly.csv']},
        {'decision_id':'brno-assembly','recommendation':'Reopen immediately: reconcile remaining work, then secure capacity',
         'action':'Replace the stale armed status with a fired tripwire. Verify hours genuinely remaining on every order; retain Brno as the base only if a feasible schedule is restored. Use Tampere selectively after confirming capacity and European-order consequences.',
         'why':'Actual hours fell below400 on9November. At370hours/week,18weeks provide6,660hours against8,120 planned order-hours. The1,460hour gap is conditional: completed work is not supplied, so it cannot be asserted as a confirmed shortfall.',
         'owner':'Aino Niemi','gate':'Remaining hours, due-date schedule, available fitters, overtime/transfer costs and impact on EU orders.',
         'sources':['decisions.csv','brno_assembly_hours_weekly.csv','us_separator_orders_open.csv','meetings.csv']},
        {'decision_id':'spearhead-southeast-asia','recommendation':'Accept SEA as the provisional lead market, with staged funding',
         'action':'Prefer SEA under the current15%US tariff, but release the EUR6m in evidence-based tranches rather than committing it all immediately. A2+2+2m schedule is an analyst proposal, not an observed optimum. Realign2027 incentives before scale-up and preserve the option to redirect unspent funds.',
         'why':'SEA has faster percentage growth, favorable tariffs and better regional gross margin. However the US adds EUR84.75–101.70m of annual pump demand versus SEA EUR36.65–50.39m. Current shares alone do not make the EUR6m pay back in one year.',
         'owner':'Sales director, with CFO and leadership team','gate':'Reopen if US effective duty falls below5%, or SEA demand/gross-profit acquisition and service capacity miss their milestones. A0%US-duty stress scenario is hypothetical, not known future history.',
         'sources':['decisions.csv','spearhead_budget.csv','spearhead_market_comparison.csv','dosing_pump_market_annual.csv','incentive_plan_2027.csv','assumptions.csv']}]
    (case/'recommendations.json').write_text(json.dumps(recommendations,indent=2))
    h=html.escape
    def source_links(files):return ', '.join(f'<a href="source/vireon-data/{h(f)}">{h(f)}</a>' for f in files)
    def table(headers,rows):return '<div class="table-wrap"><table><thead><tr>'+''.join('<th>'+h(v)+'</th>' for v in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(v)+'</td>' for v in row)+'</tr>' for row in rows)+'</tbody></table></div>'
    sections=[]
    sections.append('<h1>Vireon decision review</h1><p class="sub">Case date:23November2026 · Four leadership decisions · Source ZIP calculations and conditional scenario exploration</p><p class="lead">Proceed with Southeast Asia as the provisional2027 growth focus, but stage the commitment. First address renewal retention, separator pricing and the Brno schedule. The existing policies should be revised at their already-triggered tripwires.</p>')
    sections.append('<h2>Recommended decisions</h2>'+table(['Decision','Recommendation','Why it matters'],[[h(r['decision_id']),h(r['recommendation']),h(r['why'])] for r in recommendations]))
    for r in recommendations:
        sections.append('<h2>'+h(r['recommendation'])+'</h2><p>'+h(r['action'])+'</p><p><strong>Owner:</strong> '+h(r['owner'])+'. <strong>Release/review gate:</strong> '+h(r['gate'])+'</p><p class="sources">Evidence: '+source_links(r['sources'])+'</p>')
    sections.append('<h2>The calculations behind the recommendation</h2><h3>1. Renewal discounts: count retention is not value retention</h3><p>Q3 renewals fell to16of19(84.21%) from17of18(94.44%). The lost contracts carried EUR237,000 annual value; value retention was87.95%. The LTM US lifecycle gross-margin proxy is45.26%, including the November flash estimate. This is a sensitivity calculation, not an estimated causal response to discounts. It assumes unchanged service cost per retained contract and uses average margin rather than customer-specific contribution.</p>')
    sections.append(table(['Blanket discount','Value retention for revenue parity','Value retention for gross-profit parity','Extra retained annual value needed'],[[f"{r['discount']:.0%}",f"{r['revenue_retention_break_even']:.2%}",f"{r['gross_profit_retention_break_even']:.2%}",f"EUR{r['extra_retained_value_needed_eur']:,.0f}"] for r in facts['service']['discount_sensitivity']]))
    sections.append('<p>A blanket5% discount would add only aboutEUR8,978 of gross profit even if all Q3 lost value were recovered; a10% discount cannot break even even at100% retention under this proxy. A targeted offer avoids discounting renewals that would have happened at list price. Q4 is incomplete:9 renewed,1 lapsed,10 still open; it is not a completed45% renewal rate. Brindlemoor and Rushholt have EUR291,000 of December service renewals, linked to equipment price-protection requests.</p>')
    sections.append('<h3>2. Separator tariffs: restore euros or margin percentage?</h3><p>The11open orders totalEUR6.2m list andEUR4.774m net after the23%commission. Their modeled gross profit falls fromEUR1,479,940 toEUR859,940 when duty rises from5%to15%; margin falls from31.00%to18.01%. The extra duty isEUR620,000. Four protected orders representEUR2.251m of list value.</p>')
    sections.append(table(['Hypothetical price uplift','Gross profit, unchanged volume','Gross margin'],[[f"{r['surcharge']:.2%}",f"EUR{r['gross_profit_eur']:,.0f}",f"{r['gross_margin']:.2%}"] for r in facts['tariff']['surcharge_sensitivity_fixed_volumes']]))
    sections.append('<p>This table hypothetically reprices the entire backlog and assumes customs duty and commission scale with the new invoice, as they do with list value in the dataset. It does not assume protected orders can actually be repriced or customers will accept the increase. Restoring old gross-profit euros requires about16.13%; that still does not restore the old31% margin percentage. The simple13% shortcut assumes a different duty-base treatment. These are pricing sensitivities, not sales forecasts or customs advice. US final assembly is not assumed to eliminate import duty without verified qualification and economics.</p>')
    sections.append('<h3>3. Brno: the tripwire is stale, but the backlog gap is conditional</h3><p>Actual weekly US assembly hours were372and368;376is the current plan. The400-hour revisit threshold was breached on9November. At the370-hour recent average,18weeks provide6,660hours; the current376-hour plan provides6,768. The orders contain8,120planned hours. If none were completed, the gaps would be1,460and1,352hours respectively, requiring451.1hours/week. If at least1,460planned hours have already been completed, the aggregate recent-rate gap can disappear; due-date and product-line bottlenecks may still remain. A400-hour threshold alone does not prove the backlog fits. Verify remaining work before ordering a blanket transfer to Tampere.</p>')
    sections.append('<h3>4. Growth: percentage growth is not the same as an investable euro opportunity</h3>')
    sections.append(table(['Market','Annual new pump-market demand','Growth at unchanged Vireon share','EUR6m/current regional revenue','Incremental regional revenue for1-year gross-profit coverage'],[[h(m),f"EUR{v['annual_market_growth_eur'][0]/1e6:.2f}–{v['annual_market_growth_eur'][1]/1e6:.2f}m",f"EUR{v['growth_at_unchanged_share_eur'][0]/1e6:.2f}–{v['growth_at_unchanged_share_eur'][1]/1e6:.2f}m",f"{v['budget_to_current_regional_revenue']:.1%}",f"EUR{v['one_year_incremental_revenue_to_cover_6m_at_current_region_gm_eur']/1e6:.2f}m"] for m,v in facts['growth'].items()]))
    sections.append('<p>The last column dividesEUR6m by the current regional gross margin. It is an optimistic one-year gross-profit coverage diagnostic, not NPV, a forecast, or evidence of incremental investment returns. Using pump-only margins raises the coverage hurdle toEUR18.14m in SEA andEUR26.33m in the US. The investment-to-growth response is not in the data. Concentration versus splitting also has no measured response function.</p><p>The proposed2027 incentive plan points the other way:60%of the sales-director bonus follows US bookings, North America has a1.5xcommission accelerator, and executive awards require Americas revenue to reach25%of group revenue. This future-dated plan must be treated as a proposed implementation constraint. October actual Singapore staffing is26;27is the November planned flash estimate.</p>')
    sections.append('<h2>Computed scenario exploration</h2><p>Ten policy options were explored in two steps from identical case-date facts within each decision family. Three growth options were also tested under hypothetical0%US duty from February2027:13conditions,26steps,78candidate narratives. Step1 covers implementation; step2 follows the highest-scoring hypothetical branch through the stated horizon. This is a conditional scenario tree, not a quantitative rollout of the three-firm market game. It preserves unknowns such as discount elasticity, remaining assembly work, Tampere spare capacity and US assembly qualification.</p><p>Gemini2.5FlashLite generated alternatives; the pinned CUDA CALM checkpoint scored their plausibility. Scores are candidate-relative within one action and are not calibrated outcome probabilities or policy utility. They are not comparable across actions and were not used to calculate financial expected values or select a policy mechanically.</p>')
    selected=[]
    for r in results:
        step=r['steps'][-1];s=step['scenarios'][step['branch_for_continuation']]
        selected.append([h(r['decision_id']),h(r['option_id']),h(r['environment']),h(s['outcome'])])
    sections.append(table(['Decision','Option','Environment','Illustrative second-step branch'],selected))
    sections.append('<p><strong>How to read these branches:</strong> The discount pilot can fail if service quality or non-price causes dominate; that supports experimentation, not abandonment of retention work. Both assembly paths have adverse continuations, so confirming real capacity is essential. The US-assembly favorable branch depends on qualification and investment assumptions not established by the ZIP. Tariff relief improves the US and split-option narratives, but SEA also receives favorable narratives; CALM therefore cannot establish which budget allocation maximizes value. The recommendation remains a conditional management judgment rooted in the arithmetic and missing information.</p>')
    sections.append('<h3>Arithmetic audit of generated narratives</h3><p>One favorable surcharge narrative labels the remaining business as EUR2.523m net after subtracting EUR2.251m of protected list orders from EUR4.774m total net revenue. This mixes price bases. Correct figures are EUR3.949m unprotected list value and EUR3.04073m net; protected net revenue is EUR1.73327m. That generated numerical claim is excluded from the recommendation. A high relative CALM score does not validate financial arithmetic. The source calculations above take precedence over scenario prose.</p>')
    for r in results:
        sections.append('<details><summary>'+h(r['decision_id']+' / '+r['option_id']+' / '+r['environment'])+'</summary><p>'+h(r['action'])+'</p>')
        for step in r['steps']:
            sections.append('<h3>Step'+str(step['step'])+'</h3>'+table(['Candidate','Conditional outcome','Relative score','Unverified assumptions'],[[h(s['title']),h(s['outcome']),f"{score:.3f}",h('; '.join(s.get('assumptions',[])))] for s,score in zip(step['scenarios'],step['candidate_relative_scores'])]))
        sections.append('</details>')
    sections.append('<h2>Action timeline and decision gates</h2>'+table(['When','Action','Evidence required'],[
        ['Now','Correct the three triggered decision reviews; name owners for SEA demand and concentration assumptions.','Service16/19; tariff15%; Brno below400hours.'],
        ['Before30November','Reconcile remaining work on all11separator orders and verify Brno/Tampere schedules.','Due-date feasibility, completed hours, fitter availability, transfer and overtime costs.'],
        ['Before4and20December','Coordinate Brindlemoor and Rushholt equipment/service negotiations.','EUR291k service renewals; targeted offer economics; customer-specific contribution.'],
        ['December2026planning','Approve conditional SEA lead-market plan and align2027 incentives.','Staged hiring/service capacity, pipeline conversion, incremental gross profit, budget including distributor rebate exposure.'],
        ['Q12027','Review uncommitted tranches against tariffs and actual execution.','Reopen when effective US duty falls below5%; do not assume the scripted demo tariff ending is known future history.'],
        ['Quarterly2027','Continue, redirect or stop the next tranche.','Measured incremental gross profit and retention versus baseline, not percentage market growth alone.']]))
    sections.append('<h2>Separate persona experiment:18simulated months</h2><p>The persona experiment is a separate fictional three-firm simulation, not evidence for the real-case decision ranking. The first two months were ordinary play; personas activated in month3. It used one stochastic trajectory, without a matched control or repeated seeds. A move-success tag does not mean a Moon base or airline was built or acquired. Routine sub-EUR0.5m moves bypass rolls. Prices are Nash-solved; Scrooge could pursue pricing power, not set a price directly.</p>')
    persona_rows=[]
    for firm,name in data['personas'].items():
        events=[e for e in data['events'] if e['firm_id']==firm];start=events[1];last=events[-1]
        persona_rows.append([h(name),f"EUR{last['cash_eur_m']:.3f}m",f"EUR{last['profit_eur_m']:.3f}m/month",f"{(last['price']/start['price']-1)*100:.2f}%"])
    sections.append(table(['Persona','Cash at month18 stock update','Month18 profit','Price change versus month2'],persona_rows))
    sections.append('<p>Rocket Man repeatedly funded lunar-pump R&D and later faced negative cash. Gekko alternated airline diligence/financing attempts with core-business investments and retained the most cash in this trajectory. Scrooge pursued product appeal, customers and cost reduction; the normalized selling price fell about1.7%, so the intention to raise prices was not achieved. Both Rocket Man and Scrooge encountered negative modeled cash; the engine does not implement formal bankruptcy.</p><p><a href="../persona_timelines/timelines.json">54monthly events(JSON)</a> · <a href="../persona_timelines/timelines.csv">54monthly events(CSV)</a> · <a href="../persona_timelines/phases.json">Summarized phases(JSON)</a> · <a href="../personas/export/report.html">Full persona simulation report</a></p>')
    sections.append('<h2>Reproducibility and limits</h2><p>Every source number is from the supplied ZIP; all names and business records are fictional except the ECB FX series. The case date is23November2026. November financials are flash estimates, Q4 service renewals are incomplete, and future-dated incentive plans are marked as such. The demo\'s scripted2027tariff ending is used only as a hypothetical stress. No investment response, discount elasticity, uncompleted-work quantity, US setup capex, or geographic counterfactual is inferred as a measured fact.</p><p><a href="facts.json">Computed facts and sensitivities</a> · <a href="recommendations.json">Recommendations(JSON)</a> · <a href="scenarios.json">All26scenario steps</a> · <a href="source/vireon-data/README.md">Source README</a></p>')
    accounting=json.loads((OUT/'task_accounting.json').read_text())
    sections.append('<p class="sources">Runtime: RTX3090, pinned CALM bundleffbda734…3fd, full BF16 Qwen3-8B with paired LoRA/head. Persona run:18/18CALM decisions, no agent fallbacks; mean full round22.97s, CALM2.16s. Total OpenRouter charges for persona, case and summaries:USD'+f"{accounting['openrouter_actual_usd']:.5f}"+'. Rental status and costs: <a href="../task_accounting.json">accounting</a>.</p>')
    body='\n'.join(sections)
    # Restore spaces around figures in authored prose for comfortable reading.
    import re
    body=re.sub(r'(?<=[A-Za-z])(?=\d)', ' ', body) if False else body
    page='''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Vireon decision review</title><style>
:root{color-scheme:light dark;--bg:light-dark(#fff,#15191e);--fg:light-dark(#19232e,#e7edf3);--muted:light-dark(#536272,#b2c1cf);--border:light-dark(#d8e0e7,#354452);--link:light-dark(#075f9e,#8ecbff)}*{box-sizing:border-box}body{font:16px/1.65 system-ui,sans-serif;background:var(--bg);color:var(--fg);margin:0 auto;padding:36px 22px;max-width:1100px}h1{font-size:2.2em;line-height:1.2}h2{margin-top:2.5em;border-top:1px solid var(--border);padding-top:1em}h3{margin-top:1.7em}p{max-width:90ch}.lead{font-size:1.15em}.sub,.sources{color:var(--muted)}a{color:var(--link)}.table-wrap{overflow-x:auto}table{border-collapse:collapse;width:100%;margin:20px 0}th,td{text-align:left;vertical-align:top;padding:12px 10px;border-bottom:1px solid var(--border);min-width:100px}th{font-weight:600}details{margin:1em 0}summary{cursor:pointer;font-weight:600}@media print{body{max-width:none;padding:0;font-size:10pt}details{break-inside:avoid}a{color:inherit}h2,h3{break-after:avoid}}@media(max-width:600px){body{padding:20px 14px}th,td{padding:8px}}
</style></head><body>'''+body+'</body></html>'
    # Space compact numerical labels in prose, without touching URLs or attributes.
    from html.parser import HTMLParser
    class SpaceText(HTMLParser):
        def __init__(self):super().__init__(convert_charrefs=False);self.parts=[];self.raw=0
        def handle_starttag(self,tag,attrs):
            self.parts.append(self.get_starttag_text())
            if tag in ('style','script'):self.raw+=1
        def handle_endtag(self,tag):
            self.parts.append('</'+tag+'>')
            if tag in ('style','script'):self.raw-=1
        def handle_decl(self,data):self.parts.append('<!'+data+'>')
        def handle_data(self,text):
            if not self.raw:
                text=re.sub(r'(?<=[A-Za-z])(?=\d)|(?<=\d)(?=[A-Za-z])',' ',text)
                text=re.sub(r'(?<=%)(?=[A-Za-z])', ' ', text)
                text=re.sub(r'\bQ ([1-4])\b', r'Q\1', text)
                text=text.replace('BF 16','BF16').replace('Qwen 3-8 B','Qwen3-8B').replace('bundleffbda 734…3 fd','bundle ffbda734…3fd')
                text=text.replace('EUR','€').replace('USD','US$')
            self.parts.append(text)
        def handle_entityref(self,name):self.parts.append('&'+name+';')
        def handle_charref(self,name):self.parts.append('&#'+name+';')
    parser=SpaceText();parser.feed(page);(case/'case-study.html').write_text(''.join(parser.parts))
    print('case study, recommendations, timeline CSV/JSON, phase summaries created')


if __name__=='__main__':build()
