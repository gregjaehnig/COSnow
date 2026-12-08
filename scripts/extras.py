"""Snow stake webcams (OpenSnow's cam list) and the I-70 traffic tab (GoI70 weekend travel forecast)."""
import json,re,html,datetime,zoneinfo,urllib.parse
from passes import of,PL
esc=html.escape
# --- webcams
C=json.load(open('data/cams.json')); out=[]
# OpenSnow refuses its mirrored cam images to other sites, so only the resorts' own YouTube streams are shown in the page;
# the rest are links to the cam on OpenSnow and on the resort's site.
import os
RC=json.load(open('data/resort_cams.json')) if os.path.exists('data/resort_cams.json') else {}
def poster(src):
    """A current still from the camera host, shown until the player is started."""
    m=re.match(r'https://player\.brownrice\.com/embed/([^/?]+)',src); u=None
    if m: u='https://player.brownrice.com/snapshot/'+m.group(1)
    m=re.match(r'https://watch\.hdrelay\.io/player\.html\?cam=([^&]+)',src)
    if m: u='https://watch.hdrelay.io/api/public/poster/'+m.group(1)
    return f'<img class="pimg" data-src="{esc(u)}" alt="" width="640" height="360">' if u else ''
rows=[]
for k,r in C.items():
    rc=(RC.get(k) or {}).get('cams') or []
    if rc and not any(c.get('yt') for c in r['cams']):
        # the resort's own stake camera, read from its webcam page
        first=r['cams'][0] if r['cams'] else {}
        rows+= [(k,r,dict(name=x['title'] if 'stake' in (x.get('title') or '').lower() else 'Snow stake',share=first.get('share'),by=first.get('by'),by_url=RC[k]['page'],media=x)) for x in rc]
    else: rows+=[(k,r,c) for c in r['cams']]
for k,r,c in sorted(rows,key=lambda x:(not (x[2].get('yt') or x[2].get('media')),x[1]['name'])):
    ps=of(k); by=c.get('by_url') or ''
    if by and not by.startswith('http'): by='https://'+by
    src=f'<a class="btn" href="{esc(by)}">{esc(c.get("by") or "Resort")} cams</a>' if by else ''
    if c.get('yt'): media=f'<button type="button" class="yt" data-yt="{esc(c["yt"])}" aria-label="Play the live {esc(r["name"])} snow stake stream"><img src="https://i.ytimg.com/vi/{esc(c["yt"])}/hqdefault_live.jpg" alt="" loading="lazy" width="480" height="360" onerror="if(this.dataset.f){{this.remove()}}else{{this.dataset.f=1;this.src=this.src.replace(/_live/,String())}}"><span>Play live stream</span></button>'
    elif c.get('media') and c['media']['kind']=='img': media=f'<img class="rimg" data-src="{esc(c["media"]["src"])}" alt="{esc(r["name"])} snow stake" width="640" height="360">'
    elif c.get('media'): media=f'<button type="button" class="yt" data-frame="{esc(c["media"]["src"])}" aria-label="Play the {esc(r["name"])} snow stake camera">{poster(c["media"]["src"])}<span>Play resort cam</span></button>'
    else: media=''
    out.append(f'<figure class="cam{"" if (c.get("yt") or c.get("media")) else " link"}" data-pass="{ps}">{media}<figcaption><h2>{esc(r["name"])}</h2><p class="meta"><span class="tag">{PL[ps]}</span><span>{esc(c["name"])}</span></p><p class="cambtns"><a class="btn" href="{esc(c["share"] or "")}">{"Open on OpenSnow" if (c.get("yt") or c.get("media")) else "See the stake on OpenSnow"}</a>{src}</p></figcaption></figure>')
cams=''.join(out)
# --- traffic
# Free-flow minutes from the resort lot to the point where eastbound backups usually start:
# the Eisenhower Tunnel for Summit County and beyond, Empire Junction for Winter Park, Georgetown for Loveland.
# These are rough figures, not measured.
LOTS=[('loveland','Loveland',10,'Georgetown'),('arapahoebasin','Arapahoe Basin',20,'I-70 at Loveland Pass'),('keystone','Keystone',20,'the tunnel'),('copper','Copper Mountain',25,'the tunnel'),('breckenridge','Breckenridge',35,'the tunnel'),('winterpark','Winter Park',40,'Empire Junction'),('vail','Vail',45,'the tunnel'),('beavercreek','Beaver Creek',55,'the tunnel'),('skicooper','Ski Cooper',60,'the tunnel'),('steamboat','Steamboat',110,'the tunnel'),('sunlight','Sunlight',125,'the tunnel'),('aspenmountain','Aspen Mountain',150,'the tunnel'),('snowmass','Snowmass',155,'the tunnel')]
CUSHION=15
def gm(o,d): return 'https://www.google.com/maps/dir/?api=1&travelmode=driving&origin='+urllib.parse.quote(o)+'&destination='+urllib.parse.quote(d)
def tparse(s):
    m=re.match(r'(\d{1,2})(?::(\d\d))?\s*([ap])\.?m',s.strip().lower()); h=int(m.group(1))%12+(12 if m.group(3)=='p' else 0)
    return h*60+int(m.group(2) or 0)
def tfmt(m): m=max(0,m); h=m//60; return f'{(h-1)%12+1}:{m%60:02d} {"am" if h<12 else "pm"}'
title='';intro=[];days=[]
try:
    s=open('data/rs/goi70.html',errors='ignore').read()
    i=s.find('Weekend Travel Forecast'); j=s.find('TIPS FOR I-70',i); seg=s[i:j if j>i else i+9000]
    t=re.sub(r'<script.*?</script>|<style.*?</style>','',seg,flags=re.S); t=re.sub(r'</(p|li|h\d|div)>|<br\s*/?>','\n',t); t=html.unescape(re.sub(r'<[^>]+>','',t))
    lines=[re.sub(r'\s+',' ',x).strip() for x in t.split('\n')]; lines=[x for x in lines if x]
    title=lines[0] if i>=0 else ''
    for x in lines[1:]:
        m=re.match(r'(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\s+(WB|EB)\s*[–—-]\s*(.+)',x)
        if m:
            txt=m.group(3); tm=re.findall(r'\d{1,2}(?::\d\d)?\s*[ap]\.?m\.?',txt,flags=re.I); none=bool(re.search(r'no (delays|traffic)',txt,re.I)) and not tm
            days.append(dict(day=m.group(1),dir=m.group(2),text=txt,build=tparse(tm[0]) if tm else None,end=tparse(tm[-1]) if len(tm)>1 else None,none=none))
        elif not days and x!='Powered by' and len(x)>40: intro.append(x)
except Exception as e: print('WARN goi70',e)
today=datetime.datetime.now(zoneinfo.ZoneInfo('America/Denver')).strftime('%A')
T=[]
if days:
    T.append(f'<section class="panel"><h3>GoI70 {esc(title)}</h3>'+''.join(f'<p class="note" style="margin-bottom:8px">{esc(x)}</p>' for x in intro[:3])+'<div class="tw"><table class="tf"><thead><tr><th>Day</th><th>Westbound (out)</th><th>Eastbound (home)</th></tr></thead><tbody>')
    for d in dict.fromkeys(x['day'] for x in days):
        cell=lambda dr:next((f'<td class="{"ok" if x["none"] else "busy"}">{esc(x["text"])}</td>' for x in days if x['day']==d and x['dir']==dr),'<td>–</td>')
        T.append(f'<tr{" class=today" if d==today else ""}><th>{d}{" (today)" if d==today else ""}</th>{cell("WB")}{cell("EB")}</tr>')
    T.append('</tbody></table></div></section>')
    eb=[x for x in days if x['dir']=='EB']
    T.append('<section><h3>When to leave the lot</h3><p class="lede">To be ahead of the eastbound bubble: leave early enough to pass the usual choke point before GoI70\'s forecast build time, with '+str(CUSHION)+' minutes to get out of the lot. Drive times to the choke point are rough free-flow figures of mine, and snow on the road will stretch them.</p><div class="lots">')
    for x in eb:
        hd=f'<h2>{x["day"]}{" (today)" if x["day"]==today else ""}</h2>'
        if x['build'] is None:
            T.append(f'<article class="lot{" today" if x["day"]==today else ""}">{hd}<p class="big-ok">No eastbound bubble forecast</p><p class="note">{esc(x["text"])} Leave when the legs say so.</p></article>'); continue
        rows=''.join(f'<tr data-pass="{of(k)}"><td>{esc(n)}<small>{m} min to {esc(cp)}</small></td><td class="num"><b>{tfmt(x["build"]-m-CUSHION)}</b></td><td class="num">{tfmt(x["end"]-m) if x["end"] else "–"}</td></tr>' for k,n,m,cp in LOTS)
        T.append(f'<article class="lot{" today" if x["day"]==today else ""}">{hd}<p class="note">Builds from {tfmt(x["build"])}'+(f', easing by {tfmt(x["end"])}' if x['end'] else '')+f'. {esc(x["text"])}</p><div class="tw"><table><thead><tr><th>From</th><th class="num">Leave lot by</th><th class="num">Or after</th></tr></thead><tbody>{rows}</tbody></table></div></article>')
    T.append('</div></section>')
    wb=[x for x in days if x['dir']=='WB' and x['build'] is not None]
    if wb: T.append('<section class="panel"><h3>Leaving the Front Range</h3>'+''.join(f'<p class="note"><b>{x["day"]}:</b> be past Golden (C-470 and I-70) by <b>{tfmt(x["build"]-CUSHION)}</b>. {esc(x["text"])}</p>' for x in wb)+'</section>')
else: T.append('<section class="panel"><h3>GoI70 travel forecast</h3><p class="note">The forecast could not be read at the last refresh. <a href="https://goi70.com/travel/">Open it on GoI70</a>.</p></section>')
links=''.join(f'<li data-pass="{of(k)}"><span>{esc(n)}</span><a href="{gm(n+" ski area, Colorado","Denver, CO")}">Drive home now</a><a href="{gm("Denver, CO",n+" ski area, Colorado")}">Drive there now</a></li>' for k,n,m,cp in LOTS+[('eldora','Eldora',0,''),('monarch','Monarch Mountain',0,''),('crestedbutte','Crested Butte Mountain Resort',0,'')])
T.append('<section class="panel"><h3>Live congestion</h3><p class="note">Google does not offer its live traffic to a page like this without a paid key, so these open Google Maps with current traffic and drive time. <a href="https://www.google.com/maps/@39.70,-105.72,10z/data=!5m1!1e1">I-70 corridor traffic map</a> · <a href="https://maps.cotrip.org/">COtrip road conditions and closures</a> · <a href="https://goi70.com/travel/">GoI70 forecast</a></p><ul class="glinks">'+links+'</ul></section>')
json.dump(dict(cams=cams,ncams=len(out),traffic=''.join(T)),open('data/extras.json','w'))
print('extras:',len(out),'stake cams;',len(days),'traffic forecast lines')
