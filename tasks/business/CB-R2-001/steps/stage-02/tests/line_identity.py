"""Read labelled source identities without prescribing display punctuation."""
import re
from html.parser import HTMLParser


class DescriptionText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def line_identity(description):
    parser = DescriptionText()
    parser.feed(str(description or ''))
    text = ' '.join(parser.parts)
    labels = [r'\bsource(?:_|\s|-)*row\b', r'\bstock(?:_|\s|-)*code\b']
    if any(len(re.findall(label, text, re.I)) != 1 for label in labels):
        return None
    separator = r'["\']?\s*(?:[:=]\s*)?["\']?'
    end = r'(?=$|[\s;,"\'(){}\[\]])'
    rows = re.findall(r'\bsource(?:_|\s|-)*row\b' + separator + r'(\d+)' + end, text, re.I)
    stocks = re.findall(r'\bstock(?:_|\s|-)*code\b' + separator + r'([A-Za-z0-9][A-Za-z0-9._-]*)' + end, text, re.I)
    # An ambiguous description must not silently resolve to its last label.
    if len(rows) != 1 or len(stocks) != 1:
        return None
    return rows[0], stocks[0]
