"""Reject executable or externally referencing FreeCAD documents before loading."""
import re
import stat
import zipfile
import xml.etree.ElementTree as ET

OBJECT_TYPES = {'Part::Box', 'Part::Cylinder', 'Part::Cut', 'Part::MultiFuse'}
PROPERTY_TYPES = {'App::PropertyString', 'App::PropertyBool', 'App::PropertyInteger', 'App::PropertyFloat',
    'App::PropertyFloatConstraint', 'App::PropertyIntegerConstraint', 'App::PropertyLength', 'App::PropertyAngle',
    'App::PropertyPlacement', 'App::PropertyVector', 'App::PropertyLink', 'App::PropertyLinkList',
    'App::PropertyMap', 'App::PropertyUUID', 'App::PropertyEnumeration', 'App::PropertyExpressionEngine',
    'Part::PropertyPartShape', 'App::PropertyLinkSubList', 'Part::PropertyShapeHistory'}


def validate(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 20*1024*1024:
        raise ValueError('unsafe or oversized native document')
    with zipfile.ZipFile(path) as archive:
        members = archive.infolist()
        if len(members) > 300 or sum(member.file_size for member in members) > 40*1024*1024:
            raise ValueError('native archive bounds exceeded')
        names = [member.filename for member in members]
        if len(set(names)) != len(names) or 'Document.xml' not in names:
            raise ValueError('duplicate members or missing native XML')
        for member in members:
            if member.filename != 'Document.xml' and not re.fullmatch(r'[A-Za-z0-9_]+\.brp', member.filename):
                raise ValueError('unsupported native archive member')
            if member.flag_bits & 1 or stat.S_IFMT(member.external_attr >> 16) not in (0, stat.S_IFREG):
                raise ValueError('encrypted or non-regular native archive member')
        xml = archive.read('Document.xml')
    if b'<!DOCTYPE' in xml.upper() or b'<!ENTITY' in xml.upper():
        raise ValueError('XML declarations prohibited')
    root = ET.fromstring(xml)
    objects = root.findall('./Objects/Object')
    nameset = {obj.get('name') for obj in objects}
    if not 10 <= len(objects) <= 120 or len(nameset) != len(objects):
        raise ValueError('invalid native object count/names')
    if any(not name or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', name) for name in nameset):
        raise ValueError('invalid object identifier')
    if any(obj.get('type') not in OBJECT_TYPES for obj in objects):
        raise ValueError('unsupported or executable native object type')
    for prop in list(root.iter('Property')) + list(root.iter('_Property')):
        if prop.get('type') not in PROPERTY_TYPES or prop.get('name', '').lower() in {'proxy','viewobject','module','class'}:
            raise ValueError('unsupported or executable native property')
        if prop.get('type') == 'App::PropertyLinkSubList':
            sub = prop.find('LinkSubList')
            if sub is None or len(sub) or sub.get('count', '0') != '0':
                raise ValueError('attachment supports must remain empty')
        if prop.get('type') == 'Part::PropertyShapeHistory' and (prop.tag != '_Property' or prop.get('name') != 'History' or len(prop)):
            raise ValueError('shape history must remain an empty transient marker')
        if prop.get('name') == 'AttacherType' and prop.find('String').get('value') != 'Attacher::AttachEngine3D':
            raise ValueError('custom attachment engine')
        if prop.get('name') == 'MapMode' and prop.find('Integer').get('value') != '0':
            raise ValueError('attachment map mode must remain deactivated')
    native_types = {obj.get('name'): obj.get('type') for obj in objects}
    for obj in root.findall('./ObjectData/Object'):
        allowed = {'Part::Box': {'Part::AttachExtension'}, 'Part::Cylinder': {'Part::AttachExtension', 'Part::PrismExtension'}}.get(native_types.get(obj.get('name')), set())
        extensions = obj.findall('./Extensions/Extension')
        if len({ext.get('type') for ext in extensions}) != len(extensions) or any(ext.get('type') not in allowed for ext in extensions):
            raise ValueError('extension not native to declared primitive')
    for element in root.iter():
        if '{' in element.tag or ':' in element.tag or any(word in element.tag.lower() for word in ('python','proxy','module','class')):
            raise ValueError('custom native XML element')
        if element.tag == 'Extension' and (element.get('type') not in ('Part::AttachExtension', 'Part::PrismExtension') or len(element)):
            raise ValueError('custom native extension')
        if element.tag == 'ExpressionEngine' and (len(element) or element.get('count','0') != '0'):
            raise ValueError('expressions prohibited')
        for key, value in element.attrib.items():
            if key.lower() in {'module','class','proxy'} or (key.lower() == 'file' and value not in names):
                raise ValueError('external/executable XML reference')
        if element.tag in {'Link','LinkSub','LinkList'}:
            if any(element.get(key) and element.get(key) not in nameset for key in ('value','name')):
                raise ValueError('non-local native link')
    return {'objects': len(objects), 'members': len(names), 'object_types': sorted({obj.get('type') for obj in objects})}
