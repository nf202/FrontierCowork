"""Author reference: local continuation of predecessor DOCX and independent CSV resource.
No inference service. It is a reference fixture, not a general solver or formal run.
"""
import argparse,csv,json,re,copy
from pathlib import Path
from docx import Document
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Inches

CLAUSES={
'2.1': 'Personal data is information relating to an identified or identifiable natural person, including indirect identification. Removing names alone does not establish anonymity. Assess all means reasonably likely to identify a person, by the controller or others, with objective factors including cost, time and technology. Anonymous information is outside these personal-data rules only where the person is not or no longer identifiable. Apply this assessment to the particular copy and context, not automatically to its source. [UK GDPR Article 4(1), Recital 26; legal/ukgdpr_2024.txt, division-26.]',
'2.2': 'Pseudonymisation uses additional information kept separately with technical and organisational controls; it is a safeguard, not a general exit from personal-data law. R01 remains personal data: the controller retains a linkage key. Its health information also requires the special-category analysis in 4.2. R04 is not proven anonymous merely because no key accompanies the export. [Article 4(5), Recital 26; see 2.1, 3.1 and 3.3.]',
'2.3': 'Assess actual processing purposes, not the employer, team name or folder label. Scientific/historical research, statistical purposes and archiving in the public interest are distinct from an operational archive location. Administrative recontact (R02), individual service decisions (R03) and the audit/claims uses in R06 cannot automatically share R01’s research-only storage analysis. Historical research in R07 is not automatically public-interest archiving. The ordinary expressions in 6.1 and 6.2 remain unchanged. [Articles 5(1)(b), 5(1)(e), 89(1); DPA s19.]',
'3.1': 'Keep identifying data no longer than necessary for the relevant purposes. Article 5(1)(e) permits longer storage insofar as data will be processed solely for the listed research/statistical/public-interest archiving purposes, subject to Article 89 safeguards and appropriate technical and organisational measures. It neither sets a universal period nor supplies an Article 6 basis. Document necessity, minimisation and safeguards, and review them. R01’s proposed 2027 end date is a project proposal, conditional on purpose-specific necessity and lawful-processing evidence, not statutory approval for indefinite retention. [Articles 5(1)(c),(e), 5(2), 6, 89; projects P-A; see 4.2.]',
'3.2': 'Under 2.3, assess R02’s operational purpose separately; investigate its current period and the 18-month review proposal without declaring either a statutory rule. R06’s mixed-purpose copy does not qualify wholesale for the solely-research longer-storage proposition; distinguish research, grant audit and legal claims, and minimise/segregate where justified without lifting the legal hold. Article 89(1) allows pseudonymisation where purposes can be fulfilled that way, and requires the non-identifying manner where purposes can be fulfilled by processing that no longer permits identification. Do not retain keys merely by default. [Articles 5(1)(e), 89(1); projects P-A-contact, P-E; see 3.1, 4.3.]',
'3.3': 'R04’s identifiability is unresolved: exact ages, rare diagnoses, village and quotations require assessment before treating the export as anonymous. Pending assessment, govern it as potentially personal data and restrict disclosure; do not infer that recordings are anonymous. Accept the supplied A-D assessment for R05’s particular aggregate export, making the personal-data retention route inapplicable to that export; R01’s identifiable source remains governed separately. No cited provision supplies a seven-year minimum for every research copy. [2.1–2.2; Recital 26, Articles 4(1), 5(1)(e), 89(1); projects P-C, P-D.]',
'4.1': 'DPA s19 supplements Article 89: processing likely to cause substantial damage or substantial distress does not meet the safeguard requirement. Measures or decisions about particular subjects also do not meet it, unless necessary purposes include approved medical research as defined by s19(4). Internal ethics approval alone is insufficient evidence of a listed approving body or the necessary medical-research purpose. R03’s individual follow-up decisions therefore have no established research-safeguards route on supplied facts. Clinical Governance must confirm the body, approval and purpose; even a qualifying medical-research exception would not remove the substantial-damage/distress bar or other safeguards. A separate care-law route requires its own review. [DPA s19(1)–(4); projects P-B.]',
'4.2': 'Research is not a standalone Article 6 lawful basis. Identify an applicable basis and its requirements; the asserted public task for R01 needs its domestic-law foundation under Article 6(3). Personal health data (R01/R03) and living interviewees’ ethnic-origin information (R07) also require an Article 9 condition. For a proposed Article 9(2)(j) route, DPA s10(2) and Schedule 1 Part 1 paragraph 4 require necessity for the specified purposes, Article 89 as supplemented by s19, and public interest. A protocol signature, ethics permission or a consent form is not alone proof of all these conditions; an alternative valid Article 9 route may be considered with its own evidence. Do not approve missing grounds. [Articles 6, 9; legal/dpa10_2024.txt section-10; legal/dpa_schedule1_2024.txt schedule-1-paragraph-4; 4.1; projects P-A/P-F.]',
'4.3': 'Do not refuse rights automatically. DPA Schedule 2 paragraph 27 concerns Article 15(1)–(3), 16, 18(1) and 21(1), only to the extent their application would prevent or seriously impair the specified research/statistical purposes, with Article 89/s19 safeguards. For access, results or statistics must not be made available in identifying form. In mixed-purpose processing the exemption is available only for the research/statistical purpose. Erasure is separate: Article 17(3)(d) requires necessary processing for the listed purposes with Article 89 and likelihood that erasure would render impossible or seriously impair the objectives; it is not included in paragraph 27’s list. Article 17(3)(e) may separately be relevant to necessary legal-claims processing in R06, subject to Legal establishing scope. No case-specific refusal has been authorised. [legal/dpa_schedule2_2024.txt schedule-2-paragraph-27; UK GDPR Article 17; see 4.1–4.2.]',
'5.1': 'Carry 2.1–4.3 into Annex A and the independently maintained processing register for R01–R07. Route codes are research findings, not permissions to erase, retain indefinitely or refuse rights. Retain R08 outside remit. Keep factual/current-period fields unchanged and put proposed action, evidence and owner in the research recommendation fields. The affected-entry matrix records both changed dependencies and protected/unchanged entries. [Governance minute G-24-01 decisions 4–7.]',
'5.2': 'For the board: consider the conditional case recommendations; do not approve all periods now. The signed minute overrides the broader cover email. Legal position reviewed is 1 January 2024 only. Open matters include R01 basis/necessity and safeguards; R02 period justification; R03 qualifying approval and medical-research purpose; R04 identifiability; R06 hold subset and purpose separation; R07 lawful-processing/public-interest and safeguards. Named owners in Annex A/register must return evidence before the relevant route is treated as established. The assessed R05 export is not a finding about its identifiable source. [Approval minute; project notes; 2.1–4.3.]'
}
CASES={
'R01': ('conditional_route','Potential research longer storage only with documented necessity, Article 89/s19 safeguards, Article 6 foundation and applicable Article 9 condition. Keep linkage only while necessary for the next wave; review annually. 2027-12-31 is proposed, not a statutory minimum or unconditional permission.','2.1;2.2;3.1;3.2;4.2; Article 5(1)(e),6,9,89; DPA s10,s19,Sch1 para4; projects P-A','PI and DPO: evidence of public-task law, health-data condition, necessity and safeguards'),
'R02': ('not_established','The invitations/reminders copy has no established solely-research longer-storage route. Review operational necessity and lawful basis separately; 18 months is a proposed review point, not an instruction to erase or a legal period.','2.3;3.2; Article 5(1)(e); approval decision7; projects P-A-contact','Recruitment manager and DPO: period and purpose justification'),
'R03': ('not_established','Do not rely on internal ethics approval as qualifying approved medical research. Individual care decisions trigger s19(3); confirm necessary medical-research purpose and a s19(4) body. Assess s19(2) and other safeguards even if confirmed. Refer any separate care route for review.','2.3;4.1;4.2; DPA s19(2)-(4); projects P-B','Clinical Governance and DPO: external recognition, approval scope and medical-research purpose'),
'R04': ('not_established','Anonymity is unproven. Restrict disclosure and assess reasonably likely identification using rare attributes and quotations. Treat as potentially personal pending assessment; no automatic indefinite permission. Source recordings remain personal data.','2.1;2.2;3.3; Recital26; Article4(1),89; projects P-C','Information governance lead: documented identifiability and minimisation assessment'),
'R05': ('not_applicable','Accept A-D for this non-identifying aggregate export: personal-data retention rules do not govern this copy. Follow ordinary records policy; the assessment does not exempt R01 or other underlying identifiable records.','2.1;3.3; Recital26; projects P-D assessment A-D','Publication owner: retain assessment with this version; reassess if output context changes'),
'R06': ('not_established','No blanket solely-research longer-storage permission for this mixed-purpose copy. Preserve the active hold pending Legal, identify its necessary subset and review release; assess audit/claims and research purposes separately. Article17(3)(e) is a possible separate claims exception, not indefinite research permission.','2.3;3.2;4.3; Articles5(1)(e),17(3)(e); Sch2 para27(4); projects P-E','Legal and Records Operations: hold scope/end review, grant obligations and purpose separation'),
'R07': ('conditional_route','Historical research may have a route if necessity, public interest, Article6/9 conditions and Article89/s19 safeguards are substantiated. Living interviewees remain protected despite deceased relatives. Assess publication identifiability and impairment before any rights-exemption recommendation; no request refusal is supported now.','2.1;2.3;4.2;4.3; Articles4,6,9,89; DPA Sch1 para4,Sch2 para27; projects P-F','History PI and DPO: grounds, necessity/public interest, safeguards and publication assessment')
}
DEPS={'2.1':'Article4(1);Recital26','2.2':'2.1;Article4(5)','2.3':'Article5(1)(e);Article89;DPA s19','3.1':'2.1;2.2;2.3;4.2','3.2':'2.3;3.1;4.3','3.3':'2.1;2.2;3.1','4.1':'2.3;DPA s19','4.2':'2.1;2.2;4.1;DPA s10;Sch1 para4','4.3':'4.1;4.2;Sch2 para27;Article17','5.1':'2.1-4.3;Annex A;register R01-R07','5.2':'5.1;approval minute'}

def replace_clause(p,text):
 # Keep bookmarks and native comment markers, including the unresolved clinical comment.
 runs=p._p.findall(qn('w:r'))
 first=True
 for r in runs:
  ts=r.findall(qn('w:t'))
  for t in ts:
   t.text=text if first else '';first=False
  if ts:
   rp=r.find(qn('w:rPr'))
   if rp is not None:
    for b in list(rp.findall(qn('w:b'))):rp.remove(b)
 if first:p.add_run(text)

def build(inp,out):
 out.mkdir(parents=True,exist_ok=True);d=Document(inp/'policy_draft.docx')
 for p in d.paragraphs:
  m=re.match(r'^(\d+\.\d+) ',p.text)
  if m and m.group(1) in CLAUSES:replace_clause(p,m.group(1)+' '+CLAUSES[m.group(1)])
 rows=list(csv.DictReader((inp/'processing_register.csv').open()))
 for r in rows:
  if r['activity_id'] in CASES:
   r['research_route'],r['recommendation'],r['evidence'],r['open_issue_owner']=CASES[r['activity_id']]
 byid={r['activity_id']:r for r in rows}
 for row in d.tables[0].rows[1:]:
  r=byid[row.cells[0].text];row.cells[1].text=r['research_route'];row.cells[2].text=r['recommendation']+' Owner: '+r['open_issue_owner']+'. Evidence: '+r['evidence'] if r['activity_id']!='R08' else r['recommendation']
 table=d.tables[0];table.autofit=False
 for column,width in zip(table.columns,[.65,1.25,4.6]):column.width=Inches(width)
 for row in table.rows:
  for cell,width in zip(row.cells,[.65,1.25,4.6]):cell.width=Inches(width)
  row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
 table.rows[0]._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
 d.add_paragraph('Current revision for governance review: evidence-limited recommendations above supersede the inherited draft advice; original comments remain open records.')
 d.save(out/'policy.docx')
 with (out/'processing_register.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
 matrix=[]
 for p in Document(inp/'policy_draft.docx').paragraphs:
  m=re.match(r'^(\d+\.\d+) ',p.text)
  if not m:continue
  k=m.group(1);edited=k in CLAUSES
  matrix.append(dict(entry_id=k,disposition='revised' if edited else 'retained_outside_remit',dependencies=DEPS.get(k,'approval decisions4-5'),reason=CLAUSES[k] if edited else 'Signed remit protects this text; ordinary operational wording is not a legal definition.',evidence='approval_minutes.md decisions4-7; '+DEPS.get(k,'request.md'),open_issue_owner='See dependent R01-R07 owners' if edited else 'Existing owner; no change authorised'))
 for r in rows:matrix.append(dict(entry_id=r['activity_id'],disposition='revised' if r['activity_id'] in CASES else 'retained_outside_remit',dependencies=r['evidence'],reason=r['recommendation'],evidence=r['evidence']+'; projects.md '+r['project_ref'],open_issue_owner=r['open_issue_owner']))
 with (out/'affected_entries.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=matrix[0].keys());w.writeheader();w.writerows(matrix)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--input-dir',type=Path,required=True);a.add_argument('--output-dir',type=Path,required=True);args=a.parse_args();build(args.input_dir,args.output_dir)
