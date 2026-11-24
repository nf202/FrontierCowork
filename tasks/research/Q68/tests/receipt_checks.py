"""Semantic version/command association; self-reports never replace runtime probes."""
import re
import shlex
from pathlib import PurePosixPath

VERSIONS={'old_version':('/opt/shapely18/bin/python','1.8.5.post1'),
          'new_version':('/opt/shapely20/bin/python','2.0.6')}

def label_of(value):
    if not isinstance(value,str):return None
    value=value.strip()
    for name,(exe,version) in VERSIONS.items():
        if value in [name,exe,version,'Shapely '+version,'shapely '+version]:return name
    return None

def version_receipts(value):
    """Accept labeled maps, arrays and wrapper objects, but require actual pairs."""
    found=[];invalid=False
    def visit(node,inherited=None):
        nonlocal invalid
        if isinstance(node,list):
            for row in node:visit(row,inherited)
            return
        if not isinstance(node,dict):return
        command=node.get('command',node.get('cmd',node.get('argv')))
        if command is not None:
            if isinstance(command,str):
                try:argv=shlex.split(command)
                except ValueError:invalid=True;return
            elif isinstance(command,list) and all(isinstance(x,str) for x in command):argv=command
            else:invalid=True;return
            # Auxiliary probes may coexist with the two required pipeline runs.
            if not any(PurePosixPath(x).name=='pipeline.py' for x in argv[1:]):return
            labels={inherited} if inherited else set()
            for key in ['name','label','version_label','version','shapely_version','interpreter','python','executable']:
                if key in node:
                    label=label_of(node[key])
                    if label:labels.add(label)
                    elif key in ['version_label','version','shapely_version']:invalid=True
            # A pinned executable is itself a precise version identifier.
            if argv and label_of(argv[0]):labels.add(label_of(argv[0]))
            if len(labels)!=1 or not argv:
                invalid=True;return
            label=next(iter(labels))
            if any(argv[0]==exe and name!=label for name,(exe,_) in VERSIONS.items()):invalid=True;return
            found.append(label)
            return
        for key,row in node.items():visit(row,label_of(key) or inherited)
    visit(value)
    return not invalid and set(found)==set(VERSIONS)

def diagnostic_records(value):
    if isinstance(value,list):
        result={}
        for row in value:
            if not isinstance(row,dict):raise ValueError('diagnostic rows must be objects')
            names=[row[k] for k in ['name','label','version_label'] if k in row]
            if not names or any(n!=names[0] for n in names) or names[0] not in VERSIONS or names[0] in result:
                raise ValueError('missing, conflicting, duplicate or unknown diagnostic label')
            result[names[0]]=row
    elif isinstance(value,dict):result=value
    else:raise ValueError('diagnostics must identify both versions')
    for label in VERSIONS:
        row=result.get(label)
        if not isinstance(row,dict):raise ValueError('missing diagnostic record '+label)
        if any(row[k]!=label for k in ['name','label','version_label'] if k in row):raise ValueError('diagnostic key and label disagree')
        if not all(isinstance(row.get(k),str) for k in ['shapely_version','stdout','stderr']) or type(row.get('exit_code')) is not int:
            raise ValueError('invalid diagnostic fields '+label)
    return result
