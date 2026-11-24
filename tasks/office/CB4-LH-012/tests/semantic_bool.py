"""Accept boolean representation only for the explicitly reviewed public fields."""
from pathlib import Path
import json
FIELDS=json.loads((Path(__file__).parent/'semantic_fields.json').read_text())
def truth(value, pair):
    if type(value) is bool:return value
    if type(value) in (int,float):return bool(value) if value in (0,1) else None
    if not isinstance(value,str):return None
    text=' '.join(value.strip().lower().replace('_',' ').split())
    positive={'true','yes','1','1.0',pair[0]}
    negative={'false','no','0','0.0',pair[1]}
    if text in positive:return True
    if text in negative:return False
    return None

def field_same(key,actual,expected,fallback,tolerance=.005):
    if key not in FIELDS:return fallback(actual,expected,tolerance)
    a=truth(actual,FIELDS[key]);b=truth(expected,FIELDS[key])
    return a is not None and b is not None and a==b
