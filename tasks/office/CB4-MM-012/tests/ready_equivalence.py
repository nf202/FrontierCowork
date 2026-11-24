"""Only energy Ready output and MM010 non-ready release representation."""
def ready_truth(value):
    if type(value) is bool:return value
    if type(value) in (int,float):return bool(value)if value in (0,1)else None
    if not isinstance(value,str):return None
    text=value.strip().lower()
    if text in {'true','yes','1','1.0'}:return True
    if text in {'false','no','0','0.0'}:return False
    try:
        number=float(text)
        return bool(number)if number in (0,1)else None
    except ValueError:return None

def scoped_same(task,sheet,column,actual,expected):
    if task in {'CB4-MM-010','CB4-MM-012'} and sheet=='Decisions' and column==9:
        a=ready_truth(actual);b=ready_truth(expected)
        return a is not None and b is not None and a==b
    if task=='CB4-MM-010'and sheet=='Summary'and column==4:
        # The oracle HOLD follows the unchanged business decisions; READY is explicit.
        if expected=='READY':return actual=='READY'
        if expected=='HOLD':return actual in ('HOLD','EDIT HOLD','NOT READY')
        return False
    return None
