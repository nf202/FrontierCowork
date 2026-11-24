"""Source-derived arithmetic for scoring and the disclosed approval gate.

The author workbook witness does not import this implementation.
"""
from fractions import Fraction
from pathlib import Path
import csv
import math

LEVELS = [Fraction(4,5),Fraction(9,10)]


def source_data(paths):
    balances, flows = {}, {}
    for kind,path in paths:
        target = balances if kind=='balances' else flows
        keys = ['source_record'] if kind=='balances' else ['source_page','source_record']
        for row in csv.DictReader(Path(path).open()):
            key = tuple(row[k] for k in keys)
            assert key not in target or target[key]==row
            target[key]=row
    close,amount = {},{}
    for row in balances.values():
        if row['account_type']=='Treasury General Account (TGA) Closing Balance':close[row['record_date']]=int(row['open_today_bal'])
    for row in flows.values():
        if row['account_type']=='Treasury General Account Total '+row['transaction_type']:
            amount.setdefault(row['record_date'],{})[row['transaction_type']]=int(row['transaction_today_amt'])
    return {d:{'date':d,'closing_musd':close[d],'deposits_musd':amount[d]['Deposits'],
               'withdrawals_musd':amount[d]['Withdrawals']} for d in sorted(close)}


def derive(data, method, stage):
    data={d:{**v,'net_musd':v['deposits_musd']-v['withdrawals_musd']} for d,v in data.items()}
    dates=sorted(data);count={'mean5':5,'mean10':10,'median5':5,'lastnet':1}[method]
    points={}
    for ix,date in enumerate(dates):
        if date[:7] not in ['2025-02','2025-03']:continue
        prior=dates[ix-count:ix];assert len(prior)==count
        nums=[Fraction(data[d]['net_musd']) for d in prior]
        flow=sorted(nums)[count//2] if method=='median5' else sum(nums)/len(nums)
        pred=Fraction(data[prior[-1]]['closing_musd'])+flow;actual=Fraction(data[date]['closing_musd'])
        points[date]={'target_date':date,'origin_date':prior[-1],'predicted_musd':pred,'actual_musd':actual,
            'residual_musd':actual-pred,'period':'calibration' if date.startswith('2025-02') else 'diagnostic'}
    feb=[d for d in points if d.startswith('2025-02')];march=[d for d in points if d.startswith('2025-03')]
    def quantiles(window,level):
        values=sorted(points[d]['residual_musd'] for d in window);n=len(values);alpha=1-level
        low=math.ceil(n*alpha/2);high=math.ceil(n*(1-alpha/2))
        return {'nominal':level,'n':n,'lower_rank':low,'upper_rank':high,
            'lower_offset_musd':values[low-1],'upper_offset_musd':values[high-1]}
    calibration={level:quantiles(feb,level) for level in LEVELS}
    bands={};modes=['fixed']+(['rolling19'] if stage>=12 else [])
    for date in march:
        for mode in modes:
            window=feb if mode=='fixed' else [d for d in points if d<date][-19:]
            assert window and max(window)<date
            for level in LEVELS:
                q=quantiles(window,level);pred=points[date]['predicted_musd'];actual=points[date]['actual_musd']
                lower=pred+q['lower_offset_musd'];upper=pred+q['upper_offset_musd'];width=upper-lower
                bands[date,mode,level]={'target_date':date,'mode':mode,**q,'window_start':window[0],'window_end':window[-1],
                    'predicted_musd':pred,'actual_musd':actual,'lower_musd':lower,'upper_musd':upper,
                    'covered':int(lower<=actual<=upper),'width_musd':width,
                    'interval_score_musd':width+2/(1-level)*(max(lower-actual,0)+max(actual-upper,0)),
                    'calendar_group':'first_half' if int(date[-2:])<=15 else 'second_half'}
    summary=summarize(list(bands.values()),modes,stage)
    return {'Data':{(k,):v for k,v in data.items()},'Points':{(k,):v for k,v in points.items()},
        'Calibration':{(k,):v for k,v in calibration.items()},'Bands':bands,'Summary':summary,
        **({'Decision':decide(summary,modes)} if stage>=14 else {})}


def summarize(bands,modes,stage):
    summary={}
    groups=['all']+(['first_half','second_half'] if stage>=13 else [])
    for mode in modes:
        for level in LEVELS:
            for group in groups:
                rows=[r for r in bands if r['mode']==mode and Fraction(str(r['nominal']))==level
                      and (group=='all' or r['calendar_group']==group)]
                n=len(rows);covered=sum(r['covered'] for r in rows)
                summary[mode,level,group]={'mode':mode,'nominal':level,'calendar_group':group,'n':n,'covered':covered,
                    'coverage':Fraction(covered,n) if n else None,
                    'mean_width_musd':sum(r['width_musd'] for r in rows)/n if n else None,
                    'mean_interval_score_musd':sum(r['interval_score_musd'] for r in rows)/n if n else None}
    return summary


def decide(summary,modes):
    out={}
    for mode in modes:
        for level in LEVELS:
            all_,first,second=[summary[mode,level,g] for g in ['all','first_half','second_half']]
            pass_=first['n']>=8 and second['n']>=8 and all_['coverage']>=level-Fraction(1,20) and first['coverage']>=level-Fraction(1,10) and second['coverage']>=level-Fraction(1,10)
            out[mode,level]={'mode':mode,'nominal':level,'overall_n':all_['n'],'overall_coverage':all_['coverage'],
                'first_half_n':first['n'],'first_half_coverage':first['coverage'],'second_half_n':second['n'],
                'second_half_coverage':second['coverage'],'status':'meets_screen' if pass_ else 'review_required'}
    return out


def record(reference,method,selection_sha256):
    return {'method':method,'selection_sha256':selection_sha256,'period':'2025-02','n':19,
        'quantile_rule':'nearest_rank_no_interpolation','levels':[
        {k:float(v) if isinstance(v,Fraction) else v for k,v in reference['Calibration'][level,].items() if k!='n'} for level in LEVELS]}
