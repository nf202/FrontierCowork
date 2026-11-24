"""Independent decimal transaction ledger, not a translation of source formulas."""
from decimal import Decimal as D
import calendar,datetime,json

def evaluate(case,scenario='baseline'):
 c={**case,**case['scenarios'][scenario]};april=D(c['workshop_april_gbp'])/1000;completion=datetime.date.fromisoformat(c['completion']);receipt=D(c['june_receipt_gbp'])/1000
 cash=D(1000);auc=D(0);building=D(0);equipment=D(0);ret=D(0);grant=D(0);restricted=D(0);ahfs=D(20);debtor=D(0);result=[];wc=D(300)+april+D(65)
 for idx,month in enumerate(c['months']):
  y,m=map(int,month.split('-'));end=datetime.date(y,m,calendar.monthrange(y,m)[1]);start=datetime.date(y,m,1)
  addw={0:D(120),1:D(180),8:april,9:D(65)}.get(idx,D(0));addl={10:D(48),11:D(12)}.get(idx,D(0));adde=D(30)if idx==9 else D(0)
  retain=(addw*D('.05')+addl*D('.10'));release=(wc*D('.025'))if start>completion and (start.year*12+start.month)==completion.year*12+completion.month+1 else D(0)
  capex=addw+addl+adde;ret+=retain-release;auc+=addw+addl;equipment+=adde
  if end==completion:auc-=wc;building+=wc
  depb=wc/D(240)if start>completion else D(0);depe=D('.5')if idx>=10 else D(0);building-=depb;equipment-=depe
  gin=D(48)if idx==9 else D(0);grant+=gin;newrestricted=D(48)if idx==9 else D(0);dr=newrestricted-restricted;restricted=newrestricted
  sold=idx==10;gain=D(10)if sold else D(0)
  if sold:ahfs=D(0);debtor=D(30)-receipt
  cashreceived=receipt if idx==10 else D(30)-receipt if idx==11 else D(0)
  if idx==11:debtor=D(0)
  invest=-capex+retain-release+gin-dr+cashreceived;cash+=D(20)+invest
  surplus=D(20)+gain-depb-depe
  result.append({'month':month,'auc':auc,'building':building,'equipment':equipment,'ahfs':ahfs,'asset_debtor':debtor,'retention':ret,'grant_liability':grant,'restricted_cash':restricted,'unrestricted_cash':cash,'total_cash':cash+restricted,'capex':capex,'retention_change':retain-release,'grant_cash':gin,'sale_cash':cashreceived,'investing_cash':invest,'operating_cash':D(20),'surplus':surplus,'building_depreciation':depb,'equipment_depreciation':depe})
 accepted=['W-AUG','W-SEP','W-APR-v2','W-MAY','L-JUN','L-JUL','I-MAY-v1','L-GRANT','SALE-1','W-PC2'];rejected={'W-APR-v1':'superseded','W-EXTRA':'draft','I-MAY-v2':'withdrawn','W-PC1':'superseded','W-PC3':'draft'}
 return {'monthly':result,'audit':{**{x:'accepted'for x in accepted},**rejected},'summary':{'Year-end AUC GBP000':result[-1]['auc'],'Year-end land and buildings GBP000':result[-1]['building'],'Year-end equipment GBP000':result[-1]['equipment'],'Year-end retention liability GBP000':result[-1]['retention'],'Year-end unrestricted cash GBP000':result[-1]['unrestricted_cash'],'Minimum unrestricted cash GBP000':min(x['unrestricted_cash']for x in result),'Year-end deferred capital grant GBP000':result[-1]['grant_liability'],'Total asset sale receipts GBP000':sum(x['sale_cash']for x in result)}}
