"""Shared snow-forecast arithmetic: puts the four logged forecasts on the same footing and averages them.

Open-Meteo turns the GFS and ECMWF models' water into snow at a fixed 7 inches of snow per inch of water, far too wet for
Colorado, so their snow is worked out again here from the water with a ratio that follows the weather:

  1. the Weather Service's own ratio for that resort and day (its forecast snow over its forecast water), where it has one;
  2. otherwise a curve by the temperature and wind at cloud height (500 hPa, about 18,000 feet), measured from 6,100 snowfalls
     at 16 Colorado SNOTEL stations over 23 winters against the Grand Junction weather balloon;
  3. a weaker curve by temperature at the ground, when the cloud forecast cannot be had;
  4. RATIO for forecasts saved before the daily ratios were (January 2027).

RATIO is the usual value here. Two independent checks in December 2026 agreed on it: the Weather Service's forecasts for
these resorts averaged 13.6, and resorts reported 13 to 16 inches for each inch of water the nearest SNOTEL stations gained.
The stations give the shape of the curve, not its height: their sensors read low because new snow settles before midnight.
On winters the formula had not seen, ground temperature explained 5% of the storm-to-storm swing in the ratio and cloud
temperature with wind 13%; about 38% of the swing is sensor noise. Humidity at any height, the depth of moist air near -15 C
(Nakaya's star zone), storm size, month and machine learning on all of it added nothing.
The files in history/ keep the forecasts exactly as they were received; ratios used are in history/snow_ratio.csv."""
import os,math,datetime
RATIO=13.6; OPENMETEO=7.0
CURVE=[(0,.92),(10,1.06),(15,1.05),(20,1.0),(25,.92),(31,.78),(35,.55)]   # average temperature of the day (F) -> share of RATIO
def by_temp(f):
    if f<=CURVE[0][0]: return RATIO*CURVE[0][1]
    for (a,x),(b,y) in zip(CURVE,CURVE[1:]):
        if f<=b: return RATIO*(x+(y-x)*(f-a)/(b-a))
    return RATIO*CURVE[-1][1]
AVERAGE_SINCE=datetime.date(2026,12,31)   # the snow tab's "~" bars are the average of the four from this day; before, OpenSnow's totals split by day
day=datetime.timedelta(days=1)
dt=lambda s:datetime.date(2000+int(s[:2]),int(s[2:4]),int(s[4:6]))
CLOUD=[(-35,.96),(-32.5,.98),(-29.5,1.06),(-26.5,1.13),(-23.5,1.09),(-20.5,1.02),(-17.5,.86),(-14.5,.78),(-11.5,.6)]   # 500 hPa temperature (C) -> share of RATIO
def by_cloud(t,wind=20):
    """Ratio from the day's mean temperature (C) and wind (m/s) at 500 hPa: colder is fluffier down to about -27, wind packs it."""
    t=min(max(t,CLOUD[0][0]),CLOUD[-1][0])
    for (a,x),(b,y) in zip(CLOUD,CLOUD[1:]):
        if t<=b: return RATIO*(x+(y-x)*(t-a)/(b-a))*math.exp(-.0035*(min(max(wind,3),50)-20))
_R={}
def ratios(h='history'):
    """{(day issued, resort): {day: ratio}}"""
    if h not in _R:
        _R[h]={}; p=os.path.join(h,'snow_ratio.csv')
        for l in open(p) if os.path.exists(p) else []:
            r=l.rstrip('\n').split(',')
            if len(r)<4 or not r[0].isdigit(): continue
            _R[h][(dt(r[0]),r[1])]={dt(r[2])+day*i:float(x) for i,x in enumerate(r[3].split())}
    return _R[h]
def models_snow(iss,k,d0,vals,h='history'):
    """Snow for a GFS or ECMWF row: Open-Meteo's inches, taken back to water and turned into snow at each day's ratio."""
    q=ratios(h).get((iss,k),{})
    return [x/OPENMETEO*q.get(d0+day*i,RATIO) for i,x in enumerate(vals)]
def logged(h='history'):
    """{(day issued, resort): {source: {day: inches}}} for NWS, GFS, ECMWF and OS (OpenSnow's totals split by day)."""
    out={}
    for f,src,cd,cv in (('forecast_nws.csv','NWS',2,3),('forecast_om.csv',None,3,4),('forecast_est.csv','OS',2,3)):
        p=os.path.join(h,f)
        if not os.path.exists(p): continue
        for l in open(p):
            r=l.rstrip('\n').split(',')
            if len(r)<=cv or not r[0].isdigit(): continue
            try: d0=dt(r[cd]); v=[float(x) for x in r[cv].split()]
            except ValueError: continue
            if src is None: v=models_snow(dt(r[0]),r[1],d0,v,h)
            out.setdefault((dt(r[0]),r[1]),{})[src or r[2]]={d0+day*i:x for i,x in enumerate(v)}
    return out
def average(srcs,d):
    """(average, lowest, highest) of the forecasts that reach day d, or None when fewer than two do."""
    v=[s[d] for s in srcs.values() if d in s]
    return (sum(v)/len(v),min(v),max(v)) if len(v)>1 else None

TRUST=(.80,-.075)   # used until there is enough to measure: what three weeks of December 2026 gave
def trust(h='history'):
    """How far to believe the forecast differences between resorts, for snow falling 0, 1, 2... days after it is issued.

    For every day, take each resort's forecast and report against that day's average over the resorts; the slope of report on
    forecast is the share of a forecast difference that turned out real (1 perfect, 0 a guess). A straight line is fitted through
    the slopes so a few storms do not make one day look better than the day before it. Returns (line, measured slopes, mornings)."""
    M={}; p=os.path.join(h,'snow.csv')
    for l in open(p) if os.path.exists(p) else []:
        r=l.rstrip('\n').split(',')
        try: M[(r[1],dt(r[0]))]=float(r[2])
        except (ValueError,IndexError): pass
    by={}
    for (iss,k),s in logged(h).items():
        for q in range(15):
            a=average(s,iss+day*q); m=M.get((k,iss+day*(q+1)))
            if a and m is not None: by.setdefault((q,iss),[]).append((a[0],m))
    xy=[0.0]*15; xx=[0.0]*15; n=[0]*15
    for (q,_),v in by.items():
        if len(v)<10: continue
        f=sum(a for a,_ in v)/len(v); g=sum(b for _,b in v)/len(v); n[q]+=1
        xy[q]+=sum((a-f)*(b-g) for a,b in v); xx[q]+=sum((a-f)**2 for a,_ in v)
    raw=[xy[q]/xx[q] if xx[q] and n[q]>=8 else None for q in range(15)]; (a,b)=TRUST
    L=[q for q in range(11) if raw[q] is not None]
    if len(L)>=9:   # weighted by how much the forecasts differed, so quiet days count for little
        w=sum(xx[q] for q in L); mx=sum(xx[q]*q for q in L)/w; my=sum(xx[q]*raw[q] for q in L)/w
        b=sum(xx[q]*(q-mx)*(raw[q]-my) for q in L)/sum(xx[q]*(q-mx)**2 for q in L); a=my-b*mx
        if not (b<0 and .2<a<=1.2): a,b=TRUST
    return [max(0,min(1,a+b*q)) for q in range(15)],raw,max(n)
