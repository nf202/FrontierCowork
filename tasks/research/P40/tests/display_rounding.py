"""Row-bound presentation numbers; machine tables keep their exact tolerances."""
from decimal import Decimal,InvalidOperation
import math
MISSING={'','na','n/a','null','missing','np','—','–','-','不可估计','缺失'}
def display_equal(token,wanted,field):
 if wanted is None:return token is None or str(token).strip().casefold() in MISSING
 if not isinstance(wanted,(float,int)):return str(token)==str(wanted)
 try:
  value=str(token).strip().replace('−','-').replace(',','');percent=value.endswith('%')
  if percent and field!='coverage':return False
  shown=Decimal(value[:-1].strip() if percent else value);actual=Decimal(str(wanted));factor=Decimal(100) if percent else Decimal(1)
  if not shown.is_finite() or not actual.is_finite():return False
  if isinstance(wanted,int):return shown/factor==actual
  quantum=Decimal(1).scaleb(shown.as_tuple().exponent)/factor
  return abs(shown/factor-actual)<=abs(quantum)/2+Decimal('0.000001')
 except (ValueError,TypeError,InvalidOperation):return False
def compare_display(actual,wanted,fields=None):
 def key(r):return str(r['site']),str(int(float(str(r['water_year']).replace(',',''))))
 try:found={key(r):r for r in actual};target={key(r):r for r in wanted}
 except (ValueError,KeyError,TypeError):return ['invalid report keys']
 errors=[]
 if len(found)!=len(actual) or set(found)!=set(target):errors.append('report key set differs or duplicates')
 for k,row in target.items():
  for field,v in row.items():
   if fields is not None and field not in fields:continue
   if not display_equal(found.get(k,{}).get(field),v,field):errors.append(f'{k}:{field}:display differs from correct rounding')
 return errors
