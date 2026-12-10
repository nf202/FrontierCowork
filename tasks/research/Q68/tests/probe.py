"""Trace actual Shapely index queries and coverage predicates in each version."""
import collections,json,runpy,sys
from pathlib import Path
import shapely

counts=collections.Counter()
def trace(frame,event,arg):
    if event=='call':
        module=frame.f_globals.get('__name__','')
        if module.startswith('shapely'):counts[module+'.'+frame.f_code.co_name]+=1
    elif event=='c_call':
        module=getattr(arg,'__module__','') or ''
        if module.startswith('shapely'):counts[module+'.'+getattr(arg,'__name__','unknown')]+=1
path=Path(sys.argv[1]);sys.argv=sys.argv[1:];sys.path.insert(0,str(path.parent));sys.setprofile(trace)
try:runpy.run_path(str(path),run_name='__main__')
finally:
    sys.setprofile(None)
    print('Q68_SHAPELY_TRACE='+json.dumps({'shapely_version':shapely.__version__,'calls':dict(counts)},sort_keys=True),flush=True)
