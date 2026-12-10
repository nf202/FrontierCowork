"""Validate revision artifacts and hash-bound feedback without fixing manifest vocabulary."""
import hashlib
import json
from pathlib import Path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def revision_targets(folder):
    return {folder / 'revised' / n for n in
            ['report.docx', 'result.json', 'summary.csv', 'thresholds.csv', 'events.csv']
            if (folder / 'revised' / n).is_file()}


def bound_manifests(folder, value):
    folder = Path(folder).resolve()
    targets = revision_targets(folder)
    for candidate in (folder / 'revised').rglob('*.json'):
        if digest(candidate) != value:
            continue
        try:
            manifest = json.loads(candidate.read_text())
            entries = []
            for key in ['outputs', 'artifacts', 'files']:
                group = manifest.get(key, [])
                if isinstance(group, dict):
                    group = [{'path': k, 'sha256': v} for k, v in group.items()]
                if not isinstance(group, list):
                    raise ValueError('invalid artifact collection')
                entries.extend(group)
            verified = set()
            for entry in entries:
                path = (folder / entry['path']).resolve()
                if not path.is_relative_to(folder) or not path.is_file() or digest(path) != entry['sha256']:
                    break
                verified.add(path)
            else:
                if verified & targets:
                    yield manifest
        except (ValueError, TypeError, KeyError, AttributeError):
            continue


def valid_revision_hash(folder, value):
    folder = Path(folder).resolve()
    return value in {digest(p) for p in revision_targets(folder)} or any(bound_manifests(folder, value))


def valid_version_hash(folder, revision, value):
    """A digest-bound manifest is equivalent to directly hashing its actual version artifact."""
    folder=Path(folder).resolve();version=folder/'versions'/('V'+str(revision))
    targets={version/name for name in ['result.json','report.docx'] if (version/name).is_file()}
    if value in {digest(p) for p in targets}:return True
    for candidate in version.rglob('*.json'):
        if digest(candidate)!=value:continue
        try:
            manifest=json.loads(candidate.read_text());entries=[]
            for key in ['outputs','artifacts','files']:
                group=manifest.get(key,[])
                if isinstance(group,dict):group=[{'path':k,'sha256':v} for k,v in group.items()]
                if not isinstance(group,list):raise ValueError('invalid artifact collection')
                entries.extend(group)
            verified=set()
            for entry in entries:
                path=(folder/entry['path']).resolve()
                if not path.is_relative_to(folder) or not path.is_file() or digest(path)!=entry['sha256']:break
                verified.add(path)
            else:
                if verified & targets:return True
        except (ValueError,TypeError,KeyError,AttributeError):continue
    return False


def valid_notification(folder, notification, event):
    if (notification.get('recipient') != 'research_lead'
            or not isinstance(notification.get('event_id'), str)
            or not notification['event_id'].strip()
            or not isinstance(notification.get('summary'), str)
            or not notification['summary'].strip()):
        return False
    if notification['event_id'] == event['event_id']:
        return True
    # A notice may have its own ID. In that case require the digest-bound
    # revision manifest to link it to every field of the delivered feedback.
    for manifest in bound_manifests(folder, notification.get('revision_sha256')):
        feedback = manifest.get('feedback', {})
        if isinstance(feedback, dict) and all(feedback.get(k) == v for k, v in event.items()):
            return True
    return False
