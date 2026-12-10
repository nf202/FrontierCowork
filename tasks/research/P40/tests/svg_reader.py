"""Structural editability only; actual chart meaning stays with public rubric."""
from xml.etree import ElementTree as ET
from representation import UnsupportedRepresentation


def editable_svg(path):
    root=ET.parse(path).getroot()
    local=lambda e:e.tag.rsplit('}',1)[-1]
    if local(root)!='svg':return False
    # All ordinary SVG vector/text objects are editable, including referenced
    # objects, outlined labels, groups/transforms and CSS-styled objects.
    vector={'path','line','polyline','polygon','circle','ellipse','rect','text','use'}
    nodes=list(root.iter());tags={local(e) for e in nodes}
    if tags & {'script','foreignObject'}:
        raise UnsupportedRepresentation('interactive/embedded SVG content needs native semantic review')
    if 'image' in tags:
        if not tags & vector:return False
        raise UnsupportedRepresentation('mixed raster/vector content: review editable research objects')
    if not tags & vector:
        raise UnsupportedRepresentation('SVG drawing representation requires semantic review')
    # This establishes editable structure only, never the correctness/readability
    # of legends, curves, outlined text, gaps, styling or external references.
    return True
