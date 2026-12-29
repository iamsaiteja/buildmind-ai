'use strict';
const $=id=>document.getElementById(id);
const source='https://raw.githubusercontent.com/iamsaiteja/buildmind-ai/market-data/market-latest.json';
const money=n=>n===null?'—':'₹'+(n/100).toLocaleString('en-IN',{minimumFractionDigits:2,maximumFractionDigits:2});
const el=(tag,txt)=>{let n=document.createElement(tag);n.textContent=txt;return n};
let report=null, rows=[], comparison=null, generation=0, mode='ready', quickCategory='';
const sample=[['product','variant','unit','quantity','quoted_rate'],['Bangur PPC Cement','50 KG','bag','100','260'],['Dhanlaxmi TMT Steel','10 mm','kg','500','65'],['Sand','River sand','tonne','10','1500']];
function save(name, data){const a=document.createElement('a');a.download=name;a.href=URL.createObjectURL(new Blob([data],{type:'text/csv;charset=utf-8'}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)}
async function snapshot(url){const r=await fetch(url,{signal:AbortSignal.timeout(9000),cache:'no-store'});if(!r.ok)throw Error('No source');const d=await r.json();if(d.schema!==1||d.city!=='Hyderabad'||!Array.isArray(d.items)||d.items.length!==d.count||!d.items.length||!/^\d{4}-\d{2}-\d{2}$/.test(d.source_date)||d.items.some(x=>!Number.isFinite(x.price)||x.price<=0||typeof x.product!=='string'||typeof x.variant!=='string'||typeof x.unit!=='string'))throw Error('Invalid source');return d}
async function init(){
 const seed=await snapshot('/static/market-seed.json');report=seed;
 try{const next=await snapshot(source+'?t='+Date.now());if(next.source_date>=seed.source_date)report=next}catch{}
 const today=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Kolkata',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
 $('fresh').textContent=(today===report.source_date?'Today: ':'NOT TODAY — last verified rate date: ')+report.source_date+' · '+report.count+' catalogue variants · Hyderabad · before GST';
 $('fresh').classList.toggle('market-stale',today!==report.source_date);
 $('file').disabled=$('example').disabled=$('upload').disabled=$('quick').disabled=false;
 renderMaterials();quickOptions();draw();
}
function draw(){
 const b=$('basis').checked;comparison=BOQ.compare(rows,report.items,b);
 $('rows').replaceChildren();
 for(const r of comparison.results){
   const tr=document.createElement('tr');
   const p=el('td',r.product);p.append(el('small',r.variant+' · '+r.unit));tr.append(p);
   for(const val of [r.quantity,money(Math.round(r.quoted_rate*100)),r.market_rate===null?'No exact match':money(Math.round(r.market_rate*100)),money(r.quoted),money(r.market),money(r.difference)])tr.append(el('td',val));
   if(r.market_rate===null)tr.children[3].className='boq-unmatched';
   tr.children[6].className=r.difference>0?'market-down':r.difference<0?'market-up':'';
   $('rows').append(tr);
 }
 const s=comparison;
 renderVisual(s);
 $('summary').textContent=rows.length?s.matched+' matched / '+s.unmatched+' unpriced · Full quoted BOQ '+money(s.quoted)+' · Matched quoted '+money(s.matchedQuoted)+' · Matched catalogue '+money(s.market)+' · '+(s.difference===null?'Difference withheld until basis is confirmed and a match exists.':'Quoted minus catalogue: '+money(s.difference)):'Load a BOQ to begin.';
 $('download').disabled=!rows.length;$('clear').disabled=!rows.length;
}
function load(data,kind='file'){rows=BOQ.parse(data);mode=kind;$('basis').checked=false;draw();$('msg').textContent=rows.length+' rows loaded. Check the price basis below.'}
function reset(){rows=[];comparison=null;mode='ready';$('basis').checked=false;$('file').value='';$('msg').textContent='';if(report)draw()}
$('template').onclick=()=>save('BuildMind-BOQ-template.csv',BOQ.toCsv(sample));
$('example').onclick=()=>{generation++;reset();closeQuick();load(sample,'demo');$('result-panel').scrollIntoView({block:'nearest',behavior:'auto'})};
$('upload').onclick=()=>{$('file').click()};
$('basis').onchange=()=>{if(report)draw()};
$('clear').onclick=()=>{generation++;reset();closeQuick()};
$('download').onclick=()=>{
 if(!comparison)return;
 const c=comparison;save('BuildMind-BOQ-comparison.csv',BOQ.toCsv([
 ['Catalogue date',report.source_date],['Source','https://clyfthome.com/prices/hyderabad-construction-material-price-index'],['Basis confirmed',$('basis').checked?'Yes':'No'],['Product','Variant','Unit','Quantity','Quoted rate INR','Catalogue rate INR','Quoted amount INR','Catalogue amount INR','Quoted minus catalogue INR','Status'],
 ...c.results.map(r=>[r.product,r.variant,r.unit,r.quantity,r.quoted_rate,r.market_rate,r.quoted/100,r.market===null?'':r.market/100,r.difference===null?'':r.difference/100,r.market===null?'Unpriced: no exact match':'Exact variant']),
 ['Full BOQ quoted amount INR',c.quoted/100],['Matched quoted INR',c.matchedQuoted/100],['Matched catalogue INR',c.market/100],['Difference INR',c.difference===null?'':c.difference/100],['Warning','Catalogue comparison only; not a supplier quote. Unmatched rows excluded.']]));
};
// XLSX is a ZIP of XML. Only standard first-sheet literal values; no macros, formulas, remote references or network requests.
async function xlsx(buf){
 const v=new DataView(buf),bytes=new Uint8Array(buf),dec=new TextDecoder();
 let e=-1;for(let i=bytes.length-22;i>=Math.max(0,bytes.length-65557);i--){if(v.getUint32(i,true)===0x06054b50&&i+22+v.getUint16(i+20,true)===bytes.length){e=i;break}}
 if(e<0||v.getUint16(e+4,true)||v.getUint16(e+6,true))throw Error('Invalid or unsupported Excel archive');
 const n=v.getUint16(e+10,true),size=v.getUint32(e+12,true),offset=v.getUint32(e+16,true);
 if(n>500||offset+size>e)throw Error('Unsupported Excel archive');
 let entries=new Map(),p=offset;
 for(let i=0;i<n;i++){
   if(p+46>offset+size||v.getUint32(p,true)!==0x02014b50)throw Error('Invalid Excel ZIP directory');
   const flags=v.getUint16(p+8,true),method=v.getUint16(p+10,true),packed=v.getUint32(p+20,true),unpacked=v.getUint32(p+24,true),nameLen=v.getUint16(p+28,true),extra=v.getUint16(p+30,true),comment=v.getUint16(p+32,true),local=v.getUint32(p+42,true);
   if(p+46+nameLen+extra+comment>offset+size)throw Error('Invalid archive entry');
   const name=dec.decode(bytes.subarray(p+46,p+46+nameLen));p+=46+nameLen+extra+comment;
   if(entries.has(name)||flags&1)throw Error('Encrypted or duplicate Excel entry');
   entries.set(name,{method,packed,unpacked,local});
 }
 async function read(name){
   const f=entries.get(name);if(!f)throw Error('Missing Excel worksheet or workbook');
   if(f.unpacked>8_000_000||f.local+30>offset||v.getUint32(f.local,true)!==0x04034b50)throw Error('Excel entry too large or invalid');
   const at=f.local+30+v.getUint16(f.local+26,true)+v.getUint16(f.local+28,true);
   if(at+f.packed>offset)throw Error('Invalid Excel entry data');
   let data=bytes.subarray(at,at+f.packed);
   if(f.method===8){
     if(typeof DecompressionStream==='undefined')throw Error('Browser cannot open Excel; save as CSV instead');
     const reader=new Blob([data]).stream().pipeThrough(new DecompressionStream('deflate-raw')).getReader();
     let chunks=[],total=0;
     try{while(true){const r=await reader.read();if(r.done)break;total+=r.value.length;if(total>f.unpacked||total>8_000_000)throw Error('Excel decompression limit exceeded');chunks.push(r.value)}}catch(err){await reader.cancel();throw err}
     data=new Uint8Array(total);let i=0;for(const c of chunks){data.set(c,i);i+=c.length}
   }else if(f.method!==0)throw Error('Unsupported Excel compression');
   if(data.length!==f.unpacked)throw Error('Invalid Excel entry length');
   const raw=dec.decode(data);if(/<!DOCTYPE|<!ENTITY/i.test(raw))throw Error('Unsupported XML declarations');
   const doc=new DOMParser().parseFromString(raw,'application/xml');if(doc.getElementsByTagName('parsererror').length)throw Error('Invalid workbook XML');return doc;
 }
 const all=(root,name)=>Array.from(root.getElementsByTagNameNS('*',name));
 const workbook=await read('xl/workbook.xml'),first=all(workbook,'sheet')[0];
 if(!first)throw Error('Workbook contains no worksheets');
 const id=first.getAttributeNS('http://schemas.openxmlformats.org/officeDocument/2006/relationships','id')||first.getAttribute('r:id');
 const rels=await read('xl/_rels/workbook.xml.rels'),rel=all(rels,'Relationship').find(x=>x.getAttribute('Id')===id);
 const target=rel?.getAttribute('Target')||'';
 if(!rel||rel.getAttribute('TargetMode')==='External'||!rel.getAttribute('Type')?.endsWith('/worksheet'))throw Error('Unsupported first worksheet');
 const path=target.startsWith('/')?target.slice(1):'xl/'+target;
 if(!/^xl\/worksheets\/[A-Za-z0-9_.-]+\.xml$/.test(path))throw Error('Invalid worksheet path');
 const sheet=await read(path);if(all(sheet,'mergeCell').length)throw Error('Merged cells not supported: use the template');
 const shared=entries.has('xl/sharedStrings.xml')?all(await read('xl/sharedStrings.xml'),'si').map(x=>all(x,'t').map(t=>t.textContent).join('')):[];
 const rr=all(sheet,'row');if(rr.length>1001)throw Error('Worksheet exceeds 1,000 material rows');
 return rr.map(row=>{
   const out=[];
   for(const c of all(row,'c')){
     let ref=c.getAttribute('r')||'',m=/^([A-Z]{1,3})[1-9]\d*$/.exec(ref);
     if(!m)throw Error('Invalid cell reference');let col=0;for(const l of m[1])col=col*26+l.charCodeAt(0)-64;if(col>100)throw Error('Worksheet too wide');
     let type=c.getAttribute('t'),value=all(c,'v')[0]?.textContent??'';
     if(all(c,'f').length)throw Error('Formula cells are not supported; paste values only');
     if(type==='s'){if(!/^\d+$/.test(value)||shared[Number(value)]===undefined)throw Error('Invalid shared cell');value=shared[Number(value)]}
     else if(type==='inlineStr')value=all(c,'t').map(t=>t.textContent).join('');
     else if(type==='b'||type==='e'||type==='d')throw Error('Unsupported cell value; use plain numbers and text');
     out[col-1]=value;
   }return Array.from(out,v=>v??'');
 });
}
$('file').onchange=async()=>{
 const f=$('file').files[0],token=++generation;rows=[];mode='ready';closeQuick();$('basis').checked=false;draw();$('msg').textContent='';
 if(!f)return;
 try{
   if(f.size>5_000_000||!f.size)throw Error('Choose a nonempty file under 5 MB');
   let data;if(/\.csv$/i.test(f.name))data=BOQ.csv(await f.text());else if(/\.xlsx$/i.test(f.name))data=await xlsx(await f.arrayBuffer());else throw Error('Use .csv or .xlsx (not .xls)');
   if(token===generation)load(data);
 }catch(e){if(token===generation){$('msg').textContent='Could not read file: '+e.message;rows=[];draw()}}
};
function renderMaterials(){
 const icons={'Cement':'▥','Steel':'╫','AAC Blocks':'▦','Red Bricks':'▤','Plywood':'▱','Wires & Cables':'∿'};
 const wrap=$('material-cards');wrap.replaceChildren();
 for(const c of report.summaries||[]){
  const tile=el('button','');tile.type='button';tile.className='material-tile';
  const symbol=el('span',icons[c.category]||'◈');symbol.className='material-symbol';symbol.setAttribute('aria-hidden','true');
  const body=el('span',''),name=el('b',c.category),price=el('span',money(Math.round(c.low*100)).replace(/\.00$/,'')+'–'+money(Math.round(c.high*100)).replace(/\.00$/,''));price.className='material-price';
  body.append(name,price,el('small','/'+c.unit+' · '+c.count+' variants'));tile.append(symbol,body);
  tile.onclick=()=>openQuick(c.category);wrap.append(tile);
 }
}
function renderVisual(s){
 const has=!!rows.length,match=s.matched>0;
 $('mode').textContent=mode==='demo'?'SAMPLE DEMO':mode==='file'?'YOUR UPLOADED BOQ':mode==='quick'?'YOUR MATERIAL LIST':'READY';
 $('mode').classList.toggle('demo',mode==='demo');
 const quote=match?money(s.matchedQuoted):'—',market=match?money(s.market):'—';
 $('v-quote').textContent=$('bar-quote-label').textContent=quote;
 $('v-market').textContent=$('bar-market-label').textContent=market;
 $('v-diff').textContent=money(s.difference);
 $('v-diff-note').textContent=s.difference===null?'Confirm rate basis below':s.difference>0?'Catalogue is lower':s.difference<0?'Catalogue is higher':'Same price';
 $('v-diff').parentElement.classList.toggle('negative',s.difference<0);
 const max=Math.max(s.matchedQuoted,s.market,1);
 $('bar-quote').style.width=match?(100*s.matchedQuoted/max)+'%':'0%';
 $('bar-market').style.width=match?(100*s.market/max)+'%':'0%';
 $('v-matched').textContent=s.matched+' matched';$('v-unpriced').textContent=s.unmatched+' unpriced';$('v-full').textContent='Full quotation '+(has?money(s.quoted):'—');
 const list=$('line-cards');list.replaceChildren();
 if(!has){list.append(el('p','Upload a bill, enter a material, or try the demo.'));return}
 for(const r of s.results){
  const item=el('div','');item.className='line-card'+(r.market===null?' unmatched':'');
  const head=el('div','');head.className='line-head';const desc=el('div','');desc.append(el('b',r.product),el('small',r.variant+' · '+r.quantity+' '+r.unit));
  const status=el('span',r.market===null?'No exact match':'Matched');status.className='status';head.append(desc,status);
  const values=el('div','');values.className='line-values';
  for(const [label,value] of [['Supplier / '+r.unit,money(Math.round(r.quoted_rate*100))],['Market / '+r.unit,r.market_rate===null?'—':money(Math.round(r.market_rate*100))]]){
    const box=el('div','');box.append(el('small',label),el('strong',value));values.append(box);
  }
  item.append(head,values);
  if(r.difference!==null){const diff=el('div','Line difference: '+money(r.difference));diff.className='line-diff'+(r.difference<0?' negative':'');item.append(diff)}
  list.append(item);
 }
}
function quickOptions(){
 const search=$('quick-search').value.trim().toLowerCase().split(/\s+/).filter(Boolean);
 const list=$('quick-sku');list.replaceChildren(new Option('Choose product',''));
 report.items.forEach((x,i)=>{if((!quickCategory||x.category===quickCategory)&&search.every(w=>(x.product+' '+x.variant+' '+x.unit+' '+x.category).toLowerCase().includes(w)))list.append(new Option(x.product+' · '+x.variant+' / '+x.unit,String(i)))});
 $('quick-rate').textContent='Select a material.';$('quick-unit').textContent='Unit';
 if(list.options.length===1)$('quick-rate').textContent='No matching catalogue item. Try a different search.';
}
function openQuick(category=''){if(!report)return;quickCategory=category;$('quick-panel').hidden=false;$('quick').setAttribute('aria-expanded','true');$('quick-search').value='';$('quick-search').placeholder=category?'Search '+category:'e.g. Bangur PPC, 10 mm';$('quick-error').textContent='';quickOptions();$('quick-panel').scrollIntoView({block:'start',behavior:'auto'})}
function closeQuick(){$('quick-panel').hidden=true;$('quick').setAttribute('aria-expanded','false')}
$('quick').onclick=()=>openQuick();$('close-quick').onclick=closeQuick;
$('quick-search').oninput=quickOptions;
$('quick-sku').onchange=()=>{const index=$('quick-sku').value,x=index===''?null:report.items[Number(index)];$('quick-rate').textContent=x?'Catalogue: '+money(Math.round(x.price*100))+' / '+x.unit:'Select a material.';$('quick-unit').textContent=x?x.unit:'Unit'};
$('quick-form').onsubmit=e=>{
 e.preventDefault();try{
 const idx=$('quick-sku').value;if(idx==='')throw Error('Choose exact material and size');
 const x=report.items[Number(idx)];
 const [row]=BOQ.parse([BOQ.headers,[x.product,x.variant,x.unit,$('quick-qty').value,$('quick-quote').value]]);
 if(mode!=='demo'&&rows.length>=1000)throw Error('Maximum 1,000 rows');
 const next=mode==='demo'?[]:rows;generation++;rows=[...next,row];mode='quick';$('basis').checked=false;$('quick-error').textContent='';$('quick-form').reset();quickOptions();closeQuick();$('msg').textContent='Material added. Confirm the same rate basis.';draw();$('result-panel').scrollIntoView({block:'start',behavior:'auto'});
 }catch(err){$('quick-error').textContent=err.message}
};
init().catch(()=>{$('fresh').textContent='No verified market source available. Comparison disabled.'});
