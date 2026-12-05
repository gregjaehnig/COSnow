import json
TABS='<div class="tabs" role="tablist"><button type="button" role="tab" id="tab-terrain" data-v="terrain" aria-selected="true">Open terrain</button><button type="button" role="tab" id="tab-openings" data-v="openings" aria-selected="false">New openings</button><button type="button" role="tab" id="tab-weather" data-v="weather" aria-selected="false">Snow</button><button type="button" role="tab" id="tab-best" data-v="best" aria-selected="false">Best bet</button><button type="button" role="tab" id="tab-cams" data-v="cams" aria-selected="false">Snow stakes</button><button type="button" role="tab" id="tab-traffic" data-v="traffic" aria-selected="false">Traffic</button></div>\n'
WEATHER='<div class="view" id="view-weather" hidden><div><h3>Snow forecast and history from OpenSnow</h3><p class="lede">Each row runs left to right through the past 15 days, the last 24 hours, and the next 15 days; resorts with the most snow expected in the next five days come first. Past bars are reported inches on one shared scale. OpenSnow gives day-by-day forecast inches only to subscribers, so future days show its snow flag at two fixed heights, with expected inches and the low to high range for each 5-day block above. Forecast updated __FC__.</p>\n<div class="legend"><span><i class="sq o"></i>Reported snow</span><span><i class="sq f"></i>Reported, bigger day</span><span><i class="sq of"></i>Forecast: snow flagged</span><span><i class="sq ff"></i>Forecast: bigger snow day flagged</span></div></div>\n<div class="wxlist">__WX__</div></div>\n'
p=json.load(open('data/parts.json'))
OP=json.load(open('data/openings.json')); BB=json.load(open('data/best.json'))
import datetime
EX=json.load(open('data/extras.json'))
CAMS='<div class="view" id="view-cams" hidden><div><h3>Snow stake webcams</h3><p class="lede">Live snow stake images for resorts that have one, loaded fresh from OpenSnow\'s webcam mirror each time you open this tab. The time a stake was last cleared is in its name where the resort gives it.</p></div><div class="camgrid">'+EX['cams']+'</div><p class="note" id="cam-empty" hidden>No snow stake webcam for the selected passes.</p></div>\n'
TRAFFIC='<div class="view" id="view-traffic" hidden><div><h3>I-70 traffic for a Front Range driver</h3><p class="lede">The weekend forecast is GoI70\'s, updated on Thursdays and covering Golden through Vail. Departure times below are worked out from it.</p></div>'+EX['traffic']+'</div>\n'
since=datetime.date.fromisoformat(OP['since']).strftime('%B %-d')
OPEN='<div class="view" id="view-openings" hidden><div><h3>New terrain openings</h3><p class="lede">Lifts and runs seen open for the first time this season, newest first. Each is logged at the check where it first showed as open on the resort\'s own page, so the time is when this page noticed, not when the rope dropped. The log starts '+since+'.</p><div class="picker" style="margin-top:14px"><label for="opres"><span>Resort</span></label><select id="opres"><option value="">All resorts</option>'+OP['opts']+'</select><span class="legend" style="margin:0 0 0 8px"><span><i class="dot g"></i>Easier</span><span><i class="dot b"></i>Intermediate</span><span><i class="dot k"></i>Advanced</span><span><i class="dot p"></i>Park</span></span></div></div>'+(OP['html'] or '')+'<p class="note" id="op-empty" hidden>No new openings logged for this selection yet.</p></div>\n'
BEST='<div class="view" id="view-best" hidden><div><h3>Best bet</h3><p class="lede">Open resorts ranked out of 100: fresh snow before first chair (40), snow falling during the day (15), open terrain (20, by vertical feet of open runs with harder runs counting more: green 1, blue 2, black 3, double black 4), calm wind (15; gusts of 50 mph or more lose all of it and 20 more for lift-hold risk) and clear sky (10). Day-by-day inches are estimates, made by spreading OpenSnow\'s 5-day totals over the days it flags for snow.</p><div class="picker" style="margin-top:14px"><span>Day</span><button type="button" class="dayb" data-d="0" aria-pressed="true">Today, '+BB[0]['label']+'</button><button type="button" class="dayb" data-d="1" aria-pressed="false">Tomorrow, '+BB[1]['label']+'</button><button type="button" id="wild" style="border-style:dashed">Wildcard pick</button></div><div class="legend"><span><i class="sq s-fresh"></i>Fresh snow</span><span><i class="sq s-during"></i>Snow during the day</span><span><i class="sq s-terr"></i>Open terrain</span><span><i class="sq s-wind"></i>Calm wind</span><span><i class="sq s-sky"></i>Clear sky</span></div></div><ol class="bblist" id="bb0">'+BB[0]['html']+'</ol><ol class="bblist" id="bb1" hidden>'+BB[1]['html']+'</ol><p class="note" id="bb-empty" hidden>No open resort on the selected passes.</p></div>\n'

FETCHED=json.load(open('data/fetched.json'))['label']
FC=open('data/forecast_label.txt').read()
PASS={'epic':['vail','beavercreek','breckenridge','keystone','crestedbutte'],'ikon':['arapahoebasin','aspenmountain','aspenhighlands','buttermilk','snowmass','copper','eldora','steamboat','winterpark'],'indy':['sunlight'],'other':['loveland','monarch','purgatory','wolfcreekcolorado']}
for ps,keys in PASS.items():
    for k in keys:
        p['cards']=[c.replace(f'<section class="card" id="{k}"',f'<section class="card" data-pass="{ps}" id="{k}"') for c in p['cards']]
        p['rows']=[r.replace(f'<tr><td><a href="#{k}"',f'<tr data-pass="{ps}"><td><a href="#{k}"') for r in p['rows']]
p['cards']=[c if 'data-pass' in c else c.replace('<section class="card"','<section class="card" data-pass="other"') for c in p['cards']]
p['rows']=[r if 'data-pass' in r else r.replace('<tr>','<tr data-pass="other">',1) for r in p['rows']]
css='''
:root{ /* layout: summary table first, then one full-width map card per resort */
--bg:#f3f5f7;--panel:#ffffff;--ink:#16202b;--muted:#5d6b7a;--line:#d5dbe2;--accent:#c2410c;
--map-bg:#eef2f5;--closed:#c3ccd5;--green:#1f9d55;--blue:#1d6fd6;--black:#161a1f;--lift:#b4231f;--halo:#ffffff;
--obs:#2f6fde;--fc:#c9650a;--caption:#ffe27a;--caption-ink:#16202b;--display:"Barlow Condensed","Arial Narrow",sans-serif;--body:"Barlow","Helvetica Neue",Arial,sans-serif}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){color-scheme:dark;--bg:#0f151b;--panel:#18212a;--ink:#e8edf2;--muted:#9aa8b6;--line:#2c3945;--accent:#fb923c;--map-bg:#121a22;--closed:#3a4856;--green:#3ecf7c;--blue:#5aa5ff;--black:#f1f4f7;--lift:#ff6b5e;--halo:#121a22;--obs:#4f8fe8;--fc:#d9822b}}
:root[data-theme="dark"]{color-scheme:dark;--bg:#0f151b;--panel:#18212a;--ink:#e8edf2;--muted:#9aa8b6;--line:#2c3945;--accent:#fb923c;--map-bg:#121a22;--closed:#3a4856;--green:#3ecf7c;--blue:#5aa5ff;--black:#f1f4f7;--lift:#ff6b5e;--halo:#121a22;--obs:#4f8fe8;--fc:#d9822b}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font-family:var(--body);font-size:16px;line-height:1.5}
main{max-width:1100px;margin:0 auto;padding:32px 16px 64px;display:flex;flex-direction:column;gap:28px}
h1{font-family:var(--display);font-weight:700;font-size:44px;line-height:1.05;margin:0 0 8px;text-wrap:balance;text-transform:uppercase;letter-spacing:.01em}
h2{font-family:var(--display);font-weight:600;font-size:30px;line-height:1.1;margin:0;text-transform:uppercase;letter-spacing:.02em}
h3{font-family:var(--display);font-weight:600;font-size:20px;margin:0 0 8px;text-transform:uppercase;letter-spacing:.04em}
p{margin:0}.lede{max-width:65ch;color:var(--muted)}a{color:var(--accent)}a:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.top{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr);gap:24px;align-items:start}
@media(max-width:760px){.top{grid-template-columns:1fr}h1{font-size:34px}}
.panel,.card{background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:20px}
.tw{overflow-x:auto}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{text-align:left;padding:6px 10px 6px 0;border-bottom:1px solid var(--line);white-space:nowrap}th{font-size:13px;color:var(--muted);font-weight:500;text-transform:uppercase;letter-spacing:.05em}
.num{text-align:right;padding-right:0}
.legend{display:flex;flex-wrap:wrap;gap:8px 18px;font-size:14px;color:var(--muted);margin-top:14px}.legend span{display:inline-flex;align-items:center;gap:6px}
.sw{display:inline-block;width:26px;height:0;border-top:4px solid}.sw.g{border-color:var(--green)}.sw.b{border-color:var(--blue)}.sw.k{border-color:var(--black)}.sw.c{border-color:var(--closed);border-top-width:2px}.sw.l{border-color:var(--lift);border-top-width:2px}.sw.inf{border-top:3px dotted var(--accent)}.sw.lc{border-top:2px dashed var(--closed)}
.card{display:flex;flex-direction:column;gap:14px}.meta{display:flex;flex-wrap:wrap;gap:6px 16px;align-items:center;font-size:14px;color:var(--muted);margin-top:8px}
.pill{background:var(--accent);color:var(--panel);font-weight:600;padding:2px 10px;border-radius:999px}
.map{border:1px solid var(--line);border-radius:4px;overflow:hidden;background:var(--map-bg)}svg{display:block;width:100%;height:auto}
.bg{fill:var(--map-bg)}path{fill:none;stroke-linecap:round;stroke-linejoin:round}
.c{stroke:var(--closed);stroke-width:1.3}.c.poly{fill:var(--closed);fill-opacity:.18;stroke-width:.6}
.o{stroke-width:4.5}.dg{stroke:var(--green)}.db{stroke:var(--blue)}.dk{stroke:var(--black)}.du{stroke:var(--accent)}
.o.poly{stroke-width:1.5;fill-opacity:.28}.dg.poly{fill:var(--green)}.db.poly{fill:var(--blue)}.dk.poly{fill:var(--black)}.du.poly{fill:var(--accent)}
.inf{stroke:var(--accent);stroke-width:3;stroke-dasharray:1 6}.strip .inf{stroke-width:6;stroke-dasharray:1 11}.lo{stroke:var(--lift);stroke-width:2}.ls{fill:var(--lift)}.lc{stroke:var(--closed);stroke-width:1.3;stroke-dasharray:5 5}
text{font-family:var(--body);fill:var(--ink);paint-order:stroke;stroke:var(--halo);stroke-width:3.5px;stroke-linejoin:round;font-weight:600}
.ll{fill:var(--lift);font-style:italic;font-weight:500}.sb path{stroke:var(--ink);stroke-width:1.5}.sb text{font-weight:500}
.note{font-size:14px;color:var(--muted);max-width:80ch}
.closed{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:6px 20px}.closed span{color:var(--muted)}

.picker{display:flex;flex-wrap:wrap;gap:8px;align-items:center}.picker span{font-size:13px;color:var(--muted);text-transform:uppercase;letter-spacing:.05em;margin-right:4px}
.picker button{font:600 15px var(--body);padding:7px 16px;border-radius:999px;border:2px solid var(--ink);background:transparent;color:var(--ink);cursor:pointer}
.picker button[aria-pressed="true"]{background:var(--ink);color:var(--bg)}.picker button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.strip{display:flex;flex-wrap:wrap;gap:8px;background:var(--ink);padding:8px;border-radius:4px}
.strip a{position:relative;display:block;height:215px;flex:1 1 auto;background:var(--map-bg);overflow:hidden;text-decoration:none;min-width:150px}
.strip svg{width:100%;height:100%}.strip text,.strip .sb,.strip .lc{display:none}.strip .o{stroke-width:9}.strip .c{stroke-width:2}.strip .lo{stroke-width:3.5}.strip .ls{r:5px}
.strip b{position:absolute;left:0;top:0;background:var(--caption);color:var(--caption-ink);font:700 17px/1 var(--display);text-transform:uppercase;letter-spacing:.03em;padding:5px 9px 4px;border-right:3px solid var(--ink);border-bottom:3px solid var(--ink)}
.strip i{position:absolute;right:0;bottom:0;background:var(--panel);color:var(--ink);font:600 13px/1 var(--body);font-style:normal;padding:5px 8px;border-left:3px solid var(--ink);border-top:3px solid var(--ink);font-variant-numeric:tabular-nums}
.strip .empty{flex:1;color:var(--bg);padding:18px;font-size:15px}
@media(max-width:600px){.strip{gap:6px;padding:6px}.strip a{flex:1 1 44%!important;height:150px;min-width:0}.strip b{font-size:14px}.strip i{font-size:11px}.map{overflow-x:auto}.map svg{min-width:720px}main{padding-top:20px}.card,.panel{padding:14px}}
.tabs{display:flex;gap:4px;border-bottom:3px solid var(--ink);overflow-x:auto}.tabs button{white-space:nowrap;flex:none}.tabs button{font:600 19px var(--display);text-transform:uppercase;letter-spacing:.04em;padding:9px 18px 7px;border:0;border-radius:6px 6px 0 0;background:transparent;color:var(--muted);cursor:pointer}
.tabs button[aria-selected="true"]{background:var(--ink);color:var(--bg)}.tabs button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.view{display:flex;flex-direction:column;gap:28px}
.strip a{display:flex;flex-direction:column;height:auto;position:static;color:var(--caption-ink)}
.strip .cap{display:flex;justify-content:space-between;align-items:center;gap:8px;background:var(--caption);border-bottom:3px solid var(--ink);padding:5px 9px 4px}
.strip b,.strip i{position:static;border:0;padding:0;background:none;color:var(--caption-ink)}.strip i{white-space:nowrap}
.strip svg{height:190px;flex:none}
.wxlist{display:flex;flex-direction:column;gap:10px}
.wx{background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:14px 18px;display:flex;flex-direction:column;gap:10px}
.wxtop{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-end;gap:10px 28px}
.wx h2{font-size:24px}.wx .meta{margin-top:6px}.tag{border:1.5px solid var(--ink);color:var(--ink);border-radius:999px;padding:0 8px;font-weight:600;font-size:12px;text-transform:uppercase;letter-spacing:.05em}
.wxs{margin:0;display:flex;gap:22px}.wxs dt{font-size:11px;color:var(--muted);text-transform:uppercase;letter-spacing:.05em;white-space:nowrap}.wxs dd{margin:0;font:600 22px/1.1 var(--display);font-variant-numeric:tabular-nums}
.tlwrap{overflow-x:auto}.tl{display:block;width:auto;max-width:none;height:auto;margin:0 auto}
.sn{fill:var(--obs);stroke:none}.big{fill:var(--fc);stroke:none}.fc{fill-opacity:.5}.sn.fc{stroke:var(--obs);stroke-width:1.2}.big.fc{stroke:var(--fc);stroke-width:1.2}
.zero{stroke:var(--closed);stroke-width:3}.ax{stroke:var(--line);stroke-width:1}.br{stroke:var(--muted);stroke-width:1}
.cbox{fill:var(--bg);stroke:var(--line)}.cin{fill:var(--panel);stroke:var(--line)}
.hit{fill:transparent;stroke:none}.hit:hover{fill:var(--ink);fill-opacity:.07}
.wx text{stroke:none;text-anchor:middle;font-weight:500;font-variant-numeric:tabular-nums}
.wx .v{font-size:10px;fill:var(--ink);font-weight:600}.wx .dl{font-size:11px;fill:var(--muted)}.wx .dn{font-size:10px;fill:var(--muted)}.wx .wk{fill:var(--ink);font-weight:700}
.wx .bt{font-size:10px;fill:var(--muted);text-transform:uppercase;letter-spacing:.04em}.wx .bv{font-size:13px;fill:var(--ink);font-weight:700}
.wx .ct{font-size:12px;fill:var(--ink);font-weight:700}.wx .cv{font-size:30px;fill:var(--ink);font-weight:700;font-family:var(--display)}.wx .cs{font-size:11px;fill:var(--muted)}
.wx .rl{font-size:9.5px;fill:var(--muted);text-anchor:end}.wx .tx{font-size:10px;fill:var(--ink);font-weight:600}.wx .tn{font-size:10px;fill:var(--muted)}
.sq{display:inline-block;width:12px;height:12px;border-radius:2px}.sq.o{background:var(--obs)}.sq.f{background:var(--fc)}.sq.of{background:var(--obs);opacity:.5;outline:1.2px solid var(--obs)}.sq.ff{background:var(--fc);opacity:.5;outline:1.2px solid var(--fc)}.wk{display:inline-block;width:2px;height:14px;background:var(--ink);margin:0 5px}
#tip{position:fixed;z-index:9;pointer-events:none;background:var(--ink);color:var(--bg);font-size:13px;padding:5px 9px;border-radius:4px;max-width:260px}
@media(max-width:600px){.strip svg{height:130px}.tabs button{font-size:16px;padding:8px 12px 6px}}
.picker select{font:600 15px var(--body);padding:7px 12px;border-radius:999px;border:2px solid var(--ink);background:var(--panel);color:var(--ink)}
.opday{display:flex;flex-direction:column;gap:10px}.opday h3{margin:0;display:flex;flex-wrap:wrap;gap:4px 14px;align-items:baseline;border-bottom:2px solid var(--ink);padding-bottom:4px}.opday h3 span{font:500 14px var(--body);color:var(--muted);text-transform:none;letter-spacing:0}
.oplist{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:10px}
.op{background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:14px 18px;display:flex;flex-direction:column;gap:10px}.op h2{font-size:24px}.op h2 a,.bb h2 a{color:inherit;text-decoration:none}.op h2 a:hover,.bb h2 a:hover{text-decoration:underline}
.opitems{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:6px 8px}.opitems li{display:inline-flex;align-items:center;gap:6px;font-size:15px;padding:2px 10px 2px 8px;border:1px solid var(--line);border-radius:999px}
.opitems .lift{background:var(--lift);border-color:var(--lift);color:var(--panel);padding:3px 12px;font-size:16px}.opitems .lift b{font-weight:700}.opitems .lift span{font-size:11px;text-transform:uppercase;letter-spacing:.06em;opacity:.85}
.dot{display:inline-block;width:10px;height:10px;border-radius:50%;background:var(--muted)}.dot.g{background:var(--green)}.dot.b{background:var(--blue);border-radius:2px}.dot.k{background:var(--black);transform:rotate(45deg);border-radius:1px}.dot.p{background:var(--accent);border-radius:3px;width:14px;height:8px}
.bblist{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:10px;counter-reset:bb}
.bb{counter-increment:bb;background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:12px 18px;display:flex;flex-direction:column;gap:8px}
.bbh{display:flex;align-items:center;gap:12px}.bbh h2{font-size:24px}.bbh h2::before{content:counter(bb) ". ";color:var(--muted)}.bbs{margin-left:auto;font:700 30px/1 var(--display);font-variant-numeric:tabular-nums}
.bbbar{display:flex;gap:2px;height:12px;background:var(--bg);border-radius:3px;overflow:hidden}.bbbar i{display:block;height:100%}
.s-fresh{background:var(--obs)}.s-during{background:var(--fc)}.s-terr{background:var(--green)}.s-wind{background:var(--muted)}.s-sky{background:var(--caption);outline:1px solid var(--line);outline-offset:-1px}
.chips{display:flex;flex-wrap:wrap;gap:6px}.chip{font-size:13px;padding:1px 9px;border-radius:999px;border:1px solid var(--line);color:var(--muted)}.chip.snow{color:var(--ink);border-color:var(--obs);font-weight:600}.chip.terr{color:var(--ink);border-color:var(--green);font-weight:600}.chip.sun{color:var(--caption-ink);background:var(--caption);border-color:var(--caption)}.chip.mid{color:var(--ink);border-color:var(--accent)}.chip.warn{background:var(--lift);border-color:var(--lift);color:var(--panel);font-weight:600}
.bb.first{border:3px solid var(--ink);padding:16px 18px}.bb.first .bbh h2{font-size:34px}.bb.first .bbh h2::before{content:"Best bet: ";color:var(--accent)}.bb.first .bbs{font-size:44px}.bb.first .bbbar{height:16px}
.bb.wild{outline:3px solid var(--accent);outline-offset:2px}.bb.wild .bbh::after{content:"Wildcard";font:700 13px var(--body);text-transform:uppercase;letter-spacing:.06em;color:var(--accent)}
@media(max-width:600px){.tf td,.tf th{font-size:14px;padding-right:10px}.tf tbody th{white-space:normal}.tabs button{font-size:15px!important;padding:8px 9px 6px!important;letter-spacing:.02em}.view>div>.lede{font-size:14px}.bb.first .bbh h2{font-size:26px}.bbh h2{font-size:21px}.bbh{gap:8px}}
.camgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:12px}
.cam{margin:0;background:var(--panel);border:1px solid var(--line);border-radius:6px;overflow:hidden;display:flex;flex-direction:column}.cam img{display:block;width:100%;height:auto;aspect-ratio:16/9;object-fit:cover;background:var(--map-bg)}.camerr{margin:0;padding:28px 16px;background:var(--map-bg);color:var(--muted);font-size:14px}.cam figcaption{padding:12px 16px 14px;display:flex;flex-direction:column;gap:4px}.cam h2{font-size:22px}.cam .meta{margin-top:2px}
.tf td,.tf th{white-space:normal;vertical-align:top;padding:8px 14px 8px 0}.tf tbody th{font-size:15px;color:var(--ink);text-transform:none;letter-spacing:0;font-weight:600;white-space:nowrap}.tf td.busy{font-weight:600}.tf td.busy::before{content:"";display:inline-block;width:9px;height:9px;border-radius:50%;background:var(--lift);margin-right:7px}.tf td.ok{color:var(--muted)}.tf tr.today th{color:var(--accent)}
.lot small{display:block;font-size:12px;color:var(--muted)}.lot td.num{padding-left:14px;vertical-align:middle}.lots{align-items:start;display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px;margin-top:14px}.lot{background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:14px 18px;display:flex;flex-direction:column;gap:8px}.lot.today{border:3px solid var(--ink)}.lot h2{font-size:24px}.big-ok{font:700 22px/1.2 var(--display);text-transform:uppercase;letter-spacing:.02em;color:var(--green)}.lot td b{font:700 19px var(--display)}
.glinks{list-style:none;margin:12px 0 0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:6px 24px}.glinks li{display:flex;gap:12px;align-items:baseline;font-size:15px}.glinks span{flex:1;font-weight:600}
[hidden]{display:none!important}
footer{font-size:14px;color:var(--muted);max-width:80ch;display:flex;flex-direction:column;gap:8px}
'''
html=f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Colorado Open Terrain Maps</title><link rel="manifest" href="manifest.webmanifest"><link rel="apple-touch-icon" href="icon-180.png"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="CO Snow"><meta name="theme-color" content="#16202b">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow:ital,wght@0,400;0,500;0,600;1,500&family=Barlow+Condensed:wght@600;700&display=swap"><style>{css}</style></head><body><main>
<div><h1>Colorado open terrain and snow</h1><p class="lede">Open terrain maps, new openings, snow outlook and a best-bet ranking for Colorado resorts, by pass. Terrain status was read from each resort's own page on {FETCHED}, by following the terrain status links on OpenSnow; snow data is OpenSnow's.</p></div>

__TABS__<div class="view" id="view-terrain"><div class="strip" id="strip" aria-label="All selected resorts at a glance"></div>
<div class="top"><div><h3>Reading the maps</h3><div class="legend" style="margin-top:0"><span><i class="sw g"></i>Open, easier</span><span><i class="sw b"></i>Open, intermediate</span><span><i class="sw k"></i>Open, advanced or expert</span><span><i class="sw inf"></i>Likely connection, inferred</span><span><i class="sw c"></i>Closed or no status</span><span><i class="sw l"></i>Lift open or scheduled</span><span><i class="sw lc"></i>Lift closed</span></div><p class="note" style="margin-top:14px">Each panel in the strip is one resort at its own scale. Select a panel to jump to its full map with trail and lift names.</p><p class="note" id="indy-note" style="margin-top:10px" hidden>No Indy Pass resort in Colorado has a mappable open-terrain list right now.</p></div>
<div class="panel"><h3>Open resorts</h3><div class="tw"><table><thead><tr><th>Resort</th><th class="num">OpenSnow</th><th class="num">Trails open</th><th class="num">Listed</th></tr></thead><tbody>{''.join(p['rows'])}</tbody></table></div></div></div>
{''.join(p['cards'])}
<section class="panel"><h3>Not mapped</h3><ul class="closed">{''.join(p['closed'])}</ul><p class="note" style="margin-top:12px">A resort listed here as open has no terrain status link on OpenSnow, or its page could not be read, so there is no trail list to map.</p></section>
</div>__OPEN____WEATHER____BEST____CAMS____TRAFFIC__<footer><p>Trail and lift geometry comes from OpenStreetMap contributors through OpenSkiMap; difficulty colors follow OpenStreetMap's ratings, which can differ from the resort's. Pass groupings (Epic, Ikon, Indy) are from general knowledge of pass membership, not from the resort pages, so confirm access and blackout dates with your pass. Trails are matched to the map by name. Dotted orange links are inferred, not reported: where an open trail starts or ends away from a lift or other open terrain, the map follows mapped trails downhill or uphill to the nearest one. Where a resort reports upper and lower sections separately and the map has one line for the whole run, the whole line is drawn open if any section is open.</p><p>Lifts marked open or scheduled are the ones each resort listed to run when the page was read; some resorts list no lift status overnight. Trail status changes daily, so check the resort link on each map before you go.</p></footer>
</main>__JS__</body></html>'''
TABS=TABS+'<div class="picker" role="group" aria-label="Filter by ski pass"><span>Ski pass</span><button type="button" id="pass-epic" data-p="epic" aria-pressed="true">Epic</button><button type="button" id="pass-ikon" data-p="ikon" aria-pressed="true">Ikon</button><button type="button" id="pass-indy" data-p="indy" aria-pressed="false">Indy</button><button type="button" id="pass-other" data-p="other" aria-pressed="false">Independent</button></div>'
html=html.replace('__JS__',open('scripts/strip.html').read()).replace('__TABS__',TABS).replace('__OPEN__',OPEN).replace('__CAMS__',CAMS).replace('__TRAFFIC__',TRAFFIC).replace('__BEST__',BEST).replace('__WEATHER__',WEATHER.replace('__FC__',FC).replace('__WX__',open('data/weather_rows.html').read())); open('dist/index.html','w').write(html); print(len(html))
