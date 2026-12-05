// Render hand-drawn lesson images (draw-like-me style) to PNG.
// Usage: node render.mjs                 -> every src/**/*.js
//        node render.mjs src/stage4/*.js -> just those
// Each drawing file starts with header comments:
//   // size: 2000x1000
//   // out: images/stage2/fact_model/model_layers_in_dbt.png   (repeatable)
// and the rest is JS run in the page with the helpers below in scope.
import { readFileSync, readdirSync, statSync, mkdirSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(HERE, '..');
const rough = readFileSync(join(HERE, 'node_modules/roughjs/bundled/rough.js'), 'utf8');
const font = readFileSync(join(HERE, 'node_modules/@fontsource/architects-daughter/files/architects-daughter-latin-400-normal.woff2')).toString('base64');

const helpers = String.raw`
const svg=document.getElementById('s'); const rc=rough.svg(svg); let seed=7;
const INK='#111', BLUE='#2f6fdb', VIOLET='#7c3aed', GREY='#666';   // VIOLET = Substack theme colour
const O=(o={})=>Object.assign({stroke:INK,strokeWidth:3.2,roughness:1.6,bowing:1.2,seed:seed++},o);
const add=n=>{svg.appendChild(n);return n;};
const rect=(x,y,w,h,o)=>add(rc.rectangle(x,y,w,h,O(o)));
const ell=(cx,cy,w,h,o)=>add(rc.ellipse(cx,cy,w,h,O(o)));
const line=(x1,y1,x2,y2,o)=>add(rc.line(x1,y1,x2,y2,O(o)));
const curve=(pts,o)=>add(rc.curve(pts,O(o)));
const arrow=(pts,o={})=>{curve(pts,o);const c=o.stroke||INK;const [x2,y2]=pts[pts.length-1],[x1,y1]=pts[pts.length-2];const a=Math.atan2(y2-y1,x2-x1),L=26;
  add(rc.polygon([[x2,y2],[x2-L*Math.cos(a-0.45),y2-L*Math.sin(a-0.45)],[x2-L*Math.cos(a+0.45),y2-L*Math.sin(a+0.45)]],O({stroke:c,fill:c,fillStyle:'solid'})));};
// violet highlighter swipe behind something: call BEFORE drawing the ink on top
const highlight=(x,y,w,h)=>{const g=add(rc.rectangle(x,y,w,h,O({stroke:'none',fill:VIOLET,fillStyle:'solid',roughness:2.2})));g.setAttribute('opacity','0.28');return g;};
const text=(s,x,y,size,anchor='middle',color=INK)=>{const t=document.createElementNS('http://www.w3.org/2000/svg','text');
  t.setAttribute('x',x);t.setAttribute('y',y);t.setAttribute('font-size',size);t.setAttribute('text-anchor',anchor);t.setAttribute('fill',color);
  t.setAttribute('xml:space','preserve');t.style.whiteSpace='pre';t.textContent=s;svg.appendChild(t);return t;};
const signature=()=>text('AE Handbook',W-60,H-50,34,'end',GREY);
// multi-line text (code, yaml, terminal output); leading spaces are kept
const lines=(arr,x,y,size,lh=size*1.35,anchor='start',color=INK)=>arr.forEach((s,i)=>text(s,x,y+i*lh,size,anchor,color));
// warehouse cylinder: top-left x,y, width w, height h
const cyl=(x,y,w,h,o={})=>{const e=Math.max(30,w*0.22);
  ell(x+w/2,y+e/2,w,e,o); line(x,y+e/2,x,y+h-e/2,o); line(x+w,y+e/2,x+w,y+h-e/2,o);
  curve([[x,y+h-e/2],[x+w*0.25,y+h-e*0.08],[x+w*0.5,y+h],[x+w*0.75,y+h-e*0.08],[x+w,y+h-e/2]],o);};
// sketched window chrome; kind: 'browser' | 'terminal' | 'editor'. Returns content top y.
const frame=(x,y,w,h,kind='editor',title='')=>{rect(x,y,w,h,{strokeWidth:3});line(x,y+70,x+w,y+70,{strokeWidth:2.4});
  [0,1,2].forEach(i=>ell(x+40+i*38,y+35,22,22,{strokeWidth:2}));
  if(kind==='browser')rect(x+170,y+14,w-210,42,{strokeWidth:1.8});
  if(kind==='terminal')text('>_',x+w-40,y+50,40,'end',GREY);
  if(title)text(title,kind==='browser'?x+195:x+w/2,y+49,36,kind==='browser'?'start':'middle',kind==='browser'?GREY:INK);
  return y+70;};
`;

// people helper, verbatim from the draw-like-me skill
const person = String.raw`
function person(cx,gy,o={}){
  const s=o.s||1, look=(o.look||0)*8*s, P=(x,y)=>[cx+x*s,gy-y*s];
  const L=(a,b,w=3.2)=>line(...P(...a),...P(...b),{strokeWidth:w*s});
  const C=(pts,w=3.2)=>curve(pts.map(p=>P(...p)),{strokeWidth:w*s});
  for(let i=0;i<9;i++)line(...P(-75+i*17,-4),...P(-63+i*17,8),{strokeWidth:1.6,roughness:0.8});
  L([-14,285],[-34,20]); L([14,285],[36,20]);
  ell(...P(-48,12),46*s,20*s,{strokeWidth:2.6*s}); ell(...P(50,12),46*s,20*s,{strokeWidth:2.6*s});
  rect(...P(-22,500),44*s,215*s,{fill:'#fff',fillStyle:'solid',strokeWidth:3.2*s});
  L([0,500],[0,545]);
  const pose=o.pose||'rest';
  if(pose==='wave'){C([[-20,488],[-75,560],[-90,640]]);ell(...P(-92,655),24*s,24*s,{strokeWidth:2.4*s});}
  else {C([[-20,488],[-50,420],[-45,330]]);ell(...P(-44,318),24*s,26*s,{strokeWidth:2.4*s});}
  if(pose==='think'){C([[20,488],[70,470],[30,566]]);ell(...P(22,578),26*s,26*s,{strokeWidth:2.4*s});}
  else if(pose==='point'){const [tx,ty]=o.to||[cx+220*s,gy-560*s];const [sx,sy]=P(20,488);
    const hx=sx+(tx-sx)*0.85,hy=sy+(ty-sy)*0.85; curve([[sx,sy],[sx+(hx-sx)*0.5,sy+(hy-sy)*0.5-12*s],[hx,hy]],{strokeWidth:3.2*s});
    ell(hx,hy,24*s,22*s,{strokeWidth:2.4*s});line(hx,hy,hx+(tx-hx)*0.6,hy+(ty-hy)*0.6,{strokeWidth:2.6*s});}
  else {C([[20,488],[50,420],[45,330]]);ell(...P(44,318),24*s,26*s,{strokeWidth:2.4*s});}
  ell(...P(0,630),150*s,160*s,{fill:'#fff',fillStyle:'solid',strokeWidth:3.2*s});
  C([[-22,705],[-30,735],[-45,742]],2.6);C([[-5,708],[-2,745],[-15,760]],2.6);C([[12,706],[20,740],[38,748]],2.6);
  [-22,22].forEach(x=>ell(cx+x*s+look,gy-650*s,11*s,18*s,{fill:INK,fillStyle:'solid',strokeWidth:1.2}));
  const mood=o.mood||'neutral', my=gy-600*s;
  if(mood==='happy')curve([[cx-22*s+look,my],[cx+look,my+14*s],[cx+22*s+look,my]],{strokeWidth:2.4*s});
  else if(mood==='unsure'){curve([[cx-20*s+look,my+6*s],[cx+look,my-4*s],[cx+20*s+look,my+4*s]],{strokeWidth:2.4*s});
    line(cx-36*s+look,gy-674*s,cx-12*s+look,gy-684*s,{strokeWidth:2.2*s});line(cx+12*s+look,gy-684*s,cx+34*s+look,gy-674*s,{strokeWidth:2.2*s});}
  else line(cx-16*s+look,my,cx+16*s+look,my,{strokeWidth:2.4*s});
}
`;

const walk = d => readdirSync(d).flatMap(f => { const p = join(d, f); return statSync(p).isDirectory() ? walk(p) : p.endsWith('.js') ? [p] : []; });
const files = process.argv.length > 2 ? process.argv.slice(2).map(f => resolve(f)) : walk(join(HERE, 'src'));

const browser = await chromium.launch();
let failed = 0;
for (const file of files) {
  const src = readFileSync(file, 'utf8');
  const size = src.match(/^\/\/ size: (\d+)x(\d+)/m);
  const outs = [...src.matchAll(/^\/\/ out: (\S+)/gm)].map(m => m[1]);
  if (!size || !outs.length) { console.log('SKIP (no size/out header):', file); failed++; continue; }
  const [W, H] = [+size[1], +size[2]];
  const html = `<style>@font-face{font-family:hand;src:url(data:font/woff2;base64,${font})}
body{margin:0} svg{display:block;background:#fff} text{font-family:hand}</style>
<svg id=s width=${W} height=${H} viewBox="0 0 ${W} ${H}"></svg>
<script>${rough}</script><script>const W=${W},H=${H};${helpers}${person}${src}</script>`;
  const page = await browser.newPage({ viewport: { width: W, height: H } });
  let err = null;
  page.on('pageerror', e => { err = e; });
  await page.setContent(html);
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(300);
  if (err) { console.log('JS ERROR:', file, String(err)); failed++; await page.close(); continue; }
  for (const out of outs) {
    const p = join(ROOT, out);
    mkdirSync(dirname(p), { recursive: true });
    await page.screenshot({ path: p });
    console.log('saved', out);
  }
  await page.close();
}
await browser.close();
process.exit(failed ? 1 : 0);
