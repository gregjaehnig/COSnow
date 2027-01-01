"""Small daily logs kept in history/ so later seasons can be compared with this one. Nothing here is shown on the page yet.

snow.csv          one row per resort per day: reported new snow, base, season total, lifts and runs open
forecast.csv      each morning's forecast per resort (5-day block totals with range, and a snow flag and precip chance per day)
traffic_pred.csv  each morning's I-70 outlook for the next seven days (level, source, build and ease times)
best.csv          each morning's top three "best bet" resorts for today and the nine days after
incidents.csv     I-70 and ski-road incidents, closures and traction/chain law periods, written when each one ends"""
import os,json,re,datetime,zoneinfo
TZ=zoneinfo.ZoneInfo('America/Denver'); NOW=datetime.datetime.now(TZ); TODAY=NOW.date()
ymd=lambda d:d.strftime('%y%m%d')
def load(p,default=None):
    try: return json.load(open(p))
    except Exception: return default
def lines(p): return [l.rstrip('\n') for l in open(p)] if os.path.exists(p) else []
def start(p,head):
    if not os.path.exists(p): open(p,'w').write(head+'\n')
def done_today(p):
    l=lines(p); return bool(l) and l[-1].startswith(ymd(TODAY)+',')
def date_of(label):
    """'Sat 5' -> the date near today with that weekday and day of the month."""
    for n in sorted(range(-25,26),key=abs):
        d=TODAY+datetime.timedelta(days=n)
        if d.strftime('%a ')+str(d.day)==label: return d
num=lambda v:'' if v is None else (f'{v:g}' if isinstance(v,(int,float)) else str(v))
MORNING=NOW.hour>=5   # the once-a-day logs wait for the morning forecast and reports
W=load('data/weather.json',{})

# --- snow.csv: today's row is refreshed all day; the two days before are corrected if the report changed
P='history/snow.csv'; HEAD='date,resort,new_in,base_in,season_in,lifts_open,lifts_total,runs_open,runs_total,pct_open'
rows={}
for l in lines(P)[1:]:
    c=l.split(','); rows[(c[0],c[1])]=c
for k,w in W.items():
    rr=w.get('rr') or {}
    for i,e in enumerate((w.get('hd') or [])[-3:][::-1]):
        d=date_of(e.get('l',''))
        if not d or d>TODAY: continue
        key=(ymd(d),k); old=rows.get(key,[ymd(d),k]+['']*8)
        new=[ymd(d),k,num(e.get('s')),num(round(e['d']) if e.get('d') is not None else None)]+old[4:]
        if d==TODAY:
            pct=rr.get('percent_open')
            new=new[:4]+[num(w.get('season')),num(rr.get('lifts_open')),num(rr.get('lifts_total')),num(rr.get('runs_open')),num(rr.get('runs_total')),num(round(pct*100) if pct is not None else None)]
        rows[key]=new
if rows: open(P,'w').write(HEAD+'\n'+''.join(','.join(r)+'\n' for _,r in sorted(rows.items())))

# --- forecast.csv
P='history/forecast.csv'
if MORNING and W and not done_today(P):
    start(P,'issued,resort,first_day,d1_5,lo,hi,d6_10,lo,hi,d11_15,lo,hi,daily_flags(0 none 1 snow 2 big),daily_precip_pct')
    out=[]
    for k,w in sorted(W.items()):
        fd=(w.get('fd') or [])[:15]; d0=date_of(fd[0]['l']) if fd else None
        if not d0: continue
        b=[]
        for e in (w.get('fs') or [])[:3]: b+=[num(e.get('s')),num(e.get('lo')),num(e.get('hi'))]
        b+=['']*(9-len(b))
        flags=''.join('2' if (e.get('lv') or 0)>=102 else '1' if (e.get('lv') or 0)>=101 else '0' for e in fd)
        pops=' '.join('' if e.get('pop') is None else str(round(e['pop']*100)) for e in fd)
        out.append(','.join([ymd(TODAY),k,ymd(d0)]+b+[flags,pops]))
    open(P,'a').write(''.join(x+'\n' for x in out))

# --- forecast_est.csv: this page's own per-day split of the OpenSnow totals, with its low and high
P='history/forecast_est.csv'; E=load('data/est.json')
if MORNING and E and not done_today(P):
    start(P,'issued,resort,first_day,daily_est_in,daily_low_in,daily_high_in')
    f=lambda v:' '.join(num(x) for x in v)
    open(P,'a').write(''.join(','.join([ymd(TODAY),k,e['first'][2:].replace('-',''),f(e['est']),f(e['lo']),f(e['hi'])])+'\n' for k,e in sorted(E.items()) if e.get('first')))

# --- traffic_pred.csv
P='history/traffic_pred.csv'; T=load('data/traffic_days.json')
if MORNING and T and not done_today(P):
    start(P,'issued,target,dir,level(0-3),source,build_min,ease_min')
    open(P,'a').write(''.join(','.join([ymd(TODAY),x['date'][2:].replace('-',''),x['dir'],num(x.get('lv')),x.get('src') or '',num(x.get('build')),num(x.get('end'))])+'\n' for x in T))

# --- best.csv
P='history/best.csv'; B=load('data/best_top.json')
if MORNING and B and not done_today(P):
    start(P,'issued,for_day,first,score,second,score,third,score')
    for x in B:
        d=date_of(x['label'])
        if d: open(P,'a').write(','.join([ymd(TODAY),ymd(d)]+[str(v) for t in x['top'] for v in t])+'\n')

# --- incidents.csv: remember what is active; when something is gone for two refreshes in a row, write it with its end time
R=load('data/roads.json')
if R:   # no file means CDOT could not be read this time; leave everything as it is
    P='history/incidents.csv'; SF='history/incidents_open.json'; st=load(SF,{}); stamp=NOW.strftime('%y%m%d%H%M'); seen={}
    def add(i,road,x):
        if x.get('id') is None: return
        seen[str(x['id'])]=dict(road=road,dir=x.get('dir') or '',mp=x.get('mp'),type=x.get('type') or '',closed=1 if x.get('closed') else 0,msg=re.sub(r'[\s,]+',' ',x.get('msg') or '')[:160])
    def law(road,s):
        m=re.search(r'[^,]*(traction|chain)[^,]*',s.get('cond') or '',re.I)
        if m: seen['law'+s['id']]=dict(road=road,dir='',mp=round((s['a']+s['b'])/2,1),type='Chain law' if 'chain' in m.group(0).lower() else 'Traction law',closed=0,msg=re.sub(r'[\s,]+',' ',s['name']+': '+m.group(0).strip())[:160])
        if s.get('closed'): seen['cond'+s['id']]=dict(road=road,dir='',mp=round((s['a']+s['b'])/2,1),type='Road closed',closed=1,msg=re.sub(r'[\s,]+',' ',s['name']+': '+s['cond'])[:160])
    for x in R['i70']['incidents']+R['i70']['planned']: add(0,'I-70',x)
    for s in R['i70']['segs']: law('I-70',s)
    for o in R.get('others',[]):
        road=o['label'].split(':')[0]
        for x in o['incidents']: add(0,road,x)
        for s in o['segs']: law(road,s)
    for k,v in seen.items():
        if k in st: st[k].update(v,last=stamp,miss=0)
        else: st[k]=dict(v,start=stamp,last=stamp,miss=0)
    ended=[]
    for k in list(st):
        if k in seen: continue
        st[k]['miss']=st[k].get('miss',0)+1
        if st[k]['miss']>=2: ended.append(st.pop(k))
    if ended:
        start(P,'first_seen,last_seen,road,dir,mile,type,full_closure,message')
        open(P,'a').write(''.join(','.join([e['start'],e['last'],e['road'],e['dir'],num(e['mp']),e['type'],str(e['closed']),e['msg']])+'\n' for e in ended))
    json.dump(st,open(SF,'w'),indent=0)
print('histlog:',{f:len(lines('history/'+f)) for f in ('snow.csv','forecast.csv','forecast_est.csv','traffic_pred.csv','best.csv','incidents.csv')})
