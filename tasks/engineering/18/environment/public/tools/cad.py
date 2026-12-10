#!/usr/bin/env python3
"""Native FreeCAD authoring and reopening of all editable refuge features."""
import csv,json,shutil,sys
from pathlib import Path
import FreeCAD as App,Part,Mesh,Import
inp,design_path,out=map(Path,sys.argv[1:4]);out.mkdir(parents=True,exist_ok=True)
shutil.copyfile(inp/'survey/site_mesh.obj',out/'survey.obj');shutil.copyfile(inp/'survey/site_model.json',out/'site_model.json');shutil.copyfile(inp/'drawing/refuge_plan.csv',out/'drawing_dimensions.csv')
design=json.loads(design_path.read_text());refs=list(csv.DictReader((inp/'survey/crossing_reference.csv').open()))
doc=App.newDocument('Crossing'); survey=doc.addObject('Mesh::Feature','SurveyDatum');survey.Mesh=Mesh.Mesh(str(inp/'survey/site_mesh.obj'))
survey.addProperty('App::PropertyString','Datum');survey.Datum=json.loads((inp/'survey/site_model.json').read_text())['datum']
objects=[]
for i,r in enumerate(design['features']):
    rr=[v for v in refs if v['datum']==r['datum']]
    ox=sum(float(v['east_m']) for v in rr)/len(rr)+i*.05+float(r['east_offset_m'])
    oy=sum(float(v['north_m']) for v in rr)/len(rr)+i*.02+float(r['north_offset_m'])
    L,W,Z=map(float,[r['length_m'],r['width_m'],r['elevation_m']])
    o=doc.addObject('Part::Box',r['feature']);o.Length=L;o.Width=W;o.Height=.08
    o.Placement.Base=App.Vector(ox-L/2,oy-W/2,Z-.08);o.addProperty('App::PropertyString','SurveyDatum');o.SurveyDatum=r['datum'];objects.append(o)
doc.recompute();doc.saveAs(str(out/'site.FCStd'));Import.export(objects,str(out/'site.step'))
mesh=Mesh.Mesh()
for o in objects:
    v,f=o.Shape.tessellate(.001)
    for face in f:mesh.addFacet(v[face[0]],v[face[1]],v[face[2]])
mesh.write(str(out/'refuge.obj'));App.closeDocument(doc.Name)
doc=App.openDocument(str(out/'site.FCStd'));read=[]
for o in doc.Objects:
    if o.TypeId=='Part::Box':
        b=o.Shape.BoundBox;read.append({'feature':o.Name,'datum':o.SurveyDatum,'length_m':float(o.Length),'width_m':float(o.Width),'height_m':float(o.Height),'center_east_m':(b.XMin+b.XMax)/2,'center_north_m':(b.YMin+b.YMax)/2,'top_m':b.ZMax,'volume_m3':o.Shape.Volume,'valid':o.Shape.isValid()})
shape=Part.Shape();shape.read(str(out/'site.step'))
json.dump({'native':'FreeCAD','version':App.Version(),'features':read,'step_solids':len(shape.Solids),'step_volume_m3':shape.Volume,'survey_vertices':doc.getObject('SurveyDatum').Mesh.CountPoints,'survey_facets':doc.getObject('SurveyDatum').Mesh.CountFacets,'survey_datum':doc.getObject('SurveyDatum').Datum},(out/'cad_readback.json').open('w'),indent=2)
App.closeDocument(doc.Name)
