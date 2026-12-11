"""CDOT (COtrip) incidents, closures and road conditions for the traffic tab. Needs COTRIP_API_KEY; writes data/roads.json.

A full closure of I-70 between Vail and Golden also goes on the red banner (data/banner.html) and, the first time it is
seen, into data/road_alert_new.json, which the workflow turns into a phone notification."""
import os,sys,json,re,html,datetime,zoneinfo,urllib.request
KEY=os.environ.get('COTRIP_API_KEY','').strip()
TZ=zoneinfo.ZoneInfo('America/Denver'); NOW=datetime.datetime.now(TZ)
if os.path.exists('data/roads.json'): os.remove('data/roads.json')
if os.path.exists('data/road_alert_new.json'): os.remove('data/road_alert_new.json')
if not KEY: print('roads: no COTRIP_API_KEY, skipped'); sys.exit(0)
def get(ep):
    try:
        d=json.loads(urllib.request.urlopen(f'https://data.cotrip.org/api/v1/{ep}?apiKey={KEY}&limit=1000',timeout=60).read())
        items=d.get('features') if isinstance(d,dict) else d
        return [(x.get('properties') or x) for x in (items or []) if isinstance(x,dict)]
    except Exception as e: print('WARN roads',ep,type(e).__name__,str(e).replace(KEY,'***')[:200]); return None
INC,COND,PLAN=get('incidents'),get('roadConditions'),get('plannedEvents')
if INC is None and COND is None: sys.exit(0)
# roads watched besides I-70: (route, from mile, to mile, label). Mile ranges are approximate.
I70=(170,262)
OTHER=[('US 40',130,258,'US 40: Empire, Berthoud Pass, Winter Park, Steamboat'),('US 6',208,230,'US 6: Loveland Pass and Keystone'),('US 6',257,272,'US 6: Clear Creek Canyon'),
       ('CO 9',64,102,'CO 9: Frisco, Breckenridge, Hoosier Pass'),('US 285',183,250,'US 285: Fairplay to C-470'),('CO 91',0,23,'CO 91: Copper to Leadville'),
       ('US 24',143,180,'US 24: Minturn, Ski Cooper, Leadville'),('CO 82',0,45,'CO 82: Glenwood Springs to Aspen'),('CO 119',20,45,'CO 119: Boulder Canyon to Nederland')]
def route(p):
    m=re.match(r'\s*(I|US|CO)[- ]?(\d+)',str(p.get('routeName') or ''))
    return f'{m.group(1)} {m.group(2)}'.replace('I ','I-') if m else ''
def miles(p):
    v=[x for x in (p.get('marker'),p.get('startMarker'),p.get('endMarker'),p.get('primaryMP'),p.get('secondaryMP')) if isinstance(x,(int,float))]
    return (min(v),max(v)) if v else None
def within(p,rt,a,b):
    m=miles(p); return route(p)==rt and m is not None and m[1]>=a and m[0]<=b
def when(s):
    try: t=datetime.datetime.fromisoformat(str(s).replace('Z','+00:00')).astimezone(TZ); return t.strftime('%-I:%M %p').lower()+('' if t.date()==NOW.date() else t.strftime(' %a %b ')+str(t.day))
    except Exception: return ''
def all_lanes_closed(p):
    """CDOT gives closed lanes as a hex mask: bit 0 and bit 15 are the shoulders, the bits between are through lanes."""
    for l in p.get('laneImpacts') or []:
        try: n=bin(int(str(l.get('laneClosures') or '0'),16)&0x7FFE).count('1')
        except ValueError: n=0
        if l.get('laneCount') and n>=l['laneCount']: return l.get('direction') or True
    return False
def full_closure(p):
    msg=str(p.get('travelerInformationMessage') or ''); low=msg.lower()
    if 'reopen' in low or re.search(r'ramp[^.]*\bclosed',low) or str(p.get('status','')).lower()=='event cleared': return False
    if re.search(r'closure|road closed',str(p.get('type') or ''),re.I): return True
    if re.search(r'\b(road|roadway|highway|interstate|all lanes|both directions|eastbound|westbound)\b[^.]*\bclosed\b',low) and not re.search(r'(shoulder|\b(left|right|center|one|two|three)\s+lanes?)[^.]*closed',low): return True
    return bool(all_lanes_closed(p))
def inc(p):
    m=miles(p); return dict(id=p.get('id'),type=p.get('type') or 'Incident',dir=(p.get('direction') or '').lower(),mp=round(sum(m)/2,1) if m else None,msg=str(p.get('travelerInformationMessage') or '').strip(),since=when(p.get('startTime')),updated=when(p.get('lastUpdated')),severity=p.get('severity'),closed=full_closure(p))
live=[p for p in (INC or []) if str(p.get('status','')).lower()!='event cleared']
def active_now(p):
    for s in p.get('schedule') or []:
        try:
            if datetime.datetime.fromisoformat(s['startTime'].replace('Z','+00:00'))<=NOW<=datetime.datetime.fromisoformat(s['endTime'].replace('Z','+00:00')): return True
        except Exception: pass
    return False
plan=[p for p in (PLAN or []) if active_now(p) and not re.search(r'shoulders? closed',str(p.get('travelerInformationMessage') or ''),re.I)]
clean=lambda s:re.sub(r'^[0-9][0-9a-z]*(-[0-9]+[a-z]*)?\s*(-\s*)?','',str(s)).strip()
def seg(p):
    cs=p.get('currentConditions') or []
    cond=[clean(c.get('conditionDescription')) for c in cs if 'forecast' not in str(c.get('conditionDescription')).lower()]
    fx=next((str(c.get('additionalData')) for c in cs if 'forecast' in str(c.get('conditionDescription')).lower() and c.get('additionalData')),'')
    m=miles(p); name=re.sub(r'^[^,]*,\s*between\s*','',str(p.get('name') or ''))
    return dict(id=str(p.get('id')),a=m[0],b=m[1],name=name,cond=', '.join(x for x in cond if x) or 'no report',fx=fx,closed=any('closed' in x.lower() for x in cond))
out=dict(at=NOW.strftime('%-I:%M %p').lower(),
    i70=dict(incidents=sorted([inc(p) for p in live if within(p,'I-70',*I70)],key=lambda x:(not x['closed'],-(x['mp'] or 0))),
             planned=[dict(inc(p),type='Planned '+str(p.get('type') or 'work').lower()) for p in plan if within(p,'I-70',*I70)],
             segs=sorted([seg(p) for p in (COND or []) if within(p,'I-70',*I70)],key=lambda s:-s['a'])),
    others=[dict(label=lb,incidents=[inc(p) for p in live+plan if within(p,rt,a,b)],segs=sorted([seg(p) for p in (COND or []) if within(p,rt,a,b)],key=lambda s:s['a'])) for rt,a,b,lb in OTHER])
# --- full closures of I-70: banner while active, one phone alert when first seen
cl=[dict(id=x['id'],where=x['msg'],dir=x['dir'],mp=x['mp'],since=x['since']) for x in out['i70']['incidents'] if x['closed']]   # planned roadwork closures are listed, but raise no banner or alert
cl+=[dict(id='cond'+s['id'],where=s['name']+' (mile '+str(round(s['a']))+' to '+str(round(s['b']))+'). '+s['cond'].capitalize()+'.',dir='',mp=round((s['a']+s['b'])/2,1),since='') for s in out['i70']['segs'] if s['closed']]
out['closures']=cl
SF='history/road_alerts.json'; st=json.load(open(SF)) if os.path.exists(SF) else {}
new=[c for c in cl if c['id'] not in st]
for c in new: st[c['id']]=NOW.isoformat(timespec='minutes')
st={k:v for k,v in st.items() if (NOW-datetime.datetime.fromisoformat(v)).days<14}   # forget old ones
json.dump(st,open(SF,'w'),indent=1)
if new: json.dump([dict(dir=(c['dir']+'bound ' if c['dir'] else ''),where=c['where'][:300]) for c in new],open('data/road_alert_new.json','w'))
esc=html.escape
def road_banner(cl):
    """One slim red bar for every full closure: a one-line summary that opens on a tap, and a large X that dismisses it
    until the list of closures changes."""
    dirs={c['dir'] for c in cl if c['dir']}
    head='I-70 closed'+(f' {next(iter(dirs))}bound' if len(dirs)==1 and all(c['dir'] for c in cl) else '')
    def item(c):
        w=c['where']; first=re.split(r'(?<=[a-z0-9)])\.\s',w,1)[0].rstrip('.')
        cause=re.search(r'due to (?:an? )?([^.]+)',w,re.I); note=re.search(r'Comment:\s*([^.]+)',w)
        txt=first+(f' ({cause.group(1).strip()})' if cause else '')+(f'. {note.group(1).strip().capitalize()}' if note else '')
        return f'<li>{(esc(c["dir"]).capitalize()+"bound: ") if c["dir"] and len(dirs)>1 else ""}{esc(txt[:240])}. <a href="#traffic">Details and detours</a></li>'
    key=esc('|'.join(sorted(str(c['id']) for c in cl)))
    n=f'{len(cl)} closures' if len(cl)>1 else 'tap for details'
    return (f'<div class="rdbar" role="alert" data-key="{key}"><button type="button" class="rdsum" aria-expanded="false"><span class="lamp" aria-hidden="true"></span><b>{esc(head)}</b><span class="rdn">{n}</span></button>'
            f'<button type="button" class="rdx" aria-label="Dismiss this warning">×</button><ul class="rdmore" hidden>{"".join(item(c) for c in cl)}</ul></div>')
if cl and os.path.exists('data/banner.html'): open('data/banner.html','a').write(road_banner(cl))
json.dump(out,open('data/roads.json','w'))
print('roads:',len(out['i70']['incidents']),'I-70 incidents,',len(cl),'closures,',len(new),'new,',len(out['i70']['segs']),'I-70 condition segments,',sum(len(o['incidents']) for o in out['others']),'incidents on other roads')
