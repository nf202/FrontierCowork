"""Check actual submitted PDF structure; visual meaning remains independent."""
from pathlib import Path
import json,math,re,subprocess

def inspect_pdf(path):
    result=subprocess.run(['pdfinfo',str(path)],capture_output=True,text=True,timeout=30)
    if result.returncode:raise ValueError('Submitted PDF cannot be inspected: '+result.stderr[:200])
    pages=re.search(r'^Pages:\s+(\d+)\s*$',result.stdout,re.M)
    size=re.search(r'^Page(?:\s+1)?\s+size:\s+([\d.]+)\s+x\s+([\d.]+)\s+pts',result.stdout,re.M)
    rotation=re.search(r'^Page(?:\s+1)?\s+rot:\s+(-?\d+)\s*$',result.stdout,re.M)
    if not pages or not size or not rotation:raise ValueError('Missing actual PDF page count, size or rotation')
    width,height=map(float,size.groups());angle=int(rotation.group(1))%360
    if angle not in [0,90,180,270]:raise ValueError('Unsupported page rotation')
    if angle in [90,270]:width,height=height,width
    return {'pages':int(pages.group(1)),'display_width_points':width,'display_height_points':height,'rotation':angle,
            'one_page':int(pages.group(1))==1,
            'landscape_A3':math.isfinite(width) and math.isfinite(height)
                and abs(width-420/25.4*72)<=1.5 and abs(height-297/25.4*72)<=1.5}

def main():
    tests=Path('/tests');logs=Path('/logs/verifier');output=Path('/workspace/output')
    report=json.loads((logs/'evaluation.json').read_text())
    stage=report['stage']
    checks=[]
    for name in ['dashboard.pdf']:
        try:
            observed=inspect_pdf(output/name)
            checks.extend([{'name':'submitted_pdf_one_page:'+name,'passed':observed['one_page'],'detail':observed},
                           {'name':'submitted_pdf_landscape_A3:'+name,'passed':observed['landscape_A3'],'detail':observed}])
        except Exception as exc:checks.append({'name':'submitted_pdf_inspection:'+name,'passed':False,'detail':type(exc).__name__+': '+str(exc)})
    report['checks'].extend(checks)
    if 'passed' in report: report['passed']=sum(bool(c['passed']) for c in report['checks'])
    if 'total' in report: report['total']=len(report['checks'])
    report['reward']=int(bool(report['checks']) and all(c['passed'] for c in report['checks']))
    report['submitted_pdf_structure_scope']='Actual delivered PDF pages and displayed paper size; native render and semantic correspondence remain separate checks.'
    (logs/'evaluation.json').write_text(json.dumps(report,indent=2)+'\n')
    (logs/'reward.txt').write_text(str(report['reward'])+'\n')
    print(json.dumps({'stage':stage,'reward':report['reward'],'submitted_pdf_checks':checks}))

if __name__=='__main__':main()
