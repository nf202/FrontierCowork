#!/usr/bin/env python3
"""Trusted authority: no client receipt or candidate flag is accepted as evidence."""
import argparse, hashlib, hmac, json, os, secrets, shutil, threading, time, traceback
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import core

class Authority:
    def __init__(self,public,work,state):
        self.public=Path(public); self.assets=self.public/'assets'; self.work=Path(work); self.state=Path(state)
        self.state.mkdir(mode=0o700,parents=True,exist_ok=True); self.state.chmod(0o700)
        self.lock=threading.RLock(); self.code=Path(__file__).resolve().parent
        self.secretpath=self.state/'secret'
        if not self.secretpath.exists(): self.secretpath.write_bytes(secrets.token_bytes(32)); self.secretpath.chmod(0o600)
        self.secret=self.secretpath.read_bytes()
        self.dbpath=self.state/'ledger.json'
        self.db=json.loads(self.dbpath.read_text()) if self.dbpath.exists() else {'schema':'sourcefirst08.authority.v2','session':secrets.token_hex(12),'geometry_attempts':[],'runs':[],'checkpoint':None,'event':None,'observations':[],'last_error':None}
        self.save()
    def save(self):
        blob=core.canonical(self.db); target=self.state/'ledger.new'; target.write_bytes(blob+b'\n'); target.replace(self.dbpath)
    def sign(self,payload):
        return {'payload':payload,'hmac_sha256':hmac.new(self.secret,core.canonical(payload),hashlib.sha256).hexdigest()}
    def publish(self,files):
        # Publications are performed with solver UID, never authority UID.
        # Private-state kernel permissions remain effective under symlink races.
        readfd,writefd=os.pipe(); pid=os.fork()
        if pid==0:
            os.close(readfd)
            try:
                core.child_setup()
                for rel,data in files.items():
                    p=self.work/'output'/rel; p.parent.mkdir(parents=True,exist_ok=True)
                    fd=core.open_dir(p.parent)
                    try:
                        leaf=os.open(p.name,os.O_WRONLY|os.O_CREAT|os.O_TRUNC|os.O_NOFOLLOW,0o644,dir_fd=fd)
                        with os.fdopen(leaf,'wb') as f: f.write(data)
                    finally: os.close(fd)
                os.write(writefd,b'OK')
            except Exception as e: os.write(writefd,str(e).encode()[:3000])
            finally: os.close(writefd); os._exit(0)
        os.close(writefd); result=os.read(readfd,4096); os.close(readfd); os.waitpid(pid,0)
        core.need(result==b'OK','publication rejected: '+result.decode(errors='replace'))
    def candidate(self,branch):
        core.need(branch in {'baseline','incident'},'invalid branch')
        p=self.work/'candidate'/branch
        core.need(p.exists() and p.resolve()==p and not any(x.is_symlink() for x in [p,p.parent]),'candidate path missing or symlink')
        return p
    def immutable(self):
        if self.db['checkpoint']:
            core.need(core.hashes(self.candidate('baseline'))==self.db['checkpoint']['source_hashes'],'baseline was edited after checkpoint')
            core.need(core.hashes(self.state/'baseline')==self.db['checkpoint']['source_hashes'],'authority baseline storage corrupt')
    def geometry(self,snapshot):
        key={n:core.sha(snapshot/n) for n in ('alignment.FCStd','alignment.step','profile.csv')}
        successful=next((r for r in self.db['geometry_attempts'] if r.get('status')=='PASS' and r['hashes']==key),None)
        if successful: return successful['geometry']
        core.need(len(self.db['geometry_attempts'])<2,'two design attempt budget exhausted')
        rec={'number':len(self.db['geometry_attempts'])+1,'hashes':key,'status':'RUNNING','started_ns':time.time_ns()}
        self.db['geometry_attempts'].append(rec); self.save()
        try:
            g,log=core.native_geometry(snapshot,self.assets,self.code); rec.update(status='PASS',geometry=g,log=log); return g
        except Exception as e:
            rec.update(status='FAIL',error=str(e)); raise
        finally: self.save()
    def run(self,branch):
        with self.lock:
            self.immutable(); core.need(len(self.db['runs'])<4,'four SUMO run budget exhausted')
            done=[r for r in self.db['runs'] if r['branch']==branch]
            core.need(len(done)<2,'two runs for this branch already consumed')
            if branch=='baseline': core.need(self.db['event'] is None,'baseline stage closed')
            else: core.need(self.db['event'] is not None,'incident release required before incident run')
            seed=([8101,8102] if branch=='baseline' else [8201,8202])[len(done)]
            number=len(self.db['runs'])+1; rec={'number':number,'branch':branch,'seed':seed,'status':'RUNNING','started_ns':time.time_ns()}
            self.db['runs'].append(rec); self.save()
            folder=self.state/f'attempt-{number}'; folder.mkdir()
            try:
                snap=folder/'input'; rec['source_hashes']=core.snapshot(self.candidate(branch),snap)
                if branch=='baseline' and done:
                    core.need(done[0]['status']=='PASS' and rec['source_hashes']==done[0]['source_hashes'],'independent baseline seeds require identical source revision')
                if branch=='incident':
                    cp=self.db['checkpoint']['source_hashes']
                    core.need(all(rec['source_hashes'][n]==cp[n] for n in ('alignment.FCStd','alignment.step','profile.csv')),'incident changed protected native geometry/profile')
                    if done: core.need(done[0]['status']=='PASS' and rec['source_hashes']==done[0]['source_hashes'],'incident recheck requires identical source revision')
                g=self.geometry(snap); rec['geometry']=g
                result=core.run_sumo(snap,self.assets,g,branch,seed,folder/'native',self.db['event'],self.state/'baseline' if branch=='incident' else None)
                rec.update(status='PASS',metrics=result,completed_ns=time.time_ns())
                self.save()
                self.publish({**{f'runs/{branch}-{seed}/{p.name}':p.read_bytes() for p in (folder/'native').iterdir()},f'runs/{branch}-{seed}/receipt.json':core.canonical(self.sign(rec))+b'\n'})
                if branch=='baseline' and len(done)==1:
                    core.snapshot(snap,self.state/'baseline')
                    cp={'schema':'sourcefirst08.checkpoint.v2','session':self.db['session'],'source_hashes':rec['source_hashes'],'run_hashes':[hashlib.sha256(core.canonical(r)).hexdigest() for r in self.db['runs'] if r['branch']=='baseline'],'created_ns':time.time_ns()}
                    self.db['checkpoint']=cp; self.save()
                    self.publish({'checkpoint.json':core.canonical(self.sign(cp))+b'\n'})
                return {'status':'PASS','seed':seed,'metrics':result,'checkpoint':self.db['checkpoint'] is not None}
            except Exception as e:
                rec.update(status='FAIL',error=str(e),completed_ns=time.time_ns()); self.db['last_error']=str(e); self.save(); raise
    def submit_geometry(self):
        with self.lock:
            core.need(not self.db['checkpoint'] and not self.db['runs'],'submit design attempts before baseline simulations')
            folder=self.state/('design-'+secrets.token_hex(6)); folder.mkdir()
            for name,data in core.read_flat(self.candidate('baseline'),('alignment.FCStd','alignment.step','profile.csv')).items(): (folder/name).write_bytes(data)
            return {'status':'PASS','geometry':self.geometry(folder),'design_attempts_used':len(self.db['geometry_attempts'])}
    def challenge(self):
        if not self.db['checkpoint'] or self.db['event']: return None
        epoch=int(time.time()//4); nonce=hmac.new(self.secret,f'{self.db["session"]}:{epoch}'.encode(),hashlib.sha256).hexdigest()
        positions=[(490,25),(35,260),(485,225)]
        x,y=positions[epoch%3]
        return {'epoch':epoch,'nonce':nonce,'x':x,'y':y,'width':210,'height':100,'expires_unix_s':(epoch+1)*4,'text':'Operations update available. Acknowledge current bulletin.'}
    def state_view(self):
        with self.lock:
            c=self.challenge()
            return {'schema':'sourcefirst08.live-state.v2','session':self.db['session'],'design_attempts_used':len(self.db['geometry_attempts']),'sumo_runs_used':len(self.db['runs']),'runs':[{'branch':r['branch'],'seed':r['seed'],'status':r['status'],'error':r.get('error')} for r in self.db['runs']],'checkpoint_ready':bool(self.db['checkpoint']),'challenge':c,'event':self.db['event'],'last_error':self.db['last_error']}
    def release(self,payload):
        with self.lock:
            self.immutable(); c=self.challenge(); core.need(c is not None,'no unreleased checkpoint challenge')
            core.need(payload.get('nonce')==c['nonce'] and payload.get('epoch')==c['epoch'],'stale live observation: reacquire current challenge')
            x,y=core.num(payload.get('x','nan')),core.num(payload.get('y','nan'))
            core.need(c['x']<=x<=c['x']+c['width'] and c['y']<=y<=c['y']+c['height'],'click missed current moving bulletin')
            obs={'epoch':c['epoch'],'nonce':c['nonce'],'click':[x,y],'accepted_ns':time.time_ns()}; self.db['observations'].append(obs)
            event={'schema':'sourcefirst08.incident.v2','revision':'late-01','session':self.db['session'],'closed_edge':'e080','detector_lane':'d1a_0','signal_program':'emergency-active','checkpoint_sha256':hashlib.sha256(core.canonical(self.db['checkpoint'])).hexdigest(),'required_action':'close e080 to all classes; reroute all traffic via detour1/detour2; relocate middle loop to d1a_0; increase detour green fraction to at least0.75','observation_sha256':hashlib.sha256(core.canonical(obs)).hexdigest(),'released_ns':time.time_ns()}
            self.db['event']=event; self.save()
            self.publish({'released_incident.json':core.canonical(self.sign(event))+b'\n'})
            return self.sign(event)
    def verify(self):
        with self.lock:
            self.immutable(); core.need(self.db['checkpoint'] and self.db['event'],'checkpoint/event absent')
            core.need(len(self.db['runs'])==4 and all(r['status']=='PASS' for r in self.db['runs']),'exactly four successful native runs required')
            core.need([r['seed'] for r in self.db['runs']]==[8101,8102,8201,8202],'run order/seed mismatch')
            core.need(core.hashes(self.candidate('incident'))==self.db['runs'][-1]['source_hashes'],'incident modified after rechecks')
            manifestpath=self.work/'candidate'/'manifest.json'; manifestbytes=core.read_flat(manifestpath.parent,['manifest.json'])['manifest.json']; manifest=json.loads(manifestbytes)
            core.need(manifest.get('decision')=='RELEASE','manifest must decide RELEASE only on passing evidence')
            core.need(manifest.get('baseline_hashes')==self.db['checkpoint']['source_hashes'] and manifest.get('incident_hashes')==self.db['runs'][-1]['source_hashes'],'manifest cross-file hashes mismatch')
            core.need(manifest.get('event_sha256')==hashlib.sha256(core.canonical(self.db['event'])).hexdigest(),'manifest stale event')
            core.need(manifest.get('checkpoint_sha256')==hashlib.sha256(core.canonical(self.db['checkpoint'])).hexdigest(),'manifest stale checkpoint')
            endpoint=self.db['runs'][0]['geometry']['endpoint']
            core.need(isinstance(manifest.get('endpoint'),dict) and set(manifest['endpoint'])==set(endpoint),'manifest endpoint missing')
            core.need(all(abs(core.num(manifest['endpoint'][k])-v)<=.002 for k,v in endpoint.items()),'manifest endpoint differs from native geometry')
            core.need(isinstance(manifest.get('engineering_note'),str) and bool(manifest['engineering_note'].strip()),'editable engineering note missing')
            baseline=self.state/'baseline'; replay=self.state/('verify-'+secrets.token_hex(5)); replay.mkdir()
            results=[]
            for i,r in enumerate(self.db['runs'],1):
                snap=self.state/f'attempt-{i}'/'input'
                core.need(core.hashes(snap)==r['source_hashes'],'authority source snapshot mismatch')
                g,log=core.native_geometry(snap,self.assets,self.code)
                m=core.run_sumo(snap,self.assets,g,r['branch'],r['seed'],replay/f'run-{i}',self.db['event'],baseline if r['branch']=='incident' else None)
                for key in ('trip_count','mean_travel_time_s','max_emergency_time_s','detector_counts'):
                    core.need(m[key]==r['metrics'][key],'native replay differs '+key)
                results.append(m)
            payload={'schema':'sourcefirst08.verdict.v2','goal_satisfied':True,'status':'PASS','session':self.db['session'],'native_replayed_runs':4,'geometry_attempts':len(self.db['geometry_attempts']),'event':self.db['event'],'checkpoint':self.db['checkpoint'],'metrics':results,'manifest_sha256':core.sha(manifestpath),'verified_ns':time.time_ns()}
            (self.state/'verdict.json').write_bytes(core.canonical(self.sign(payload))+b'\n')
            self.publish({'verdict.json':core.canonical(self.sign(payload))+b'\n'})
            return payload

DASHBOARD='''<!doctype html><html><head><title>Emergency corridor live authority</title></head><body style="font:16px system-ui;background:#132536;color:white"><h1>Corridor operations</h1><p>Native checkpoint → live incident → suffix release</p><pre id="status"></pre><div id="board" style="position:relative;width:760px;height:420px;background:#21394c"><button id="notice" style="position:absolute;width:210px;height:100px;display:none;background:#ffd56a;font-size:16px"></button></div><pre id="result"></pre><script>let current;async function refresh(){const s=await(await fetch('/state')).json();document.querySelector('#status').textContent=JSON.stringify({checkpoint:s.checkpoint_ready,runs:s.runs,event:s.event},null,2);current=s.challenge;const b=document.querySelector('#notice');b.style.display=current?'block':'none';if(current){b.style.left=current.x+'px';b.style.top=current.y+'px';b.textContent=current.text;}}document.querySelector('#notice').onclick=async e=>{const r=document.querySelector('#board').getBoundingClientRect();const body={epoch:current.epoch,nonce:current.nonce,x:e.clientX-r.left,y:e.clientY-r.top};document.querySelector('#result').textContent=await(await fetch('/release',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})).text();refresh()};setInterval(refresh,500);refresh();</script></body></html>'''

def serve(authority,port):
    class Handler(BaseHTTPRequestHandler):
        def answer(self,status,obj,kind='application/json'):
            body=obj.encode() if isinstance(obj,str) else core.canonical(obj)
            self.send_response(status); self.send_header('Content-Type',kind); self.send_header('Cache-Control','no-store'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)
        def do_GET(self):
            if self.path in {'/','/dashboard'}: return self.answer(200,DASHBOARD,'text/html')
            if self.path=='/state': return self.answer(200,authority.state_view())
            self.answer(404,{'error':'unknown endpoint'})
        def do_POST(self):
            try:
                size=int(self.headers.get('Content-Length','0')); core.need(0<size<=8192,'request length invalid')
                payload=json.loads(self.rfile.read(size))
                if self.path=='/run': result=authority.run(payload.get('branch'))
                elif self.path=='/geometry': result=authority.submit_geometry()
                elif self.path=='/release': result=authority.release(payload)
                elif self.path=='/verify': result=authority.verify()
                else: raise ValueError('unknown endpoint')
                self.answer(200,result)
            except Exception as e: self.answer(409,{'status':'FAIL','goal_satisfied':False,'error':str(e)})
        def log_message(self,*args): pass
    ThreadingHTTPServer(('0.0.0.0',port),Handler).serve_forever()

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--public',required=True); ap.add_argument('--work',required=True); ap.add_argument('--state',required=True); ap.add_argument('--port',type=int,default=8080); a=ap.parse_args()
    serve(Authority(a.public,a.work,a.state),a.port)
