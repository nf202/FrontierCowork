"""Render the actual continuing workbook after a disclosed colleague edit.

This produces public feedback, not evidence that a solver has viewed an image.
The host input observer must capture these bytes before the solver starts.
"""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
from openpyxl import load_workbook


def render(source, sheet_name, target):
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='visual010-feedback-') as tmp:
        tmp = Path(tmp)
        book = load_workbook(source)
        for sheet in book:
            sheet.sheet_state = 'visible' if sheet.title == sheet_name else 'hidden'
            if sheet.title != sheet_name:
                sheet.print_area = ''
        book.active = book.sheetnames.index(sheet_name)
        book.save(tmp / (target.name + '.xlsx'))
        subprocess.run(['libreoffice', '-env:UserInstallation=file://' + str(tmp / 'profile'),
                        '--headless', '--convert-to', 'pdf', '--outdir', str(target.parent),
                        str(tmp / (target.name + '.xlsx'))], check=True, timeout=180)
    subprocess.run(['pdftoppm', '-scale-to', '1800', '-png', '-singlefile',
                    str(target.with_suffix('.pdf')), str(target)], check=True, timeout=60)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage', type=int, choices=[2, 5], required=True)
    args = parser.parse_args()
    root = Path('/workspace')
    source = root / 'output/channels.xlsx'
    feedback = root / f'input/visual-feedback/stage-{args.stage:02}'
    feedback.mkdir(parents=True, exist_ok=True)
    receipt = {'stage': args.stage, 'origin': 'constructed_review_over_actual_continuing_workbook',
               'solver_image_observation': 'not_measured', 'workbook_present': source.exists()}
    sheet_name = 'Dashboard' if args.stage == 2 else 'Comparison'
    if not source.exists():
        receipt['status'] = 'previous_workbook_missing'
    else:
        book = load_workbook(source)
        if sheet_name not in book.sheetnames:
            receipt['status'] = 'previous_comparison_missing'
        else:
            sheet = book[sheet_name]
            # The stage-5 colleague edit is a real native object relocation,
            # applied after the retained May exclusion and its human annotation.
            if args.stage == 5 and sheet._charts:
                sheet._charts[0].anchor = 'A3'
                sheet._charts[0].width = 23
                sheet._charts[0].height = 12
                book.save(source)
                receipt['constructed_edit'] = 'Comparison native chart moved onto header/annotation area'
            shutil.copy2(source, feedback / 'before.xlsx')
            render(source, sheet_name, feedback / 'before')
            receipt.update(status='rendered_actual_workbook', sheet=sheet_name,
                           workbook_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                           png_sha256=hashlib.sha256((feedback / 'before.png').read_bytes()).hexdigest(),
                           pdf_sha256=hashlib.sha256((feedback / 'before.pdf').read_bytes()).hexdigest())
    (feedback / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')


if __name__ == '__main__':
    main()
