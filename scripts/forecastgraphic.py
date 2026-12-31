"""Infographic for the Research tab: do the snow forecasts run high or low? Rebuilt from history/ on every refresh,
one view per ski season (September to August), so it keeps growing through this season and the ones after.

Reads the same logs as scorecard.py and compares snow forecast to fall on day D with the report dated D+1
(a resort's morning report covers the 24 hours before it). Writes data/forecast_graphic.html."""
import os,sys,html,json,datetime,zoneinfo,collections
sys.path.insert(0,'scripts'); import snowfx
TZ=zoneinfo.ZoneInfo('America/Denver'); TODAY=datetime.datetime.now(TZ).date(); esc=html.escape
H=os.environ.get('HISTORY_DIR','history'); SHIFT=1; day=datetime.timedelta(days=1)
def rows(f):
    p=os.path.join(H,f)
    return [l.rstrip('\n').split(',') for l in open(p)][1:] if os.path.exists(p) else []
dt=lambda s:datetime.date(2000+int(s[:2]),int(s[2:4]),int(s[4:6]))
season=lambda d:d.year if d.month>=9 else d.year-1
M={}
for r in rows('snow.csv'):
    try:
        if len(r)>2 and r[2]!='': M[(r[1],dt(r[0]))]=float(r[2])
    except ValueError: pass
SRC=[('PAGE','This page'),('NWS','Weather Service'),('GFS','GFS model'),('ECMWF','ECMWF model'),('EST','OpenSnow by day'),('OpenSnow','OpenSnow')]
NOTE={'PAGE':'average of the next four','EST':'5-day totals, split up','OpenSnow':'5-day totals','GFS':'American model','ECMWF':'European model'}
P=collections.defaultdict(list)   # (source, lead in days) -> [(resort, target day, forecast, reported)]
def add(src,k,d0,vals):
    for n,f in enumerate(vals):
        d=d0+day*n; m=M.get((k,d+day*SHIFT))
        if m is not None and d+day*SHIFT<TODAY: P[(src,n)].append((k,d,f,m))
for r in rows('forecast_nws.csv'):
    try: add('NWS',r[1],dt(r[2]),[float(x) for x in r[3].split()])
    except Exception: pass
for r in rows('forecast_om.csv'):
    try: add(r[2],r[1],dt(r[3]),snowfx.models_snow(dt(r[0]),r[1],dt(r[3]),[float(x) for x in r[4].split()],H))
    except Exception: pass
for r in rows('forecast_est.csv'):
    try: add('EST',r[1],dt(r[2]),[float(x) for x in r[3].split()])
    except Exception: pass
for (iss,k),src in snowfx.logged(H).items():   # the page's average, worked out from the same logs
    if len(src)<3: continue
    for n in range(16):
        m=M.get((k,iss+day*(n+SHIFT))); a=snowfx.average(src,iss+day*n)
        if a and m is not None and iss+day*(n+SHIFT)<TODAY: P[('PAGE',n)].append((k,iss+day*n,a[0],m))
OS=collections.defaultdict(list)   # OpenSnow 5-day blocks: (block 0,1,2) -> [(resort, first day, forecast, reported)]
for r in rows('forecast.csv'):
    try: k,d0=r[1],dt(r[2])
    except Exception: continue
    for j in range(3):
        try: f=float(r[3+3*j])
        except (ValueError,IndexError): continue
        ds=[d0+day*(5*j+i+SHIFT) for i in range(5)]
        if ds[-1]<TODAY and all((k,d) in M for d in ds): OS[j].append((k,d0+day*5*j,f,sum(M[(k,d)] for d in ds)))
def stats(S):
    """bias as a fraction (None when there is too little snow to judge), typical miss on snowy days, count."""
    sf=sum(x[2] for x in S); sm=sum(x[3] for x in S)
    b=None if sf+sm<8 else (1.0 if sm<=0 else (sf-sm)/sm)
    snowy=[x for x in S if max(x[2],x[3])>=1]
    return b,(sum(abs(x[2]-x[3]) for x in snowy)/len(snowy) if snowy else None),len(S),sf,sm
LEADS=[('0',[0]),('1',[1]),('2',[2]),('3',[3]),('4–5',[4,5]),('6–7',[6,7]),('8–10',[8,9,10]),('11–15',[11,12,13,14,15])]   # days ahead
pct=lambda b:'about right' if abs(b)<.1 else f'{abs(b)*100:.0f}% {"high" if b>0 else "low"}'
def word(b): return '–' if b is None else pct(b)
def sea_label(y): return f'{y}–{str(y+1)[2:]}'
def bar(b,scale=.6):
    """A diverging bar from the middle: to the right when the forecast ran high, to the left when it ran low."""
    if b is None: return '<span class="fgbar"><i class="mid"></i></span>'
    w=min(abs(b),scale)/scale*50; w=max(w,1.5)
    return f'<span class="fgbar"><i class="mid"></i><i class="{"fhi" if b>0 else "flo"}" style="{"left:50%" if b>0 else f"left:{50-w:.1f}%"};width:{w:.1f}%"></i>{"<em class=off>›</em>" if abs(b)>scale else ""}</span>'
def view(y):
    inS=lambda S:[x for x in S if season(x[1])==y]
    have=[(s,n) for s,n in SRC if (s=='OpenSnow' and inS(OS[0])) or any(inS(P[(s,l)]) for l in range(16))]
    if not have: return None
    alld=[x[1] for s,_ in have for S in ([OS[0]] if s=='OpenSnow' else [P[(s,l)] for l in range(16)]) for x in inS(S)]
    d0,d1=min(alld),max(alld)
    out=[f'<div class="fgv" data-season="{y}">']
    # 1. headline: the next 1 to 3 days
    rowsH=[]
    for s,n in have:
        S=inS(OS[0]) if s=='OpenSnow' else [x for l in (1,2,3) for x in inS(P[(s,l)])]
        b,miss,cnt,sf,sm=stats(S)
        tip=f'{n}: forecast {sf:.0f}″, reported {sm:.0f}″ over {cnt} resort-{"weeks" if s=="OpenSnow" else "days"}'+(f'; typical miss {miss:.1f}″ on snowy days' if miss else '')
        rowsH.append(f'<div class="fgr" data-tip="{esc(tip)}"><div class="fgn"><b>{esc(n)}</b>{f"<small>{esc(NOTE[s])}</small>" if s in NOTE else ""}</div>{bar(b)}<div class="fgw"><b class="{"" if b is None else ("fhi" if b>0 else "flo")}">{esc(word(b))}</b>{f"<small>±{miss:.1f}″<span class=lg> typical</span> miss</small>" if miss is not None and b is not None else "<small>too little snow yet</small>" if b is None else ""}</div></div>')
    out.append('<div class="fgh"><div class="fgk"><span><span class="lg">← promised less than fell</span><span class="sh">← less</span></span><span><span class="lg">promised more →</span><span class="sh">more →</span></span></div>'+''.join(rowsH)+'</div>')
    out.append('<p class="fgs">Forecasts for the next 1 to 3 days (OpenSnow: the next 5), every resort, compared with the snow each resort then reported. The two models give water; it is turned into snow at a ratio that follows the weather (the Weather Service\'s for that resort and day, or one by cloud temperature and wind from 23 winters of snowfalls), about 13.6 to 1 on average. This page has shown the average since December 31, 2026; earlier days are worked out from the same saved forecasts.</p>')
    # 2. by lead time: small multiples, one per daily forecaster
    W,Hh,L,R,T,B=300,120,34,8,10,22; sc=.8
    yv=lambda b:T+(Hh-T-B)/2*(1-max(-sc,min(sc,b))/sc)
    mult=[]
    for s,n in have:
        if s=='OpenSnow':
            pts=[(lab,stats(inS(OS[j]))) for j,lab in enumerate(('1–5','6–10','11–15'))]
        else:
            pts=[(lab,stats([x for l in ls for x in inS(P[(s,l)])])) for lab,ls in LEADS]
        pts=[(lab,st) for lab,st in pts if st[2]]
        if not pts: continue
        xs=[L+(W-L-R)*(i+.5)/len(pts) for i in range(len(pts))]
        g=[f'<svg viewBox="0 0 {W} {Hh}" class="fgm" role="img" aria-label="{esc(n)}: how high or low the forecast ran by how far ahead it was made">']
        g.append(f'<path class="z" d="M{L},{yv(0):.0f} H{W-R}"/>')
        for v,t in ((.5,'+50%'),(-.5,'−50%')): g.append(f'<path class="gl" d="M{L},{yv(v):.0f} H{W-R}"/><text class="ax" x="{L-4}" y="{yv(v)+3:.0f}">{t}</text>')
        g.append(f'<text class="ax" x="{L-4}" y="{yv(0)+3:.0f}">0</text>')
        line=[(x,yv(st[0])) for x,(lab,st) in zip(xs,pts) if st[0] is not None]
        if len(line)>1: g.append('<path class="ln" d="M'+' L'.join(f'{x:.0f},{yy:.0f}' for x,yy in line)+'"/>')
        for x,(lab,st) in zip(xs,pts):
            b,miss,cnt,sf,sm=st
            g.append(f'<text class="lx" x="{x:.0f}" y="{Hh-6}">{esc(lab)}</text>')
            if b is None: continue
            tip=f'{n}, {lab} {"days" if s!="OpenSnow" else "days"} ahead: ran {word(b)} (forecast {sf:.0f}″, reported {sm:.0f}″, {cnt} checks)'
            g.append(f'<g data-tip="{esc(tip)}"><rect class="hitb" x="{x-14:.0f}" y="{T}" width="28" height="{Hh-T-B}"/><circle class="{"fhi" if b>0 else "flo"}" cx="{x:.0f}" cy="{yv(b):.0f}" r="4.5"/></g>')
        g.append(f'<text class="lx" x="{W-R}" y="{Hh-6}" style="text-anchor:end;display:none"></text>')
        g.append('</svg>')
        mult.append(f'<figure class="fgc"><figcaption>{esc(n)}</figcaption>{"".join(g)}</figure>')
    out.append('<h4 class="fgt">Further ahead</h4><p class="fgs">How high or low each forecast ran, by how many days ahead it was made. Dots above the line: promised more than fell.</p><div class="fgg">'+''.join(mult)+'</div>')
    # 3. the season so far: snow promised the day before vs reported, all resorts together
    cum=[]
    for s,n in have:
        if s=='OpenSnow': continue
        S=inS(P[(s,1)])
        if not S: continue
        byd=collections.defaultdict(lambda:[0.0,0.0])
        for k,d,f,m in S: byd[d][0]+=f; byd[d][1]+=m
        ds=sorted(byd); a=b=0; ser=[]
        for d in ds: a+=byd[d][0]; b+=byd[d][1]; ser.append((d,a,b))
        top=max(max(x[1],x[2]) for x in ser) or 1
        span=max((ds[-1]-ds[0]).days,1)
        X=lambda d:L+(W-L-R)*(d-ds[0]).days/span; Y=lambda v:T+(Hh-T-B)*(1-v/top)
        g=[f'<svg viewBox="0 0 {W} {Hh}" class="fgm" role="img" aria-label="{esc(n)}: snow forecast the day before and snow reported, added up over the season">']
        g.append(f'<path class="z" d="M{L},{Y(0):.0f} H{W-R}"/><text class="ax" x="{L-4}" y="{Y(top)+3:.0f}">{top:.0f}″</text><text class="ax" x="{L-4}" y="{Y(0)+3:.0f}">0</text>')
        g.append(f'<text class="lx" x="{L}" y="{Hh-6}" style="text-anchor:start">{ds[0].strftime("%b %-d")}</text><text class="lx" x="{W-R}" y="{Hh-6}" style="text-anchor:end">{ds[-1].strftime("%b %-d")}</text>')
        g.append('<path class="rp" d="M'+' L'.join(f'{X(d):.0f},{Y(v):.0f}' for d,_,v in ser)+'"/>')
        g.append('<path class="fc2" d="M'+' L'.join(f'{X(d):.0f},{Y(v):.0f}' for d,v,_ in ser)+'"/>')
        for d,fa,ma in ser[::max(1,len(ser)//12)]+[ser[-1]]:
            g.append(f'<rect class="hitb" x="{X(d)-6:.0f}" y="{T}" width="12" height="{Hh-T-B}" data-tip="{esc(f"{n}, through {d:%b %-d}: forecast {fa:.0f}″, reported {ma:.0f}″ (all resorts)")}"/>')
        fa,ma=ser[-1][1],ser[-1][2]
        g.append('</svg>')
        cum.append(f'<figure class="fgc"><figcaption>{esc(n)} <span>{fa:.0f}″ forecast · {ma:.0f}″ reported</span></figcaption>{"".join(g)}</figure>')
    if cum:
        out.append('<h4 class="fgt">The season so far</h4><p class="fgs"><i class="sw2 rp"></i>reported <i class="sw2 fc2"></i>forecast the day before, added up over every resort. Where the lines part is where a storm was over- or under-called.</p><div class="fgg">'+''.join(cum)+'</div>')
    out.append(f'<p class="fgs">{d0:%B %-d} to {d1:%B %-d}. Updated with each refresh.</p></div>')
    return '\n'.join(out)
seasons=sorted({season(x[1]) for S in list(P.values())+list(OS.values()) for x in S})
views=[(y,view(y)) for y in seasons]; views=[(y,v) for y,v in views if v]
out=['<section class="fg"><h3>Do the forecasts run high or low?</h3>']
if not views:
    out.append('<p class="fgs">Collecting: the first results appear a couple of days after the first logged forecasts.</p>')
else:
    if len(views)>1: out.append('<div class="picker fgsea" role="group" aria-label="Season">'+''.join(f'<button type="button" data-sea="{y}" aria-pressed="{"true" if y==views[-1][0] else "false"}">{sea_label(y)}</button>' for y,_ in views)+'</div>')
    else: out.append(f'<p class="fgs"><b>{sea_label(views[0][0])} season</b></p>')
    out+= [v.replace('class="fgv"',f'class="fgv"{"" if y==views[-1][0] else " hidden"}',1) for y,v in views]
out.append('</section>')
os.makedirs('data',exist_ok=True); open('data/forecast_graphic.html','w').write('\n'.join(out))
print('forecast graphic:',[sea_label(y) for y,_ in views],{s:sum(len(P[(s,l)]) for l in range(16)) for s,_ in SRC if s!='OpenSnow'},'OpenSnow blocks',len(OS[0]))
