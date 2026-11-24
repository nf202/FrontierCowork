"""Full3-stage reference entry: preserve current comments, run original workflow,
restore only author metadata after Calc, then render the scenario. No future reads.
"""
import argparse,json,subprocess,sys,shutil
from pathlib import Path
from comment_preservation import comments,repair_authors
from scenario_reference import render
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--alternate',action='store_true');a=parser.parse_args();w=Path('/workspace');o=w/'output';o.mkdir(exist_ok=True)
    stage=json.loads((w/'input/active_rules.json').read_text())['stage'];e=o/f'comment_evidence/stage-{stage:02}';e.mkdir(parents=True,exist_ok=False)
    source=o/'control.xlsx' if (o/'control.xlsx').exists() else w/'input/control.xlsx';keep=comments(source.read_bytes());shutil.copyfile(source,e/'before.xlsx')
    subprocess.run([sys.executable,'/solution/resolve_materials.py'],check=True)
    subprocess.run([sys.executable,'/solution/solve.py'],check=True)
    shutil.copyfile(o/'control.xlsx',e/'native-saved.xlsx')
    result=repair_authors(o/'control.xlsx',keep);(o/'comment-preservation.json').write_text(json.dumps(result,indent=2)+'\n')
    shutil.copyfile(o/'control.xlsx',e/'final.xlsx');(e/'preservation.json').write_text(json.dumps(result,indent=2)+'\n')
    render(w,a.alternate)
if __name__=='__main__':main()
