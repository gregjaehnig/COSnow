import math,heapq,collections
def connect(m, lift_all=False, maxlen=1800):
    """Return list of (difficulty, [coords]) inferred connector polylines."""
    runs=[r for r in m['runs'] if r['g']['type']=='LineString']
    if not runs: return []
    lat0=runs[0]['g']['coordinates'][0][1]; kx=111320*math.cos(math.radians(lat0)); ky=110540
    def xy(p): return (p[0]*kx,p[1]*ky)
    def dist(a,b): ax,ay=xy(a);bx,by=xy(b); return math.hypot(ax-bx,ay-by)
    # nodes: snap vertices to 8 m cells via union by exact coordinate first, then endpoints to nearby vertices
    nid={}; pts=[]
    def node(p):
        k=(round(p[0],6),round(p[1],6))
        if k not in nid: nid[k]=len(pts); pts.append(p)
        return nid[k]
    seqs=[]
    for r in runs:
        c=r['g']['coordinates']
        if len(c[0])>2 and len(c[-1])>2 and c[0][2]<c[-1][2]: c=c[::-1]   # orient downhill
        dc=[c[0]]
        for a,b in zip(c,c[1:]):
            L=dist(a,b); n=max(1,int(L//15))
            for i in range(1,n+1):
                t=i/n; dc.append([a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])]+([a[2]+t*(b[2]-a[2])] if len(a)>2 and len(b)>2 else []))
        seqs.append([node(p) for p in dc])
    grid=collections.defaultdict(list); CS=40
    for i,p in enumerate(pts):
        x,y=xy(p); grid[(int(x//CS),int(y//CS))].append(i)
    def near(p,rad):
        x,y=xy(p); out=[]
        for gx in range(int((x-rad)//CS),int((x+rad)//CS)+1):
            for gy in range(int((y-rad)//CS),int((y+rad)//CS)+1):
                for j in grid.get((gx,gy),()):
                    d=dist(p,pts[j])
                    if d<=rad: out.append((d,j))
        return out
    fwd=collections.defaultdict(list); rev=collections.defaultdict(list)
    def edge(u,v,w,ri):
        fwd[u].append((v,w,ri)); rev[v].append((u,w,ri))
    owner=collections.defaultdict(set)
    for ri,s in enumerate(seqs):
        o=runs[ri]['open']; pen=1 if o else (1.0 if o is None else 3.0)
        for a,b in zip(s,s[1:]):
            edge(a,b,dist(pts[a],pts[b])*pen,ri)
        for n_ in s: owner[n_].add(ri)
    # snap run endpoints to nearby vertices of other runs (25 m), both directions, free-ish
    for ri,s in enumerate(seqs):
        for k,e in enumerate(s):
            rad=30 if k in (0,len(s)-1) else 11
            for d,j in near(pts[e],rad):
                if j!=e and ri not in owner[j]:
                    edge(e,j,d+1,-1); edge(j,e,d+1,-1)
    openset={n_ for ri,s in enumerate(seqs) if runs[ri]['open'] for n_ in s}
    lifts=[l for l in m['lifts'] if (lift_all or l['open']) and l['g']['type']=='LineString']
    def ends(l):
        c=l['g']['coordinates']
        if len(c[0])>2 and c[0][2]>c[-1][2]: return c[-1],c[0]
        return c[0],c[-1]   # bottom, top
    bot=set();top=set()
    for l in lifts:
        b,t=ends(l)
        bot.update(j for d,j in near(b,90)); top.update(j for d,j in near(t,90))
    def dijkstra(src,adj,targets,own):
        dq=[(0,src)];best={src:0};prev={}
        while dq:
            d,u=heapq.heappop(dq)
            if d>best.get(u,1e18): continue
            if u!=src and (u in targets): 
                path=[];x=u
                while x in prev: px,ri=prev[x]; path.append((px,x,ri)); x=px
                return d,path
            if d>maxlen: break
            for v,w,ri in adj[u]:
                nd=d+w
                if nd<best.get(v,1e18): best[v]=nd;prev[v]=(u,ri);heapq.heappush(dq,(nd,v))
        return None
    out=[];added=set();stats=collections.Counter()
    for ri,s in enumerate(seqs):
        if not runs[ri]['open']: continue
        others={n_ for n_ in openset if any(runs[x]['open'] and x!=ri for x in owner[n_])}
        # bottom: must reach lift bottom or another open run
        for endnode,adj,tg in ((s[-1],fwd,bot|others),(s[0],rev,top|others)):
            # already connected?
            hit=[j for d,j in near(pts[endnode],30) if j in tg]
            if endnode in tg or hit:
                stats['ok']+=1
                if getattr(connect,'dbg',0): print('   ok',runs[ri]['name'],'bottom' if adj is fwd else 'top', 'self' if endnode in tg else [(runs[x]['name'] for x in owner[h]) and [runs[x]['name'] for x in owner[h]] for h in hit[:2]], 'bot' if (hit and hit[0] in bot) else '', 'top' if (hit and hit[0] in top) else '')
                continue
            res=dijkstra(endnode,adj,tg,ri)
            if not res: stats['nopath']+=1; continue
            stats['linked']+=1
            for a,b,eri in res[1]:
                if eri<0 or runs[eri]['open']: continue
                key=(min(a,b),max(a,b))
                if key in added: continue
                added.add(key); out.append((runs[eri]['d'],[pts[a],pts[b]],runs[eri]['name'],runs[eri]['open']))
    connect.stats=stats
    return out
