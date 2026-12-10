"""Forecast scorecard for the snow tab: how the logged forecasts compared with the snow the resorts then reported.

Reads history/forecast.csv (OpenSnow 5-day blocks), history/forecast_nws.csv (National Weather Service daily inches), history/forecast_om.csv (GFS and ECMWF daily inches) and
history/snow.csv (reported snow); writes data/scorecard.html.

A resort's report for a day is mostly the snow that fell in the 24 hours up to that morning, so snow forecast to fall on
day D is compared with the report dated D+1 (SHIFT)."""
import os,html,datetime,zoneinfo
SHIFT=1
TZ=zoneinfo.ZoneInfo('America/Denver'); TODAY=datetime.datetime.now(TZ).date(); esc=html.escape
H=os.environ.get('HISTORY_DIR','history')
def rows(f):
    p=os.path.join(H,f)
    return [l.rstrip('\n').split(',') for l in open(p)][1:] if os.path.exists(p) else []
dt=lambda s:datetime.date(2000+int(s[:2]),int(s[2:4]),int(s[4:6]))
day=datetime.timedelta(days=1)
M={(r[1],dt(r[0])):float(r[2]) for r in rows('snow.csv') if len(r)>2 and r[2]!=''}
def measured(k,d0,n):
    """Reported snow for snow falling on the n days from d0, or None until every report is in."""
    ds=[d0+day*(i+SHIFT) for i in range(n)]
    if ds[-1]>=TODAY or any((k,d) not in M for d in ds): return None
    return sum(M[(k,d)] for d in ds)
B={}   # (source, lead label) -> list of (resort, forecast, measured, in range or None)
LEADS=['Same day','1 day out','2 days out','3 days out','4–5 days out','6–7 days out','8–10 days out','11–15 days out']
DAILY=[('NWS','Weather Service','Weather Service'),('GFS','GFS (American model)','GFS'),('ECMWF','ECMWF (European model)','ECMWF')]
ORDER=[(s,l) for s,_,_ in DAILY for l in LEADS]+[('OpenSnow','1–5 days out'),('OpenSnow','6–10 days out'),('OpenSnow','11–15 days out')]
for r in rows('forecast.csv'):
    try: k,d0=r[1],dt(r[2])
    except Exception: continue
    for j,lab in enumerate(('1–5 days out','6–10 days out','11–15 days out')):
        try: f,lo,hi=float(r[3+3*j]),float(r[4+3*j]),float(r[5+3*j])
        except (ValueError,IndexError): continue
        m=measured(k,d0+day*5*j,5)
        if m is not None: B.setdefault(('OpenSnow',lab),[]).append((k,f,m,lo-.5<=m<=hi+.5))
def lead(n): return LEADS[n] if n<=3 else LEADS[4] if n<=5 else LEADS[5] if n<=7 else LEADS[6] if n<=10 else LEADS[7]
daily=[('NWS',r[1],r[2],r[3]) for r in rows('forecast_nws.csv') if len(r)>3]+[(r[2],r[1],r[3],r[4]) for r in rows('forecast_om.csv') if len(r)>4]
for src,k,d0,vals in daily:
    try: d0=dt(d0); vals=[float(x) for x in vals.split()]
    except Exception: continue
    for n,f in enumerate(vals):
        m=measured(k,d0+day*n,1)
        if m is not None: B.setdefault((src,lead(n)),[]).append((k,f,m,None))
def verdict(sf,sm):
    """(text, signed fraction or None)."""
    if sf+sm<8: return 'Too little snow yet to judge',None
    if sm<=0: return f'Forecast {sf:.0f}″, none reported',1.0
    b=(sf-sm)/sm
    return ('About right' if abs(b)<.1 else f'Ran {abs(b)*100:.0f}% {"high" if b>0 else "low"}'),b
def meter(b):
    if b is None: return ''
    w=max(4,min(.5,abs(b))*100)   # full scale at 50% off
    return f'<span class="mtr" aria-hidden="true"><i class="{"hi" if b>0 else "lo"}" style="{"left:50%" if b>0 else f"left:{50-w:.0f}%"};width:{w:.0f}%"></i></span>'
def line(src,lab,S):
    sf=sum(x[1] for x in S); sm=sum(x[2] for x in S); txt,b=verdict(sf,sm)
    snowy=[x for x in S if max(x[1],x[2])>=1]; miss=sum(abs(x[1]-x[2]) for x in snowy)/len(snowy) if snowy else None
    rng=[x[3] for x in S if x[3] is not None and max(x[1],x[2])>=1]
    return f'<tr><td>{lab}</td><td>{meter(b)}<b>{esc(txt)}</b></td><td class="n">{sf:.0f}″</td><td class="n">{sm:.0f}″</td><td class="n">{("±%.1f″"%miss) if miss is not None else "–"}</td><td class="n">{("%d%%"%round(100*sum(rng)/len(rng))) if rng else "–"}</td><td class="n">{len(S)}</td></tr>'
start=min([dt(r[0]) for r in rows('forecast.csv')+rows('forecast_nws.csv')+rows('forecast_om.csv')] or [TODAY])
since=start.strftime('%B ')+str(start.day)
out=['<section class="score"><h3>Do the forecasts run high or low?</h3>']
if not B:
    a=start+day*(SHIFT+1); b=start+day*(SHIFT+5); c=start+day*(SHIFT+15); f=lambda d:d.strftime('%B ')+str(d.day)
    out.append(f'<p class="lede keep">Every morning since {since} this page has saved each resort\'s forecast so it can be checked against the snow that is then reported. The first day-ahead results appear around {f(a)}, the first 5-day results around {f(b)} and the first 11 to 15-day results around {f(c)}.</p>')
else:
    out.append('<p class="mnote">Bar to the right: forecast promised more than fell. To the left: less. ± is the typical miss.</p>'); out.append(f'<p class="lede">Each morning\'s forecast for every resort, saved since {since}, against the snow the resorts then reported. A bar to the right means the forecast promised more than fell; to the left, less. The ± figure is the typical miss in inches on days when at least an inch was forecast or reported. The Weather Service looks a week ahead; the GFS and ECMWF model forecasts, from Open-Meteo, look about two weeks ahead. A few storms can swing these numbers, so read them loosely until the season is further along.</p>')
    def cell(S):
        if not S: return '<td class="dim">–</td>'
        sf=sum(x[1] for x in S); sm=sum(x[2] for x in S); txt,b=verdict(sf,sm)
        snowy=[x for x in S if max(x[1],x[2])>=1]; miss=sum(abs(x[1]-x[2]) for x in snowy)/len(snowy) if snowy else None
        short='Too early' if b is None else txt.replace('Ran ','')
        return f'<td title="Forecast {sf:.0f}″, reported {sm:.0f}″, {len(S)} checks">{meter(b)}<b>{esc(short)}</b>'+(f' <span class="dim">±{miss:.1f}″</span>' if miss is not None and b is not None else '')+'</td>'
    have=[d for d in DAILY if any((d[0],l) in B for l in LEADS)]
    if have:
        body=''.join(f'<tr><td>{l}</td>{"".join(cell(B.get((d[0],l))) for d in have)}</tr>' for l in LEADS if any((d[0],l) in B for d in have))
        out.append(f'<h4>Day by day</h4><div class="tfw"><table class="tf sg"><thead><tr><th>Forecast made</th>{"".join("<th>"+esc(d[1])+"</th>" for d in have)}</tr></thead><tbody>{body}</tbody></table></div>')
    ls=[line('OpenSnow',l,B[('OpenSnow',l)]) for s_,l in ORDER if s_=='OpenSnow' and (s_,l) in B]
    if ls: out.append(f'<h4>OpenSnow, 5-day totals</h4><div class="tfw"><table class="tf sc"><thead><tr><th>Forecast made</th><th>Verdict</th><th class="n">Forecast</th><th class="n">Reported</th><th class="n">Typical miss</th><th class="n">In range</th><th class="n">Checks</th></tr></thead><tbody>{"".join(ls)}</tbody></table></div>')
    # per resort, on the nearest-term numbers of each forecaster
    names={}
    try:
        import json; names={k:v['name'] for k,v in json.load(open('data/weather.json')).items()}
    except Exception: pass
    per={}; cols=[(a,c) for a,_,c in DAILY]+[('OpenSnow','OpenSnow')]
    for (src,lab),S in B.items():
        if lab in ('1 day out','2 days out','3 days out','1–5 days out'):
            for k,f,m,_ in S: p=per.setdefault(k,{}).setdefault(src,[0,0]); p[0]+=f; p[1]+=m
    cell=lambda p:'<td>–</td>' if not p else (lambda t,b:f'<td title="Forecast {p[0]:.0f}″, reported {p[1]:.0f}″">{meter(b)}{esc("Too early" if b is None else t.replace("Ran ",""))}</td>')(*verdict(*p))
    cols=[c for c in cols if any(c[0] in v for v in per.values())]
    pr=[f'<tr><td>{esc(names.get(k,k))}</td>{"".join(cell(v.get(c[0])) for c in cols)}</tr>' for k,v in sorted(per.items(),key=lambda kv:names.get(kv[0],kv[0]))]
    if pr: out.append(f'<details><summary>By resort (1 to 3 days out; OpenSnow 1 to 5 days out)</summary><div class="tfw"><table class="tf sg"><thead><tr><th>Resort</th>{"".join("<th>"+c[1]+"</th>" for c in cols)}</tr></thead><tbody>{"".join(pr)}</tbody></table></div></details>')
out.append('</section>')
os.makedirs('data',exist_ok=True); open('data/scorecard.html','w').write(''.join(out))
print('scorecard:',{f'{s} {l}':len(B[(s,l)]) for s,l in ORDER if (s,l) in B} or 'no completed forecasts yet')
