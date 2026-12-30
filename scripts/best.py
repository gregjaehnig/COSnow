"""Rank open resorts for today and tomorrow from fresh snow, snow in the forecast, open terrain, wind and sky."""
import json,html,math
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
def score(k,w,i):
    rr=w.get('rr') or {}; fd=w['fd']; e=est(w,k); h=[x.get('s') or 0 for x in w['hd']]; d=fd[i]
    # snow already on the ground when lifts open: the prior 24 hours count in full, older days fade
    past=h[::-1]+[0,0] if i==0 else [e[0]]+h[::-1]
    fresh=past[0]+.5*past[1]+.25*past[2]; during=e[i]
    st=S.get(k); runs=sum(t['open'] for t in st['trails']) if st and st.get('trails') else rr.get('runs_open')
    pct=rr.get('percent_open')
    mx=mix(k)
    terr=min(1,math.sqrt(mx['wft']/FULL)) if mx else .6*max(min(1,math.sqrt((runs or 0)/50)),pct or 0)
    g=d.get('gust') if d.get('gust') is not None else d.get('wind'); cl=d.get('cloud')
    wind=1 if g is None or g<=25 else max(0,(50-g)/25)
    sky=1-cl if cl is not None else .5
    pts=dict(fresh=40*min(1,fresh/10),during=15*min(1,during/6),terr=20*terr,wind=15*wind-(20 if g is not None and g>=50 else 0),sky=10*sky)
    chips=[]
    if past[0]>=1: chips.append(('snow',f'{past[0]:.0f}″ {"in the last 24 hours" if i==0 else "expected by morning"}'))
    elif fresh>=1: chips.append(('snow',f'{past[1]:.0f}″ the day before'))
    else: chips.append(('',"no fresh snow"))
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
for i in (0,1):
    rows=[]
    for k,w in W.items():
        if (w.get('rr') or {}).get('status_id')!=1 or len(w['fd'])<2: continue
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
    days.append(dict(label=lab,html=''.join(li)))
json.dump(days,open('data/best.json','w')); json.dump(tops,open('data/best_top.json','w')); print('best bet:',[(d['label'],d['html'].count('<li')) for d in days])
