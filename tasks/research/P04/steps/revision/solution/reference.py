"""Private deterministic reference material builder; not an Oracle lifecycle log.
Extends actual correct P04 Sol deliverables retained as attributed baseline.
Only --out is written. No network, process launch, or shared runner dependency.
"""
from pathlib import Path
import argparse,csv,json,zipfile,io,xml.etree.ElementTree as ET
from openpyxl import load_workbook
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.comments import Comment
from docx import Document
from docx.shared import Pt

HERE=Path(__file__).resolve().parent
NS={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}

def patch_caches(path, values):
    # Values are derived offline; this is not an Office-engine recalculation.
    with zipfile.ZipFile(path) as z: parts={n:z.read(n) for n in z.namelist()}
    book=ET.fromstring(parts['xl/workbook.xml'])
    rel=ET.fromstring(parts['xl/_rels/workbook.xml.rels'])
    targets={x.attrib['Id']:x.attrib['Target'] for x in rel}
    for s in book.find('s:sheets',NS):
        rid=s.attrib['{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id']
        target=targets[rid]; name=target.lstrip('/') if target.startswith('/') else 'xl/'+target
        root=ET.fromstring(parts[name])
        for c in root.findall('.//s:c',NS):
            if c.find('s:f',NS) is not None and (s.attrib['name'],c.attrib['r']) in values:
                value=values[s.attrib['name'],c.attrib['r']]
                if value is None: continue
                v=c.find('s:v',NS)
                if v is None:v=ET.SubElement(c,'{'+NS['s']+'}v')
                v.text=str(value);c.attrib.pop('t',None)
        parts[name]=ET.tostring(root,encoding='utf-8',xml_declaration=True)
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED) as z:
        for n,v in parts.items():z.writestr(n,v)
    path.write_bytes(b.getvalue())

def style(s):
    s.freeze_panes='A2';s.auto_filter.ref=s.dimensions
    for c in s[1]:c.fill=PatternFill('solid',fgColor='17365D');c.font=Font(color='FFFFFF',bold=True)
    for row in s.iter_rows(min_row=2):
        for c in row:c.alignment=Alignment(wrap_text=True,vertical='top')
    for col in s.columns:s.column_dimensions[col[0].column_letter].width=min(65,max(15,max(len(str(c.value or '')) for c in col)+2))
    for i in range(2,s.max_row+1):s.row_dimensions[i].height=75
    s.sheet_properties.pageSetUpPr.fitToPage=True;s.page_setup.orientation='landscape';s.page_setup.paperSize=s.PAPERSIZE_A3;s.page_setup.fitToWidth=1;s.page_setup.fitToHeight=0
    s.print_title_rows='1:1'

def table(doc,headers,rows):
    t=doc.add_table(rows=1,cols=len(headers));t.style='Light Shading Accent 1'
    for c,x in zip(t.rows[0].cells,headers):c.text=str(x)
    for row in rows:
        for c,x in zip(t.add_row().cells,row):c.text='' if x is None else str(x)
    return t

def make(phase,out,draft=None,policy='conditional'):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    base=HERE/'baseline'/phase
    wb=load_workbook(base/'research.xlsx');cached=load_workbook(base/'research.xlsx',data_only=True)
    caches={(s.title,c.coordinate):cached[s.title][c.coordinate].value for s in wb for row in s for c in row if c.data_type=='f'}
    doc=Document(base/'research_note.docx')
    # Preserve all original research, formulas, comments and tables. Old numerical
    # results remain qualified priced subtotals under the expanded scope evidence.
    revised=phase=='revision'
    for row in wb['Changes'].iter_rows(min_row=2):
        if row[0].value=='P04-20240112-C9-C13':row[0].value='P04-BR1-C9-C13'
    for p in doc.paragraphs:
        if 'P04-20240112-C9-C13' in p.text:
            for r in p.runs:r.text=r.text.replace('P04-20240112-C9-C13','P04-BR1-C9-C13')
    note='新增SR/SF/SD均为constructed。本表条件费仅为已报价部分；不证明资料、现场复核或全部范围齐备。C阶段金额不是服务拆价。'
    wb['Readme'].append(['业务修订边界',note])
    for row in wb['Quotes'].iter_rows(min_row=2):
        row[10].value=(row[10].value or '')+' '+note
    interfaces=[
      ['HR建筑/lead','HR1/HR2','MEPH统筹需求；建筑师保留建筑设计、建筑需求和复核' if revised else '暂按建筑师lead报价；需客户确认专业lead与交接',
       'A3/B3只减总体协调；C2合包lead未拆价','客户+MEPH+建筑师','000703-2024 A1;000828-2024 A1;SR-A3/B3/C2' if revised else '037202-2023 lots;SR-A3/B3/C2','先确认责任/交接，再确认净减项和调查需求汇总，不能删建筑设计'],
      ['PM/CA','全部13项','CH1/CH2/BP1/HR1/AC1另聘PM/CA；其余客户PM，CA仅预计' if revised else '不能据lead推定PM/CA；C拟全包待核',
       'A/B排除；C2全包资源假设不能代表官方安排','客户任命负责人+C','000703-2024 A1;000828-2024 A2;SR-C2' if revised else '000011-2024 A2;SR-C2','取得职责签认及C修订范围/拆价，未回复不编净价'],
      ['专业primary','CH1','各专业负责本专业设计；建筑师总体协调' if revised else '按分聘范围先要求各专业输入及协调界面',
       'S4没有签认输入；A1只承诺建筑接口复核，不代做其他设计','建筑lead+声学/剧场/MEPH','000674-2024 A2;SD-S4;SR-A1' if revised else '000011-2024 A2;SD-S4;SR-A1','列每项输入、接收和核对者；不得把四个primary变成四个总lead'],
      ['调查提供/需求识别','全部/S2/S5','lead早期识别、客户primary；HR由MEPH统筹' if revised else '需求识别与资料提供接口待客户确认',
       'S2仅目录；S5无采购指令；A2/B2设计输入假设未满足','客户资料/采购负责人+对应lead','000828-2024 A1;SD-S2/S5/S6;SR-A2/B2' if revised else 'SD-S2/S5/S6;SR-A2/B2','先定需求与采购/访问授权，再确认交付日期与适用性；不保证stage2齐备'],
      ['现状复核/模型','全部/S1/S3','既有报告任命后供背景、部分需更新；所有建筑/服务fresh review，M&E无modelling' if revised else '报告/模型尚未收到，不能断言不存在；逐专业现场复核范围待核',
       'A1已有一次建筑复核；B1补项不含全部现场复核；C1含一次建筑复核但非全部专业模型','客户资料协调员+MEPH+A/B/C','001145-2024 A1-A2;SR-A1/B1/C1;SD-S1/S3' if revised else 'SR-A1/B1/C1;SD-S1/S3','A确认覆盖和访问；B解释fresh review如何承接并报价差项；MEPH确认新复核/模型需求，未报价不当零'],
      ['PD/规划与保护设计','全部','PD及规划顾问另聘；保护设计仍属建筑师',
       'B heritage补项保留；C合包重叠未拆','客户任命负责人+C','000091-2024 A2;000198-2024 A2;001145-2024 A3;SR-B1/C1' if revised else '000091-2024 A2;000198-2024 A2;SR-B1/C1','不因为规划顾问另聘删除heritage补项，C需分项重报'],
    ]
    s=wb.create_sheet('Interfaces');s.append(['interface','coverage','evidence_position','reply_dependency','respondent','source','action']);[s.append(r) for r in interfaces];style(s)
    actions=[
      ['Q-A','A+客户资料协调员','确认一次建筑复核的覆盖/访问，S2图纸交付和依赖权；额外访问报价条件','SR-A1/A2;SD-S1/S2','阶段2设计输入与未报价额外工作','有目录、文件、日期、覆盖、依赖许可及可执行访问计划；否则仅做需求/缺口登记'],
      ['Q-B','B设计/商务负责人','解释所有建筑及服务fresh review如何承接，列已包、另聘与未定价；不能只重述stage0补项' if revised else '澄清stage0远程工作与现场复核的边界，客户批准调查的假设如何验证','SR-B1/B2;SD-S1/S3'+(';001145-2024 A1-A2' if revised else ''),'B已报价小计是否可作同口径预算','提交分专业范围/费用回复，并说明基础调查失效时如何修订；未知附加价不按零'],
      ['Q-C','C商务负责人+客户任命负责人','按分聘责任重写交付和资源，拆开建筑/lead、PM/CA、PD、规划；保留无拆价总额','SR-C1/C2;000011-2024 A2','C净价与比较范围','有承诺的分项价格与范围，不能用阶段比例扣除重叠服务'],
      ['Q-HR','MEPH+建筑师+客户','确认HR调查需求汇总由谁牵头、建筑输入由谁交接及A/B条件减项' if revised else '确认HR专业交接和lead安排，未明确前不触发减项','SR-A3/B3;SD-S3'+(';000703-2024 A1;000828-2024 A1' if revised else ''),'HR阶段责任及协调费用','签认界面/时点与单次信用额，保留建筑专业设计和复核'],
      ['Q-DATA','客户资料/采购/预算负责人','落实S1-S6目录、访问、交付权限、采购者及资金，报告到达后由专业人员评估适用性','SD-S1-S6'+(';001145-2024 A1-A2' if revised else ''),'设计输入及调查采购','客户primary不是齐备/免费保证；未收到的资料保持未知，依赖资料的设计须等待'],
      ['Q-FORM','各供应商+采购桌','将阶段总额和资源输入正式受控Appendix H，并核对结转' if revised else '索取受控费用/资源表核对阶段划分与总额','SF-01;phase_fees_notes'+(';001027-2024 A1-A2' if revised else ''),'阶段金额的使用与表格合规','三段总额可核，不表示已完成官方表或每一阶段已获授权'],
      ['Q-PI','A/B/C+保险人','补PI额度/生效及保持期证据，B升额意向尚非已承保；不要直接永久淘汰','quote_terms;000091-2024 A1'+(';000674-2024 A7-A8' if revised else ''),'签约证据','签约前£10m及施工完成后6年证据' if revised else '额度要求已知，核实任命时点与保持期间'],
    ]
    s=wb.create_sheet('Closure');s.append(['issue','respondent','question','source','blocked_decision','closure_evidence']);[s.append(r) for r in actions];style(s)
    # Stage totals come from input, with the original quote schedule as controls.
    inputs=HERE/'inputs'
    fees=list(csv.DictReader((inputs/'phase_fees.csv').open()))
    details=list(csv.DictReader((inputs/'indicative_quotes.csv').open()))
    credits={}
    for q in details:
        if revised and q['workstream'] in ['HR1','HR2'] and q['supplier']!='C':credits[q['supplier']]=credits.get(q['supplier'],0)+float(q['lead_credit_if_other_lead_gbp'])
    s=wb.create_sheet('Phase_fees');s.append(['supplier','lot','stage','base_GBP','stage0_GBP','heritage_GBP','lead_credit_GBP','priced_subtotal_GBP','limitation','source'])
    stage_values=[]
    for i,r in enumerate(fees,2):
        band=r['stage_band'];weight={'0-1':.4,'2-4':.4,'5-7':.2}[band]
        credit=credits.get(r['supplier'],0)*weight if r['lot']=='2' else 0
        values=[float(r[x]) for x in ['base_gbp','stage0_option_gbp','heritage_option_gbp']]
        total=sum(values)-credit
        limit={'A':'一次建筑复核已包；资料适用性、访问及第三方采购仍待核','B':'已报价部分；全部fresh review/额外现场工作缺价，非同口径完整价格','C':'原合包阶段分配；非净价、不得估扣服务'}[r['supplier']]
        credit_formula=f'=Quotes!F{3 if r["supplier"]=="A" else 5}*{weight}' if r['lot']=='2' and r['supplier']!='C' else 0
        s.append([r['supplier'],int(r['lot']),band,*values,credit_formula,f'=SUM(D{i}:F{i})-G{i}',limit,r['row_id']+';SR-'+r['supplier']+(';000703-2024 A1' if revised and credit else '')])
        caches[s.title,f'H{i}']=total
        if isinstance(credit_formula,str):caches[s.title,f'G{i}']=credit
        s[f'H{i}'].comment=Comment('仅已报价部分/合包分配。输入金额改变后重算，并人工更新独立说明。未定价服务不得按零。','P04 reference')
        stage_values.append([r['supplier'],r['lot'],band,total,limit])
    style(s)
    s=wb.create_sheet('Phase_control');s.append(['supplier','lot','phase_sum','quoted_control','difference','meaning'])
    for i,(sup,lot) in enumerate([(x,l) for x in 'ABC' for l in [1,2]],2):
        total=sum(x[3] for x in stage_values if x[0]==sup and int(x[1])==lot)
        control=cached['Quotes'].cell(i,7 if sup!='C' else 3).value
        s.append([sup,lot,f'=SUMIFS(Phase_fees!H2:H19,Phase_fees!A2:A19,A{i},Phase_fees!B2:B19,B{i})',f'=Quotes!'+('G' if sup!='C' else 'C')+str(i),f'=C{i}-D{i}','0仅证明结转；不证明完整范围、授权或报价可比'])
        caches[s.title,f'C{i}']=total;caches[s.title,f'D{i}']=control;caches[s.title,f'E{i}']=total-control
    style(s)
    assumptions=[
      ['B现场复核','stage0远程补项不覆盖全部现场复核，额外价格未知','C13明确fresh review；B需范围/资源及新报价，保留原已报价小计' if revised else '向B及客户问所需复核范围；未报价不当免费'],
      ['A资料与复核','一次建筑复核已包，但S2底图只有目录','C13并不自动加A费用；确认访问/覆盖和资料可依赖性，A原范围可有据不变' if revised else '先问底图交付和一次复核覆盖，不能以目录直接开展设计'],
      ['HR统筹','按建筑师lead暂估；建筑设计不与lead相同','C10/C11把需求汇总牵头转MEPH；A/B仅扣协调，建筑输入与复核保留' if revised else '尚无他专业lead确认，不提前扣信用额'],
      ['C合包','全包职责与分聘存在待澄清接口；阶段款非拆价','C10/C11/C13进一步具体化重叠，原总价保留，仍不编净价' if revised else '问分项范围/价格，无法据阶段比例扣净价'],
      ['客户资料','SD只是模拟请求状态，未收到不等于不存在','C13实证部分报告任命后提供、无M&E建模；不能把背景报告当适用性证明' if revised else '查目录、授权、适用性与模型是否存在；不虚构真实档案状态'],
      ['阶段付款','SF三段只是费用分配，非逐阶段授权','C12确认所有Appendix H表要填；本体仍缺，不能声称已校验官方表' if revised else '索取受控表与启动条件，暂不当付款承诺'],
    ]
    s=wb.create_sheet('Assumptions');s.append(['topic','draft_basis','current_action']);[s.append(r) for r in assumptions];style(s)
    if revised:
        if draft is None:raise ValueError('revision reference requires real saved draft directory')
        dw=load_workbook(Path(draft)/'research.xlsx',data_only=True)
        old={r[0]:r[2] for r in list(dw['Assumptions'].values)[1:]}
        for topic,basis,current in assumptions:
            wb['Changes'].append(['P04-BR1-C9-C13',topic,old[topic],current,'SR/SF/SD + C9-C13','Interfaces/Closure/Phase_fees/研究说明新增节'])
    for id_,loc,use in [('scope_replies','SR-A/B/C','范围/假设'),('phase_fees','SF-01行ID','阶段费用'),('survey_handover','SD-S1-S6','客户资料请求状态')]:
        wb['Sources'].append([id_,'2024-01-08 scenario / constructed 2026-10-31','local:'+({'scope_replies':'scope_replies.md','phase_fees':'phase_fees.csv','survey_handover':'survey_handover.md'}[id_]),loc,use+'；非官方或真实内部材料'])
    wp=out/'research.xlsx';wb.save(wp);patch_caches(wp,caches)
    doc.add_page_break();doc.add_heading('业务修订：服务接口与询价闭合',0)
    doc.add_paragraph('以下SR/SF/SD全部为明确构造的办公情景材料。前文官方事实、原始建设预算、费用和证据限制继续成立；“条件可比费”在本修订中仅指按已披露条款算出的已报价小计，并不证明供应商已达到同口径。阶段付款、服务覆盖和资料可用性必须分别核对。')
    doc.add_paragraph('A的两lot条件费用仍为£395,000 / '+('£180,000' if revised else '£186,000')+'；B仍为£377,000 / '+('£179,500' if revised else '£184,000')+'；C原包£480,000 / £233,000，不列统一净价。A/B的名义差额不能覆盖未知复核费，不能据此授标。')
    doc.add_paragraph('A1已有一次建筑现场复核，不因有fresh review要求便重复加价；A2对可用底图及依赖权限的假设尚未闭合。B1的stage0补项只含远程工作，heritage设计补项也不能替所有专业fresh review。B2额外现场/更新服务未定价，故B总额仅供有条件预算讨论。C1合包包含一次建筑复核但没有服务拆价；阶段分配不能产生净建筑服务费。')
    if revised:
        doc.add_paragraph('实际首稿Assumptions已记录B现场复核缺价和A一次复核范围。C13使B的询证从“需要什么复核”收窄为“谁按所有建筑/服务fresh review要求承接、已包什么及缺项报价”；并未证明应给A追加同样费用。C10/C11将HR需求汇总牵头转MEPH，建筑师仍提出建筑专业需求和做设计/复核。C9/C11的客户primary和C13任命后报告均不证明阶段2资料齐备；模型存在问题由C13明确为无M&E modelling，仍须由MEPH判断后续模型需求。')
    else:
        doc.add_paragraph('截至初稿，不能断言真实调查或模型不存在，也不知道后续专业lead例外。已将A的资料依赖、B补项现场范围与C合包冲突分别向客户/供应商询证；未触发lead减项。')
    doc.add_paragraph('阶段0—1可在相应授权下整理需求和缺口；不据SF金额放行依赖未到资料的阶段2设计。先由lead及各专业提出需求和输入，再由客户确认采购/访问/交付权限与预算，专业人员评估适用性，供应商确认范围价格，最后申请阶段推进。无额外费率不得编补价。三个stage_band不是三个任命。'+('C12要求Appendix H全部表和正确结转；原表未取得，当前SF核对不等于已审官方表。' if revised else '应索取受控费用/资源表核对结转。'))
    decision='全部暂缓任何同口径价格排序及阶段设计放行；继续上述针对性询证和有授权的资料缺口整理。' if policy=='defer_all' else '保留A/B已报价部分的条件预算讨论，C继续索取拆价；全部供应商均不据当前资料授标，依赖缺失资料的设计暂缓。'
    doc.add_paragraph('会议建议：'+decision)
    doc.add_heading('阶段金额核对（GBP不含VAT）',1)
    table(doc,['供应商/lot','阶段','已报价金额','限制'],[[f'{a}/{b}',c,f'{d:,.2f}',e] for a,b,c,d,e in stage_values])
    doc.add_heading('定向询证与闭合条件',1)
    for r in actions:
        doc.add_heading(r[0]+'｜'+r[1],2);doc.add_paragraph(r[2]+'。受阻决定：'+r[4]+'。闭合：'+r[5]+'。依据：'+r[3])
    doc.add_heading('实际初稿到当前的假设轨迹',1)
    for topic,basis,current in assumptions:
        doc.add_paragraph(topic+'：'+(('实际初稿：'+old[topic]+'；') if revised else '')+'当前：'+current)
    doc.add_paragraph('更新方法：工作簿Phase_fees输入或信用额改变后重算Phase_control，复核接口与Closure条件，再按供应商/lot/阶段键人工更新本说明金额表与行动正文。仅保存工作簿不会自动更新独立DOCX。缺失报价不是零。')
    doc.save(out/'research_note.docx')
    return {'phase':phase,'stage_values':stage_values,'policy':policy,'native_application_recalculation':'pending','baseline':'actual correct Sol P04 v5, private attributed reuse'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--phase',choices=['draft','revision'],required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--draft',type=Path);p.add_argument('--policy',default='conditional',choices=['conditional','defer_all']);a=p.parse_args();print(json.dumps(make(a.phase,a.out,a.draft,a.policy),ensure_ascii=False))
