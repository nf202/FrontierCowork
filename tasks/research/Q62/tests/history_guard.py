"""Protect existing history and allow exact copies of a supplied prior snapshot."""
from pathlib import Path
import hashlib

def snapshot(folder):
    folder=Path(folder)
    files={}
    for group in ('stages','receipts'):
        base=folder/group
        if base.is_symlink():raise ValueError('history directory is a symbolic link')
        for path in sorted(base.rglob('*')):
            if path.is_symlink():raise ValueError('history contains a symbolic link')
            if path.is_file():
                files[str(path.relative_to(folder))]=hashlib.sha256(path.read_bytes()).hexdigest()
    return files

def capture(destination,prior):
    destination=Path(destination);prior=Path(prior)
    return {'destination':snapshot(destination),'prior':snapshot(prior),
            'separate_prior':destination.resolve()!=prior.resolve()}

def verify(before,destination,prior):
    try:
        after=snapshot(destination)
        prior_after=snapshot(prior)
    except (OSError,ValueError) as error:
        return False,{'error':str(error)}
    overwritten=[name for name,value in before['destination'].items() if after.get(name)!=value]
    additions={name:value for name,value in after.items() if name not in before['destination']}
    untrusted=[name for name,value in additions.items() if before['prior'].get(name)!=value]
    # When prior and destination are the same directory, preserving the
    # existing destination plus rejecting untrusted additions already applies.
    prior_changed=before['separate_prior'] and prior_after!=before['prior']
    return not overwritten and not untrusted and not prior_changed,{
        'overwritten_or_deleted':overwritten,'untrusted_additions':untrusted,
        'prior_changed':prior_changed,
        'verified_prior_copies':sorted(name for name in additions if name not in untrusted),
    }
