"""One-off: search Wikimedia Commons for photos of each ski area and save the candidates for review."""
import json,urllib.request,urllib.parse,time,re,os
if os.path.exists('history/_commons.json'): raise SystemExit
Q={'arapahoebasin':['Arapahoe Basin'],'loveland':['Loveland Ski Area','Loveland Pass ski'],'keystone':['Keystone Resort'],'breckenridge':['Breckenridge Ski Resort','Breckenridge Colorado ski'],'copper':['Copper Mountain Colorado ski'],'buttermilk':['Buttermilk ski Aspen'],'sunlight':['Sunlight Mountain Resort'],'winterpark':['Winter Park Resort','Berthoud Pass ski','Mary Jane Winter Park'],'eldora':['Eldora Mountain Resort'],'echomountain':['Echo Mountain Colorado ski'],'steamboat':['Steamboat Ski Resort','Steamboat Springs skiing'],'howelsenhill':['Howelsen Hill'],'crestedbutte':['Crested Butte Mountain Resort','Crested Butte ski'],'monarch':['Monarch Ski Area','Monarch Mountain Colorado'],'powderhorn':['Powderhorn Resort Colorado'],'telluride':['Telluride Ski Resort'],'purgatory':['Purgatory Resort Durango'],'wolfcreekcolorado':['Wolf Creek ski area'],'hesperus':['Hesperus ski'],'aspenmountain':['Aspen Mountain ski','Aspen skiing history'],'beavercreek':['Beaver Creek Resort'],'silverton':['Silverton Mountain'],'skicooper':['Ski Cooper','Camp Hale ski'],'aspenhighlands':['Aspen Highlands'],'snowmass':['Snowmass ski'],'vail':['Vail ski 196','Vail Mountain']}
out={}
clean=lambda s:re.sub(r'<[^>]+>','',str(s or ''))[:300]
try:
    for k,qs in Q.items():
        for q in qs:
            u='https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(dict(action='query',format='json',generator='search',gsrnamespace=6,gsrsearch=q+' filetype:bitmap',gsrlimit=30,prop='imageinfo',iiprop='url|size|extmetadata',iiextmetadatafilter='LicenseShortName|DateTimeOriginal|Artist|ImageDescription|Credit'))
            d=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'ski-history-page-builder/1.0 (static site build; one-off photo search)'}),timeout=60))
            for p in (d.get('query',{}).get('pages') or {}).values():
                ii=(p.get('imageinfo') or [{}])[0]; m=ii.get('extmetadata') or {}; g=lambda x:clean((m.get(x) or {}).get('value'))
                out.setdefault(k,[]).append(dict(title=p.get('title'),url=ii.get('url'),page=ii.get('descriptionurl'),w=ii.get('width'),lic=g('LicenseShortName'),date=g('DateTimeOriginal'),artist=g('Artist'),desc=g('ImageDescription'),credit=g('Credit'),q=q))
            time.sleep(2.5)
except Exception as e: print('commons search stopped:',type(e).__name__,e)
json.dump(out,open('history/_commons.json','w'),indent=0); print('commons search:',{k:len(v) for k,v in out.items()})
