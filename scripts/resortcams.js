// Render each resort's own webcam page and keep the snow stake camera's image or player address.
const {chromium}=require('playwright');const fs=require('fs');
const PAGES={vail:'https://www.vail.com/the-mountain/mountain-conditions/mountain-cams.aspx',beavercreek:'https://www.beavercreek.com/the-mountain/mountain-conditions/mountain-cams.aspx',breckenridge:'https://www.breckenridge.com/the-mountain/mountain-conditions/mountain-cams.aspx',keystone:'https://www.keystoneresort.com/the-mountain/mountain-conditions/mountain-cams.aspx',crestedbutte:'https://www.skicb.com/the-mountain/mountain-conditions/mountain-cams.aspx',arapahoebasin:'https://www.arapahoebasin.com/mountain-cams/',copper:'https://www.coppercolorado.com/the-mountain/webcams/',eldora:'https://www.eldora.com/the-mountain/current-conditions/webcams/',purgatory:'https://www.purgatory.ski/mountain/weather-conditions-webcams/webcams/'};
(async()=>{const b=await chromium.launch();const out={};
await Promise.all(Object.entries(PAGES).map(async([k,u])=>{const p=await b.newPage();
try{await p.goto(u,{waitUntil:'domcontentloaded',timeout:45000});await p.waitForTimeout(6000);await p.evaluate(()=>scrollTo(0,document.body.scrollHeight));await p.waitForTimeout(2500);
const els=await p.evaluate(()=>[...document.querySelectorAll('iframe,img')].map(e=>{const s=e.getAttribute('data-lazy-src')||e.src||e.dataset.src||'';let h=e,t='';for(let i=0;i<6&&h;i++){h=h.parentElement;const x=h&&h.querySelector('h1,h2,h3,h4,h5,h6,[class*=title]');if(x){t=x.textContent.trim().slice(0,60);break}}return {kind:e.tagName==='IFRAME'?'iframe':'img',title:t,src:s}}));
const ok=e=>/^https:\/\//.test(e.src)&&!/offline|about:blank|bat\.bing|doubleclick|facebook|google|analytics|pixel/.test(e.src)&&new URL(e.src).host!==new URL(u).host;
// look for 'stake' in the address itself or a cam= name, never in the rest of the query (trackers carry the page title there)
const key=e=>{const x=new URL(e.src);return x.pathname+' '+(x.searchParams.get('cam')||'')};
let m=els.filter(e=>ok(e)&&/stake/i.test(key(e)));if(!m.length)m=els.filter(e=>ok(e)&&/snow\s*stake/i.test(e.title));
const seen=new Set();out[k]={page:u,cams:m.map(e=>({kind:e.kind,title:e.title,src:e.src.replace(/(%22|")+$/,'')})).filter(e=>!seen.has(e.src)&&seen.add(e.src)).slice(0,2)};
}catch(e){console.error('WARN resort cams',k,e.message.slice(0,80))}await p.close()}));
await b.close();fs.writeFileSync('data/resort_cams.json',JSON.stringify(out,null,1));console.log('resort cams:',Object.entries(out).map(([k,v])=>k+' '+v.cams.length).join(', '))})()
