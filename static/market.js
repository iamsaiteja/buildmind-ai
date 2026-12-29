'use strict';
const $=id=>document.getElementById(id), money=n=>'₹'+Number(n).toLocaleString('en-IN',{maximumFractionDigits:2});
const SOURCE='https://raw.githubusercontent.com/iamsaiteja/buildmind-ai/market-data/market-latest.json';
let report,basket=new Map(),limit=35,stale=false;
const sku=x=>[x.category,x.product,x.variant].join('|');
const make=(tag,text,cls)=>{let el=document.createElement(tag);if(text!==undefined)el.textContent=text;if(cls)el.className=cls;return el};
async function get(url){let r=await fetch(url,{signal:AbortSignal.timeout(9000),cache:'no-store'});if(!r.ok)throw Error('Feed unavailable');return r.json()}
function verify(d){if(d.schema!==1||d.city!=='Hyderabad'||!Array.isArray(d.items)||d.items.length!==d.count||d.items.some(x=>!Number.isFinite(x.price)||x.price<=0))throw Error('Invalid market report');return d}
async function start(){
 const seed=verify(await get('/static/market-seed.json'));
 try {const d=verify(await get(SOURCE+'?t='+Date.now()));report=d.source_date>=seed.source_date?d:seed}catch(e){report=seed}
 const now=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Kolkata',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
 stale=now!==report.source_date;
 $('fresh').textContent=(stale?'NOT TODAY — last verified source date: ':'TODAY — verified source date: ')+report.source_date+' · '+report.count+' variants · '+report.city+' · catalogue rates, before GST.';
 $('fresh').classList.toggle('market-stale',stale);
 const all=report.items, matched=all.filter(x=>x.change!==null),down=matched.filter(x=>x.change<0),up=matched.filter(x=>x.change>0);
 $('changes').textContent=(stale?'Last recorded snapshot: ':'Today vs previous calendar day: ')+down.length+' lower · '+up.length+' higher · '+(matched.length-down.length-up.length)+' unchanged · '+(all.length-matched.length)+' without comparable previous-day data.';
 $('why').textContent=report.reason;
 $('history').textContent='Earlier published index (28 Dec 2026): cement mean fell ₹1.08/bag over 7 days and ₹2.26/bag over 30 days. These are not changes today.';
 $('maptext').textContent=report.city+' · '+down.length+' observed lower-price variants at city level; no area-specific rates.';
 $('missing').textContent='Not available from this daily feed: '+report.unavailable.join(', ')+'. No substitute numbers are fabricated.';
 $('trainnote').textContent=report.history_days+' recorded dates. '+report.forecast_note;
 $('cat').append(new Option('All categories',''));
 report.summaries.forEach(x=>{ $('cat').append(new Option(x.category,x.category));const c=make('div',undefined,'card');c.append(make('h3',x.category),make('div',money(x.low)+' – '+money(x.high),'market-big'),make('small','per '+x.unit+' · '+x.count+' variants'),make('p',x.matched?x.down+' lower · '+x.up+' higher · '+x.unchanged+' same':'No comparable previous-day source'));$('cards').append(c)});
 render();renderBasket();
}
function filter(){
 const c=$('cat').value, words=$('query').value.toLowerCase().trim().split(/\s+/).filter(Boolean),m=$('movement').value;
 return report.items.filter(x=>(!c||x.category===c)&&words.every(w=>(x.category+' '+x.product+' '+x.variant+' '+x.unit).toLowerCase().includes(w))&&(m==='all'||(m==='down'&&x.change!==null&&x.change<0)||(m==='up'&&x.change!==null&&x.change>0)||(m==='unknown'&&x.change===null)))
}
function render(){
 if(!report)return;const rs=filter();$('rows').replaceChildren();$('selection').textContent=rs.length+' exact variants match; showing '+Math.min(limit,rs.length);
 for(const x of rs.slice(0,limit)){const tr=make('tr'), title=make('td'), price=make('td'), diff=make('td'), action=make('td');
 title.append(make('strong',x.product),make('br'),make('small',x.variant+' · '+x.category));
 price.append(make('strong',money(x.price)),make('br'),make('small','/'+x.unit));
 if(x.change===null) diff.textContent='Unknown';
 else if(x.change===0)diff.textContent='Same';
 else {diff.textContent=(x.change<0?'▼ ':'▲ ')+money(Math.abs(x.change));diff.className=x.change<0?'market-down':'market-up'}
 if(x.forecast?.status==='research_forecast'){diff.append(make('br'),make('small','Research next-day: '+money(x.forecast.forecast)))}
 const b=make('button','Add');b.type='button';b.onclick=()=>{let v=basket.get(sku(x));basket.set(sku(x),{item:x,qty:v?v.qty+1:1});renderBasket()};action.append(b);
 tr.append(title,price,diff,action);$('rows').append(tr)
 }
 $('more').hidden=rs.length<=limit;
}
const subtotal=()=>[...basket.values()].reduce((n,v)=>n+Math.round(v.item.price*100)*v.qty,0)/100;
function renderBasket(){
 $('basket').replaceChildren();
 for(const [id,v] of basket){const row=make('div',undefined,'basket-row'),desc=make('div'),q=document.createElement('input');desc.append(make('strong',v.item.product),make('small',v.item.variant+' · '+money(v.item.price)+'/'+v.item.unit));q.type='number';q.min='1';q.max='100000';q.step='1';q.value=v.qty;q.setAttribute('aria-label','Quantity for '+v.item.product+' '+v.item.variant);q.onchange=()=>{if(!q.checkValidity()){q.value=v.qty;return}v.qty=Number(q.value);$('total').textContent=money(subtotal())};const b=make('button','Remove');b.onclick=()=>{basket.delete(id);renderBasket()};row.append(desc,q,b);$('basket').append(row)}
 $('total').textContent=money(subtotal());$('export').disabled=!basket.size;
}
$('cat').onchange=$('movement').onchange=$('query').oninput=()=>{limit=35;render()};
$('more').onclick=()=>{limit+=35;render()};
const csvCell=x=>'"'+String(x).replace(/^[=+@-]/,"'$&").replace(/"/g,'""')+'"';
$('export').onclick=()=>{const rows=[['Source date',report.source_date],['Source',report.source_link],['Product','Variant','Unit','Quantity','Catalogue rate INR','Subtotal INR'],...[...basket.values()].map(({item,qty})=>[item.product,item.variant,item.unit,qty,item.price,Math.round(item.price*100)*qty/100]),['Total before GST',subtotal()]];const a=document.createElement('a');a.download='BuildMind-material-budget.csv';a.href=URL.createObjectURL(new Blob([rows.map(r=>r.map(csvCell).join(',')).join('\n')],{type:'text/csv'}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)};
start().catch(e=>{$('fresh').textContent='No verified source available. Rates are withheld; check the linked source.'});
