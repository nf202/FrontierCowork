"""Only MM013 nonperformed start/end; no work means no actual timestamp."""
def unscheduled(row):
    return row[7] in {'CANCELLED','QUERY HOLD','AUTH HOLD'} and row[9]==0

def valid_no_time_pair(start,end):
    blank=lambda value:value is None or (isinstance(value,str)and not value.strip())
    zero=lambda value:type(value)in(int,float)and value==0
    return (blank(start)and blank(end))or(zero(start)and zero(end))
