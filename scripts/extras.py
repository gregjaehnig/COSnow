"""Snow stake webcams (OpenSnow's cam list) and the I-70 traffic tab (GoI70 weekend travel forecast)."""
import json,re,html,datetime,zoneinfo,urllib.parse
from passes import of,PL
esc=html.escape
# --- webcams
C=json.load(open('data/cams.json')); out=[]
# OpenSnow refuses its mirrored cam images to other sites, so only the resorts' own YouTube streams are shown in the page;
# the rest are links to the cam on OpenSnow and on the resort's site.
import os
RC=json.load(open('data/resort_cams.json')) if os.path.exists('data/resort_cams.json') else {}
# Loveland's camera page is a set of still images; show its snow stake image directly instead of framing the page
for _c in (RC.get('loveland') or {}).get('cams') or []:
    if 'cams.skiloveland.com/lsacams/W.html' in _c.get('src',''): _c.update(kind='img',src='https://cams.skiloveland.com/snowcam/snowcam.jpg',title='Snow stake',stake=True)
def poster(src):
    """A current still from the camera host, shown until the player is started."""
    m=re.match(r'https://(?:player|live2)\.brownrice\.com/embed/([^/?]+)',src); u=None
    if m: u='https://player.brownrice.com/snapshot/'+m.group(1)
    m=re.match(r'https://(g\d\.ipcamlive\.com)/player/player\.php\?alias=([\w-]+)',src)
    if m: u=f'https://{m.group(1)}/player/snapshot.php?alias={m.group(2)}'
    m=re.match(r'https://watch\.hdrelay\.io/player\.html\?cam=([^&]+)',src)
    if m: u='https://watch.hdrelay.io/api/public/poster/'+m.group(1)
    return f'<img class="pimg" data-src="{esc(u)}" alt="" width="640" height="360">' if u else ''
rows=[]
for k,r in C.items():
    rc=(RC.get(k) or {}).get('cams') or []
    if rc:
        # the resort's own stake camera, read from its webcam page
        first=r['cams'][0] if r['cams'] else {}
        rows+= [(k,r,dict(name=x['title'] if 'stake' in (x.get('title') or '').lower() else 'Snow stake' if x.get('stake',True) else (x.get('title') or 'Mountain cam').title() if len(rc)>1 and len({y.get('title') for y in rc})>1 else 'Mountain cam',share=first.get('share'),by=first.get('by'),by_url=RC[k]['page'],media=x)) for x in rc]
    rows+=[(k,r,c) for c in r['cams']]   # OpenSnow's cameras too; the best one is chosen below
# one tile per resort: a camera the page can show beats a link-only one, and the resort's own stake camera beats OpenSnow's
def _rank(c): return (0 if c.get('media') else 1 if c.get('yt') else 2, 0 if 'stake' in (c.get('name') or '').lower() else 1)
_one={}
for _r in rows:
    if _r[0] not in _one or _rank(_r[2])<_rank(_one[_r[0]][2]): _one[_r[0]]=_r
rows=list(_one.values())
# the stake just before its last clearing (scripts/stakeclear.py), for the "Before clearing" view
try:
    import stakeclear as _sc; PRE=json.load(open('stakecache/state.json')) if os.path.exists('stakecache/state.json') else {}; PLAN=_sc.plan()
    json.dump({k:list(v) for k,v in sorted(PLAN.items())},open(_sc.PLANF,'w'),indent=1)
except Exception as e: print('WARN stakes',e); PRE,PLAN={},{}
def _hm(t):
    h,m=map(int,t.split(':')); return f'{h%12 or 12}{":%02d"%m if m else ""} {"am" if h<12 else "pm"}'
def pre(k):
    p=PRE.get(k)
    if p and os.path.exists(f'stakecache/{k}.jpg'):
        at=datetime.datetime.fromisoformat(p['at']); v=at.strftime('%m%d%H%M')
        cap=f'{at.strftime("%b %-d")} {_hm(at.strftime("%H:%M"))}'; full=f'Taken {cap}, before the {_hm(p["clear"])} clearing'+(' (clearing time unconfirmed)' if p.get('unsure') else '')
        return f' data-pre="stakes/{k}.jpg?v={v}" data-precap="{esc(cap)}" data-prefull="{esc(full)}"'
    if k in PLAN: return f' data-precap="{esc("Cleared at "+_hm(PLAN[k][0])+" · no picture yet")}"'
    return ' data-precap="No clearing time posted"'
for k,r,c in sorted(rows,key=lambda x:x[1]['name']):
    ps=of(k); by=c.get('by_url') or ''
    if by and not by.startswith('http'): by='https://'+by
    src=f'<a class="btn" href="{esc(by)}">{esc(c.get("by") or "Resort")} cams</a>' if by else ''
    if c.get('yt'): media=f'<button type="button" class="yt" data-yt="{esc(c["yt"])}" aria-label="Play the live {esc(r["name"])} snow stake stream"><img src="https://i.ytimg.com/vi/{esc(c["yt"])}/hqdefault_live.jpg" alt="" loading="lazy" width="480" height="360" onerror="if(this.dataset.f){{this.remove()}}else{{this.dataset.f=1;this.src=this.src.replace(/_live/,String())}}"><span>Play live stream</span></button>'
    elif c.get('media') and c['media']['kind']=='img': media=f'<img class="rimg" data-src="{esc(c["media"]["src"])}" alt="{esc(r["name"])} camera" width="640" height="360">'
    elif c.get('media'): media=f'<button type="button" class="yt" data-frame="{esc(c["media"]["src"])}" aria-label="Play the {esc(r["name"])} camera">{poster(c["media"]["src"])}<span>Play resort cam</span></button>'
    else: media=''
    out.append(f'<figure class="cam{"" if (c.get("yt") or c.get("media")) else " link"}" data-pass="{ps}"{pre(k)}>{media}<figcaption><h2>{esc(r["name"])}</h2><p class="meta"><span class="tag">{PL[ps]}</span><span>{esc(c["name"])}</span></p><p class="cambtns"><a class="btn" href="{esc(c["share"] or "")}">{"Open on OpenSnow" if (c.get("yt") or c.get("media")) else "See the stake on OpenSnow"}</a>{src}</p></figcaption></figure>')
cams=''.join(out)
# --- traffic
# Free-flow minutes from the resort lot to the point where eastbound backups usually start:
# the Eisenhower Tunnel for Summit County and beyond, Empire Junction for Winter Park, Georgetown for Loveland.
# These are rough figures, not measured.
LOTS=[('loveland','Loveland',10,'Georgetown'),('arapahoebasin','Arapahoe Basin',20,'I-70 at Loveland Pass'),('keystone','Keystone',20,'the tunnel'),('copper','Copper Mountain',25,'the tunnel'),('breckenridge','Breckenridge',35,'the tunnel'),('winterpark','Winter Park',40,'Empire Junction'),('vail','Vail',45,'the tunnel'),('beavercreek','Beaver Creek',55,'the tunnel'),('skicooper','Ski Cooper',60,'the tunnel'),('steamboat','Steamboat',110,'the tunnel'),('sunlight','Sunlight',125,'the tunnel'),('aspenmountain','Aspen Mountain',150,'the tunnel'),('snowmass','Snowmass',155,'the tunnel')]
CUSHION=15
def gm(o,d): return 'https://www.google.com/maps/dir/?api=1&travelmode=driving&origin='+urllib.parse.quote(o)+'&destination='+urllib.parse.quote(d)
def tparse(s):
    m=re.match(r'(\d{1,2})(?::(\d\d))?\s*([ap])\.?m',s.strip().lower()); h=int(m.group(1))%12+(12 if m.group(3)=='p' else 0)
    return h*60+int(m.group(2) or 0)
def tfmt(m): m=max(0,m); h=m//60; return f'{(h-1)%12+1}:{m%60:02d} {"am" if h<12 else "pm"}'
title='';intro=[];gdays=[]
try:
    s=open('data/rs/goi70.html',errors='ignore').read()
    i=s.find('Weekend Travel Forecast'); j=s.find('TIPS FOR I-70',i); seg=s[i:j if j>i else i+9000]
    t=re.sub(r'<script.*?</script>|<style.*?</style>','',seg,flags=re.S); t=re.sub(r'</(p|li|h\d|div)>|<br\s*/?>','\n',t); t=html.unescape(re.sub(r'<[^>]+>','',t))
    lines=[re.sub(r'\s+',' ',x).strip() for x in t.split('\n')]; lines=[x for x in lines if x]
    title=lines[0] if i>=0 else ''
    for x in lines[1:]:
        m=re.match(r'(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\s+(WB|EB)\s*[–—-]\s*(.+)',x)
        if m:
            txt=m.group(3); tm=re.findall(r'\d{1,2}(?::\d\d)?\s*[ap]\.?m\.?',txt,flags=re.I); none=bool(re.search(r'no (delays|traffic)',txt,re.I)) and not tm
            gdays.append(dict(day=m.group(1),dir=m.group(2),text=txt,build=tparse(tm[0]) if tm else None,end=tparse(tm[-1]) if len(tm)>1 else None,none=none,src='GoI70'))
        elif not gdays and x!='Powered by' and len(x)>40: intro.append(x)
except Exception as e: print('WARN goi70',e)
NOW=datetime.datetime.now(zoneinfo.ZoneInfo('America/Denver')); TODAY=NOW.date()
MONTHS=['january','february','march','april','may','june','july','august','september','october','november','december']
def goi70_dates(title):
    """The dates the GoI70 forecast covers, from a title like 'Weekend Travel Forecast: December 4th-6th'."""
    m=re.search(r'([A-Za-z]+)\s+(\d{1,2})\w*\s*[-–—]\s*(?:([A-Za-z]+)\s+)?(\d{1,2})',title)
    if not m or m.group(1).lower() not in MONTHS: return []
    mo=MONTHS.index(m.group(1).lower())+1; yr=min((TODAY.year-1,TODAY.year,TODAY.year+1),key=lambda y:abs((datetime.date(y,mo,1)-TODAY).days))
    a=datetime.date(yr,mo,int(m.group(2))); out=[a]
    while len(out)<8 and out[-1].day!=int(m.group(4)): out.append(out[-1]+datetime.timedelta(days=1))
    return out if out[-1].day==int(m.group(4)) else [a]
G={}   # (date, dir) -> GoI70 line, only for dates that have not passed
for dt in goi70_dates(title):
    if dt>=TODAY:
        for x in gdays:
            if x['day']==dt.strftime('%A'): G[(dt,x['dir'])]=x
# --- our own estimate for days GoI70 does not cover. Rules of thumb, not measurements:
# the usual ski-season pattern by day of week, scaled down early and late in the season, and up for fresh snow.
W=json.load(open('data/weather.json'))
def est(w):
    out=[]
    for j,blk in enumerate(w.get('fs',[])[:3]):
        ds=w['fd'][5*j:5*j+5]; wt=[3 if (d.get('lv') or 0)>=102 else 1 if (d.get('lv') or 0)>=101 else 0 for d in ds]; tot=sum(wt)
        out+=[(blk.get('s') or 0)*x/tot if tot else 0 for x in wt]
    return out
SNOW={}   # date label like 'Sat 5' -> average forecast inches at the I-70 resorts
for k in ('loveland','arapahoebasin','keystone','copper','breckenridge','winterpark','vail'):
    w=W.get(k)
    if not w: continue
    for d,x in zip(w.get('fd',[]),est(w)): SNOW.setdefault(d['l'],[]).append(x)
SNOW={k:sum(v)/len(v) for k,v in SNOW.items()}
lab=lambda dt:dt.strftime('%a ')+str(dt.day)
def nth_monday(y,mo,n): d=datetime.date(y,mo,1); d+=datetime.timedelta(days=(7-d.weekday())%7); return d+datetime.timedelta(days=7*(n-1))
def base(dt):
    """(level 0-3, build, end) for WB and EB on an ordinary mid-season day."""
    wd=dt.weekday(); hol={nth_monday(dt.year,1,3),nth_monday(dt.year,2,3)}
    if dt in hol: return (1,420,570),(3,720,1110),'holiday Monday'
    if dt+datetime.timedelta(days=1) in hol: return (2,390,600),(2,840,1080),'Sunday of a holiday weekend'
    if wd==5: return (3,360,630),(2,840,1110),'Saturday'
    if wd==6: return (2,390,600),(3,750,1140),'Sunday'
    if (dt.month==12 and dt.day>=26) or (dt.month==1 and dt.day==1): return (2,420,600),(2,840,1080),'holiday week'
    if wd==4: return (2,840,1140),(0,0,0),'Friday'
    return (0,0,0),(0,0,0),'weekday'
def season(dt):
    md=(dt.month,dt.day)
    if md<(5,10) and md>=(4,20) or (11,1)<=md<(12,12): return -2,'early or late season, so far fewer skiers'
    if (4,1)<=md<(4,20) or (12,12)<=md<(12,20): return -1,'outside peak season'
    if (5,10)<=md<(11,1): return -9,''
    return 0,''
DELAY={1:'10 to 20 minutes',2:'20 to 40 minutes',3:'45 minutes or more'}
def predict(dt,dr):
    wb,eb,why=base(dt); lv,b,e=wb if dr=='WB' else eb; adj,sw=season(dt); notes=[]
    fresh=SNOW.get(lab(dt-datetime.timedelta(days=1)),0); during=SNOW.get(lab(dt),0)
    if adj<=-9: lv=0
    elif lv:
        lv+=adj
        if sw and adj: notes.append(sw)
        if fresh>=6: lv+=1; notes.append(f'about {fresh:.0f}″ of fresh snow will draw a crowd')
        if during>=4 and dr=='EB': lv+=1
    elif fresh>=8 and dr=='WB' and adj>-2: lv,b,e=1,420,540; notes.append(f'powder morning after about {fresh:.0f}″')
    full=wb[0] if dr=='WB' else eb[0]; lv=max(0,min(3,lv))
    storm=f' About {during:.0f}″ of snow is forecast that day, so expect slower, less predictable driving.' if during>=4 else ''
    if not lv: return dict(dir=dr,text='No delays expected.'+storm,build=None,end=None,none=True,src='Estimate',lv=0)
    shrink=30*max(0,(full or lv)-lv); b+=shrink; e-=shrink
    txt=f'Traffic likely builds around {tfmt(b)} and eases by {tfmt(e)}, with delays of {DELAY[lv]} at the peak.'+(' ('+'; '.join(notes).capitalize()+'.)' if notes else '')+storm
    return dict(dir=dr,text=txt,build=b,end=e,none=False,src='Estimate',lv=lv)
days=[]
for n in range(7):
    dt=TODAY+datetime.timedelta(days=n)
    for dr in ('WB','EB'):
        x=dict(G[(dt,dr)]) if (dt,dr) in G else predict(dt,dr)
        x['date']=dt; x['day']=dt.strftime('%A')+(' (today)' if n==0 else ''); x['label']=dt.strftime('%a %b ')+str(dt.day); x['today']=n==0
        days.append(x)
json.dump([dict(date=x['date'].isoformat(),dir=x['dir'],lv=x.get('lv'),src=x.get('src'),build=x.get('build'),end=x.get('end')) for x in days],open('data/traffic_days.json','w'))   # for scripts/histlog.py
T=[]
# --- drive time right now: the latest CDOT reading from the log, against the quickest time the log has seen
def drive_now():
    try:
        cols=json.load(open('history/traveltimes_cols.json')); rows=[r.strip().split(',') for r in open('history/traveltimes.csv') if r.strip()]
    except Exception: return ''
    if not rows: return ''
    last=rows[-1]; at=datetime.datetime.strptime(last[0],'%y%m%d%H%M').replace(tzinfo=NOW.tzinfo); age=(NOW-at).total_seconds()/60
    def col(name):
        if name not in cols: return None,None
        i=cols.index(name)+1; v=[int(r[i]) for r in rows if len(r)>i and r[i] and int(r[i])>0]
        cur=int(last[i]) if len(last)>i and last[i] and int(last[i])>0 else None
        return cur,(min(v) if len(v)>=20 else None)
    def table(title,items):
        out=''
        for label,name in items:
            cur,best=col(name)
            if cur is None: out+=f'<tr><td>{esc(label)}</td><td class="num" colspan="2"><span class="dly ok">no CDOT reading</span></td></tr>'; continue
            extra=cur-best if best is not None else None
            tag='' if extra is None else '<span class="dly ok">clear</span>' if extra<5 else f'<span class="dly {"l1" if extra<15 else "l2" if extra<35 else "l3"}">+{extra} min</span>'
            out+=f'<tr><td>{esc(label)}</td><td class="num"><b>{cur//60}:{cur%60:02d}</b></td><td class="num">{tag}</td></tr>' if cur>=60 else f'<tr><td>{esc(label)}</td><td class="num"><b>{cur} min</b></td><td class="num">{tag}</td></tr>'
        return f'<div class="tw"><table><thead><tr><th>{title}</th><th class="num">Now</th><th class="num">Delay</th></tr></thead><tbody>{out}</tbody></table></div>' if out else ''
    eb=table('Eastbound (home)',[('Vail to C-470','070E177 Vail (VMS) to DEN/C-470'),('Copper to the tunnel','070E195 Copper (VMS) to Tunnel'),('Frisco to C-470','070E201 Frisco (VMS) to DEN/C-470'),('Silverthorne to C-470','070E204 Silverthorne to DEN/C-470'),('Tunnel approach to C-470','070E213 EJT Approach to DEN/C-470'),('Silver Plume to C-470','070E224 Silver Plume to DEN/C-470')])
    wb=table('Westbound (out)',[('C-470 to Idaho Springs','070W260 DEN/C-470 (VMS) to Idaho Springs'),('C-470 to the tunnel','070W260 DEN/C-470 (VMS) to Tunnel (east entrance)'),('C-470 to Vail','070W260 DEN/C-470 (VMS) to Vail'),('Empire (US 40) to Silverthorne','070W232 US 40/Empire to Silverthorne'),('Empire (US 40) to Frisco','070W232 US 40/Empire to Frisco'),('Silverthorne to Vail','070W205 Silverthorne to Vail')])
    if not (eb or wb): return ''
    when=at.strftime('%-I:%M %p').lower()+('' if at.date()==TODAY else at.strftime(' on %A'))
    stale=' More than an hour old.' if age>75 else ''
    base='Delay is extra time over the quickest logged.' if len(rows)>=20 else 'Delays appear once enough readings are logged.'
    return f'<section class="panel t-drive"><h3>Drive time right now</h3><p class="note" style="margin-bottom:8px">CDOT, as of <b>{when}</b>.{stale} {base}</p><div class="drv">{wb}{eb}</div></section>'
T.append(drive_now())
# --- the Wooly Mammoth park-and-ride (I-70 exit 259, a mile west of C-470): drive to each resort and back, right now.
# CDOT's live times cover the I-70 part; the last leg off the interstate is a fixed free-flow figure of mine.
def mammoth():
    try:
        cols=json.load(open('history/traveltimes_cols.json')); rows=[r.strip().split(',') for r in open('history/traveltimes.csv') if r.strip()]
    except Exception: return ''
    if not rows: return ''
    last=rows[-1]; at=datetime.datetime.strptime(last[0],'%y%m%d%H%M').replace(tzinfo=NOW.tzinfo)
    if (NOW-at).total_seconds()>90*60: return ''
    def seg(name):
        if name not in cols: return None
        i=cols.index(name)+1; v=[int(r[i]) for r in rows if len(r)>i and r[i] and int(r[i])>0]
        cur=int(last[i]) if len(last)>i and last[i] and int(last[i])>0 else None
        return None if cur is None else (cur,min(v) if len(v)>=20 else cur)
    W='070W260 DEN/C-470 (VMS) to '; TUN=W+'Tunnel (east entrance)'
    # each trip: CDOT pieces to add, pieces to subtract, minutes off the interstate
    OUT=[('Loveland',[TUN],[],2),('Arapahoe Basin',[TUN],[],14),
         ('Keystone',[TUN,'070W224 Silverplume Chainup to Silverthorne'],['070W224 Silverplume Chainup to Tunnel (East Entrance)'],12),
         ('Breckenridge',[TUN,'070W232 US 40/Empire to Frisco'],['070W232 US 40/Empire to Tunnel (east entrance)'],18),
         ('Copper Mountain',[W+'Vail'],['070W195 Copper (VMS) to Vail'],3),('Vail',[W+'Vail'],[],3),('Winter Park',[W+'Idaho Springs'],[],56)]
    E=' to DEN/C-470'
    BACK={'Loveland':(['070E224 Silver Plume'+E],10),'Arapahoe Basin':(['070E224 Silver Plume'+E],24),'Keystone':(['070E204 Silverthorne'+E],12),'Breckenridge':(['070E201 Frisco (VMS)'+E],18),
          'Copper Mountain':(['070E195 Copper (VMS)'+E],3),'Vail':(['070E177 Vail (VMS)'+E],3),'Winter Park':(['070E236 Fall River'+E],52)}
    def trip(add,sub_,extra):
        a=[seg(x) for x in add]; b=[seg(x) for x in sub_]
        if any(x is None for x in a+b): return None
        cur=sum(x[0] for x in a)-sum(x[0] for x in b)+extra-1; best=sum(x[1] for x in a)-sum(x[1] for x in b)+extra-1   # the lot is a mile, about a minute, short of C-470
        return (cur,max(0,cur-best)) if cur>0 else None
    def cell(t):
        if not t: return '<td class="num"><span class="dly ok">no reading</span></td>'
        cur,extra=t; tag='' if extra<5 else f' <span class="dly {"l1" if extra<15 else "l2" if extra<35 else "l3"}">+{extra}</span>'
        return f'<td class="num"><b>{cur//60}:{cur%60:02d}</b>{tag}</td>' if cur>=60 else f'<td class="num"><b>{cur} min</b>{tag}</td>'
    body=''.join(f'<tr><td>{esc(n)}</td>{cell(trip(a,b,x))}{cell(trip(BACK[n][0],[],BACK[n][1]))}</tr>' for n,a,b,x in OUT)
    return (f'<section class="panel t-wm"><h3>Wooly Mammoth lot</h3><p class="mnote">I-70 exit 259. Right now, as of {at.strftime("%-I:%M %p").lower()}.</p><div class="tw wm"><table><thead><tr><th>Resort</th><th class="num">Out</th><th class="num">Back</th></tr></thead><tbody>{body}</tbody></table></div>'
            '<p class="lede">The I-70 part is the live CDOT travel time, measured to C-470 a mile past the lot. The part off the interstate is a fixed clear-road figure, so snow on those roads is not counted. The coloured figure is the extra time over the quickest this page has logged.</p></section>')
T.append(mammoth())
# --- incidents, closures and road conditions from CDOT (scripts/roads.py)
def detours(mp):
    """Fixed suggestions by where I-70 is shut. They are this page's rules of thumb, not live routing."""
    if mp is None: return []
    if 205<=mp<=228: return [('US 6 over Loveland Pass, between Silverthorne or Keystone and the Loveland exit (216). It is steep, slower, and closes in storms.',gm('Silverthorne, CO','Georgetown, CO'))]
    if 244<=mp<=262: return [('US 6 through Clear Creek Canyon between exit 244 and Golden, or US 40 over Floyd Hill between exits 244 and 254.',gm('Idaho Springs, CO','Golden, CO'))]
    if 228<mp<244: return [('There is no real way around between Georgetown and Idaho Springs. From Summit County, US 285 via CO 9 and Hoosier Pass avoids the corridor; otherwise wait it out.',gm('Breckenridge, CO','Denver, CO'))]
    if 171<=mp<205: return [('US 24 and CO 91 through Leadville, between Minturn (exit 171) and Copper Mountain (exit 195).',gm('Minturn, CO','Copper Mountain, CO'))]
    return []
def roads():
    if not os.path.exists('data/roads.json'): return ''
    R=json.load(open('data/roads.json')); I=R['i70']; out=[]
    def item(x,cls=''):
        meta=' · '.join(y for y in [x['type'],(x['dir']+'bound') if x['dir'] else '',f'mile {x["mp"]:g}' if x.get('mp') is not None else '',('since '+x['since']) if x.get('since') else ''] if y)
        return f'<li class="{cls}"><b>{esc(meta)}</b><span>{esc(x["msg"])}</span></li>'
    for c in R.get('closures',[]):
        d=''.join(f'<p class="note"><b>Way around:</b> {esc(t)} <a href="{u}">Open in Google Maps</a></p>' for t,u in detours(c.get('mp')))
        out.append(f'<div class="closed"><p class="big-closed">I-70 closed{" "+esc(c["dir"])+"bound" if c["dir"] else ""}</p><p>{esc(c["where"])}</p>{d}</div>')
    rest=[x for x in I['incidents'] if not x['closed']]
    if rest or I['planned']: out.append('<ul class="incs">'+''.join(item(x,'sev-'+str(x.get('severity') or '')) for x in rest)+''.join(item(x,'sev-major' if x['closed'] else 'plan') for x in I['planned'])+'</ul>')
    elif not R.get('closures'): out.append('<p class="big-ok">Nothing reported between Golden and Vail</p>')
    if I['segs']: out.append('<div class="tw"><table class="tf"><thead><tr><th>Road surface, Golden to Vail</th><th>Now</th><th>CDOT forecast</th></tr></thead><tbody>'+''.join(f'<tr><th>Mile {round(s["b"])} to {round(s["a"])}<small>{esc(s["name"])}</small></th><td class="{"ok" if s["cond"]=="dry" else "busy"+(" l3" if s["closed"] else " l1")}">{esc(s["cond"].capitalize())}</td><td class="ok">{esc(s["fx"])}</td></tr>' for s in I['segs'])+'</tbody></table></div>')
    o=[]
    for r in R['others']:
        if not (r['segs'] or r['incidents']): continue
        cond='; '.join(dict.fromkeys(s['cond'] for s in r['segs'])) or 'no report'; bad=any(s['closed'] for s in r['segs']) or any(x['closed'] for x in r['incidents'])
        o.append(f'<li class="{"bad" if bad else ""}"><b>{esc(r["label"])}</b><span>{esc(cond.capitalize())}.'+''.join(f' <em>{esc(x["type"])}{" (closed)" if x["closed"] else ""}:</em> {esc(x["msg"])}' for x in r['incidents'])+'</span></li>')
    if o: out.append('<h4>Other roads to the resorts</h4><ul class="incs other">'+''.join(o)+'</ul>')
    return f'<section class="panel t-roads"><h3>What\'s happening on I-70</h3><p class="note" style="margin-bottom:8px">Crashes, closures and road conditions reported by CDOT as of <b>{esc(R["at"])}</b>. This updates with the page every half hour, so for anything urgent check <a href="https://maps.cotrip.org/">COtrip\'s live map</a>.</p>'+''.join(out)+'</section>'
T.append(roads())
used=sorted({x['src'] for x in days})
head='GoI70 '+esc(title) if used==['GoI70'] else 'Seven-day outlook'
src_note=('<p class="note" style="margin-bottom:8px">Days marked GoI70 are from the <a href="https://goi70.com/travel/">GoI70 '+esc(title.lower())+'</a>. ' if 'GoI70' in used else '<p class="note" style="margin-bottom:8px">GoI70 has not posted a forecast for the coming weekend yet; it usually arrives on Thursday. ')+('Days marked Estimate are this page\'s own rule-of-thumb guess from the day of the week, the point in the season and the snow forecast. It is not measured traffic.</p>' if 'Estimate' in used else '</p>')
T.append(f'<details class="panel fold"><summary><h3>{head}</h3></summary>{src_note}'+(''.join(f'<p class="note" style="margin-bottom:8px">{esc(x)}</p>' for x in intro[:2]) if 'GoI70' in used else '')+'<div class="tw"><table class="tf"><thead><tr><th>Day</th><th>Westbound (out)</th><th>Eastbound (home)</th></tr></thead><tbody>')
for dt in dict.fromkeys(x['date'] for x in days):
    def cell(dr):
        x=next(x for x in days if x['date']==dt and x['dir']==dr)
        return f'<td class="{"ok" if x["none"] else "busy l"+str(x.get("lv",2))}">{esc(x["text"])} <span class="src">{x["src"]}</span></td>'
    x0=next(x for x in days if x['date']==dt)
    T.append(f'<tr{" class=today" if x0["today"] else ""}><th>{esc(x0["label"])}{" (today)" if x0["today"] else ""}</th>{cell("WB")}{cell("EB")}</tr>')
T.append('</tbody></table></div></details>')
eb=[x for x in days if x['dir']=='EB' and (x['today'] or x['build'] is not None)][:4]
T.append('<details class="fold bare"><summary><h3>When to leave the lot</h3></summary><p class="lede">To be ahead of the eastbound bubble: leave early enough to pass the usual choke point before the time traffic is expected to build, with '+str(CUSHION)+' minutes to get out of the lot. Drive times to the choke point are rough free-flow figures of mine, and snow on the road will stretch them.</p><div class="lots">')
for x in eb:
    hd=f'<h2>{esc(x["day"])}</h2><p class="meta"><span class="tag">{x["src"]}</span><span>{esc(x["label"])}</span></p>'
    if x['build'] is None:
        T.append(f'<article class="lot{" today" if x["today"] else ""}">{hd}<p class="big-ok">No eastbound bubble expected</p><p class="note">{esc(x["text"])} Leave when the legs say so.</p></article>'); continue
    rows=''.join(f'<tr data-pass="{of(k)}"><td>{esc(n)}<small>{m} min to {esc(cp)}</small></td><td class="num"><b>{tfmt(x["build"]-m-CUSHION)}</b></td><td class="num">{tfmt(x["end"]-m) if x["end"] else "–"}</td></tr>' for k,n,m,cp in LOTS)
    T.append(f'<article class="lot{" today" if x["today"] else ""}">{hd}<p class="note">Builds from {tfmt(x["build"])}'+(f', easing by {tfmt(x["end"])}' if x['end'] else '')+f'. {esc(x["text"])}</p><div class="tw"><table><thead><tr><th>From</th><th class="num">Leave lot by</th><th class="num">Or after</th></tr></thead><tbody>{rows}</tbody></table></div></article>')
T.append('</div></details>')
wb=[x for x in days if x['dir']=='WB' and x['build'] is not None][:4]
if wb: T.append('<section class="panel"><h3>Leaving the Front Range</h3>'+''.join(f'<p class="note"><b>{esc(x["label"])}:</b> be past Golden (C-470 and I-70) by <b>{tfmt(x["build"]-CUSHION)}</b>. {esc(x["text"])} <span class="src">{x["src"]}</span></p>' for x in wb)+'</section>')
links=''.join(f'<li data-pass="{of(k)}"><span>{esc(n)}</span><a href="{gm(n+" ski area, Colorado","Denver, CO")}">Drive home now</a><a href="{gm("Denver, CO",n+" ski area, Colorado")}">Drive there now</a></li>' for k,n,m,cp in LOTS+[('eldora','Eldora',0,''),('monarch','Monarch Mountain',0,''),('crestedbutte','Crested Butte Mountain Resort',0,'')])
T.append('<section class="panel"><h3>Live congestion</h3><p class="note xm">Google does not offer its live traffic to a page like this without a paid key, so these open Google Maps with current traffic and drive time. <a href="https://www.google.com/maps/@39.70,-105.72,10z/data=!5m1!1e1">I-70 corridor traffic map</a> · <a href="https://maps.cotrip.org/">COtrip road conditions and closures</a> · <a href="https://goi70.com/travel/">GoI70 forecast</a></p><ul class="glinks">'+links+'</ul></section>')
json.dump(dict(cams=cams,ncams=len(out),traffic=''.join(T)),open('data/extras.json','w'))
print('extras:',len(out),'stake cams;',len(G),'GoI70 lines in date,',sum(1 for x in days if x['src']=='Estimate'),'estimated')
