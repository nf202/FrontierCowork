"""Read persisted SQLite independently, without assuming the internal table name."""
import sqlite3,json,math
from pathlib import Path

def database_check(folder,exp):
 checks=[];p=Path(folder)/'catalog.sqlite'
 if not p.exists():return [('persistent_sqlite',False,'catalog.sqlite missing')]
 try:
  con=sqlite3.connect('file:'+str(p)+'?mode=ro',uri=True);con.row_factory=sqlite3.Row
  tables=[r[0] for r in con.execute("select name from sqlite_master where type='table'")];candidates=[]
  for table in tables:
   quoted='"'+table.replace('"','""')+'"';cols=[r[1] for r in con.execute('pragma table_info('+quoted+')')]
   if {'id','mag','depth'}.issubset(cols):
    rs=[dict(r) for r in con.execute('select * from '+quoted)];candidates.append((table,rs))
  # Retraction may be stored separately; that is a legitimate preserved-history
  # design under the public contract, not an extra active event.
  retracted=set()
  for table in tables:
   if not any(token in table.lower() for token in ['retract','tombstone','deleted_event']):continue
   quoted='"'+table.replace('"','""')+'"';cols=[r[1] for r in con.execute('pragma table_info('+quoted+')')]
   key=next((name for name in ['event_id','id'] if name in cols),None)
   if key:
    retracted.update(str(r[0]) for r in con.execute('select "'+key+'" from '+quoted))
  con.close();wanted={str(r['id']):r for r in exp['events']};matches=[]
  for table,rs in candidates:
   # A valid implementation may retain tombstones. Honor explicit active/deleted flags.
   def flag(value):
    if value is None:return False
    if value is True or value==1:return True
    if value is False or value==0:return False
    if isinstance(value,str) and value.strip().casefold() in ['true','false','1','0','yes','no']:
     return value.strip().casefold() in ['true','1','yes']
    raise ValueError('Ambiguous activity/retraction flag')
   rs=[r for r in rs if all(flag(r[k]) for k in ['active','is_active'] if k in r)
       and not any(flag(r[k]) for k in ['deleted','retracted','is_deleted','withdrawn','is_withdrawn'] if k in r)
       and str(r['id']) not in retracted]
   mp={str(r['id']):r for r in rs};ok=len(rs)==len(mp) and set(mp)==set(wanted)
   if ok:
    ok=all(all(math.isfinite(float(mp[k][f])) and abs(float(mp[k][f])-float(v[f]))<=1e-6 for f in ['mag','depth']) for k,v in wanted.items())
   matches.append({'table':table,'rows':len(rs),'matches':ok})
  checks.append(('closed_connection_persistent_state',any(m['matches'] for m in matches),matches))
 except Exception as ex:checks.append(('closed_connection_persistent_state',False,str(ex)))
 return checks

def protected_project(folder,initial):
 checks=[]
 try:
  manifest=json.loads((Path(initial)/'project/protected.json').read_text())
  con=sqlite3.connect('file:'+str(Path(folder)/'catalog.sqlite')+'?mode=ro',uri=True);con.row_factory=sqlite3.Row
  notes={r['note_id']:dict(r) for r in con.execute('SELECT * FROM research_notes')}
  protected=all(note['note_id'] in notes and all(notes[note['note_id']].get(k)==v for k,v in note.items()) for note in manifest['research_notes'])
  checks.append(('retained_research_annotations',protected,None))
  metadata={r['key']:r['value'] for r in con.execute('SELECT key,value FROM project_metadata')}
  checks.append(('retained_project_metadata',all(metadata.get(k)==v for k,v in manifest['project_metadata'].items()),None))
  checks.append(('retained_foreign_key_relationships',con.execute('PRAGMA foreign_key_check').fetchall()==[],None))
  con.close()
 except Exception as ex:checks.append(('retained_project_structure',False,str(ex)))
 return checks

def add_handoff_note(folder):
 """A declared editor change made after initialize; catches destructive resets."""
 con=sqlite3.connect(str(Path(folder)/'catalog.sqlite'));con.row_factory=sqlite3.Row
 note=con.execute('SELECT event_id FROM research_notes ORDER BY note_id LIMIT 1').fetchone()
 row={'note_id':'V4-CONTINUATION-NOTE','event_id':note['event_id'],
      'note':'Constructed continuation probe: preserve this annotation across initialize/apply/export.',
      'author':'constructed_research_editor'}
 con.execute('INSERT INTO research_notes (note_id,event_id,note,author) VALUES (:note_id,:event_id,:note,:author)',row)
 con.commit();con.close();return row

def note_preserved(folder,expected_note):
 try:
  con=sqlite3.connect('file:'+str(Path(folder)/'catalog.sqlite')+'?mode=ro',uri=True);con.row_factory=sqlite3.Row
  row=con.execute('SELECT * FROM research_notes WHERE note_id=?',(expected_note['note_id'],)).fetchone();con.close()
  return row is not None and all(row[k]==v for k,v in expected_note.items())
 except (sqlite3.Error,KeyError):return False

def restart_sequence(source,folder,code,versions,execute,compare):
 """Each operation is a real fresh interpreter on the same persisted database."""
 from expected import quake
 source=Path(source);folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
 batches=json.loads((source/'batches.json').read_text());checks=[]
 def need(name,ok,detail=None):checks.append((name,bool(ok),detail))
 def call(operation,version,index=None):
  cmd=[version,str(code),'--input-dir',str(source),'--output-dir',str(folder),
       '--stage','complete','--prior-dir',str(folder),'--operation',operation]
  if index is not None:cmd+=['--batch-index',str(index)]
  ok=execute(cmd);need('fresh_process_'+operation+('_'+str(index) if index is not None else '')+':'+Path(version).parent.parent.name,ok)
  return ok
 editor_office_note=None
 def office_note_preserved():
  if editor_office_note is None:return True
  try:
   from office_handoff import note_texts
   return editor_office_note in note_texts(folder)
  except Exception:return False
 def verify(exp,name,note=None):
  for ident,ok,detail in database_check(folder,exp)+protected_project(folder,source):need(name+':'+ident,ok,detail)
  if note is not None:need(name+':editor_note_survives',note_preserved(folder,note))
  if editor_office_note is not None:need(name+':office_editor_note_survives',office_note_preserved())
  compare(json.loads((folder/'result.json').read_text())['tables'],exp,name+':export')
 if not call('initialize',versions[0]):return checks
 if not call('export',versions[0]):return checks
 verify(quake(source,[]),'initial')
 note=None
 for index,_ in enumerate(batches):
  version=versions[0] if index==0 else versions[-1]
  if not call('apply',version,index):return checks
  if not call('export',version):return checks
  verify(quake(source,batches[:index+1]),'after_batch_'+str(index),note)
  if index==0:
   # V5 explicitly places both editor changes after the first successful batch.
   import shutil
   note=add_handoff_note(folder)
   helper=folder/'_independent_office_note.py';shutil.copy2('/tests/office_probe.py',helper)
   okay=execute(['/usr/bin/python3',str(helper),'--folder',str(folder),'--mode','add-note','--result',str(folder/'_office_editor_note.json')])
   need('editor_adds_office_note',okay)
   if not okay:return checks
   editor_office_note=json.loads((folder/'_office_editor_note.json').read_text())['edit']['note']
   if not call('initialize',versions[0]):return checks
   need('reinitialize_keeps_editor_note',note_preserved(folder,note))
   need('reinitialize_keeps_office_editor_note',office_note_preserved())
 if not call('initialize',versions[-1]):return checks
 if not call('export',versions[-1]):return checks
 verify(quake(source),'final_reinitialize',note)
 need('transaction_log_delivered',(folder/'transaction_log.json').is_file())
 return checks
