"""Small host-only predicate and effective-entry regression, without native reruns."""
import ast
import copy
import hashlib
import json
import pathlib
from types import SimpleNamespace

root=pathlib.Path(__file__).resolve().parent
original=ast.parse((root/'original/check_scene.py').read_text())
revised=ast.parse((root/'tests/revision_evaluator/check_scene.py').read_text())
helper=next(n for n in revised.body if isinstance(n,ast.FunctionDef) and n.name=='no_render_replacement')
namespace={}
exec(compile(ast.Module(body=[helper],type_ignores=[]),'predicate','exec'),namespace)
predicate=namespace['no_render_replacement']
cases=[('no_editor',False,None,True),
       ('truthy_empty_editor',False,SimpleNamespace(sequences_all=[]),True),
       ('nonempty_image_editor',False,SimpleNamespace(sequences_all=[SimpleNamespace(type='IMAGE')]),False),
       ('nonempty_movie_editor',False,SimpleNamespace(sequences_all=[SimpleNamespace(type='MOVIE')]),False),
       ('nonempty_scene_editor',False,SimpleNamespace(sequences_all=[SimpleNamespace(type='SCENE')]),False),
       ('compositor_unchanged_rejection',True,None,False),
       ('compositor_and_empty_editor',True,SimpleNamespace(sequences_all=[]),False)]
results=[]
for name,use_nodes,editor,expected in cases:
    actual=predicate(SimpleNamespace(use_nodes=use_nodes,sequence_editor=editor))
    assert actual==expected,name
    results.append({'case':name,'actual':actual,'expected':expected,'passed':True})
old_call=next(n for n in ast.walk(original) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='require' and len(n.args)>1 and isinstance(n.args[1],ast.Constant) and n.args[1].value=='no compositor/sequencer replacement')
restored=copy.deepcopy(revised)
restored.body=[n for n in restored.body if not (isinstance(n,ast.FunctionDef) and n.name=='no_render_replacement')]
new_call=next(n for n in ast.walk(restored) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='require' and len(n.args)>1 and isinstance(n.args[1],ast.Constant) and n.args[1].value=='no compositor/sequencer replacement')
new_call.args[0]=copy.deepcopy(old_call.args[0])
assert ast.dump(original,include_attributes=False)==ast.dump(restored,include_attributes=False)
assert (root/'original/evaluate.py').read_bytes()==(root/'tests/revision_evaluator/evaluate.py').read_bytes()
assert 'exec python3 /tests/revision_entry.py' in (root/'tests/test.sh').read_text()
entry=(root/'tests/revision_entry.py').read_text()
assert "parent/'revision_evaluator/evaluate.py'" in entry
assert '/private/evaluate.py' not in entry
assert "PRIVATE/'check_scene.py'" in (root/'tests/revision_evaluator/evaluate.py').read_text()
report={'status':'PASS','scope':'Host-only narrow predicate and entrypoint regression; no native/scientific reruns',
        'cases':results,'all_other_scene_ast_unchanged':True,'complete_original_evaluator_bytes_unchanged':True,
        'effective_default_entry':'tests/test.sh -> tests/revision_entry.py -> tests/revision_evaluator/evaluate.py -> tests/revision_evaluator/check_scene.py',
        'same_seal_entry':'tests/scene_reassessment.py compiles the exact original scene/obj_signature/require/load functions',
        'source_sha256':{name:hashlib.sha256((root/name).read_bytes()).hexdigest() for name in
                         ['tests/test.sh','tests/revision_entry.py','tests/revision_evaluator/evaluate.py','tests/revision_evaluator/check_scene.py','tests/scene_reassessment.py','operator/grade_candidate.py','operator/grader_process.py']}}
(root/'evidence/PREDICATE_AND_ENTRY_REGRESSION.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'status':'PASS','cases':len(results),'other_scene_ast_unchanged':True,'entrypoint_resolves_to_revision':True}))
