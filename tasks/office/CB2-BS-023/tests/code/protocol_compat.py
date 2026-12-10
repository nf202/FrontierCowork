"""Protocol equivalence helpers. Never infer or repair business outputs."""
def report_start(sheet, headers):
    candidates=[c for c in range(1, sheet.max_column-len(headers)+2)
                if [sheet.cell(6,c+i).value for i in range(len(headers))]==headers]
    if len(candidates)!=1:
        raise ValueError('report_headers: require one unambiguous ordered header sequence on row 6')
    return candidates[0]

def unknown_display(value):
    # The public contract requires REVIEW in a separate status cell, not an invented identity.
    return value is None or (isinstance(value,str) and value.strip().upper() in
        ('', 'UNKNOWN', 'REVIEW', 'UNASSIGNED', 'UNRESOLVED', 'N/A', 'NOT AVAILABLE', 'NOT FOUND'))

def allocation_equal(address, actual, expected, inputs, same):
    sheet, cell = address.split('!')
    if sheet=='Allocation' and cell.startswith('E'):
        record=inputs['Allocation'][int(cell[1:])-2]
        matches=[a for a in inputs['Awards'] if a[0]==record[1]]
        if record[0] and len(matches)!=1:return unknown_display(actual)
    return same(actual,expected)

def valid_display(value):
    return isinstance(value,str) and value.strip().upper() in ('VALID', 'OK')

def report_row_equal(actual, expected, same, workbook, spec):
    if len(actual)!=len(expected): return False
    if spec.get('kind')!='conditional_survival' or expected[-1]!='UNOBSERVED':
        return all(same(a,b) for a,b in zip(actual,expected))
    # Blank calculations do not imply that faithfully retained source observations must be blank.
    plans=[r for r in workbook['Plans'].iter_rows(min_row=2,max_row=13,max_col=7,values_only=True)
           if str(r[0])==str(expected[0])]
    if len(plans)!=1: return False
    _,year,code,entry,target,_,_=plans[0]
    letters={2019:'a',2020:'b',2021:'c',2022:'d',2023:'e'}
    source=[r for r in workbook['Table 5.1'+letters[year]].iter_rows(min_row=5,max_col=13,values_only=True)
            if isinstance(r[0],str) and r[0].strip()==str(code).strip()]
    if len(source)!=1: return False
    columns=[2,3,5,7,9,11]
    observations=[source[0][columns[int(age)]] for age in (entry,target)]
    for i,(a,b) in enumerate(zip(actual,expected)):
        if i in (1,2):
            if not (same(a,None) or same(a,observations[i-1])): return False
        elif not same(a,b): return False
    return True
