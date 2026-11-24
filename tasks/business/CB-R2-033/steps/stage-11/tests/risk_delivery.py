"""Validate disclosed values by business keys; helper columns are permitted."""
from fractions import Fraction
import math

KEYS={'Data':['date'],'Points':['target_date'],'Calibration':['nominal'],
      'Bands':['target_date','mode','nominal'],'Summary':['mode','nominal','calendar_group'],
      'Decision':['mode','nominal']}
HEADERS={
    'Data':'date,closing_musd,deposits_musd,withdrawals_musd,net_musd',
    'Points':'target_date,origin_date,predicted_musd,actual_musd,residual_musd,period',
    'Calibration':'nominal,n,lower_rank,upper_rank,lower_offset_musd,upper_offset_musd',
    'Bands':'target_date,mode,nominal,window_start,window_end,n,lower_rank,upper_rank,predicted_musd,actual_musd,lower_offset_musd,upper_offset_musd,lower_musd,upper_musd,covered,width_musd,interval_score_musd,calendar_group',
    'Summary':'mode,nominal,calendar_group,n,covered,coverage,mean_width_musd,mean_interval_score_musd',
    'Decision':'mode,nominal,overall_n,overall_coverage,first_half_n,first_half_coverage,second_half_n,second_half_coverage,status'}
DERIVED={
    'Data':['net_musd'],
    'Points':['predicted_musd','actual_musd','residual_musd'],
    'Calibration':['n','lower_rank','upper_rank','lower_offset_musd','upper_offset_musd'],
    'Bands':['n','lower_rank','upper_rank','predicted_musd','actual_musd','lower_offset_musd','upper_offset_musd','lower_musd','upper_musd','covered','width_musd','interval_score_musd'],
    'Summary':['n','covered','coverage','mean_width_musd','mean_interval_score_musd'],
    'Decision':['overall_n','overall_coverage','first_half_n','first_half_coverage','second_half_n','second_half_coverage','status']}


def near(a,b):
    if b is None:return a is None or a==''
    if isinstance(b,(int,float,Fraction)):
        try:return math.isfinite(float(a)) and abs(float(a)-float(b))<=1e-6
        except (ValueError,TypeError):return False
    return a==b


def key(row,fields):
    return tuple(Fraction(str(row[k])) if k=='nominal' else row[k] for k in fields)


def check_rows(name,rows,expected,check):
    observed={}
    for row in rows:
        k=key(row,KEYS[name]);check(name+':unique:'+str(k),k not in observed);observed[k]=row
    check(name+':population',set(observed)==set(expected))
    for k,wanted in expected.items():
        got=observed.get(k,{})
        for field,value in wanted.items():check(name+':'+str(k)+':'+field,near(got.get(field),value))
    return observed


def sheet_rows(sheet):
    rows=list(sheet.values);headers=rows[0]
    return [dict(zip(headers,r)) for r in rows[1:] if any(v is not None for v in r)]


def check_book(book,expected,check):
    out={}
    for name,wanted in expected.items():
        check('sheet:'+name,name in book.sheetnames)
        if name not in book:continue
        rows=list(book[name].values)
        headers=list(rows[0])
        # Ignore only columns whose header AND every data cell are empty.
        # Keep original positions for the required public A-column contract.
        business_headers=[header for i,header in enumerate(headers)
                          if any(row[i] not in (None,'') for row in rows)]
        check('unique_headers:'+name,len(business_headers)==len(set(business_headers)))
        required=list(next(iter(wanted.values())))
        public_headers=HEADERS[name].split(',')
        check('header_positions:'+name,headers[:len(public_headers)]==public_headers)
        check('required_headers:'+name,set(required)<=set(headers))
        out[name]=check_rows(name,sheet_rows(book[name]),wanted,check)
    return out


def check_derived_formulas(book,names,check):
    """Public derived cells remain formulas; their correctness needs probes too."""
    for name in names:
        sheet=book[name];columns={c.value:c.column for c in sheet[1]}
        for row in sheet.iter_rows(min_row=2):
            if not any(c.value is not None for c in row):continue
            for field in DERIVED[name]:
                cell=row[columns[field]-1]
                check('derived_formula:'+name+':'+str(row[0].value)+':'+field,cell.data_type=='f')
