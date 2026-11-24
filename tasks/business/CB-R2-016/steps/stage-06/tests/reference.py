"""Author source arithmetic, separate from the native workbook witness.

This is not the independent review reference and must not be used as one.
"""
from fractions import Fraction
from pathlib import Path
import csv
import math

CATEGORIES = ['Fresh', 'Milk', 'Grocery', 'Frozen', 'Detergents_Paper', 'Delicassen']
MEASURES = CATEGORIES + ['Total']
REGIONS = [1, 2, 3]

def source(path):
    rows = list(csv.DictReader(Path(path).open()))
    return [{k: int(v) for k, v in row.items()} for row in rows]

def quantile(values, probability):
    values = sorted(Fraction(v) for v in values)
    position = (len(values) - 1) * Fraction(probability)
    lower = position.numerator // position.denominator
    upper = min(lower + 1, len(values) - 1)
    return values[lower] + (position - lower) * (values[upper] - values[lower])

def derive(rows, stage, threshold=Fraction(1, 2)):
    assert len(rows) == len({r['source_row'] for r in rows})
    distribution, fences = {}, {}
    for category in CATEGORIES:
        values = [r[category] for r in rows]
        q1, median, q3 = [quantile(values, p) for p in [Fraction(1, 4), Fraction(1, 2), Fraction(3, 4)]]
        fence = q3 + Fraction(3, 2) * (q3 - q1)
        fences[category] = fence
        distribution[category] = dict(category=category, n=len(values), minimum=min(values),
            q1=q1, median=median, q3=q3, maximum=max(values), upper_fence=fence,
            above_fence=sum(v > fence for v in values))
    records = {}
    for row in rows:
        record = dict(row)
        record['raw_total'] = sum(row[c] for c in CATEGORIES)
        for c in CATEGORIES: record['capped_' + c] = min(row[c], fences[c])
        record['capped_total'] = sum(record['capped_' + c] for c in CATEGORIES)
        record['amount_reduction'] = record['raw_total'] - record['capped_total']
        record['affected_categories'] = sum(row[c] > fences[c] for c in CATEGORIES)
        records[row['source_row']] = record
    result = {'Distribution': distribution, 'Records': records if stage >= 5 else {
        k:{f:v for f,v in row.items() if f in ['source_row','Channel','Region',*CATEGORIES,'raw_total']}
        for k,row in records.items()}}
    if stage < 5: return result
    groups = {}
    for mode in ['raw', 'capped']:
        for channel in [1, 2]:
            for region in REGIONS:
                subset = [r for r in records.values() if r['Channel'] == channel and r['Region'] == region]
                for measure in MEASURES:
                    key = (mode, channel, region, measure)
                    column = ('raw_total' if mode == 'raw' else 'capped_total') if measure == 'Total' else ('' if mode == 'raw' else 'capped_') + measure
                    values = [r[column] for r in subset]
                    total = sum(values)
                    groups[key] = dict(mode=mode, channel=channel, region=region, measure=measure,
                        n=len(values), total=total, mean=Fraction(total)/len(values),
                        small_sample=int(len(values) < 20))
    result['Groups'] = groups
    if stage < 6: return result
    decompositions, comparisons = {}, {}
    omissions = [0] + (REGIONS if stage >= 7 else [])
    for mode in ['raw', 'capped']:
        for omit in omissions:
            active = [g for g in REGIONS if g != omit]
            for measure in MEASURES:
                n = {c: sum(groups[mode, c, g, measure]['n'] for g in active) for c in [1, 2]}
                means = {c: sum(Fraction(groups[mode, c, g, measure]['total']) for g in active) / n[c] for c in [1, 2]}
                pooled = {g: Fraction(sum(groups[mode, c, g, measure]['n'] for c in [1, 2]), sum(n.values())) for g in active}
                standardized = {c: sum(pooled[g] * groups[mode, c, g, measure]['mean'] for g in active) for c in [1, 2]}
                within = composition = Fraction(0)
                for region in active:
                    g1, g2 = [groups[mode, c, region, measure] for c in [1, 2]]
                    p1, p2 = Fraction(g1['n'], n[1]), Fraction(g2['n'], n[2])
                    part_within = (p1 + p2) / 2 * (g2['mean'] - g1['mean'])
                    part_composition = (p2 - p1) * (g2['mean'] + g1['mean']) / 2
                    within += part_within; composition += part_composition
                    key = (mode, omit, measure, region)
                    decompositions[key] = dict(mode=mode, omitted_region=omit, measure=measure, region=region,
                        channel1_share=p1, channel2_share=p2, channel1_mean=g1['mean'], channel2_mean=g2['mean'],
                        pooled_weight=pooled[region], within_component=part_within, composition_component=part_composition)
                assert means[2] - means[1] == within + composition
                def contrast(a, b): return Fraction(2) * (b - a) / (a + b) if a + b else Fraction(0)
                key = (mode, omit, measure, 'observed')
                comparisons[key] = dict(mode=mode, omitted_region=omit, measure=measure, reference_weights='observed',
                    channel1_n=n[1], channel2_n=n[2], channel1_mean=means[1], channel2_mean=means[2],
                    raw_gap=means[2]-means[1], within_component=within, composition_component=composition,
                    standardized1=standardized[1], standardized2=standardized[2],
                    standardized_gap=standardized[2]-standardized[1], symmetric_gap=contrast(standardized[1],standardized[2]))
                if stage >= 9:
                    uniform = {c: sum(groups[mode, c, g, measure]['mean'] for g in active) / len(active) for c in [1, 2]}
                    comparisons[mode, omit, measure, 'uniform'] = {**comparisons[key], 'reference_weights':'uniform',
                        'standardized1':uniform[1], 'standardized2':uniform[2],
                        'standardized_gap':uniform[2]-uniform[1], 'symmetric_gap':contrast(uniform[1],uniform[2])}
    result.update(Decomposition=decompositions, Comparison=comparisons)
    if stage >= 8:
        decisions = {}
        for weights in ['observed'] + (['uniform'] if stage >= 9 else []):
            for measure in MEASURES:
                entries = [r for r in comparisons.values() if r['measure']==measure and r['reference_weights']==weights]
                values = [r['symmetric_gap'] for r in entries]
                stable = all(v>0 for v in values) or all(v<0 for v in values)
                smallest = min(abs(v) for v in values)
                decisions[weights, measure] = dict(reference_weights=weights, measure=measure, scenario_count=len(entries),
                    minimum_gap=min(values), maximum_gap=max(values), minimum_absolute_gap=smallest,
                    direction_stable=int(stable), threshold=threshold,
                    status='prioritize_descriptive_review' if stable and smallest>=threshold else 'retain_for_context')
        result['Decision'] = decisions
    return result

def serializable(value):
    if isinstance(value,Fraction):return float(value)
    if isinstance(value,dict):return {str(k):serializable(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [serializable(v) for v in value]
    return value

if __name__=='__main__':
    import hashlib,json
    here=Path(__file__).resolve().parent
    path=here.parents[3]/'bench/business-real50-v2/tasks/CB-R2-016/environment/input/source.csv'
    result=derive(source(path),10)
    report={'origin':'author source feasibility; not independent reference or model result',
        'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'rows':440,
        'table_rows':{k:len(v) for k,v in result.items()},
        'distribution':list(result['Distribution'].values()),
        'decisions':list(result['Decision'].values()),'model_calls':0,'accepted':False}
    (here/'source-feasibility.json').write_text(json.dumps(serializable(report),indent=2)+'\n')
    print(json.dumps(serializable(report)))
