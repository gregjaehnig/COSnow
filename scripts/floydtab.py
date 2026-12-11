"""Floyd Hill tab: progress against CDOT's schedule, each construction contract, the latest CDOT updates, satellite
pictures and work-zone cameras. Reads content/floyd.json (fixed facts with sources), history/floyd_dash.csv and
history/floyd.json (gathered by scripts/floyd.py); writes data/floyd.html."""
import os,re,json,html,datetime,zoneinfo
esc=html.escape; TODAY=datetime.datetime.now(zoneinfo.ZoneInfo('America/Denver')).date()
C=json.load(open('content/floyd.json'))
def load(p,d):
    try: return json.load(open(p))
    except Exception: return d
S=load('history/floyd.json',{})
D=lambda s:datetime.date.fromisoformat(s)
def pdate(s):
    for f in ('%m/%d/%Y','%B %d, %Y'):
        try: return datetime.datetime.strptime(s.strip(),f).date()
        except ValueError: pass
mon=lambda d:d.strftime('%B %Y'); day=lambda d:d.strftime('%B ')+str(d.day)+d.strftime(', %Y')
start,end,orig=D(C['start']),D(C['end']),D(C['original_end'])
tpct=max(0,min(1,(TODAY-start).days/(end-start).days))
# ---------- contracts from the dashboards
COLS='pkg month overall constr paid value orig days elapsed begin url'.split()
rows=[dict(zip(COLS,l.rstrip('\n').split('|'))) for l in open('history/floyd_dash.csv')][1:] if os.path.exists('history/floyd_dash.csv') else []
fl=lambda v:float(v) if v not in ('',None) else None
K=[]
for pkg,label in C['contracts'].items():
    v=sorted((r for r in rows if r['pkg']==pkg),key=lambda r:r['month'])
    if not v: continue
    last=lambda c:next((r[c] for r in reversed(v) if r[c]),'')
    paid=[(r['month'],fl(r['paid'])) for r in v if r['paid']]
    value=fl(last('value')) or fl(last('orig')); begin=pdate(last('begin')); days=fl(last('days'))
    cend=begin+datetime.timedelta(days=days) if begin and days else None
    asof=paid[-1][0]; pp=paid[-1][1]/value if value else None
    asof_d=datetime.date(int(asof[:4]),int(asof[5:]),28)
    tp=min(1,(asof_d-begin).days/days) if begin and days else None
    proj=None
    if value and len(paid)>=7 and pp is not None and pp<.97:
        rate=(paid[-1][1]-paid[-7][1])/6   # $ million a month over the last six dashboards
        if rate>0: proj=asof_d+datetime.timedelta(days=30.4*(value-paid[-1][1])/rate)
    paid=[p for i,p in enumerate(paid) if all(p[1]<=q[1]*1.02 for q in paid[i+1:])]   # payments only rise; drop a misprinted month
    K.append(dict(pkg=pkg,label=label,asof=asof_d,paid=paid[-1][1],value=value,pp=pp,tp=tp,begin=begin,cend=cend,proj=proj,url=v[-1]['url'],hist=[(m,x/value) for m,x in paid] if value else []))
tot_paid=sum(k['paid'] for k in K); tot_val=sum(k['value'] or 0 for k in K); mpct=tot_paid/tot_val if tot_val else None
asof=max((k['asof'] for k in K),default=None)
central=next((k for k in K if k['pkg']=='Central Section'),None)
out=['<div class="view" id="view-floyd" hidden><div><h3>I-70 Floyd Hill project</h3>']
yrs=(orig.year-2028)+ (end.year-orig.year)
out.append(f'<p class="mnote">Due {end.year}, one year later than first planned. ${C["cost_now"]} million, up from ${C["cost_2020"]} million.</p></div>')
# ---------- progress bar
def pos(d): return 100*max(0,min(1,(d-start).days/(end-start).days))
ticks=''.join(f'<i class="tk" style="left:{pos(datetime.date(y,1,1)):.2f}%"><b>{y}</b></i>' for y in range(start.year+1,end.year+1))
marks=f'<i class="mk orig" style="left:{pos(orig):.2f}%" title="Original completion: end of {orig.year}"></i>'
out.append(f'<section class="fh"><div class="fhbar" role="img" aria-label="{tpct*100:.0f}% of the scheduled time has passed"><div class="fill" style="width:{tpct*100:.2f}%"></div>'+(f'<div class="work" style="width:{mpct*100:.2f}%"></div>' if mpct else '')+f'{ticks}{marks}<i class="mk now" style="left:{tpct*100:.2f}%"><b>Today</b></i></div>')
stats=[('Schedule used',f'{tpct*100:.0f}%',f'{day(start)} to {end.year}'),]
if mpct: stats.append(('Construction paid for',f'{mpct*100:.0f}%',f'${tot_paid:.0f} of ${tot_val:.0f} million in contracts, as of {mon(asof)}'))
stats.append(('Official slip','1 year',f'completion moved from {orig.year} to {end.year}'))
if central and central['proj'] and central['cend']:
    late=round((central['proj']-central['cend']).days/30.4)
    stats.append(('Central section at its recent pace',mon(central['proj']),(f'about {late} months after' if late>0 else f'about {-late} months before' if late<0 else 'in line with')+f' its contract date of {mon(central["cend"])}'))
out.append('<dl class="fhs">'+''.join(f'<div><dt>{a}</dt><dd>{b}</dd><p>{c}</p></div>' for a,b,c in stats)+'</dl>')
out.append('<p class="fhkey"><span><i class="sq" style="background:var(--line)"></i>Time passed</span><span><i class="sq" style="background:var(--obs)"></i>Work paid for</span><span><i class="sq dia"></i>Original completion date</span></p></section>')
# ---------- timeline
def mdate(s): return (D(s) if len(s)==10 else datetime.date(int(s[:4]),int(s[5:7]) if len(s)>4 else 7,1)), (day(D(s)) if len(s)==10 else mon(datetime.date(int(s[:4]),int(s[5:7]),1)) if len(s)>4 else s)
items=[]
for m in C['milestones']:
    d,lab=mdate(m['date']); tgt=m.get('target')
    if tgt: lab='End of '+str(d.year) if d.month==12 and d.day==31 else lab
    items.append((d,f'<li class="{"todo" if d>TODAY else "done"}"><time>{esc(lab if not (tgt and d==end) else str(end.year))}</time><span>{esc(m["label"])} <a href="{esc(m["source"])}">source</a></span></li>'))
items.append((TODAY,f'<li class="now"><time>{day(TODAY)}</time><span><b>Today.</b> {tpct*100:.0f}% of the scheduled time has passed.</span></li>'))
out.append('<section class="panel"><h3>Timeline</h3><ol class="fht">'+''.join(x for _,x in sorted(items,key=lambda t:t[0]))+'</ol></section>')
# ---------- cartoon of the corridor, driven by the contracts' payment history
def series(k,months):
    """Share of the contract paid in each month: history as reported, then a straight line to its expected finish."""
    h={m:v for m,v in k['hist']}; out=[]; cur=0.0
    lastm=k['asof'].strftime('%Y-%m'); fin=(k['proj'] or k['cend'] or end); fin=max(fin,k['asof']+datetime.timedelta(days=31)); finm=fin.strftime('%Y-%m')
    idx={m:i for i,m in enumerate(months)}; i0=idx.get(lastm,0); i1=idx.get(finm,len(months)-1)
    for i,m in enumerate(months):
        if m<=lastm: cur=h.get(m,cur); out.append(round(min(1,cur),3))
        else: out.append(round(1.0 if (k['pp'] or 0)>=.85 or i>=i1 else min(1,cur+(1-cur)*(i-i0)/max(1,i1-i0)),3))
    return out
if K:
    months=[]; y,m=start.year,start.month
    while (y,m)<=(end.year,end.month): months.append(f'{y}-{m:02d}'); y,m=(y+(m==12),m%12+1)
    by={k['pkg']:k for k in K}; ser={n:series(by[p],months) for n,p in (('east','East Section'),('early','Early Access'),('central','Central Section'),('west','West Section')) if p in by}
    lastdata=max(k['asof'] for k in K).strftime('%Y-%m'); NP=12
    X0,X1,XC0,XC1=40,960,300,620; GY,DY=214,168   # west end, east end, the canyon stretch; ground and bridge-deck heights
    px=[XC0+18+i*(XC1-XC0-36)/(NP-1) for i in range(NP)]
    piers=''.join(f'<g class="pier" data-i="{i}"><rect class="ghost" x="{x-4:.1f}" y="{DY}" width="8" height="{GY-DY}"/><rect class="solid" x="{x-4:.1f}" y="{DY}" width="8" height="{GY-DY}"/><rect class="cap solid" x="{x-8:.1f}" y="{DY-3}" width="16" height="5"/></g>' for i,x in enumerate(px))
    decks=''.join(f'<rect class="deck" data-i="{i}" x="{(px[i-1] if i else XC0):.1f}" y="{DY-10}" width="{(px[i]-(px[i-1] if i else XC0)):.1f}" height="8"/>' for i in range(NP))+f'<rect class="deck" data-i="{NP}" x="{px[-1]:.1f}" y="{DY-10}" width="{XC1-px[-1]:.1f}" height="8"/>'+f'<path class="deck ramp" d="M{XC0},{DY-6} C{XC0-8},{DY-6} {XC0-8},{GY-18} {XC0-18},{GY-18}"/><path class="deck ramp" d="M{XC1},{DY-6} C{XC1+40},{DY-6} {XC1+50},{GY-22} {XC1+84},{GY-27}"/>'
    hill=f'M{X0-40},{GY} H{XC1} C{XC1+90},{GY} {XC1+150},{GY-40} {X1-110},{GY-104} S{X1+10},{GY-128} {X1+40},{GY-130}'
    east_road=f'M{XC1},{GY-18} C{XC1+90},{GY-18} {XC1+150},{GY-58} {X1-110},{GY-122} S{X1+10},{GY-146} {X1+40},{GY-148}'   # beside the old road, growing uphill from US 6
    out.append(f'''<section class="panel"><h3>How far along, in pictures</h3>
<div class="fhctl"><button type="button" id="fhgo" class="btn">▶ Play</button><input type="range" id="fhsl" min="0" max="{len(months)-1}" value="{months.index(lastdata)}" aria-label="Month"><b id="fhmo"></b></div>
<div class="tfw"><svg id="fhtoon" viewBox="0 0 1000 300" role="img" aria-label="Cartoon side view of the Floyd Hill project: the hill on the east, the new bridges along Clear Creek in the middle, the tunnels and Idaho Springs on the west" data-months=\'{json.dumps(months)}\' data-series=\'{json.dumps(ser)}\' data-last="{months.index(lastdata)}" data-np="{NP}">
<path class="mtn far" d="M0,150 L90,84 L170,132 L250,70 L340,128 L430,92 L520,140 L610,100 L700,60 L800,40 L900,20 L1000,34 V300 H0z"/>
<circle class="sun" cx="120" cy="48" r="16"/>
<path class="mtn" d="{hill} V300 H0 z"/>
<path class="creek" d="M{XC0-30},{GY+16} q20,-7 40,0 t40,0 t40,0 t40,0 t40,0 t40,0 t40,0 t40,0 t30,0"/>
<path class="old" d="M{X0-40},{GY-8} H{XC1} C{XC1+90},{GY-8} {XC1+150},{GY-48} {X1-110},{GY-112} S{X1+10},{GY-136} {X1+40},{GY-138}"/>
<path class="tunnel" d="M232,{GY-2} v-40 a26,26 0 0 1 52,0 v40 z"/><path class="hole" d="M242,{GY-2} v-38 a16,16 0 0 1 32,0 v38 z"/>
<path id="fhwest" class="new" pathLength="100" d="M{XC0},{GY-18} H{X0-20}"/>
<path id="fheast" class="new" pathLength="100" d="{east_road}"/>
{piers}{decks}
<g class="lbl"><text x="{X0+30}" y="{GY+44}">Idaho Springs</text><text x="258" y="{GY-72}">Tunnels</text><text x="{XC0+6}" y="{GY+44}">Hidden Valley</text><text x="{XC1-8}" y="{GY+44}">US 6</text><text x="{X1-50}" y="{GY-150}">Top of Floyd Hill</text>
<text class="sec" x="{(X0+XC0)/2}" y="278">WEST <tspan id="fhpw"></tspan></text><text class="sec" x="{(XC0+XC1)/2}" y="278">CENTRAL <tspan id="fhpc"></tspan></text><text class="sec" x="{(XC1+X1)/2}" y="278">EAST <tspan id="fhpe"></tspan></text></g>
<path class="div" d="M{XC0},{GY+52} V290 M{XC1},{GY+52} V290"/>
</svg></div>
<p class="mnote">A cartoon, not a survey. Each section fills in step with the share of its contract CDOT has paid for; months after <span id="fhlast">{mon(max(k['asof'] for k in K))}</span> are a projection.</p></section>''')
# ---------- contracts
def spark(h):
    if len(h)<3: return ''
    pts=' '.join(f'{100*i/(len(h)-1):.1f},{30-28*min(1,v):.1f}' for i,(_,v) in enumerate(h))
    return f'<svg class="spk" viewBox="0 0 100 32" preserveAspectRatio="none" aria-hidden="true"><polyline points="{pts}"/></svg>'
def meter(p,cls): return f'<span class="pm"><i class="{cls}" style="width:{100*min(1,p):.0f}%"></i></span>' if p is not None else ''
if K:
    tr=''
    for k in K:
        verdict='Finished or nearly so' if (k['pp'] or 0)>=.95 else 'Contract period over; final payments outstanding' if (k['tp'] or 0)>=.95 else ('–' if not k['proj'] or not k['cend'] else (lambda late:f'{mon(k["proj"])} at the recent pace'+(f', about {late} months late' if late>1 else f', about {-late} months early' if late<-1 else ', on time'))(round((k['proj']-k['cend']).days/30.4)))
        tr+=f'<tr><th scope="row">{esc(k["label"])}<small>{mon(k["begin"]) if k["begin"] else ""} to {mon(k["cend"]) if k["cend"] else "?"}</small></th><td>{meter(k["tp"],"t")}{f"{k['tp']*100:.0f}%" if k["tp"] is not None else "–"}</td><td>{meter(k["pp"],"w")}{f"{k['pp']*100:.0f}%" if k["pp"] is not None else "–"}<small>${k["paid"]:.0f} of ${k["value"]:.0f} million</small></td><td>{spark(k["hist"])}</td><td>{verdict}<small><a href="{esc(k["url"])}">CDOT dashboard, {mon(k["asof"])}</a></small></td></tr>'
    out.append(f'<section class="panel"><h3>The four construction contracts</h3><div class="tfw"><table class="tf fhc"><thead><tr><th>Contract</th><th>Time used</th><th>Paid</th><th>Paid, month by month</th><th>Finish</th></tr></thead><tbody>{tr}</tbody></table></div></section>')
# ---------- latest from CDOT, and changes this page has noticed
ups=S.get('updates') or []; ch=S.get('changes') or []
if ups or ch:
    a=''.join(f'<li><a href="{esc(u["url"])}">{esc(u["title"].replace("I-70 Floyd Hill Project Update ",""))}</a></li>' for u in ups[:5])
    b=''.join(f'<li><time>{esc(c["date"])}</time> {esc(c["text"])}'+(f' <a href="{esc(c["url"])}">source</a>' if c.get('url') else '')+'</li>' for c in ch[:8])
    out.append('<section class="panel fhn">'+(f'<div><h3>CDOT weekly updates</h3><ul>{a}</ul></div>' if a else '')+(f'<div><h3>Changes noticed</h3><ul>{b}</ul></div>' if b else '<div><h3>Changes noticed</h3><p class="note">Nothing yet. A new dashboard, a new weekly update, or a change to CDOT\'s schedule or cost wording will be listed here.</p></div>')+'</section>')
# ---------- satellite
sat=[s for s in (S.get('sat') or []) if os.path.exists(s['file'])]
if sat:
    lab=lambda s:D(s['date']).strftime('%b %Y'); cur=sat[-1]
    btn=''.join(f'<button type="button" data-sat="{esc(s["file"])}" data-cap="{day(D(s["date"]))}" aria-pressed="{"true" if s is cur else "false"}">{lab(s)}</button>' for s in sat)
    out.append(f'<section class="panel"><h3>From orbit</h3><div class="picker fhsat"><button type="button" id="fhplay" class="play" aria-pressed="false">▶ Play</button>{btn}</div><figure class="fhimg"><img id="fhsat" src="{esc(cur["file"])}" loading="lazy" alt="Satellite picture of I-70 from eastern Idaho Springs to the top of Floyd Hill" width="1800" height="1120"><figcaption><span id="fhcap">{day(D(cur["date"]))}</span>. Idaho Springs is at the left, the top of Floyd Hill at the lower right. Sentinel-2, European Space Agency.</figcaption></figure></section>')
# ---------- cameras
cams=[c for c in (S.get('cams') or []) if c.get('img')]
if cams:
    out.append('<section class="panel"><h3>CDOT cameras in the work zone</h3><div class="camgrid">'+''.join(f'<figure class="cam"><img class="rimg" data-src="{esc(c["img"])}" alt="{esc(c["name"])}" width="640" height="360"><figcaption><p class="meta"><span>{esc(c["name"])}</span></p></figcaption></figure>' for c in cams[:9])+'</div></section>')
out.append('<p class="lede">Progress here is measured two ways, and neither is the amount of concrete in the ground. "Schedule used" is simply how much of the time between the start of construction and CDOT\'s completion year has passed; CDOT gives only the year 2029, so the bar assumes the end of that year. "Paid for" is the share of the four construction contracts that CDOT\'s monthly dashboards report as paid to the contractor; payments trail the work and the contracts are about three quarters of the total project cost. The finish estimate for each contract carries its last six months of payments forward at the same rate, which is crude: spending usually speeds up through the middle of a job and slows at the end. CDOT posts dashboards a few months in arrears. The cartoon is not drawn from plans or photographs: the number of bridge piers and deck spans shown is the paid share of the central contract spread over twelve piers, with piers leading the deck, and the two roadway sections simply fill from the US 6 end outward. Satellite pictures are from the European Sentinel-2 satellites at 10 metres a pixel, one clear picture kept per month.</p>')
out.append('</div>')
os.makedirs('data',exist_ok=True); open('data/floyd.html','w').write(''.join(out))
print('floydtab:',len(K),'contracts,',f'time {tpct*100:.0f}%,',f'paid {mpct*100:.0f}%' if mpct else 'no payments,',len(sat),'satellite pictures,',len(cams),'cameras')
