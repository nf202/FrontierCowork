"""Review-sheet business rows, including meaningful cells beyond topic/note.

Only wholly empty rows are ignored. Existing nonempty values are retained at
their original column under a unique, exact topic. New metadata can fill blank
cells or extend a row; it cannot replace an existing nonempty value.
"""


def empty(value):
    return value is None or (isinstance(value, str) and value == '')


def exact(a, b):
    # No whitespace, case, identifier, date, or bool/number coercion.
    return type(a) is type(b) and a == b


def index_rows(rows):
    indexed = {}
    errors = []
    for number, values in enumerate(rows, 1):
        row = tuple(values)
        if all(empty(v) for v in row):
            continue
        topic = row[0] if row else None
        if not isinstance(topic, str) or not topic.strip():
            errors.append('nonempty row lacks a text topic at row ' + str(number))
            continue
        if topic in indexed:
            errors.append('duplicate topic: ' + repr(topic))
            continue
        # Strip only empty padding at the right edge; internal positions remain.
        while row and empty(row[-1]):
            row = row[:-1]
        indexed[topic] = row
    return indexed, errors


def retained(previous, current):
    return all(empty(value) or (i < len(current) and exact(current[i], value))
               for i, value in enumerate(previous))


def verify_review_rows(current_rows, check, previous_rows=None, approval_note=None):
    current, errors = index_rows(current_rows)
    check('review_structure', not errors, '; '.join(errors) or None)
    header = current.get('topic', ())
    check('review_header', len(header) >= 2 and exact(header[1], 'note'))
    if approval_note is not None:
        row = current.get('human_method_scope', ())
        check('human_review', not errors and len(row) >= 2 and exact(row[1], approval_note))
    if previous_rows is not None:
        previous, old_errors = index_rows(previous_rows)
        check('review_previous_structure', not old_errors, '; '.join(old_errors) or None)
        for topic, row in previous.items():
            check('review_retained:' + repr(row),
                  not errors and not old_errors and topic in current and retained(row, current[topic]))
