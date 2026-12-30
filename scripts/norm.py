import json,re,html,datetime
D='data/'
R={}
FAILED=[]
def cap(name,sub):
    for line in open(D+f'cap/{name}/log.txt'):
        p=line.strip().split(' ',2)
        if len(p)==3 and p[0].isdigit() and sub in p[2] and int(p[1])>0: return f'cap/{name}/{p[0]}.json'
    raise FileNotFoundError(f'{name}: no response matching {sub}')
def add(key,name,updated,src,lifts,trails):
    R[key]=dict(name=name,updated=updated,source=src,lifts=lifts,trails=trails)
def mp(res,key,name,src):
    L=[];T=[]
    for a in res['MountainAreas']:
        for t in a.get('Trails',[]): T.append(dict(name=t['Name'],open=t['StatusEnglish']=='open',diff=t.get('Difficulty'),area=a['Name']))
        for l in a.get('Lifts',[]): L.append(dict(name=l['Name'],open=l['StatusEnglish'] in('open','scheduled') or l.get('StatusId')==0))   # Winter Park keeps the word 'closed' on lifts running today until late morning; StatusId 0 is the site's 'open today' dot
    add(key,name,res['LastUpdate'],src,L,T)
try:
    mp(json.load(open(D+'rs/winterpark.json')),'winterpark','Winter Park','https://www.winterparkresort.com/the-mountain/mountain-report#lift-and-trail-status')
except Exception as e: FAILED.append(('winterpark',str(e)))
try:
    mp(json.load(open(D+'rs/steamboat.json')),'steamboat','Steamboat','https://www.steamboat.com/the-mountain/mountain-report#lift-and-trail-status')
except Exception as e: FAILED.append(('steamboat',str(e)))
try:
    mp(json.load(open(D+cap('abasin','mtnpowder.com/feed')))['Resorts'][0],'arapahoebasin','Arapahoe Basin','https://www.arapahoebasin.com/snow-report/#terrainAndLiftStatus')
except Exception as e: FAILED.append(('mtnpowder.com/feed',str(e)))
# Epic
ED={1:'Beginner',2:'Intermediate',3:'Advanced',4:'Expert',5:'Terrain Park'}
for key,name,f,src in [('vail','Vail','epic_vail','https://www.vail.com/the-mountain/mountain-conditions/terrain-and-lift-status.aspx'),('breckenridge','Breckenridge','epic_breckenridge','https://www.breckenridge.com/the-mountain/mountain-conditions/terrain-and-lift-status.aspx'),('keystone','Keystone','epic_keystoneresort','https://www.keystoneresort.com/the-mountain/mountain-conditions/terrain-and-lift-status.aspx'),('beavercreek','Beaver Creek','epic_beavercreek','https://www.beavercreek.com/the-mountain/mountain-conditions/terrain-and-lift-status.aspx'),('crestedbutte','Crested Butte','crestedbutte','https://www.skicb.com/the-mountain/mountain-conditions/lift-and-terrain-status.aspx')]:
  try:
        h=open(D+f'rs/{f}.html',errors='ignore').read()
        i=h.find('FR.TerrainStatusFeed = ')+len('FR.TerrainStatusFeed = ')
        d,_=json.JSONDecoder().raw_decode(h[i:])
        ts=int(re.search(r'\d+',d['Date']).group())/1000
        L=[];T=[]
        for a in d['GroomingAreas']:
            if 'Summer' in a['Name']: continue
            for t in a['Trails']: T.append(dict(name=t['Name'],open=t['IsOpen'],diff=ED.get(t['Difficulty']),area=a['Name']))
            for l in a['Lifts']: L.append(dict(name=l['Name'],open=str(l.get('Status')) in ('1','3'), raw=l.get('Status')))
        add(key,name,datetime.datetime.fromtimestamp(ts,datetime.timezone(datetime.timedelta(hours=-7))).isoformat(),src,L,T)
  except Exception as e: FAILED.append((key,str(e)))
# Powdr
for key,name,f,src in [('copper','Copper Mountain',cap('copper','dor/lift-trail-report'),'https://www.coppercolorado.com/the-mountain/trail-lift-info/winter-trail-report'),('eldora','Eldora',cap('eldora','dor/lift-trail-report'),'https://www.eldora.com/the-mountain/current-conditions/trail-lift-status/')]:
  try:
        d=json.load(open(D+f))
        L=[dict(name=l['name'],open=l['status']=='open') for l in d['lift'] if l.get('season')=='winter']
        T=[dict(name=t['name'],open=t['status']=='open',diff=t.get('difficulty'),area=(t.get('sector') or {}).get('name')) for t in d['trail'] if t.get('season')=='winter' and t.get('type')!='uphill_route' and (t.get('sector') or {}).get('name')!='Uphill Trails']
        up=max([x.get('updated',0) for x in d['lift']+d['trail']])
        add(key,name,datetime.datetime.fromtimestamp(up,datetime.timezone(datetime.timedelta(hours=-7))).isoformat(),src,L,T)
  except Exception as e: FAILED.append((key,str(e)))
# Aspen
for key,name,g,l,src in [(k,n,(lambda k=k:cap(k+'_groom','GroomingReport/Feed')),(lambda k=k:cap(k,'LiftStatus/Feed')),f'https://www.aspensnowmass.com/four-mountains/{u}/lift-status') for k,n,u in (('aspenmountain','Aspen Mountain','aspen-mountain'),('snowmass','Snowmass','snowmass'),('aspenhighlands','Aspen Highlands','aspen-highlands'),('buttermilk','Buttermilk','buttermilk'))]:
  try:
        gd=json.load(open(D+g())); ld=json.load(open(D+l()))
        T=[dict(name=t['name'],open=bool(t['isOpen'] or t['isDayOpen']),diff=t['difficulty'],area=a['name']) for a in gd['areas'] for t in a['trails']]
        L=[dict(name=x['liftName'],open=x['status']=='Open') for x in ld['liftStatuses']]
        add(key,name,ld.get('lastUpdated') or 'page read',src,L,T)
  except Exception as e: FAILED.append((key,str(e)))
# Loveland
try:
    h=open(D+'rs/loveland.html',errors='ignore').read()
    L=[];T=[]
    for m in re.finditer(r'<h2[^>]*tablepress-table-name[^>]*>(.*?)</h2>(.*?)</table>',h,re.S):
        title=html.unescape(m.group(1)); 
        mm=re.match(r'(.*?)\s*[-–]\s*(OPEN|CLOSED|ON HOLD.*|.*)$',title)
        if mm and mm.group(2): L.append(dict(name=mm.group(1).strip(),open=mm.group(2).strip().upper()=='OPEN',raw=mm.group(2)))
        for row in re.findall(r'<tr[^>]*>(.*?)</tr>',m.group(2),re.S):
            tds=re.findall(r'<td[^>]*>(.*?)</td>',row,re.S)
            if len(tds)<3: continue
            nm=html.unescape(re.sub(r'<[^>]+>','',tds[2])).strip()
            if not nm: continue
            df=re.search(r'icon_(beginner|more_difficult|most_difficult|expert|[a-z_]+)\.png',tds[0])
            T.append(dict(name=nm,open='icon_open' in tds[1],diff=df.group(1) if df else None,area=mm.group(1).strip() if mm else title))
    add('loveland','Loveland','page read','https://skiloveland.com/trail-lift-report/',L,T)
except Exception as e: FAILED.append(('Loveland',str(e)))
# Monarch
try:
    h=open(D+'cap/monarch/page.html',errors='ignore').read()
    txt=open(D+'cap/monarch/text.txt').read()
    L=[dict(name=a,open=b=='Open') for a,b in re.findall(r'^(.+?)\t(Open|Closed)$',txt,re.M)]
    T=[]
    for row in re.findall(r'<tr[^>]*>(.*?)</tr>',h,re.S):
        tds=re.findall(r'<td[^>]*data-label="([^"]*)"[^>]*>(.*?)</td>',row,re.S)
        if not tds: continue
        dd=dict(tds)
        if 'Trail' not in dd: continue
        T.append(dict(name=html.unescape(re.sub(r'<[^>]+>','',dd['Trail'])).strip(),open='Open' in dd.get('Status',''),diff={'#4CAF50':'green','#2196F3':'blue','#000000':'black'}.get((re.search(r'fill="(#[0-9A-Fa-f]{6})"',dd.get('Difficulty','')) or [None,None])[1]),raw0={k:re.sub(r'\s+',' ',re.sub(r'<path[^>]*>','',v))[:200] for k,v in dd.items() if k!='Trail'}))
    for t in T: t.pop('raw0',None)
    mu=re.search(r'Last Updated: (.*)',txt).group(1)
    add('monarch','Monarch',mu,'https://skimonarch.com/conditions/',L,T)
except Exception as e: FAILED.append(('Monarch',str(e)))
# Purgatory
try:
    h=open(D+'cap/purgatory/page.html',errors='ignore').read()
    L=[];T=[]
    def sec(a,b):
        i=h.find('id="%s"'%a); j=h.find('id="%s"'%b,i+1) if b else len(h); return h[i:j]
    for tab,lst in [(sec('m-tab-lifts','m-tab-trails'),L),(sec('m-tab-trails','m-tab-terrain'),T)]:
        for p in re.split(r'<li class="m-accordion">',tab)[1:]:
            hd=re.search(r'<h3[^>]*>(.*?)</h3>',p,re.S); area=html.unescape(re.sub(r'<[^>]+>','',hd.group(1))).strip() if hd else ''
            for m in re.finditer(r'<li class="m-filter-target ([^"]*)">.*?<h4[^>]*>(.*?)</h4>',p,re.S):
                cls=m.group(1); nm=html.unescape(re.sub(r'<[^>]+>','',m.group(2))).strip()
                df=re.search(r'm-filter-value-(green|blue|double-black|black)',cls)
                lst.append(dict(name=nm,open='m-filter-value-open' in cls,diff=df.group(1) if df else None,area=area))
    if not L:
        for m in re.finditer(r'<li class="m-filter-target ([^"]*)">.*?<h4[^>]*>(.*?)</h4>',sec('m-tab-lifts','m-tab-trails'),re.S):
            L.append(dict(name=html.unescape(re.sub(r'<[^>]+>','',m.group(2))).strip(),open='m-filter-value-open' in m.group(1)))
    add('purgatory','Purgatory','page read','https://www.purgatory.ski/snow-report/',L,T)
except Exception as e: FAILED.append(('Purgatory',str(e)))
json.dump(R,open(D+'status.json','w'),indent=1)
for k,v in R.items():
    if k.startswith('_'): print(k,json.dumps(v)[:1500]); continue
    print(f"{k:14} upd={str(v['updated'])[:25]:25} lifts {sum(l['open'] for l in v['lifts'])}/{len(v['lifts'])} trails {sum(bool(t.get('open')) for t in v['trails'])}/{len(v['trails'])}  openlifts={[l['name'] for l in v['lifts'] if l['open']][:8]}")

json.dump(FAILED,open(D+'failed.json','w'))
for f in FAILED: print('FAILED',f)