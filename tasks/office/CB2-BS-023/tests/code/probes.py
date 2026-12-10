"""Public native regression probes, keyed by live account identity, not row order."""
import openpyxl

def make_probes(path):
 w=openpyxl.load_workbook(path,data_only=False)
 fi=w['FinancialInputs'];ma=w['Mapping']
 rows={fi.cell(r,1).value:r for r in range(3,59)};maps={ma.cell(r,1).value:r for r in range(3,59)}
 def amounts(changes):return {'FinancialInputs':{f'D{rows[k]}':v for k,v in changes.items()}}
 def allcat(year,indices,value=0):return {f'{year}-{s}-{i:02}':value for s in ('L','O') for i in indices}
 ps=[]
 def add(name,patch,parent=None):ps.append({'name':name,'patch':patch,'parent':parent})
 add('other_business_revenue_crossing',amounts({'2014-O-01':100000}))
 add('shifted_category',{'Mapping':{f'B{maps["2013-L-03"]}':'Property plant equipment'}})
 add('operating_loss',amounts({'2014-L-02':1000000}))
 add('zero_revenue',amounts(allcat(2013,[1])))
 add('zero_interest',amounts(allcat(2013,[5])))
 add('zero_current_liabilities',amounts(allcat(2013,[13])))
 # Make all asset and liability classes zero except matching cash/current liabilities.
 base=allcat(2013,range(7,15));base.update({'2013-L-07':100000,'2013-L-13':100000})
 add('zero_net_worth',amounts(base))
 base=dict(base);base['2013-L-14']=20000
 add('negative_net_worth',amounts(base))
 add('duplicate_id',{'FinancialInputs':{f'A{rows["2013-O-01"]}':'2013-L-01'}})
 add('missing_amount',amounts({'2013-L-07':None}))
 add('correction_valid_zero',amounts({'2013-L-07':0}),'missing_amount')
 add('nonnumeric_amount',amounts({'2013-L-07':'pending'}))
 add('negative_forbidden',amounts({'2013-L-07':-1}))
 add('unknown_category',{'Mapping':{f'B{maps["2013-L-07"]}':'Unmapped'}})
 add('wildcard_category',{'Mapping':{f'B{maps["2013-L-07"]}':'Ca*'}})
 add('lowercase_segment',{'FinancialInputs':{f'C{rows["2013-L-07"]}':'legal aid'}})
 add('unknown_id',{'FinancialInputs':{f'A{rows["2013-L-07"]}':'NOT-AN-ID'}})
 add('invalid_year',{'FinancialInputs':{f'B{rows["2013-L-07"]}':2015}})
 add('invalid_segment',{'FinancialInputs':{f'C{rows["2013-L-07"]}':'Unknown'}})
 add('valid_year_move',{'FinancialInputs':{f'B{rows["2013-O-01"]}':2014}})
 add('valid_segment_change',{'FinancialInputs':{f'C{rows["2013-L-01"]}':'Other business'}})
 # Force known whole-firm revenues independently of current fixture amounts.
 rev={'2013-L-01':600000,'2013-O-01':300000,'2014-L-01':680000,'2014-O-01':420000}
 patch=amounts(rev);patch['Report']={'B35':3000000};add('exact_expansion_boundary',patch)
 patch=amounts(rev);patch['Report']={'B35':3000000.01};add('above_expansion_boundary',patch)
 add('invalid_proposal',{'Report':{'B35':None}})
 add('proposal_zero',{'Report':{'B35':0}})
 add('amount_upper_bound',amounts({'2013-L-07':1000000000}))
 add('amount_above_bound',amounts({'2013-L-07':1000000000.01}))
 # Exact .25 source threshold gap is exercised quantitatively, never assigned a new rating.
 ac=allcat(2013,[7,8,10,13]);ac.update({'2013-L-07':100000,'2013-L-13':400000})
 add('acid_test_exact_quarter',amounts(ac))
 return ps
