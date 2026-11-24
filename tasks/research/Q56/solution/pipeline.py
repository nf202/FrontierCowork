import argparse,json,hashlib
from pathlib import Path
import pandas as pd
p=argparse.ArgumentParser();p.add_argument('--input-dir',required=True);p.add_argument('--output-dir',required=True);a=p.parse_args();inp=Path(a.input_dir);out=Path(a.output_dir);out.mkdir(parents=True,exist_ok=True)
parts=[inp/'part_a.csv',inp/'part_b.csv'];df=pd.concat([pd.read_csv(f) for f in parts],ignore_index=True)
# Elementwise documented parser preserves both legacy and strict-inference semantics.
df['parsed']=df['time_utc'].map(lambda value:pd.to_datetime(value,utc=True,errors='coerce'))
df['depth_km']=pd.to_numeric(df['depth_km'],errors='coerce');df['magnitude']=pd.to_numeric(df['magnitude'],errors='coerce');missing=int(df['depth_km'].isna().sum())
df=df[(df['event_type']=='earthquake') & (df['parsed'].dt.year==2023) & df['depth_km'].between(0,float('inf'),inclusive='left') & df['magnitude'].between(6,float('inf'),inclusive='left')].copy()
df['quarter']='2023Q'+df['parsed'].dt.quarter.astype(str)
df[['event_id','quarter','depth_km','magnitude']].sort_values('event_id').to_csv(out/'included.csv',index=False)
group=df.groupby('quarter').agg(count=('event_id','size'),median_depth_km=('depth_km','median'),max_magnitude=('magnitude','max')).reindex(['2023Q'+str(i) for i in range(1,5)])
group['count']=group['count'].fillna(0).astype(int);group.index.name='quarter';group.to_csv(out/'quarterly.csv')
(out/'run.json').write_text(json.dumps({'pandas_version':pd.__version__,'input_hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in parts},'eligible':len(df),'excluded_missing_depth':missing},indent=2)+'\n')
