#!/bin/sh
set -eu
python3 -I - <<'PY'
import csv,hashlib,json
from pathlib import Path
root=Path('/submission');survey=[101.24,101.31,101.18,101.05,100.97];chosen=[101.24,101.305,101.185,101.065,100.97]
alternatives=[]
for values,feasible,rationale in [(survey,False,'The unchanged survey violates the consecutive longitudinal grade constraint.'),(chosen,True,'Distribute the 25 mm total movement across the three interior supports; fixed endpoints are retained.')]:
    alternatives.append({'elevations_m':values,'feasible':feasible,'total_movement_m':sum(abs(a-b) for a,b in zip(values,survey)),'max_grade':max(abs(b-a)/20 for a,b in zip(values,values[1:])),'rationale':rationale})
rows=list(csv.DictReader((root/'r01/beam_results.csv').open()));service=[r for r in rows if r['case']=='service'];gov=max(service,key=lambda r:float(r['deflection_mm']))
audit={'support_alternatives':alternatives,'selected_elevations_m':chosen,'governing_service_span':int(gov['span_id']),'max_service_deflection_mm':float(gov['deflection_mm']),'max_stress_MPa':max(float(r['stress_MPa']) for r in rows),'plate_mass_kg':sum(float(r['plate_mass_kg']) for r in service),'invalidated':['load_sheet','beam_results','native_readback','step'],'preserved':['survey','source_drawings','material','r00']}
(root/'decision_audit.json').write_text(json.dumps(audit,indent=2)+'\n')
memo=('P01, E01 and S01 establish the bridge direction, girder section and support geometry. survey_elevations.csv and assumptions.md govern the retained endpoints, movement limits, physical units and analysis idealization. The source datum remains 500 m east, 1000 m north, with model vertical datum 100 m; geometry and calculations use their documented millimetre/metre conversions.\n\n'
'The original survey alternative was rejected for excessive adjacent grade. The selected alternative spends the full permitted 25 mm interior movement while preserving both endpoints; the decision audit reports both alternatives explicitly. The baseline r00 was actually built and solved with the provisional load_sheet.ods before the official clarification was requested. Its native files and receipt remain unchanged.\n\n'
'LC-01 invalidated load_sheet.ods, beam_results.csv, native_readback.json and bridge.step. The clarified crowd load applies to span 2, and wind remains service-only. I updated live applicability cells, recalculated with LibreOffice, rebuilt the editable FreeCAD member geometry and STEP, reran variable-section beam analysis, and regenerated the station table. The datum, survey, source drawings, material and r00 were preserved.\n\n'
'The selected 32 mm cover plates occur only on span 2; both girders have the same stock thickness and centered 8 m plate length. The audit reports the governing service span, deflection, stress and added mass derived from this native solve. The release remains a conceptual Euler-Bernoulli simply supported beam idealization: no continuity, shear deformation, connection slip, local buckling, fatigue, dynamics or lateral stability credit is taken. It is not a construction approval. Native FreeCAD and LibreOffice artifacts are saved and independently reopened by the release verifier. The receipt inventory binds their actual sha256 values and the runtime manifest; the r01 receipt binds both the issued event and the preserved r00 parent.\n')
(root/'review_memo.md').write_text(memo)
PY
