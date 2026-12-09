"""History tab from content/history.json: a strip of old photos, and one encyclopedia-style article per resort."""
import json,html,os,re
from passes import of,PL
esc=html.escape
H=json.load(open('content/history.json')) if os.path.exists('content/history.json') else {}
# extra openly licensed photos found later; shown after a resort's other embedded photos unless marked lead
X=json.load(open('content/history_photos_extra.json')) if os.path.exists('content/history_photos_extra.json') else {}
for k,ps in X.items():
    if k in H:
        old=H[k].get('photos',[])
        H[k]['photos']=[p for p in ps if p.get('lead')]+[p for p in old if p.get('image')]+[p for p in ps if not p.get('lead')]+[p for p in old if not p.get('image')]
def host(u): return re.sub(r'^www\.','',re.sub(r'^https?://([^/]+).*',r'\1',u or ''))
def ref(u,refs):
    if not u: return ''
    if u not in refs: refs.append(u)
    return f'<sup><a href="#{refs.kid}-ref{refs.index(u)+1}" class="refl">[{refs.index(u)+1}]</a></sup>'
class Refs(list): pass
from photos import have   # the saved copy of a photo, or None if it could not be fetched
strip=[];arts=[]
for k,r in sorted(H.items(),key=lambda kv:kv[1]['name']):
    ps=of(k); refs=Refs(); refs.kid=k
    ph=[p for p in r.get('photos',[]) if p.get('image') and have(p['image'])]; lead=ph[0] if ph else None
    more=[p for p in r.get('photos',[]) if p not in ph and p.get('page')]   # held elsewhere: listed as links, not as empty frames
    yr=esc(str(r.get('opened') or ''))
    thumb=f'<img src="{esc(have(lead["image"]))}" alt="" loading="lazy">' if lead else ''
    strip.append(f'<a href="#history-{k}" data-pass="{ps}"><span class="cap"><b>{esc(r["name"])}</b><i>{("Est. "+yr) if yr else ""}</i></span><span class="hth">{thumb}<em>{yr}</em></span></a>')
    tl=''.join(f'<li><b>{esc(str(e["year"]))}</b><span>{esc(e["event"])}{ref(e.get("source"),refs)}</span></li>' for e in r.get('timeline',[]))
    pl=''.join(f'<li><b>{esc(p["name"])}</b> – {esc(p["note"])}{ref(p.get("source"),refs)}</li>' for p in r.get('places',[]))
    def fig(p):
        cred=' · '.join(x for x in [p.get('date'),p.get('credit'),p.get('institution')] if x)
        img=f'<a href="{esc(p["page"])}"><img src="{esc(have(p["image"]))}" alt="{esc(p.get("caption") or "")}" loading="lazy"></a>'
        return f'<figure>{img}<figcaption>{esc(p.get("caption") or "")}<small>{esc(cred)}. Rights: {esc(p.get("rights") or "not stated")}. <a href="{esc(p["page"])}">View at {esc(p.get("institution") or host(p["page"]))}</a></small></figcaption></figure>'
    gal=''.join(fig(p) for p in ph)
    morel=''.join(f'<li><a href="{esc(p["page"])}">{esc(p.get("caption") or "Photograph")}</a> <span>{esc(" · ".join(x for x in [p.get("date"),p.get("institution") or host(p["page"])] if x))}</span></li>' for p in more)
    box=f'<aside class="ibox"><h3>{esc(r["name"])}</h3>'+(fig(lead) if lead else '')+'<dl>'+(f'<div><dt>Opened</dt><dd>{yr}</dd></div>' if yr else '')+(f'<div><dt>Founders</dt><dd>{esc(", ".join(r["founders"]))}</dd></div>' if r.get('founders') else '')+f'<div><dt>Ski pass</dt><dd>{PL[ps]}</dd></div></dl></aside>'
    for s in r.get('sources',[]):
        if s.get('url') and s['url'] not in refs: refs.append(s['url'])
    titles={s.get('url'):s.get('title') for s in r.get('sources',[])}
    rl=''.join(f'<li id="{k}-ref{i+1}"><a href="{esc(u)}">{esc(titles.get(u) or host(u))}</a> <span>{esc(host(u))}</span></li>' for i,u in enumerate(refs))
    arts.append(f'<article class="wiki" id="history-{k}" hidden><p class="back"><a href="#history">← All resort histories</a></p><h2>{esc(r["name"])}</h2><p class="wsub">History of the ski area</p>{box}<p class="wlead">{esc(r.get("summary") or "")}</p>'
        +(f'<h3>Timeline</h3><ol class="tline">{tl}</ol>' if tl else '')+(f'<h3>Notable places</h3><ul class="wplaces">{pl}</ul>' if pl else '')+(f'<h3>Photographs</h3><div class="wgal">{gal}</div>' if gal else '')+(f'<h3>More photographs elsewhere</h3><p class="note">These belong to archives that have not cleared them for reuse, so they are linked rather than shown.</p><ul class="wmore">{morel}</ul>' if morel else '')+(f'<h3>Sources</h3><ol class="wrefs">{rl}</ol>' if rl else '')+'</article>')
json.dump(dict(strip=''.join(strip),arts=''.join(arts),n=len(H)),open('data/history.json','w')); print('history:',len(H),'resorts')
