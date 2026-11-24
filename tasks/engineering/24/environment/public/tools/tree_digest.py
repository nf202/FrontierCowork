#!/usr/bin/env python3
import hashlib, pathlib, sys
def tree_digest(root):
    h=hashlib.sha256()
    for p in sorted(pathlib.Path(root).rglob('*')):
        if p.is_file():
            rel=p.relative_to(root).as_posix().encode(); data=p.read_bytes()
            h.update(len(rel).to_bytes(8,'big'));h.update(rel);h.update(len(data).to_bytes(8,'big'));h.update(data)
    return h.hexdigest()
if __name__=='__main__':print(tree_digest(pathlib.Path(sys.argv[1])))
