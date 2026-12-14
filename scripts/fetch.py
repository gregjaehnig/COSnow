"""Fetch everything the page needs into data/: OpenSnow resort pages, then each
resort's own terrain status page (the link OpenSnow gives), then snow data."""
import json,os,subprocess,sys,datetime,zoneinfo
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'scripts')
import nuxt
D='data/'
for d in ('os','rs','cap'): os.makedirs(D+d,exist_ok=True)
SLUGS='arapahoebasin aspenhighlands aspenmountain beavercreek breckenridge buttermilk copper crestedbutte echomountain eldora hesperus howelsenhill keystone loveland monarch powderhorn purgatory silverton skicooper snowmass steamboat sunlight telluride vail winterpark wolfcreekcolorado'.split()
def curl(url,out):
    r=subprocess.run(['curl','-sS','-L','-m','60','-o',out,'-w','%{http_code}',url],capture_output=True,text=True)
    return url,r.stdout.strip() or r.stderr.strip()[-80:]
jobs=[]
for s in SLUGS:
    jobs.append((f'https://opensnow.com/location/{s}/snow-report',D+f'os/loc_{s}.html'))
    jobs.append((f'https://opensnow.com/location/{s}/snow-summary',D+f'os/sum_{s}.html'))
    jobs.append((f'https://opensnow.com/location/{s}/cams',D+f'os/cams_{s}.html'))
EPIC={'epic_vail':'www.vail.com/the-mountain/mountain-conditions/terrain-and-lift-status.aspx','epic_breckenridge':'www.breckenridge.com/the-mountain/mountain-conditions/terrain-and-lift-status.aspx','epic_keystoneresort':'www.keystoneresort.com/the-mountain/mountain-conditions/terrain-and-lift-status.aspx','epic_beavercreek':'www.beavercreek.com/the-mountain/mountain-conditions/terrain-and-lift-status.aspx','crestedbutte':'www.skicb.com/the-mountain/mountain-conditions/lift-and-terrain-status.aspx'}
for k,u in EPIC.items(): jobs.append(('https://'+u,D+f'rs/{k}.html'))
jobs+= [('https://skiloveland.com/trail-lift-report/',D+'rs/loveland.html'),('https://mtnpowder.com/feed?resortId=5',D+'rs/winterpark.json'),('https://mtnpowder.com/feed?resortId=6',D+'rs/steamboat.json')]
jobs.append(('https://goi70.com/travel/',D+'rs/goi70.html'))   # I-70 weekend travel forecast
with ThreadPoolExecutor(8) as ex:
    for url,code in ex.map(lambda j:curl(*j),jobs):
        if code!='200': print('WARN',code,url)
# pages that load their status with JavaScript: render in a browser and keep the data responses
CAP={'copper':'https://www.coppercolorado.com/the-mountain/trail-lift-info/winter-trail-report','eldora':'https://www.eldora.com/the-mountain/current-conditions/trail-lift-status/','abasin':'https://www.arapahoebasin.com/snow-report/','monarch':'https://skimonarch.com/conditions/','purgatory':'https://www.purgatory.ski/snow-report/'}
for k,u in (('aspenmountain','aspen-mountain'),('snowmass','snowmass'),('aspenhighlands','aspen-highlands'),('buttermilk','buttermilk')):
    CAP[k]=f'https://www.aspensnowmass.com/four-mountains/{u}/lift-status'; CAP[k+'_groom']=f'https://www.aspensnowmass.com/four-mountains/{u}/snow-and-grooming-report'
def cap(kv):
    r=subprocess.run(['node','scripts/cap.js',kv[0],kv[1]],capture_output=True,text=True,timeout=180)
    return kv[0],r.returncode,r.stderr[-200:]
with ThreadPoolExecutor(4) as ex:
    for k,rc,err in ex.map(cap,CAP.items()):
        if rc: print('WARN capture',k,err)
r=subprocess.run(['node','scripts/resortcams.js'],capture_output=True,text=True,timeout=240); print(r.stdout.strip() or 'WARN resort cams '+r.stderr[-200:])
# OpenSnow: terrain status links, resort report, snow forecast and history
def lvl(e): return max([a.get('level_id',0) for a in (e.get('alerts') or []) if a.get('alert_id')==1] or [0])
def slim(x): return [dict(l=e['display_at_local_label'],s=e.get('precip_snow'),lo=e.get('precip_snow_min'),hi=e.get('precip_snow_max'),d=e.get('snow_depth'),lv=lvl(e)) for e in (x or [])]
def days(fd,semi):
    """Per-day forecast: OpenSnow's snow flag plus high, low, precipitation chance, sky and wind from the half-day forecast."""
    out=slim(fd)
    for o in out:
        parts=[e for e in (semi or []) if e.get('display_at_local_label')==o['l']]
        day=[e for e in parts if e.get('day_period')=='day'] or parts
        if not parts: continue
        o['tmax']=max((e['temp_max'] for e in parts if e.get('temp_max') is not None),default=None)
        o['tmin']=min((e['temp_min'] for e in parts if e.get('temp_min') is not None),default=None)
        o['pop']=max((e['pop'] for e in parts if e.get('pop') is not None),default=None)
        o['cond']=day[0].get('conditions_label'); o['wind']=max((e['wind_speed'] for e in parts if e.get('wind_speed') is not None),default=None)
        o['gust']=max((e['wind_gust_speed'] for e in day if e.get('wind_gust_speed') is not None),default=None)
        cc=[e['cloud_cover'] for e in day if e.get('cloud_cover') is not None]; o['cloud']=sum(cc)/len(cc) if cc else None
        nt=[e for e in parts if e.get('day_period')=='night']   # the night that follows this day: for the surface hoar outlook on the Research tab
        if nt: o.update(ncloud=nt[0].get('cloud_cover'),nwind=nt[0].get('wind_speed'),nrh=nt[0].get('relative_humidity'),nmin=nt[0].get('temp_min'))
        if day and day[0].get('slr'): o['slr']=day[0]['slr']
    return out
locs={};W={}
for s in SLUGS:
    try:
        a=nuxt.load(D+f'os/loc_{s}.html')
        i=next(i for i,v in enumerate(a) if isinstance(v,dict) and 'terrain_status_url' in v)
        d=nuxt.res(a,i)
        locs[s]={k:d.get(k) for k in('name','slug','coordinates','terrain_status_url','resort_report_url','resort_report','state_code')}
        hs=d.get('history_snow_seasonal') or []; sd=d.get('snow_depth_seasonal') or {}
        a=nuxt.load(D+f'os/sum_{s}.html')
        i=next(i for i,v in enumerate(a) if isinstance(v,dict) and 'forecast_snow_daily' in v)
        d=nuxt.res(a,i); c=d.get('forecast_current') or {}
        W[s]=dict(name=d['name'],elev=d.get('elevation'),updated=d.get('forecast_updated_at'),fd=days(d['forecast_snow_daily'],d.get('forecast_semi_daily')),fs=slim(d['forecast_snow_summary']),hd=slim(d['history_snow_daily']),hs=slim(d['history_snow_summary']),
            now=dict(t=c.get('temp'),cond=c.get('conditions_label'),wind=c.get('wind_speed'),gust=c.get('wind_gust_speed'),dir=c.get('wind_dir_label'),at=c.get('display_at_local_label')),rr=d.get('resort_report'),
            season=hs[0].get('precip_snow') if hs else None,bva=sd.get('base_vs_average'))
    except Exception as e: print('WARN opensnow',s,e)
cams={}
for s in SLUGS:
    try:
        a=nuxt.load(D+f'os/cams_{s}.html'); i=next(i for i,v in enumerate(a) if isinstance(v,dict) and 'cams' in v); d=nuxt.res(a,i)
        cams[s]=dict(name=d['name'],cams=[dict(id=c['id'],name=c['name'],img=c['image_url'].split('?')[0],status=c.get('image_status'),share=c.get('share_url'),by=c.get('provider_name'),by_url=c.get('provider_url'),yt=(c.get('stream') or {}).get('external_id') if c.get('tech')=='youtube_stream' else None) for c in d['cams'] if 'stake' in (c.get('name') or '').lower()])
    except Exception as e: print('WARN cams',s,e)
json.dump(cams,open(D+'cams.json','w'))
json.dump(locs,open(D+'os/locs.json','w'),indent=1); json.dump(W,open(D+'weather.json','w'))
t=datetime.datetime.now(zoneinfo.ZoneInfo('America/Denver'))
json.dump(dict(at=t.isoformat(),label=t.strftime('%A, %B %-d, %Y, %-I:%M %p %Z').replace('AM','am').replace('PM','pm')),open(D+'fetched.json','w'))
print('fetched',len(locs),'OpenSnow resorts at',t.isoformat())
