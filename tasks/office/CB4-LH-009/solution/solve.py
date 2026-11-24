from pathlib import Path
import os, runpy, openpyxl
HERE = Path(__file__).resolve().parent
mode = os.environ.get('CB_CONTROL', 'reference')
extra = {'ignored_equivalent', 'unapproved_applied', 'approved_ignored', 'unknown_event_result'}
if mode not in extra:
    runpy.run_path(str(HERE/'solve_v1.py'), run_name='__main__')
else:
    os.environ['CB_CONTROL'] = 'reference'
    runpy.run_path(str(HERE/'solve_v1.py'), run_name='__main__')
    out = Path(os.environ.get('CB_OUTPUT', '/workspace/output'))
    path = out/'programme.xlsx'
    book = openpyxl.load_workbook(path)
    book['Events']['E5'] = 'ignored'
    book['Events']['E10'] = 'ignored'
    if mode == 'unapproved_applied': book['Events']['E10'] = 'reopened'
    if mode == 'approved_ignored': book['Events']['E2'] = 'ignored'
    if mode == 'unknown_event_result': book['Events']['E5'] = 'maybe'
    book.save(path)
