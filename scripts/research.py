"""Research tab: how snow crystals form (the Nakaya diagram), what happens to snow once it lands (rounding, faceting,
depth hoar), surface hoar, and how slab avalanches release. The snow ratio section is ratio.py. Live sections use this morning's forecast and snow
reports (data/weather.json). The diagrams and crystals are drawn in the browser (scripts/strip.html, research part).
Writes data/research.html."""
import json,html,datetime,zoneinfo
from passes import P
esc=html.escape
W=json.load(open('data/weather.json'))
NOW=datetime.datetime.now(zoneinfo.ZoneInfo('America/Denver'))
FtoC=lambda f:(f-32)*5/9
rows=sorted(W.items(),key=lambda kv:kv[1]['name'])
# ---------- tonight's temperature gradient through the snowpack at each resort
grad=[]
for k,w in rows:
    base=next((e.get('d') for e in reversed(w.get('hd') or []) if e.get('d')),None)
    fd=(w.get('fd') or [{}])[0]; low=fd.get('nmin') if fd.get('nmin') is not None else fd.get('tmin')
    if not base or low is None: continue
    g=max(0.0,(0-FtoC(low))/(base*0.0254))
    grad.append((k,w['name'],base,low,g))
grad.sort(key=lambda r:-r[4])
def gcls(g): return ('strong','Strong faceting') if g>=20 else ('facet','Faceting') if g>=10 else ('round','Rounding')
gmax=50   # bar scale in °C per metre; stronger gradients fill the bar
gt=''.join(f'<tr data-pass="{P.get(k,"other")}"><th scope="row">{esc(n)}</th><td class="num">{b:.0f}″</td><td class="num">{round(lo)+0:.0f}°F</td><td class="gb"><span class="gtrk"><i class="{gcls(g)[0]}" style="width:{min(100,100*g/gmax):.1f}%"></i><u style="left:{100*10/gmax:.1f}%"></u></span></td><td class="num"><b class="{gcls(g)[0]}t">{g:.0f}</b></td><td class="{gcls(g)[0]}t gx">{gcls(g)[1]}</td></tr>' for k,n,b,lo,g in grad)
nfacet=sum(1 for r in grad if r[4]>=10)
# ---------- surface hoar nights ahead
def hoar(d):
    c,wd,rh=d.get('ncloud'),d.get('nwind'),d.get('nrh')
    if None in (c,wd,rh): return None
    if c<=0.25 and wd<=7 and rh>=0.6: return 2
    if c<=0.45 and wd<=10 and rh>=0.45: return 1
    return 0
nights=[d['l'] for d in (next(iter(W.values())).get('fd') or [])[:5]]
ht=''
for k,w in rows:
    v=[hoar(d) for d in (w.get('fd') or [])[:5]]
    if all(x is None for x in v): continue
    cells=''.join('<td class="hd">–</td>' if x is None else f'<td class="hd"><i class="h{x}" title="{["Unlikely","Possible","Likely"][x]}: night cloud {d.get("ncloud",0)*100:.0f}%, wind {d.get("nwind",0):.0f} mph, humidity {d.get("nrh",0)*100:.0f}%"></i></td>' for x,d in zip(v,w['fd'][:5]))
    ht+=f'<tr data-pass="{P.get(k,"other")}"><th scope="row">{esc(w["name"])}</th>{cells}</tr>'
# ---------- illustrations drawn here (static)
STARS=''.join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#fff" opacity="{o}"/>' for x,y,r,o in ((40,30,1.4,.9),(95,62,1,.7),(150,24,1.6,.9),(210,48,1,.6),(270,18,1.2,.8),(330,58,1.5,.9),(392,30,1,.7),(450,52,1.3,.8),(520,22,1,.6),(565,64,1.4,.9),(120,96,.9,.5),(480,98,.9,.5)))
def feather(x,y,s=1.0):
    return (f'<g transform="translate({x},{y}) scale({s})" stroke="#e8f4ff" stroke-width="1.4" fill="none" stroke-linecap="round">'
            '<path d="M0,0 L-9,-22 M0,0 L9,-22 M-3,-7 L-12,-11 M3,-7 L12,-11 M-6,-14 L-14,-17 M6,-14 L14,-17"/></g>')
HOAR_NIGHT=(f'<svg class="rsv" viewBox="0 0 600 270" role="img" aria-label="A clear, calm night: heat radiates from the snow surface to space, the surface becomes colder than the air, and water vapor from the air freezes onto it as feathery surface hoar crystals">'
  '<defs><linearGradient id="rsky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0a1428"/><stop offset="1" stop-color="#1d3557"/></linearGradient></defs>'
  f'<rect width="600" height="270" fill="url(#rsky)"/>{STARS}<circle cx="520" cy="58" r="20" fill="#f4f1de"/><circle cx="528" cy="52" r="18" fill="#132545"/>'
  '<path d="M0,205 C120,196 220,212 330,204 S520,198 600,206 V270 H0z" fill="#eef4fb"/>'
  + ''.join(f'<g stroke="#ffb35c" stroke-width="2.2" fill="none" stroke-linecap="round"><path d="M{x},188 C{x-6},160 {x+6},140 {x},108"/><path d="M{x-6},116 L{x},104 L{x+6},116"/></g>' for x in (70,190,310,430))
  + '<text x="60" y="92" fill="#ffcf96" font-size="20" font-weight="700">Heat escapes to a clear sky</text>'
  + ''.join(f'<circle cx="{x}" cy="{y}" r="2.6" fill="#9fd3ff" opacity=".85"/>' for x,y in ((130,150),(150,165),(250,140),(270,170),(372,150),(392,175),(480,160),(500,140),(540,172)))
  + '<g stroke="#9fd3ff" stroke-width="1.8" fill="none" stroke-linecap="round"><path d="M520,120 C505,150 495,165 488,186"/><path d="M482,178 L488,188 L496,180"/></g><text x="404" y="112" fill="#bfe3ff" font-size="20" font-weight="700">Moist air</text>'
  + ''.join(feather(x,206+((x*7)%5),1.0+((x%3)*.15)) for x in range(24,600,34))
  + '<text x="300" y="250" fill="#1d3557" font-size="19" font-weight="700" text-anchor="middle">Vapor freezes onto the cold surface</text></svg>')
def layer(y,h,fill,label,lc='#1d3557'):
    return f'<rect x="0" y="{y}" width="600" height="{h}" fill="{fill}"/><text x="16" y="{y+h/2+5}" fill="{lc}" font-size="19" font-weight="700">{label}</text>'
HOAR_BURIED=('<svg class="rsv" viewBox="0 0 600 250" role="img" aria-label="Weeks later: the surface hoar is buried under new snow and forms a thin weak layer that a slab can slide on">'
  '<rect width="600" height="250" fill="#dbe7f3"/>'
  + layer(30,92,'#f7fbff','New snow: the slab') + layer(122,14,'#cfe0f2','') + layer(136,114,'#b8cde3','Older snowpack')
  + ''.join(feather(x,136,.62) for x in range(0,600,18)).replace('#e8f4ff','#3d6fa8')
  + '<text x="300" y="160" fill="#b3261e" font-size="19" font-weight="700" text-anchor="middle">Buried surface hoar</text>'
  + '<path d="M330,30 L318,122" stroke="#b3261e" stroke-width="2.5" stroke-dasharray="5 4"/><g stroke="#b3261e" stroke-width="3" fill="none" stroke-linecap="round"><path d="M380,76 H520"/><path d="M506,66 L522,76 L506,86"/></g>'
  + '<text x="350" y="62" fill="#b3261e" font-size="19" font-weight="700">The slab slides on it</text><text x="300" y="22" fill="#1d3557" font-size="18" font-weight="700" text-anchor="middle">Weeks later</text></svg>')
def slab(n):
    """Three frames of a slab release: skier loads it, the weak layer collapses and the crack runs, the slab breaks away."""
    run=[0,150,420][n]; g=['<g transform="rotate(14 300 130)">','<rect x="-60" y="150" width="760" height="260" style="fill:#b8cde3"/>']
    d=7 if n else 0
    if n==2: g.append('<path d="M150,78 H720 V141 H150z" transform="translate(46,7)" style="fill:#fff" stroke="#3d6fa8" stroke-width="2"/><path d="M-60,78 H146 V141 H-60z" style="fill:#fff" stroke="#3d6fa8" stroke-width="2"/>')
    else: g.append('<path d="M-60,78 H720 V141 H-60z" style="fill:#fff" stroke="#3d6fa8" stroke-width="2"/>')
    for x in range(-50,700,14):
        broken=n and abs(x-300)<run/2+ (400 if n==2 else 0)
        g.append(f'<path d="M{x},149 L{x+8},149" stroke="#b3261e" stroke-width="3"/>' if broken else f'<path d="M{x},150 L{x+4},141 L{x+8},150" fill="none" stroke="#3d6fa8" stroke-width="2"/>')
    if n==1: g.append('<g stroke="#b3261e" stroke-width="4" fill="none" stroke-linecap="round"><path d="M385,170 H450 M436,160 L450,170 L436,180"/><path d="M215,170 H150 M164,160 L150,170 L164,180"/></g>')
    if n==2: g.append('<g stroke="#b3261e" stroke-width="4" fill="none" stroke-linecap="round"><path d="M330,108 H440 M424,96 L440,108 L424,120"/></g>')
    if n<2: g.append('<g style="fill:#1d3557"><circle cx="300" cy="38" r="8"/><path style="fill:#1d3557" d="M293,47 h14 v26 h-14z"/><path style="fill:#1d3557" d="M272,73 h56 v5 h-56z"/></g>')
    return f'<svg viewBox="0 0 600 270" aria-hidden="true"><rect width="600" height="270" fill="#dbe7f3"/>{"".join(g)}</g></svg>'
SLAB=''.join(f'<figure>{slab(i)}<figcaption><b>{t}</b>{c}</figcaption></figure>' for i,(t,c) in enumerate((('1. Load','A slab sits on a thin, weak layer: buried surface hoar, facets or depth hoar. New snow, wind or a skier adds weight.'),('2. Collapse','The weak layer gives way like a row of tiny pillars. The slab drops a hair, often with a "whumpf", and bends, which breaks the next pillars along.'),('3. Release','If the slope is steep enough, usually above 30 degrees, the slab slides. The crack may already have run the width of the bowl.'))))
updated=datetime.datetime.fromisoformat(max(w['updated'] for w in W.values() if w.get('updated')).replace('Z','+00:00')).astimezone(zoneinfo.ZoneInfo('America/Denver'))
out=f'''<div class="view" id="view-research" hidden><div><h3>Research: how snow is made</h3><p class="mnote">Move across the chart to grow a crystal. Live sections use this morning's forecast.</p></div>
<!--FORECASTS-->
<!--RATIO-->
<section class="fg th" id="th" hidden><h3>The air above the mountains</h3><p class="rsl">A <b>time-height</b> chart: read left to right through the week, and up from the peaks to where jets fly.</p><div class="picker tha" id="tha" role="group" aria-label="Area"></div><p class="ths" id="ths"></p>
<div class="thw"><canvas id="thc" role="img" aria-label="Humidity, temperature and wind above the mountains for the next week"></canvas></div><p class="thr" id="thr" aria-live="polite"></p>
<p class="rtk"><span><i class="cl"></i>humid air: cloud</span><span><i class="sz"></i>cloud at 0 to 10°F: big flakes</span><span><i class="wt"></i>snow or rain, as water</span></p>
<details class="fold"><summary><h4 class="rsh">How to read it</h4></summary><ul class="thl"><li><b>Follow the blue.</b> Deep blue from the peaks to high up is a storm. Blue only up high is cirrus: a halo, no snow.</li><li><b>Find purple.</b> There the cloud is between 0 and 10°F (−18 to −12°C), where crystals grow fastest into lacy stars. Forecasters look for deep purple with bars below it. In the 6,100 snowfalls above, though, plain cloud temperature told more about fluffiness.</li><li><b>Watch the temperature lines.</b> When they dip, cold air is arriving, usually with the front. Snow gets lighter as they sink.</li><li><b>Read the barbs.</b> Each points to where the wind comes from. A long feather is 10 knots, a short one 5, a flag 50. West and northwest wind favors the northern mountains, southwest the San Juans.</li></ul><p class="fgs">From the American GFS model, every three hours, through Open-Meteo. One model a week out is a sketch: trust the first three days most.</p></details></section>
<section class="panel rs-nk"><h3>The Nakaya diagram</h3><p class="rsl">In the 1930s the physicist <b>Ukichiro Nakaya</b> grew snow crystals in a cold room and found that their shape is set by two things: the <b>temperature</b> decides plate or column, and the <b>humidity</b> decides how elaborate it gets. Move across the chart.</p>
<div class="nkwrap"><div class="nkplot" id="nk"></div><div class="nkcard"><svg id="nkflake" viewBox="-110 -110 220 220" aria-hidden="true"></svg><h4 id="nkname"></h4><p id="nkt" class="nkt"></p><p id="nkd"></p></div></div>
<div class="rsbtns" id="nkpre"><button type="button" data-t="-15" data-s="0.21">Colorado powder day</button><button type="button" data-t="-2" data-s="0.08">Spring storm</button><button type="button" data-t="-5" data-s="0.2">Wet and mild</button><button type="button" data-t="-26" data-s="0.06">Arctic cold</button></div></section>
<section class="panel"><h3>Read the flake</h3><p class="rsl">Nakaya said you can read the air a snowflake fell through from its shape. Try it.</p><div class="qz"><svg id="qzflake" viewBox="-110 -110 220 220" aria-hidden="true"></svg><div><p id="qzq" class="qzq">What temperature did this crystal grow at?</p><div class="rsbtns" id="qzo"></div><p id="qzr" class="qzr" aria-live="polite"></p><button type="button" class="btn" id="qzn">Another one</button></div></div></section>
<section class="panel"><h3>Once it lands: rounding or faceting</h3><p class="rsl">Snow on the ground keeps changing. The ground stays near 32°F (0°C) while the surface follows the air, so water vapor flows through the pack from warm to cold. When that temperature change is gentle, grains round off and bond into a strong pack. When it is steep, more than about <b>10°C per metre</b> (5.5°F per foot), vapor builds sharp-edged <b>facets</b>, and near the ground, cup-shaped <b>depth hoar</b>. Both are weak and slow to heal. Shallow snow under cold, clear nights is the classic recipe, which is why early-season Colorado is famous for it.</p>
<div class="mmwrap"><div class="mmctl"><label>Air at the surface <b id="mmTv"></b><input type="range" id="mmT" min="-20" max="32" value="5"></label><label>Snow depth <b id="mmDv"></b><input type="range" id="mmD" min="6" max="120" value="24"></label><p class="mmg"><span id="mmG"></span></p><p id="mmR" class="mmr"></p></div><svg id="mm" viewBox="0 0 300 330" role="img" aria-label="Snowpack temperature gradient simulator"></svg></div>
<div class="grains"><figure><svg data-grain="round" viewBox="-60 -60 120 120"></svg><figcaption><b>Rounds</b>Gentle gradient. Grains shrink, round and bond. Strong.</figcaption></figure><figure><svg data-grain="facet" viewBox="-60 -60 120 120"></svg><figcaption><b>Facets</b>Steep gradient. Flat faces and sharp edges, poor bonds. Weak.</figcaption></figure><figure><svg data-grain="depth" viewBox="-60 -60 120 120"></svg><figcaption><b>Depth hoar</b>Weeks of steep gradient near the ground. Large hollow cups. Very weak and long-lasting.</figcaption></figure></div>
{('<h4 class="rsh">Tonight at the resorts</h4><p class="mnote">'+str(nfacet)+' of '+str(len(grad))+' resorts are past the faceting line tonight, from the reported base and the forecast low.</p><div class="tw"><table class="rst"><thead><tr><th>Resort</th><th class="num">Base</th><th class="num">Low</th><th>Gradient</th><th class="num">°C/m</th><th class="gx"></th></tr></thead><tbody>'+gt+'</tbody></table></div>') if gt else ''}</section>
<section class="panel"><h3>Surface hoar: frost that becomes a trap</h3><p class="rsl">On a clear, calm night the snow surface radiates heat to space and gets colder than the air just above it. Water vapor freezes straight onto it as feathery crystals, the snow version of dew. They sparkle in the morning sun and ski beautifully. But once buried by the next storm, that layer of thin feathers stays weak for weeks and is behind many of the West's deadliest avalanches.</p>
<div class="rsfig">{HOAR_NIGHT}{HOAR_BURIED}</div>
<p class="rsl"><b>Recipe:</b> clear sky, light wind (a breeze helps by bringing fresh moist air, a strong wind mixes it away), humid air, and a long cold night.</p>
{('<h4 class="rsh">Surface hoar nights ahead</h4><p class="mnote">A rough read of the forecast: night cloud, wind and humidity. Not an avalanche forecast.</p><div class="tw"><table class="rst hoar"><thead><tr><th>Resort</th>'+''.join(f'<th class="hd">{esc(n.split()[0])}</th>' for n in nights)+'</tr></thead><tbody>'+ht+'</tbody></table></div><p class="hkey"><span><i class="h2"></i>Likely</span><span><i class="h1"></i>Possible</span><span><i class="h0"></i>Unlikely</span></p>') if ht else ''}
<p class="rsl">For real avalanche conditions, read the <a href="https://avalanche.state.co.us/">Colorado Avalanche Information Center</a> forecast.</p></section>
<section class="panel"><h3>How a slab lets go</h3><p class="rsl">The avalanches that catch skiers are mostly slabs: a cohesive sheet of snow that breaks loose all at once. The surprise of the last twenty years is that the crack does not need a slope to start.</p>
<div class="slabs">{SLAB}</div>
<p class="rsl">Because the layer <b>collapses</b> rather than only slides, a crack can start on flat ground and run uphill into steep terrain. That is why a whumpf on the flats is a warning about the slope above you. Once it is moving, the crack in the weak layer can travel at highway speed and beyond; on steep slopes it can overtake the snow's own shear waves.</p>
<p class="rsl"><b>Why Colorado is worse:</b> a shallow, cold early-season pack turns to facets and depth hoar at the ground, and later storms build slabs on top of it. In deeper, warmer snowpacks near the coast, weak layers tend to heal within days. Here they can last for weeks or all winter. The people who worked this out are at the bottom of the <a href="#history">History tab</a>.</p></section>
<p class="lede">The crystal shapes and chart follow Nakaya's and Libbrecht's published morphology diagrams, simplified; real snowflakes often grow through several zones on the way down and mix shapes. The gradient table assumes the ground is at 32°F and the snow surface is at the forecast low, which understates it on clear nights, when the surface runs colder than the air. Surface hoar odds use the forecast for each night: likely means under 25% cloud, wind 7 mph or less and humidity of 60% or more. Forecast updated {updated.strftime("%A %-I:%M %p").replace("AM","am").replace("PM","pm")}.</p></div>
'''
open('data/research.html','w').write(out)
print('research:',len(grad),'gradients,',ht.count('<tr'),'hoar rows')
