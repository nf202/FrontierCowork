"""Preserve comment author/text/anchor without rewriting formulas or caches."""
import io,posixpath,zipfile,hashlib,xml.etree.ElementTree as ET
from pathlib import Path
S='http://schemas.openxmlformats.org/spreadsheetml/2006/main';R='http://schemas.openxmlformats.org/officeDocument/2006/relationships';NS={'s':S}
def parts(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:entries=[(m,z.read(m.filename)) for m in z.infolist()]
    content={m.filename:b for m,b in entries};wb=ET.fromstring(content['xl/workbook.xml']);rels={x.attrib['Id']:x.attrib['Target'] for x in ET.fromstring(content['xl/_rels/workbook.xml.rels'])};result={}
    for sh in wb.find('s:sheets',NS):
        target=rels[sh.attrib['{'+R+'}id']];sheet=target.lstrip('/') if target.startswith('/') else posixpath.normpath('xl/'+target);link=posixpath.dirname(sheet)+'/_rels/'+posixpath.basename(sheet)+'.rels'
        if link not in content:continue
        for rel in ET.fromstring(content[link]):
            if rel.attrib['Type'].endswith('/comments'):
                target=rel.attrib['Target'];name=target.lstrip('/') if target.startswith('/') else posixpath.normpath(posixpath.dirname(sheet)+'/'+target);result[sh.attrib['name']]=(name,ET.fromstring(content[name]))
    return entries,result
def comments(data):
    _,sheets=parts(data);result={}
    for sheet,(_,root) in sheets.items():
        authors=[a.text or '' for a in root.find('s:authors',NS)]
        for c in root.find('s:commentList',NS):result[sheet+'!'+c.attrib['ref']]={'author':authors[int(c.attrib['authorId'])],'text':''.join(x.text or '' for x in c.findall('.//s:t',NS))}
    return result
def repair_authors(path,expected):
    path=Path(path);raw=path.read_bytes();before=comments(raw);entries,sheets=parts(raw);changed={}
    for key,want in expected.items():
        if key not in before or before[key]['text']!=want['text']:raise ValueError('comment text or anchor changed: '+key)
        if before[key]['author']==want['author']:continue
        sheet,cell=key.rsplit('!',1);name,root=sheets[sheet];authors=root.find('s:authors',NS);names=[a.text or '' for a in authors]
        if want['author'] not in names:ET.SubElement(authors,'{'+S+'}author').text=want['author'];names.append(want['author'])
        next(c for c in root.find('s:commentList',NS) if c.attrib['ref']==cell).attrib['authorId']=str(names.index(want['author']));changed[name]=root
    if changed:
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w') as z:
            for info,data in entries:z.writestr(info,ET.tostring(changed[info.filename],encoding='utf-8',xml_declaration=True) if info.filename in changed else data)
        path.write_bytes(buf.getvalue())
    assert all(comments(path.read_bytes()).get(k)==v for k,v in expected.items())
    with zipfile.ZipFile(path) as z:assert all(z.read(info.filename)==data for info,data in entries if info.filename not in changed)
    return {'only_comment_parts_changed':sorted(changed),'before':before,'after':comments(path.read_bytes()),'formula_and_cache_parts_unchanged':True}
