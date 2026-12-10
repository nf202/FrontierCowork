"""Published representation rules for CB4-LH deliverables (r2 repair).

Copied verbatim into each repaired task's tests/ directory.  Each rule is
published in that task's contract.md under "Machine-read representation".

1. Audit disposition (Audit column B): the FIRST disposition label (or listed
   synonym) in the cell is the machine-read disposition; text around it is
   free.  Case-insensitive.  A label negated by one of the two preceding words
   of the same clause (not/no/never/non/cannot/nor/without) is ignored.
   A cell with no label fails.  Only the labels published for the task count.
2. Word table headers: case-insensitive, whitespace-collapsed; a trailing unit
   in parentheses/brackets such as "(£)", "($)", "(GBP)", "(%)", "(t)",
   "(Ml/day)" is ignored.  Header words themselves must still match.
3. Word numeric cells: thousands separators and a leading/trailing currency
   symbol (£ $ €) or code (GBP/USD/EUR) are ignored; a value written with "%"
   is read as value/100; one parenthetical restatement, e.g.
   "0.6968 (69.68%)", is allowed only if it agrees with the primary number to
   its displayed precision.  Anything else is compared as text.
"""
import math
import re

SYNONYMS = {
    'accepted': ('accepted', 'selected', 'chosen'),
    'superseded': ('superseded',),
    'draft': ('draft',),
    'void': ('void', 'voided'),
    'future': ('future',),
    'posted': ('posted',),
    'pending': ('pending',),
    'signed': ('signed',),
    'received': ('received',),
    'promised': ('promised',),
    'not_effective': ('not effective', 'not yet effective'),
}
NEGATORS = {'not', 'no', 'never', 'non', 'cannot', 'nor', 'without'}


def _clauses(text):
    """Words grouped by clause; clause breaks are ; : , . ( ) [ ] and dashes."""
    return [re.sub(r'[^0-9a-z]+', ' ', part).split()
            for part in re.split(r'[;:,.()\[\]\u2013\u2014]|\s-\s', text.casefold())]


def classify_disposition(value, labels):
    if not isinstance(value, str):
        return None
    terms = sorted(((tuple(t.split()), label) for label in labels for t in SYNONYMS[label]),
                   key=lambda item: -len(item[0]))
    for words in _clauses(value):
        for i in range(len(words)):
            for term, label in terms:
                if tuple(words[i:i + len(term)]) != term:
                    continue
                # negation only counts inside the same clause, two words back
                if term[0] not in NEGATORS and NEGATORS & set(words[max(0, i - 2):i]):
                    continue
                return label
    return None


def disposition_same(actual, expected, labels):
    if expected not in labels:
        raise ValueError('oracle disposition outside the published label set: ' + repr(expected))
    return classify_disposition(actual, labels) == expected


_UNIT = re.compile(r'\s*[\(\[]\s*(?:£|\$|€|gbp|usd|eur|%|t|tonnes|ml/day|ml/d|mld|days?|months?)\s*[\)\]]\s*$')


def header_key(text):
    text = ' '.join(str(text or '').split()).casefold()
    return _UNIT.sub('', text).strip()


def headers_match(actual, spec):
    return len(actual) == len(spec) and all(header_key(a) == header_key(s) for a, s in zip(actual, spec))


_NUM = r'[-−]?\d+(?:\.\d+)?'
_CELL = re.compile(r'^(?P<main>' + _NUM + r')(?P<pct>%)?(?:\((?P<alt>' + _NUM + r')(?P<altpct>%)?\))?$')


def memo_number(text):
    """Return a float for a recognised numeric display, else None."""
    if isinstance(text, (int, float)) and not isinstance(text, bool):
        return float(text)
    if not isinstance(text, str):
        return None
    s = text.strip().replace(',', '').replace(' ', '').replace(' ', '')
    s = re.sub(r'^(?:£|\$|€|gbp|usd|eur)', '', s, flags=re.I)
    s = re.sub(r'(?:£|\$|€|gbp|usd|eur)$', '', s, flags=re.I)
    s = re.sub(r'^([-−])(?:£|\$|€)', r'\1', s)
    m = _CELL.match(s)
    if not m:
        return None
    main = float(m.group('main').replace('−', '-'))
    value = main / 100 if m.group('pct') else main
    if m.group('alt') is not None:
        alt_text = m.group('alt').replace('−', '-')
        alt = float(alt_text) / 100 if m.group('altpct') else float(alt_text)
        decimals = len(alt_text.split('.')[1]) if '.' in alt_text else 0
        slack = 0.5 * 10 ** -decimals / (100 if m.group('altpct') else 1) + 1e-12
        if not math.isfinite(alt) or abs(alt - value) > slack:
            return None
    return value if math.isfinite(value) else None
