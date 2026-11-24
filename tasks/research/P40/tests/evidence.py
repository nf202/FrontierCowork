"""Source identity, located fact and temporal containment, independent of layout."""
import calendar, json, math, re
from datetime import date, datetime
from representation import Findings, UnsupportedRepresentation


def parts_for(locator):
    if locator == '': return []  # RFC 6901 document root
    if locator.startswith('/'):
        parts=locator[1:].split('/')
        if any(re.search(r'~(?![01])',p) for p in parts):
            raise ValueError('invalid JSON Pointer escape')
        return [p.replace('~1','/').replace('~0','~') for p in parts]
    if not locator.startswith('$'):
        raise UnsupportedRepresentation('source locator requires semantic resolution')
    parts=[];pos=1
    token=re.compile(r'''\.([A-Za-z_][A-Za-z_0-9]*)|\[(0|[1-9]\d*)\]|\["((?:[^"\\]|\\.)*)"\]|\['([^'\\]*)'\]''')
    while pos<len(locator):
        m=token.match(locator,pos)
        if not m:raise UnsupportedRepresentation('JSONPath selection requires semantic resolution')
        parts.append(m.group(1) if m.group(1) is not None else m.group(2) if m.group(2) is not None else json.loads('"'+m.group(3)+'"') if m.group(3) is not None else m.group(4));pos=m.end()
    return parts


def select(value,parts):
    for part in parts:
        if isinstance(value,list):
            if not re.fullmatch(r'0|[1-9]\d*',part):raise ValueError('invalid array index')
            value=value[int(part)]
        else:value=value[part]
    return value


def numeric_equal(actual,expected):
    a=float(actual);b=float(expected)
    return math.isfinite(a) and math.isfinite(b) and math.isclose(a,b,rel_tol=1e-9,abs_tol=1e-6)


def period(text):
    """Inclusive station-calendar bounds; timestamps retain their local date."""
    text=text.strip()
    # Split only explicit interval separators, never date hyphens or offset signs.
    for sep in ['/', '..', ' to ', '至', '–', '—']:
        if sep in text:
            ends=text.split(sep)
            if len(ends)==2:
                a=period(ends[0])[0];b=period(ends[1])[1]
                if a>b:raise ValueError('reversed time interval')
                return a,b
    wy=re.fullmatch(r'(?:WY|water\s*year|水文年)\s*[-:]?\s*(\d{4})',text,re.I)
    if wy:
        year=int(wy[1]);return date(year-1,10,1),date(year,9,30)
    if re.fullmatch(r'\d{4}',text):return date(int(text),1,1),date(int(text),12,31)
    if re.fullmatch(r'\d{4}-\d{2}',text):
        y,m=map(int,text.split('-'));return date(y,m,1),date(y,m,calendar.monthrange(y,m)[1])
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}',text):
        d=date.fromisoformat(text);return d,d
    if re.match(r'^\d{4}-\d{2}-\d{2}[Tt ]',text):
        d=datetime.fromisoformat(text.replace('t','T').replace('Z','+00:00')).date();return d,d
    raise UnsupportedRepresentation('time expression requires semantic interpretation: '+text)


def station_context(document,parts):
    # Locate nearest enclosing sourceInfo, shared by raw series and public metadata.
    for n in range(len(parts),-1,-1):
        node=select(document,parts[:n])
        if isinstance(node,dict) and 'sourceInfo' in node:
            codes=node['sourceInfo'].get('siteCode',[])
            sites={str(c['value']) for c in codes if c.get('network','NWIS')=='NWIS'}
            if len(sites)==1:return sites.pop(),node
            raise UnsupportedRepresentation('ambiguous station identity')
    raise UnsupportedRepresentation('station association requires source semantic review')


def check_evidence(rows,inp,sites):
    located=set();findings=Findings();unresolved_counts=set()
    canonical=(inp/'F26/discharge_2020_2023.json').resolve()
    for index,r in enumerate(rows,1):
        try:
            p=(inp/r['source_ref'].removeprefix('input/')).resolve()
            # grader_fix_20261123: the brief reviews research inferences against the public scientific
            # anchors. An inference row whose source_ref is not an input file (e.g. it cites the solver's own
            # analysis.ods) cannot be locator-checked and goes to manual review instead of failing. Fact rows,
            # and inference rows that do cite an input file, are still checked as before.
            kind=str(r.get('fact_or_inference','')).strip().casefold()
            if ('infer' in kind or '推论' in kind or '推断' in kind) and not (p.is_relative_to(inp.resolve()) and p.is_file()):
                findings.pending.append('row '+str(index)+': research inference cites a non-input source; review against public scientific anchors');continue
            if not p.is_relative_to(inp.resolve()):raise ValueError('source outside input')
            document=json.loads(p.read_text());parts=parts_for(r['locator']);value=select(document,parts)
            site,context=station_context(document,parts)
            if site!=r['site']:raise ValueError('station/locator mismatch')
            count_array=(p==canonical and len(parts)==6 and parts[:2]==['value','timeSeries'] and parts[3]=='values' and parts[5]=='value')
            if count_array:
                if not isinstance(value,list) or not math.isfinite(float(r['extracted_value'])) or float(r['extracted_value'])!=len(value):raise ValueError('locator array count mismatch')
                located.add(site);continue
            # Supplemental observations and metadata never count as required raw arrays.
            observation=None
            for n in range(len(parts),-1,-1):
                node=select(document,parts[:n])
                if isinstance(node,dict) and 'dateTime' in node and 'value' in node:
                    observation=node;break
            pending=[]
            if observation is not None and r.get('time','').strip():
                try:
                    lo,hi=period(r['time']);day=date.fromisoformat(observation['dateTime'][:10])
                    if not lo<=day<=hi:raise ValueError('observation outside stated time')
                except UnsupportedRepresentation as ex:pending.append(str(ex))
            if observation is not None and parts[-1:] == ['value'] and value==observation['value']:
                unit=r.get('unit','').strip().casefold().replace('³','3').replace('^3','3').replace(' ','')
                factors={'cfs':1.,'ft3/s':1.,'ft3s-1':1.,'m3/s':0.028316846592,'m3s-1':0.028316846592}
                if context.get('variable',{}).get('unit',{}).get('unitCode')!='ft3/s':raise UnsupportedRepresentation('source unit requires adaptation')
                if unit in factors:
                    if not numeric_equal(float(r['extracted_value'])/factors[unit],value):raise ValueError('source value mismatch')
                elif unit in ['m3','ft3','count','records','dailyrecords']:raise ValueError('incompatible flow unit')
                else:pending.append('flow unit requires semantic interpretation')
            elif isinstance(value,(dict,list,bool)) or value is None:
                if json.loads(r['extracted_value'])!=value:raise ValueError('structured source value mismatch')
            elif str(value)!=r['extracted_value']:
                try:equal=numeric_equal(r['extracted_value'],value)
                except (ValueError,TypeError):equal=False
                if not equal:raise ValueError('source value mismatch')
            findings.pending.extend('row '+str(index)+': '+x for x in pending)
        except UnsupportedRepresentation as ex:
            findings.pending.append('row '+str(index)+': '+str(ex))
            # An unresolved original-JSON locator may be the required count. Defer,
            # never silently satisfy it; semantic adjudication must resolve both.
            if p==canonical:unresolved_counts.add(r.get('site'))
        except (ValueError,KeyError,IndexError,TypeError,OSError) as ex:
            findings.append('row '+str(index)+': '+str(ex))
    missing=set(sites)-located
    if missing-unresolved_counts:findings.append('missing required array count: '+', '.join(sorted(missing-unresolved_counts)))
    if missing & unresolved_counts:findings.pending.append('required count unresolved: '+', '.join(sorted(missing & unresolved_counts)))
    return findings
