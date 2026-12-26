import json,math,html,pickle,collections,sys
sys.path.insert(0,'scripts')
from connect import connect
D='data/'
M=pickle.load(open(D+'matched.pkl','rb')); S=json.load(open(D+'status.json')); OS=json.load(open(D+'os/locs.json'))
ORDER=sorted((k for k in M if k in OS),key=lambda k:OS[k]['name'])
FETCHED=json.load(open(D+'fetched.json'))['label']
DONE=[]
esc=html.escape
def lines(g):
    if g['type']=='LineString': return [g['coordinates']],False
    if g['type']=='Polygon': return [g['coordinates'][0]],True
    if g['type']=='MultiLineString': return g['coordinates'],False
    return [],False
def render(key):
    m=M[key]
    conn=[] if m.get('allopen') else connect(m,lift_all=not any(l['open'] for l in m['lifts']))
    m['conn']=conn
    pts=[p for r in m['runs'] if r['open'] for ln in lines(r['g'])[0] for p in ln]+[p for c in conn for p in c[1]]
    if not pts: return None
    pts+=[(z['lon'],z['lat']) for z in m.get('zones') or []]   # keep the areas of open, unmapped trails in view
    lon0=min(p[0] for p in pts);lon1=max(p[0] for p in pts);lat0=min(p[1] for p in pts);lat1=max(p[1] for p in pts)
    k=math.cos(math.radians((lat0+lat1)/2)); mx=111320*k; my=110540
    w=(lon1-lon0)*mx; h=(lat1-lat0)*my
    pad=max(0.12*max(w,h),120); w+=2*pad; h+=2*pad
    cx=(lon0+lon1)/2; cy=(lat0+lat1)/2
    asp=w/h
    if asp>1.9: h=w/1.9
    elif asp<0.9: w=h*0.9
    W=1000; sc=W/w; H=round(h*sc)
    def P(p): return ((p[0]-cx)*mx*sc+W/2, H/2-(p[1]-cy)*my*sc)
    def inview(ln): 
        xs=[P(p) for p in ln]; return any(-50<x<W+50 and -50<y<H+50 for x,y in xs), xs
    def path(xs,close=False): return 'M'+' '.join(f'{x:.1f},{y:.1f}' for x,y in xs)+('Z' if close else '')
    layers=collections.defaultdict(list); labels=[]
    for r in m['runs']:
        lns,poly=lines(r['g'])
        for ln in lns:
            ok,xs=inview(ln)
            if not ok: continue
            if r['open']:
                cls=f"o d{r['d']}"+(' poly' if poly else '')
                layers['openpoly' if poly else 'open'].append(f'<path class="{cls}" d="{path(xs,poly)}"/>')
                if r['name']:
                    L=sum(math.dist(xs[i],xs[i+1]) for i in range(len(xs)-1))
                    if poly: mid=(sum(x for x,_ in xs)/len(xs),sum(y for _,y in xs)/len(xs))
                    else:
                        acc=0;mid=xs[0]
                        for i in range(len(xs)-1):
                            d=math.dist(xs[i],xs[i+1])
                            if acc+d>=L/2: t=(L/2-acc)/d if d else 0; mid=(xs[i][0]+t*(xs[i+1][0]-xs[i][0]),xs[i][1]+t*(xs[i+1][1]-xs[i][1])); break
                            acc+=d
                    labels.append((L,r['name'],mid,'tl'))
            else:
                layers['closedpoly' if poly else 'closed'].append(f'<path class="c{" poly" if poly else ""}" d="{path(xs,poly)}"/>')
    for l in m['lifts']:
        for ln in lines(l['g'])[0]:
            ok,xs=inview(ln)
            if not ok: continue
            on=l['open']
            layers['lifton' if on else 'liftoff'].append(f'<path class="{"lo" if on else "lc"}" d="{path(xs)}"/>'+(''.join(f'<circle class="ls" cx="{x:.1f}" cy="{y:.1f}" r="3.2"/>' for x,y in (xs[0],xs[-1])) if on else ''))
            if on and l['name']:
                mid=((xs[0][0]+xs[-1][0])/2,(xs[0][1]+xs[-1][1])/2); labels.append((1e9,l['name'],mid,'ll'))
    for c in conn:
        ok,xs=inview(c[1])
        if ok: layers['inf'].append(f'<path class="inf" d="{path(xs)}"/>')
    # label placement
    placed=[];lab=[];seen=set()
    # open trails the map data does not have: one box per resort area, at the middle of that area's mapped trails
    zb=[]
    for z in m.get('zones') or []:
        x,y=P((z['lon'],z['lat'])); fz=11.5; groups=[[]]
        for nm_ in z['names']:
            if groups[-1] and len(', '.join(groups[-1]+[nm_]))>30: groups.append([])
            groups[-1].append(nm_)
        if len(groups)>4: more=sum(len(g) for g in groups[3:]); groups=groups[:3]; lines_=[', '.join(g)+',' for g in groups]+[f'and {more} more']
        else: lines_=[', '.join(g)+(',' if k<len(groups)-1 else '') for k,g in enumerate(groups)]
        head=f'{z["area"]}: also open'
        tw=max(len(l) for l in [head]+lines_)*fz*0.55+14; th=(len(lines_)+1)*fz*1.25+8
        bx=min(max(x-tw/2,4),W-tw-4); by=min(max(y-th/2,4),H-th-4)
        placed.append((bx,by,bx+tw,by+th))
        zb.append(f'<g class="zn"><rect x="{bx:.1f}" y="{by:.1f}" width="{tw:.1f}" height="{th:.1f}" rx="5"/><text x="{bx+7:.1f}" y="{by+fz+3:.1f}" font-size="{fz}" class="zh">{esc(head)}</text>'+''.join(f'<text x="{bx+7:.1f}" y="{by+fz+3+(i+1)*fz*1.25:.1f}" font-size="{fz}">{esc(l)}</text>' for i,l in enumerate(lines_))+'</g>')
    fs=13 if len(labels)<45 else 11
    for L,name,(x,y),cls in sorted(labels,key=lambda a:-a[0]):
        if (name,cls) in seen: continue
        tw=len(name)*fs*0.56; 
        for dy in (0,-fs*1.1,fs*1.1,-fs*2.2,fs*2.2):
            bx=min(max(x-tw/2,4),W-tw-4); by=y+dy
            box=(bx-2,by-fs,bx+tw+2,by+4)
            if box[1]<2 or box[3]>H-2: continue
            if all(box[2]<b[0] or box[0]>b[2] or box[3]<b[1] or box[1]>b[3] for b in placed):
                placed.append(box); seen.add((name,cls)); lab.append(f'<text class="{cls}" x="{bx:.1f}" y="{by:.1f}" font-size="{fs}">{esc(name)}</text>'); break
    # scale bar
    mpp=1/sc; target=W*0.18*mpp
    step=next((s for s in (2000,1000,500,250,100) if s<=target),100)
    bl=step*sc; lbl=f'{step/1000:g} km' if step>=1000 else f'{step} m'
    sb=f'<g class="sb"><path d="M24,{H-22} v6 h{bl:.1f} v-6"/><text x="{24+bl/2:.1f}" y="{H-26}" text-anchor="middle" font-size="12">{lbl} · {step*3.28084:,.0f} ft</text><text x="{W-30}" y="34" text-anchor="middle" font-size="13">N</text><path class="na" d="M{W-30},{38} v18 M{W-35},{45} l5,-7 l5,7"/></g>'
    svg=f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Map of open terrain at {esc(S.get(key,{}).get("name",key))}"><rect class="bg" width="{W}" height="{H}"/>'+''.join(''.join(layers[k]) for k in ('closedpoly','closed','liftoff','openpoly','inf','open','lifton'))+''.join(lab)+''.join(zb)+sb+'</svg>'
    return svg,len(lab)
cards=[];rows=[]
for key in ORDER:
    m=M[key]; st=S.get(key) or {}; o=OS[key]; rr=o.get('resort_report') or {}
    name=o['name']; res=render(key)
    if not res: continue
    svg,nl=res
    DONE.append(key)
    allopen=bool(m.get('allopen'))
    if allopen: cnt="All terrain open"; lcnt="100% open per OpenSnow"
    else:
        cnt=f"{m['n_open']} of {m['n_total']} trails open"
        lcnt=f"{m['lo']} of {m['lt']} lifts open or scheduled" if m['lo'] else "lift status not listed overnight"
    upd=st.get('updated','')
    if key in S and 'T' in str(upd): upd='feed updated '+str(upd)[:16].replace('T',' ')+' MST'
    elif allopen: upd='OpenSnow report '+OS[key]['resort_report']['display_at_local_label']
    elif upd.startswith('page read'): upd='page read '+FETCHED
    else: upd='updated '+upd
    src=o['terrain_status_url']
    un=m['unmatched']
    zn={n for z in m.get('zones') or [] for n in z['names']}; un2=[u for u in un if u not in zn]
    note=(f'<p class="note">Dashed boxes: open per the resort, but the map data has no line by that name, so the trail is listed in its part of the mountain instead of drawn.</p>' if zn else '')+(f'<p class="note">Open per the resort but not found in the map data, so not drawn: {esc(", ".join(un2))}.</p>' if un2 else '')
    cn=sorted({c[2] for c in m.get('conn',[]) if c[2] and c[3] is None}); cc=sorted({c[2] for c in m.get('conn',[]) if c[2] and c[3] is False})
    if m.get('conn'):
        note+='<p class="note">Dotted orange links are inferred, not resort status: they follow mapped trails to join open terrain to a lift or to other open terrain.'+(f' Trails not on the resort list by that name: {esc(", ".join(cn))}.' if cn else '')+(f' Trails the resort lists as closed: {esc(", ".join(cc))}.' if cc else '')+'</p>'
    if allopen: note='<p class="note">Wolf Creek publishes a grooming report, not a per-trail list. OpenSnow reports it 100% open, so every mapped run is drawn as open.</p>'
    cards.append(f'<section class="card" id="{key}"><header><h2>{esc(name)}</h2><p class="meta"><span class="pill">{esc(cnt)}</span><span>{esc(lcnt)}</span><span>{esc(upd)}</span><a href="{esc(src)}">Resort terrain status</a></p></header><div class="map">{svg}</div>{note}</section>')
    rows.append(f'<tr><td><a href="#{key}">{esc(name)}</a></td><td class="num">{esc(rr.get("status_display_detail") or "")}</td><td class="num">{"all" if allopen else m["n_open"]}</td><td class="num">{"all" if allopen else m["n_total"]}</td></tr>')
closed=[]
for k,o in OS.items():
    if k in DONE: continue
    rr=o.get('resort_report') or {}
    closed.append(f'<li><strong>{esc(o["name"])}</strong> <span>{esc(rr.get("status_display_detail") or "no report")}</span></li>')
json.dump(dict(cards=cards,rows=rows,closed=closed),open(D+'parts.json','w'))
print(len(cards), sum(len(c) for c in cards))
