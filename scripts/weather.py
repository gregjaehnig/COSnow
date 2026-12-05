import json,html,datetime,zoneinfo
esc=html.escape
W=json.load(open('data/weather.json'))
PASS={'epic':['vail','beavercreek','breckenridge','keystone','crestedbutte'],'ikon':['arapahoebasin','aspenmountain','aspenhighlands','buttermilk','snowmass','copper','eldora','steamboat','winterpark'],'indy':['sunlight']}
P={k:p for p,ks in PASS.items() for k in ks}
PL={'epic':'Epic','ikon':'Ikon','indy':'Indy','other':'Independent'}
MD=max([(e['s'] or 0) for w in W.values() for e in w['hd']]+[1])
def n(v): return '–' if v is None else (f'{v:g}' if isinstance(v,(int,float)) else str(v))
def deg(v): return '–' if v is None else f'{round(v)}°'
def bar(x,y,w,h,cls):
    r=min(3,h/2)
    return f'<path class="{cls}" d="M{x},{y+h} v{-(h-r):.1f} q0,{-r} {r},{-r} h{w-2*r} q{r},0 {r},{r} v{h-r:.1f}z"/>'
CW=26;BW=20;X0=6;CEN=124;TOP=40;BASE=96;H=BASE-TOP
XH=X0; XC=XH+15*CW+6; XF=XC+CEN+6; WIDTH=XF+15*CW+6
def daylab(x,l,bold=False):
    a,b=(l.split(' ')+[''])[:2]; wk=a[:1] in ('S',)
    return f'<text class="dl{" wk" if wk else ""}" x="{x}" y="110">{esc(a[:1])}</text><text class="dn{" wk" if wk else ""}" x="{x}" y="122">{esc(b)}</text>'
def bracket(x0,x1,title,val):
    m=(x0+x1)/2
    return f'<text class="bt" x="{m}" y="11">{esc(title)}</text><path class="br" d="M{x0+3},20 v8 M{x1-3},20 v8 M{x0+3},24 H{m-34} M{m+34},24 H{x1-3}"/><text class="bv" x="{m}" y="28">{esc(val)}</text>'
rows=[]
for k,w in sorted(W.items(),key=lambda kv:-((kv[1]['fs'][0]['s'] if kv[1]['fs'] else 0) or 0)):
    ps=P.get(k,'other'); rr=w.get('rr') or {}; now=w['now']; hd=w['hd'][-15:]; fd=w['fd'][:15]
    s=[f'<svg viewBox="0 0 {WIDTH} 162" width="{WIDTH}" class="tl" role="img" aria-label="{esc(w["name"])}: daily snowfall for the past 15 days and the daily outlook for the next 15">']
    s.append(f'<path class="ax" d="M{XH},{BASE} H{XC-6} M{XF},{BASE} H{WIDTH-6}"/>')
    ht=['Prev 11–15 days','Prev 6–10 days','Prev 1–5 days']; ft=['Next 1–5 days','Next 6–10 days','Next 11–15 days']
    for i,e in enumerate(w['hs'][:3]): s.append(bracket(XH+i*5*CW,XH+(i+1)*5*CW,ht[i],f'{n(e["s"])}″'))
    for i,e in enumerate(w['fs'][:3]): s.append(bracket(XF+i*5*CW,XF+(i+1)*5*CW,ft[i],f'{n(e["s"])}″ ({n(e["lo"])}–{n(e["hi"])})'))
    for i,e in enumerate(hd):
        cx=XH+i*CW+CW/2; v=e['s'] or 0; h=H*min(v,MD)/MD
        if v>0: s.append(bar(cx-BW/2,BASE-h,BW,max(h,3),'big' if e.get('lv')==102 else 'sn')); s.append(f'<text class="v" x="{cx}" y="{BASE-max(h,3)-3:.1f}">{n(v)}″</text>')
        else: s.append(f'<path class="zero" d="M{cx-BW/2},{BASE-1.5} h{BW}"/>')
        s.append(daylab(cx,e['l']))
        s.append(f'<rect class="hit" x="{cx-CW/2}" y="{TOP-8}" width="{CW}" height="92" data-tip="{esc(w["name"])} · {esc(e["l"])}: {n(e["s"])}″ new snow reported, {n(round(e["d"]) if e.get("d") is not None else None)}″ base"/>')
    last=hd[-1] if hd else {}
    s.append(f'<rect class="cbox" x="{XC}" y="2" width="{CEN}" height="158" rx="6"/><text class="ct" x="{XC+CEN/2}" y="20">Last 24 hours</text><rect class="cin" x="{XC+12}" y="30" width="{CEN-24}" height="58" rx="5"/><text class="cv" x="{XC+CEN/2}" y="71">{n(last.get("s"))}″</text>')
    s.append(f'<text class="cs" x="{XC+CEN/2}" y="106">Base {n(round(last["d"]) if last.get("d") is not None else None)}″</text>')
    for yy,t in ((134,'High'),(145,'Low'),(156,'Precip chance')): s.append(f'<text class="rl" x="{XC+CEN-8}" y="{yy}">{t} ›</text>')
    for i,e in enumerate(fd):
        cx=XF+i*CW+CW/2; lv=e.get('lv') or 0
        if lv>=102: s.append(bar(cx-BW/2,BASE-40,BW,40,'big fc'))
        elif lv>=101: s.append(bar(cx-BW/2,BASE-17,BW,17,'sn fc'))
        else: s.append(f'<path class="zero" d="M{cx-BW/2},{BASE-1.5} h{BW}"/>')
        s.append(daylab(cx,e['l']))
        pop=e.get('pop')
        s.append(f'<text class="tx" x="{cx}" y="134">{deg(e.get("tmax"))}</text><text class="tn" x="{cx}" y="145">{deg(e.get("tmin"))}</text><text class="tn" x="{cx}" y="156">{("%d%%"%round(pop*100)) if pop is not None else "–"}</text>')
        flag={0:'no snow flagged',101:'snow',102:'bigger snow day'}.get(lv,'snow')
        tip=f'{w["name"]} · {e["l"]}: {flag}; {e.get("cond") or "–"}, high {deg(e.get("tmax"))}, low {deg(e.get("tmin"))}, precip chance {("%d%%"%round(pop*100)) if pop is not None else "–"}, wind to {n(round(e["wind"]) if e.get("wind") is not None else None)} mph'
        s.append(f'<rect class="hit" x="{cx-CW/2}" y="{TOP-8}" width="{CW}" height="126" data-tip="{esc(tip)}"/>')
    s.append('</svg>')
    bva=w.get('bva'); depth=last.get('d')
    stat=lambda a,b:f'<div><dt>{a}</dt><dd>{b}</dd></div>'
    stats=stat('Base',f'{round(depth)}″' if depth is not None else '–')+stat('Vs. average',f'{round(bva*100)}%' if bva is not None else '–')+stat('Season',f'{n(w.get("season"))}″')+stat('Now',f'{round(now["t"])}°F' if now.get('t') is not None else '–')
    rows.append(f'<article class="wx" data-pass="{ps}"><div class="wxtop"><div class="wxh"><h2>{esc(w["name"])}</h2><p class="meta"><span class="tag">{PL[ps]}</span><span>{esc(rr.get("status_display_detail") or "No report")}</span><span>{esc(now.get("cond") or "")}, wind {esc(now.get("dir") or "")} {round(now.get("wind") or 0)} mph, gusts {round(now.get("gust") or 0)}</span></p></div><dl class="wxs">{stats}</dl></div><div class="tlwrap">{"".join(s)}</div></article>')
open('data/weather_rows.html','w').write(''.join(rows))
u=max(w['updated'] for w in W.values() if w.get('updated'))
t=datetime.datetime.fromisoformat(u.replace('Z','+00:00')).astimezone(zoneinfo.ZoneInfo('America/Denver'))
open('data/forecast_label.txt','w').write(t.strftime('%A, %B %-d, %-I:%M %p %Z').replace('AM','am').replace('PM','pm'))
print(len(rows),'weather rows')
