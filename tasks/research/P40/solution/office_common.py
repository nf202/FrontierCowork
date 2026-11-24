from pathlib import Path
import csv,json,hashlib,subprocess,time,uuid,os
import uno
from com.sun.star.beans import PropertyValue
def prop(k,v):p=PropertyValue();p.Name=k;p.Value=v;return p
def dump(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def csvwrite(p,rows,fields):
    with p.open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
class Office:
    def __enter__(self):
        name='p40_'+uuid.uuid4().hex
        self.proc=subprocess.Popen(['libreoffice','-env:UserInstallation='+Path(os.environ.get('TMPDIR','/tmp'),name).as_uri(),'--headless','--nologo','--nodefault','--norestore','--accept=pipe,name='+name+';urp;StarOffice.ComponentContext'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        ctx=uno.getComponentContext();resolver=ctx.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver',ctx)
        for _ in range(150):
            try:self.ctx=resolver.resolve('uno:pipe,name='+name+';urp;StarOffice.ComponentContext');break
            except Exception:time.sleep(.1)
        else:raise RuntimeError('LibreOffice startup timeout')
        self.desktop=self.ctx.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop',self.ctx)
        return self
    def load(self,path):return self.desktop.loadComponentFromURL(path if str(path).startswith('private:') else Path(path).resolve().as_uri(),'_blank',0,(prop('Hidden',True),prop('MacroExecutionMode',0),prop('UpdateDocMode',0)))
    def __exit__(self,*args):
        self.desktop.terminate()
        try:self.proc.wait(timeout=10)
        except subprocess.TimeoutExpired:self.proc.kill();self.proc.wait()
