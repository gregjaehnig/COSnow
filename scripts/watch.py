"""Two things for the new-openings tab.

1. What the resorts are saying: searches the text of the resort pages this refresh already downloaded for sentences about
   ropes dropping or terrain about to open. A sentence is shown for three days from the refresh that first saw it; whatever
   is on a page the first time it is read is taken as standing text and never shown. State: history/said.json.

2. Watch one resort for the day: the repository owner opens an issue titled "Watch <resort> today" (the page has a button
   that fills it in). While it is open, each refresh comments on it with any lift or run newly seen open at that resort
   and any new opening sentence, which GitHub delivers as a phone notification. The watch closes itself at 5 pm.
   Needs GH_TOKEN and the gh command, so it only runs in the workflow. State: history/watch.json."""
import os,re,json,glob,html,hashlib,datetime,zoneinfo,subprocess
TZ=zoneinfo.ZoneInfo('America/Denver'); NOW=datetime.datetime.now(TZ); esc=html.escape
def load(p,d):
    try: return json.load(open(p))
    except Exception: return d
S=load('data/status.json',{}); W=load('data/weather.json',{}); EV=load('history/events.json',[])
NAMES={k:v['name'] for k,v in W.items()}; NAMES.update({k:v['name'] for k,v in S.items() if v.get('name')})
norm=lambda s:re.sub(r'[^a-z0-9]+','',s.lower())

# ---------- 1. what the resorts are saying
PH=re.compile(r"rope[- ]?drop|ropes? (?:will |to |have |has |are |is )?(?:be )?drop|drop(?:ping|ped|s)? (?:the |a |more )?ropes?|(?:will|to|may|might|could|should) (?:be )?open(?:ing)? (?:today|tomorrow|this|on|by|at|for|soon|later|monday|tuesday|wednesday|thursday|friday|saturday|sunday)|open(?:s|ing) (?:today|tomorrow|this (?:morning|afternoon|weekend|week)|on (?:mon|tue|wed|thu|fri|sat|sun)|soon|later)|(?:plan|hope|expect|aim|look)(?:s|ning|ing|ed)? to (?:open|drop)|new terrain|now open|opened (?:today|this morning|yesterday)",re.I)
ALIAS={'abasin':'arapahoebasin','epic_vail':'vail','epic_beavercreek':'beavercreek','epic_breckenridge':'breckenridge','epic_keystoneresort':'keystone'}
def texts():
    for f in sorted(glob.glob('data/rs/*')+glob.glob('data/cap/*/text.txt')):
        base=os.path.basename(os.path.dirname(f)) if f.endswith('text.txt') else os.path.splitext(os.path.basename(f))[0]
        k=ALIAS.get(base.replace('_groom',''),base.replace('_groom',''))
        if k not in NAMES: continue
        try: s=open(f,errors='ignore').read()
        except Exception: continue
        if f.endswith('.html'): s=re.sub(r'(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>',' ',s)
        if f.endswith('.json'): s=s.replace('\\n','\n').replace('\\"','"').replace('","','"\n"')
        s=html.unescape(html.unescape(re.sub(r'<[^>]+>','\n',s))).replace('\xa0',' ')
        yield k,s
import difflib
_sk=lambda t:re.sub(r'\d+','#',t.lower())
def alike(a,b):
    """Two sentences that say the same thing with small edits: a count that went up, a lift added to a list."""
    return difflib.SequenceMatcher(None,_sk(a),_sk(b)).ratio()>=0.72
found={}
for k,s in texts():
    for seg in re.split(r'[\n\r]+|(?<=[.!?])\s+',s):
        seg=' '.join(seg.split()).strip(' "')
        if 30<=len(seg)<=320 and PH.search(seg) and not re.search(r'[{}<>\\]|https?:',seg): found.setdefault(k,{})[hashlib.sha1(norm(seg).encode()).hexdigest()[:12]]=seg
SF='history/said.json'; said=load(SF,{}); stamp=NOW.isoformat(timespec='minutes')
for k,hits in found.items():
    first=k not in said; d=said.setdefault(k,{})
    for h,seg in hits.items():
        if h in d: d[h]['last']=stamp
        else:
            old=[v for v in d.values() if alike(v['s'],seg)]   # a reworded or renumbered version of a sentence already seen
            d[h]=dict(s=seg,first=stamp,last=stamp,base=first or (bool(old) and all(v.get('base') for v in old)),rev=bool(old))
for k in said:   # forget sentences gone from the page for two weeks
    said[k]={h:v for h,v in said[k].items() if (NOW-datetime.datetime.fromisoformat(v['last'])).days<14}
os.makedirs('history',exist_ok=True); json.dump(said,open(SF,'w'),indent=0,ensure_ascii=False)
cand=sorted(((v['first'],k,v['s']) for k,d in said.items() for v in d.values() if not v.get('base') and (NOW-datetime.datetime.fromisoformat(v['first'])).days<3 and (NOW-datetime.datetime.fromisoformat(v['last'])).total_seconds()<86400),reverse=True)
fresh=[]   # newest wording of each update only; earlier versions of the same sentence are folded into it
for t,k,x in cand:
    if not any(k==k2 and alike(x,x2) for _,k2,x2 in fresh): fresh.append((t,k,x))
def when(t):
    t=datetime.datetime.fromisoformat(t); return t.strftime('%a ')+t.strftime('%-I:%M %p').lower()
out=''
if fresh:
    out='<section class="said"><h3>What the resorts are saying</h3><p class="lede">Sentences about ropes dropping or terrain about to open, found in the resorts\' own report pages in the last three days. Read from the pages this site already checks, not from social media.</p><ul>'+''.join(f'<li data-resort="{k}"><b>{esc(NAMES[k])}</b> <span class="dim">{when(t)}</span><br>{esc(s)}</li>' for t,k,s in fresh[:30])+'</ul></section>'
open('data/said.html','w').write(out)
print('watch: opening sentences',{k:len(v) for k,v in found.items()},'| shown',len(fresh))

# ---------- 2. watch one resort for the day
REPO=os.environ.get('GITHUB_REPOSITORY'); OWNER=os.environ.get('GITHUB_REPOSITORY_OWNER')
if not (REPO and OWNER and os.environ.get('GH_TOKEN')): print('watch: not in the workflow, issue watch skipped'); raise SystemExit
def gh(*a,inp=None):
    r=subprocess.run(['gh','api',*a],capture_output=True,text=True,input=inp,timeout=60)
    if r.returncode: print('WARN watch gh',' '.join(a)[:80],r.stderr.strip()[:160]); return None
    return json.loads(r.stdout) if r.stdout.strip() else {}
def comment(n,body): gh(f'repos/{REPO}/issues/{n}/comments','-f','body='+body)
def close(n): gh('-X','PATCH',f'repos/{REPO}/issues/{n}','-f','state=closed')
issues=gh(f'repos/{REPO}/issues?state=open&creator={OWNER}&per_page=100') or []
WF='history/watch.json'; st=load(WF,{}); SITE=f'https://{OWNER}.github.io/{REPO.split("/")[1]}/'
def find(name):
    n=norm(name)
    for k,v in NAMES.items():
        if n in (norm(k),norm(v)): return k
    c=[k for k,v in NAMES.items() if n and (n in norm(v) or norm(v) in n or n in norm(k))]
    return c[0] if len(c)==1 else None
for i in issues:
    m=re.match(r'\s*watch\s+(.+?)(?:\s+today)?\s*$',i.get('title') or '',re.I)
    if not m or re.match(r'i-?\s?70\b',m.group(1),re.I) or 'pull_request' in i or (i.get('user') or {}).get('login')!=OWNER: continue   # "Watch I-70 today" belongs to scripts/roadwatch.py
    n=str(i['number']); made=datetime.datetime.fromisoformat(i['created_at'].replace('Z','+00:00')).astimezone(TZ); k=find(m.group(1))
    if not k:
        comment(n,f'I could not match "{m.group(1)}" to a resort. Use the Watch button on the new-openings tab, or one of: '+', '.join(sorted(NAMES.values()))+'.'); close(n); continue
    name=NAMES[k]; w=st.get(n)
    if not w:
        w=st[n]=dict(resort=k,since=made.isoformat(timespec='minutes'),sent=[])
        r=S.get(k) or {}
        if r.get('trails'):
            now=f"Open right now: {sum(l['open'] for l in r['lifts'])} of {len(r['lifts'])} lifts and {sum(t['open'] for t in r['trails'])} of {len(r['trails'])} runs."
            how='I will comment here when a lift or run is seen open for the first time this season, or when the resort\'s report mentions an opening.'
        else:
            now='This site cannot read lift and run status for this resort.'; how='I will comment here only if the resort\'s report text mentions an opening, which may be never.'
        comment(n,f'Watching **{name}** until 5 pm today. {now} {how} Checks run about every 30 minutes, so expect some delay after the rope actually drops.')
    since=datetime.datetime.fromisoformat(w['since']); lines=[]
    ev=[e for e in EV if e['resort']==k and datetime.datetime.fromisoformat(e['t'])>since and e['t']+e['item'] not in w['sent']]
    lifts=[e['item'] for e in ev if e['kind']=='lift']; runs=[e['item'] for e in ev if e['kind']=='trail']
    if lifts: lines.append('- **Lift'+('s' if len(lifts)>1 else '')+':** '+', '.join(lifts))
    if runs: lines.append('- **Run'+('s' if len(runs)>1 else '')+':** '+', '.join(runs))
    sy=[(h,v) for h,v in (said.get(k) or {}).items() if not v.get('base') and not v.get('rev') and datetime.datetime.fromisoformat(v['first'])>since and h not in w['sent']]   # a small rewording of something already reported is not sent again
    lines+=[f'- **From the resort\'s report:** "{v["s"]}"' for h,v in sy]
    if lines:
        comment(n,f'@{OWNER} **New at {name}** ({NOW.strftime("%-I:%M %p").lower()} check)\n'+'\n'.join(lines)+f'\n\n{SITE}#{k}')
        w['sent']+=[e['t']+e['item'] for e in ev]+[h for h,_ in sy]; w['hits']=w.get('hits',0)+1
    if NOW.date()>made.date() or NOW.hour>=17:
        comment(n,f'Watch on {name} has ended for the day ({w.get("hits",0)} alert{"s" if w.get("hits",0)!=1 else ""} sent). Open a new one tomorrow from the page.'); close(n); st.pop(n,None)
st={n:w for n,w in st.items() if any(str(i['number'])==n for i in issues)}
json.dump(st,open(WF,'w'),indent=0)
print('watch:',len(st),'active watch issue(s)')
