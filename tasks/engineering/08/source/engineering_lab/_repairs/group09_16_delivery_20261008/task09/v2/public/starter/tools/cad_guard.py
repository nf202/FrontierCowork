"""Restrict submitted FCStd to this task's built-in dimensional CAD graph."""
import pathlib
import re
import stat
import zipfile
import xml.etree.ElementTree as ET

OBJECT_TYPES={'Part::Box','Part::Cylinder','Part::Cut','Part::MultiFuse'}
PROPERTY_TYPES={
    'App::PropertyString','App::PropertyBool','App::PropertyInteger','App::PropertyFloat',
    'App::PropertyFloatConstraint','App::PropertyIntegerConstraint','App::PropertyLength',
    'App::PropertyAngle','App::PropertyPlacement','App::PropertyVector','App::PropertyLink',
    'App::PropertyLinkList','App::PropertyLinkSubList','App::PropertyMap','App::PropertyUUID','App::PropertyEnumeration',
    'App::PropertyExpressionEngine','Part::PropertyPartShape','Part::PropertyShapeHistory'}


def validate(path):
    with zipfile.ZipFile(path) as archive:
        members=archive.infolist()
        if len(members)>200 or sum(p.file_size for p in members)>30*1024*1024: raise ValueError('FCStd archive exceeds task bounds')
        names=[p.filename for p in members]
        if len(set(names))!=len(names): raise ValueError('duplicate FCStd members')
        if 'Document.xml' not in names: raise ValueError('FCStd Document.xml missing')
        if any(p.flag_bits&1 or stat.S_IFMT(p.external_attr>>16) not in (0,stat.S_IFREG) for p in members): raise ValueError('encrypted/non-regular FCStd members are not supported')
        for name in names:
            if name!='Document.xml' and not re.fullmatch(r'[A-Za-z0-9_]+\.brp',name): raise ValueError('unsupported FCStd archive member: '+name)
        xml=archive.read('Document.xml')
    if b'<!DOCTYPE' in xml.upper() or b'<!ENTITY' in xml.upper(): raise ValueError('FCStd XML entity declarations are not allowed')
    root=ET.fromstring(xml)
    objects=root.findall('./Objects/Object')
    if not objects or len(objects)>80: raise ValueError('FCStd object count is outside task bounds')
    objnames={obj.get('name') for obj in objects}
    if any(not name or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*',name) for name in objnames): raise ValueError('invalid/empty FCStd object name')
    if len(objnames)!=len(objects): raise ValueError('duplicate FCStd object names')
    for obj in objects:
        if obj.get('type') not in OBJECT_TYPES: raise ValueError('unsupported native object type: '+str(obj.get('type')))
    for prop in list(root.iter('Property'))+list(root.iter('_Property')):
        if prop.get('type') not in PROPERTY_TYPES: raise ValueError('unsupported native property type: '+str(prop.get('type')))
        if prop.get('name','').lower() in ('proxy','viewobject','module','class'): raise ValueError('executable/custom FreeCAD property rejected')
        if prop.get('type')=='App::PropertyLinkSubList':
            sub=prop.find('LinkSubList')
            if sub is None or len(sub) or sub.get('count','0')!='0': raise ValueError('attachment supports must remain empty')
        if prop.get('type')=='Part::PropertyShapeHistory' and (prop.tag!='_Property' or prop.get('name')!='History' or len(prop)):
            raise ValueError('shape history must be an empty transient native marker')
        if prop.get('name')=='AttacherType' and prop.find('String').get('value')!='Attacher::AttachEngine3D': raise ValueError('custom attachment engines are not supported')
        if prop.get('name')=='MapMode' and prop.find('Integer').get('value')!='0': raise ValueError('attachment map mode must remain deactivated')
    for expr in root.iter('ExpressionEngine'):
        if len(expr) or expr.get('count','0')!='0': raise ValueError('expressions are outside the supported dimensional CAD graph')
    native_types={obj.get('name'):obj.get('type') for obj in objects}
    for obj in root.findall('./ObjectData/Object'):
        allowed={'Part::Box':{'Part::AttachExtension'},'Part::Cylinder':{'Part::AttachExtension','Part::PrismExtension'}}.get(native_types.get(obj.get('name')),set())
        extensions=obj.findall('./Extensions/Extension')
        if len({ext.get('type') for ext in extensions})!=len(extensions): raise ValueError('duplicate native extensions rejected')
        if any(ext.get('type') not in allowed for ext in extensions): raise ValueError('extension is not native to the declared primitive')
    for link in list(root.iter('Link'))+list(root.iter('LinkSub')):
        target=link.get('value','')
        if target and target not in objnames: raise ValueError('external/unknown FreeCAD link rejected')
    for part in root.iter('Part'):
        if part.get('file') not in names: raise ValueError('external BRep reference rejected')
    for element in root.iter():
        if '{' in element.tag or ':' in element.tag: raise ValueError('XML namespaces are not supported')
        if any(word in element.tag.lower() for word in ('python','proxy','module','class')): raise ValueError('executable/custom XML tag rejected')
        if element.tag=='Extension' and (element.get('type') not in ('Part::AttachExtension','Part::PrismExtension') or len(element)):
            raise ValueError('custom/Python FreeCAD extensions are not supported')
        for key,value in element.attrib.items():
            if key.lower() in ('module','class','proxy'): raise ValueError('executable/custom XML attribute rejected')
            if key.lower()=='file' and value not in names: raise ValueError('external XML file reference rejected')
        if element.tag in ('Link','LinkSub','LinkList'):
            for key in ('value','name'):
                if key in element.attrib and element.get(key) and element.get(key) not in objnames: raise ValueError('non-local link target rejected')
    return {'archive_members':len(names),'objects':len(objects),'allowed_types':sorted({obj.get('type') for obj in objects})}
