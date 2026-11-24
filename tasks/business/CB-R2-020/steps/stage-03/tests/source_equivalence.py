"""Exact aliases of sealed, task-specific public inputs; never generic basename."""
import hashlib
import json
from pathlib import Path


class SourceRegistry:
    def __init__(self, entries, input_root=Path('/workspace/input')):
        self.entries=entries
        self.input_root=Path(input_root)
        self.aliases={}
        self.verified={}
        for name,e in entries.items():
            relative=e['relative_path']
            assert '/' not in name and relative in ('months/'+name,'authorities/'+name)
            for alias in (name,'input/'+relative,'/workspace/input/'+relative):
                assert alias not in self.aliases
                self.aliases[alias]=name
            p=self.input_root/relative
            # No symlink traversal or basename search, including for basename aliases.
            parts=[self.input_root,*[self.input_root.joinpath(*Path(relative).parts[:n]) for n in range(1,len(Path(relative).parts)+1)]]
            self.verified[name]=(not any(q.is_symlink() for q in parts) and p.is_file()
                and hashlib.sha256(p.read_bytes()).hexdigest()==e['sha256'])

    def canonical(self, value):
        if not isinstance(value,str):return None
        name=self.aliases.get(value)
        return name if name is not None and self.verified[name] else None

    def matches(self, observed, expected):
        name=self.canonical(expected)
        return name is not None and self.canonical(observed)==name

    def field(self, key, observed, expected):
        return self.matches(observed,expected) if key=='file' else observed==expected

    def index(self, rows):
        result={}
        for row in rows:
            key=self.canonical(row.get('file'))
            if key is None or key in result:return {}
            result[key]=row
        return result

    def hash_map(self, observed, expected):
        if not isinstance(observed,dict):return False
        mapped={}
        for key,value in observed.items():
            canonical=self.canonical(key)
            if canonical is None or canonical in mapped:return False
            mapped[canonical]=value
        return mapped==expected


def load_registry():
    return SourceRegistry(json.loads(Path('/tests/source-registry.json').read_text()))


def citations_match(cell, basis):
    """Optional021 variant: only ASCII spaces next to semicolon delimiters."""
    if not isinstance(cell,str) or not isinstance(basis,list):return False
    tokens=[v.strip(' ') for v in cell.split(';')]
    return (all(tokens) and len(tokens)==len(set(tokens)) and all(isinstance(v,str) for v in basis)
        and len(basis)==len(set(basis)) and set(tokens)==set(basis))
