"""Log the National Weather Service snowfall forecast for each resort, once each morning, to history/forecast_nws.csv.

The NWS grid forecast gives snowfall in millimetres for periods of a few hours; this adds them up per local day, in inches.
The grid address for each resort never changes, so it is looked up once and kept in history/nws_grid.json."""
import os,json,re,time,datetime,zoneinfo,urllib.request
TZ=zoneinfo.ZoneInfo('America/Denver'); NOW=datetime.datetime.now(TZ); TODAY=NOW.date(); ymd=lambda d:d.strftime('%y%m%d')
P='history/forecast_nws.csv'; GF='history/nws_grid.json'
last=open(P).read().strip().split('\n')[-1] if os.path.exists(P) else ''
if NOW.hour<5 or last.startswith(ymd(TODAY)+','): print('nws: nothing to do'); raise SystemExit
def get(u):
    r=urllib.request.Request(u,headers={'User-Agent':'ski-page-builder/1.0','Accept':'application/geo+json'})
    return json.loads(urllib.request.urlopen(r,timeout=40).read())
L=json.load(open('data/os/locs.json')); G=json.load(open(GF)) if os.path.exists(GF) else {}
def hourly(p):
    """A grid series in millimetres as {hour: amount}, each period shared evenly over its hours."""
    o={}
    for v in p['values']:
        t0,dur=v['validTime'].split('/'); t0=datetime.datetime.fromisoformat(t0); m=re.match(r'P(?:(\d+)D)?T?(?:(\d+)H)?',dur)
        hrs=int(m.group(1) or 0)*24+int(m.group(2) or 0) or 1
        for h in range(hrs): o[t0+datetime.timedelta(hours=h)]=(v['value'] or 0)/hrs
    return o
out=[]; RT={}
for k in sorted(L):
    try:
        if k not in G:
            c=L[k]['coordinates']; lon,lat=(c.get('point') or c.get('coordinates') if isinstance(c,dict) else c)[:2]
            G[k]=get(f'https://api.weather.gov/points/{lat:.4f},{lon:.4f}')['properties']['forecastGridData']; time.sleep(.5)
        pr=get(G[k])['properties']; time.sleep(.5)
        snow,water=hourly(pr['snowfallAmount']),hourly(pr['quantitativePrecipitation'])
        day={}; wet={}; white={}
        for t,x in snow.items():   # a period that crosses midnight is spread over the days it touches
            d=t.astimezone(TZ).date(); day[d]=day.get(d,0)+x/25.4
            if x>0 and t in water: white[d]=white.get(d,0)+x; wet[d]=wet.get(d,0)+water[t]
        RT[k]={str(d):round(min(22,max(6,white[d]/wet[d])),1) for d in white if wet.get(d,0)>=1.3}   # its snow ratio, on days with a twentieth of an inch of water
        ds=[TODAY+datetime.timedelta(days=n) for n in range(8)]; ds=[d for d in ds if d in day]
        if ds: out.append(','.join([ymd(TODAY),k,ymd(ds[0]),' '.join(f'{day[d]:.1f}'.rstrip('0').rstrip('.') for d in ds)]))
    except Exception as e: print('WARN nws',k,type(e).__name__,str(e)[:120])
json.dump(G,open(GF,'w'),indent=0); json.dump(RT,open('data/nws_ratio.json','w'))   # read by openmeteo.py
if out:
    if not os.path.exists(P): open(P,'w').write('issued,resort,first_day,daily_snow_in (from first_day)\n')
    open(P,'a').write('\n'.join(out)+'\n')
print('nws:',len(out),'resorts logged')
