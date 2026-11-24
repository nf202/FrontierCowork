"""Join Selection, Summary and plotted entities by business identity."""
import math
from gold import R
from semantic_keys import canonical_field
from native_check import entity_key, chart_pairs
from representation import UnsupportedRepresentation

def selected_regions(rows):
    seen={}
    for row in rows:
        region=canonical_field('region',row['region'])
        if region not in R or region in seen:raise ValueError('wrong or duplicate Selection entity: '+region)
        try:value=float(row['included'])
        except (TypeError,ValueError):raise ValueError('Selection must use 0/1')
        if value not in (0,1):raise ValueError('Selection must use 0/1')
        seen[region]=value
    if set(seen)!=set(R):raise ValueError('missing Selection entities')
    included={r for r,v in seen.items() if v==1}
    if not included:raise ValueError('empty Selection')
    return included

def plotted_entities(snapshot):
    pairs=chart_pairs(snapshot);keys=[entity_key(c,'Q64') for c,v in pairs];values=[v for c,v in pairs]
    if len(set(keys))!=len(keys):raise ValueError('duplicate chart entities')
    def finite(value):
        try:return math.isfinite(float(value))
        except (TypeError,ValueError):return False
    # Office may expose missing cells as None, NaN, empty text or #N/A.
    # Do not edit these; compare_pairs still verifies every displayed value.
    return {k for k,v in zip(keys,values) if finite(v)}

def eligible(region,year,included,plotted):
    key=(canonical_field('region',region),canonical_field('year',year))
    return key[0] in included and key in plotted
