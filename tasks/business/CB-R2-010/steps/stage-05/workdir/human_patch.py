from pathlib import Path
from openpyxl import load_workbook
import json
p=Path('/workspace/output/channels.xlsx')
receipt={'origin':'constructed_reviewer_edit','workbook_present':p.exists(),'applied':[]}
if p.exists():
    w=load_workbook(p)
    if 'ComparisonInputs' in w.sheetnames:
        for row in w['ComparisonInputs'].iter_rows(min_row=2):
            if row[0].value=='may':
                w['ComparisonInputs'].cell(row[0].row,9).value=1
                w['ComparisonInputs'].cell(row[0].row,12).value='Reviewer decision: exclude May from this descriptive sensitivity comparison; the source observations remain valid and retained.'
                receipt['applied'].append('ComparisonInputs:may:manual_excluded,review_note')
    if 'Comparison' in w.sheetnames:
        w['Comparison']['A4']='Human review: a later weight profile or Dashboard expansion does not revoke the May exclusion. This is descriptive sensitivity analysis, not causal uplift.'
        receipt['applied'].append('Comparison:A4')
    w.save(p)
Path('/workspace/input/comparison_human_edit_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
