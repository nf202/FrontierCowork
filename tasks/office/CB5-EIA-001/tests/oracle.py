"""Independent Decimal audit from private visual transcription; no workbook/reference import."""
from decimal import Decimal
import json
from pathlib import Path
F=json.loads((Path(__file__).parent/'source-facts-private.json').read_text())
def evaluate(edition='OCT',scale=1):
 d=Decimal;values={e:{n['id']:d(n[e])for n in F['nodes']}for e in ['APR','OCT']};balances=[]
 for e in ['APR','OCT']:
  for b in F['balances']:
   residual=sum((values[e][k]for k in b['positive']),d(0))-sum((values[e][k]for k in b['negative']),d(0));limit=d('.005')*(len(b['positive'])+len(b['negative']));status='HOLD'if abs(residual)>limit else'ROUNDING_COMPATIBLE'
   balances.append([e,b['id'],b['positive'],b['negative'],float(residual),float(limit),status])
 review=[[r[1],r[4]*scale,r[5]*scale,r[6]]for r in balances if r[0]==edition]
 return{'observations':[[e,n['id'],float(values[e][n['id']])]for e in ['APR','OCT']for n in F['nodes']], 'balances':balances,'changes':[[n['id'],float(values['APR'][n['id']]),float(values['OCT'][n['id']]),float(values['OCT'][n['id']]-values['APR'][n['id']]),float((values['OCT'][n['id']]-values['APR'][n['id']])/values['APR'][n['id']])]for n in F['nodes']], 'review':review,'summary':[['Active edition',edition],['Display unit','quadrillion Btu'if scale==1 else'trillion Btu'],['Checked boundaries',6],['Held boundaries',sum(r[3]=='HOLD'for r in review)],['Largest absolute residual',max(abs(r[1])for r in review)],['Publication decision','HOLD'if any(r[3]=='HOLD'for r in review)else'ROUNDING_COMPATIBLE']]}
