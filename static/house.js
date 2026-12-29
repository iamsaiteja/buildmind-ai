'use strict';
const $=id=>document.getElementById(id),form=$('design-form'),svg=$('house-scene'),ns='http://www.w3.org/2000/svg';
const nfmt=n=>Number(n).toLocaleString('en-IN',{maximumFractionDigits:2}),inr=n=>'₹'+nfmt(n);
const html=(t,s)=>{const x=document.createElement(t);if(s!==undefined)x.textContent=s;return x};
const colors={living:'#b9dfc4',kitchen:'#f8d9a2',bath:'#b6ddeb',bed:'#d8c9f5',hall:'#e8e6de'};
let d=null,view='exterior',angle=45,orbitTimer=null,source=null,refUrl=null,sample=true,rendered=null;
function shape(type,attrs,text){const e=document.createElementNS(ns,type);for(const [k,v] of Object.entries(attrs))e.setAttribute(k,String(v));if(text!==undefined)e.textContent=text;svg.append(e);return e}
function polygon(points,fill,stroke='#789286',width=1){return shape('polygon',{points:points.map(p=>p.join(',')).join(' '),fill,stroke,'stroke-width':width,'stroke-linejoin':'round'})}
function line(a,b,stroke='#436b5a',width=1.3,dash=''){return shape('line',{x1:a[0],y1:a[1],x2:b[0],y2:b[1],stroke,'stroke-width':width,'stroke-dasharray':dash})}
function label(p,text,size=12,fill='#214b3c',weight=700){return shape('text',{x:p[0],y:p[1],fill,'font-size':size,'font-weight':weight,'text-anchor':'middle','dominant-baseline':'middle'},text)}
const rect=(x,y,w,h,z=0)=>[[x,y,z],[x+w,y,z],[x+w,y+h,z],[x,y+h,z]];
function projection(){
 const a=angle*Math.PI/180,cs=Math.cos(a),sn=Math.sin(a);
 const raw=([x,y,z])=>[cs*x-sn*y,(sn*x+cs*y)*.54-z*.9];
 const height=view==='exterior'?d.height*d.floors+1:2.5;
 const corners=[...rect(0,0,d.plotW,d.plotD),...rect(d.left,d.front,d.W,d.D,height)].map(raw);
 const xs=corners.map(p=>p[0]),ys=corners.map(p=>p[1]),loX=Math.min(...xs),hiX=Math.max(...xs),loY=Math.min(...ys),hiY=Math.max(...ys);
 const k=Math.min(580/Math.max(1,hiX-loX),360/Math.max(1,hiY-loY)),offsetX=340-(loX+hiX)*k/2,offsetY=225-(loY+hiY)*k/2;
 return {p:xyz=>{let q=raw(xyz);return [offsetX+q[0]*k,offsetY+q[1]*k]},cs,sn,k};
}
function drawPlan(){
 const k=Math.min(500/d.plotW,365/d.plotD),ox=340-d.plotW*k/2,oy=225-d.plotD*k/2,p=(x,y)=>[ox+x*k,oy+y*k];
 polygon([[ox,oy],[ox+d.plotW*k,oy],[ox+d.plotW*k,oy+d.plotD*k],[ox,oy+d.plotD*k]],'#d6edcf','#82a77f',1.5);
 const baseX=d.left,baseY=d.front;
 for(const r of d.rooms){
  const q=p(baseX+r.x,baseY+r.y);shape('rect',{x:q[0],y:q[1],width:r.w*k,height:r.d*k,rx:1,fill:colors[r.kind],stroke:'#486757','stroke-width':1.5});
  const center=p(baseX+r.x+r.w/2,baseY+r.y+r.d/2);
  const fs=Math.max(7,Math.min(13,r.w*k/9,r.d*k/3));label([center[0],center[1]-fs*.6],r.name,fs);label([center[0],center[1]+fs*.7],nfmt(r.w)+' × '+nfmt(r.d)+' ft',Math.max(7,fs*.86),'#3a5c4d',500);
 }
 line(p(0,-1.8),p(d.plotW,-1.8));line(p(0,-2.5),p(0,-1));line(p(d.plotW,-2.5),p(d.plotW,-1));label(p(d.plotW/2,-3),nfmt(d.plotW)+' ft',13);
 line(p(-1.8,0),p(-1.8,d.plotD));line(p(-2.5,0),p(-1,0));line(p(-2.5,d.plotD),p(-1,d.plotD));const l=label(p(-3,d.plotD/2),nfmt(d.plotD)+' ft',13);const pos=p(-3,d.plotD/2);l.setAttribute('transform','rotate(-90 '+pos.join(' ')+')');
 label(p(d.plotW/2,d.plotD+2.7),'REAR / OPEN SPACE',10,'#607b6c');label(p(d.plotW/2,Math.max(0,d.front/2)),'FRONT',9,'#607b6c');
}
function draw3D(){
 const {p,cs,sn,k}=projection(),poly=(pts,fill,stroke,width)=>polygon(pts.map(p),fill,stroke,width);
 const X=d.left,Y=d.front,W=d.W,D=d.D,H=d.height*d.floors;
 poly(rect(0,0,d.plotW,d.plotD),'#c9e3ba','#89aa80',2);
 // Site frontage and plot boundary are purely illustrative.
 poly(rect(d.plotW*.43,0,d.plotW*.14,d.front),'#d4d7cf','#a4b1a7',1);
 for(let x=0;x<=d.plotW;x+=Math.max(5,d.plotW/8))line(p([x,0,0]),p([x,d.plotD,0]),'#a8c6a6',.6);
 for(let y=0;y<=d.plotD;y+=Math.max(5,d.plotD/8))line(p([0,y,0]),p([d.plotW,y,0]),'#a8c6a6',.6);
 if(view==='inside'){
  for(const r of d.rooms)poly(rect(X+r.x,Y+r.y,r.w,r.d,0.1),colors[r.kind],'#617e70',1.5);
  // Low symbolic partitions to keep all room modules visible.
  for(const r of d.rooms){
   const a=[[X+r.x,Y+r.y,.1],[X+r.x+r.w,Y+r.y,.1],[X+r.x+r.w,Y+r.y,1.2],[X+r.x,Y+r.y,1.2]];
   const b=[[X+r.x,Y+r.y,.1],[X+r.x,Y+r.y+r.d,.1],[X+r.x,Y+r.y+r.d,1.2],[X+r.x,Y+r.y,1.2]];
   poly(a,'#fffef1','#8da497',.7);poly(b,'#f4f1de','#8da497',.7);
  }
  for(const r of d.rooms){const center=p([X+r.x+r.w/2,Y+r.y+r.d/2,.3]);label(center,r.name,Math.max(9,Math.min(14,k*r.w/6)));label([center[0],center[1]+13],nfmt(r.w)+' × '+nfmt(r.d)+' ft',10,'#406b56',500)}
 }else{
  const theme={sand:['#f7e9cf','#d8c4a5','#fff6e5','#a7784e'],cool:['#e4e9ed','#aabac2','#f5f8f9','#415c6b'],green:['#e1edd9','#a9c1ac','#f8fbef','#3c6b50']}[$('finish').value];
  // Floor slab, two camera-facing elevation planes, floor lines, symbolic windows and roof.
  const faces=[];
  const frontY=cs>=0?Y+D:Y,sideX=sn>=0?X+W:X;
  const faceY=(u,z)=>[X+u,frontY,z],faceX=(u,z)=>[sideX,Y+u,z];
  faces.push({fn:faceY,len:W,col:theme[0],depth:Math.abs(cs)*D,front:frontY===Y},{fn:faceX,len:D,col:theme[1],depth:Math.abs(sn)*W,front:false});
  faces.sort((a,b)=>a.depth-b.depth);
  for(const f of faces){
   poly([f.fn(0,0),f.fn(f.len,0),f.fn(f.len,H),f.fn(0,H)],f.col,'#526e64',1.2);
   const quad=(u,z,w,h)=>[f.fn(u,z),f.fn(u+w,z),f.fn(u+w,z+h),f.fn(u,z+h)];
   const count=Math.max(1,Math.min(5,Math.floor(f.len/8)));
   for(let floor=0;floor<d.floors;floor++){
    const z=floor*d.height;
    line(p(f.fn(0,z)),p(f.fn(f.len,z)),'#a9ab9c',2);
    for(let j=0;j<count;j++){
     const span=f.len/count,ww=Math.min(span*.54,5),u=span*(j+.5)-ww/2;
     const door=f.front&&floor===0&&j===0,base=z+(door?0:d.height*.32),hh=door?d.height*.72:d.height*.42;
     poly(quad(u,base,ww,hh),door?theme[3]:'#375b67','#fffbef',2);
     if(!door){line(p(f.fn(u+ww/2,base)),p(f.fn(u+ww/2,base+hh)),'#b9e2e5',1);line(p(f.fn(u,base+hh/2)),p(f.fn(u+ww,base+hh/2)),'#b9e2e5',1)}
    }
   }
  }
  poly(rect(X,Y,W,D,H),theme[2],'#506d62',1.5);
  const inset=Math.min(.8,W/8,D/8);poly(rect(X+inset,Y+inset,W-inset*2,D-inset*2,H+.12),theme[1],'#879a89',1);
  label(p([X+W/2,Y+D/2,H+.4]),d.beds+' BHK · '+d.floors+' floor'+(d.floors>1?'s':''),Math.max(10,Math.min(15,k*2.5)),'#23483d');
 }
 const pl=p([0,0,0]);label([pl[0],pl[1]+14],'FRONT',10,'#38624d');
}
function renderScene(){
 if(!d)return;svg.replaceChildren();shape('rect',{x:0,y:0,width:680,height:470,fill:'#e6f0e7'});
 if(view==='plan')drawPlan();else draw3D();
 $('scene-caption').textContent=view==='plan'?'Floor '+(Number($('floor-view').value)+1)+' · gross concept grid (ft)':view==='inside'?'Floor '+(Number($('floor-view').value)+1)+' · illustrative open-roof view':'3D massing · illustrative windows and finish, not construction drawing';
 $('house-scene').setAttribute('aria-label',view==='plan'?'Dimensioned gross concept floor grid':view==='inside'?'Interactive three dimensional room layout':'Interactive three dimensional concept house');
}
function stopOrbit(){if(orbitTimer){clearInterval(orbitTimer);orbitTimer=null}$('orbit').textContent='▶ Rotate';$('orbit').setAttribute('aria-pressed','false')}
document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>{view=b.dataset.view;document.querySelectorAll('[data-view]').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));if(view==='plan')stopOrbit();renderScene()});
$('rotate-left').onclick=()=>{angle=(angle+315)%360;if(view==='plan')document.querySelector('[data-view=inside]').click();else renderScene()};
$('rotate-right').onclick=()=>{angle=(angle+45)%360;if(view==='plan')document.querySelector('[data-view=inside]').click();else renderScene()};
$('orbit').onclick=()=>{if(orbitTimer){stopOrbit();return}if(view==='plan')document.querySelector('[data-view=inside]').click();$('orbit').textContent='Ⅱ Stop';$('orbit').setAttribute('aria-pressed','true');orbitTimer=setInterval(()=>{angle=(angle+15)%360;renderScene()},800)};
$('floor-view').onchange=renderScene;$('finish').onchange=renderScene;
function quantityCard(name,value,unit,note){const e=html('div');e.className='quantity-box';e.append(html('b',name),html('strong',nfmt(value)+' '+unit),html('small',note));return e}
function render(){
 $('design-type').textContent=sample?'EXAMPLE CONCEPT':'YOUR CONCEPT';
 $('plot-badge').textContent=nfmt(d.plotW)+' × '+nfmt(d.plotD)+' ft';
 $('plot-area').textContent=nfmt(d.plot)+' sq ft';$('footprint').textContent=nfmt(d.area)+' sq ft';$('total-area').textContent=nfmt(d.total)+' sq ft';$('open-area').textContent=nfmt(d.open)+' sq ft';
 $('layout-note').textContent='Footprint '+nfmt(d.W)+' × '+nfmt(d.D)+' ft · '+d.floors+' repeated concept floor'+(d.floors>1?'s; stairs reserved, not designed.':'.')+' · gross grid, not clear internal measurements.';
 const floor=$('floor-view'),old=Number(floor.value)||0;floor.replaceChildren();for(let f=0;f<d.floors;f++)floor.append(new Option('Floor '+(f+1),String(f)));floor.value=String(Math.min(old,d.floors-1));
 const rooms=$('rooms-grid');rooms.replaceChildren();for(const r of d.rooms){const e=html('div');e.className='room-box';e.style.setProperty('--room-color',colors[r.kind]);e.append(html('b',r.name),html('strong',nfmt(r.w)+' × '+nfmt(r.d)+' ft'),html('small',nfmt(r.area)+' sq ft / floor'));rooms.append(e)}
 $('build-cost').textContent=inr(d.cost);$('cost-rule').textContent=nfmt(d.total)+' sq ft × '+inr(d.rate)+' / sq ft · user-assumption scenario, not a quote';
 const q=d.quantities,grid=$('quantity-grid');grid.replaceChildren(quantityCard('Floor finish allowance',q.floorFinish,'sq ft','Gross area + waste'),quantityCard('Net wall face allowance',q.wallFace,'sq ft','Exterior + partitions minus assumed openings'),quantityCard('AAC blocks allowance',q.blocks,'blocks','Assumed block face dimensions + waste'),quantityCard('Paint face allowance',q.paintFace,'sq ft','External single face + partition double face'),quantityCard('Cement budget allowance',q.cementBags,'bags','Area × editable bag allowance'),quantityCard('Steel budget allowance',q.steelKg,'kg','Area × editable kg allowance'));
 renderScene();renderPrices();
}
function generate(example=false){
 try{const next=House.design(Object.fromEntries(new FormData(form)));if(d&&(next.blockW!==d.blockW||next.blockH!==d.blockH))$('block-confirm').checked=false;d=next;sample=example;$('design-error').textContent='';render();rendered=Object.fromEntries(new FormData(form));$('report').disabled=false;return true}
 catch(e){$('design-error').textContent=e.message+' Previous concept retained.';$('report').disabled=!d;return false}
}
form.onsubmit=e=>{e.preventDefault();stopOrbit();generate(false)};
form.addEventListener('input',()=>{$('design-error').textContent='Inputs changed. Generate / update house to apply.'});
$('sample').onclick=()=>{form.reset();$('block-confirm').checked=false;stopOrbit();generate(true)};
$('apply-brief').onclick=()=>{const found=House.parseBrief($('brief').value);if(!Object.keys(found).length){$('brief-msg').textContent='Enter dimensions like 30 x 40 ft, 2 floors, 2 BHK. Other text is not automatically designed.';return}for(const [k,v] of Object.entries(found))form.elements[k].value=String(v);$('brief-msg').textContent='Detected '+Object.entries(found).map(([k,v])=>k+': '+v).join(', ')+'. Review site inputs above, then Generate / update house. Other requirements are not interpreted.';};
$('reference').onchange=()=>{
 const f=$('reference').files[0];if(!f)return;
 if(!['image/png','image/jpeg','image/webp'].includes(f.type)||f.size>5_000_000){$('reference-text').textContent='Choose a PNG, JPG or WebP under 5 MB.';$('reference').value='';return}
 if(refUrl)URL.revokeObjectURL(refUrl);refUrl=URL.createObjectURL(f);$('reference-preview').src=refUrl;$('reference-preview').hidden=false;$('remove-reference').hidden=false;$('reference-text').textContent='Reference image stays on your device. Enter known plot measurements; the image does not establish scale or generate an exact plan.';
};
$('reference-preview').onerror=()=>{$('reference-preview').hidden=true;$('reference-text').textContent='Image could not be decoded. Choose a valid image.'};
$('remove-reference').onclick=()=>{if(refUrl)URL.revokeObjectURL(refUrl);refUrl=null;$('reference-preview').removeAttribute('src');$('reference-preview').hidden=true;$('remove-reference').hidden=true;$('reference').value='';$('reference-text').textContent=''};
async function reportAt(url){let res=await fetch(url,{cache:'no-store',signal:AbortSignal.timeout(9000)});if(!res.ok)throw Error('Catalogue unavailable');let s=await res.json();if(s.schema!==1||s.city!=='Hyderabad'||!Array.isArray(s.items)||s.items.length!==s.count||!s.items.length||!/^\d{4}-\d{2}-\d{2}$/.test(s.source_date)||s.items.some(x=>typeof x.product!=='string'||typeof x.variant!=='string'||!Number.isFinite(x.price)||x.price<=0))throw Error('Invalid catalogue');return s}
function options(){
 const cats=[['cement','Cement','bag'],['steel','Steel','kg'],['blocks','AAC Blocks','block']];
 for(const [id,cat,unit] of cats){let s=$(id+'-sku'),prior=s.selectedOptions[0]?.textContent;s.replaceChildren(new Option('Choose a variant',''));source.items.forEach((x,i)=>{if(x.category===cat&&x.unit===unit)s.append(new Option(x.product+' · '+x.variant+' — '+inr(x.price)+'/'+x.unit,String(i)))});if(prior){const opt=Array.from(s.options).find(o=>o.textContent===prior);if(opt)s.value=opt.value}}
}
function selected(){
 const get=id=>{let v=$(id+'-sku').value;return source&&v!==''?source.items[Number(v)]:null};
 return {cement:get('cement'),steel:get('steel'),blocks:$('block-confirm').checked?get('blocks'):null};
}
function renderPrices(){
 if(!d)return;let result=House.priced(d,selected()),grid=$('price-grid');grid.replaceChildren();
 for(const r of result.rows){const card=html('div');card.className='quantity-box';card.append(html('b',r.name),html('strong',r.amount===null?'Unpriced':inr(r.amount)),html('small',r.rate===null?'Select exact catalogue variant'+(r.name==='AAC blocks'?' and confirm block face.':'.'):nfmt(r.qty)+' '+r.unit+' × '+inr(r.rate)));grid.append(card)}
 $('material-total').textContent=result.matched?inr(result.total)+' ('+result.matched+'/3 selected)':'Not priced';
}
for(const id of ['cement','steel','blocks'])$(id+'-sku').onchange=()=>{if(id==='blocks')$('block-confirm').checked=false;renderPrices()};$('block-confirm').onchange=renderPrices;
async function initMarket(){
 try{source=await reportAt('/static/market-seed.json');options();renderPrices();dateLabel();
  try{const fresh=await reportAt('https://raw.githubusercontent.com/iamsaiteja/buildmind-ai/market-data/market-latest.json?t='+Date.now());if(fresh.source_date>source.source_date){source=fresh;$('block-confirm').checked=false;options();renderPrices();dateLabel()}}catch{}
 }catch{$('market-date').textContent='Catalogue unavailable — no rates guessed'}
}
function dateLabel(){const today=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Kolkata',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());$('market-date').textContent=(today===source.source_date?'Market ':'Last verified ')+source.source_date}
const csvCell=x=>'"'+String(x??'').replace(/^[\s]*[=+\-@]/,"'$&").replace(/"/g,'""')+'"';
$('report').onclick=()=>{
 if(!d)return;const p=House.priced(d,selected()),q=d.quantities;
 let rows=[['BuildMind concept planner','Not an engineering drawing or supplier quote'],['Catalogue date',source?.source_date??'Unpriced'],['Catalogue source','https://clyfthome.com/prices/hyderabad-construction-material-price-index'],['Input','Value'],...Object.entries(rendered),['Plot area sq ft',d.plot],['Footprint sq ft',d.area],['Gross built up sq ft',d.total],['Scenario cost INR',d.cost],['Room','Gross width ft','Gross depth ft','Area sq ft per floor'],...d.rooms.map(r=>[r.name,House.ft(r.w),House.ft(r.d),House.ft(r.area)]),['Quantity allowance','Value'],...Object.entries(q).map(([k,v])=>[k,House.ft(v)]),['Material','Qty','Unit','Catalogue variant','Rate INR','Amount INR'],...p.rows.map(r=>[r.name,r.qty,r.unit,r.item?r.item.product+' '+r.item.variant:'Unpriced',r.rate,r.amount]),['Selected material subtotal INR',p.matched?p.total:'Unpriced'],['Warning','Scenario only; quantities include explicit planning allowances, not structural takeoff. Subtotal is not additional to overall scenario.']];
 const a=html('a');a.download='BuildMind-house-concept.csv';a.href=URL.createObjectURL(new Blob([rows.map(r=>r.map(csvCell).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000);
};
generate(true);initMarket();
