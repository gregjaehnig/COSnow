import json,html
esc=html.escape
W=json.load(open('data/weather.json'))
PASS={'epic':['vail','beavercreek','breckenridge','keystone','crestedbutte'],'ikon':['arapahoebasin','aspenmountain','aspenhighlands','buttermilk','snowmass','copper','eldora','steamboat','winterpark'],'indy':['sunlight']}
P={k:p for p,ks in PASS.items() for k in ks}
PL={'epic':'Epic','ikon':'Ikon','indy':'Indy','other':'Independent'}
M5=max((e['hi'] or 0) for w in W.values() for e in w['fs']+w['hs']); M5=max(M5,1)
MD=max((e['s'] or 0) for w in W.values() for e in w['hd']); MD=max(MD,1)
def bar(x,y,w,h,cls,tip):
    r=min(3,h/2) if h>0 else 0
    d=f'M{x},{y+h} v{-(h-r):.1f} q0,{-r} {r},{-r} h{w-2*r} q{r},0 {r},{r} v{h-r:.1f}z' if h>0.5 else f'M{x},{y+h-1} h{w} v1 h{-w}z'
    return f'<path class="{cls}" d="{d}"/>'
def n(v): return '–' if v is None else (f'{v:g}' if isinstance(v,(int,float)) else str(v))
rows=[]
for k,w in sorted(W.items(),key=lambda kv:-(kv[1]['fs'][0]['s'] or 0)):
    ps=P.get(k,'other'); rr=w.get('rr') or {}
    # 5-day chart
    X0=8;BW=40;G=3;GAP=26;TOP=18;BASE=70;H=BASE-TOP
    s=[f'<svg viewBox="0 0 330 98" class="wx5" role="img" aria-label="{esc(w["name"])}: snowfall in 5-day blocks, past 15 days observed and next 15 days forecast">']
    s.append(f'<path class="ax" d="M{X0-4},{BASE} H326"/>')
    hl=['11–15','6–10','1–5']; fl=['1–5','6–10','11–15']
    for i,e in enumerate(w['hs']):
        x=X0+i*(BW+G); v=e['s'] or 0; h=H*v/M5
        s.append(bar(x,BASE-h,BW,h,'ob',''))
        s.append(f'<text class="v" x="{x+BW/2}" y="{BASE-h-4:.1f}">{n(e["s"])}″</text><text class="t" x="{x+BW/2}" y="82">{hl[i]}</text>')
        s.append(f'<rect class="hit" x="{x}" y="{TOP-10}" width="{BW}" height="{H+10}" data-tip="{esc(w["name"])} · {hl[i]} days ago: {n(e["s"])}″ observed"/>')
    xt=X0+3*(BW+G)+GAP/2-G/2-1
    s.append(f'<path class="now" d="M{xt},{TOP-12} V{BASE+14}"/>')
    for i,e in enumerate(w['fs']):
        x=X0+3*(BW+G)+GAP+i*(BW+G)-G; v=e['s'] or 0; h=H*v/M5
        s.append(bar(x,BASE-h,BW,h,'fc',''))
        lo,hi=e['lo'] or 0,e['hi'] or 0; cx=x+BW/2
        s.append(f'<path class="rng" d="M{cx},{BASE-H*lo/M5:.1f} V{BASE-H*hi/M5:.1f} M{cx-5},{BASE-H*hi/M5:.1f} h10 M{cx-5},{BASE-H*lo/M5:.1f} h10"/>')
        s.append(f'<text class="v" x="{cx}" y="{BASE-H*hi/M5-4:.1f}">{n(e["s"])}″</text><text class="t" x="{cx}" y="82">{fl[i]}</text>')
        s.append(f'<rect class="hit" x="{x}" y="{TOP-10}" width="{BW}" height="{H+10}" data-tip="{esc(w["name"])} · next {fl[i]} days: {n(e["s"])}″ expected, range {n(e["lo"])}–{n(e["hi"])}″"/>')
    s.append(f'<text class="g" x="{X0+1.5*BW+G}" y="95">days ago</text><text class="g" x="{X0+3*(BW+G)+GAP-G+1.5*BW+G}" y="95">days ahead</text></svg>')
    # daily strip
    d=[f'<svg viewBox="0 0 200 98" class="wxd" role="img" aria-label="{esc(w["name"])}: daily snowfall, past 15 days">','<path class="ax" d="M4,70 H196"/>']
    mx=max((e['s'] or 0) for e in w['hd']) if w['hd'] else 0; lab=False
    for i,e in enumerate(w['hd']):
        x=8+i*12.4; v=e['s'] or 0; h=H*v/MD
        d.append(bar(x,70-h,9.4,h,'ob',''))
        if v and v==mx and not lab: d.append(f'<text class="v" x="{x+4.7:.1f}" y="{70-h-4:.1f}">{n(v)}″</text>'); lab=True
        d.append(f'<rect class="hit" x="{x-1.5:.1f}" y="8" width="12.4" height="62" data-tip="{esc(w["name"])} · {esc(e["l"])}: {n(e["s"])}″ new, {n(round(e["d"]) if e["d"] is not None else None)}″ base"/>')
    if w['hd']: d.append(f'<text class="t s" x="8" y="82">{esc(w["hd"][0]["l"])}</text><text class="t e" x="192" y="82">{esc(w["hd"][-1]["l"])}</text>')
    d.append('</svg>')
    depth=w['hd'][-1]['d'] if w['hd'] else None; now=w['now']; bva=w.get('bva')
    stat=lambda a,b:f'<div><dt>{a}</dt><dd>{b}</dd></div>'
    stats=stat('Base',f'{round(depth)}″' if depth is not None else '–')+stat('Vs. average',f'{round(bva*100)}%' if bva is not None else '–')+stat('Season',f'{n(w.get("season"))}″')+stat('Now',f'{round(now["t"])}°F' if now.get('t') is not None else '–')
    rows.append(f'<article class="wx" data-pass="{ps}"><div class="wxh"><h2>{esc(w["name"])}</h2><p class="meta"><span class="tag">{PL[ps]}</span><span>{esc(rr.get("status_display_detail") or "No report")}</span></p><p class="cond">{esc(now.get("cond") or "")}, wind {esc(now.get("dir") or "")} {round(now.get("wind") or 0)} mph, gusts {round(now.get("gust") or 0)}</p></div><div class="wxc"><h4>5-day totals</h4>{"".join(s)}</div><div class="wxc"><h4>Daily, past 15 days</h4>{"".join(d)}</div><dl class="wxs">{stats}</dl></article>')
open('data/weather_rows.html','w').write(''.join(rows))
import datetime,zoneinfo
u=max(w['updated'] for w in W.values() if w.get('updated'))
t=datetime.datetime.fromisoformat(u.replace('Z','+00:00')).astimezone(zoneinfo.ZoneInfo('America/Denver'))
open('data/forecast_label.txt','w').write(t.strftime('%A, %B %-d, %-I:%M %p %Z').replace('AM','am').replace('PM','pm')); print(len(rows),M5,MD,sum(map(len,rows)))
