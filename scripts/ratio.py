"""Research tab: how fluffy the coming snow should be, what sets that, and how the ratio forecast has done, storm by storm.

The snow ratio is inches of snow per inch of water. The forecast ones are logged each morning in history/snow_ratio.csv
(see snowfx.py). What really fell is measured from snow the resorts reported over water gained at the nearest SNOTEL station:
  * whole storms only, with a day either side for water: on single days station wobble is as large as the snow's water;
  * water is the mean of two instruments at each station, the snow pillow and the precipitation gauge.
December 2026, before ratios were logged, is worked out afterwards from the weather balloon (content/ratio_science.json).
Writes data/ratio.html."""
import os,sys,json,html,datetime,zoneinfo,collections
sys.path.insert(0,'scripts'); import snowfx
from passes import P as PASS
esc=html.escape; D=datetime.timedelta(1); TODAY=datetime.datetime.now(zoneinfo.ZoneInfo('America/Denver')).date()
H=os.environ.get('HISTORY_DIR','history')
def load(p,d):
    try: return json.load(open(p))
    except Exception: return d
SCI=load('content/ratio_science.json',{}); FL=load('data/fluff.json',{}); W=load('data/weather.json',{}); NOW=load(f'{H}/snotel_now.json',{})
ST=dict(winterpark=335,steamboat=709,arapahoebasin=505,keystone=505,loveland=602,vail=842,beavercreek=1040,copper=415,breckenridge=415,skicooper=485,eldora=564,
        crestedbutte=380,powderhorn=622,monarch=701,wolfcreekcolorado=874,purgatory=387)   # resorts with a station within six miles
U=snowfx.RATIO
def word(r): r=round(r); return 'dense' if r<11 else 'light' if r>=15 else 'average'
cls=lambda r:{'dense':'d','light':'l','average':'m'}[word(r)]
# ---------- storms: forecast ratio against measured
M={}
for l in open(f'{H}/snow.csv'):
    c=l.split(',')
    if len(c)>2 and c[0].isdigit() and c[2]!='': M[(c[1],snowfx.dt(c[0]))]=float(c[2])
WY=NOW.get('wy') or TODAY.year+(TODAY.month>=10); D0=datetime.date(WY-1,10,1)
def level(el,i,d):
    a=(NOW.get(el) or {}).get(str(i)) or []; n=(d-D0).days
    return a[n]/10 if 0<=n<len(a) and a[n] is not None else None
def gain(i,a,b):
    """Water gained from the end of day a to the end of day b: the mean of pillow and gauge, or whichever works."""
    v=[y-x for el in ('swe','prec') if None not in (x:=level(el,i,a),y:=level(el,i,b))]
    return sum(v)/len(v) if v else None
RT=snowfx.ratios(H); HC=SCI.get('hindcast',{})
def forecast(k,d):
    """(ratio, as logged?) for snow falling on day d: that morning's, else the day before's, else worked out from the balloon."""
    for i in (d,d-D):
        if d in RT.get((i,k),{}): return RT[(i,k)][d],True
    h=HC.get(str(d)); return (snowfx.by_cloud(*h),False) if h else (None,False)
def storms():
    days=sorted({d for _,d in M if d>=D0}); snow={d:(lambda v:sum(v)/len(v) if len(v)>=8 else 0)([M[(k,d)] for k in ST if (k,d) in M]) for d in days}
    runs=[]
    for d in days:
        if snow[d]<.5: continue
        if runs and (d-runs[-1][1]).days<=1: runs[-1][1]=d
        else: runs.append([d,d])
    last=max((D0+D*(len(a)-1) for a in (NOW.get('swe') or {}).values()),default=D0); out=[]
    for x,(a,b) in enumerate(runs):   # reports a..b cover snow that fell on days a-1..b-1; one more day either side for water, unless another storm has it
        if b>last or sum((k,a-D) in M for k in ST)<8: continue   # over, and the log was running before it began
        pre=2 if x and (a-runs[x-1][1]).days<=2 else 3; post=1 if x+1<len(runs) and (runs[x+1][0]-b).days<=2 else 0
        s=w=fn=fw=0; n=0; lg=True
        for k,i in ST.items():
            if any((k,a+D*j) not in M for j in range((b-a).days+1)): continue
            g=gain(i,a-pre*D,b-post*D)
            if g is None: continue
            n+=1; s+=sum(M[(k,a+D*j)] for j in range((b-a).days+1)); w+=g
            for j in range((b-a).days+1):
                r,l=forecast(k,a+D*(j-1)); x=M[(k,a+D*j)]
                if r and x>0: fn+=x; fw+=x/r; lg=lg and l
        if n>=6 and w>=2 and fw: out.append(dict(a=a-D,b=b-D,n=n,snow=s,water=w,got=s/w,fc=fn/fw,logged=lg))
    return out
S=storms()
# ---------- page
o=['<section class="fg rt"><h3>How fluffy will the snow be?</h3><p class="rsl">An inch of water can fall as 5 inches of cement or 25 inches of feathers. That <b>snow ratio</b> changes with every storm, so this page forecasts it instead of assuming the old rule of 10 to 1.</p>']
labs=[r[0] for r in next(iter(FL.values()),[])][:7]
if labs:
    strip=[]
    for i,l in enumerate(labs):
        v=[(r[i][1],r[i][2]) for r in FL.values() if len(r)>i and r[i][2]]; wet=[(x,q) for x,q in v if x>=1]
        q=sum(x*q for x,q in wet)/sum(x for x,_ in wet) if len(wet)>=3 else sum(q for _,q in v)/len(v) if v else None
        if q is None: continue
        on=len(wet)>=3; top=max((x for x,_ in v),default=0)
        tip=f'{l}: about {q:.0f}:1, {word(q)}; '+(f'{len(wet)} of {len(v)} resorts expect an inch or more, up to {top:.0f}″' if on else 'little snow expected')
        strip.append(f'<div class="rtd {cls(q) if on else "no"}" data-tip="{esc(tip)}"><span>{esc(l.split()[0])}<small>{esc(l.split()[-1])}</small></span><i style="height:{max(8,min(100,(q-6)/12*100)):.0f}%"></i><b>{q:.0f}</b></div>')
    o.append('<h4 class="fgt">The week ahead</h4><p class="fgs">Inches of snow per inch of water, averaged over the resorts. Faded days have little snow in the forecast.</p><div class="rtw">'+''.join(strip)+'</div><p class="rtk"><span><i class="d"></i>dense, under 11</span><span><i class="m"></i>average</span><span><i class="l"></i>light, 15 and up</span></p>')
    rows=''
    for k,r in sorted(FL.items(),key=lambda x:W.get(x[0],{}).get('name',x[0])):
        cells=''.join('<td class="rc no">·</td>' if not c[2] or c[1]<1 else f'<td class="rc {cls(c[2])}" title="{esc(c[0])}: about {c[1]:.0f}″ at {c[2]:.0f}:1">{c[2]:.0f}</td>' for c in r[:7])
        rows+=f'<tr data-pass="{PASS.get(k,"other")}"><th scope="row">{esc(W.get(k,{}).get("name",k))}</th>{cells}</tr>'
    o.append(f'<details class="fold"><summary><h4 class="rsh">By resort</h4></summary><div class="tw"><table class="rst rtt"><thead><tr><th>Resort</th>{"".join(f"<th class=rc>{esc(l.split()[0])}</th>" for l in labs)}</tr></thead><tbody>{rows}</tbody></table></div><p class="fgs">Shown on days with an inch or more in the forecast.</p></details>')
# what sets it
if SCI:
    def curve(pts,x0,x1,ticks,lab,tip):
        Wd,Hh,L,R,T,B=300,150,30,8,10,34; X=lambda v:L+(Wd-L-R)*(v-x0)/(x1-x0); Y=lambda r:T+(Hh-T-B)*(1-(r-6)/11)
        g=[f'<svg viewBox="0 0 {Wd} {Hh}" class="fgm" role="img" aria-label="{esc(lab)}: snow ratio">']
        for r in (8,12,16): g.append(f'<path class="gl" d="M{L},{Y(r):.0f} H{Wd-R}"/><text class="ax" x="{L-4}" y="{Y(r)+3:.0f}">{r}</text>')
        g.append('<path class="ln" d="M'+' L'.join(f'{X(x):.0f},{Y(r*U):.0f}' for x,r,_ in pts)+'"/>')
        for x,r,n in pts: g.append(f'<g data-tip="{esc(tip(x,r*U,n))}"><rect class="hitb" x="{X(x)-14:.0f}" y="{T}" width="28" height="{Hh-T-B}"/><circle class="flo" cx="{X(x):.0f}" cy="{Y(r*U):.0f}" r="{4.5 if n>=100 else 3}"/></g>')
        for v,t in ticks: g.append(f'<text class="lx" x="{X(v):.0f}" y="{Hh-20}">{t}</text>')
        return ''.join(g)+f'<text class="lx" x="{(L+Wd-R)/2:.0f}" y="{Hh-5}">{esc(lab)}</text></svg>'
    c2f=lambda c:c*9/5+32; E=SCI['explained']; N=sum(p[2] for p in SCI['cloud']); fin=round(E['cloud temperature and wind']); real=E['real']
    figs=[('Temperature in the clouds','the strongest signal',curve([[c2f(a),b,n] for a,b,n in SCI['cloud']],-32,16,[(-20,'−20°F'),(-5,'−5°'),(10,'10°')],'at 18,000 feet',lambda x,r,n:f'{x:.0f}°F at 18,000 feet: {r:.1f} to 1 ({n:,} snowfalls)')),
          ('Temperature at the ground','a weaker echo',curve(SCI['ground'],0,35,[(5,'5°F'),(17.5,'17°'),(30,'30°')],'at the station',lambda x,r,n:f'{x:.0f}°F at the ground: {r:.1f} to 1 ({n:,} snowfalls)')),
          ('Humidity in the clouds','almost flat',curve(SCI['humid'],0,100,[(10,'10%'),(50,'50%'),(90,'90%')],'at 18,000 feet',lambda x,r,n:f'{x:.0f}% humidity at 18,000 feet: {r:.1f} to 1 ({n:,} snowfalls)'))]
    o.append(f'<h4 class="fgt">What sets it: {N:,} snowfalls</h4><p class="fgs">Sixteen Colorado <a href="#snowpack">SNOTEL stations</a> have recorded water, snow depth and temperature every day for 23 winters. Set against the weather balloon that flies from Grand Junction twice a day, they show what makes snow fluffy.</p><div class="fgg">'+''.join(f'<figure class="fgc"><figcaption>{a} <span>{b}</span></figcaption>{c}</figure>' for a,b,c in figs)+'</div>')
    o.append('<p class="rsl">Snow is fluffiest when the clouds are near −16°F (−27°C) at 18,000 feet, which puts the air down near the peaks close to the 5°F that builds big lacy stars in the <b>Nakaya diagram</b> below. Warmer clouds grow smaller, denser crystals, and droplets freeze onto them as they fall. In bitter cold the crystals are tiny and pack tightly. Strong wind breaks the arms off.</p>'
             '<p class="rsl"><b>Why not humidity?</b> In Nakaya\'s laboratory it decided how lacy a crystal became. In a storm that is already snowing, the cloud is saturated almost by definition, so a balloon miles away finds little difference to work with.</p>')
    o.append(f'<h4 class="fgt">How much can be predicted?</h4><div class="rtb" role="img" aria-label="{fin}% of the swing from storm to storm is explained, {real-fin}% is real but unexplained, {100-real}% is measurement noise"><i class="a" style="width:{fin}%"><b>{fin}%</b></i><i class="b" style="width:{real-fin}%"><b>{real-fin}%</b></i><i class="c" style="width:{100-real}%"><b>{100-real}%</b></i></div><p class="rtk"><span><i class="a"></i>explained by cloud temperature and wind</span><span><i class="b"></i>real, not yet explained</span><span><i class="c"></i>noise in the instruments</span></p><p class="fgs">Share of the swing from storm to storm, tested on winters the formula had not seen. Ground temperature alone explains {E["ground temperature"]:.0f}%. Adding humidity, or letting machine learning use everything, did no better.</p>')
# the check
o.append('<h4 class="fgt">Does the ratio forecast run high or low?</h4>')
if S:
    got=sum(s['snow'] for s in S)/sum(s['water'] for s in S)
    def err(f): b=sum(f(s)*s['water'] for s in S)/sum(s['snow'] for s in S)-1; return b,sum(abs(f(s)-s['got']) for s in S)/len(S)
    pc=lambda b:'about right' if abs(b)<.1 else f'{abs(b)*100:.0f}% {"high" if b>0 else "low"}'
    def bar(b,sc=.6):
        w=max(min(abs(b),sc)/sc*50,1.5); return f'<span class="fgbar"><i class="mid"></i><i class="{"fhi" if b>0 else "flo"}" style="{"left:50%" if b>0 else f"left:{50-w:.1f}%"};width:{w:.1f}%"></i></span>'
    o.append(f'<p class="fgs">This winter\'s {len(S)} storm{"s" if len(S)>1 else ""} came in at <b>{got:.0f} to 1</b>: snow the resorts reported for each inch of water at the nearest station.</p><div class="fgh">')
    for n,sm,f in (('This page','changes with the weather',lambda s:s['fc']),('Fixed 13.6','Colorado\'s average',lambda s:U),('The old rule','10 to 1, always',lambda s:10)):
        b,m=err(f); o.append(f'<div class="fgr" data-tip="{esc(f"{n}: {pc(b)} over {len(S)} storms; misses a storm by {m:.1f} on average")}"><div class="fgn"><b>{n}</b><small>{esc(sm)}</small></div>{bar(b)}<div class="fgw"><b class="{"fhi" if b>0 else "flo"}">{pc(b)}</b><small>±{m:.1f}<span class="lg"> typical</span> miss</small></div></div>')
    o.append('</div><h4 class="fgt">Storm by storm</h4><p class="rtk"><span><i class="f"></i>forecast</span><span><i class="g"></i>measured</span></p><div class="rts">')
    X=lambda r:max(0,min(100,(r-5)/20*100))
    for s in S[::-1]:
        dl=f'{s["a"]:%b %-d}'+('' if s['a']==s['b'] else f'–{s["b"]:%-d}' if s['a'].month==s['b'].month else f' – {s["b"]:%b %-d}'); a,b=sorted((X(s['fc']),X(s['got']))); df=s['fc']/s['got']-1
        tip=f'{dl}: forecast {s["fc"]:.1f} to 1{"" if s["logged"] else " (worked out afterwards from the weather balloon)"}, measured {s["got"]:.1f} to 1 from {s["snow"]:.0f}″ of snow and {s["water"]:.1f}″ of water at {s["n"]} resorts'
        o.append(f'<div class="rtr" data-tip="{esc(tip)}"><span>{dl}{"" if s["logged"] else "*"}</span><span class="rtl"><u style="left:{a:.0f}%;width:{b-a:.0f}%"></u><i class="f" style="left:{X(s["fc"]):.0f}%"></i><i class="g" style="left:{X(s["got"]):.0f}%"></i></span><b>{pc(df)}</b></div>')
    o.append('<div class="rtr ax"><span></span><span class="rtl"><em style="left:25%">10:1</em><em style="left:50%">15:1</em><em style="left:75%">20:1</em></span><b></b></div></div>')
    if any(not s['logged'] for s in S): o.append('<p class="fgs">* Before December 31, 2026 no ratio was saved, so these are worked out afterwards from the balloon readings of those days.</p>')
    o.append('<p class="fgs">A storm is added the day after it ends. A few storms prove little: station water is good to about a tenth of an inch, and wind can move snow off a stake or a pillow.</p>')
else: o.append('<p class="fgs">The first storm of the season will be scored the day after it ends.</p>')
o.append('</section>')
open('data/ratio.html','w').write('\n'.join(o))
print('ratio:',len(labs),'days ahead,',[f'{s["a"]:%b %-d}-{s["b"]:%-d} fc {s["fc"]:.1f} got {s["got"]:.1f} ({s["snow"]:.0f}/{s["water"]:.1f}, {s["n"]})' for s in S])
