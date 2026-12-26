"""Once a week: refresh the trail and lift lines in geo/ from OpenSkiMap (built from OpenStreetMap), so trail names
mappers add to OpenStreetMap reach the terrain maps. Keeps Colorado only, with the few properties build.py reads.
OpenSkiMap rebuilds its files about daily; this downloads them (about 75 MB together) on Mondays only."""
import json,os,re,urllib.request,datetime,zoneinfo
NOW=datetime.datetime.now(zoneinfo.ZoneInfo('America/Denver'))
STAMP='geo/updated.txt'
last=open(STAMP).read().strip() if os.path.exists(STAMP) else ''
due=os.environ.get('GEO_FORCE') or (NOW.weekday()==0 and last!=NOW.date().isoformat()) or not last
if not due: print('geo: not due (last',last or 'never',')'); raise SystemExit
UA={'User-Agent':'COSnow-page/1.0 (+https://github.com/gregjaehnig/COSnow)','Accept-Encoding':'identity'}
def pull(kind):
    keep=[]
    with urllib.request.urlopen(urllib.request.Request(f'https://tiles.openskimap.org/geojson/{kind}.geojson',headers=UA),timeout=300) as r:
        for line in r:
            line=line.decode('utf-8','ignore').strip().rstrip(',')
            if not line.startswith('{') or '"Feature"' not in line: continue
            try: f=json.loads(line)
            except ValueError: continue
            pr=f['properties']
            if not any(p.get('iso3166_2')=='US-CO' for p in pr.get('places') or []): continue
            if kind=='runs' and 'downhill' not in (pr.get('uses') or []): continue   # the maps draw downhill runs only
            pr={k:pr.get(k) for k in ('name','difficulty','uses','status','liftType')}|{'skiAreas':[{'properties':{'name':a['properties'].get('name')}} for a in f['properties'].get('skiAreas') or []]}
            keep.append({'type':'Feature','geometry':f['geometry'],'properties':pr})
    return keep
try:
    R=pull('runs'); L=pull('lifts')
    old=len(json.load(open('geo/runs.json')))
    if len(R)<0.8*old or not L: print(f'WARN geo: only {len(R)} runs and {len(L)} lifts read (had {old}); keeping the old files'); raise SystemExit
    json.dump(R,open('geo/runs.json','w'),separators=(',',':')); json.dump(L,open('geo/lifts.json','w'),separators=(',',':'))
    open(STAMP,'w').write(NOW.date().isoformat()+'\n'); print('geo:',len(R),'runs',len(L),'lifts from OpenSkiMap')
except SystemExit: raise
except Exception as e: print('WARN geo',type(e).__name__,str(e)[:160])
