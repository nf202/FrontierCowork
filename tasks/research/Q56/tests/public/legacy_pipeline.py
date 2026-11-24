import argparse,json
from pathlib import Path
import pandas as pd
p=argparse.ArgumentParser();p.add_argument('--input-dir',required=True);p.add_argument('--output-dir',required=True);a=p.parse_args()
df=pd.read_csv(Path(a.input_dir)/'part_a.csv').append(pd.read_csv(Path(a.input_dir)/'part_b.csv'),ignore_index=True)
df['parsed']=pd.to_datetime(df['time_utc'],utc=True,errors='coerce')
df=df[df['parsed'].notna() & (df['depth_km']>=0) & (df['magnitude']>=6)]
df['quarter']=df['parsed'].dt.year.astype(str)+'Q'+df['parsed'].dt.quarter.astype(str)
out=Path(a.output_dir);out.mkdir(parents=True,exist_ok=True)
df.groupby('quarter').agg(count=('event_id','size'),median_depth_km=('depth_km','median'),max_magnitude=('magnitude','max')).to_csv(out/'quarterly.csv')
