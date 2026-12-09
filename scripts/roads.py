"""Fetch CDOT (COtrip) incidents, road conditions and planned events for the traffic tab. Needs COTRIP_API_KEY."""
import os,sys,json,urllib.request
KEY=os.environ.get('COTRIP_API_KEY','').strip()
if not KEY: print('roads: no COTRIP_API_KEY, skipped'); sys.exit(0)
out={}
for ep in ('incidents','roadConditions','plannedEvents','signs'):
    try:
        d=json.loads(urllib.request.urlopen(f'https://data.cotrip.org/api/v1/{ep}?apiKey={KEY}',timeout=60).read())
        items=d.get('features') if isinstance(d,dict) else d
        out[ep]=[(x.get('properties') or x) for x in (items or []) if isinstance(x,dict)]
        print('roads:',ep,len(out[ep]))
    except Exception as e: print('WARN roads',ep,type(e).__name__,str(e).replace(KEY,'***')[:200]); out[ep]=None
json.dump(out,open('data/roads_raw.json','w'))
# temporary: a trimmed sample so the parser can be written against real data
def trim(v,n=0):
    if isinstance(v,dict): return {k:trim(x,n+1) for k,x in list(v.items())[:40]}
    if isinstance(v,list): return [trim(x,n+1) for x in v[:(60 if n==1 else 4)]]
    if isinstance(v,str): return v[:400]
    return v
i70=lambda p:'I-70' in json.dumps(p) or '070' in json.dumps(p)[:300]
json.dump(trim({k:([p for p in v if i70(p)][:25]+[p for p in v if not i70(p)][:3] if v else v) for k,v in out.items()}),open('history/cotrip_roads_sample.json','w'),indent=1,default=str)
