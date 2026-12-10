"""Procedural oracle independent of authored spreadsheet formula generation."""
from collections import defaultdict
from decimal import Decimal,ROUND_HALF_UP
def rnd(x,d=4):return float(Decimal(str(x)).quantize(Decimal(10)**-d,rounding=ROUND_HALF_UP))
def selected(rows,cutoff):
    current={}
    for row in rows:
        if row[2]=='APPROVED' and row[3]<=cutoff and (row[0] not in current or row[1]>current[row[0]][1]):current[row[0]]=row
    return current
def evaluate(c):
    f={x[0]:x[2] for x in c['facts']};kind=c['kernel'];metric={}
    if kind=='funding':
        metric={'THERMAL':f['CONVERSION']/f['INPUT'],'STATION':f['PLANT']/f['GROSS'],'DELIVERY':f['GRID']/(f['NET']+f['IMPORTS']),'ENDUSE':f['END']/(f['NET']+f['IMPORTS'])}
    elif kind=='claims':
        gross=f['PROD']+f['WASTE']+f['IMPORT']+f['STOCK']*f['STOCK_SIGN'];bridge=gross-f['EXPORT']-f['UNACC']
        metric={'GROSS':gross,'BRIDGE':bridge,'RESIDUAL':bridge-f['CONS'],'DRAW':f['STOCK']/gross,'EXPORT':f['EXPORT']/f['PROD'],'POWER':f['POWER']/f['CONS']}
    elif kind=='taxonomy':
        prod=sum(f[x]for x in ['GASOLINE','DISTILLATE','HGL','JET','OTHER']);sect=sum(f[x]for x in ['RES','COM','IND','TRANS','POWER'])
        metric={'PRODUCT':prod,'SECTOR':sect,'GAS_SHARE':f['GASOLINE']/f['CONS'],'TRANS_SHARE':f['TRANS']/f['CONS'],'IND_SHARE':f['IND']/f['CONS'],'PRODUCT_RESIDUAL':prod-f['CONS']}
    else:
        net=f['WITHDRAW']+f['ADD']*f['STORE_SIGN'];bridge=f['DRY']+f['IMPORT']+f['SUPPLEMENT']+f['WITHDRAW']-f['EXPORT']+f['ADD']*f['STORE_SIGN']-f['BALANCE']
        metric={'TURNOVER':f['WITHDRAW']+f['ADD'],'NET_STORAGE':net,'STORAGE_SHARE':net/f['CONS'],'DRY_YIELD':f['DRY']/f['MARKET'],'MARKET_YIELD':f['MARKET']/f['GROSS'],'SUPPLY_RESIDUAL':bridge-f['CONS']}
    rec=selected(c['records'],c['cutoff']);tickets=selected(c.get('tickets',[]),c['cutoff']);work=[]
    remaining=dict(c.get('budgets',[]))
    for item in c['items']:
        key,m,group=item[:3];r=rec[key];v,a,b=r[4:];base=metric[m]
        if kind=='funding':
            delta=v-base
            status='SCOPE HOLD' if b!=1 else 'CORRECTION HOLD' if abs(delta)>.005 else 'VERIFIED'
            if status=='VERIFIED':status='FUNDED' if remaining[group]>=a else 'WAITLIST'
            award=a if status=='FUNDED' else 0;remaining[group]-=award
            work.append([key,m,group,r[1],base,v,delta,status,award,remaining[group]])
        elif kind=='claims':
            valid=a in range(0,7) and b in [1,100] and (m in ['DRAW','EXPORT','POWER'] or b==1)
            replacement=rnd(base*b,int(a)) if valid else 0;delta=replacement-v if valid else 0
            status='UNIT HOLD' if not valid else 'RETAIN' if abs(delta)<.5*10**-a else 'CORRECT'
            if status=='CORRECT' and (key not in tickets or tickets[key][4]!=1):status='EDIT HOLD'
            work.append([key,m,group,r[1],base,replacement,delta,status,int(status in ['RETAIN','CORRECT']),b])
        elif kind=='taxonomy':
            valid=a in [1,100] and (m.endswith('SHARE') or a==1)
            comparable=rnd(base*a) if valid else 0
            status='UNIT HOLD' if not valid else 'LEGACY' if b!=1 else 'RESTATED' if abs(comparable-v)>.00005 else 'UNCHANGED'
            published=v if status=='LEGACY' else comparable if status!='UNIT HOLD' else 0
            work.append([key,m,group,r[1],base,comparable,published,status,a,b])
        else:
            valid=a in [1,100] and (m in ['STORAGE_SHARE','DRY_YIELD','MARKET_YIELD'] or a==1)
            # r2: public rule 7 calculates only for valid scope AND unit; QUALIFIER HOLD keeps zero placeholders.
            valid=valid and b=='ALL'
            comparable=rnd(base*a) if valid else 0;delta=comparable-v if valid else 0
            status='QUALIFIER HOLD' if b!='ALL' else 'UNIT HOLD' if not valid else 'REVIEW' if abs(delta)>.00005 else 'RETAIN'
            if status=='REVIEW' and (key not in tickets or tickets[key][4]!=1):status='EDIT HOLD'
            ready=int(status in ['REVIEW','RETAIN'])
            work.append([key,m,group,r[1],base,comparable,delta,status,ready,a])
    summary=[]
    for group in dict.fromkeys(x[2] for x in c['items']):
        rows=[r for r in work if r[2]==group]
        if kind=='funding':
            summary.append([group,sum(r[7]=='FUNDED' for r in rows),sum(r[7]!='FUNDED'for r in rows),sum(r[8]for r in rows),remaining[group]])
        elif kind=='claims':
            ready=sum(r[8]for r in rows); summary.append([group,ready,len(rows)-ready,'READY' if ready==len(rows) else 'HOLD',sum(abs(r[6])for r in rows if r[1] in ['GROSS','BRIDGE','RESIDUAL'])])
        elif kind=='taxonomy':
            choice=next((r for r in rows if r[1]=='PRODUCT'),next((r for r in rows if r[1]=='SECTOR'),None))
            summary.append([group,sum(r[7]=='LEGACY'for r in rows),sum(r[7]=='UNIT HOLD'for r in rows),choice[0] if choice else 'NONE',choice[6] if choice else 0])
        else:
            ready=sum(r[8]for r in rows);amount={'TURNOVER','NET_STORAGE','SUPPLY_RESIDUAL'}
            summary.append([group,ready,len(rows)-ready,sum(abs(r[6])for r in rows if r[1] in amount),sum(abs(r[6])for r in rows if r[1] not in amount)])
    return {'Metrics':[[m[0],m[1],metric[m[0]]]for m in c['metrics']],'Decisions':work,'Summary':summary}
