"""Small, explicit OOXML transforms for source minimization and audit probes.

This module never executes macros or resolves external links. It preserves the
source's calculation parts rather than round-tripping them through an authoring
library which may discard unsupported Office objects. New reports use Artifact
Tool; this module is for package redaction and controlled native-engine probes.
"""
from pathlib import Path
import copy
import hashlib
import json
import posixpath
import zipfile
from lxml import etree as ET

S = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
P = 'http://schemas.openxmlformats.org/package/2006/relationships'
NS = {'s': S, 'r': R}


def xml(data):
    return ET.fromstring(data, parser=ET.XMLParser(resolve_entities=False, no_network=True))


def pack_read(path):
    with zipfile.ZipFile(path) as z:
        if sum(i.file_size for i in z.infolist()) > 150_000_000:
            raise ValueError('Office package too large')
        return {n: z.read(n) for n in z.namelist()}


def pack_write(parts, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for n, data in sorted(parts.items()):
            info = zipfile.ZipInfo(n, date_time=(2026, 10, 6, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)


def sheet_parts(parts):
    rels = {x.get('Id'): (x.get('Target').lstrip('/') if x.get('Target').startswith('/') else posixpath.normpath('xl/' + x.get('Target')))
            for x in xml(parts['xl/_rels/workbook.xml.rels'])}
    return {x.get('name'): rels[x.get('{'+R+'}id')]
            for x in xml(parts['xl/workbook.xml']).findall('s:sheets/s:sheet', NS)}


def cell_value(cell, value):
    for child in list(cell):
        if ET.QName(child).localname in ('v', 'f', 'is'):
            cell.remove(child)
    cell.attrib.pop('t', None)
    if value is None:
        return
    if isinstance(value, str):
        cell.set('t', 'inlineStr')
        t = ET.SubElement(ET.SubElement(cell, '{'+S+'}is'), '{'+S+'}t')
        t.text = value
        t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    else:
        ET.SubElement(cell, '{'+S+'}v').text = str(value)


def patch_cells(source, destination, patches):
    """Change precisely named cells on a disposable native-regression copy."""
    parts = pack_read(source)
    mapping = sheet_parts(parts)
    for sheet, changes in patches.items():
        tree = xml(parts[mapping[sheet]])
        data = tree.find('s:sheetData', NS)
        cells = {c.get('r'): c for c in data.findall('s:row/s:c', NS)}
        rows = {int(r.get('r')): r for r in data}
        for address, value in changes.items():
            c = cells.get(address)
            if c is None:
                rn = int(''.join(ch for ch in address if ch.isdigit()))
                row = rows.get(rn)
                if row is None:
                    row = ET.SubElement(data, '{'+S+'}row', r=str(rn))
                    rows[rn] = row
                c = ET.SubElement(row, '{'+S+'}c', r=address)
            cell_value(c, value)
        # Keep worksheet rows/cells in canonical document order.
        for row in data:
            def colnum(c):
                n = 0
                for ch in c.get('r'):
                    if ch.isalpha(): n = n * 26 + ord(ch.upper()) - 64
                return n
            row[:] = sorted(row, key=colnum)
        data[:] = sorted(data, key=lambda r: int(r.get('r')))
        parts[mapping[sheet]] = ET.tostring(tree, xml_declaration=True, encoding='UTF-8')
    parts.pop('xl/calcChain.xml', None)
    for n in ('xl/_rels/workbook.xml.rels', '[Content_Types].xml'):
        t = xml(parts[n])
        for child in list(t):
            if 'calcChain' in (child.get('Target', '') + child.get('PartName', '')):
                t.remove(child)
            elif ET.QName(child).localname == 'pageSetup':
                child.attrib.pop('{'+R+'}id', None)
        parts[n] = ET.tostring(t, xml_declaration=True, encoding='UTF-8')
    pack_write(parts, destination)


def minimize(source, destination, plan, receipt):
    parts = pack_read(source)
    mapping = sheet_parts(parts)
    actual = hashlib.sha256(Path(source).read_bytes()).hexdigest()
    if actual != plan['source_sha256']:
        raise ValueError('Source hash does not match reviewed minimization plan')
    operations = plan['cell_operations']
    by_sheet = {}
    for op in operations:
        by_sheet.setdefault(op['sheet'], []).append(op)
    sst = xml(parts['xl/sharedStrings.xml']) if 'xl/sharedStrings.xml' in parts else None
    strings = list(sst) if sst is not None else []
    applied = []
    for sn, part in mapping.items():
        t = xml(parts[part])
        cells = {c.get('r'): c for c in t.findall('s:sheetData/s:row/s:c', NS)}
        # Inline each *used* string so deleted personal text cannot remain in SST.
        for c in cells.values():
            if c.get('t') == 's':
                value = c.find('s:v', NS)
                item = copy.deepcopy(strings[int(value.text)])
                item.tag = '{'+S+'}is'
                c.remove(value)
                c.set('t', 'inlineStr')
                c.append(item)
        for op in by_sheet.get(sn, []):
            if op['operation'] == 'replace_comment_text':
                continue
            c = cells.get(op['cell'])
            if c is None:
                raise ValueError(f'Missing minimization cell: {sn}!{op["cell"]}')
            if c.find('s:f', NS) is not None:
                raise ValueError('Minimization must not replace formulas')
            cell_value(c, op.get('replacement') if op['operation'] == 'replace_value' else None)
            applied.append({k: v for k, v in op.items() if k != 'old_text'})
        for child in list(t):
            if ET.QName(child).localname in ('drawing', 'legacyDrawing', 'legacyDrawingHF', 'oleObjects', 'controls', 'extLst'):
                t.remove(child)
        parts[part] = ET.tostring(t, xml_declaration=True, encoding='UTF-8')
        relfile = posixpath.dirname(part) + '/_rels/' + posixpath.basename(part) + '.rels'
        if relfile in parts:
            rt = xml(parts[relfile])
            for rel in rt:
                if rel.get('Type', '').endswith('/comments'):
                    cp = posixpath.normpath(posixpath.dirname(part) + '/' + rel.get('Target'))
                    comments = xml(parts[cp])
                    authors = comments.find('s:authors', NS)
                    if authors is not None:
                        for a in authors: a.text = 'Source'
                    for op in by_sheet.get(sn, []):
                        if op['operation'] != 'replace_comment_text': continue
                        matches = comments.xpath('.//s:comment[@ref=$r]', namespaces=NS, r=op['cell'])
                        if not matches: raise ValueError('Missing comment in reviewed plan')
                        for comment in matches:
                            ct = comment.find('s:text', NS)
                            ct.clear()
                            ET.SubElement(ct, '{'+S+'}t').text = op['replacement']
                        applied.append(op)
                    parts[cp] = ET.tostring(comments, xml_declaration=True, encoding='UTF-8')
    workbook = xml(parts['xl/workbook.xml'])
    removed_workbook_metadata = []
    for node in list(workbook.iter()):
        if ET.QName(node).localname == 'absPath':
            parent = node.getparent()
            parent.remove(node)
            removed_workbook_metadata.append('absPath')
            while parent is not workbook and len(parent) == 0:
                grand = parent.getparent()
                grand.remove(parent)
                parent = grand
    parts['xl/workbook.xml'] = ET.tostring(workbook, xml_declaration=True, encoding='UTF-8')
    drop = {n for n in parts if any(token in n.lower() for token in
            ('vbaproject', '/media/', '/drawings/', '/activex/', '/ctrlprops/', '/embeddings/', 'customui/', 'printersettings/'))}
    drop.update(n for n in parts if n.startswith('docProps/'))
    drop.update(n for n in ('xl/sharedStrings.xml', 'xl/calcChain.xml') if n in parts)
    for n in drop: parts.pop(n, None)
    for n in list(parts):
        if not n.endswith('.rels'): continue
        root = xml(parts[n])
        ownerdir = '' if n == '_rels/.rels' else n.split('/_rels/')[0] + '/'
        for rel in list(root):
            if rel.get('TargetMode') == 'External': continue
            target = posixpath.normpath(ownerdir + rel.get('Target', ''))
            if target not in parts:
                root.remove(rel)
        parts[n] = ET.tostring(root, xml_declaration=True, encoding='UTF-8')
    ct = xml(parts['[Content_Types].xml'])
    for child in list(ct):
        if child.get('PartName', '').lstrip('/') in drop:
            ct.remove(child)
        elif child.get('PartName') == '/xl/workbook.xml':
            child.set('ContentType', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml')
        elif child.get('Extension') in ('bin', 'vml'):
            ct.remove(child)
    parts['[Content_Types].xml'] = ET.tostring(ct, xml_declaration=True, encoding='UTF-8')
    pack_write(parts, destination)
    Path(receipt).parent.mkdir(parents=True, exist_ok=True)
    Path(receipt).write_text(json.dumps({'source_sha256': actual,
        'output_sha256': hashlib.sha256(Path(destination).read_bytes()).hexdigest(),
        'transformations': applied, 'removed_parts': sorted(drop),
        'removed_workbook_metadata': removed_workbook_metadata,
        'macros_executed': False, 'external_links_resolved': False,
        'rights_approval': False}, ensure_ascii=False, indent=2))
