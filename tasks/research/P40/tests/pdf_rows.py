"""Compare only keys/fields actually carried by each native table.

Canonical fields come from the declared Writer header map. PDF words are bound
to a physical row by vertical overlap, then ordered by x, including cells left
of Site. No whole-document token scan or site-first assumption is used.
"""
import re
from display_rounding import compare_display,display_equal,MISSING

def pdf_row_matches(pages,fields,target):
    for words in pages:
        for anchor in words:
            if anchor[4]!=target['site']:continue
            mid=(anchor[1]+anchor[3])/2
            row=sorted([w for w in words if w[1]<=mid<=w[3]],key=lambda w:w[0])
            tokens=[w[4] for w in row]
            # A row may share its y coordinate with another side-by-side table.
            # Try contiguous numeric cell sequences; no crossing page or y bands.
            for start in range(len(tokens)):
                cursor=start;candidate={}
                for field in fields:
                    if target[field] is None:
                        candidate[field]=None
                        if cursor<len(tokens) and tokens[cursor].casefold() in MISSING:cursor+=1
                    elif cursor<len(tokens):
                        token=tokens[cursor];cursor+=1
                        if re.search(r'[eE][+-]$',token) and cursor<len(tokens):token+=tokens[cursor];cursor+=1
                        if field=='coverage' and cursor<len(tokens) and tokens[cursor]=='%':token+='%';cursor+=1
                        candidate[field]=token
                try:
                    if not compare_display([candidate],[target],fields=fields):
                        # Null last cell may not silently consume a numeric value.
                        if target[fields[-1]] is None and cursor<len(tokens):
                            try:float(tokens[cursor]);continue
                            except ValueError:pass
                        return True
                except (ValueError,KeyError,TypeError):pass
    return False

def check_groups(pages,groups,wanted):
    indexed={(str(r['site']),int(r['water_year'])):r for r in wanted}
    results=[]
    for index,(fields,rows) in enumerate(groups):
        for row in rows:
            key=(str(row['site']),int(float(row['water_year'])))
            target=indexed.get(key)
            results.append((bool(target) and pdf_row_matches(pages,[f for f in fields if f in target],target),f'{index}:{key}'))
    return results
