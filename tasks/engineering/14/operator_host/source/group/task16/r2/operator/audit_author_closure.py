#!/usr/bin/env python3
"""Audit an explicit frozen CAM import/geometry closure without native execution."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import stat


def sha(raw):return hashlib.sha256(raw).hexdigest()


def functions(path,names):
    tree=ast.parse(path.read_bytes(),filename=str(path))
    return {node.name:sha(ast.dump(node,include_attributes=False).encode()) for node in tree.body
            if isinstance(node,ast.FunctionDef) and node.name in names}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revision',choices=['v3','v4'],default='v3')
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[1]
    old=root/'evidence/author_v2_cam_inputs';new=root/('evidence/author_'+args.revision+'_cam_inputs')
    prepared=json.loads((root/('evidence/author_'+args.revision+'/prepared_cam.json')).read_text())
    items=[]
    for name,digest in prepared['mounted_input_sha256'].items():
        relative=('operator/'+name.removeprefix('/author/')) if name.startswith('/author/') else ('public/'+name.removeprefix('/public/'))
        path=new/relative;raw=path.read_bytes()
        if sha(raw)!=digest or raw!=(root/relative).read_bytes():raise ValueError('frozen/live hash mismatch: '+name)
        if stat.S_IMODE(path.stat().st_mode)!=0o444:raise ValueError('input file not read-only: '+name)
        imports=[]
        if path.suffix=='.py':
            tree=ast.parse(raw,filename=str(path));compile(tree,str(path),'exec')
            for node in ast.walk(tree):
                if isinstance(node,ast.Import):imports.extend(alias.name for alias in node.names)
                elif isinstance(node,ast.ImportFrom):imports.append(node.module)
        items.append({'mounted_path':name,'sha256':digest,'bytes':len(raw),'imports':sorted(set(imports))})
    target_names={'expected_shape','rounded_rectangle','parameters','placement'}
    before=functions(old/'operator/native/target_geometry.py',target_names)
    after=functions(new/'operator/native/target_geometry.py',target_names)
    editable_before=functions(old/'operator/author_construction.py',{'editable_document'})
    editable_after=functions(new/'operator/author_construction.py',{'editable_document'})
    assert before==after and editable_before==editable_after
    for name in ('drawing_contract.json','dimensions.csv','manufacturing.json','inspection_rig.json','survey_context.obj'):
        assert (old/'public/inputs'/name).read_bytes()==(new/'public/inputs'/name).read_bytes()
    result={'schema':'sf5-16r2-author-closure-audit/v1','native_launched':False,'full_task_goal':False,
            'snapshot':new.name,'bound_files':items,'host_compile_verified':True,
            'geometry_target_ast_unchanged_from_cam_v2':True,'target_function_ast_sha256':after,
            'editable_constructor_unchanged':True,'drawing_dimensions_datums_stock_and_tolerances_unchanged':True,
            'private_closure':['make_witness.py','author_construction.py','native/target_geometry.py','native/machining.py'],
            'public_python_closure':['tools/cad_guard.py','tools/raster.py','tools/render_submission.py'],
            'third_party_runtime_imports':['FreeCAD','Part','numpy','opencamlib'],
            'excluded_guarded_import':{'module':'make_inspection','reason':'exact argv includes --skip-media; include_media is false'},
            'image':'sha256:b7557a4d1d3a58e0a9d36b456814b56e7f1219d527dff90b638ef28f825c5db8'}
    path=root/('evidence/author_'+args.revision+'/closure_audit.json');path.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'bound_files':len(items),'host_compile_verified':True,'geometry_unchanged':True,'native_launched':False}))


if __name__=='__main__':main()
