import re
REGIONS={'NSW':'New South Wales','VIC':'Victoria','QLD':'Queensland','SA':'South Australia','WA':'Western Australia','TAS':'Tasmania','NT':'Northern Territory','ACT':'Australian Capital Territory'}
def canonical_field(key,value):
 s=str(value).strip()
 if key=='region':return REGIONS.get(s.upper(),s)
 if key=='year':
  m=re.fullmatch(r'(\d{4})\s*[-–—/]\s*(\d{2}|\d{4})',s)
  if m:return m[1]+'-'+m[2][-2:]
 return s
def canonical_quarter_2023(value):
    """Accept equivalent labels in the explicitly fixed 2023 domain only."""
    import re
    text=str(value).strip().upper()
    m=re.fullmatch(r'(?:2023[\s/_\-–—]*)?Q([1-4])',text) or re.fullmatch(r'Q([1-4])[\s/_\-–—]*2023',text)
    return '2023Q'+m.group(1) if m else text
