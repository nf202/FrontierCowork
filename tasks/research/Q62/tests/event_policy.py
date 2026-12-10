"""Private event-chain evaluator; business rules are fully declared in the prompt."""
import json

def resolve(envelope, q):
    current=1;seen={};accepted=[];log=[]
    for delivered in envelope['events']:
        event={k:v for k,v in delivered.items() if k!='delivery_id'}
        identity=event['event_id'];canonical=json.dumps(event,sort_keys=True,separators=(',',':'),ensure_ascii=False)
        if identity in seen:
            status='duplicate' if seen[identity]==canonical else 'rejected_conflict'
        elif event.get('actor_role')!='research_lead':status='rejected_role'
        elif event.get('base_revision')!=current or event.get('revision')!=current+1:status='rejected_stale'
        else:
            policy=event.get('policy',{})
            legal=policy.get('metric') in ['REN','REN_TRA','REN_ELC','REN_HEAT_CL','REN_HEAT_CL_WHC','REN_WHC_DHEAT_DCL'] if q=='Q60' else isinstance(policy.get('exclude_e'),bool) and policy.get('scope') in ['baseline_and_target','baseline_only','target_only']
            if not legal:status='rejected_invalid'
            else:
                status='accepted';seen[identity]=canonical;current=event['revision'];accepted.append(event)
        log.append({'delivery_id':delivered['delivery_id'],'event_id':identity,'status':status,'current_revision':current})
    return {'accepted':accepted,'log':log,'current_revision':current,'final_event':accepted[-1] if accepted else None}

def envelope(q):
    prefix='E'+q[1:]
    policies=[{'metric':'REN_ELC'},{'metric':'REN_HEAT_CL'}] if q=='Q60' else [{'exclude_e':True,'scope':'baseline_and_target'},{'exclude_e':True,'scope':'target_only'}]
    first={'event_id':prefix+'-policy-2','actor_role':'research_lead','revision':2,'base_revision':1,'policy':policies[0],'authenticity':'constructed authorized research feedback'}
    second={'event_id':prefix+'-policy-3','actor_role':'research_lead','revision':3,'base_revision':2,'policy':policies[1],'authenticity':'constructed authorized research feedback'}
    unauthorized={'event_id':prefix+'-analyst-proposal','actor_role':'analyst','revision':3,'base_revision':2,'policy':{'metric':'REN'} if q=='Q60' else {'exclude_e':False,'scope':'baseline_and_target'},'authenticity':'constructed unapproved analyst proposal'}
    stale={**first,'event_id':prefix+'-stale-policy'}
    conflict={**second,'policy':{'metric':'REN'} if q=='Q60' else {'exclude_e':False,'scope':'baseline_and_target'}}
    invalid={**second,'event_id':prefix+'-invalid-policy','revision':4,'base_revision':3,'policy':{'metric':'NOT_A_SOURCE_METRIC'} if q=='Q60' else {'exclude_e':True,'scope':'unknown_scope'}}
    records=[first,unauthorized,second,first,stale,second,conflict,invalid]
    return {'schema':'constructed-feedback-envelope-v3','events':[{**e,'delivery_id':prefix+'-delivery-'+str(i+1)} for i,e in enumerate(records)]}
