import os,json,urllib.request
KEY=os.environ.get('COTRIP_API_KEY','').strip()
def get(q):
    try:
        r=urllib.request.urlopen(f'https://data.cotrip.org/api/v1/roadConditions?apiKey={KEY}{q}',timeout=60); d=json.loads(r.read())
        f=d.get('features') if isinstance(d,dict) else d
        return len(f or []),[k for k in d if k!='features'] if isinstance(d,dict) else 'list',(f[0].get('properties') or f[0]).get('id') if f else None,{k:v for k,v in r.headers.items() if k.lower() in('link','x-total-count','x-next-page','x-offset')}
    except Exception as e: return 'ERR',type(e).__name__,str(e).replace(KEY,'***')[:80]
for q in ('','&limit=1000','&limit=50','&offset=100','&page=2','&pageNumber=2','&skip=100','&start=100'): print('probe',q,get(q))
