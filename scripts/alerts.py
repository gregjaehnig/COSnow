"""Watch-list alerts: content/alerts.json names trails ("trail") or lifts ("lift") to watch. The first refresh that sees one open records it in
history/alerts.json and writes data/alert_new.json, which the workflow turns into a phone notification."""
import json,os,re,html,datetime
S=json.load(open('data/status.json')); F=json.load(open('data/fetched.json'))
W=json.load(open('content/alerts.json')) if os.path.exists('content/alerts.json') else []
st=json.load(open('history/alerts.json')) if os.path.exists('history/alerts.json') else {}
norm=lambda s:re.sub(r'[^a-z0-9]+',' ',s.lower()).strip()
_now=datetime.datetime.fromisoformat(F['at'])
SEASON=_now.replace(year=_now.year-(_now.month<9),month=9,day=1,hour=0,minute=0,second=0,microsecond=0)   # a ski season runs from September 1
new=[];banner=[]
for w in W:
    kind='lifts' if w.get('lift') else 'trails'; name=w.get('lift') or w['trail']
    key=w['resort']+'|'+('lift:' if kind=='lifts' else '')+norm(name); r=S.get(w['resort']) or {}
    hit=[t for t in r.get(kind,[]) if norm(t['name'])==norm(name)]
    is_open=any(t['open'] for t in hit)
    if key in st and datetime.datetime.fromisoformat(st[key]['opened'])<SEASON: del st[key]   # opened in an earlier season: watch for it again
    if is_open and key not in st:
        st[key]=dict(opened=F['at'],label=F['label'],trail=name,resort=r.get('name',w['resort'])); new.append(st[key])
    if key in st and is_open and not st[key].get('dismissed'):   # dismissed: the owner closed this alert
        age=(datetime.datetime.fromisoformat(F['at'])-datetime.datetime.fromisoformat(st[key]['opened'])).total_seconds()/3600
        if age<=48: banner.append(st[key])   # the siren stays up for two days after the opening is first seen
    if not hit and r: print('WARN alert: no',kind[:-1],'named',name,'at',w['resort'])
os.makedirs('history',exist_ok=True); json.dump(st,open('history/alerts.json','w'),indent=1)
if new: json.dump(new,open('data/alert_new.json','w'))
elif os.path.exists('data/alert_new.json'): os.remove('data/alert_new.json')
esc=html.escape
open('data/banner.html','w').write(''.join(f'<div class="siren" role="alert"><span class="lamp" aria-hidden="true"></span><p><b>{esc(b["trail"])} is open</b> at {esc(b["resort"])}. First seen open {esc(b["label"])}.</p><span class="lamp" aria-hidden="true"></span></div>' for b in banner))
print('alerts:',len(W),'watched,',len(new),'new,',len(banner),'on the banner')
