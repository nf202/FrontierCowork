from energy_oracle import selected
def evaluate(c):
    f={r[0]:r[2]for r in c['facts']};rec=selected(c['records'],c['cutoff']);out=[];kind=c['kernel'];agent_end=board_end=review_end=0
    queries={}
    for q in c.get('queries',[]):
        key,entity,stage,rev,approved,day,status=q
        if approved=='APPROVED'and day<=c['cutoff']and(key not in queries or rev>queries[key][3]):queries[key]=q
    for item in c['items']:
        key,group_or_edge,third,fourth=item;r=rec[key];v,a,b=r[4:];rev=r[1]
        if kind=='rollback':
            original=f[group_or_edge];implemented=b if a==1 and v<=1 else original
            q=next(x for x in c['quotes']if x[0]==key);choices=[(q[1],'RESTORE A')]if q[3]==1 else[]
            if q[4]==1:choices.append((q[2],'RESTORE B'))
            if implemented==fourth:action='KEEP';final=implemented;hours=cost=0
            elif not choices:action='BLOCKED';final=implemented;hours=cost=0
            else:cost,action=min(choices);final=fourth;hours=1
            out.append([key,group_or_edge,third,rev,original,implemented,action,final,hours,cost])
        elif kind=='queryflow':
            qa=sum(q[1]==key and q[2]==f['AGENT_STAGE']and q[6]=='OPEN'for q in queries.values());qb=sum(q[1]==key and q[2]==f['BOARD_STAGE']and q[6]=='OPEN'for q in queries.values())
            quarterly=1 if third==1 or f['QUARTERLY_ALL']==1 else 0
            status='PACK HOLD'if b!=1 else'QUERY HOLD'if qa+qb else'';af=bf=cost=qh=0
            if not status:
                qh=quarterly;af=max(v+quarterly,agent_end)+a;agent_end=af;bf=max(af,board_end)+2;board_end=bf;status='LATE'if bf>fourth else'READY';cost=a*(140 if f['AGENT_EXTERNAL']==1 else 90)+2*(140 if f['BOARD_EXTERNAL']==1 else 90)+quarterly*90
            out.append([key,group_or_edge,rev,qa,qb,af,bf,status,cost,qh])
        else:
            applicable=[x for x in c['receipts']if x[0]==key and x[1]==v and x[2]==f['UPLOAD_STAGE']and x[4]=='SIGNED'];receipt=max(applicable,key=lambda x:x[3])if applicable else None
            sequence=receipt[3]if receipt else 0;result=receipt[5]if receipt else'NONE';conflict=int((f['FSSC2_EXTERNAL']==1 or f['FSSC3_EXTERNAL']==1)and f['PROSE_INHOUSE']==1)
            status='AUDIT HOLD'if third!=1 else'OWNER HOLD'if conflict and b!=1 else'ALREADY SUBMITTED'if result=='SUCCESS'else'';finish=cost=0
            if not status:finish=review_end+a;review_end=finish;cost=a*110;status='LATE'if finish>fourth else'PREPARE'
            out.append([key,group_or_edge,rev,v,sequence,result,finish,status,cost,conflict])
    group_index=2 if kind=='rollback'else 1;groups=list(dict.fromkeys(r[group_index]for r in c['items']));summary=[]
    for g in groups:
        rows=[r for r in out if r[group_index]==g]
        if kind=='rollback':summary.append([g,sum(r[6]in['RESTORE A','RESTORE B']for r in rows),sum(r[6]=='BLOCKED'for r in rows),sum(r[8]for r in rows),sum(r[9]for r in rows)])
        elif kind=='queryflow':
            n=sum(r[7]in['READY','LATE']for r in rows);summary.append([g,n,len(rows)-n,sum(r[8]for r in rows),max([r[6]for r in rows]+[0])])
        else:summary.append([g,sum(r[7]=='ALREADY SUBMITTED'for r in rows),sum(r[7]in['LATE','PREPARE']for r in rows),sum(r[7]in['AUDIT HOLD','OWNER HOLD']for r in rows),sum(r[8]for r in rows)])
    return{'Decisions':out,'Summary':summary}
