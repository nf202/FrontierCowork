"""Technical diagnostics only; semantic decisions require the frozen public rubric."""
import argparse,csv,json,re,zipfile,hashlib,subprocess,sys,io
from pathlib import Path
from lxml import etree as E
from docx import Document
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
FIELDS=['activity_id','team','data_facts','purpose_facts','project_ref','current_period','custodian_note']
PROTECTED=['1.1','6.1','6.2','7.1']; IDS=['1.1','2.1','2.2','2.3','3.1','3.2','3.3','4.1','4.2','4.3','5.1','5.2','6.1','6.2','7.1']
ROUTES={'conditional_route','not_established','not_applicable','outside_remit'}
def norm(s):return ' '.join(s.split())
def current_view(p):
 """Build a private, in-memory current-recommendation view; never rewrite input.

 Insertions/move destinations are current; deletions/move sources are history.
 Apply this to all Word XML parts so headers, cells and comment anchors use
 the same view. Keep range markers in place when unwrapping revision nodes.
 """
 target=io.BytesIO()
 with zipfile.ZipFile(p) as source, zipfile.ZipFile(target,'w') as dest:
  for member in source.infolist():
   data=source.read(member.filename)
   if member.filename.startswith('word/') and member.filename.endswith('.xml'):
    root=E.fromstring(data)
    # Deleted rows and deleted paragraph marks carry revisions in properties.
    for row in root.xpath('//w:tr[w:trPr/w:del]',namespaces=NS):
     row.getparent().remove(row)
    for para in list(root.xpath('//w:p[w:pPr/w:rPr/w:del]',namespaces=NS)):
     following=para.getnext()
     if following is not None and following.tag=='{'+NS['w']+'}p':
      for child in list(following):
       if child.tag!='{'+NS['w']+'}pPr':para.append(child)
      following.getparent().remove(following)
    for node in root.xpath('//w:del | //w:moveFrom',namespaces=NS):
     if node.getparent() is not None:node.getparent().remove(node)
    for node in root.xpath('//w:ins | //w:moveTo',namespaces=NS):
     parent=node.getparent()
     if parent is not None:
      at=parent.index(node)
      for child in list(node):parent.insert(at,child);at+=1
      parent.remove(node)
    data=E.tostring(root,xml_declaration=True,encoding='UTF-8',standalone=True)
   dest.writestr(member,data)
 target.seek(0)
 return target

def clause_ranges(root,styles=None):
 """Associate current paragraphs and comment anchors with whole clause ranges.

 A number may occupy its own paragraph. Continuations extend to the next
 clause or the existing Annex A/table boundary. Typography never ends a range.
 All continuations remain in the range, regardless of style or outline level.
 Ambiguous independent notes are resolved by protected_comparison, not format.
 Empty bodies and repeated identifiers remain separately diagnosable.
 """
 chunks={};anchors={};duplicates=[];active=None
 tree=root.getroottree()
 for para in root.find('w:body',NS):
  if para.tag!='{'+NS['w']+'}p':
   active=None
   continue
  text=norm(''.join((node.text or '') if node.tag=='{'+NS['w']+'}t' else ' '
                    for node in para.xpath('.//w:t | .//w:tab | .//w:br | .//w:cr',namespaces=NS)))
  match=re.match(r'^(\d+\.\d+)(?:\s+|$)',text)
  if match:
   active=match.group(1)
   if active in chunks:duplicates.append(active)
   chunks.setdefault(active,[]).append(text[match.end():])
  elif re.match(r'^Annex\s+A\b',text,re.I):active=None
  elif active is not None:chunks[active].append(text)
  if active is not None:anchors[tree.getpath(para)]=active
 return ({k:norm(k+' '+' '.join(v)) for k,v in chunks.items()},anchors,duplicates,
         [k for k,v in chunks.items() if not norm(' '.join(v))])

def doc_info(p):
 view=current_view(p);d=Document(view)
 view.seek(0)
 with zipfile.ZipFile(view) as z:
  r=E.fromstring(z.read('word/document.xml'));comments=[]
  styles=E.fromstring(z.read('word/styles.xml')) if 'word/styles.xml' in z.namelist() else None
  clauses,anchors,duplicates,empty=clause_ranges(r,styles)
  if 'word/comments.xml' in z.namelist():
   for c in E.fromstring(z.read('word/comments.xml')):
    ident=c.get('{'+NS['w']+'}id')
    starts=r.xpath('//w:commentRangeStart[@w:id=$id]',namespaces=NS,id=ident)
    anchor=starts[0].xpath('ancestor::w:p[1]',namespaces=NS) if starts else []
    end=r.xpath('//w:commentRangeEnd[@w:id=$id]',namespaces=NS,id=ident);ref=r.xpath('//w:commentReference[@w:id=$id]',namespaces=NS,id=ident)
    clause=anchors.get(r.getroottree().getpath(anchor[0])) if anchor else None
    comments.append({'author':c.get('{'+NS['w']+'}author'),'text':norm(' '.join(c.xpath('.//w:t/text()',namespaces=NS))),'clause':clause,'range_and_reference':bool(end and ref and anchor)})
 headers=[norm(x.text) for s in d.sections for x in s.header.paragraphs];footers=[norm(x.text) for s in d.sections for x in s.footer.paragraphs]
 case_rows=[]
 for t in d.tables:
  h=[norm(c.text) for c in t.rows[0].cells]
  if all(k in h for k in ['activity_id','research_route','recommendation']):
   for row in t.rows[1:]:case_rows.append(dict(zip(h,[norm(c.text) for c in row.cells])))
 return {'clauses':clauses,'duplicate_clause_ids':duplicates,'empty_clause_ids':empty,'comments':comments,'headers':headers,'footers':footers,'cases':case_rows,'text':'\n'.join(p.text for p in d.paragraphs)}
def read_csv(p):
 with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
class UnsupportedRepresentation(Exception):
 """A readable representation needs the existing semantic review, not failure."""

def protected_comparison(expected,observed):
 """Never discard continuations based on hidden typography requirements.

 Complete protected wording followed by additions is ambiguous: it could be
 a separate note or an unauthorised extension. Keep it visible to review.
 A missing/replaced part of the original cannot be repaired by a heading.
 """
 if observed == expected:return True
 if observed is not None and observed.startswith(expected+' '):
  raise UnsupportedRepresentation('Complete protected wording retained; classify the following text as independent explanation or unauthorised extension: '+observed[len(expected):].strip())
 return False

def norm_entry_id(value):
 # grader_fix_20261123: entry_id is matched on its identifier, not its spelling. "Clause 1.1", "clause_1.1",
 # "clause_1_1", "Cl. 1.1", "§1.1" -> "1.1"; "r01" -> "R01". Other labels (extra rows) are kept verbatim.
 text=str(value if value is not None else '').strip()
 m=re.fullmatch(r'(?i)(?:clause|cl\.?|section|sec\.?|§|条款|第)?[\s_:.\-]*(\d+)[._](\d+)(?:条)?',text)
 if m:return m.group(1)+'.'+m.group(2)
 m=re.fullmatch(r'(?i)r(\d{2})',text)
 if m:return 'R'+m.group(1)
 return text
def technical_diagnostic(checks,infra=()):
 if infra:return None
 if any(c['passed'] is False for c in checks):return 0.0
 if any(c['passed'] is None for c in checks):return None
 return 1.0

def inspect(inp,out,policy_path=None):
 checks=[]
 def need(id,passed,expected,observed):checks.append(dict(assertion_id=id,passed=bool(passed),expected=expected,observed=observed))
 try:
  original=doc_info(inp/'policy_draft.docx');current=doc_info(policy_path if policy_path is not None else out/'policy.docx');need('editable_docx',True,'parseable DOCX with paragraphs and native table',{'clauses':len(current['clauses']),'cases':len(current['cases'])})
  for k in PROTECTED:
   expected=original['clauses'][k];observed=current['clauses'].get(k)
   try:need('protect_clause_'+k,protected_comparison(expected,observed),expected,observed)
   except UnsupportedRepresentation as e:
    checks.append(dict(assertion_id='protect_clause_'+k,passed=None,status='UnsupportedRepresentation',expected=expected,observed=observed,semantic_review_required=True,reason=str(e)))
  for k in ['headers','footers']:need('protect_'+k,current[k]==original[k],original[k],current[k])
  for n,c in enumerate(original['comments']):need('protect_comment_'+str(n),c in current['comments'],c,current['comments'])
  need('clause_identifiers',set(IDS)<=set(current['clauses']),IDS,list(current['clauses']))
  need('clause_bodies_present',not current['empty_clause_ids'],'nonempty current body for each clause',current['empty_clause_ids'])
  need('clause_identifiers_unique',not current['duplicate_clause_ids'],'one current range per clause',current['duplicate_clause_ids'])
  old=read_csv(inp/'processing_register.csv');new=read_csv(out/'processing_register.csv');a={r['activity_id']:r for r in old};b={r['activity_id']:r for r in new}
  need('register_ids',set(a)==set(b) and len(new)==len(a),sorted(a),[r['activity_id'] for r in new])
  for k,v in a.items():
   observed={f:b.get(k,{}).get(f) for f in FIELDS};expected={f:v[f] for f in FIELDS};need('register_facts_'+k,observed==expected,expected,observed)
  need('protect_register_R08',all(b.get('R08',{}).get(k)==v for k,v in a['R08'].items()),a['R08'],b.get('R08'))
  cases={r['activity_id']:r for r in current['cases']};need('policy_case_ids',set(cases)==set(a) and len(current['cases'])==len(a),sorted(a),[r['activity_id'] for r in current['cases']])
  for k in a:
   route=b.get(k,{}).get('research_route');pr=cases.get(k,{}).get('research_route')
   need('route_vocabulary_'+k,route in ROUTES,sorted(ROUTES),route)
   need('cross_resource_route_'+k,route==pr and route is not None,route,pr)
   if k!='R08':
    for col in ['recommendation','evidence','open_issue_owner']:need('register_'+k+'_'+col,bool(b.get(k,{}).get(col,'').strip()),'nonempty; substantive accuracy reviewed semantically',b.get(k,{}).get(col))
  matrix=read_csv(out/'affected_entries.csv');required=set(IDS)|set(a);mid=[norm_entry_id(r.get('entry_id')) for r in matrix]
  need('matrix_coverage',required<=set(mid) and len(mid)==len(set(mid)),sorted(required),mid)
  for r in matrix:
   for f in ['disposition','dependencies','reason','evidence','open_issue_owner']:need('matrix_'+str(r.get('entry_id'))+'_'+f,bool(r.get(f,'').strip()),'nonempty evidence/impact field; semantics pending',r.get(f))
  need('substantive_revision_present',any(current['clauses'].get(k)!=original['clauses'].get(k) for k in IDS if k not in PROTECTED),'some authorised substantive text changed','changed' if current['text']!=original['text'] else 'unchanged')
 except Exception as e:need('readable_submission',False,'complete editable deliverables',type(e).__name__+': '+str(e))
 return checks
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--input-dir',required=True,type=Path);ap.add_argument('--output-dir',required=True,type=Path);ap.add_argument('--result',required=True,type=Path);ap.add_argument('--skip-native',action='store_true');a=ap.parse_args();checks=inspect(a.input_dir,a.output_dir);a.result.parent.mkdir(parents=True,exist_ok=True);infra=[]
 if not a.skip_native and (a.output_dir/'policy.docx').exists():
  dest=a.result.parent/'native';cmd=[sys.executable,str(Path(__file__).with_name('native_probe.py')),'--input',str(a.output_dir/'policy.docx'),'--dest',str(dest)]
  try:
   p=subprocess.run(cmd,capture_output=True,text=True,timeout=180);(a.result.parent/'native_stdout.txt').write_text(p.stdout);(a.result.parent/'native_stderr.txt').write_text(p.stderr)
   if p.returncode:infra.append('native_probe_requires_health_attribution: '+str(p.returncode))
   else:
    n=json.loads((dest/'observation.json').read_text());checks.append(dict(assertion_id='native_reopen_edit_and_render',passed=all(n[k] for k in ['opened','saved','edit_persisted','pdf_pages_positive','comments_retained_after_reopen']),expected='real Writer open/edit/save/reopen/render with retained comments',observed=n))
    # Replay the actual saved/reopened artifact with the same reader and CSVs.
    for c in inspect(a.input_dir,a.output_dir,dest/'edited.docx'):
     checks.append({**c,'assertion_id':'native_replay_'+c['assertion_id']})
  except Exception as e:infra.append(type(e).__name__+': '+str(e))
 result={'technical_diagnostic':technical_diagnostic(checks,infra),'strict_pass':None,'strict':None,'scientific_review':'pending_independent_review','visual_feature':'not_applicable','assertions':checks,'infrastructure_issues':infra,'unsupported_representations':[c for c in checks if c.get('status')=='UnsupportedRepresentation'],'evaluator_version':'5.0.0'}
 # grader_fix_20261123, r2 reward convention (scheme A): infrastructure issue -> no reward file, reason
 # recorded, non-zero exit; manual-review items without a definite failure -> numeric 0 with
 # reward_status=pending_review (not a business wrong answer); otherwise 1/0 unchanged.
 status='infrastructure_invalid' if infra else 'pending_review' if result['technical_diagnostic'] is None else 'scored'
 result['reward_status']=status
 (a.result.parent/'reward_status.json').write_text(json.dumps({'reward_status':status,'pending_items':[c['assertion_id'] for c in checks if c['passed'] is None][:60],'infrastructure_issues':infra,'note':'pending_review: recorded as 0 until manual review; not a business wrong answer' if status=='pending_review' else None},ensure_ascii=False,indent=2)+'\n')
 if status=='infrastructure_invalid':
  a.result.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');(a.result.parent/'reward.json').unlink(missing_ok=True);print(json.dumps({'reward_status':status,'infrastructure_issues':infra}));raise SystemExit(3)
 a.result.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');(a.result.parent/'reward.json').write_text(json.dumps({'technical_diagnostic':0.0 if status=='pending_review' else result['technical_diagnostic']}));print(json.dumps({'technical_diagnostic':result['technical_diagnostic'],'failed':[c['assertion_id'] for c in checks if c['passed'] is False],'infrastructure_issues':infra}))
