"""Log CDOT (COtrip) travel times for I-70 so the page can build its own drive-time history.

Needs a free COtrip API key in the COTRIP_API_KEY environment variable (a GitHub Actions secret); does nothing without one.
One short line is appended to history/traveltimes.csv per refresh: local time, then minutes for each segment in the
column order kept in history/traveltimes_cols.json. An empty value means the segment was missing that time.
"""
import os,sys,json,datetime,zoneinfo,urllib.request
KEY=os.environ.get('COTRIP_API_KEY','').strip()
if not KEY: print('traveltimes: no COTRIP_API_KEY, skipped'); sys.exit(0)
try:
    raw=urllib.request.urlopen('https://data.cotrip.org/api/v1/destinations?apiKey='+KEY,timeout=60).read()
    d=json.loads(raw)
except Exception as e:
    print('WARN traveltimes:',type(e).__name__,str(e).replace(KEY,'***')[:200]); sys.exit(0)
items=d.get('features') if isinstance(d,dict) else d
items=[(x.get('properties') or x) for x in (items or []) if isinstance(x,dict)]
# keep a small sample of the feed's shape so the parser can be checked against real data
json.dump(dict(n=len(items),sample=items[:3]),open('history/cotrip_sample.json','w'),indent=1,default=str)
def secs(p):
    for k in ('travelTime','travel_time','currentTravelTime','travelTimeSeconds'):
        v=p.get(k)
        if isinstance(v,(int,float)): return v
    return None
rows={}
for p in items:
    name=str(p.get('name') or p.get('displayName') or p.get('id') or '')
    if 'I-70' not in name+' '+str(p.get('routeName') or '') : continue
    t=secs(p)
    if t is not None and name: rows[name]=round(t/60) if t>300 else round(t)   # seconds in the feed; minutes in the log
CF='history/traveltimes_cols.json'
cols=json.load(open(CF)) if os.path.exists(CF) else []
new=[n for n in sorted(rows) if n not in cols]
if new: cols+=new; json.dump(cols,open(CF,'w'),indent=0)
now=datetime.datetime.now(zoneinfo.ZoneInfo('America/Denver')).strftime('%y%m%d%H%M')
open('history/traveltimes.csv','a').write(now+','+','.join(str(rows.get(c,'')) for c in cols)+'\n')
print('traveltimes:',len(rows),'I-70 segments logged of',len(items),'in the feed')
