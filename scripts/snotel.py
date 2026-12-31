"""Snowpack tab: this winter against every winter the SNOTEL stations have recorded.

SNOTEL is the USDA's network of automatic snow stations. The number used is snow water equivalent (SWE): the depth of water
in the snowpack. Unlike snow depth it does not shrink as snow settles, and the record goes back to about 1980.

  history/snotel/<id>.json   finished winters, inches x 10 for each day from October 1 (written once a year)
  history/snotel_now.json    this winter so far (one small request a day)
  data/snotel/<id>.json      what the page draws for each station; data/snowpack.html: the tab itself

A winter is named for the year it ends in. A day's value is the pack at the end of that day."""
import os,json,html,datetime,zoneinfo,urllib.request,statistics as st
TZ=zoneinfo.ZoneInfo('America/Denver'); NOW=datetime.datetime.now(TZ); TODAY=NOW.date(); esc=html.escape
WY=TODAY.year+(TODAY.month>=10); D=datetime.timedelta
ST=[ # station, name, feet, first winter, resorts, miles from the ski area
 (335,'Berthoud Summit',11300,1979,'Winter Park',5),(709,'Rabbit Ears',9390,1987,'Steamboat',6),(505,'Grizzly Peak',11110,1981,'A-Basin · Keystone',1),
 (602,'Loveland Basin',11410,1993,'Loveland',0),(842,'Vail Mountain',10290,1979,'Vail',1),(1040,'McCoy Park',9500,2003,'Beaver Creek',1),
 (415,'Copper Mountain',10500,1979,'Copper · Breckenridge',1),(485,'Fremont Pass',11310,1981,'Ski Cooper',6),(564,'Lake Eldora',9700,1979,'Eldora',0),
 (380,'Butte',10190,1981,'Crested Butte',0),(542,'Independence Pass',10570,1981,'Aspen · Snowmass',13),(622,'Mesa Lakes',10160,1987,'Powderhorn',5),
 (701,'Porphyry Creek',10790,1979,'Monarch',2),(874,'Wolf Creek Summit',10930,1987,'Wolf Creek',1),(713,'Red Mountain Pass',11060,1981,'Telluride · Silverton',7),
 (387,'Cascade #2',8990,1991,'Purgatory',3)]
AR='history/snotel'; NF='history/snotel_now.json'; LEN=288; STEP=3; END=273   # archive to July 15; draw to June 30, every third day
API='https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1/data'
def load(p,d):
    try: return json.load(open(p))
    except Exception: return d
def fetch(ids,a,b,el='WTEQ'):
    """{(station, element): {date: inches}}"""
    u=f"{API}?stationTriplets={','.join(f'{i}:CO:SNTL' for i in ids)}&elements={el}&duration=DAILY&beginDate={a}&endDate={b}"
    r=json.loads(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'ski-page-builder/1.0'}),timeout=100).read())
    return {(int(s['stationTriplet'].split(':')[0]),e['stationElement']['elementCode']):{v['date']:v['value'] for v in e['values'] if v.get('value') is not None} for s in r for e in s['data']}
start=lambda wy:datetime.date(wy-1,10,1)
def winter(vals,wy,n=LEN):
    return [None if (v:=vals.get(str(start(wy)+D(k)))) is None else round(v*10) for k in range(n)]
def archive():
    """Fill in finished winters that are missing: everything on a first run, one winter each October after that."""
    os.makedirs(AR,exist_ok=True)
    for i,_,_,first,_,_ in ST:
        p=f'{AR}/{i}.json'; a=load(p,{}); need=[y for y in range(first,WY) if str(y) not in a]
        if not need: continue
        v=fetch([i],start(need[0]),datetime.date(WY-1,7,31)).get((i,'WTEQ'),{})
        for y in need: a[str(y)]=winter(v,y)
        json.dump(a,open(p,'w'),separators=(',',':')); print('snotel: archived',i,len(need),'winters')
def current():
    c=load(NF,{})
    fresh=c.get('wy')==WY and 'prec' in c and c.get('last')==str(TODAY-D(1))
    tried=c.get('tried') and NOW-datetime.datetime.fromisoformat(c['tried'])<D(hours=4)
    if fresh or (tried and c.get('wy')==WY and 'prec' in c): return c
    r=fetch([s[0] for s in ST],start(WY),TODAY,'WTEQ,SNWD,PREC'); n=(TODAY-start(WY)).days+1
    swe={str(s[0]):winter(r.get((s[0],'WTEQ'),{}),WY,n) for s in ST}
    last=max((k for a in swe.values() for k,v in enumerate(a) if v is not None),default=0)
    dep={str(s[0]):(lambda d:d[max(d)] if d else None)(r.get((s[0],'SNWD'),{})) for s in ST}
    c=dict(wy=WY,last=str(start(WY)+D(last)),tried=NOW.isoformat(timespec='minutes'),swe={k:a[:last+1] for k,a in swe.items()},prec={str(s[0]):winter(r.get((s[0],'PREC'),{}),WY,n)[:last+1] for s in ST},depth=dep)   # prec: the precipitation gauge, a second measure of water for ratio.py
    json.dump(c,open(NF,'w'),separators=(',',':')); return c
def fill(a,gap=7):
    """Bridge sensor gaps of a week or less in a straight line."""
    a=list(a); i=0
    while i<len(a):
        if a[i] is None:
            j=i
            while j<len(a) and a[j] is None: j+=1
            if i and j<len(a) and j-i<=gap:
                for k in range(i,j): a[k]=a[i-1]+(a[j]-a[i-1])*(k-i+1)/(j-i+1)
            i=j
        else: i+=1
    return a
def ordinal(n): return f"{n}{'th' if 10<=n%100<=20 else {1:'st',2:'nd',3:'rd'}.get(n%10,'th')}"
def storms(a,wy):
    """Biggest three-day gains, November to April, leaving out jumps the sensor took back and single-reading catch-ups."""
    out=[]
    for n in range(28,min(len(a)-3,212)):
        w=a[n:n+4]
        if None in w: continue
        g=w[3]-w[0]; one=max(w[k+1]-w[k] for k in range(3)); later=[x for x in a[n+3:n+13] if x is not None]
        if g<12 or (one>30 and one>.9*g) or (later and min(later)-w[0]<.6*g): continue
        out.append((g,wy,n+1))
    keep=[]
    for s in sorted(out,reverse=True):
        if all(abs(s[2]-k[2])>5 for k in keep): keep.append(s)
    return keep[:3]
r2=lambda x,y:(lambda mx,my:(sum((a-mx)*(b-my) for a,b in zip(x,y))**2)/((sum((a-mx)**2 for a in x)*sum((b-my)**2 for b in y)) or 1))(st.mean(x),st.mean(y))
def station(s,cur):
    i,name,ft,first,res,mi=s
    A={int(y):fill(v) for y,v in load(f'{AR}/{i}.json',{}).items()}; now=fill(cur['swe'][str(i)])
    while now and now[-1] is None: now.pop()
    n=len(now)-1
    if n<30: return None
    end=n; n=min(n,211)   # from May on, compare as of April 30: after that it is only melting
    ok={y:a for y,a in A.items() if y<WY and a[n] is not None and sum(x is not None for x in a[150:240])>75}
    ys=sorted(ok); pk={y:max((x,-k) for k,x in enumerate(ok[y]) if x is not None and k>=60) for y in ys}; peak={y:pk[y][0] for y in ys}
    med=[(lambda v:round(st.median(v)) if len(v)>9 else None)([ok[y][k] for y in ys if ok[y][k] is not None]) for k in range(0,END+1,STEP)]
    m=st.median(ok[y][n] for y in ys); mp=st.median(peak.values()); lo=sum(ok[y][n]<now[n] for y in ys)+1; hi=sum(ok[y][n]>now[n] for y in ys)+1; N=len(ys)+1
    near=sorted(ys,key=lambda y:(abs(ok[y][n]-now[n]),-y))[:10]
    # chance of a powder day (half an inch of water, roughly 6 inches of snow) by week, November to April
    cal=[]
    for w in range(26):
        a0=31+7*w; hit=tot=0
        for y in ys:
            for k in range(a0-4,a0+11):   # each bar is a week, smoothed with four days either side
                x,z=ok[y][k-1],ok[y][k]
                if x is not None and z is not None: tot+=1; hit+=z-x>=5
        cal.append(round(100*hit/tot,1) if tot else None)
    S=sorted((x for y in ys for x in storms(ok[y],y)),reverse=True); mine=storms(now,WY)
    need=mp-now[n]; usual=mp-m; did=sum(peak[y]-ok[y][n]>=need for y in ys)   # water still needed for a typical finish
    lab=lambda t:dict(d=str(start(t[1])+D(t[2])),w=t[0]/10)
    return dict(id=i,name=name,ft=ft,res=res,mi=mi,wy=WY,date=str(start(WY)+D(n)),n=n,end=end,years=ys,step=STEP,
        s={y:[None if x is None else round(x) for x in ok[y][0:END+1:STEP]] for y in ys},now=[None if x is None else round(x) for x in now],med=med,
        peak={y:[round(pk[y][0]),-pk[y][1]] for y in ys},mp=round(mp),m=round(m,1),need=round(need),usual=round(usual),did=did,pct=round(100*now[n]/m) if m else None,lo=lo,hi=hi,N=N,near=near,
        ticks=[round(100*ok[y][n]/m) for y in ys] if m else [],r2=round(r2([ok[y][n] for y in ys],list(peak.values())),2),depth=cur['depth'].get(str(i)),
        cal=cal,storms=[lab(t) for t in S[:5]],mine=dict(lab(mine[0]),rank=sum(x[0]>mine[0][0] for x in S)+1) if mine else None)
def rank(x):
    return f'{"Lowest" if x["lo"]==1 else ordinal(x["lo"])+" lowest"} of {x["N"]}' if x['lo']<=x['hi'] else f'{"Highest" if x["hi"]==1 else ordinal(x["hi"])+" highest"} of {x["N"]}'
if __name__=='__main__':
    os.makedirs('data/snotel',exist_ok=True)
    try: archive()
    except Exception as e: print('WARN snotel archive',type(e).__name__,str(e)[:120])
    try: cur=current()
    except Exception as e: print('WARN snotel',type(e).__name__,str(e)[:120]); cur=load(NF,{})
    X=[x for s in ST if (x:=station(s,cur))] if cur.get('swe') else []
    out=['<div class="view" id="view-snowpack" hidden>']
    if not X: out.append('<div><h3>Snowpack</h3><p class="mnote">The comparison starts in November, once there is a snowpack to compare.</p></div></div>')
    else:
        for x in X: x['rank']=rank(x); json.dump(x,open(f'data/snotel/{x["id"]}.json','w'),separators=(',',':'))
        X.sort(key=lambda x:x['pct']); d=datetime.date.fromisoformat(max(x['date'] for x in X)); mid=round(st.median(x['pct'] for x in X)); ten=sum(x['lo']<=10 and x['lo']<=x['hi'] for x in X)
        px=lambda p:round(min(p,220)/220*300)
        out.append(f'<div><h3>Snowpack: this winter against every winter</h3><p class="mnote">Water held in the snow at {len(X)} automatic mountain stations, {d:%B %-d}. Half the stations are below {mid}% of typical; {ten} of {len(X)} are among their ten lowest starts on record.</p></div>')
        out.append('<section class="panel"><h3>Where each mountain stands</h3><div class="snk"><span><i class="tk"></i>each past winter on this date</span><span><i class="dt"></i>this winter</span><span><i class="ty"></i>typical</span></div><div class="sno">')
        for x in X:
            c='flo' if x['pct']>=100 else 'fhi'; p=px(x['pct'])
            out.append(f'<button type="button" class="snr" data-id="{x["id"]}"><span class="snn">{esc(x["res"])}</span><svg viewBox="0 0 300 20" preserveAspectRatio="none" aria-hidden="true"><path class="tk" d="{"".join(f"M{px(t)},4V16" for t in sorted(set(x["ticks"])))}"/><path class="ty" d="M{px(100)},0V20"/><path class="dt {c}" d="M{p},1V19"/></svg><span class="snp"><b>{x["pct"]}%</b><small>{x["rank"].split(" of ")[0]}<span class="lgo"> of {x["N"]}</span></small></span></button>')
        out.append(f'</div></section><section class="panel snd" id="snd" data-d="{cur["last"]}"><p class="mnote">Choose a mountain above.</p></section>')
        out.append(f'<p class="lede">SNOTEL stations are run by the USDA Natural Resources Conservation Service. Each measures the weight of the snow on it, given as inches of water; an inch of water is very roughly a foot of new Colorado snow. "Typical" is the middle winter of that station\'s own record on the same date, so it can differ from official percentages, which use 1991 to 2020. The station is near the ski area, not on every slope: distance and height are shown. Finish means the most water the pack held that winter. Powder-day odds count days that added half an inch of water or more. Storms are three-day gains; readings the sensor took back are left out. The similar-starts comparison is history, not a forecast.</p></div>')
    open('data/snowpack.html','w').write('\n'.join(out))
    print('snotel:',len(X),'stations through',cur.get('last'),'|',', '.join(f'{x["res"]} {x["pct"]}% ({x["rank"]})' for x in X))
