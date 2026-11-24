#!/usr/bin/env python3
"""Non-native source and security checks, not an engineering feasibility claim."""
import ast
import importlib.util
import json
from pathlib import Path
import tempfile
import zipfile


def main():
    root=Path(__file__).resolve().parents[1]
    paths=sorted(root.rglob('*.py'))
    for path in paths:ast.parse(path.read_text(),filename=str(path))
    spec=importlib.util.spec_from_file_location('guard_under_test',root/'public/tools/cad_guard.py')
    guard=importlib.util.module_from_spec(spec);spec.loader.exec_module(guard)
    objects=''.join(f'<Object name="Box{i}" type="Part::Box"/>' for i in range(10))
    base=f'<Document><Objects>{objects}</Objects><ObjectData><Object name="Box0">EXTRA</Object></ObjectData></Document>'
    cases={
        'supported_empty_attachment':('<Extensions><Extension type="Part::AttachExtension"/></Extensions><Properties><Property name="Support" type="App::PropertyLinkSubList"><LinkSubList count="0"/></Property><Property name="MapMode" type="App::PropertyEnumeration"><Integer value="0"/></Property><Property name="AttacherType" type="App::PropertyString"><String value="Attacher::AttachEngine3D"/></Property></Properties>',True),
        'python_extension':('<Extensions><Extension type="App::FeaturePython"/></Extensions>',False),
        'nonempty_attachment':('<Property name="Support" type="App::PropertyLinkSubList"><LinkSubList count="1"><Link value="Box1"/></LinkSubList></Property>',False),
        'external_link':('<Property name="Base" type="App::PropertyLink"><Link value="/outside/secret"/></Property>',False),
        'active_expression':('<Property name="ExpressionEngine" type="App::PropertyExpressionEngine"><ExpressionEngine count="1"><Expression path="Length" expression="42"/></ExpressionEngine></Property>',False),
        'custom_engine':('<Property name="AttacherType" type="App::PropertyString"><String value="Custom::PythonEngine"/></Property>',False),
        'active_mapping':('<Property name="MapMode" type="App::PropertyEnumeration"><Integer value="1"/></Property>',False),
    }
    evidence={}
    with tempfile.TemporaryDirectory(prefix='task16r2-static-') as temporary:
        for name,(extra,accepted) in cases.items():
            path=Path(temporary)/(name+'.FCStd')
            with zipfile.ZipFile(path,'w') as archive:archive.writestr('Document.xml',base.replace('EXTRA',extra))
            try:guard.validate(path);actual=True
            except ValueError:actual=False
            evidence[name]={'expected_accept':accepted,'actual_accept':actual,'passed':actual==accepted}
            if actual!=accepted:raise AssertionError(name)
    drawing=json.loads((root/'public/inputs/drawing_contract.json').read_text())
    assert len(drawing['dimensions'])==40 and len(drawing['slots'])==6 and len(drawing['frames'])==6
    used={name for slot in drawing['slots'] for name in slot['dimension_bindings'].values()}|{'D36','D37','D38','D39'}
    assert used=={row['id'] for row in drawing['dimensions']}
    worker=json.loads((root/'operator/native_worker_contract.json').read_text())
    assert len(worker['code_files'])==4
    for name in worker['code_files']:
        tree=ast.parse((root/'operator'/name).read_text())
        assert not any(isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)) and node.name in ('editable_document','make_programs') for node in ast.walk(tree))
    result={'schema':'sf5-16r2-static-checks/v1','goal':False,'full_native_validation':False,
            'syntax_files':len(paths),'all_40_dimension_ids_mapped':True,'guard_cases':evidence,'minimal_worker_author_generator_free':True}
    out=root/'evidence/static_checks_v1.json';out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))


if __name__=='__main__':main()
