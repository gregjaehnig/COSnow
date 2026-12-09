// Render each resort's own webcam page and keep the snow stake camera's image or player address.
const {chromium}=require('playwright');const fs=require('fs');
const PAGES={vail:'https://www.vail.com/the-mountain/mountain-conditions/mountain-cams.aspx',beavercreek:'https://www.beavercreek.com/the-mountain/mountain-conditions/mountain-cams.aspx',breckenridge:'https://www.breckenridge.com/the-mountain/mountain-conditions/mountain-cams.aspx',keystone:'https://www.keystoneresort.com/the-mountain/mountain-conditions/mountain-cams.aspx',crestedbutte:'https://www.skicb.com/the-mountain/mountain-conditions/mountain-cams.aspx',arapahoebasin:'https://www.arapahoebasin.com/mountain-cams/',copper:'https://www.coppercolorado.com/the-mountain/webcams/',eldora:'https://www.eldora.com/the-mountain/current-conditions/webcams/',purgatory:'https://www.purgatory.ski/mountain/weather-conditions-webcams/webcams/',
loveland:'https://skiloveland.com/webcams/',monarch:'https://skimonarch.com/conditions/cams/',sunlight:'https://sunlightmtn.com/mountain-information/live-cam',skicooper:'https://www.skicooper.com/weather-webcams/',
powderhorn:'https://www.powderhorn.com/webcams/',telluride:'https://tellurideskiresort.com/webcams/',wolfcreekcolorado:'https://wolfcreekski.com/webcams/'};
(async()=>{const b=await chromium.launch();const out={};
const todo=Object.entries(PAGES);const work=async([k,u])=>{const p=await b.newPage();
try{await p.goto(u,{waitUntil:'domcontentloaded',timeout:45000});await p.waitForTimeout(6000);await p.evaluate(()=>scrollTo(0,document.body.scrollHeight));await p.waitForTimeout(2500);
const els=await p.evaluate(()=>[...document.querySelectorAll('iframe,img')].map(e=>{const s=e.getAttribute('data-lazy-src')||e.src||e.dataset.src||'';let h=e,t='';for(let i=0;i<6&&h;i++){h=h.parentElement;const x=h&&h.querySelector('h1,h2,h3,h4,h5,h6,[class*=title]');if(x){t=x.textContent.trim().slice(0,60);break}}return {kind:e.tagName==='IFRAME'?'iframe':'img',title:t,src:s}}));
const ok=e=>/^https:\/\//.test(e.src)&&!/offline|about:blank|bat\.bing|doubleclick|facebook|google|analytics|pixel/.test(e.src)&&new URL(e.src).host!==new URL(u).host;
// look for 'stake' in the address itself or a cam= name, never in the rest of the query (trackers carry the page title there)
const key=e=>{const x=new URL(e.src);return x.pathname+' '+(x.searchParams.get('cam')||'')+' '+(x.searchParams.get('alias')||'')};
let m=els.filter(e=>ok(e)&&/stake/i.test(key(e)));if(!m.length)m=els.filter(e=>ok(e)&&/snow\s*stake/i.test(e.title));
// no stake camera: take the resort's first two live cameras from the camera hosts we know how to show
const stake=m.length>0;
if(!m.length)m=els.filter(e=>/^https:\/\//.test(e.src)&&(e.kind==='iframe'?/brownrice\.com\/embed|hdrelay\.io\/player|ipcamlive\.com\/player\/player|cams\.skiloveland\.com|:8443\//.test(e.src):/hdrelay\.com\/camera\/[^/]+\/snapshot/.test(e.src)));
m=m.map(e=>({...e,src:e.src.replace(/&em=1$/,'')}));
const tt={};for(const e of m)tt[e.src]=e.title;m=m.map(e=>({...e,title:tt[e.src]}));   // a camera listed twice keeps its more specific, later heading
const seen=new Set();out[k]={page:u,cams:m.map(e=>({kind:e.kind,title:e.title,stake,src:e.src.replace(/(%22|")+$/,'')})).filter(e=>!seen.has(e.src)&&seen.add(e.src)).slice(0,2)};
}catch(e){console.error('WARN resort cams',k,e.message.slice(0,80))}await p.close()};
await Promise.all([0,1,2,3].map(async()=>{while(todo.length)await work(todo.shift())}));   // four pages at a time; more than that and slow pages come back empty
await b.close();
// a resort whose page gave nothing this time keeps the cameras found on an earlier run
const CF='history/resort_cams.json';let last={};try{last=JSON.parse(fs.readFileSync(CF))}catch(e){}
for(const k of Object.keys(PAGES)){if(out[k]&&out[k].cams.length)last[k]=out[k];else if(last[k])out[k]={...last[k],kept:true}}
fs.writeFileSync(CF,JSON.stringify(last,null,1));
fs.writeFileSync('data/resort_cams.json',JSON.stringify(out,null,1));console.log('resort cams:',Object.entries(out).map(([k,v])=>k+' '+v.cams.length).join(', '))})()
