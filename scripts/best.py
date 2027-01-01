"""Rank open resorts for the next ten days from fresh snow, snow in the forecast, open terrain, wind and sky.

Further out, forecasts tell one resort from another less and less. snowfx.trust() measures how much from the saved forecasts, and the
ranking believes only that share of each difference: the rest falls back to the average over the resorts. So distant days lean on
what is known, the open terrain, and their scores draw closer together. The inches shown are the forecast itself.
The same discount is used for wind and sky, which are not logged and so not measured."""
import sys,json,html,math
sys.path.insert(0,'scripts'); import snowfx
from passes import of,PL
esc=html.escape
W=json.load(open('data/weather.json')); S=json.load(open('data/status.json'))
import pickle
M=pickle.load(open('data/matched.pkl','rb'))
WT={'novice':1,'easy':1,'intermediate':2,'advanced':3,'expert':4,'freeride':5,'extreme':5}
GR={'novice':'green','easy':'green','intermediate':'blue','advanced':'black','expert':'double black','freeride':'double black','extreme':'double black'}
def elev(g):
    out=[]
    def walk(c):
        if c and isinstance(c[0],(int,float)):
            if len(c)>2: out.append(c[2])
        else:
            for x in c: walk(x)
    walk(g['coordinates']); return out
def mix(k):
    """Vertical feet of open, mapped runs by difficulty; harder terrain counts for more (green 1, blue 2, black 3, double black 4, extreme 5)."""
    m=M.get(k)
    if not m: return None
    v={}
    for r in m['runs']:
        if not r['open'] or r.get('raw') not in WT: continue
        z=elev(r['g'])
        if len(z)>1: v[r['raw']]=v.get(r['raw'],0)+(max(z)-min(z))*3.281
    if not v: return None
    tot=sum(v.values()); by={}
    for d,x in v.items(): by[GR[d]]=by.get(GR[d],0)+x
    return dict(ft=tot,wft=sum(x*WT[d] for d,x in v.items()),by=by)
try: SHOWN=json.load(open('data/show.json'))   # the snow tab's inches per day: the average of four forecasts (weather.py)
except Exception: SHOWN={}
def est(w,k=None):
    """Inches for each day ahead, as on the snow tab. Without them: OpenSnow's 5-day totals spread over the days it flags."""
    if len(SHOWN.get(k) or [])>1: return SHOWN[k]
    out=[]
    for j,blk in enumerate(w['fs'][:3]):
        ds=w['fd'][5*j:5*j+5]; wt=[3 if (d.get('lv') or 0)>=102 else 1 if (d.get('lv') or 0)>=101 else 0 for d in ds]; tot=sum(wt)
        out+=[(blk.get('s') or 0)*x/tot if tot else 0 for x in wt]
    return out
try: RANGE=json.load(open('data/show_range.json'))
except Exception: RANGE={}
DAYS=10; LINE,RAW,MORN=snowfx.trust()
lead=lambda i:max(0,i-1)   # the snow you ski in the morning mostly fell the day before
CONF=[LINE[lead(i)]/LINE[0] for i in range(DAYS)]   # 1 = as good as a forecast for the same day
OPEN={k:w for k,w in W.items() if (w.get('rr') or {}).get('status_id')==1 and len(w['fd'])>=2}
E={k:est(w,k) for k,w in OPEN.items()}
mean=lambda v:sum(v)/len(v) if v else 0
AVG=[mean([e[j] for e in E.values() if len(e)>j]) for j in range(15)]
def believed(k,j):
    """Forecast inches on day j for ranking: only the trusted share of its difference from the resorts' average."""
    e=E[k]; return AVG[j]+LINE[j]*(e[j]-AVG[j]) if len(e)>j else AVG[j]
def sky_wind(d):
    g=d.get('gust') if d.get('gust') is not None else d.get('wind'); cl=d.get('cloud')
    wind=1 if g is None or g<=25 else max(0,(50-g)/25)
    return 15*wind-(20 if g is not None and g>=50 else 0),10*(1-cl if cl is not None else .5),g,cl
SW=[[sky_wind(w['fd'][i])[:2] for w in OPEN.values() if len(w['fd'])>i] for i in range(DAYS)]
def score(k,w,i):
    rr=w.get('rr') or {}; fd=w['fd']; e=E[k]; h=[x.get('s') or 0 for x in w['hd']]; d=fd[i]
    # snow already on the ground when lifts open: the prior 24 hours count in full, older days fade
    back=lambda n,f:(f(n) if n>=0 else (h[n] if -n<=len(h) else 0))   # snow on day n: forecast ahead, reported behind
    past=[back(i-1,lambda n:e[n] if len(e)>n else 0),back(i-2,lambda n:e[n] if len(e)>n else 0),back(i-3,lambda n:e[n] if len(e)>n else 0)]
    fresh=sum(c*max(0,back(i-1-n,lambda x:believed(k,x))) for n,c in enumerate((1,.5,.25))); during=e[i] if len(e)>i else 0
    st=S.get(k); runs=sum(t['open'] for t in st['trails']) if st and st.get('trails') else rr.get('runs_open')
    pct=rr.get('percent_open')
    mx=mix(k)
    terr=min(1,math.sqrt(mx['wft']/FULL)) if mx else .6*max(min(1,math.sqrt((runs or 0)/50)),pct or 0)
    wp,sp,g,cl=sky_wind(d); c=CONF[i]; aw,as_=(mean([x[n] for x in SW[i]]) for n in (0,1)); wp=aw+c*(wp-aw); sp=as_+c*(sp-as_)
    pts=dict(fresh=40*min(1,fresh/10),during=15*min(1,max(0,believed(k,i))/6),terr=20*terr,wind=wp,sky=sp)
    chips=[]
    lo,hi=(RANGE[k][0][i-1],RANGE[k][1][i-1]) if i>1 and k in RANGE and len(RANGE[k][0])>=i else (0,0)
    if past[0]>=1: chips.append(('snow',f'{past[0]:.0f}″ in the last 24 hours' if i==0 else f'{past[0]:.0f}″ expected by morning' if i==1 else f'about {past[0]:.0f}″ the day before'+(f' ({lo:.0f} to {hi:.0f}″)' if hi>lo else '')))
    elif past[1]>=1: chips.append(('snow',f'{past[1]:.0f}″ {"the day before" if i==0 else "two days before" if i>1 else "yesterday"}'))
    if during>=1: chips.append(('snow',f'about {during:.0f}″ more during the day'))
    if g is not None: chips.append(('warn' if g>=50 else 'mid' if g>=35 else '',f'gusts {g:.0f} mph'+(' – lift hold risk' if g>=50 else '')))
    chips.append(('sun' if (cl is not None and cl<.3) else '',f'{d.get("cond") or "–"}, high {round(d["tmax"])}°' if d.get('tmax') is not None else (d.get('cond') or '–')))
    if mx:
        hard=sum(x for g,x in mx['by'].items() if g!='green')/mx['ft']; top=[g for g in('double black','black','blue','green') if mx['by'].get(g,0)/mx['ft']>=.1][0]
        chips.append(('terr' if hard>=.5 else '',f"{round(mx['ft']/100)*100:,} vertical ft open: "+', '.join(f"{round(100*mx['by'][g]/mx['ft'])}% {g}" for g in('green','blue','black','double black') if mx['by'].get(g,0)/mx['ft']>=.005)))
    else: chips.append(('',f'{runs} runs open' if runs else (f'{round(pct*100)}% open' if pct else 'open')))
    return sum(pts.values()),pts,chips
FULL=60000  # difficulty-weighted vertical feet that earns full terrain points
days=[];tops=[]
for i in range(DAYS):
    rows=[]
    for k,w in OPEN.items():
        if len(w['fd'])<=i: continue
        try: rows.append((k,w)+score(k,w,i))
        except Exception as ex: print('WARN best',k,ex)
    rows.sort(key=lambda r:-r[2]); lab=next(iter(W.values()))['fd'][i]['l']
    tops.append(dict(label=lab,top=[(k,round(max(0,sc))) for k,w,sc,pts,chips in rows[:3]]))
    li=[]
    for k,w,sc,pts,chips in rows:
        ps=of(k); sc=max(0,sc)
        seg=''.join(f'<i class="s-{n}" style="width:{max(0,v):.1f}%" data-tip="{t}: {max(0,v):.0f} of {m}"></i>' for n,v,t,m in(('fresh',pts['fresh'],'Fresh snow',40),('during',pts['during'],'Snow during the day',15),('terr',pts['terr'],'Open terrain',20),('wind',pts['wind'],'Calm wind',15),('sky',pts['sky'],'Clear sky',10)))
        href=f'#{k}' if k in S else '#weather'
        li.append(f'<li class="bb" data-pass="{ps}" data-name="{esc(w["name"])}"><div class="bbh"><h2><a href="{href}">{esc(w["name"])}</a></h2><span class="tag">{PL[ps]}</span><span class="bbs">{sc:.0f}</span></div><div class="bbbar" role="img" aria-label="Score {sc:.0f} of 100">{seg}</div><p class="chips">{"".join(f"<span class={chr(34)}chip {c}{chr(34)}>{esc(t)}</span>" for c,t in chips)}</p></li>')
    days.append(dict(label=lab,conf=round(100*LINE[lead(i)]) if i else 100,html=''.join(li)))
# ---------- how fast confidence fades, drawn from the saved forecasts
Wd,Hh,L,R,T,B=340,170,36,8,10,36; X=lambda d:L+(Wd-L-R)*(d-.5)/14; Y=lambda v:T+(Hh-T-B)*(1-max(0,min(1,v)))
g=[f'<svg viewBox="0 0 {Wd} {Hh}" class="fgm" role="img" aria-label="Confidence in the ranking by days ahead, falling from {100*LINE[0]:.0f}% tomorrow to near zero">']
for v in (0,.5,1): g.append(f'<path class="{"z" if not v else "gl"}" d="M{L},{Y(v):.0f} H{Wd-R}"/><text class="ax" x="{L-5}" y="{Y(v)+3:.0f}">{100*v:.0f}%</text>')
g.append('<path class="rp" d="M'+' L'.join(f'{X(q+1):.1f},{Y(LINE[q]):.1f}' for q in range(14))+'"/>')
for q in range(14):
    if RAW[q] is not None: g.append(f'<g data-tip="{q+1} day{"s" if q else ""} ahead: measured {max(0,100*RAW[q]):.0f}%, used {100*LINE[q]:.0f}%"><rect class="hitb" x="{X(q+1)-10:.0f}" y="{T}" width="20" height="{Hh-T-B}"/><circle class="flo" cx="{X(q+1):.1f}" cy="{Y(RAW[q]):.1f}" r="4"/></g>')
for d in (1,3,5,7,10,14): g.append(f'<text class="lx" x="{X(d):.0f}" y="{Hh-20}">{d}</text>')
g.append(f'<text class="lx" x="{(L+Wd-R)/2:.0f}" y="{Hh-5}">days ahead</text></svg>')
half=next((q+1 for q in range(15) if LINE[q]<.5*LINE[0]),None)
open('data/best_conf.html','w').write('<section class="fg bconf"><h3>How fast does confidence fade?</h3><p class="rsl">'+f'From <b>{100*LINE[0]:.0f}%</b> for tomorrow'+(f' to half that about <b>{half} days</b> out. ' if half else '. ')+'The snow forecast for one resort over another is most useful for the next three or four days. Past ten it is close to a guess, so the ranking stops there.</p>'+''.join(g)+f'<p class="fgs">Dots: how much of each forecast difference between resorts turned out real, measured over {MORN} mornings of saved forecasts. Line: what the ranking uses. For later days it believes only that share of the forecast, so known things like open terrain count for more and scores draw together. Updated daily; still a small sample.</p></section>')
json.dump(days,open('data/best.json','w')); json.dump(tops,open('data/best_top.json','w')); print('best bet:',[(d['label'],d['html'].count('<li'),d['conf'],t['top'][0] if t['top'] else None) for d,t in zip(days,tops)])
