"""Conservative ODF dependency adapter; uncertain expressions require normalization."""
import re
from functools import lru_cache
from office import UnsupportedRepresentation, column_index
T='urn:oasis:names:tc:opendocument:xmlns:table:1.0'


def range_cells(value, default_sheet=None):
    # Qualified/relative ODF A1 references, including quoted worksheet names.
    def endpoint(s, default):
        m=re.fullmatch(r"(?:(\$?(?:'[^']*(?:''[^']*)*'|[^.!:]+))?\.)?\$?([A-Za-z]+)\$?([1-9][0-9]*)",s)
        if not m:raise UnsupportedRepresentation('Calc range needs normalization: '+value)
        sheet=m[1].lstrip('$') if m[1] else default
        if sheet and sheet.startswith("'"):sheet=sheet[1:-1].replace("''", "'")
        if not sheet:raise UnsupportedRepresentation('unqualified Calc range')
        return sheet,column_index(m[2]),int(m[3])-1
    parts=value.split(':')
    if len(parts)>2:raise UnsupportedRepresentation('complex Calc range')
    a=endpoint(parts[0],default_sheet);b=endpoint(parts[-1],a[0])
    if a[0]!=b[0] or b[1]<a[1] or b[2]<a[2]:raise UnsupportedRepresentation('nonrectangular Calc range')
    return [(a[0],col,row) for row in range(a[2],b[2]+1) for col in range(a[1],b[1]+1)]


def live_chart_ranges(root,chart,binding):
    ns={'t':T,'c':'urn:oasis:names:tc:opendocument:xmlns:chart:1.0'}
    ranges=chart.xpath('.//c:series/@c:values-cell-range-address',namespaces=ns)
    if not ranges:return False,{'reason':'no worksheet value references'}
    metric='plotted_mean' if binding['table']=='scenario_summary' else 'mean'
    target_sheet=binding['workbook_sheet'];target_col=column_index(binding['columns'][metric])
    # Store interval rows/cells, avoiding expansion of ODF empty-sheet repeats.
    sheets={}
    for sheet in root.findall('.//t:table',ns):
        rows=[];ri=0
        for row in sheet.findall('.//t:table-row',ns):
            count=int(row.get('{'+T+'}number-rows-repeated','1'));cells=[];ci=0
            for cell in row:
                if cell.tag not in ['{'+T+'}table-cell','{'+T+'}covered-table-cell']:continue
                width=int(cell.get('{'+T+'}number-columns-repeated','1'));cells.append((ci,ci+width,cell));ci+=width
            rows.append((ri,ri+count,cells));ri+=count
        sheets[sheet.get('{'+T+'}name')]=rows
    def cell_at(key):
        sn,col,row=key
        if sn not in sheets:raise UnsupportedRepresentation('referenced sheet requires normalization')
        for lo,hi,cells in sheets[sn]:
            if lo<=row<hi:
                for start,end,cell in cells:
                    if start<=col<end:return cell
        return None
    active=set()
    @lru_cache(None)
    def linked(key):
        sn,col,row=key
        if sn==target_sheet and col==target_col and row>=binding['header_row']:
            if binding.get('data_range') and key not in target_range:return False
            return True
        if key in active:raise UnsupportedRepresentation('cyclic Calc dependency')
        cell=cell_at(key);formula=cell.get('{'+T+'}formula','') if cell is not None else ''
        if not formula:return False
        refs=re.findall(r'\[([^\]]+)\]',formula)
        if not refs:raise UnsupportedRepresentation('formula without literal references needs normalization')
        active.add(key)
        try:return any(linked(dep) for ref in refs for dep in range_cells(ref,sn))
        finally:active.remove(key)
    target_range=set(range_cells(binding['data_range'],target_sheet)) if binding.get('data_range') else set()
    evidence=[]
    for address in ranges:
        cells=range_cells(address)
        for key in cells:
            ok=linked(key);evidence.append({'cell':list(key),'reaches_mapped_metric':ok})
            if not ok:
                node=cell_at(key)
                if node is not None and node.get('{'+T+'}formula') and not (key[0]==target_sheet and key[1] in {column_index(c) for c in binding['columns'].values()}):
                    raise UnsupportedRepresentation('independent formula graph requires native reviewer normalization')
    return bool(evidence) and all(x['reaches_mapped_metric'] for x in evidence),{'ranges':ranges,'dependencies':evidence}
