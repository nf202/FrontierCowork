from pathlib import Path
import sys,json,copy,shutil,traceback,zipfile,math
import openpyxl
from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from openpyxl.utils.exceptions import InvalidFileException
from energy_oracle import evaluate
from delta_equivalence import matching_modes
from native_recalc import recalculate
HERE=Path(__file__).parent;LOG=Path('/logs/verifier');LOG.mkdir(parents=True,exist_ok=True)
C=json.loads((HERE/'config.json').read_text());OUT=Path(sys.argv[1])if len(sys.argv)>1 else Path('/workspace/output')
checks=[]
# MM009 public Claim difference permits a coherent signed or absolute convention.
DELTA_MODES={"signed", "absolute"}
SUBMITTED_BASELINE_DELTAS={}
def check(name,ok,detail=''):checks.append({'check':name,'passed':bool(ok),'detail':str(detail)[:2500]})
def same(a,b):
    if isinstance(b,(int,float)):return isinstance(a,(int,float)) and abs(a-b)<max(1e-7,abs(b)*1e-9)
    return str(a or '').strip()==str(b or '').strip()
try:BASE=evaluate(C)
except Exception:
    (LOG/'machine_result.json').write_text(json.dumps({'task_id':C.get('id'),'status':'infrastructure_error','reward':None,'reason':'oracle preflight'})+'\n');(LOG/'reward.txt').unlink(missing_ok=True);raise SystemExit(2)
def compare(path,c):
    global DELTA_MODES
    w=openpyxl.load_workbook(path,data_only=True);e=evaluate(c)
    for sn,rows in e.items():
        err=[]
        if sn not in w:check(sn,False,'missing');continue
        for r,row in enumerate(rows,2):
            for j,v in enumerate(row,1):
                actual=w[sn].cell(r,j).value
                if C['id']=='CB4-MM-009' and sn=='Decisions' and j==7:
                    modes=matching_modes(actual,v)
                    DELTA_MODES &= modes
                    ok=bool(modes)
                    if path.parent.name=='baseline':SUBMITTED_BASELINE_DELTAS[row[0]]=actual
                else:ok=same(actual,v)
                if not ok:err.append(f'{sn}!{w[sn].cell(r,j).coordinate} actual={actual!r} expected={v!r}')
        check(path.parent.name+' '+sn,not err,'; '.join(err))
try:
    x=OUT/'review.xlsx';d=OUT/'decision-note.docx'
    if not x.is_file() or not d.is_file():raise ValueError('Missing required native deliverables')
    w=openpyxl.load_workbook(x,data_only=False)
    for sn in ['Source','Records','Items','Settings','Metrics','Decisions','Summary']:
        if sn not in w:raise ValueError('Missing sheet '+sn)
    check('source observations',all(same(w['Source'].cell(r,1).value,v[0]) and same(w['Source'].cell(r,3).value,v[2])for r,v in enumerate(C['facts'],2)))
    for sn,key in [('Records','records'),('Items','items'),('Tickets','tickets'),('Budgets','budgets')]:
        if key in C:check(sn+' preserved',sn in w and all(same(w[sn].cell(r,j).value,v)for r,row in enumerate(C[key],2)for j,v in enumerate(row,1)))
    check('cutoff baseline',same(w['Settings']['B2'].value,C['cutoff']))
    check('live formulas',sum(cell.data_type=='f'for row in w['Decisions']for cell in row)>0)
    with zipfile.ZipFile(x)as z:check('self contained',not any('vbaProject'in n or n.startswith('xl/externalLinks/')for n in z.namelist()))
    folder=LOG/'baseline';folder.mkdir(exist_ok=True);shutil.copyfile(x,folder/'before.xlsx');compare(recalculate(folder/'before.xlsx',folder/'after.xlsx',folder/'native-logs'),C)
    doc=Document(d);tables=[[[cell.text.strip()for cell in row.cells]for row in table.rows]for table in doc.tables]
    for sn,key in [('Decisions','work_headers'),('Summary','summary_headers')]:
        found=False
        for table in tables:
            if not table or table[0]!=C[key] or len(table)!=len(BASE[sn])+1:continue
            byid={row[0]:row for row in table[1:]};ok=len(byid)==len(BASE[sn])
            for row in BASE[sn]:
                actual=byid.get(row[0],[])
                if len(actual)!=len(row):ok=False;continue
                for column,(a,b) in enumerate(zip(actual,row),1):
                    if C['id']=='CB4-MM-009' and sn=='Decisions' and column==7:
                        # Word must reproduce the submitted baseline convention, not switch signs.
                        b=SUBMITTED_BASELINE_DELTAS.get(row[0],b)
                    if isinstance(b,(int,float)):
                        try:
                            tolerance=(.5*10**(math.floor(math.log10(abs(b)))-5)if b else .0000005)+1e-10*max(1,abs(b))
                            ok=ok and abs(float(a.replace(',',''))-b)<=tolerance
                        except ValueError:ok=False
                    else:ok=ok and same(a,b)
            found=found or ok
        check('Word '+sn+' numeric agreement',found)
    check('Word explanatory prose',sum(len(p.text.split())for p in doc.paragraphs)>=70)
    for probe in C['probes']:
        folder=LOG/probe['name'];folder.mkdir(exist_ok=True);w=openpyxl.load_workbook(x);w[probe['sheet']][probe['cell']]=probe['value'];w.save(folder/'before.xlsx')
        c=copy.deepcopy(C)
        if probe['sheet']=='Settings':c['cutoff']=probe['value']
        else:c['records'][int(probe['cell'][1:])-2][ord(probe['cell'][0])-65]=probe['value']
        compare(recalculate(folder/'before.xlsx',folder/'after.xlsx',folder/'native-logs'),c)
    if C['id']=='CB4-MM-009':check('consistent Claim difference convention',bool(DELTA_MODES),sorted(DELTA_MODES))
    status='passed'if all(r['passed']for r in checks)else'failed'
except (ValueError,zipfile.BadZipFile,InvalidFileException,PackageNotFoundError)as e:status='failed';check('invalid submission',False,repr(e))
except Exception as e:status='infrastructure_error';check('verifier exception',False,repr(e));(LOG/'exception.txt').write_text(traceback.format_exc())
reward=None if status=='infrastructure_error'else int(status=='passed')
(LOG/'machine_result.json').write_text(json.dumps({'task_id':C['id'],'status':status,'reward':reward,'checks':checks,'limitations':['Free explanatory prose presence only; structured factual decisions and live formula behaviour are automatically checked.','No GUI modality-use claim.']},indent=2)+'\n')
if reward is None:(LOG/'reward.txt').unlink(missing_ok=True)
else:(LOG/'reward.txt').write_text(str(reward)+'\n')
print(json.dumps({'status':status,'reward':reward,'failures':[x for x in checks if not x['passed']]}))
if reward is None:raise SystemExit(2)
