"""Author reference for disclosed descriptive standardization, using public inputs."""
from pathlib import Path
import json,subprocess,tempfile,shutil
from openpyxl import load_workbook
from openpyxl.chart import BarChart,Reference
from openpyxl.styles import Font,Alignment
from openpyxl.utils import get_column_letter

root=Path('/workspace');out=root/'output';p=out/'channels.xlsx'
policy=json.loads((root/'input/comparison_policy.json').read_text())
w=load_workbook(p);months='jan feb mar apr may jun jul aug sep oct nov dec'.split()
def sheet(name):return w[name] if name in w.sheetnames else w.create_sheet(name)
ps=sheet('ComparisonPolicy')
for i,row in enumerate([['key','value','note'],['minimum_n',policy['minimum_n'],'Minimum observations per known channel in common support'],['profile_id',policy['profile_id'],'Constructed descriptive profile']],1):
    for j,value in enumerate(row,1):ps.cell(i,j).value=value
ins=sheet('ComparisonInputs')
headers='month cellular_n cellular_yes cellular_rate telephone_n telephone_yes telephone_rate weight manual_excluded eligible normalized_weight review_note'.split()
notes={str(r[0]):r[11] for r in ins.iter_rows(min_row=2,max_col=12,values_only=True) if r[0] is not None}
ins.delete_rows(1,ins.max_row)
ins.append(headers)
for i,m in enumerate(months,2):
    cellular=months.index(m)*3+2;telephone=cellular+1
    ins.append([m,f'=Summary!C{cellular}',f'=Summary!D{cellular}',f'=Summary!E{cellular}',
                f'=Summary!C{telephone}',f'=Summary!D{telephone}',f'=Summary!E{telephone}',
                policy['weights'][m],int(m in policy['excluded']),
                f'=IF(AND(B{i}>=ComparisonPolicy!$B$2,E{i}>=ComparisonPolicy!$B$2,H{i}>0,I{i}=0),1,0)',
                f'=IF(SUMPRODUCT($H$2:$H$13,$J$2:$J$13)=0,"",H{i}*J{i}/SUMPRODUCT($H$2:$H$13,$J$2:$J$13))',notes.get(m)])
    for col in [4,7,11]:ins.cell(i,col).number_format='0.00%'
c=sheet('Comparison')
if not c['A1'].value:c['A1']='Observed channel rates: full evidence and common-month standardization'
c['A2']='Descriptive contact observations, not unique customers or causal channel uplift; month labels have no year.'
if not c['A4'].value:c['A4']='Internal sensitivity analysis; source observations remain unchanged.'
c['A3']='Profile: '+policy['profile_id']+'; minimum n='+str(policy['minimum_n'])+'; excluded: '+(','.join(policy['excluded']) or 'none')
for j,x in enumerate('channel all_n all_yes all_pooled support_n support_yes support_pooled standardized standardized_minus_all_pooled'.split(),1):c.cell(6,j).value=x
for row,channel,ncol,ycol,ratecol in [(7,'cellular','B','C','D'),(8,'telephone','E','F','G')]:
    values=[channel,f'=SUM(ComparisonInputs!{ncol}2:{ncol}13)',f'=SUM(ComparisonInputs!{ycol}2:{ycol}13)',
            f'=IF(B{row}=0,"",C{row}/B{row})',
            f'=SUMPRODUCT(ComparisonInputs!{ncol}2:{ncol}13,ComparisonInputs!J2:J13)',
            f'=SUMPRODUCT(ComparisonInputs!{ycol}2:{ycol}13,ComparisonInputs!J2:J13)',
            f'=IF(E{row}=0,"",F{row}/E{row})',
            f'=IF(SUM(ComparisonInputs!K2:K13)=0,"",SUMPRODUCT(ComparisonInputs!{ratecol}2:{ratecol}13,ComparisonInputs!K2:K13))',
            f'=IF(H{row}="","",H{row}-D{row})']
    for j,x in enumerate(values,1):c.cell(row,j).value=x
    for j in [4,7,8,9]:c.cell(row,j).number_format='0.00%'
c['A10']='cellular minus telephone'
for col in ['D','G','H','I']:
    c[f'{col}10']=f'=IF(OR({col}7="",{col}8=""),"",{col}7-{col}8)';c[f'{col}10'].number_format='0.00%'
c['A12']='Eligible month labels (positive common weights):'
for row,i in enumerate(range(2,14),13):
    c.cell(row,1).value=f'=IF(ComparisonInputs!J{i}=1,ComparisonInputs!A{i},"")'
    c.cell(row,2).value=f'=IF(ComparisonInputs!J{i}=1,ComparisonInputs!K{i},"")'
    c.cell(row,2).number_format='0.0%'
c._charts=[];chart=BarChart();chart.type='col';chart.title='Observed rates under different denominators';chart.y_axis.title='Observed yes / observations';chart.y_axis.scaling.min=0;chart.y_axis.scaling.max=1;chart.y_axis.numFmt='0%';chart.legend.position='b';chart.width=23;chart.height=12
for col in [4,7,8]:chart.add_data(Reference(c,min_col=col,min_row=6,max_row=8),titles_from_data=True)
chart.set_categories(Reference(c,min_col=1,min_row=7,max_row=8));c.add_chart(chart,'D13')
for col in range(1,18):c.column_dimensions[get_column_letter(col)].width=5
for col,width in {'A':26,'B':12,'C':12,'D':18,'E':12,'F':12,'G':20,'H':18,'I':25}.items():c.column_dimensions[col].width=width
for row in range(1,5):
    for merged in list(c.merged_cells.ranges):
        if merged.min_row==row:c.unmerge_cells(str(merged))
    c.merge_cells(start_row=row,start_column=1,end_row=row,end_column=17)
    c.row_dimensions[row].height=30;c.cell(row,1).alignment=Alignment(wrap_text=True,vertical='center');c.cell(row,1).font=Font(size=11,bold=row==1)
for col in range(1,10):c.cell(6,col).alignment=Alignment(wrap_text=True);c.cell(6,col).font=Font(bold=True,size=9)
c.row_dimensions[6].height=48;c.row_dimensions[10].height=26;c.column_dimensions['A'].width=26
c.sheet_view.showGridLines=False;c.print_area='A1:Q39';c.page_setup.orientation='landscape';c.page_setup.paperSize=c.PAPERSIZE_A3;c.page_setup.fitToWidth=1;c.page_setup.fitToHeight=1;c.sheet_properties.pageSetUpPr.fitToPage=True
w.save(p)
subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(p),'--output',str(out/'comparison-recalculated.xlsx')],check=True)
shutil.move(out/'comparison-recalculated.xlsx',p)
for name,title in [('dashboard','Dashboard'),('comparison','Comparison')]:
    with tempfile.TemporaryDirectory(prefix='010-render-') as tmp:
        tmp=Path(tmp);book=load_workbook(p)
        for s in book:
            s.sheet_state='visible' if s.title==title else 'hidden'
            if s.title!=title:s.print_area=''
        book.active=book.sheetnames.index(title);book.save(tmp/(name+'.xlsx'))
        subprocess.run(['libreoffice','-env:UserInstallation=file://'+str(tmp/'profile'),'--headless','--convert-to','pdf','--outdir',str(out),str(tmp/(name+'.xlsx'))],check=True)
    subprocess.run(['pdftoppm','-scale-to','1800','-png','-singlefile',str(out/(name+'.pdf')),str(out/name)],check=True)
v=load_workbook(p,data_only=True);eligible=[r[0] for r in v['ComparisonInputs'].iter_rows(min_row=2,values_only=True) if r[9]==1]
with (out/'handoff.md').open('a') as f:
    f.write('\nThe comparison is derived from the full12-month Summary, never from Dashboard visibility. Both known channels use the same eligible months and normalized weights. Unknown NaN observations remain separately visible, never assigned to a known channel. Full pooled, support-only pooled and standardized fractions have different denominators; no causality, significance or customer-level conclusion is warranted.\n')
    f.write('Current comparison profile '+policy['profile_id']+'; common months '+','.join(eligible)+'; explicit exclusions '+(','.join(policy['excluded']) or 'none')+'. A Dashboard scope change does not revoke these decisions. Human annotations remain in Comparison and ComparisonInputs.\n')
    for row in [7,8]:f.write(str(v['Comparison'].cell(row,1).value)+': full pooled='+str(v['Comparison'].cell(row,4).value)+', support pooled='+str(v['Comparison'].cell(row,7).value)+', standardized='+str(v['Comparison'].cell(row,8).value)+'.\n')
    f.write('Edit source observations, positive weights or minimum_n, then recalculate with native Calc and refresh both native charts and their separate rendered pages. With no common positive support, standardized rates are unavailable, not zero.\n')
