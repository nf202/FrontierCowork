"""CB-R2-009 only: version-labelled history and unordered decision key sets.

No policy/source array is reordered. Invalid/duplicate JSON keys fail closed.
This helper does not infer, remove, or repair future or missing versions.
"""
import json


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate JSON key: ' + key)
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError('nonfinite JSON number: ' + value)


def normalize(history):
    if type(history) is list:
        result = {}
        for entry in history:
            if type(entry) is not dict or type(entry.get('version')) is not str:
                raise ValueError('unlabelled entry')
            version = entry['version']
            if version in result:
                raise ValueError('duplicate version')
            result[version] = entry
        history = result
    if type(history) is not dict:
        raise ValueError('history must be a version mapping or entry array')
    result = {}
    fields = {'version', 'policy', 'source_keys', 'active_keys', 'retired_keys'}
    for version, entry in history.items():
        if type(version) is not str or type(entry) is not dict or set(entry) != fields:
            raise ValueError('invalid version entry fields')
        if type(entry['version']) is not str or entry['version'] != version:
            raise ValueError('version label mismatch')
        copy = dict(entry)
        for key in ('active_keys', 'retired_keys'):
            members = entry[key]
            if type(members) is not list or any(type(x) is not str for x in members):
                raise ValueError('invalid key list')
            if len(set(members)) != len(members):
                raise ValueError('duplicate decision key')
            copy[key] = sorted(members)
        result[version] = copy
    return result


def exact(left, right):
    # Python's True == 1 must not allow a fabricated policy value.
    if type(left) is not type(right):
        return False
    if type(right) is dict:
        return set(left) == set(right) and all(exact(left[k], right[k]) for k in right)
    if type(right) is list:
        return len(left) == len(right) and all(exact(a, b) for a, b in zip(left, right))
    return left == right


def equivalent_history(actual, expected):
    try:
        return exact(normalize(actual), normalize(expected))
    except (ValueError, TypeError):
        return False


def history_matches_text(text, expected):
    try:
        actual = json.loads(text, object_pairs_hook=unique_object, parse_constant=reject_constant)
    except (ValueError, TypeError):
        return False
    return equivalent_history(actual, expected)
