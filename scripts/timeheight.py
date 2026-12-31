"""Time-height forecast for the Research tab: the air above six mountain areas, from near the peaks to 38,000 feet, every
three hours for a week. GFS through Open-Meteo, one request every eleven hours, kept in history/timeheight.json.
Vertical wind is left out: at one point over mountains it shows mountain waves, not storm lift
(checked December 2026: hardly related to cloud or snow). Whole numbers to keep it small, rows are levels from the bottom up: t temperature (C x 10), h humidity (%), s wind speed (knots), d wind direction (tens of degrees), z height (tens of feet), p precipitation
(hundredths of an inch per three hours), q snow ratio from the 500 hPa temperature and wind (snowfx.py). Drawn by the time-height part of scripts/strip.html."""
import os,sys,json,time,urllib.request
sys.path.insert(0,'scripts'); import snowfx
F='history/timeheight.json'; LV=[700,650,600,550,500,450,400,350,300,250,200]; N=57; V=2   # raise V to fetch again after changing what is kept
AREAS=[('Summit & Vail',39.53,-106.22,11000),('Winter Park & Front Range',39.80,-105.78,11300),('Steamboat',40.46,-106.75,10500),('Aspen & Crested Butte',39.05,-106.90,11300),('Telluride & Silverton',37.90,-107.75,11500),('Wolf Creek',37.47,-106.80,11400)]
try: old=json.load(open(F))
except Exception: old={}
def fetch():
    v=['temperature','relative_humidity','wind_speed','wind_direction','geopotential_height']
    q=','.join(['precipitation']+[f'{x}_{l}hPa' for x in v for l in LV])
    u='https://api.open-meteo.com/v1/forecast?latitude='+','.join(str(a[1]) for a in AREAS)+'&longitude='+','.join(str(a[2]) for a in AREAS)+f'&hourly={q}&models=gfs_seamless&wind_speed_unit=kn&precipitation_unit=inch&timezone=America%2FDenver&forecast_days=8'
    r=json.loads(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'ski-page-builder/1.0'}),timeout=90).read()); out=[]
    now=time.time()
    for (name,_,_,ft),d in zip(AREAS,r):
        h=d['hourly']; off=d['utc_offset_seconds']; T=h['time']; ep=[time.mktime(time.strptime(x,'%Y-%m-%dT%H:%M'))-time.timezone-off for x in T]
        i0=next(i for i,e in enumerate(ep) if e>now-3*3600 and int(T[i][11:13])%3==0); ix=[i for i in range(i0,len(T),3)][:N]
        g=lambda x,m: [[None if (y:=h[f'{x}_{l}hPa'][i]) is None else round(y*m) for i in ix] for l in LV]
        out.append(dict(name=name,ft=ft,t0=T[i0],t=g(v[0],10),h=g(v[1],1),s=g(v[2],1),d=g(v[3],.1),z=g(v[4],.1 if d['hourly_units']['geopotential_height_500hPa']=='ft' else .328084),q=[round(snowfx.by_cloud(h['temperature_500hPa'][i],h['wind_speed_500hPa'][i]*.5144),1) for i in ix],p=[round(100*sum(x or 0 for x in h['precipitation'][i+1:i+4])) for i in ix]))
    return dict(made=int(now),v=V,areas=out)
if time.time()-old.get('made',0)>11*3600 or old.get('v')!=V:
    try: old=fetch(); json.dump(old,open(F,'w'),separators=(',',':')); print('timeheight: fetched',len(old['areas']),'areas from',old['areas'][0]['t0'],os.path.getsize(F),'bytes')
    except Exception as e: print('WARN timeheight',type(e).__name__,str(e)[:160])
else: print('timeheight: nothing to do')
