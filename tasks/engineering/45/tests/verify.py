"""Check both closed native sessions and their protected transport bindings."""
import hashlib,json,re
from pathlib import Path
logs=Path('/logs/verifier');logs.mkdir(parents=True,exist_ok=True)
try:
    author=Path('/run/native-author');verifier=Path('/run/native-verifier')
    for folder in (author,verifier):
        assert not (folder/'INFRA_ERROR.json').exists()
        manifest=json.loads((folder/'EXPORT_MANIFEST.json').read_text())
        for name,expected in manifest.items():
            file=folder/name
            assert not file.is_symlink() and file.is_file()
            data=file.read_bytes()
            assert expected=={'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
    a=json.loads((author/'PHASE_RESULT.json').read_text())
    v=json.loads((verifier/'PHASE_RESULT.json').read_text())
    at=json.loads((author/'TRANSPORT.json').read_text())
    vt=json.loads((verifier/'TRANSPORT.json').read_text())
    expected=json.loads(Path('/tests/EXPECTED_GUI.json').read_text())
    assert a['binding']==v['binding']==at['binding']
    binding=a['binding']
    assert binding['task_id']==expected['task'] and binding['source_sha256']==expected['source_sha256']
    assert binding['public_inventory']==expected['public_inventory']
    assert binding['supervisor_sha256']==expected['supervisor_sha256']
    assert binding['transport_revision']=='isolated-freecad-gui/v1' and binding['external_docker_inspect_claimed'] is False
    assert at['schema']==vt['schema']=='isolated-freecad-gui/v1'
    assert at['final_candidate_processes_frozen'] is True
    assert len({binding['main_identity']['container_id'],binding['author_identity']['container_id'],vt['verifier_identity']['container_id']})==3
    for identity in (binding['main_identity'],binding['author_identity'],vt['verifier_identity']):
        assert re.fullmatch('[0-9a-f]{64}',identity['container_id'])
        assert identity['identity_origin']=='root-startup-kernel-mountinfo/v1' and identity['external_docker_inspect_claimed'] is False
    assert at['author_result_sha256']==hashlib.sha256((author/'PHASE_RESULT.json').read_bytes()).hexdigest()
    assert vt['native_result_sha256']==hashlib.sha256((verifier/'PHASE_RESULT.json').read_bytes()).hexdigest()
    assert a['controlled_children_closed'] and v['controlled_children_closed'] and a['recording_strict_decode'] and v['recording_strict_decode']
    assert a['artifact_files']==v['artifact_files']==vt['cold_input_inventory']
    assert v['status']=='scored' and type(v['strict_pass']) is bool and v['reward']==int(v['strict_pass'])
    (logs/'result.json').write_text(json.dumps({'evaluation_status':'scored','score':v['reward'],
        'transport_revision':'isolated-freecad-gui/v1','details':v},indent=2)+'\n')
    (logs/'reward.txt').write_text(str(v['reward'])+'\n')
except Exception as error:
    (logs/'infra_error.json').write_text(json.dumps({'evaluation_status':'invalid','score':None,
        'type':type(error).__name__,'message':str(error)},indent=2)+'\n')
    raise SystemExit(125)
