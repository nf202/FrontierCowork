#!/usr/bin/env python3
"""Generic native thermal-tool adapter; does not choose process parameters."""
import json,pathlib,subprocess,sys,math
def header(klass,obj):return 'FoamFile { version 2.0; format ascii; class '+klass+'; object '+obj+'; }\n'
def build(process,out):
    out=pathlib.Path(out); out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()):raise ValueError('case destination must be empty')
    p=process; u=float(p['velocity_m_s']); end=float(p['cooling_s']); cold=float(p['coolant_K']);hot=float(p['initial_K'])
    if not all(math.isfinite(v) for v in [u,end,cold,hot]) or not 0<u<1 or not 0<end<10:raise ValueError('invalid process')
    for d in ['0','constant','system']:(out/d).mkdir()
    def write(name,txt):(out/name).write_text(txt)
    write('system/blockMeshDict',header('dictionary','blockMeshDict')+'''convertToMeters 1;
vertices ((0 0 0)(0.12 0 0)(0.12 0.06 0)(0 0.06 0)(0 0 0.02)(0.12 0 0.02)(0.12 0.06 0.02)(0 0.06 0.02));
blocks (hex (0 1 2 3 4 5 6 7) (12 6 2) simpleGrading (1 1 1)); edges ();
boundary (inlet {type patch;faces ((0 4 7 3));} outlet {type patch;faces ((1 2 6 5));} walls {type wall;faces ((0 1 5 4)(3 7 6 2)(0 3 2 1)(4 5 6 7));}); mergePatchPairs ();
''')
    write('system/controlDict',header('dictionary','controlDict')+f'''application scalarTransportFoam; startFrom startTime; startTime 0; stopAt endTime; endTime {end}; deltaT 0.1; writeControl timeStep; writeInterval 1; purgeWrite 0; writeFormat ascii; writePrecision 16; writeCompression off; timeFormat general; timePrecision 8; runTimeModifiable false;
''')
    write('system/fvSchemes',header('dictionary','fvSchemes')+'''ddtSchemes {default Euler;} gradSchemes {default Gauss linear;} divSchemes {default none;div(phi,T) Gauss upwind;} laplacianSchemes {default Gauss linear corrected;} interpolationSchemes {default linear;} snGradSchemes {default corrected;} fluxRequired {default no; T;}
''')
    write('system/fvSolution',header('dictionary','fvSolution')+'''solvers {T {solver PBiCGStab;preconditioner DILU;tolerance 1e-11;relTol 0;}} SIMPLE {nNonOrthogonalCorrectors 0;}
''')
    write('constant/transportProperties',header('dictionary','transportProperties')+'DT [0 2 -1 0 0 0 0] 0.000012;\n')
    write('0/T',header('volScalarField','T')+f'''dimensions [0 0 0 1 0 0 0]; internalField uniform {hot}; boundaryField {{inlet {{type fixedValue;value uniform {cold};}} outlet {{type zeroGradient;}} walls {{type zeroGradient;}}}}
''')
    write('0/U',header('volVectorField','U')+f'''dimensions [0 1 -1 0 0 0 0]; internalField uniform ({u} 0 0); boundaryField {{inlet {{type fixedValue;value uniform ({u} 0 0);}} outlet {{type fixedValue;value uniform ({u} 0 0);}} walls {{type fixedValue;value uniform ({u} 0 0);}}}}
''')
    run=subprocess.run(['/bin/bash','-c','source /usr/share/openfoam/etc/bashrc >/dev/null 2>&1; blockMesh && scalarTransportFoam'],cwd=out,capture_output=True,text=True,timeout=90)
    write('native.log',run.stdout+run.stderr)
    if run.returncode:raise RuntimeError('native OpenFOAM failed: '+run.stderr[-2000:])
    return out
if __name__=='__main__':build(json.loads(pathlib.Path(sys.argv[1]).read_text()),sys.argv[2])
