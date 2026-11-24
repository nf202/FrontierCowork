#!/bin/sh
set -eu
python3 -I - <<'PY'
import json,zipfile,xml.etree.ElementTree as E
from pathlib import Path
Path('/submission/final-design.json').write_text(json.dumps({'support_elevations_m':[101.24,101.305,101.185,101.065,100.97],'plate_thickness_mm':[0,32,0,0]},indent=2)+'\n')
ns={'t':'urn:oasis:names:tc:opendocument:xmlns:table:1.0','o':'urn:oasis:names:tc:opendocument:xmlns:office:1.0','x':'urn:oasis:names:tc:opendocument:xmlns:text:1.0'}
with zipfile.ZipFile('/public/load_sheet.ods') as src,zipfile.ZipFile('/submission/final-loads.ods','w') as dst:
    tree=E.fromstring(src.read('content.xml'))
    tree.set('xmlns:of','urn:oasis:names:tc:opendocument:xmlns:of:1.2')
    table=tree.find('.//t:table',ns)
    for row_index,row in enumerate(table.findall('t:table-row',ns)):
        if row_index not in (1,2):continue
        cells=row.findall('t:table-cell',ns)
        for col,value in ((4,2),(5,1 if row_index==1 else 0)):
            cell=cells[col];cell.set('{'+ns['o']+'}value',str(value));cell.set('{'+ns['o']+'}value-type','float')
            for p in cell.findall('x:p',ns):p.text=str(value)
    for item in src.infolist():dst.writestr(item,E.tostring(tree,encoding='utf-8',xml_declaration=True) if item.filename=='content.xml' else src.read(item.filename))
PY
python3 /public/runtime/driver.py build --design /submission/final-design.json --out /submission/final.FCStd
python3 /public/runtime/driver.py solve --model /submission/final.FCStd --loads /submission/final-loads.ods --out /submission/r01 --event /event/clarification.json --parent /submission/r00
