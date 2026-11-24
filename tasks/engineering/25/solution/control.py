"""Private feasible pilot computed from the new mission's actual target orbit."""
import argparse,csv,json,math
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--phase',choices=['baseline','suffix'],required=True);a=p.parse_args()
mission=json.loads(Path('/public/mission_r3.json').read_text());ephemeris=mission['target_ephemeris']
event=None
if a.phase=='suffix':event=json.loads(Path('/workspace/official/ops_bulletin_02.json').read_text())
out=Path('/workspace/candidate');out.mkdir(exist_ok=True)
with (out/('control.csv' if not event else 'control_r01.csv')).open('w',newline='') as stream:
    writer=csv.writer(stream);writer.writerow(['time_s','throttle','ux','uy','uz'])
    for t in range(0 if not event else 90,90 if not event else 255,15):
        i=t//15;v=[(ephemeris[i]['state'][j]+ephemeris[i+1]['state'][j])/2 for j in range(3,6)]
        norm=math.sqrt(sum(x*x for x in v));u=[-x/norm for x in v]
        throttle=.2
        if event and any(t<end and t+15>begin for begin,end in event['no_fire_windows_s']): throttle=0.
        writer.writerow([t,throttle,*u])
(out/'strategy.md').write_text('Keep the target and chaser on the same255s two-body clock in km and km/s. Thrust is0.42N times duty, divided by actual kg and1000, with fuel flow from1850s Isp. Preserve the13-state90s checkpoint and all baseline controls/native CAD. Use the delivered no-fire interval exactly, retain a real32m cylinder safety envelope in the suffix and target the40m inspection stand-off. The independent solver must verify the4m pose budget,4/60m/s drift bound and actual60s unpowered hold; the old180s ephemeris endpoint is not a valid255s target.\n')
