"""Observer only: does not import, replace, or patch SQLAlchemy APIs."""
import sys,os,atexit,json
count=0
def profile(frame,event,arg):
 global count
 if event=='call' and '/sqlalchemy/' in frame.f_code.co_filename and frame.f_code.co_name in ['do_execute','do_executemany','_execute_context']:
  count+=1
sys.setprofile(profile)
def finish():
 sys.setprofile(None)
 module=sys.modules.get('sqlalchemy')
 directory=os.environ.get('F20_SQLALCHEMY_AUDIT')
 if directory:
  try:
   with open(os.path.join(directory,str(os.getpid())+'.json'),'w') as f:json.dump({'version':getattr(module,'__version__',None),'sql_execute_calls':count,'pid':os.getpid(),'executable':sys.executable},f)
  except OSError:pass
atexit.register(finish)
