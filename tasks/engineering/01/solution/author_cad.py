"""Private witness authoring script; run inside the native image with /out only."""
import os
from pathlib import Path
import FreeCAD as App
out=Path(os.environ['SF5_AUTHOR_CAD_OUT'])
doc=App.newDocument('EdgeControllerPackage')
base=doc.addObject('Part::Box','DatumBase'); base.Length=10; base.Width=10; base.Height=.5; base.Placement.Base=App.Vector(0,0,-.5)
spreader=doc.addObject('Part::Box','ThermalSpreader'); spreader.Length=14; spreader.Width=14; spreader.Height=1; spreader.Placement.Base=App.Vector(-2,-2,0)
doc.recompute(); doc.saveAs(str(out/'package_fixture.FCStd'))
base.Shape.fuse(spreader.Shape).removeSplitter().exportStep(str(out/'package_envelope.step'))
print('AUTHOR_CAD_COMPLETE')
