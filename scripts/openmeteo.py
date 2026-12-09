"""Log Open-Meteo's daily snowfall forecast (American GFS and European ECMWF models) for each resort, once each morning,
to history/forecast_om.csv. One request covers every resort. Open-Meteo is free for non-commercial use, no key."""
import os,json,datetime,zoneinfo,urllib.request
TZ=zoneinfo.ZoneInfo('America/Denver'); NOW=datetime.datetime.now(TZ); TODAY=NOW.date(); ymd=lambda d:d.strftime('%y%m%d')
P='history/forecast_om.csv'; MODELS={'gfs_seamless':'GFS','ecmwf_ifs025':'ECMWF'}
last=open(P).read().strip().split('\n')[-1] if os.path.exists(P) else ''
if NOW.hour<5 or last.startswith(ymd(TODAY)+','): print('openmeteo: nothing to do'); raise SystemExit
L=json.load(open('data/os/locs.json')); ks=[]; la=[]; lo=[]
for k in sorted(L):
    c=L[k].get('coordinates') or {}; pt=c.get('point') or c.get('coordinates') if isinstance(c,dict) else c
    if pt: ks.append(k); lo.append(f'{pt[0]:.4f}'); la.append(f'{pt[1]:.4f}')
try:
    u=f'https://api.open-meteo.com/v1/forecast?latitude={",".join(la)}&longitude={",".join(lo)}&daily=snowfall_sum&models={",".join(MODELS)}&timezone=America%2FDenver&forecast_days=16&precipitation_unit=inch'
    D=json.loads(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'ski-page-builder/1.0'}),timeout=60).read())
except Exception as e: print('WARN openmeteo',type(e).__name__,str(e)[:160]); raise SystemExit
if isinstance(D,dict): D=[D]
out=[]
for k,d in zip(ks,D):
    dy=d.get('daily') or {}; t=dy.get('time') or []
    if not t: continue
    for m,name in MODELS.items():
        v=dy.get('snowfall_sum_'+m) or []
        while v and v[-1] is None: v=v[:-1]
        if v: out.append(','.join([ymd(TODAY),k,name,t[0][2:].replace('-',''),' '.join('' if x is None else f'{x:.1f}'.rstrip('0').rstrip('.') for x in v).replace('  ',' 0 ')]))
if out:
    if not os.path.exists(P): open(P,'w').write('issued,resort,model,first_day,daily_snow_in (from first_day)\n')
    open(P,'a').write('\n'.join(out)+'\n')
print('openmeteo:',len(out),'rows logged')
