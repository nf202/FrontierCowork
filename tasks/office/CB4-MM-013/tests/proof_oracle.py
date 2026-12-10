from energy_oracle import selected,rnd
def evaluate(c):
    f={r[0]:r[2]for r in c['facts']};rec=selected(c['records'],c['cutoff']);rates={r[0]:r[1:]for r in c['rates']};out=[];end=0;used=set();done=dict(c.get('artifact_checks',[]))
    for item in c['items']:
        key,second,third=item;r=rec[key];v,a,b=r[4:];rev=r[1]
        if c['kernel']=='proofrelease':
            code=f[third];duration,fee=rates[code];start=finish=cost=performed=0
            status='CANCELLED'if code=='STET'else'QUERY HOLD'if code=='QUERY'else'AUTH HOLD'if a!=1 else'RELEASED'if b==1 else'ACCEPTANCE HOLD'
            if status in['RELEASED','ACCEPTANCE HOLD']:start=max(v,end);finish=start+duration;end=finish;cost=fee;performed=1
            out.append([key,second,code,rev,v,start,finish,status,cost,performed])
        else:
            code=f[second];duration,fee=rates[code];claimed=v*a
            status='NONCHARGEABLE'if code=='STET'else'QUERY HOLD'if code=='QUERY'else'REWORK HOLD'if done[second]!=1 else'ACCEPTANCE HOLD'if b!=1 else'DUPLICATE'if second in used else'CERTIFY'
            gross=fee if status=='CERTIFY'else 0
            if gross:used.add(second)
            retention=rnd(gross*.1,2);payable=gross-retention
            out.append([key,second,third,rev,code,status,claimed,gross,retention,payable,claimed-gross])
    gi=1 if c['kernel']=='proofrelease'else 2;groups=list(dict.fromkeys(r[gi]for r in c['items']));summary=[]
    for g in groups:
        rows=[r for r in out if r[gi]==g]
        if c['kernel']=='proofrelease':
            holds=sum(r[7]not in['RELEASED','CANCELLED']for r in rows);summary.append([g,sum(r[7]=='RELEASED'for r in rows),holds,sum(r[8]for r in rows),'HOLD'if holds else'READY'])
        else:summary.append([g,sum(r[7]for r in rows),sum(r[8]for r in rows),sum(r[9]for r in rows),sum(r[10]for r in rows)])
    return{'Decisions':out,'Summary':summary}
