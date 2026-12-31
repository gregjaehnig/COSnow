"""Log Open-Meteo's daily snowfall forecast (American GFS and European ECMWF models) for each resort, once each morning,
to history/forecast_om.csv, and the snow ratio for each of those days to history/snow_ratio.csv (see snowfx.py). One request covers every resort. Open-Meteo is free for non-commercial use, no key."""
import os,sys,json,datetime,zoneinfo,urllib.request,urllib.error
sys.path.insert(0,'scripts'); import snowfx
TZ=zoneinfo.ZoneInfo('America/Denver'); NOW=datetime.datetime.now(TZ); TODAY=NOW.date(); ymd=lambda d:d.strftime('%y%m%d')
P='history/forecast_om.csv'; MODELS={'gfs_seamless':'GFS','ecmwf_ifs025':'ECMWF'}
last=open(P).read().strip().split('\n')[-1] if os.path.exists(P) else ''
if NOW.hour<5 or last.startswith(ymd(TODAY)+','): print('openmeteo: nothing to do'); raise SystemExit
L=json.load(open('data/os/locs.json')); ks=[]; la=[]; lo=[]
for k in sorted(L):
    c=L[k].get('coordinates') or {}; pt=c.get('point') or c.get('coordinates') if isinstance(c,dict) else c
    if pt: ks.append(k); lo.append(f'{pt[0]:.4f}'); la.append(f'{pt[1]:.4f}')
def ask(daily):
    u=f'https://api.open-meteo.com/v1/forecast?latitude={",".join(la)}&longitude={",".join(lo)}&daily={daily}&temperature_unit=fahrenheit&models={",".join(MODELS)}&timezone=America%2FDenver&forecast_days=16&precipitation_unit=inch'
    return json.loads(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'ski-page-builder/1.0'}),timeout=60).read())
try:
    try: D=ask('snowfall_sum,temperature_2m_mean')
    except urllib.error.HTTPError as e:
        if e.code!=400: raise
        print('WARN openmeteo refused the temperature request; snowfall only'); D=ask('snowfall_sum')
except Exception as e: print('WARN openmeteo',type(e).__name__,str(e)[:160]); raise SystemExit
if isinstance(D,dict): D=[D]
try: NR=json.load(open('data/nws_ratio.json'))
except Exception: NR={}
def cloud():
    """{resort: {day: ratio}} from GFS temperature and wind at 500 hPa, averaged over each day; {} when it cannot be had."""
    try:
        u=f'https://api.open-meteo.com/v1/forecast?latitude={",".join(la)}&longitude={",".join(lo)}&hourly=temperature_500hPa,wind_speed_500hPa&models=gfs_seamless&wind_speed_unit=ms&timezone=America%2FDenver&forecast_days=16'
        r=json.loads(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'ski-page-builder/1.0'}),timeout=60).read()); o={}
        for k,d in zip(ks,r if isinstance(r,list) else [r]):
            g={}
            for x,a,b in zip(d['hourly']['time'],d['hourly']['temperature_500hPa'],d['hourly']['wind_speed_500hPa']):
                if a is not None and b is not None: g.setdefault(x[:10],[]).append((a,b))
            o[k]={x:round(snowfx.by_cloud(sum(p[0] for p in v)/len(v),sum(p[1] for p in v)/len(v)),1) for x,v in g.items() if len(v)>=8}
        return o
    except Exception as e: print('WARN openmeteo cloud level',type(e).__name__,str(e)[:100]); return {}
CL=cloud() if D else {}
out=[]; rat=[]
for k,d in zip(ks,D):
    dy=d.get('daily') or {}; t=dy.get('time') or []
    if not t: continue
    q=[]
    for i,x in enumerate(t):
        f=[y[i] for m in MODELS if i<len(y:=dy.get('temperature_2m_mean_'+m) or []) and y[i] is not None]
        q.append((NR.get(k) or {}).get(x) or (CL.get(k) or {}).get(x) or (round(snowfx.by_temp(sum(f)/len(f)),1) if f else snowfx.RATIO))
    rat.append(f"{ymd(TODAY)},{k},{t[0][2:].replace('-','')},{' '.join(f'{x:g}' for x in q)},{len(NR.get(k) or {})},{len(CL.get(k) or {})}")
    for m,name in MODELS.items():
        v=dy.get('snowfall_sum_'+m) or []
        while v and v[-1] is None: v=v[:-1]
        if v: out.append(','.join([ymd(TODAY),k,name,t[0][2:].replace('-',''),' '.join('' if x is None else f'{x:.1f}'.rstrip('0').rstrip('.') for x in v).replace('  ',' 0 ')]))
if out:
    if not os.path.exists(P): open(P,'w').write('issued,resort,model,first_day,daily_snow_in (from first_day)\n')
    open(P,'a').write('\n'.join(out)+'\n')
if rat:
    R='history/snow_ratio.csv'
    if not os.path.exists(R): open(R,'w').write('issued,resort,first_day,snow_per_inch_of_water (from first_day),days_from_weather_service,days_with_cloud_forecast\n')
    open(R,'a').write('\n'.join(rat)+'\n')
print('openmeteo:',len(out),'rows logged,',len(rat),'ratio rows')
