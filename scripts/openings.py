"""Track first-time openings. history/seen.json holds every lift and trail ever seen open this season;
history/events.json is an append-only log of the check at which each one was first seen open."""
import json,os,html,datetime,collections
from passes import of,PL
esc=html.escape
S=json.load(open('data/status.json')); F=json.load(open('data/fetched.json'))
os.makedirs('history',exist_ok=True)
first=not os.path.exists('history/seen.json')
seen=json.load(open('history/seen.json')) if not first else {}
events=json.load(open('history/events.json')) if os.path.exists('history/events.json') else []
def dcls(d):
    d=(d or '').lower().replace('_',' ').replace('-',' ')
    if 'park' in d: return 'p'
    if any(w in d for w in('easi','easy','begin','green')): return 'g'
    if any(w in d for w in('black','expert','extreme','most','very','advanced')) and 'intermediate' not in d: return 'k'
    if any(w in d for w in('blue','inter','more')): return 'b'
    return 'u'
new=0
for k,r in S.items():
    if not r.get('trails'): continue
    cur={'lifts':{l['name']:None for l in r['lifts'] if l['open']},'trails':{t['name']:t.get('diff') for t in r['trails'] if t['open']}}
    had=seen.setdefault(k,{'lifts':[],'trails':[]})
    for kind in('lifts','trails'):
        for name,diff in cur[kind].items():
            if name in had[kind]: continue
            had[kind].append(name)
            if first: continue
            events.append(dict(t=F['at'],resort=k,rname=r['name'],kind=kind[:-1],item=name,diff=dcls(diff) if kind=='trails' else None)); new+=1
json.dump(seen,open('history/seen.json','w'),indent=0,sort_keys=True); json.dump(events,open('history/events.json','w'),indent=0)
# Render: newest day first, one block per resort and check, lifts first and bold.
groups=collections.OrderedDict()
for e in sorted(events,key=lambda e:e['t'],reverse=True):
    t=datetime.datetime.fromisoformat(e['t'])
    if (datetime.datetime.fromisoformat(F['at'])-t).days>45: continue
    groups.setdefault(t.date(),collections.OrderedDict()).setdefault((e['resort'],e['rname'],t.strftime('%-I:%M %p').lower()),[]).append(e)
out=[];resorts={}
for day,blocks in groups.items():
    nl=sum(1 for b in blocks.values() for e in b if e['kind']=='lift'); nt=sum(len(b) for b in blocks.values())-nl
    out.append(f'<section class="opday"><h3>{day.strftime("%A, %B %-d")} <span>{nl} new lift{"s" if nl!=1 else ""}, {nt} new run{"s" if nt!=1 else ""}</span></h3><div class="oplist">')
    for (k,name,tm),evs in sorted(blocks.items(),key=lambda kv:(kv[1][0]['t'],sum(e['kind']=='lift' for e in kv[1]),len(kv[1])),reverse=True):
        resorts[k]=name
        lifts=''.join(f'<li class="lift"><b>{esc(e["item"])}</b><span>lift</span></li>' for e in evs if e['kind']=='lift')
        runs=''.join(f'<li><i class="dot {e["diff"] or "u"}"></i>{esc(e["item"])}</li>' for e in sorted((e for e in evs if e['kind']=='trail'),key=lambda e:'gbkpu'.index(e['diff'] or 'u')))
        ps=of(k)
        out.append(f'<article class="op" data-pass="{ps}" data-resort="{k}"><div class="oph"><h2><a href="#{k}">{esc(name)}</a></h2><p class="meta"><span class="tag">{PL[ps]}</span><span>first seen open at the {tm} check</span></p></div><ul class="opitems">{lifts}{runs}</ul></article>')
    out.append('</div></section>')
opts=''.join(f'<option value="{k}">{esc(n)}</option>' for k,n in sorted(resorts.items(),key=lambda kv:kv[1]))
json.dump(dict(html=''.join(out),opts=opts,since=min((e['t'] for e in events),default=F['at'])[:10]),open('data/openings.json','w'))
print('openings:',new,'new,',len(events),'logged','(first run, baseline only)' if first else '')
