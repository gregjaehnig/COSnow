"""I-70 Floyd Hill project tracker: gathers what CDOT publishes, once a day, into history/ for the Floyd Hill tab.

  history/floyd_dash.csv   one row per construction contract per month, read from CDOT's monthly dashboard PDFs
  history/floyd.json       the schedule and cost wording on CDOT's project page (and each time it changed), the weekly
                           project updates, the newest satellite images, and I-70 cameras in the work zone
  photos/floyd/            one clear Sentinel-2 satellite picture of the corridor per month

Everything is best effort: a source that cannot be read is skipped and tried again the next day."""
import os,re,io,json,html,time,datetime,zoneinfo,urllib.request
TZ=zoneinfo.ZoneInfo('America/Denver'); NOW=datetime.datetime.now(TZ); TODAY=NOW.date().isoformat()
UA={'User-Agent':'ski-page-builder/1.0'}; BASE='https://www.codot.gov/projects/i70floydhill'
SF='history/floyd.json'; DF='history/floyd_dash.csv'
def load(p,d):
    try: return json.load(open(p))
    except Exception: return d
def get(u,data=None,headers=None,timeout=60):
    return urllib.request.urlopen(urllib.request.Request(u,data=data,headers={**UA,**(headers or {})}),timeout=timeout).read()
def text(h):
    h=re.sub(r'(?is)<(script|style|nav|header|footer)[^>]*>.*?</\1>',' ',h)
    return [' '.join(l.split()) for l in html.unescape(re.sub(r'<[^>]+>','\n',h)).split('\n') if l.strip()]
st=load(SF,{}); st.setdefault('changes',[]); st.setdefault('sat',[])
FORCE=os.environ.get('FLOYD_FORCE')
if st.get('checked')==TODAY and not FORCE: print('floyd: already checked today'); raise SystemExit
def note(kind,msg,url=''):
    st['changes'].insert(0,dict(date=TODAY,kind=kind,text=msg,url=url)); st['changes']=st['changes'][:40]

# ---------- CDOT project page: schedule and cost wording, weekly updates
try:
    page=get(BASE).decode('utf-8','ignore'); L=text(page)
    sched=next((l for l in L if re.search(r'new alignment by the end of \d{4}',l)),None)
    cost=next((l for l in L if re.search(r'cost to deliver the Project',l,re.I)),None)
    for key,val,label in (('schedule',sched,'CDOT changed its schedule wording'),('cost',cost,'CDOT changed its cost wording')):
        if not val: continue
        if st.get(key) and st[key]!=val: note(key,f'{label}. Now: "{val}" Before: "{st[key]}"',BASE)
        st[key]=val
    ups=[]
    for u,t in re.findall(r'href="([^"]+newsletter-links/[^"]+)"[^>]*>\s*(?:<[^>]+>\s*)*([^<]+)',page):
        t=' '.join(html.unescape(t).split())
        if t and (u,t) not in [(x['url'],x['title']) for x in ups]: ups.append(dict(url=u,title=t))
    if ups:
        if st.get('updates') and ups[0]['url'] not in [x['url'] for x in st['updates']]: note('update','New weekly update from CDOT: '+ups[0]['title'],ups[0]['url'])
        st['updates']=ups[:8]
except Exception as e: print('WARN floyd page',type(e).__name__,str(e)[:120])

# ---------- monthly dashboards (PDF), one set per construction contract
MONTHS='January February March April May June July August September October November December'.split()
def parse_dash(t):
    g=lambda p:(re.search(p,t,re.I) or [None,None])[1]
    num=lambda v:v.replace(',','').rstrip('.') if v else ''
    name=(g(r'Project Name:\s*(.+)') or '').replace('I-70 Floyd Hill','').strip()
    return dict(pkg=name,overall=num(g(r'Overall Project:\s*(\d+)%')),constr=num(g(r'Construction:\s*(\d+)%\s*Complete')),paid=num(g(r'Payments to date:\s*\$?([\d.,]+)')),
        value=num(g(r'Current Contract Value:\s*\$?([\d.,]+)')),orig=num(g(r'Initial Contract Value:\s*\$?([\d.,]+)')),days=num(g(r'Total (?:Construction )?Contract time:\s*([\d,]+)')),
        elapsed=num(g(r'Elapsed Cont\w*act time:\s*([\d,]+)')),begin=(g(r'Begin Construction:\s*([A-Za-z0-9 ,/]+\d{4})') or '').strip())
COLS=['pkg','month','overall','constr','paid','value','orig','days','elapsed','begin','url']
rows=[dict(zip(COLS,l.rstrip('\n').split('|'))) for l in open(DF)][1:] if os.path.exists(DF) else []
try:
    import pypdf
    dp=get(BASE+'/dashboards').decode('utf-8','ignore'); have={r['url'] for r in rows}; new=[]
    for u,lab in re.findall(r'href="([^"]*\.pdf)"[^>]*>(.*?)</a>',dp,re.S):
        lab=re.sub(r'<[^>]+>','',lab).strip(); m=re.match(r'('+'|'.join(MONTHS)+r') (20\d\d)$',lab); u=html.unescape(u)
        if not m or u in have: continue
        have.add(u)
        try:
            t='\n'.join((p.extract_text() or '') for p in pypdf.PdfReader(io.BytesIO(get(u))).pages)
            r=parse_dash(t); r.update(month=f'{m.group(2)}-{MONTHS.index(m.group(1))+1:02d}',url=u)
            if r['pkg']: rows.append(r); new.append(r)
            time.sleep(.4)
        except Exception as e: print('WARN floyd dashboard',u[-60:],type(e).__name__,str(e)[:80])
    if new:
        rows.sort(key=lambda r:(r['pkg'],r['month']))
        open(DF,'w').write('|'.join(COLS)+'\n'+''.join('|'.join(str(r.get(c,'')).replace('|','/') for c in COLS)+'\n' for r in rows))
        if len(new)<=8:
            for r in new: note('dashboard',f"New CDOT dashboard for the {r['pkg']} contract ({MONTHS[int(r['month'][5:])-1]} {r['month'][:4]}): {r['constr']}% of contract time used, ${r['paid']} million paid of ${r['value']} million.",r['url'])
    print('floyd: dashboards',len(rows),'rows,',len(new),'new')
except Exception as e: print('WARN floyd dashboards',type(e).__name__,str(e)[:120])

# ---------- satellite: one clear Sentinel-2 picture of the corridor per month (public archive, no key)
BB=(-105.505,39.715,-105.400,39.765)   # eastern Idaho Springs to the top of Floyd Hill
def sat(month=None,maxcloud=12):
    """Save the clearest picture for a month (default: this month) unless one is already kept. Returns its record or None."""
    import numpy as np, rasterio
    from rasterio.warp import transform_bounds
    from rasterio.windows import from_bounds
    from PIL import Image
    month=month or TODAY[:7]
    if any(s['date'][:7]==month for s in st['sat']): return None
    y,m=int(month[:4]),int(month[5:]); end=datetime.date(y+(m==12),m%12+1,1).isoformat()
    q=dict(collections=['sentinel-2-l2a'],bbox=list(BB),datetime=f'{month}-01T00:00:00Z/{end}T00:00:00Z',limit=60,query={'eo:cloud_cover':{'lt':maxcloud}})
    feats=json.loads(get('https://earth-search.aws.element84.com/v1/search',data=json.dumps(q).encode(),headers={'Content-Type':'application/json'}))['features']
    days={}
    for f in feats: days.setdefault(f['properties']['datetime'][:10],[]).append(f)
    best=None
    for day,fs in sorted(days.items(),key=lambda kv:(sum(f['properties'].get('s2:snow_ice_percentage') or 0 for f in kv[1])/len(kv[1])+sum(f['properties']['eo:cloud_cover'] for f in kv[1])/len(kv[1]))):
        img=None
        with rasterio.Env(AWS_NO_SIGN_REQUEST='YES',GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR'):
            for f in fs:   # the corridor straddles two image tiles; lay one over the other
                with rasterio.open(f['assets']['visual']['href']) as src:
                    a=src.read(window=from_bounds(*transform_bounds('EPSG:4326',src.crs,*BB),transform=src.transform),boundless=True,fill_value=0,out_shape=(3,560,900))
                img=a if img is None else np.where(img.sum(0,keepdims=True)==0,a,img)
        if img is None or (img.sum(0)==0).mean()>.02: continue   # part of the corridor missing
        if (img.min(0)>235).mean()>.25: continue                  # mostly cloud or deep snow glare
        best=(day,img); break
    if not best: return None
    day,img=best; x=np.transpose(img,(1,2,0)).astype('float32')/255
    x=np.clip((x/max(np.percentile(x,99.5),.2))**.75,0,1)   # lift the shadows; winter sun is low in this canyon
    os.makedirs('photos/floyd',exist_ok=True); fn=f'photos/floyd/sat_{day}.jpg'
    Image.fromarray((x*255).astype('uint8')).resize((1800,1120),Image.LANCZOS).save(fn,quality=82)
    rec=dict(date=day,file=fn); st['sat'].append(rec); st['sat'].sort(key=lambda s:s['date']); return rec
def sample(day):
    """Read the satellite's red, green, blue and near-infrared values every 10 m along the new alignment for one date and
    add them to history/floyd_sat.json, which the map on the Floyd Hill tab is drawn from. Brightness is kept relative to
    today's I-70 asphalt on the same date, which evens out lighting; the other figure is plant cover (NDVI)."""
    import numpy as np, rasterio
    from rasterio.warp import transform_bounds,transform
    from rasterio.windows import from_bounds
    P='history/floyd_sat.json'; S=load(P,None)
    if not S or day in S['samples']: return False
    BBX=tuple(S['box'])
    q=dict(collections=['sentinel-2-l2a'],bbox=list(BBX),datetime=f'{day}T00:00:00Z/{day}T23:59:59Z',limit=10)
    feats=json.loads(get('https://earth-search.aws.element84.com/v1/search',data=json.dumps(q).encode(),headers={'Content-Type':'application/json'}))['features']
    for f in feats:
        bands={}
        with rasterio.Env(AWS_NO_SIGN_REQUEST='YES',GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR'):
            for b in ('red','green','blue','nir'):
                with rasterio.open(f['assets'][b]['href']) as src:
                    win=from_bounds(*transform_bounds('EPSG:4326',src.crs,*BBX),transform=src.transform)
                    bands[b]=src.read(1,window=win,boundless=True,fill_value=0).astype('float32'); tr=src.window_transform(win); crs=src.crs
        if (bands['red']==0).mean()>.01: continue   # this image tile does not cover the whole stretch
        def samp(pts):
            xs,ys=transform('EPSG:4326',crs,[p[0] for p in pts],[p[1] for p in pts]); o=[]
            for x,y in zip(xs,ys):
                c,r=~tr*(x,y); r=int(r); c=int(c)
                o.append([float(bands[b][r,c]) for b in ('red','green','blue','nir')] if 0<=r<bands['red'].shape[0] and 0<=c<bands['red'].shape[1] else [float('nan')]*4)
            return np.array(o)
        ref=float(np.nanmedian(samp(S['ref'])[:,:3])); rows=[]
        for pc in S['pieces']:
            a=samp(pc['pts']); rows.append([[round(float(x),3),round(float(y),3)] for x,y in zip(a[:,:3].mean(1)/ref,(a[:,3]-a[:,0])/(a[:,3]+a[:,0]+1e-6))])
        S['samples'][day]=rows; json.dump(S,open(P,'w'),separators=(',',':')); return True
    return False
if __name__=='__main__':
    try:
        for s_ in st['sat']:
            if sample(s_['date']): print('floyd: satellite reading added for',s_['date'])
    except Exception as e: print('WARN floyd satellite reading',type(e).__name__,str(e)[:160])
    try:
        for mth in (os.environ.get('FLOYD_SAT_MONTHS') or '').split() or [None]:
            r=sat(mth); print('floyd: satellite',mth or TODAY[:7],r['date'] if r else 'nothing new')
            if r and sample(r['date']): print('floyd: satellite reading added for',r['date'])
    except Exception as e: print('WARN floyd satellite',type(e).__name__,str(e)[:160])
    try:   # the evened-out view: one base picture, and only what changed along the road
        import floydsat
        for s_ in st['sat']:
            if floydsat.add(s_['date'],get): print('floyd: change layer added for',s_['date'])
        A=floydsat.render(); json.dump(A,open('history/floyd_satchg.json','w')); print('floyd: change layers',len(A),'latest',A[-1] if A else None)
    except Exception as e: print('WARN floyd change layers',type(e).__name__,str(e)[:160])

    # ---------- CDOT cameras in the work zone (COtrip, needs COTRIP_API_KEY)
    KEY=os.environ.get('COTRIP_API_KEY','').strip()
    if KEY:
        try:
            d=json.loads(get(f'https://data.cotrip.org/api/v1/cameras?apiKey={KEY}&limit=2000',timeout=90)); items=d.get('features') if isinstance(d,dict) else d
            cams=[]; shown=False
            for x in items or []:
                p=x.get('properties') or x; blob=json.dumps(p)
                name=str(p.get('name') or p.get('publicName') or p.get('title') or '')
                if not re.search(r'floyd|hidden valley|us[- ]?6\b.*(244|clear creek)|veterans memorial|twin tunnel|kermitt|hyland|homestead|beaver brook|MP ?24[1-8]|MM ?24[1-8]|24[1-8]\.\d',name+' '+str(p.get('nearbyPlace') or ''),re.I): continue
                if not re.search(r'\b(I-?70|070)',blob): continue
                if not shown: print('floyd: camera fields',sorted(p.keys())[:40]); shown=True
                urls=[u for u in re.findall(r'https?://[^"\\ ]+',blob) if not re.search(KEY,u)]
                img=next((u for u in urls if re.search(r'\.(jpe?g|png)(\?|$)',u,re.I)),None)
                cams.append(dict(name=name,img=img,urls=urls[:4]))
            st['cams']=cams[:12]; print('floyd: cameras',[(c['name'][:40],bool(c['img'])) for c in cams[:12]])
        except Exception as e: print('WARN floyd cameras',type(e).__name__,str(e).replace(KEY,'***')[:160])
    st['checked']=TODAY
    json.dump(st,open(SF,'w'),indent=1,ensure_ascii=False)
    print('floyd:',len(st.get('updates') or []),'updates,',len(st['sat']),'satellite pictures,',len(st['changes']),'changes noted')
