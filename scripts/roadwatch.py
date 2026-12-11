"""I-70 alerts for a travel day. The repository owner opens an issue titled "Watch I-70 today" (the traffic tab has a button
that fills it in). While it is open, each refresh comments on it with anything new on I-70 between Vail and Golden: full
closures, crashes and other incidents, traction or chain law starting, and drive-time delays passing 15, 30 and 45 minutes.
GitHub delivers each comment as a notification. The watch closes itself the next morning.

Without an open watch nothing is sent: the red banner on the page still shows a full closure, but no alert goes out.
Needs GH_TOKEN and the gh command, so it only runs in the workflow. State: history/roadwatch.json."""
import os,re,json,datetime,zoneinfo,subprocess
TZ=zoneinfo.ZoneInfo('America/Denver'); NOW=datetime.datetime.now(TZ)
if os.path.exists('data/road_alert_new.json'): os.remove('data/road_alert_new.json')   # closures are reported through the watch issue only
REPO=os.environ.get('GITHUB_REPOSITORY'); OWNER=os.environ.get('GITHUB_REPOSITORY_OWNER')
if not (REPO and OWNER and os.environ.get('GH_TOKEN')): print('roadwatch: not in the workflow, skipped'); raise SystemExit
def load(p,d):
    try: return json.load(open(p))
    except Exception: return d
def gh(*a):
    r=subprocess.run(['gh','api',*a],capture_output=True,text=True,timeout=60)
    if r.returncode: print('WARN roadwatch gh',' '.join(a)[:80],r.stderr.strip()[:160]); return None
    return json.loads(r.stdout) if r.stdout.strip() else {}
issues=[i for i in (gh(f'repos/{REPO}/issues?state=open&creator={OWNER}&per_page=100') or [])
        if re.match(r'\s*watch\s+i-?\s?70\b',i.get('title') or '',re.I) and 'pull_request' not in i and (i.get('user') or {}).get('login')==OWNER]
WF='history/roadwatch.json'; st=load(WF,{})
if not issues:
    if st: json.dump({},open(WF,'w'))
    print('roadwatch: no open I-70 watch'); raise SystemExit
R=load('data/roads.json',None); SITE=f'https://{OWNER}.github.io/{REPO.split("/")[1]}/#traffic'
# --- what is happening now: id -> one line
now={}
if R:
    for c in R.get('closures') or []: now['closed:'+str(c['id'])]='**I-70 CLOSED'+(' '+c['dir']+'bound' if c.get('dir') else '')+'** '+c['where'][:260]
    for x in R['i70']['incidents']:
        if x.get('closed'): continue
        now['inc:'+str(x['id'])]=f"**{x['type']}**"+(f" {x['dir']}bound" if x.get('dir') else '')+(f" near mile {x['mp']:g}" if x.get('mp') is not None else '')+': '+(x.get('msg') or '')[:220]
    for s in R['i70']['segs']:
        m=re.search(r'[^,]*(traction|chain)[^,]*',s.get('cond') or '',re.I)
        if m: now['law:'+s['id']]=f"**{'Chain' if 'chain' in m.group(0).lower() else 'Traction'} law** {s['name']}: {m.group(0).strip()}"
# --- drive-time delays on the two trips that matter, against the quickest time logged
delays={}
try:
    cols=json.load(open('history/traveltimes_cols.json')); rows=[r.strip().split(',') for r in open('history/traveltimes.csv') if r.strip()]
    fresh=(NOW-datetime.datetime.strptime(rows[-1][0],'%y%m%d%H%M').replace(tzinfo=TZ)).total_seconds()<75*60
    for label,name in (('Westbound, C-470 to the tunnel','070W260 DEN/C-470 (VMS) to Tunnel (east entrance)'),('Eastbound, Frisco to C-470','070E201 Frisco (VMS) to DEN/C-470'),('Eastbound, Vail to C-470','070E177 Vail (VMS) to DEN/C-470')):
        if name not in cols or not fresh: continue
        i=cols.index(name)+1; v=[int(r[i]) for r in rows if len(r)>i and r[i] and int(r[i])>0]
        cur=int(rows[-1][i]) if len(rows[-1])>i and rows[-1][i] and int(rows[-1][i])>0 else None
        if cur is not None and len(v)>=20: delays[label]=(cur,cur-min(v))
except Exception as e: print('WARN roadwatch delays',type(e).__name__,e)
hm=lambda m:f'{m//60}:{m%60:02d}' if m>=60 else f'{m} min'
def comment(n,body): gh(f'repos/{REPO}/issues/{n}/comments','-f','body='+body)
for i in issues:
    n=str(i['number']); made=datetime.datetime.fromisoformat(i['created_at'].replace('Z','+00:00')).astimezone(TZ); w=st.get(n)
    if not w:
        w=st[n]=dict(sent=list(now),tier={})
        lines=[f'- {v}' for k,v in now.items()] or (['- Nothing reported by CDOT right now.'] if R else ['- CDOT could not be read on this check.'])
        lines+=[f'- {lb}: {hm(c)}'+(f' (+{d} min)' if d>=5 else ' (clear)') for lb,(c,d) in delays.items()]
        for lb,(c,d) in delays.items(): w['tier'][lb]=d//15
        comment(n,'Watching **I-70 between Golden and Vail** until tomorrow morning. Right now:\n'+'\n'.join(lines)+f'\n\nI will comment here when something new is reported or a delay passes 15, 30 or 45 minutes. Checks run about every 30 minutes, 4 am to 11:30 pm while this watch is open.\n\n{SITE}')
    else:
        lines=[f'- {v}' for k,v in now.items() if k not in w['sent']]
        for lb,(c,d) in delays.items():
            t=min(d//15,3)
            if t>w['tier'].get(lb,0): lines.append(f'- **Delay** {lb}: {hm(c)}, about {d} min slower than a clear road')
            w['tier'][lb]=max(t,w['tier'].get(lb,0)) if t>=w['tier'].get(lb,0) else t   # falls back when traffic clears, so a second jam alerts again
        cleared=[k for k in w['sent'] if k.startswith('closed:') and k not in now] if R else []
        if cleared: lines.append('- **Reopened:** a full closure reported earlier is no longer listed by CDOT.')
        if R: w['sent']=[k for k in w['sent'] if k in now]+[k for k in now if k not in w['sent']]
        if lines: comment(n,f'@{OWNER} **I-70 update** ({NOW.strftime("%-I:%M %p").lower()} check)\n'+'\n'.join(lines)+f'\n\n{SITE}'); w['hits']=w.get('hits',0)+1
    if NOW.date()>made.date():
        comment(n,f'I-70 watch ended ({w.get("hits",0)} update{"s" if w.get("hits",0)!=1 else ""} sent). Open a new one from the traffic tab on your next travel day.')
        gh('-X','PATCH',f'repos/{REPO}/issues/{n}','-f','state=closed'); st.pop(n,None)
st={n:w for n,w in st.items() if any(str(i['number'])==n for i in issues)}
json.dump(st,open(WF,'w'),indent=0)
print('roadwatch:',len(st),'active I-70 watch(es),',len(now),'items now')
