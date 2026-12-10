"""Semantic native chart bindings, allowing absolute/relative/helper ranges."""
from openpyxl import load_workbook
from openpyxl.utils.cell import range_boundaries
import subprocess,tempfile
from pathlib import Path
from channel010_png import validate_png

def check_dashboard(out,ck):
 w=load_workbook(out/'control.xlsx',data_only=False);v=load_workbook(out/'control.xlsx',data_only=True);s=w['Dashboard'];charts=s._charts;ck('native_chart_present',len(charts)==1)
 def values(ref):
  sheet,coords=ref.rsplit('!',1);sheet=sheet.strip("'").replace("''", "'");a,b,c,d=range_boundaries(coords);return [v[sheet].cell(r,col).value for r in range(b,d+1) for col in range(a,c+1)]
 if len(charts)==1:
  c=charts[0];ck('horizontal_bar_chart',getattr(c,'type',None)=='bar');ck('two_signed_series',len(c.series)==2);ck('native_legend_present',c.legend is not None);bound=[]
  expected={r[0]:(r[1],r[2]) for r in v['Dashboard'].iter_rows(min_row=2,values_only=True) if r[0] is not None}
  for j,x in enumerate(c.series):
   try:
    vv=values(x.val.numRef.f);catref=x.cat.numRef.f if x.cat and x.cat.numRef else x.cat.strRef.f;cats=values(catref);actual=dict(zip(cats,vv));ck('complete_chart_categories_'+str(j),len(cats)==len(set(cats))==len(expected) and set(cats)==set(expected));matches=[i for i in [0,1] if all(k in actual and abs(float(actual[k])-e[i])<1e-6 for k,e in expected.items())];bound.extend(matches);ck('signed_series_values_'+str(j),len(matches)==1)
   except Exception as e:ck('native_series_binding_'+str(j),False,str(e))
  ck('both_signed_series_covered',sorted(bound)==[0,1]);ck('negative_axis_available',c.y_axis.scaling.min is None or c.y_axis.scaling.min<0)
 for name in ['control.pdf','preview.png']:ck('render_exists_'+name,(out/name).is_file())
 ck('png_full_decode',validate_png(out/'preview.png')['raster_decoded'])
 with tempfile.TemporaryDirectory() as tmp:
  p=subprocess.run(['pdftoppm','-singlefile','-scale-to','900','-png',str(out/'control.pdf'),str(Path(tmp)/'pdf')],capture_output=True,timeout=60)
  ck('pdf_decodable',p.returncode==0 and (Path(tmp)/'pdf.png').exists())
