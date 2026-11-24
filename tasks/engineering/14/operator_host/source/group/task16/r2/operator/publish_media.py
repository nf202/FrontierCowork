#!/usr/bin/env python3
"""Publish only a completed synthetic clip and its private reference, never a witness."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
from evaluate import inventory, validate_reference


def sha(path):
    digest=hashlib.sha256()
    with path.open('rb') as file:
        for block in iter(lambda:file.read(1024*1024),b''):digest.update(block)
    return digest.hexdigest()


def publish(author, root):
    author=author.resolve()
    inputs=['media_c_run.json', 'source/inspection_source.mkv',
            'reference/inspection_reference.json', 'reference/inspection_truth.npz',
            'reference/raster_author_kernel.so']
    for name in inputs:
        path=author/name
        if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(author):
            raise ValueError('missing or unsafe author publication input: '+name)
    metadata=json.loads((author/'reference/inspection_reference.json').read_text())
    run=json.loads((author/'media_c_run.json').read_text())
    if run.get('exit_code')!=0 or run.get('failure') is not None or run.get('container_closed') is not True:
        raise ValueError('media author stage did not close successfully')
    if metadata.get('source_quality',{}).get('passed') is not True or metadata.get('frames')!=900:
        raise ValueError('full authored media quality is not satisfied')
    source=author/'source/inspection_source.mkv';reference=author/'reference/inspection_truth.npz'
    if sha(source)!=metadata['source_sha256'] or sha(reference)!=metadata['reference_sha256']:
        raise ValueError('author source/reference bytes changed')
    destinations=[(source,root/'public/inputs/inspection_source.mkv'),
            (reference,root/'operator/reference/inspection_truth.npz'),
            (author/'reference/raster_author_kernel.so',root/'operator/reference/raster_author_kernel.so'),
            (author/'reference/inspection_reference.json',root/'operator/reference/inspection_reference.json')]
    # Validate the exact unpublished products before creating any public or
    # private destination. The proposed source digest is computed from bytes,
    # not accepted from metadata. Other public hashes come from current files.
    proposed_sources=inventory(root/'public')
    proposed_sources['inputs/inspection_source.mkv']=sha(source)
    integrity=validate_reference(root/'public',proposed_sources,reference_root=author/'reference')
    expected={original:sha(original) for original,_ in destinations}
    for original,destination in destinations:
        if destination.is_symlink() or (destination.exists() and
                (not destination.is_file() or sha(destination)!=expected[original])):
            raise ValueError('preserve existing publication; explicit versioned repair required: '+str(destination))
    publication=[]
    for original,destination in destinations:
        destination.parent.mkdir(parents=True,exist_ok=True)
        if not destination.exists():shutil.copy2(original,destination)
        if sha(destination)!=expected[original]:raise ValueError('publication copy integrity failure: '+str(destination))
        publication.append({'path':str(destination),'bytes':destination.stat().st_size,'sha256':sha(destination)})
    result={'schema':'sf5-16r2-media-publication/v1','new_synthetic_media':True,
            'public_contains_pixel_truth':False,'public_contains_witness':False,
            'published_files':publication,'reference_integrity':integrity,
            'media_candidate_bytes':sum(path.stat().st_size for path in (author/'submission').rglob('*') if path.is_file()),
            'media_candidate_bytes_exclude_separate_cam_products':True,
            'full_task_goal':False,'external_checkpoint_and_final_still_required':True}
    (author/'media_publication.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--author-dir',type=Path,required=True)
    args=parser.parse_args();root=Path(__file__).resolve().parents[1]
    result=publish(args.author_dir, root)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
