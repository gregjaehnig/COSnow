"""Plan-view map for the Floyd Hill tab, in the manner of CDOT's project map.

Road shapes, exits and the new alignment (mapped as under construction) come from OpenStreetMap (content/floyd_geo.json).
The central section is coloured by what the Sentinel-2 satellite shows every 10 metres along the new alignment
(history/floyd_sat.json, gathered by scripts/floyd.py): untouched, cleared and being worked, or bright new surface.
The west and east sections, which are widened in place, fill by the share of their contracts CDOT has paid for."""
import json,math,datetime
def stages(S):
    """Per date, per piece, per 10 m step: 0 not started, 1 cleared and being worked, 2 bright new surface.
    A stage must show on two dates running and never goes backwards."""
    import numpy as np
    dates=sorted(S['samples']); out=[]
    for i,_ in enumerate(S['pieces']):
        B=np.array([[v[0] for v in S['samples'][d][i]] for d in dates],dtype=float); N=np.array([[v[1] for v in S['samples'][d][i]] for d in dates],dtype=float)
        B=np.nan_to_num(B,nan=0.0); N=np.nan_to_num(N,nan=0.0)
        sm=lambda M:np.array([np.convolve(np.pad(r,1,mode='edge'),np.ones(3)/3,'valid') for r in M])
        Bs,Ns=sm(B),sm(N); b0=np.median(Bs[:3],0); n0=np.median(Ns[:3],0)
        cleared=(Ns<0.22)&((n0-Ns>0.12)|(n0<0.22)&(np.abs(Bs-b0)>0.18)); bright=(Bs-b0>0.32)&(Bs>0.95)&(Ns<0.2)
        def hold(M):
            H=M.copy()
            for t in range(len(dates)): H[t]=M[t]&(M[t+1] if t+1<len(dates) else M[t-1])
            return np.maximum.accumulate(H,0)
        c=hold(cleared); b=hold(bright); out.append(np.where(b,2,np.where(c,1,0)))
    return dates,out
def render(frac_for_month,months):
    """frac_for_month(name, 'YYYY-MM') -> share paid for the west/central/east contract; months: every month it knows."""
    G=json.load(open('content/floyd_geo.json')); S=json.load(open('history/floyd_sat.json')); W=G['ways']; J={k:tuple(v) for k,v in G['junctions'].items()}
    dates,ST=stages(S)
    # frames: satellite dates outside deep winter (low sun and snow mislead the reading)
    fr=[t for t,d in enumerate(dates) if 4<=int(d[5:7])<=10] or list(range(len(dates)))
    LON0,LON1,LAT0,LAT1=-105.517,-105.383,39.708,39.762; Wd=1200; k=math.cos(math.radians(39.74)); sx=Wd/((LON1-LON0)*k); MH=(LAT1-LAT0)*sx
    P=lambda p:((p[0]-LON0)*k*sx,(LAT1-p[1])*sx)
    path=lambda pts:'M'+' L'.join(f'{x:.1f},{y:.1f}' for x,y in map(P,pts))
    inb=lambda w:any(LON0-.01<p[0]<LON1+.01 and LAT0-.01<p[1]<LAT1+.01 for p in w['pts'])
    # centre line of today's I-70, for the widened sections
    bins={}
    for w in W:
        if w['kind']=='i70':
            for a,b in zip(w['pts'],w['pts'][1:]):
                for t in range(6): bins.setdefault(round((a[0]+(b[0]-a[0])*t/6-LON0)/0.0012),[]).append(a[1]+(b[1]-a[1])*t/6)
    cl=[(LON0+i*0.0012,sum(v)/len(v)) for i,v in sorted(bins.items())]
    seg=lambda a,b:[p for p in cl if a<=p[0]<=b]
    west=seg(J['241'][0],J['243'][0])[::-1]; east=seg(J['244'][0],J['248'][0])   # each drawn outward from the middle
    def steps(cls):   # the new alignment, one short stroke per 10 m step, coloured later by stage
        o=[]
        for i,pc in enumerate(S['pieces']):
            if pc['bridge']: o.append(f'<path class="cas {cls}" d="{path(pc["pts"])}"/>')
            for j in range(len(pc['pts'])-1): o.append(f'<path class="st {cls}" data-k="{i}.{j}" d="{path(pc["pts"][j:j+2])}"/>')
        return ''.join(o)
    base=lambda thin:(''.join(f'<path class="creek{thin}" d="{path(w["pts"])}"/>' for w in W if w['kind']=='creek' and inb(w))
                      +''.join(f'<path class="{c}{thin}" d="{path(w["pts"])}"/>' for c in ('usc','us') for w in W if w['kind']=='us' and inb(w)))
    roads=lambda thin:''.join(f'<path class="old{thin}" d="{path(w["pts"])}"'+(' stroke-dasharray="2 4"' if w['tags'].get('tunnel') else '')+'/>' for w in W if w['kind']=='i70' and inb(w))
    # the enlarged window is fitted to the new alignment
    q=[P(p) for pc in S['pieces'] for p in pc['pts']]; x0,x1=min(x for x,y in q),max(x for x,y in q); y0,y1=min(y for x,y in q),max(y for x,y in q)
    m=16; bx0,bx1=x0-m,x1+m; h=max(y1-y0+2*m,(bx1-bx0)*.46); c=(y0+y1)/2; by0,by1=c-h/2,c+h/2
    # ---- overview: labels are drawn large so they survive being shrunk to a phone screen
    s=[f'<svg id="fhmap" class="fhsvg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {Wd} {MH:.0f}" role="img" aria-label="Map of the I-70 Floyd Hill project from Idaho Springs to Floyd Hill, showing how much of each section is built">']
    s.append(f'<rect class="land" width="{Wd}" height="{MH:.0f}" rx="10"/>'+base(''))
    for name,pts in (('west',west),('east',east)): s.append(f'<path class="todo" d="{path(pts)}"/><path class="done" id="fhm{name}" pathLength="100" d="{path(pts)}"/>')
    s.append(roads('')+steps('m')+f'<rect x="{bx0:.0f}" y="{by0:.0f}" width="{bx1-bx0:.0f}" height="{by1-by0:.0f}" class="frame"/>')
    def shield_i(x,y,kk=1.6): return f'<g class="lb"><g transform="translate({x:.0f},{y:.0f}) scale({kk})"><path d="M-15,-13 Q0,-19 15,-13 Q17,2 0,17 Q-17,2 -15,-13z" style="fill:#1c4f9c" stroke="#fff" stroke-width="1.6"/><path d="M-15,-13 Q0,-19 15,-13 L14.4,-6 H-14.4z" style="fill:#c8102e"/><text y="9" text-anchor="middle" font-size="15" font-weight="700" style="fill:#fff">70</text></g></g>'
    def shield_us(x,y,n,kk=1.5): return f'<g class="lb"><g transform="translate({x:.0f},{y:.0f}) scale({kk})"><path d="M-13,-14 Q-6,-10 0,-15 Q6,-10 13,-14 Q17,-2 12,6 Q8,13 0,17 Q-8,13 -12,6 Q-17,-2 -13,-14z" style="fill:#fff" stroke="#111" stroke-width="1.8"/><text y="7" text-anchor="middle" font-size="15" font-weight="700" style="fill:#111">{n}</text></g></g>'
    for r,dx,dy in (('241',-4,52),('243',-30,-50),('244',34,-52),('247',52,-40),('248',-34,-52)):
        x,y=P(J[r]); s.append(f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{x+dx:.0f}" y2="{y+dy:.0f}" stroke="#1f5b3a" stroke-width="2.5"/><circle cx="{x:.0f}" cy="{y:.0f}" r="5" style="fill:#1f5b3a"/><g class="lb"><rect x="{x+dx-34:.0f}" y="{y+dy-17:.0f}" width="68" height="34" rx="5" style="fill:#1f5b3a" stroke="#fff" stroke-width="2"/><text x="{x+dx:.0f}" y="{y+dy+8:.0f}" text-anchor="middle" font-size="22" font-weight="700" style="fill:#fff">{r}</text></g>')
    x,y=P(J['241']); s.append(shield_i(x-128,y+8)+f'<text class="pl" x="{x-4:.0f}" y="{y+104:.0f}" text-anchor="middle">Idaho Springs</text>')
    x,y=P(J['248']); s.append(shield_i(x+6,y+44,1.4)); x,y=P(J['247']); s.append(f'<text class="pl" x="{x-40:.0f}" y="{y+74:.0f}" text-anchor="middle">Floyd Hill</text>')
    def on_road(ref,xt,avoid=None):
        best=None
        for w in W:
            r=w['tags'].get('ref') or ''
            if w['kind']!='us' or ref not in [z.strip() for z in r.split(';')] or (avoid and avoid in r): continue
            for p in w['pts']:
                x,y=P(p)
                if 0<x<Wd and 0<y<MH and (best is None or abs(x-xt)<abs(best[0]-xt)): best=(x,y)
        return best
    p6=on_road('US 6',900,'US 40'); p40=on_road('US 40',850)
    if p6: s.append(shield_us(p6[0],p6[1],'6'))
    if p40: s.append(shield_us(p40[0]-34,p40[1]+30,'40',1.3))
    tun=[w for w in W if w['kind']=='i70' and w['tags'].get('tunnel')]
    if tun: x,y=P(tun[0]['pts'][len(tun[0]['pts'])//2]); s.append(f'<g transform="translate({x:.0f},{y-30:.0f}) scale(1.6)"><path d="M-11,8 v-9 a11,11 0 0 1 22,0 v9z" style="fill:#243746"/><path d="M-6,8 v-8 a6,6 0 0 1 12,0 v8z" style="fill:#dbe6dc"/></g>')
    mi=1609.34/(111320*k)*k*sx
    s.append(f'<g transform="translate(40,36) scale(1.5)"><path d="M0,22 L8,0 L16,22 L8,16z" style="fill:#243746"/></g><g transform="translate(90,66)"><path d="M0,0 h{mi:.0f} M0,-7 v14 M{mi:.0f},-7 v14" stroke="#243746" stroke-width="3" fill="none"/><text class="sm" x="{mi/2:.0f}" y="-12" text-anchor="middle">1 mile</text></g></svg>')
    # ---- the enlarged window, as its own picture so it can sit full width under the overview
    z=[f'<svg id="fhins" class="fhsvg" xmlns="http://www.w3.org/2000/svg" viewBox="{bx0:.1f} {by0:.1f} {bx1-bx0:.1f} {by1-by0:.1f}" role="img" aria-label="Enlarged view of the central section, coloured by what the satellite shows">',
       f'<rect class="land" x="{bx0:.0f}" y="{by0:.0f}" width="{bx1-bx0:.0f}" height="{by1-by0:.0f}"/>',base(' thin'),roads(' thin'),steps('i'),'</svg>']
    bar=lambda idn,name,cls,tick='':f'<div class="fhbarr"><span>{name}</span><b id="fhp{idn}"></b><div class="trk"><i id="fhb{idn}" class="{cls}"></i>{tick}</div></div>'
    html=(f'<section class="panel fh-map"><h3>What is built</h3><div class="fhctl"><button type="button" id="fhgo" class="btn"><span aria-hidden="true">&#9654;&#xFE0E;</span> Play</button><input type="range" id="fhsl" min="0" max="__N__" value="__N__" aria-label="Satellite date"><b id="fhmo"></b></div>'
          f'<div class="fhscroll">{"".join(s)}</div>'
          '<p class="fhkey"><span><i class="ln built"></i>Built</span><span><i class="ln tobuild"></i>To build</span><span><i class="ln bridge"></i>New bridge</span><span><i class="ln today"></i>I-70 today</span></p>'
          '<div class="fhsec">'+bar('west','West','filld')+bar('central','Central','filld')+bar('east','East','filld')+'</div>'
          f'<h4 class="fhh">Central section, from orbit</h4>{"".join(z)}'
          '<p class="fhkey"><span><i class="ln surf"></i>Surfaced</span><span><i class="ln work"></i>Being worked</span><span><i class="ln none"></i>Not started</span></p>'
          '<div class="fhsec two">'+bar('w','Started','fillw','<u id="fhtw"></u>')+bar('d','Surfaced','filld','<u id="fhtd"></u>')+'</div><p class="mnote" id="fhyr"><u class="tk"></u> a year earlier</p>')
    # frames for the slider
    tot=sum(a.shape[1] for a in ST); frames=[]
    for t in fr:
        d=dates[t]; mth=min(max(d[:7],months[0]),months[-1])
        frames.append(dict(date=d,st=[''.join(str(int(v)) for v in a[t]) for a in ST],started=round(float(sum((a[t]>0).sum() for a in ST))/tot,3),surfaced=round(float(sum((a[t]>1).sum() for a in ST))/tot,3),
            west=frac_for_month('west',mth),central=frac_for_month('central',mth),east=frac_for_month('east',mth)))
    yr=next((f for f in frames if (datetime.date.fromisoformat(frames[-1]['date'])-datetime.date.fromisoformat(f['date'])).days<=400),frames[0])
    data=dict(frames=frames,year=[yr['started'],yr['surfaced']])
    return html.replace('__N__',str(len(frames)-1))+f'<script type="application/json" id="fhdata">{json.dumps(data,separators=(",",":"))}</script></section>', frames[-1]
