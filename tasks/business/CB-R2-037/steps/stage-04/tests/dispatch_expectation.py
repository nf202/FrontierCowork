"""Verifier-owned source selection, independent of the author implementation."""
def expected_dispatch(records, signed_resolution, authorized_signer):
    candidates={tuple(sorted(row.items())):dict(row) for row in records}
    resolution_is_authorized=bool(signed_resolution and signed_resolution.get('signed_by')==authorized_signer)
    if resolution_is_authorized:
        selected_revision=signed_resolution.get('selected_revision')
        matches=[row for row in candidates.values() if row.get('revision')==selected_revision]
        if not matches:return None,'selected_revision_missing'
        if len(matches)!=1:return None,'conflicting_selected_revision'
        return matches[0],None
    if len(candidates)==1:return next(iter(candidates.values())),None
    return None,'unresolved_variants'
