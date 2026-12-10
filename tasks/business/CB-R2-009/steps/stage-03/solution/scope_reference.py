"""Author interpretation of disclosed commission materials; source observations unchanged."""
import json

def update(w,cfg,rows,out):
 n=cfg['task_id'][-3:];end=len(rows)+1
 for name in ['ScopeReport','ScopeAudit','ScopeRegister']:
  if name in w:del w[name]
 if n=='007':
  s=w.create_sheet('ScopeReport');s.append(['contact','observations','yes_count','observed_rate','coverage_of_full_sample'])
  for r,contact in enumerate(sorted({x[1] for x in rows if x[1]!='NaN'}),2):
   s.append([contact,f'=SUMIF(Evidence!B2:B{end},A{r},Evidence!D2:D{end})',f'=SUMIF(Evidence!B2:B{end},A{r},Evidence!E2:E{end})',f'=IF(B{r}=0,"",C{r}/B{r})',f'=IF(ScopeAudit!B1=0,"",B{r}/ScopeAudit!B1)'])
  a=w.create_sheet('ScopeAudit');a.append(['full_sample_observations',f'=SUM(Evidence!D2:D{end})']);a.append(['included_observations',f'=SUM(ScopeReport!B2:B{s.max_row})']);a.append(['excluded_observations','=B1-B2']);a.append(['included_coverage','=IF(B1=0,"",B2/B1)'])
  d={'scope':'Retrospective recorded-channel observations for the Operations Evidence Committee; no prior-history selection. Full-sample audit retained.','packet_id':'Q-17','convention_or_service':'C11','basis_refs':[{'document':'A07-01','locator':'packet and meeting'},{'document':'A07-02','locator':'Q-17 class and convention applicability'},{'document':'A07-03','locator':'C11 RCD definition and C12 effective date'},{'document':'source_dictionary.json','locator':'original_source.scope'}],'rejected_alternatives':[{'alternative':'C12 joint-known population','reason':'Approved and filed before the meeting but effective July 1, later than June 12.'},{'alternative':'PVT prior-success-only population','reason':'Q-17 maps to RCD, while the growth proposal is for a separate pilot purpose.'}],'rationale':'Q-17 meets June 12 and is class RCD. C11 is effective then and defines recorded channels by known contact while retaining every prior outcome in each channel denominator. Unknown contact stays in full-sample coverage; C12 approval is not effectiveness. Source observations supply neither unique-customer identity nor causal or future outcomes. Work allocation can support evidence reconciliation only.'}
 else:
  s=w.create_sheet('ScopeRegister');s.append(['population_key','source_count','investigation_count','can_rewrite_source','can_contact_customer'])
  s.append(['inconsistent_history',f'=SUM(Evidence!H2:H{end})','=B2',0,0])
  s.append(['ordinary_no_history',f'=COUNTIFS(Evidence!D2:D{end},-1,Evidence!E2:E{end},0)',0,0,0])
  s.append(['recorded_history',f'=COUNTIFS(Evidence!D2:D{end},">=0",Evidence!E2:E{end},">0")',0,0,0])
  a=w.create_sheet('ScopeAudit');a.append(['source_observations',f'=COUNTA(Evidence!A2:A{end})']);a.append(['investigation_population','=SUM(ScopeRegister!C2:C4)']);a.append(['ordinary_population','=SUM(ScopeRegister!B3:B4)']);a.append(['covered_observations','=SUM(ScopeRegister!B2:B4)'])
  d={'scope':'Internal recorded history consistency investigation for the Data Operations steward; not source correction or contact execution.','packet_id':'H-17','convention_or_service':'DQ-CONSISTENCY','basis_refs':[{'document':'A09-01','locator':'H-17 intake and evidence handoff'},{'document':'A09-02','locator':'service assignment and retained authority'},{'document':'A09-03','locator':'DQ-CONSISTENCY mandate and correction rights'},{'document':'source_dictionary.json','locator':'limitations and original_source.scope'}],'rejected_alternatives':[{'alternative':'Treat all no-previous-contact rows as a contact queue and replace -1 with zero','reason':'H-18 proposal has neither H-17 assignment authority nor source-correction approval. -1 is a genuine sentinel; ordinary absent history is not inconsistent.'},{'alternative':'Unique-customer or dated recontact list','reason':'Anonymous source observations have no customer key or applicable calendar year.'}],'rationale':'The H-17 registry assigns DQ-CONSISTENCY to Data Operations. Its effective charter authorizes retaining and annotating internally inconsistent evidence for the steward, not overwriting source fields or contacting customers. Source pdays=-1 with previous=0 is ordinary absent history; a mismatch of those indicators is investigation evidence. This actual sample contains no such mismatch, so the eligible investigation population is zero. Existing approved effort/holds remain recorded, but cannot invent eligible records or delegate authority. H-18 later forwarding does not change owner or scope.'}
 (out/'scope_decision.json').write_text(json.dumps(d,indent=2)+'\n')
 return d

def export(data,hb):
 if 'ScopeActions' in hb:del hb['ScopeActions']
 s=hb.create_sheet('ScopeActions');s.append(['action','eligible_observations','approved_review_hours','schedulable_case_hours','source_rewrite','customer_contact'])
 ledger={str(r[0]):r for r in data['DecisionLedger'].iter_rows(min_row=2,values_only=True)};row=ledger['contradiction'];s.append(['internal_steward_investigation',data['ScopeAudit']['B2'].value,row[4], '=IF(AND(B2>0,OR(B3="active",B3="locked")),C2,0)',0,0]);s['A3']='resource_status';s['B3']=row[5]
