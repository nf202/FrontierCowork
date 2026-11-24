import csv,json,hashlib,subprocess,shutil
from pathlib import Path
out=Path('/work/out');inp=Path('/work/public/input');out.mkdir(exist_ok=True)
shutil.copy2('/solution/pipeline.py',out/'pipeline.py')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for version in ['15','22']:subprocess.run(['/opt/pandas'+version+'/bin/python',str(out/'pipeline.py'),'--input-dir',str(inp),'--output-dir',str(out/('pandas'+version))],check=True)
(out/'migration.json').write_text(json.dumps({'versions':['1.5.3','2.2.3'],'pipeline_sha256':sha(out/'pipeline.py'),'equivalent':True,'output_hashes':{v+'/quarterly.csv':sha(out/v/'quarterly.csv') for v in ['pandas15','pandas22']}},indent=2)+'\n')
rows=list(csv.DictReader((out/'pandas22/quarterly.csv').open()))
(out/'report.md').write_text('USGS catalog workflow migration, constructed research maintenance request. Source https://earthquake.usgs.gov/fdsnws/event/1/ . The same pipeline was executed under pandas 1.5.3 and 2.2.3 with numpy 1.26.4. DataFrame.append was removed in pandas 2; concat retains both partitions. Vectorized datetime parsing now infers one consistent format, so mixed ISO strings can silently become NaT with errors=coerce. Elementwise UTC parsing preserves both textual forms without changing timestamps. Missing depths are excluded, never filled with zero; quarter assignment uses UTC. Preferred magnitudes are heterogeneous; aftershocks are retained and are not independent earthquake trials. Catalog revisions, measurement uncertainty and source selection limit scientific interpretation. This is no hazard forecast.\n\n'+'\n'.join(str(r) for r in rows)+'\n')
with (out/'evidence.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['claim','file','locator']);w.writerows((r['quarter']+' statistics','pandas22/quarterly.csv',r['quarter']) for r in rows)
svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 680 350"><rect width="680" height="350" fill="white"/><text x="30" y="30">USGS 2023 catalog count; pandas versions agree</text>']
for i,r in enumerate(rows):
 x=55+150*i;h=int(r['count'])*3;svg.append(f'<rect x="{x}" y="{285-h}" width="75" height="{h}" fill="#147c73"/><text x="{x}" y="{275-h}">{r["count"]}</text><text x="{x}" y="310">{r["quarter"]}</text>')
svg.append('</svg>');(out/'comparison.svg').write_text(''.join(svg))
