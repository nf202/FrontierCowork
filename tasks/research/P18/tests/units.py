"""Public physical-unit adapter shared by tables, native probes and replays.

Only representation changes here: concentration in ug/m3, coverage as fraction.
Unknown declarations require semantic review, never acceptance or a zero score.
"""
import re, unicodedata
from office import UnsupportedRepresentation, BindingError
SURFACES=('result','workbook','docx','calc_chart','word_chart','word_embedded')
DEFAULTS={'mean':'ug/m3','plotted_mean':'ug/m3','coverage':'fraction'}

def factor(unit,field):
 if not isinstance(unit,str):raise UnsupportedRepresentation('unit declaration requires normalization: '+repr(unit))
 s=unicodedata.normalize('NFKC',unit).lower().replace('μ','u').replace('µ','u')
 s=re.sub(r'\s+','',s).replace('^','').replace('−','-').replace('·','').replace('*','')
 if field=='coverage':
  if s in ('fraction','ratio','1','dimensionless'):return 1.
  if s in ('%','percent','percentage'):return .01
 else:
  # SI concentration notations, including the source's named unit.
  s=s.replace('micrograms','ug').replace('microgram','ug').replace('milligrams','mg').replace('milligram','mg').replace('nanograms','ng').replace('nanogram','ng')
  s=s.replace('cubicmeter','m3').replace('(lc)','')
  m=re.fullmatch(r'(ug|mg|ng|g)(?:/m3|m-3)',s)
  if m:return {'ug':1.,'mg':1000.,'ng':.001,'g':1e6}[m[1]]
 raise UnsupportedRepresentation('unknown or incompatible declared unit for '+field+': '+unit)

def surface_units(binding,surface):
 declarations=binding.get('units',{})
 if not isinstance(declarations,dict):raise UnsupportedRepresentation('unit mapping requires reviewer normalization')
 if set(declarations)-set(SURFACES):raise UnsupportedRepresentation('unrecognized unit mapping surface')
 units=declarations.get(surface,{})
 if not isinstance(units,dict):raise UnsupportedRepresentation('unit mapping must identify fields; normalize alternate declaration')
 if set(units)-set(DEFAULTS):raise UnsupportedRepresentation('unit mapping contains unsupported field')
 for field,unit in units.items():factor(unit,field)
 return units

def validate_units(binding):
 for surface in SURFACES:surface_units(binding,surface)

def canonical_value(value,field,units):
 if value in (None,'','#N/A'):return value
 if field not in DEFAULTS:return value
 scale=factor(units.get(field,DEFAULTS[field]),field)
 return float(value)*scale

def normalize_tables(tables,binding,surface):
 units=surface_units(binding,surface)
 result={}
 for table,rows in tables.items():
  result[table]=[]
  for row in rows:
   converted=dict(row)
   for field in DEFAULTS.keys() & row.keys():
    try:converted[field]=canonical_value(row[field],field,units)
    except (TypeError,ValueError) as e:
     if isinstance(e,UnsupportedRepresentation):raise
     # Preserve malformed/non-numeric values for ordinary rejection by compare.
     converted[field]=row[field]
   result[table].append(converted)
 return result

def normalize_pairs(pairs,binding,surface):
 units=surface_units(binding,surface)
 field='plotted_mean' if binding['table']=='scenario_summary' else 'mean'
 result=[]
 for key,value in pairs:
  try:value=canonical_value(value,field,units)
  except (TypeError,ValueError) as e:
   if isinstance(e,UnsupportedRepresentation):raise
  result.append((key,value))
 return result
