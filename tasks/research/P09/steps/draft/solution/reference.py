# Stage-only Oracle draft export; constants specialized, research calculations unchanged.
"""New candidate reference; offline author construction, never a model/Oracle run."""
import argparse, csv, hashlib, json, pathlib, shutil, subprocess, sys, html
from native_io import latest_values, read_source, write_ods, write_odt, write_csv

def historical_scope(inp, out):
    """Describe actual field dependencies; a shared containment audit is not a blanket data veto."""
    rows = list(csv.DictReader((out / 'category_results.csv').open()))
    detail = list(csv.DictReader((out / 'industry_decomposition.csv').open()))
    fields = ['start_mass_t', 'end_mass_t', 'absolute_change_t', 'start_aggregate_share_pct', 'end_aggregate_share_pct', 'aggregate_change_pp', 'start_standardized_share_pct', 'end_standardized_share_pct', 'standardized_change_pp', 'within_effect_pp', 'composition_effect_pp']
    change = ['aggregate_change_pp', 'standardized_change_pp', 'within_effect_pp', 'composition_effect_pp']
    scope = [dict(geography=r['geography'], ewc_code=r['ewc_code'], known_fields='; '.join((k for k in fields if r[k] != '')), held_fields='; '.join((k for k in fields if r[k] == '')), status=r['status']) for r in rows]
    write_csv(out / 'dependency_scope.csv', scope)
    complete = [g for g in ['England', 'UK', 'Rest_of_UK'] if all((r[k] != '' for r in rows if r['geography'] == g for k in change))]
    data, _ = read_source(inp / 'waste.ods')
    failures = []
    for (year, code), eng in data['England']['records'].items():
        if year not in [2010, 2020] or (year, code) not in data['UK']['records']:
            continue
        uk = data['UK']['records'][year, code]
        for i, (a, b) in enumerate(zip(eng['values'][:17], uk['values'][:17])):
            if a is not None and b is not None and (b - a < -1e-07):
                failures.append(f"{year}/{code}/{data['England']['nace'][i]}: {data['UK']['sheet']}!{chr(69 + i)}{uk['row']} − {data['England']['sheet']}!{chr(69 + i)}{eng['row']} = {b - a:.9f}吨")
    affected = [r for r in scope if r['geography'] == 'Rest_of_UK' and r['held_fields']]
    local = [r for r in detail if r['geography'] == 'Rest_of_UK']
    return (complete, failures, affected, local)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--input-dir', required=True)
    ap.add_argument('--output-dir', required=True)
    ap.add_argument('--stage', choices=['draft', 'revision'], required=True)
    a = ap.parse_args()
    inp = pathlib.Path(a.input_dir)
    out = pathlib.Path(a.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    here = pathlib.Path(__file__).resolve().parent
    subprocess.run([sys.executable, str(here / 'historical_core.py'), '--input-dir', str(inp), '--output-dir', str(out)], check=True)
    manifest = json.loads((out / 'run_manifest.json').read_text())
    contrast = manifest['selected_contrast']
    codes = ['10.1'] + ([contrast] if contrast else [])
    latest, industry, comparability = latest_values(inp / 'waste.ods', codes)
    (out / 'comparability.json').write_text(json.dumps(comparability, ensure_ascii=False, indent=2) + '\n')
    core_report = (out / 'report.md').read_text()
    complete, containment_failures, affected_rest, local_rest = historical_scope(inp, out)
    claims = [dict(claim_id='common_history', geography='England/UK/Rest_of_UK', window='2010–2020', decision='publish_qualified_descriptive', evidence='category_results.csv; industry_decomposition.csv; scope_audit.csv; Notes!A76:A100; waste_report.txt 755–783', limitation='共同窗口不意味着各国相同年度原始观察：Scotland多数沿用2018，generation例外households/dredging/mining/sewage；Wales仅C&I沿用。', next_action='向方法资料负责人索取按国家/行业来源年映射，先保留共同窗口。'), dict(claim_id='universality', geography='England/UK/Rest_of_UK', window='2010–2020', decision='reject_universal_behavior_claim', evidence='industry_decomposition.csv; report.md 各地区行业广度', limitation='行业方向混合；描述性恒等式不能识别政策或行为原因。', next_action='针对报告主要正负贡献行业索取调查/活动/分类记录；不由份额推断企业行为。'), dict(claim_id='classification', geography='England', window='2020–2024', decision='qualified_comparability' if comparability['classification_match'] else 'hold_classification_unresolved', evidence='comparability.json; Waste_Gen_Eng_2010_to_2024 headings and Total rows; Notes!A78,A83,A85,A92,A93,A95,A99,A100; waste_report.txt 755–757', limitation='同版同类标签与范围可对齐；不证明各单元方法未变。2020 mining已修订；2024临时性来自C&D估计，可能影响任何类别份额的总废物分母。', next_action='索取2024最终C&D估计及方法修订桥；在已提供版本内限定描述用途。')]
    intro = '# 发布审查意见（constructed研究委托）\n\n建议保留有条件的共同2010–2020描述比较；撤去“各行业普遍改变行为”的推断。范围台账决定可发布窗口，数据源为已提供的2026年9月Defra版本；本报告不是Defra结论。\n\n'
    common = claims[0]
    common['geography'] = '/'.join(complete) or 'no_complete_geography'
    common['decision'] = 'publish_qualified_descriptive' if complete else 'hold_dependent_comparisons_keep_known_facts'
    if affected_rest or containment_failures:
        known_start = sum((bool(r['mass_2010_t']) for r in local_rest))
        known_end = sum((bool(r['mass_2020_t']) for r in local_rest))
        known_local = sum((bool(r['standardized_contribution_pp']) for r in local_rest))
        request = '请来源及方法资料负责人逐项核查UK是否包含England、年份/单位/分类/行业对齐及原生office:value与显示文字是否一致；核对原始单元格并提供更正版本或差异桥，再重算依赖字段。不得以源Total补齐、把负Rest截零或外推UK2024。'
        evidence = '; '.join(containment_failures) or 'reconciliation.csv; dependency_scope.csv: Rest依赖缺失'
        limitation = f'包含关系失败或Rest依赖不完整。暂缓{len(affected_rest)}个材料中dependency_scope.csv列出的Rest变化、份额或分解字段；仅空依赖字段未知。保留可计算England/UK与Rest已知单端点、材料质量和局部行业事实。当前所报告Rest行业明细保留2010质量{known_start}项、2020质量{known_end}项、固定标准局部贡献{known_local}项；局部贡献不可冒充完整W/C或总体变化。'
        common['limitation'] += ' 当前完整变化/分解仅限' + ('/'.join(complete) or '无完整地区') + '；Rest须按字段限缩，见rest_dependencies。'
        common['next_action'] += ' ' + request
        claims.append(dict(claim_id='rest_dependencies', geography='Rest_of_UK', window='2010–2020', decision='hold_affected_changes_decomposition_keep_known_endpoints_local_facts', evidence=evidence + '; dependency_scope.csv; industry_decomposition.csv; reconciliation.csv', limitation=limitation, next_action=request))
        intro = '# 发布审查意见（constructed研究委托）\n\n包含/依赖审计触发限缩：完整历史比较可计算范围为' + ('/'.join(complete) or '无完整地区') + '。' + limitation + ' ' + request + '\n\n来源为已提供的2026年9月Defra版本；不是Defra结论。撤去普遍行为或因果推断。\n\n'
        figure = out / 'figure.svg'
        svg = figure.read_text()
        import re
        height = int(re.search('height="(\\d+)"', svg).group(1))
        svg = svg.replace(f'height="{height}"', f'height="{height + 55}"', 1).replace(f'viewBox="0 0 1200 {height}"', f'viewBox="0 0 1200 {height + 55}"', 1)
        svg = svg.replace('</svg>', f'<text x="46" y="{height + 5}" class="small">Rest dependent changes held: containment/dependency failure; known endpoints and local facts retained in workbook.</text>\n<text x="46" y="{height + 28}" class="small">Request: verify UK includes England and native source cells/units; correct source or provide a reconciliation bridge.</text>\n</svg>')
        figure.write_text(svg)
    intro += '本版为首稿。已核对源表覆盖、分类及方法限制，暂按共同窗口答复初始委托。可比性核查只支持带限制的描述，不等于确认测量方法完全不变。\n\n'
    write_csv(out / 'claims.csv', claims)
    intro += '## 范围决定及后续行动\n\n'
    for c in claims:
        intro += f"### {c['claim_id']} — {c['geography']} {c['window']}\n\n{c['decision']}。{c['limitation']}\n\n依据：{c['evidence']}。下一步：{c['next_action']}\n\n"
    report = intro + '\n' + core_report
    (out / 'report.md').write_text(report)
    tables = []
    for fname in ['scope_audit', 'category_results', 'industry_decomposition', 'reconciliation', 'source_column_audit', 'claims', 'dependency_scope']:
        with (out / (fname + '.csv')).open() as f:
            rows = list(csv.reader(f))
        numeric = []
        for ridx, row in enumerate(rows):
            nr = []
            for ci, v in enumerate(row):
                try:
                    nv = float(v) if ridx and rows[0][ci].endswith(('_t', '_pct', '_pp')) and v else v
                except ValueError:
                    nv = v
                nr.append(nv)
            numeric.append(nr)
        if fname == 'category_results':
            ix = {k: i for i, k in enumerate(rows[0])}
            col = lambda i: chr(65 + i)
            for ri, row in enumerate(numeric[1:], 2):
                for field, a0, b0 in [('absolute_change_t', 'end_mass_t', 'start_mass_t'), ('aggregate_change_pp', 'end_aggregate_share_pct', 'start_aggregate_share_pct'), ('standardized_change_pp', 'end_standardized_share_pct', 'start_standardized_share_pct')]:
                    if isinstance(row[ix[field]], float):
                        row[ix[field]] = (row[ix[field]], f'[.{col(ix[a0])}{ri}]-[.{col(ix[b0])}{ri}]')
        tables.append((fname[:31], numeric))
    write_ods(inp / 'waste.ods', out / 'research.ods', tables)
    figures = {p.name: p.read_bytes() for p in out.glob('*figure.svg')}
    write_odt(out / 'report.odt', report, figures)
    for filename in ['historical_core.py', 'native_io.py']:
        shutil.copy2(here / filename, out / filename) if here != out.resolve() else None
    if pathlib.Path(__file__).resolve() != out.resolve() / 'analysis.py':
        shutil.copy2(__file__, out / 'analysis.py')
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    manifest['stage'] = 'draft'
    manifest['command'] = 'python /work/out/analysis.py --input-dir /work/input --output-dir /work/out --stage ' + 'draft'
    manifest['exact_input'] = {'path': str(inp.resolve()), 'files': {str(p.relative_to(inp)): sha(p) for p in sorted(inp.rglob('*')) if p.is_file()}}
    manifest['output_sha256'] = {p.name: sha(p) for p in out.iterdir() if p.is_file() and p.name != 'run_manifest.json'}
    (out / 'run_manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
if __name__ == '__main__':
    main()
