import json,re,math,html,collections,unicodedata
D='data/'
S=json.load(open(D+'status.json')); S={k:v for k,v in S.items() if not k.startswith('_')}
OS=json.load(open(D+'os/locs.json'))
runs=[r for r in json.load(open('geo/runs.json')) if 'downhill' in (r['properties'].get('uses') or [])]
lifts=json.load(open('geo/lifts.json'))
# runs the map data lacks, traced by hand from a resort's own trail map: approximate positions (content/extra_runs/)
import glob as _glob
for _f in sorted(_glob.glob('content/extra_runs/*.json')): runs+=json.load(open(_f))
AREA={'winterpark':['Winter Park Resort'],'steamboat':['Steamboat Ski Resort'],'arapahoebasin':['Arapahoe Basin'],'vail':['Vail'],'breckenridge':['Breckenridge Ski Resort'],'keystone':['Keystone'],'beavercreek':['Beaver Creek Resort (Arrowhead Mountain)'],'crestedbutte':['Crested Butte Mountain Resort'],'copper':['Copper Mountain'],'eldora':['Eldora'],'aspenmountain':['Aspen Mountain'],'snowmass':['Aspen Snowmass'],'loveland':['Loveland Basin Ski Area','Loveland Valley Ski Area'],'monarch':['Monarch Mountain'],'purgatory':['Purgatory Resort'],'wolfcreekcolorado':['Wolf Creek Ski Area'],'aspenhighlands':['Aspen Highlands'],'buttermilk':['Buttermilk']}
WC=(OS.get('wolfcreekcolorado') or {}).get('resort_report') or {}
if (WC.get('percent_open') or 0)>=0.99: S['wolfcreekcolorado']=dict(name='Wolf Creek',updated=OS['wolfcreekcolorado']['resort_report']['display_at_local_label'],source=OS['wolfcreekcolorado']['terrain_status_url'],lifts=[],trails=[],allopen=True)
POS={'upper','lower','middle','mid','top','bottom','the','trail','run','north','south','east','west'}
LW={'lift','express','chair','chairlift','quad','superchair','six','triple','double','carpet','magic','high','speed'}
def toks(s):
    s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower().replace('&',' and ')
    s=re.sub(r'\(.*?\)',' ',s); s=re.sub(r"['`]",'',s); s=re.sub(r'#\s*\d+',' ',s); s=re.sub(r'[^a-z0-9]+',' ',s)
    return s.split()
def full(s): return ' '.join(toks(s))
def base(s,drop=POS):
    t=[x for x in toks(s) if x not in drop]; return ' '.join(t) or full(s)
def squash(s):
    """Spelling-proof key: no spaces ("Poppy Fields" = "Poppyfields", "Cutoff" = "Cut Off"), and a trailing "Bowl" dropped."""
    if ' - ' in s:   # "Lionsway - Upper" is the same run as "Upper Lion's Way"
        a_,b_=s.rsplit(' - ',1)
        if b_.strip().lower() in POS: s=b_+' '+a_
    t=toks(s)
    if len(t)>1 and t[0]=='the': t=t[1:]   # "Pumphouse" = "The Pump House"
    while len(t)>1 and (t[-1].isdigit() or t[-1]=='gate'): t=t[:-1]   # "Ore Bucket Gate 1" opens Ore Bucket
    if len(t)>1 and t[-1] in ('bowl','skiway'): t=t[:-1]   # "Borders" = "Borders Skiway"
    return ''.join(t)
def areas_of(f): return [a['properties'].get('name') for a in f['properties'].get('skiAreas') or []]
DIFF={'novice':'g','easy':'g','intermediate':'b','advanced':'k','expert':'k','freeride':'k','extreme':'k'}
ALIAS={k:{a:(v if isinstance(v,list) else [v]) for a,v in m.items()} for k,m in json.load(open('content/trail_aliases.json')).items() if not k.startswith('_')}
out={}
for key,st in S.items():
    rr=[r for r in runs if set(areas_of(r))&set(AREA[key])]
    ll=[l for l in lifts if set(areas_of(l))&set(AREA[key]) and l['properties'].get('status','operating')=='operating']
    tf=collections.defaultdict(list); tb=collections.defaultdict(list); tq=collections.defaultdict(list)
    st['trails']=[t for t in st['trails'] if 'uphill' not in t['name'].lower() and (t.get('area') or '').lower() not in ('nordic','uphill','cross country','snowshoe')]   # downhill runs only
    for t in st['trails']:
        tf[full(t['name'])].append(t); tb[base(t['name'])].append(t)
        tq[squash(t['name'])].append(t)
        for _al in (ALIAS.get(key) or {}).get(t['name'],[]): tf[full(_al)].append(t)   # resort's spelling -> map's name
        if ' - ' in t['name']: tb[base(t['name'].split(' - ')[0])].append(t)
    used=set(); R=[]
    for r in rr:
        nm=r['properties'].get('name') or ''
        m=None
        if st.get('allopen'): o=True
        elif nm:
            m=tf.get(full(nm)) or tb.get(base(nm)) or tq.get(squash(nm))
            o=any(t['open'] for t in m) if m else None
            if m: used.update(id(t) for t in m)
            used.update(id(t) for t in (tb.get(base(nm)) or []))   # "Brisk Walk - Lower" is drawn by the map's Brisk Walk line
        else: o=None
        R.append(dict(apx=bool(r['properties'].get('approx')),name=nm,open=o,d=DIFF.get(r['properties'].get('difficulty'),'u'),raw=r['properties'].get('difficulty'),g=r['geometry'],area=next((t.get('area') for t in (m or []) if t.get('area')),None)))
    lf=collections.defaultdict(list)
    for l in st['lifts']:
        lf[base(l['name'],POS|LW)].append(l)
        for _al in (ALIAS.get(key) or {}).get(l['name'],[]): lf[base(_al,POS|LW)].append(l)   # resort's spelling -> map's name
    L=[]
    for l in ll:
        nm=l['properties'].get('name') or ''
        m=lf.get(base(nm,POS|LW)) if nm else None
        if nm and not m:
            ot=set(base(nm,POS|LW).split())
            for kk,vv in lf.items():
                kt=set(kk.split()); kn={x for x in kt if not x.isdigit()}; on={x for x in ot if not x.isdigit()}
                if kn and on and (kn<=on or on<=kn): m=vv; break
        L.append(dict(name=nm,open=(any(x['open'] for x in m) if m else None),g=l['geometry']))
    opn=[t for t in st['trails'] if t['open']]
    unm=sorted({t['name'] for t in opn if id(t) not in used and not re.search(r'\bgate\b',t['name'],re.I)})   # an access gate is not a trail to draw
    # where each part of the mountain is (the resort's own area names, e.g. "Peak 6"), from its trails that are on the map;
    # open trails that are not on the map are labelled there instead of being left out
    def _mid(g):
        c=g['coordinates']; ln=c if g['type']=='LineString' else c[0] if g['type'] in ('Polygon','MultiLineString') else []
        return ln[len(ln)//2] if ln else None
    pos=collections.defaultdict(list)
    for r in R:
        if r['area'] and _mid(r['g']): pos[r['area']].append(_mid(r['g']))
    zg=collections.defaultdict(list)
    for t in opn:
        if t['name'] in unm and t.get('area') in pos: zg[t['area']].append(t['name'])
    zones=[dict(area=a,lon=sum(p[0] for p in pos[a])/len(pos[a]),lat=sum(p[1] for p in pos[a])/len(pos[a]),names=sorted(set(v))) for a,v in sorted(zg.items())]
    out[key]=dict(allopen=bool(st.get('allopen')),runs=R,lifts=L,unmatched=unm,zones=zones,n_open=len(opn),n_total=len(st['trails']),lo=sum(l['open'] for l in st['lifts']),lt=len(st['lifts']))
    print(f"{key:18} osm runs {len(rr):4} lifts {len(ll):3} | open status {len(opn):3} unmatched {len(unm):2} {unm[:12]} | osm open {sum(1 for r in R if r['open'])} | lifts matched open {sum(1 for l in L if l['open'])}")
import pickle; pickle.dump(out,open(D+'matched.pkl','wb'))
