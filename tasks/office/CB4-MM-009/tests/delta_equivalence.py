"""Only MM009 Claim difference equivalence; no business/status relaxation."""
def matching_modes(actual, expected):
    if type(actual) not in (int, float) or type(expected) not in (int, float):
        return set()
    tolerance=max(1e-7,abs(expected)*1e-9)
    return {name for name,value in [('signed',expected),('absolute',abs(expected))]
            if abs(actual-value)<tolerance}
