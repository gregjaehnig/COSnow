import json,html,datetime,zoneinfo
esc=html.escape
W=json.load(open('data/weather.json'))
from passes import P,PL
MD=max([(e['s'] or 0) for w in W.values() for e in w['hd']]+[1])
def n(v): return '–' if v is None else (f'{v:g}' if isinstance(v,(int,float)) else str(v))
def deg(v): return '–' if v is None else f'{round(v)}°'
def bar(x,y,w,h,cls):
    r=min(3,h/2)
    return f'<path class="{cls}" d="M{x},{y+h} v{-(h-r):.0f} q0,{-r} {r},{-r} h{w-2*r} q{r},0 {r},{r} v{h-r:.0f}z"/>'
CW=26;BW=20;X0=6;CEN=124;TOP=40;BASE=96;H=BASE-TOP
XH=X0; XC=XH+15*CW+6; XF=XC+CEN+6; WIDTH=XF+15*CW+6
def daylab(x,l,bold=False):
    a,b=(l.split(' ')+[''])[:2]; wk=a[:1] in ('S',)
    return f'<text class="dl{" wk" if wk else ""}" x="{x}" y="110">{esc(a[:1])}</text><text class="dn{" wk" if wk else ""}" x="{x}" y="122">{esc(b)}</text>'
def bracket(x0,x1,title,val):
    m=(x0+x1)/2
    return f'<text class="bt" x="{m}" y="11">{esc(title)}</text><path class="br" d="M{x0+3},20 v8 M{x1-3},20 v8 M{x0+3},24 H{m-34} M{m+34},24 H{x1-3}"/><text class="bv" x="{m}" y="28">{esc(val)}</text>'
# What OpenSnow's two snow flags have meant on past days, in reported inches: used to split each 5-day total across its days.
_f={101:[],102:[]}
for _w in W.values():
    for _e in _w['hd']:
        if _e.get('lv') in _f and _e.get('s'): _f[_e['lv']].append(_e['s'])
SMALL=(sum(_f[101])/len(_f[101]) if _f[101] else 2.5); BIG=(sum(_f[102])/len(_f[102]) if _f[102] else 7); BIGMIN=min(_f[102]) if _f[102] else 6
import os,sys,datetime,zoneinfo
sys.path.insert(0,'scripts'); import snowfx
_TODAY=datetime.datetime.now(zoneinfo.ZoneInfo('America/Denver')).date()
def _models():
    """Latest logged daily snowfall from the free forecasts (Weather Service, GFS, ECMWF): resort -> list of {date: inches}."""
    out={}
    for f,cd,cv in (('history/forecast_nws.csv',2,3),('history/forecast_om.csv',3,4)):
        if not os.path.exists(f): continue
        latest={}
        for l in open(f):
            c=l.rstrip('\n').split(',')
            if len(c)<=cv or not c[0].isdigit(): continue
            latest[(c[1],c[2] if cv==4 else '')]=c   # later lines replace earlier ones
        for (k,_),c in latest.items():
            try:
                d0=datetime.date(2000+int(c[cd][:2]),int(c[cd][2:4]),int(c[cd][4:6])); v=[float(x) for x in c[cv].split()]
                if cv==4: v=snowfx.models_snow(snowfx.dt(c[0]),k,d0,v)
            except ValueError: continue
            if (_TODAY-datetime.date(2000+int(c[0][:2]),int(c[0][2:4]),int(c[0][4:6]))).days<=2: out.setdefault(k,[]).append({d0+datetime.timedelta(days=i):x for i,x in enumerate(v)})
    return out
MODELS=_models()
def _date(label):
    for n in sorted(range(-25,26),key=abs):
        d=_TODAY+datetime.timedelta(days=n)
        if d.strftime('%a ')+str(d.day)==label: return d
def _share(T,lv,wt,whole=True):
    """Share a block total T among its flagged days by weight, each kept inside what its flag has meant."""
    idx=[i for i,l in enumerate(lv) if l>=101]; x=[0.0]*len(lv)
    if T<=0 or not idx: return x
    lo={i:(BIGMIN if lv[i]>=102 else 1) for i in idx}; hi={i:(99 if lv[i]>=102 else BIGMIN-1) for i in idx}
    if not sum(lo.values())<=T<=sum(hi.values()): lo={i:0 for i in idx}; hi={i:99 for i in idx}   # total and flags disagree: plain shares
    free=set(idx); rem=T
    for _ in range(8):
        tot=sum(wt[i] for i in free)
        if not free or tot<=0: break
        moved=False
        for i in list(free):
            v=rem*wt[i]/tot
            if v<lo[i] or v>hi[i]: x[i]=min(max(v,lo[i]),hi[i]); free.discard(i); moved=True; break   # one at a time, then share out again
        rem=T-sum(x[i] for i in idx if i not in free)
        if not moved:
            for i in free: x[i]=rem*wt[i]/tot
            break
    if whole:   # whole inches that still add up to the block total
        base=[int(v) for v in x]; left=round(T)-sum(base)
        for i in sorted(idx,key=lambda i:x[i]-base[i],reverse=True)[:max(0,left)]: base[i]+=1
        x=[float(b) for b in base]
    return x
def perday(w,k=None):
    """Estimated inches for each forecast day, with a low and a high: (est, lo, hi), three lists.

    Each of OpenSnow's 5-day totals is shared among the days it flags for snow. The share follows the average of the free
    daily forecasts (Weather Service, GFS, ECMWF) for those days; without them, a bigger-day flag gets a bigger share and a
    likelier day a little more. Checked against OpenSnow's own daily numbers on one day in December 2026, the model shares
    halved the typical miss.

    The range answers two doubts at once. When: the share is worked out again from each forecast on its own, and the
    smallest and largest are kept. How much: those are then scaled by OpenSnow's own low and high for the 5-day total."""
    E=[];L=[];Hh=[]
    for j,blk in enumerate(w['fs'][:3]):
        ds=w['fd'][5*j:5*j+5]; T=blk.get('s') or 0; n=len(ds)
        lv=[d.get('lv') or 0 for d in ds]; idx=[i for i,l in enumerate(lv) if l>=101]
        if T<=0 or not idx: E+=[0.0]*n; L+=[0.0]*n; Hh+=[0.0]*n; continue
        wt={i:(BIG if lv[i]>=102 else SMALL)*(.6+.8*(ds[i].get('pop') or .5)) for i in idx}
        dts={i:_date(ds[i]['l']) for i in idx}; ms=[m for m in (MODELS.get(k) or []) if all(dts[i] in m for i in idx)]
        if ms: wt={i:sum(m[dts[i]] for m in ms)/len(ms)+.05 for i in idx}
        x=_share(T,lv,wt)
        alts=[_share(T,lv,{i:m[dts[i]]+.05 for i in idx},whole=False) for m in ms] if len(ms)>=2 else []
        flo=(blk['lo']/T) if blk.get('lo') is not None else 1; fhi=(blk['hi']/T) if blk.get('hi') is not None else 1
        for i in range(n):
            if i not in idx: L.append(0.0); Hh.append(0.0); continue
            vs=[a[i] for a in alts]+[x[i]]
            L.append(float(max(0,int(min(vs)*min(flo,1)+.001)))); Hh.append(float(-(-max(vs)*max(fhi,1)//1)))   # round the low down, the high up
        E+=x
    return E,L,Hh
EST={k:perday(w,k) for k,w in W.items()}
json.dump({k:dict(first=str(_date(W[k]['fd'][0]['l'])) if W[k]['fd'] else None,est=e[0],lo=e[1],hi=e[2]) for k,e in EST.items()},open('data/est.json','w'))   # logged each morning by histlog.py
def blend(w,k):
    """What the snow tab shows for each day ahead: the average of OpenSnow's totals split by day, the Weather Service, GFS and
    ECMWF, with the lowest and highest of them as the range. It misses by about a third less than the split alone did."""
    E=[];L=[];Hh=[]; sp=EST[k][0]; ms=MODELS.get(k) or []
    for i,e in enumerate(w['fd'][:15]):
        d=_date(e['l']); v=[sp[i] if i<len(sp) else 0]+[m[d] for m in ms if d in m]; a=sum(v)/len(v)
        E.append(float(int(a+.5)) if a>=.75 else (.3 if a>=.25 else 0.0)); L.append(float(int(min(v)))); Hh.append(float(-(-max(v)//1)))
    return E,L,Hh
SHOW={k:blend(w,k) for k,w in W.items()}
FLUFF={}   # each resort's snow ratio by day, from this morning's or the last logged set
for (_i,_k),_q in sorted(snowfx.ratios().items()):
    if (_TODAY-_i).days<=2: FLUFF[_k]=_q
json.dump({k:e[0] for k,e in SHOW.items()},open('data/show.json','w')); json.dump({k:e[1:] for k,e in SHOW.items()},open('data/show_range.json','w'))   # best.py ranks on the same inches the snow tab shows
# What this page forecast on the morning before each report: (resort, day the snow was to fall) -> (estimate, low, high),
# taken from the forecast issued that same morning.
PRED={}
if os.path.exists('history/forecast_est.csv'):
    for l in open('history/forecast_est.csv'):
        c=l.rstrip('\n').split(',')
        if len(c)<6 or not c[0].isdigit() or c[0]!=c[2]: continue   # only when the forecast starts on its issue day
        try: PRED[(c[1],datetime.date(2000+int(c[0][:2]),int(c[0][2:4]),int(c[0][4:6])))]=tuple(float(x.split()[0]) for x in c[3:6])
        except (ValueError,IndexError): pass
for (_iss,_k),_s in snowfx.logged().items():   # from the switch on, the average is what the page forecast
    _a=snowfx.average(_s,_iss) if _iss>=snowfx.AVERAGE_SINCE else None
    if _a: PRED[(_k,_iss)]=(float(int(_a[0]+.5)),float(int(_a[1])),float(-(-_a[2]//1)))
def fluff(w,k):
    """[day, inches shown, snow ratio] for each day ahead, for the Research tab; before a ratio is logged, from the day's temperature."""
    o=[]
    for i,e in enumerate(w['fd'][:15]):
        q=FLUFF.get(k,{}).get(_date(e['l'])); t=[x for x in (e.get('tmax'),e.get('tmin')) if x is not None]
        o.append([e['l'],SHOW[k][0][i],q or (round(snowfx.by_temp(sum(t)/len(t)),1) if t else None)])
    return o
json.dump({k:fluff(w,k) for k,w in W.items()},open('data/fluff.json','w'))
MD=max([MD]+[v for e in SHOW.values() for v in e[0]])   # one inch scale for past and forecast bars
rows=[]
for k,w in sorted(W.items(),key=lambda kv:-((kv[1]['fs'][0]['s'] if kv[1]['fs'] else 0) or 0)):
    ps=P.get(k,'other'); rr=w.get('rr') or {}; now=w['now']; hd=w['hd'][-15:]; fd=w['fd'][:15]
    s=[f'<svg viewBox="0 0 {WIDTH} 162" width="{WIDTH}" data-win="{XF+5*CW-(XH+10*CW)+8}" class="tl" role="img" aria-label="{esc(w["name"])}: daily snowfall for the past 15 days and the daily outlook for the next 15">']
    s.append(f'<path class="ax" d="M{XH},{BASE} H{XC-6} M{XF},{BASE} H{WIDTH-6}"/>')
    ht=['Prev 11–15 days','Prev 6–10 days','Prev 1–5 days']; ft=['OpenSnow 1–5 days','OpenSnow 6–10','OpenSnow 11–15']
    for i,e in enumerate(w['hs'][:3]): s.append(bracket(XH+i*5*CW,XH+(i+1)*5*CW,ht[i],f'{n(e["s"])}″'))
    for i,e in enumerate(w['fs'][:3]): s.append(bracket(XF+i*5*CW,XF+(i+1)*5*CW,ft[i],f'{n(e["s"])}″ ({n(e["lo"])}–{n(e["hi"])})'))
    for i,e in enumerate(hd):
        cx=XH+i*CW+CW/2; v=e['s'] or 0; h=H*min(v,MD)/MD
        dd=_date(e['l']); pr=PRED.get((k,dd-datetime.timedelta(days=1))) if dd else None   # a report covers the snow of the day before
        ph=max(H*min(pr[0],MD)/MD,3) if pr and pr[0]>0 else 0
        if v>0: s.append(bar(cx-BW/2,BASE-h,BW,max(h,3),'big' if e.get('lv')==102 else 'sn')); s.append(f'<text class="v" x="{cx}" y="{BASE-max(h,3,ph)-3:.0f}">{n(v)}″</text>')
        else: s.append(f'<path class="zero" d="M{cx-BW/2},{BASE-1.5} h{BW}"/>')
        s.append(daylab(cx,e['l']))
        ptip=''
        if pr:
            ptip=f'; the morning before, this page expected about {n(pr[0])}″'+(f' ({n(pr[1])} to {n(pr[2])}″)' if pr[2]>pr[1] else '')
            s.append(f'<text class="pf{"" if pr[0]>0 else " pf0"}" x="{cx}" y="134">{n(pr[0])}″</text>')   # what this page forecast, under the bar
            if pr[0]>0: s.append(f'<rect class="pred" x="{cx-BW/2-1.5}" y="{BASE-ph:.0f}" width="{BW+3}" height="{ph:.0f}" rx="3"/>')
        s.append(f'<rect class="hit" x="{cx-CW/2}" y="{TOP-8}" width="{CW}" height="92" data-tip="{esc(e["l"])}: {n(e["s"])}″ reported, {n(round(e["d"]) if e.get("d") is not None else None)}″ base{ptip}"/>')
    last=hd[-1] if hd else {}
    s.append(f'<rect class="cbox" x="{XC}" y="2" width="{CEN}" height="158" rx="6"/><text class="ct" x="{XC+CEN/2}" y="20">Last 24 hours</text><rect class="cin" x="{XC+12}" y="30" width="{CEN-24}" height="58" rx="5"/><text class="cv" x="{XC+CEN/2}" y="71">{n(last.get("s"))}″</text>')
    s.append(f'<text class="cs" x="{XC+CEN/2}" y="106">Base {n(round(last["d"]) if last.get("d") is not None else None)}″</text>')
    for yy,t in ((134,'High'),(145,'Low'),(156,'Precip chance')): s.append(f'<text class="rl" x="{XC+CEN-8}" y="{yy}">{t} ›</text>')
    s.append(f'<text class="rl lft" x="{XC+8}" y="134">‹ Forecast</text>')
    est,elo,ehi=SHOW[k]
    for i,e in enumerate(fd):
        cx=XF+i*CW+CW/2; lv=e.get('lv') or 0; v=est[i] if i<len(est) else 0
        if v>0:
            h=max(H*min(v,MD)/MD,5) if v>=1 else 3
            s.append(bar(cx-BW/2,BASE-h,BW,h,('big' if v>=BIGMIN else 'sn')+' fc'))
            top=BASE-h
            if v>=1 and ehi[i]>elo[i]:   # error bar: low to high
                y0=BASE-H*min(elo[i],MD)/MD; y1=BASE-H*min(ehi[i],MD)/MD; top=min(top,y1)
                s.append(f'<path class="eb" d="M{cx},{y0:.0f} V{y1:.0f} M{cx-4},{y0:.0f} h8'+(f' M{cx-4},{y1:.0f} h8' if ehi[i]<=MD else '')+'"/>')   # no cap where the range runs off the top
            if v>=1: s.append(f'<text class="v" x="{cx}" y="{top-3:.0f}">~{n(v)}″</text>')
        else: s.append(f'<path class="zero" d="M{cx-BW/2},{BASE-1.5} h{BW}"/>')
        s.append(daylab(cx,e['l']))
        pop=e.get('pop')
        s.append(f'<text class="tx" x="{cx}" y="134">{deg(e.get("tmax"))}</text><text class="tn" x="{cx}" y="145">{deg(e.get("tmin"))}</text><text class="tn" x="{cx}" y="156">{("%d%%"%round(pop*100)) if pop is not None else "–"}</text>')
        flag=(f'about {n(v)}″'+(f', forecasts from {n(elo[i])} to {n(ehi[i])}″' if ehi[i]>elo[i] else '')) if v>=1 else ('little or no snow'+(f', though one forecast has {n(ehi[i])}″' if ehi[i]>=2 else ''))
        q=FLUFF.get(k,{}).get(_date(e['l']))
        if v>=1 and q: flag+=f', {"light and fluffy" if q>=15 else "dense" if q<11 else "average weight"} ({q:.0f}:1)'
        tip=f'{e["l"]}: {flag}; {e.get("cond") or "–"}, high {deg(e.get("tmax"))}, low {deg(e.get("tmin"))}; precip {("%d%%"%round(pop*100)) if pop is not None else "–"}, wind to {n(round(e["wind"]) if e.get("wind") is not None else None)} mph'
        s.append(f'<rect class="hit" x="{cx-CW/2}" y="{TOP-8}" width="{CW}" height="126" data-tip="{esc(tip)}"/>')
    s.append('</svg>')
    bva=w.get('bva'); depth=last.get('d')
    stat=lambda a,b:f'<div><dt>{a}</dt><dd>{b}</dd></div>'
    stats=stat('Base',f'{round(depth)}″' if depth is not None else '–')+stat('Vs. average',f'{round(bva*100)}%' if bva is not None else '–')+stat('Season',f'{n(w.get("season"))}″')+stat('Now',f'{round(now["t"])}°F' if now.get('t') is not None else '–')
    rows.append(f'<article class="wx" data-pass="{ps}"><div class="wxtop"><div class="wxh"><h2>{esc(w["name"])}</h2><p class="meta"><span class="tag">{PL[ps]}</span><span>{esc(rr.get("status_display_detail") or "No report")}</span><span>{esc(now.get("cond") or "")}, wind {esc(now.get("dir") or "")} {round(now.get("wind") or 0)} mph, gusts {round(now.get("gust") or 0)}</span></p></div><dl class="wxs">{stats}</dl></div><div class="tlwrap">{"".join(s)}</div></article>')
open('data/weather_rows.html','w').write(''.join(rows))
u=max(w['updated'] for w in W.values() if w.get('updated'))
t=datetime.datetime.fromisoformat(u.replace('Z','+00:00')).astimezone(zoneinfo.ZoneInfo('America/Denver'))
open('data/forecast_label.txt','w').write(t.strftime('%A, %B %-d, %-I:%M %p %Z').replace('AM','am').replace('PM','pm'))
print(len(rows),'weather rows')
