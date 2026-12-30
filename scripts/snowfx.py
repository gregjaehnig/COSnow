"""Shared snow-forecast arithmetic: puts the four logged forecasts on the same footing and averages them.

Open-Meteo turns the GFS and ECMWF models' water into snow at a fixed 7 inches of snow per inch of water, which is far too
wet for Colorado. Two independent checks in December 2026 agree on about 13.6: the Weather Service's own forecasts for these
resorts (13.6), and the snow resorts reported against the water the nearest SNOTEL stations gained (13.7). So the models'
snow is scaled up by that ratio wherever it is read. The files in history/ keep the numbers exactly as they were received."""
import os,datetime
RATIO=13.6; OPENMETEO=7.0; K=RATIO/OPENMETEO
AVERAGE_SINCE=datetime.date(2026,12,31)   # the snow tab's "~" bars are the average of the four from this day; before, OpenSnow's totals split by day
day=datetime.timedelta(days=1)
dt=lambda s:datetime.date(2000+int(s[:2]),int(s[2:4]),int(s[4:6]))
def logged(h='history'):
    """{(day issued, resort): {source: {day: inches}}} for NWS, GFS, ECMWF and OS (OpenSnow's totals split by day)."""
    out={}
    for f,src,cd,cv,c in (('forecast_nws.csv','NWS',2,3,1),('forecast_om.csv',None,3,4,K),('forecast_est.csv','OS',2,3,1)):
        p=os.path.join(h,f)
        if not os.path.exists(p): continue
        for l in open(p):
            r=l.rstrip('\n').split(',')
            if len(r)<=cv or not r[0].isdigit(): continue
            try: d0=dt(r[cd]); v=[float(x)*c for x in r[cv].split()]
            except ValueError: continue
            out.setdefault((dt(r[0]),r[1]),{})[src or r[2]]={d0+day*i:x for i,x in enumerate(v)}
    return out
def average(srcs,d):
    """(average, lowest, highest) of the forecasts that reach day d, or None when fewer than two do."""
    v=[s[d] for s in srcs.values() if d in s]
    return (sum(v)/len(v),min(v),max(v)) if len(v)>1 else None
