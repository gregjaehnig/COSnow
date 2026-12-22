"""Snow stakes just before they are cleared.

Many resorts clear their stake early in the morning, so by the time you look it shows only what fell since. Each run
checks every resort whose clearing time is less than about an hour away and, if so, saves a still of its stake. The
run nearest the clearing overwrites earlier ones, so stakecache/<resort>.jpg ends up as the last frame before clearing.

Clearing times come from the stake camera labels ("cleared 500am"), else content/stake_clear.json. The stills live in
stakecache/ (kept between runs by the workflow's cache, not committed) and are copied to dist/stakes/ when the page
is published. Run early in the refresh, so it lands before the clearing."""
import os,sys,re,json,io,time,datetime,zoneinfo,urllib.request,email.utils
TZ=zoneinfo.ZoneInfo('America/Denver'); NOW=datetime.datetime.now(TZ)
DIR='stakecache'; os.makedirs(DIR,exist_ok=True)
UA={'User-Agent':'COSnow-page/1.0 (+https://github.com/gregjaehnig/COSnow)'}
def load(p,d):
    try: return json.load(open(p))
    except Exception: return d
C=load('data/cams.json',{}); RC=load('history/resort_cams.json',{}); OV=load('content/stake_clear.json',{})
PLANF='history/stake_plan.json'   # written after the camera list is read, so the next run's early step has it
ST=load(f'{DIR}/state.json',{})
def parse(name):
    m=re.search(r'cleared\s+(?:at\s+)?(\d{1,4})\s*(am|pm)',name or '',re.I)
    if not m: return None
    d=m.group(1); h,mi=(int(d),0) if len(d)<=2 else (int(d[:-2]),int(d[-2:]))
    h=h%12+(12 if m.group(2).lower()=='pm' else 0); return f'{h:02d}:{mi:02d}'
def resort_srcs(k):
    out=[]
    for c in (RC.get(k) or {}).get('cams') or []:
        s=c.get('src') or ''
        if 'cams.skiloveland.com/lsacams/W.html' in s: out.append('https://cams.skiloveland.com/snowcam/snowcam.jpg'); continue
        if c.get('kind')=='img': out.append(s); continue
        m=re.match(r'https://(?:player|live2)\.brownrice\.com/embed/([^/?]+)',s)
        if m: out.append('https://player.brownrice.com/snapshot/'+m.group(1))
        m=re.match(r'https://(g\d\.ipcamlive\.com)/player/player\.php\?alias=([\w-]+)',s)
        if m: out.append(f'https://{m.group(1)}/player/snapshot.php?alias={m.group(2)}')
        m=re.match(r'https://watch\.hdrelay\.io/player\.html\?cam=([^&]+)',s)
        if m: out.append('https://watch.hdrelay.io/api/public/poster/'+m.group(1))
    return out[:1]
def plan():
    """{resort: (clear 'HH:MM', [image urls, best first], where the time came from)}"""
    P={}
    for k in set(C)|set(OV):
        if k.startswith('_'): continue
        cams=[c for c in (C.get(k) or {}).get('cams') or [] if 'stake' in (c.get('name') or '').lower()]
        timed=[c for c in cams if parse(c['name'])]
        clear,frm=(parse(timed[0]['name']),'camera label: '+timed[0]['name']) if timed else (None,None)
        if k in OV: clear,frm=OV[k]['clear'],OV[k]['from']
        if not clear: continue
        first=(timed or cams or [{}])[0]; urls=[]
        if len(timed)<=1: urls+=resort_srcs(k)   # with two stakes on different clocks, use the one the label belongs to
        if first.get('img'): urls.append(first['img'])
        if first.get('yt'): urls+=[f'https://i.ytimg.com/vi/{first["yt"]}/maxresdefault_live.jpg',f'https://i.ytimg.com/vi/{first["yt"]}/hqdefault_live.jpg']
        if len(timed)>1: urls+=resort_srcs(k)
        P[k]=(clear,urls,frm,bool(OV.get(k,{}).get('unsure')))
    return P
def grab(u):
    """The image if it is a current picture (taken within the hour, when the host says when)."""
    r=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=25); b=r.read()
    if not (r.headers.get('Content-Type','').startswith('image') and len(b)>8000): return None,'not an image'
    lm=r.headers.get('Last-Modified')
    if lm:
        age=(datetime.datetime.now(datetime.timezone.utc)-email.utils.parsedate_to_datetime(lm)).total_seconds()/60
        if age>60: return None,f'{age:.0f} min old'
    return b,'ok'
def small(b):
    try:
        from PIL import Image
        im=Image.open(io.BytesIO(b)).convert('RGB'); im.thumbnail((960,720)); o=io.BytesIO(); im.save(o,'JPEG',quality=80,optimize=True); return o.getvalue()
    except Exception: return b
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--save-plan':   # called by extras.py once the camera list is fresh
        json.dump({k:list(v) for k,v in sorted(plan().items())},open(PLANF,'w'),indent=1); raise SystemExit
    P={k:tuple(v) for k,v in load(PLANF,{}).items()} if not C else plan()   # early in a run data/cams.json is not there yet
    changed=False; due=[]
    for k,(clear,urls,frm,unsure) in sorted(P.items()):
        h,m=map(int,clear.split(':')); c=NOW.replace(hour=h,minute=m,second=0,microsecond=0)
        mins=(c-NOW).total_seconds()/60
        if not (0<mins<=65 or os.environ.get('STAKES_ALL')): continue
        due.append(k)
        for u in urls:
            try: b,why=grab(u)
            except Exception as e: b,why=None,type(e).__name__
            if b:
                open(f'{DIR}/{k}.jpg','wb').write(small(b)); changed=True
                ST[k]=dict(at=NOW.isoformat(timespec='minutes'),clear=clear,src=u,frm=frm,unsure=unsure)
                print(f'stakes: {k} saved {mins:.0f} min before the {clear} clearing from {u[:70]}'); break
            print(f'stakes: {k} skipped {u[:70]} ({why})')
        else: print(f'stakes: {k} no current picture before the {clear} clearing')
    for k in list(ST):   # keep the clearing time current even on runs that take no picture
        if k in P: ST[k].update(clear=P[k][0],frm=P[k][2],unsure=P[k][3])
    json.dump(ST,open(f'{DIR}/state.json','w'),indent=1)
    print('stakes:',len(P),'resorts with a clearing time;',('due now: '+', '.join(due)) if due else 'none due this run')
    if os.environ.get('GITHUB_OUTPUT'): open(os.environ['GITHUB_OUTPUT'],'a').write(f'changed={"true" if changed else "false"}\n')
