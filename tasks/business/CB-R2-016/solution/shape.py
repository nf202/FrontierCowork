"""Disclosed table layout; contains no answers."""
CATEGORIES=['Fresh','Milk','Grocery','Frozen','Detergents_Paper','Delicassen']
MEASURES=CATEGORIES+['Total']
KEYS={'Distribution':1,'Records':1,'Groups':4,'Decomposition':4,'Comparison':4,'Decision':2}
def headers(stage):
    result={
      'Distribution':['category','n','minimum','q1','median','q3','maximum','upper_fence','above_fence'],
      'Records':['source_row','Channel','Region',*CATEGORIES,'raw_total']}
    if stage>=5:
        result['Records'] += ['capped_'+c for c in CATEGORIES]+['capped_total','amount_reduction','affected_categories']
        result['Groups']=['mode','channel','region','measure','n','total','mean','small_sample']
    if stage>=6:
        result['Decomposition']=['mode','omitted_region','measure','region','channel1_share','channel2_share','channel1_mean','channel2_mean','pooled_weight','within_component','composition_component']
        result['Comparison']=['mode','omitted_region','measure','reference_weights','channel1_n','channel2_n','channel1_mean','channel2_mean','raw_gap','within_component','composition_component','standardized1','standardized2','standardized_gap','symmetric_gap']
    if stage>=8:
        result['Decision']=['reference_weights','measure','scenario_count','minimum_gap','maximum_gap','minimum_absolute_gap','direction_stable','threshold','status']
    return result
