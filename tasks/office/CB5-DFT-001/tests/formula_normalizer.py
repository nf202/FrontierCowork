"""Normalize function serialization only; quoted text and references stay meaningful."""
import re

def expression(value):
    text = str(value).strip()
    pieces = []
    start = i = 0
    while i < len(text):
        if text[i] not in ('"', "'"):
            i += 1
            continue
        if i > start:
            pieces.append((False, text[start:i]))
        quote = text[i]
        j = i + 1
        while j < len(text):
            if text[j] == quote:
                if j + 1 < len(text) and text[j + 1] == quote:
                    j += 2
                    continue
                j += 1
                break
            j += 1
        pieces.append((True, text[i:j]))
        i = start = j
    if start < len(text):
        pieces.append((False, text[start:]))
    def function(match):
        token = match.group(0)
        token = re.sub(r'^(?:(?:_xlfn|_xlws)\.)+', '', token, flags=re.I)
        return token.upper()
    return ''.join(part if quoted else re.sub(r'[A-Za-z_][A-Za-z0-9_.]*(?=\s*\()', function, part) for quoted, part in pieces)
