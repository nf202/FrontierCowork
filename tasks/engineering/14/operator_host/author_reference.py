"""Private reference: generate native products anew from frozen source inputs."""
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
sys.path.insert(0, "/author")
sys.path.insert(0, "/author/native")
from target_geometry import load
from author_construction import editable_document
from make_inspection import encoder
import make_witness

public, out, prior = Path("/public"), Path("/out/output"), Path("/out/prior")
phase = sys.argv[1]
if phase == "baseline":
    contract, dimensions = load(public)
    for slot in contract["slots"]:
        editable_document(contract, dimensions, slot, prior / slot["id"] / "part.FCStd")
    make_witness.make(public, out, Path("/author/reference"), include_media=False,
                      selected_slots=[0, 1, 2], reuse_cad_root=prior)
    with np.load("/author/reference/inspection_truth.npz", allow_pickle=False) as source:
        packed = source["target0_packed"][:360]
    process = subprocess.Popen(["ffmpeg", "-v", "error", "-nostdin", "-i", str(public / "inputs/inspection_source.mkv"),
                                "-f", "rawvideo", "-pix_fmt", "rgb24", "-threads", "1", "pipe:1"], stdout=subprocess.PIPE)
    encode = encoder(out / "r0/inspection.mkv", 360)
    try:
        for frame in range(360):
            raw = process.stdout.read(640 * 360 * 3)
            if len(raw) != 640 * 360 * 3:
                raise RuntimeError("Source inspection prefix is incomplete")
            pixels = np.frombuffer(raw, dtype=np.uint8).reshape(360, 640, 3).copy()
            pixels[np.unpackbits(packed[frame], axis=1).astype(bool)] = 0
            encode.stdin.write(pixels.tobytes())
    finally:
        process.stdout.close()
        process.terminate()
        process.wait(timeout=15)
        encode.stdin.close()
        if encode.wait(timeout=60):
            raise RuntimeError("Fresh reference prefix encoder failed")
    np.savez_compressed(out / "r0/masks.npz", masks=np.unpackbits(packed, axis=2))
elif phase == "suffix":
    import author_finish
    sys.argv = ["/author/author_finish.py", "--public", "/public", "--submission", str(out),
                "--reference", "/author/reference", "--event", "/issued/supplier_event.json",
                "--receipt", "/issued/checkpoint_receipt.json", "--prior-cad", str(prior)]
    author_finish.main()
else:
    raise ValueError("Unknown private reference phase")
