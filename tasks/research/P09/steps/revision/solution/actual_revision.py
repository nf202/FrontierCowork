"""Revise host-collected bytes. No historical rebuild, Office process or receipt writer.

The host must publish its existing installed receipt AFTER independent readback,
root-owned and not writable by research. That transport addition needs separate
integration review; parsing this copy cannot prove the host lifecycle itself.
"""
import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import zipfile
import xml.etree.ElementTree as ET
from xml.parsers import expat
from native_io import N, q, cell, latest_values, read_source, write_csv, write_odt


class DeliveryError(Exception):
    pass


def require(ok, reason):
    if not ok:
        raise DeliveryError(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode()


def host_owned(path):
    """No untrusted override in the CLI. Tests mock this boundary explicitly."""
    path = Path(os.path.abspath(path))
    for item in [path, *path.parents]:
        s = item.lstat()
        require(not stat.S_ISLNK(s.st_mode), 'host path contains link')
        require(s.st_uid == 0 and not s.st_mode & 0o022,
                'host receipt/history/payload or ancestor is agent-writable')
        require(stat.S_ISREG(s.st_mode) or stat.S_ISDIR(s.st_mode), 'special host file')
        if stat.S_ISREG(s.st_mode):
            require(s.st_nlink == 1, 'linked host file')


def inventory(root):
    require(root.is_dir() and not root.is_symlink(), 'draft directory missing or linked')
    result = {}
    for p in sorted(root.rglob('*')):
        require(not p.is_symlink(), 'draft contains link')
        if p.is_dir():
            continue
        require(p.is_file() and p.stat().st_nlink == 1, 'draft contains special/linked file')
        result[p.relative_to(root).as_posix()] = p.read_bytes()
    return result


def read_delivery(draft, request, receipt):
    """Validate only already delivered files; never search task/events or future assets."""
    for p in (draft, request, receipt):
        host_owned(p)
    raw = receipt.read_bytes()
    r = json.loads(raw)
    b = r.get('binding', {})
    require(r.get('status') == 'installed' and type(r.get('uid')) is int and r.get('uid') == 0 and
            r.get('synthetic') is False, 'receipt is not a real host installation')
    require(b.get('schema') == 'business-stage-request-binding-v2' and
            b.get('event_id') == 'P09-ED-02' and b.get('role') == 'oracle', 'wrong event/role')
    for k in ('task_hash', 'nonce', 'draft_manifest_sha256',
              'draft_archive_manifest_sha256', 'raw_execution_manifest_sha256',
              'gate_record_sha256', 'budget_proof_sha256', 'notice_hash'):
        require(isinstance(b.get(k), str) and re.fullmatch('[a-f0-9]{64}', b[k]), 'missing receipt binding: '+k)
    require(b.get('cryptographically_random_nonce') == b['nonce'] and
            b['draft_manifest_sha256'] == b['draft_archive_manifest_sha256'], 'inconsistent receipt binding')
    require(b.get('episode_id') and r.get('container_id') and r.get('created_at') and
            re.fullmatch('[a-f0-9]{64}', r.get('request_sha256', '')), 'incomplete receipt identity')
    data = inventory(draft)
    for name in data:
        host_owned(draft/name)
    expected = {'/work/collected/draft/'+n: digest(v) for n, v in data.items()}
    require(expected and b.get('history_hashes') == expected, 'actual history differs from host receipt')
    require(all(r.get('files', {}).get(n) == h for n, h in expected.items()), 'receipt file/history mismatch')
    for n, v in data.items():
        require(r.get('sizes', {}).get('/work/collected/draft/'+n) == len(v), 'history size mismatch')
    payload = request.read_bytes()
    target = '/work/inbox/editor_request.md'
    require(payload.strip() and r.get('files', {}).get(target) == digest(payload) and
            r.get('sizes', {}).get(target) == len(payload), 'delivered request differs from receipt')
    bindings = b.get('payload_source_target_hashes', [])
    # Existing adapter binds this as its list of source/target/hash records.
    require(any(x.get('target') == target and x.get('sha256') == digest(payload)
                for x in bindings if isinstance(x, dict)), 'request not in host payload binding')
    payload.decode('utf-8')
    return data, payload, r, raw


def csv_table(data):
    try:
        rows = list(csv.reader(io.StringIO(data.decode('utf-8-sig'), newline='')))
        if not rows or len(set(rows[0])) != len(rows[0]) or any(len(r) != len(rows[0]) for r in rows[1:]):
            return None
        return rows
    except (UnicodeError, csv.Error):
        return None


def objects(rows):
    return [dict(zip(rows[0], row)) for row in rows[1:]] if rows else []


def observe(data):
    """Read every native XML member, including comments/relations; never execute it."""
    result = {}
    for name, raw in data.items():
        if Path(name).suffix.lower() not in ('.ods', '.odt', '.xlsx', '.docx'):
            continue
        record = {'sha256': digest(raw), 'members': {}, 'xml_members': 0, 'status': 'parsed_for_preservation'}
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                require(len(set(z.namelist())) == len(z.namelist()), 'duplicate package members')
                for info in z.infolist():
                    member = z.read(info)
                    record['members'][info.filename] = digest(member)
                    if info.filename.endswith(('.xml', '.rels')):
                        ET.fromstring(member)
                        record['xml_members'] += 1
        except (zipfile.BadZipFile, ET.ParseError, DeliveryError, RuntimeError, KeyError):
            record['status'] = 'copy_only_independent_native_review_required'
        result[name] = record
    return result


def select_codes(data, manifest, source):
    """Use the actual draft's choice; never re-screen 33 categories as a baseline."""
    valid = {c for y, c in read_source(source)[0]['England']['records'] if y == 2020 and c != 'Total'}
    candidates = []
    if isinstance(manifest, dict) and isinstance(manifest.get('selected_contrast'), str) and manifest['selected_contrast'] in valid:
        candidates.append(('run_manifest.json: selected_contrast', manifest['selected_contrast']))
    table = csv_table(data.get('category_results.csv', b''))
    rows = objects(table)
    selected = {r.get('ewc_code') for r in rows if str(r.get('selected_contrast')).lower() in ('true', '1', 'yes')}
    if len(selected) == 1 and next(iter(selected)) in valid:
        candidates.append(('category_results.csv: selected_contrast', next(iter(selected))))
    choices = {c for _, c in candidates}
    if len(choices) == 1:
        contrast = next(iter(choices))
        return ['10.1'] + ([contrast] if contrast != '10.1' else []), {'status': 'actual_draft_selection', 'evidence': candidates}
    # Equivalent ledgers or an ambiguous/missing choice are not a business veto.
    # Copy and identify them for semantic mapping; do not guess another category.
    return ['10.1'], {'status': 'contrast_unmapped_independent_review_required', 'evidence': candidates,
                     'reason': 'Preserve actual native/ledger choice; no substitute historical selection.'}


def insert_xml(raw, target, fragment):
    """Insert at a namespace-resolved element end without reserializing old XML.

    This preserves original formula prefixes, annotations, tracked changes,
    whitespace, style references and every original byte around the insertion.
    """
    parser = expat.ParserCreate(namespace_separator='|')
    ends = []
    def end(name):
        if name == target:
            ends.append(parser.CurrentByteIndex)
    parser.EndElementHandler = end
    parser.Parse(raw, True)
    require(len(ends) == 1 and raw[ends[0]:ends[0]+2] == b'</', 'unsupported native body structure')
    changed = raw[:ends[0]] + fragment + raw[ends[0]:]
    ET.fromstring(changed)
    return changed


def fragment_xml(element):
    # ElementTree declares only namespaces used; all new styles/formulas are local.
    return ET.tostring(element, encoding='utf-8')


def append_odf(raw, kind, paragraphs=None, tables=None):
    """Add an explicit revision section/sheets, keeping old content untouched."""
    with zipfile.ZipFile(io.BytesIO(raw)) as zin:
        members = {i.filename: zin.read(i) for i in zin.infolist()}
        require(not any('signatures' in n.lower() for n in members), 'signed native: copy only')
        content = members['content.xml']
        root = ET.fromstring(content)
        require(root.find('office:body/office:'+kind, N) is not None, 'unsupported native document')
        if kind == 'text':
            fragments = []
            for i, text in enumerate(paragraphs):
                e = ET.Element(q('text', 'h') if i == 0 else q('text', 'p'))
                if i == 0:
                    e.set(q('text', 'outline-level'), '1')
                e.text = text
                fragments.append(fragment_xml(e))
            added = b''.join(fragments)
        else:
            names = {t.get(q('table', 'name')) for t in root.findall('.//table:table', N)}
            # Uniquely named styles cannot alter any existing cell or column.
            prefix = 'P09Revision'+digest(raw)[:12]
            old_styles = {e.get(q('style','name')) for e in root.iter()}
            while prefix+'Cell' in old_styles:
                prefix += 'X'
            styles = []
            for suffix, family in [('Cell','table-cell'), ('Row','table-row')]:
                st = ET.Element(q('style','style'), {q('style','name'):prefix+suffix, q('style','family'):family})
                if family == 'table-cell':
                    ET.SubElement(st, q('style','table-cell-properties'), {q('fo','wrap-option'):'wrap', q('style','vertical-align'):'top'})
                else:
                    ET.SubElement(st, q('style','table-row-properties'), {q('style','use-optimal-row-height'):'true'})
                styles.append(fragment_xml(st))
            fragments = []
            for number, (name, rows) in enumerate(tables):
                while name in names:
                    name += '_revision'
                names.add(name)
                table = ET.Element(q('table','table'), {q('table','name'):name})
                for i in range(len(rows[0])):
                    sn = prefix+f'C{number}_{i}'
                    st = ET.Element(q('style','style'), {q('style','name'):sn, q('style','family'):'table-column'})
                    width = 12 if len(rows[0]) == 7 and i >= 4 else 5
                    ET.SubElement(st, q('style','table-column-properties'), {q('style','column-width'):str(width)+'cm'})
                    styles.append(fragment_xml(st))
                    ET.SubElement(table, q('table','table-column'), {q('table','style-name'):sn, q('table','default-cell-style-name'):prefix+'Cell'})
                for values in rows:
                    row = ET.SubElement(table, q('table','table-row'), {q('table','style-name'):prefix+'Row'})
                    for v in values:
                        cell(row, v)
                fragments.append(fragment_xml(table))
            content = insert_xml(content, N['office']+'|automatic-styles', b''.join(styles))
            added = b''.join(fragments)
        members['content.xml'] = insert_xml(content, N['office']+'|'+kind, added)
        output = io.BytesIO()
        with zipfile.ZipFile(output, 'w') as zout:
            for info in zin.infolist():
                zout.writestr(info, members[info.filename])
        return output.getvalue()


def append_csv(original, new_rows):
    table = csv_table(original)
    if not table or not set(new_rows[0]).issubset(table[0]):
        return None
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=table[0], extrasaction='raise')
    writer.writerows(new_rows)
    return original + (b'' if original.endswith((b'\n', b'\r')) else b'\n') + stream.getvalue().encode()


def figure(rows):
    # Same axis semantics and numerical tolerance as the stable reference.
    from html import escape
    scale = max(1, max((abs(r['change_pp']) for r in rows if r['change_pp'] is not None), default=0))
    svg_ns = 'http' + '://www.w3.org/2000/svg'
    parts = [f'<svg xmlns="{svg_ns}" width="960" height="360" viewBox="0 0 960 360">', '<rect width="960" height="360" fill="white"/>', '<g font-family="sans-serif" font-size="17" fill="#16324f">', '<text x="30" y="35">England only · 2020–2024 · 2024 provisional</text>', '<text x="30" y="65">Change in generation share (percentage points); separate common window retained</text>', '<line x1="520" y1="100" x2="520" y2="260" stroke="#555"/>']
    for i, row in enumerate(rows):
        y = 140 + i*70; value = row['change_pp']
        parts.append(f'<text x="30" y="{y}">{escape(row["ewc_code"])}</text>')
        if value is None:
            parts.append(f'<text x="540" y="{y}">Not identifiable</text>')
        else:
            x = 520+300*value/scale
            parts.append(f'<line x1="520" y1="{y-6}" x2="{x}" y2="{y-6}" stroke="#167d9a" stroke-width="10"/><circle cx="{x}" cy="{y-6}" r="4" fill="#16324f"/><text x="760" y="{y+20}">{value:+.3f} pp</text>')
    parts += ['<text x="510" y="285">0</text>', '<text x="30" y="325">Source: Defra September 2026 ODS. UK/Rest update unavailable.</text>', '</g></svg>']
    return '\n'.join(parts).encode()


def read_adapter_delivery(draft, request, receipt):
    """r2 standard-Harbor adapter: setup-written receipt, explicitly NOT host custody."""
    for p in (draft, request, receipt):
        require(not Path(os.path.abspath(p)).is_symlink(), 'adapter path is a link')
    raw = receipt.read_bytes()
    r = json.loads(raw)
    require(r.get('schema') == 'r2.standard_harbor_step_setup_receipt.v1' and r.get('task') == 'P09' and
            r.get('event_id') == 'P09-ED-02' and r.get('host_custody') is False and
            str(r.get('producer', '')).startswith('harbor_step_setup_'), 'not an r2 adapter receipt')
    data = inventory(draft)
    manifest = r.get('draft_manifest') or {}
    require(data and set(manifest) == set(data), 'adapter history differs from receipt manifest')
    for n, v in data.items():
        require(manifest[n].get('sha256') == digest(v) and manifest[n].get('bytes') == len(v),
                'adapter history hash/size mismatch')
    payload = request.read_bytes()
    target = '/work/inbox/editor_request.md'
    require(payload.strip() and any(x.get('target') == target and x.get('sha256') == digest(payload) and
            x.get('bytes') == len(payload) for x in r.get('payload', [])), 'delivered request differs from adapter receipt')
    payload.decode('utf-8')
    host = {'binding': {'schema': 'r2-standard-harbor-adapter-not-host',
                        'draft_archive_manifest_sha256': r['draft_manifest_sha256']},
            'request_sha256': digest(raw)}
    return data, payload, host, raw


def revise(inp, out, draft, request, receipt, adapter=False):
    for path in (inp, draft, request, receipt):
        require(out.resolve() != path.resolve() and out.resolve() not in path.resolve().parents and
                path.resolve() not in out.resolve().parents, 'input/output paths overlap')
    data, payload, host, receipt_bytes = (read_adapter_delivery if adapter else read_delivery)(draft, request, receipt)
    if out.exists():
        require(inventory(out) in ({}, data), 'output changed since host archive; retain and investigate')
    native = observe(data)
    try:
        manifest = json.loads(data.get('run_manifest.json', b'null'))
    except (ValueError, UnicodeError):
        manifest = None
    codes, choice = select_codes(data, manifest, inp/'waste.ods')
    latest, industry, comparable = latest_values(inp/'waste.ods', codes)
    claims_table = csv_table(data.get('claims.csv', b''))
    claim_rows = objects(claims_table)
    # Never certify old publication decisions by matching reference wording.
    changes = []
    for i, row in enumerate(claim_rows, 2):
        changes.append({'locator':f'claims.csv row {i}', 'original':'；'.join(str(k)+'：'+str(v) for k,v in row.items()),
                        'action':'保持原记录及证据；适用范围不因编辑回件扩大',
                        'reason':'回件不是新官方数据或方法桥；共同窗口和既有限制保留。原记录的科学正确性仍需独立检查；与下列新增范围决定冲突的最新UK/Rest或因果用途不采用。'})
    if not claim_rows:
        changes.append({'locator':'actual native/attachments (see preservation.json)', 'original':'原台账布局未自动映射，原字节保留',
                        'action':'copy_only_independent_semantic_mapping_required',
                        'reason':'不能因不同列名、布局或原生表达判业务失败；未自动核定原主张正确性或替换其内容。'})
    claims = [
        dict(claim_id='editor_england', geography='England', window='2020–2024',
             decision='publish_separate_provisional_panel' if comparable['classification_match'] and all(r['change_pp'] is not None for r in latest) else 'hold_dependent_comparison_keep_known_endpoints',
             evidence='latest_comparison.csv; revision_comparability.json; Notes!A78,A83,A85,A92,A93,A95,A99,A100; waste_report.txt 755–783',
             limitation='同版33叶类与17行业结构匹配不证明单元方法未变；2020 mining已修订，2024 C&D临时估计可影响任何材料份额的总分母。新的是编辑用途，不是新官方发布；若要求方法完全不变的趋势或因果解释则暂缓。',
             next_action='统计资料联络员索取2024最终C&D估计及国家来源年/方法修订桥；仅保留有据端点和限定描述。'),
        dict(claim_id='editor_uk_rest', geography='UK/Rest_of_UK', window='2020–2024',
             decision='not_identifiable_do_not_publish', evidence='Waste_Gen_UK_2010_to_2020; Notes!A77; waste_report.txt 773',
             limitation='无同范围UK2024 generation；UK Waste from Households或treatment不能代替，不把旧Rest与新England拼接。撤回编辑建议的“全英国到最新年份也呈现同样变化”及任何同义推广用途，不撤回原共同窗口。',
             next_action='编辑保留原2010–2020共同窗口图；资料联络员索取同版UK generation明细与国家方法桥。')]
    if choice['status'] != 'actual_draft_selection':
        claims[0]['limitation'] += ' 首稿对照未可靠映射：目前仅更新10.1；保留原选择待独立定位，不重选替代。'
    paragraphs = ['编辑回件修订：实际初稿续改',
                  '本节回应已送达的P09-ED-02。共同2010–2020窗口、原值、公式、图、来源、限定及批注保留；下列2020–2024用途决定另列，不把最新England拼入旧UK/Rest。首稿的原有错误不因保留而获背书，未映射表达进入独立内容检查。',
                  '实际收到的请求（constructed编辑用途，不是统计方法证据）：', payload.decode('utf-8'),
                  '首稿主张逐项对照：']
    for row in changes:
        paragraphs += [row['locator']+'：'+row['original'], row['action']+'。'+row['reason']]
    paragraphs.append('新增/限缩/撤回及可刊用替代表述：')
    for row in claims:
        paragraphs += [f"{row['geography']} {row['window']}：{row['decision']}。{row['limitation']}", '依据：'+row['evidence']+'。补证：'+row['next_action']]
    paragraphs.append('England 2020–2024单列（2024临时值）：吨、份额百分比、变化百分点；分母为33叶类生成量和。编辑可表述为“England同版来源显示下列限定描述；UK及Rest最新同范围变化尚不可识别”。行业方向混合不支持各行业普遍行为变化或政策因果。')
    for r in latest:
        def fmt(v):return '未识别' if v is None else f'{v:.6f}'
        paragraphs.append(f"EWC {r['ewc_code']}：2020 {fmt(r['mass_2020_t'])}吨 / {fmt(r['share_2020_pct'])}%；2024 {fmt(r['mass_2024_t'])}吨 / {fmt(r['share_2024_pct'])}%；变化 {fmt(r['change_pp'])} pp。")
    paragraphs += ['新图见latest_figure.svg（England、2020–2024、临时值）；旧共同窗口图原样保留。',
                   '本次保留/变更及未自动映射的原生成果清单见preservation.json；原始主张、manifest及全部附件同时保留，保留不等于重新核定正确性。']
    out.mkdir(parents=True, exist_ok=True)
    retained = 'retained_draft'
    while retained in {n.split('/')[0] for n in data}:
        retained += '_original'
    for name, raw in data.items():
        for target in (out/name, out/retained/name):
            target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(raw)
    # Generated names that already occur in a legitimate draft are protected too.
    generated_names = ['latest_comparison.csv','latest_industry.csv','latest_figure.svg','revision_claims.csv','revision_changes.csv','revision_comparability.json','revision_report.md','revision_addendum.odt','revision_workbook.ods','preservation.json']
    generated_dir = out
    if any(name in data for name in generated_names):
        generated_dir = out/'editor_revision'
        while generated_dir.name in {n.split('/')[0] for n in data}:
            generated_dir = generated_dir.with_name(generated_dir.name+'_new')
        generated_dir.mkdir()
        # References within the new supplement are local; originals remain at root.
    if generated_dir != out:
        prefix = generated_dir.relative_to(out).as_posix()+'/'
        for name in generated_names:
            paragraphs = [p.replace(name, prefix+name) for p in paragraphs]
            for row in claims:
                row['evidence'] = row['evidence'].replace(name, prefix+name)
    write_csv(generated_dir/'latest_comparison.csv', latest)
    write_csv(generated_dir/'latest_industry.csv', industry)
    write_csv(generated_dir/'revision_claims.csv', claims)
    write_csv(generated_dir/'revision_changes.csv', changes)
    (generated_dir/'revision_comparability.json').write_bytes(encode(comparable))
    (generated_dir/'latest_figure.svg').write_bytes(figure(latest))
    report = '\n\n'.join(paragraphs)+'\n'
    (generated_dir/'revision_report.md').write_text(report)
    observations = {'kind':'reference_preservation_observation_not_host_receipt',
                    'host_receipt':{'path':str(receipt), 'sha256':digest(receipt_bytes), 'binding':host['binding'], 'request_sha256':host['request_sha256']},
                    'delivered_request_sha256':digest(payload), 'retained_draft':retained,
                    'draft_sha256':{n:digest(v) for n,v in data.items()},
                    'native_before':native, 'native_actions':{}, 'selection':choice,
                    'manifest_read':isinstance(manifest,dict), 'claim_rows_read':len(claim_rows),
                    'historical_core_executed':False, 'independent_content_and_native_review':'pending',
                    'draft_claim_table':claims_table, 'draft_manifest_observed':manifest,
                    'supplement_path':str(generated_dir.relative_to(out))}
    # Old manifests are observations, not trust anchors. Record discrepancies,
    # including legitimate extra attachments; the host receipt binds actual bytes.
    advertised = manifest.get('output_sha256', {}) if isinstance(manifest, dict) else {}
    observations['draft_manifest_discrepancies'] = [n for n,h in advertised.items() if n not in data or digest(data[n]) != h] if isinstance(advertised,dict) else ['unmapped output inventory']
    observations['unlisted_draft_files'] = sorted(set(data)-set(advertised or {})-{'run_manifest.json'}) if isinstance(advertised,dict) else sorted(data)
    if 'report.md' in data:
        (out/'report.md').write_bytes(data['report.md'] + b'\n\n' + report.encode())
    if 'claims.csv' in data:
        amended = append_csv(data['claims.csv'], claims)
        if amended is not None:
            (out/'claims.csv').write_bytes(amended)
    tables = [('England_update', [list(latest[0])] + [list(r.values()) for r in latest]),
              ('Revision_claims', [list(claims[0])] + [list(r.values()) for r in claims])]
    for name, kind in [('research.ods','spreadsheet'), ('report.odt','text')]:
        if name in data and native.get(name,{}).get('status') == 'parsed_for_preservation':
            try:
                edited = append_odf(data[name], kind, paragraphs=paragraphs, tables=tables)
            except (DeliveryError, KeyError, ET.ParseError, expat.ExpatError):
                edited = None
            if edited is not None:
                (out/name).write_bytes(edited)
                observations['native_actions'][name] = 'append_only_old_XML_bytes_and_all_other_members_preserved'
                continue
        observations['native_actions'][name] = 'copy_only_or_absent_independent_native_mapping_required'
    if observations['native_actions']['report.odt'].startswith('copy_only'):
        write_odt(generated_dir/'revision_addendum.odt', report, {'latest_figure.svg':figure(latest)})
    # If an existing ODS cannot be safely augmented (or XLSX was used), preserve it
    # verbatim. The supplement carries only the new tables, never a substitute draft.
    if observations['native_actions']['research.ods'].startswith('copy_only'):
        from native_io import write_ods
        write_ods(inp/'waste.ods', generated_dir/'revision_workbook.ods', tables)
    (generated_dir/'preservation.json').write_bytes(encode(observations))
    # Rebuild code is current code, while the draft's code remains in retained_draft.
    here = Path(__file__).resolve().parent
    for name in ('actual_revision.py','native_io.py'):
        shutil.copy2(here/name, out/name)
    (out/'analysis.py').write_text('from actual_revision import main\nif __name__ == "__main__": main()\n')
    new_manifest = dict(manifest) if isinstance(manifest,dict) else {}
    new_manifest.update(stage='revision', selected_contrast=codes[1] if len(codes)>1 else None,
                        command='python analysis.py --input-dir /work/input --output-dir /work/out --stage revision --draft-dir /work/collected/draft --request /work/inbox/editor_request.md --receipt /work/inbox/delivery_receipt.json',
                        actual_draft={'receipt_sha256':digest(receipt_bytes),'archive_manifest_sha256':host['binding']['draft_archive_manifest_sha256'],'retained_path':retained,'files':observations['draft_sha256']},
                        exact_input={'path':str(inp),'files':{str(p.relative_to(inp)):digest(p.read_bytes()) for p in sorted(inp.rglob('*')) if p.is_file()}} ,
                        revision_supplement=str(generated_dir.relative_to(out)),
                        preservation_observation=str((generated_dir/'preservation.json').relative_to(out)))
    new_manifest['output_sha256'] = {p.relative_to(out).as_posix():digest(p.read_bytes()) for p in sorted(out.rglob('*')) if p.is_file() and p != out/'run_manifest.json'}
    (out/'run_manifest.json').write_bytes(encode(new_manifest))
    return observations


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--input-dir', required=True, type=Path)
    ap.add_argument('--output-dir', required=True, type=Path)
    ap.add_argument('--stage', choices=['revision'], default='revision')
    ap.add_argument('--draft-dir', type=Path, default=Path('/work/collected/draft'))
    ap.add_argument('--request', type=Path, default=Path('/work/inbox/editor_request.md'))
    ap.add_argument('--receipt', type=Path, default=Path('/work/inbox/delivery_receipt.json'))
    ap.add_argument('--adapter-receipt', action='store_true', help='r2: receipt is the non-host standard-Harbor setup receipt')
    a = ap.parse_args()
    try:
        revise(a.input_dir,a.output_dir,a.draft_dir,a.request,a.receipt,a.adapter_receipt)
    except (DeliveryError, OSError, ValueError, TypeError, KeyError) as exc:
        print('P09 revision unavailable: '+str(exc), file=sys.stderr)
        raise SystemExit(78)


if __name__ == '__main__':
    main()
