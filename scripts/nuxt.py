import re,json,sys
def load(path):
    h=open(path).read()
    m=re.search(r'<script[^>]*id="__NUXT_DATA__"[^>]*>(.*?)</script>',h,re.S)
    return json.loads(m.group(1))
def res(arr,i,depth=0,seen=None):
    v=arr[i]
    if depth>6: return '…'
    if isinstance(v,dict): return {k:res(arr,x,depth+1) for k,x in v.items()}
    if isinstance(v,list):
        if v and isinstance(v[0],str) and v[0] in('Reactive','ShallowReactive','Ref','ShallowRef','EmptyRef'): return res(arr,v[1],depth+1) if len(v)>1 and isinstance(v[1],int) else None
        return [res(arr,x,depth+1) if isinstance(x,int) and not isinstance(x,bool) else x for x in v]
    return v
