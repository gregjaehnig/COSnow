"""Keep a copy of each openly licensed history photo in photos/, so the History tab does not depend on other sites
serving images to this page. Only photos whose rights allow reuse carry an image link (see content/history.json);
a photo that cannot be fetched is simply not shown. Files are named by a hash of the source address."""
import json,os,re,hashlib,time,urllib.request,urllib.error,sys
def name(u): return hashlib.sha1(u.encode()).hexdigest()[:16]
def have(u):
    for e in ('.jpg','.png'):
        if os.path.exists('photos/'+name(u)+e): return 'photos/'+name(u)+e
    return None
def src(u):
    """Wikimedia only serves resized copies at its standard widths; 960 is one of them."""
    m=re.match(r'https://upload\.wikimedia\.org/wikipedia/commons/[0-9a-f]/[0-9a-f]{2}/([^/?]+)$',u)
    return f'https://commons.wikimedia.org/wiki/Special:FilePath/{m.group(1)}?width=960' if m else u
def urls():
    H=json.load(open('content/history.json')); X=json.load(open('content/history_photos_extra.json')) if os.path.exists('content/history_photos_extra.json') else {}
    out=[]
    for r in list(H.values())+[dict(photos=v) for v in X.values()]:
        out+=[p['image'] for p in r.get('photos',[]) if p.get('image')]
    return list(dict.fromkeys(out))
if __name__=='__main__':
    os.makedirs('photos',exist_ok=True); todo=[u for u in urls() if not have(u)]; got=0; blocked=set(); fails=[]
    for u in todo[:80]:
        h=re.sub(r'^https?://([^/]+).*',r'\1',u)
        if h in blocked: continue
        try:
            b=urllib.request.urlopen(urllib.request.Request(src(u),headers={'User-Agent':'ski-history-page-builder/1.0 (static site build; fetches each image once)'}),timeout=60).read()
            ext='.jpg' if b[:3]==b'\xff\xd8\xff' else '.png' if b[:8]==b'\x89PNG\r\n\x1a\n' else None
            if not ext or len(b)<4000 or len(b)>6_000_000: fails.append((u,'not a usable image')); continue
            open('photos/'+name(u)+ext,'wb').write(b); got+=1
        except urllib.error.HTTPError as e:
            fails.append((u,e.code))
            if e.code in (403,429): blocked.add(h)   # the host is refusing us for now; try again on a later refresh
        except Exception as e: fails.append((u,type(e).__name__))
        time.sleep(1.5)
    print('photos:',len(urls()),'wanted,',len(urls())-len(todo)+got,'saved,',got,'new,',len(todo)-got,'still missing',('; refused by '+', '.join(sorted(blocked))) if blocked else '')
    for u,why in fails[:8]: print('  missing:',why,u[:110])
