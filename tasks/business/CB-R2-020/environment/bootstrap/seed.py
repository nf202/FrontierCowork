"""Create disclosed sandbox identities and explicit native drafts from a public spec."""
import csv,json,os,secrets,re
from pathlib import Path
import frappe
SITE='business.real50.localhost';os.chdir('/home/frappe/frappe-bench/sites')
frappe.init(site=SITE,sites_path='/home/frappe/frappe-bench/sites');frappe.connect();frappe.set_user('Administrator')
spec=json.loads(Path('/task/task_spec.json').read_text());company=spec.get('company','Business Evidence Sandbox');abbr='BES';date=spec['posting_date'];currency=spec.get('currency','GBP');task=spec['task_id']
state={'task_id':task,'company':company,'posting_date':date,'currency':currency,'records':{},'cost_centres':{},'accounts':{},'constructed':spec.get('constructed',[])}
def doc(dt,**fields):return frappe.get_doc(dict(doctype=dt,**fields)).insert()
def resolve(v):
    if isinstance(v,dict):return {k:resolve(x) for k,x in v.items()}
    if isinstance(v,list):return [resolve(x) for x in v]
    if v=='$company':return company
    if v=='$posting_date':return date
    if isinstance(v,str) and v.startswith('$ref:'):return state['records'][v[5:]]['name']
    if isinstance(v,str):return re.sub(r'\{\{ref:([^}]+)\}\}',lambda m:state['records'][m.group(1)]['name'],v)
    return v
try:
    assert set(frappe.get_installed_apps())=={'frappe','erpnext'}
    frappe.db.set_single_value('System Settings','time_zone','UTC');frappe.db.set_single_value('System Settings','language','en');frappe.db.set_single_value('System Settings','float_precision','6')
    if not frappe.db.exists('Company',company):doc('Company',company_name=company,abbr=abbr,default_currency=currency,country='United Kingdom',create_chart_of_accounts_based_on='Standard Template',chart_of_accounts='Standard')
    year=date[:4]
    if not frappe.db.exists('Fiscal Year',year):doc('Fiscal Year',year=year,year_start_date=year+'-01-01',year_end_date=year+'-12-31')
    frappe.db.set_single_value('Global Defaults','default_company',company);frappe.db.set_single_value('Global Defaults','default_currency',currency);frappe.db.set_default('company',company);frappe.db.set_default('currency',currency)
    # Internal sandbox account mapping; not a representation of the publisher's chart.
    if spec.get('scenario')=='rushmoor_journal':
        rows=list(csv.DictReader(open('/task/'+spec['source_csv'])))
        expense_parent=frappe.get_all('Account',filters={'company':company,'root_type':'Expense','is_group':1},fields=['name'],order_by='lft')[0]['name']
        liability_parent=frappe.get_all('Account',filters={'company':company,'root_type':'Liability','is_group':1},fields=['name'],order_by='lft')[0]['name']
        for key,parent,root,name in [('expense',expense_parent,'Expense','Evidence Allocation Expense'),('clearing',liability_parent,'Liability','Evidence Reconciliation Clearing')]:
            state['accounts'][key]=doc('Account',account_name=name,parent_account=parent,company=company,is_group=0,account_currency=currency,root_type=root).name
        cc_parent=frappe.get_all('Cost Center',filters={'company':company,'is_group':1},pluck='name')[0]
        for cc in sorted({x['cost_centre'] for x in rows}):state['cost_centres'][cc]=doc('Cost Center',cost_center_name='Published CC '+cc,parent_cost_center=cc_parent,company=company,is_group=0).name
        state['source_csv']=spec['source_csv'];state['source_row_count']=len(rows)
    first_cc=state['cost_centres']['1105']
    draft=doc('Journal Entry',company=company,posting_date=date,voucher_type='Journal Entry',user_remark='C_GROUP ["1105","Chief Executive"]\nReviewer: signed draft identity must be preserved.',accounts=[{'account':state['accounts']['expense'],'cost_center':first_cc,'debit_in_account_currency':1,'credit_in_account_currency':0,'user_remark':'SRC-01:32'},{'account':state['accounts']['clearing'],'debit_in_account_currency':0,'credit_in_account_currency':1}])
    state['records']['inherited_draft']={'doctype':'Journal Entry','name':draft.name}
    allowed=['Journal Entry','Sales Invoice','Customer','Item','Lead','Campaign','Supplier','Contract','Project','Task','Issue']
    for r in spec.get('initial_records',[]):
        if r['doctype'] not in allowed:raise ValueError('Unsupported business seed DocType: '+r['doctype'])
        fields=resolve(r['fields']);fields.pop('docstatus',None)
        d=doc(r['doctype'],**fields);state['records'][r['key']]={'doctype':d.doctype,'name':d.name}
    # A task-local native role has no submit/cancel/delete/export/System Manager privilege.
    role='R2 Accounts User' if spec.get('scenario')=='rushmoor_journal' else 'R2 Business User'
    if not frappe.db.exists('Role',role):doc('Role',role_name=role,desk_access=1)
    write=set(spec.get('permissions',['Journal Entry']))
    if not write.issubset(set(allowed)):raise ValueError('Unsupported writable DocType')
    reads=write|{r['doctype'] for r in spec.get('initial_records',[])}|{'Issue Priority','Issue Type','Project Type','Task Type','Payment Term','Tax Category','Mode of Payment','Terms and Conditions','Account','Cost Center','Company','Currency','Fiscal Year','Customer','Item','Supplier','Item Group','Customer Group','Supplier Group','Territory','UOM','Price List','Sales Taxes and Charges Template','Payment Terms Template'}
    from frappe.permissions import add_permission,update_permission_property
    for dt in sorted(reads):
        if not frappe.db.exists('DocType',dt):continue
        add_permission(dt,role,0)
        for flag,val in {'read':1,'write':int(dt in write),'create':int(dt in write),'submit':0,'cancel':0,'delete':0,'amend':0,'report':1,'export':0,'share':0,'print':1,'email':0}.items():update_permission_property(dt,role,0,flag,val)
    email=task.lower()+'-operator@cowork.invalid';key=secrets.token_hex(12);secret=secrets.token_hex(20)
    user=doc('User',email=email,first_name='Business Operator',enabled=1,user_type='System User',send_welcome_email=0,roles=[{'role':role}],api_key=key,api_secret=secret)
    state['operator']=email;state['operator_roles']=[role];state['writable_doctypes']=sorted(write)
    private=Path(frappe.get_site_path('private/r2'));private.mkdir(parents=True,exist_ok=True)
    (private/'auth.json').write_text(json.dumps({'base_url':'http://backend:8000','site':SITE,'api_key':key,'api_secret':secret}));(private/'auth.json').chmod(0o600)
    (private/'initial.json').write_text(json.dumps(state,indent=2,default=str)+'\n')
    schemas={dt:{'doctype':dt,'is_submittable':frappe.get_meta(dt).is_submittable,'fields':[{'fieldname':f.fieldname,'fieldtype':f.fieldtype,'required':bool(f.reqd),'options':f.options,'read_only':bool(f.read_only)} for f in frappe.get_meta(dt).fields]} for dt in allowed+['Journal Entry Account','Sales Invoice Item','Task Depends On']}
    (private/'schema.json').write_text(json.dumps(schemas,indent=2)+'\n')
    frappe.db.commit();print(json.dumps({'task_id':task,'seed_ok':True,'native_seed_count':len(state['records']),'roles':[role]}))
except BaseException:frappe.db.rollback();raise
finally:frappe.destroy()
