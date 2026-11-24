def action_same(actual, expected, same):
    if expected in {'RESTORE A','RESTORE B'}:
        q=expected[-1]
        return isinstance(actual,str) and actual.strip().upper() in {'RESTORE '+q,'ROLLBACK '+q,q}
    return same(actual,expected)
