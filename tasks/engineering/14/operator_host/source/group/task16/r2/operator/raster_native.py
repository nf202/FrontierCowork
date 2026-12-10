"""Private candidate: exact float64 NumPy projection with scalar C inner loop."""
import ctypes
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import numpy as np

_library=None


def library():
    global _library
    if _library is None:
        configured=os.environ.get('T16_RASTER_LIBRARY')
        if configured:
            binary=Path(configured)
        else:
            source=Path(__file__).with_name('raster_kernel.c')
            compiler=next((shutil.which(name) for name in ('cc','gcc','clang') if shutil.which(name)),None)
            if not compiler:raise RuntimeError('infrastructure hold: pinned image has no existing C compiler')
            directory=Path(tempfile.mkdtemp(prefix='t16-raster-',dir='/compile'))
            binary=directory/'raster.so'
            def compiler_file_limit():
                # Probe/media output caps apply to retained files. Linker ELF
                # alignment may exceed64KiB in its private bounded tmpfs.
                import resource
                soft,hard=resource.getrlimit(resource.RLIMIT_FSIZE)
                limit=8*1024*1024 if hard==resource.RLIM_INFINITY else min(8*1024*1024,hard)
                resource.setrlimit(resource.RLIMIT_FSIZE,(limit,hard))
            compile_env={**os.environ,'TMPDIR':str(directory)}
            result=subprocess.run([compiler,'-O3','-shared','-fPIC','-fno-fast-math','-ffp-contract=off',str(source),'-o',str(binary)],capture_output=True,text=True,timeout=10,preexec_fn=compiler_file_limit,env=compile_env,cwd=directory)
            if result.returncode:raise RuntimeError('raster compilation failed: '+result.stderr[-4000:])
        _library=ctypes.CDLL(str(binary))
        _library.t16_raster.argtypes=[ctypes.c_int,ctypes.c_int,ctypes.c_longlong,
            ctypes.POINTER(ctypes.c_double),ctypes.POINTER(ctypes.c_longlong),ctypes.POINTER(ctypes.c_ubyte),ctypes.c_int,
            ctypes.POINTER(ctypes.c_ubyte),ctypes.POINTER(ctypes.c_double),ctypes.POINTER(ctypes.c_short)]
        _library.t16_raster.restype=ctypes.c_int
    return _library


def render(meshes,cam,background=(32,43,51),include_object_ids=False):
    eye,basis,width,height,focal=cam
    if not 0<width<=4096 or not 0<height<=4096:raise ValueError('bounded render resolution required')
    pixels=np.empty((height,width,3),dtype=np.uint8);pixels[:]=background
    depth=np.full((height,width),np.inf)
    owners=np.full((height,width),-1,dtype=np.int16) if include_object_ids else None
    lib=library()
    for object_index,(vertices,triangles,color) in enumerate(meshes):
        vertices=np.asarray(vertices,float);triangles=np.ascontiguousarray(triangles,dtype=np.int64)
        if vertices.ndim!=2 or vertices.shape[1]!=3 or triangles.ndim!=2 or triangles.shape[1]!=3:
            raise ValueError('triangle mesh shape')
        if not np.isfinite(vertices).all() or (len(triangles) and (triangles.min()<0 or triangles.max()>=len(vertices))):
            raise ValueError('invalid triangle mesh')
        local=(vertices-eye)@basis.T
        projection=np.ascontiguousarray(np.column_stack([width/2+focal*local[:,0]/local[:,2],height/2-focal*local[:,1]/local[:,2],local[:,2]]))
        if not np.isfinite(projection).all():raise ValueError('non-finite projection')
        edge1=vertices[triangles[:,1]]-vertices[triangles[:,0]]
        edge2=vertices[triangles[:,2]]-vertices[triangles[:,0]]
        normal=np.cross(edge1,edge2)
        normal/=np.maximum(1e-12,np.linalg.norm(normal,axis=1))[:,None]
        shades=np.ascontiguousarray(np.clip(np.asarray(color)*(.5+.5*abs(normal@np.array([.3,-.4,.866])))[:,None],0,255).astype(np.uint8))
        rc=lib.t16_raster(width,height,len(triangles),
            projection.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),triangles.ctypes.data_as(ctypes.POINTER(ctypes.c_longlong)),
            shades.ctypes.data_as(ctypes.POINTER(ctypes.c_ubyte)),object_index,pixels.ctypes.data_as(ctypes.POINTER(ctypes.c_ubyte)),
            depth.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),owners.ctypes.data_as(ctypes.POINTER(ctypes.c_short)) if owners is not None else None)
        if rc:raise ValueError('native raster input bounds')
    return (pixels,depth,owners) if include_object_ids else (pixels,depth)
