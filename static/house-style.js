'use strict';
const HouseStyle=(()=>{
 const palette={white:'#f6f4ed',cream:'#f6e5c5',beige:'#d8c4a5',grey:'#aab7bd',gray:'#aab7bd',black:'#343b3f',blue:'#4086b0',navy:'#23435e',green:'#78ba93',sage:'#a4bca6',red:'#bc5b51',maroon:'#813e49',brown:'#986c4e',yellow:'#f6d67a',orange:'#ef9871',pink:'#e9b3c6',purple:'#bda3d8',teal:'#55a9aa'};
 const targets={wall:'wall',walls:'wall','exterior walls':'wall',roof:'roof',windows:'window',window:'window',door:'door',doors:'door',living:'living','living room':'living','living / dining':'living',kitchen:'kitchen',bath:'bath',bathroom:'bath',bedroom:'bed','bedroom 1':'bed1','bedroom 2':'bed2','bedroom 3':'bed3',passage:'hall',access:'hall'};
 const colors=Object.keys(palette).join('|'),parts=Object.keys(targets).sort((a,b)=>b.length-a.length).map(s=>s.replace(/\s/g,'\\s+')).join('|');
 const normalize=s=>s.trim().replace(/\s+/g,' ');
 function parse(text){
   const s=String(text).toLowerCase();
   const result={colors:{},rates:{},changes:[]};let matches=[];
   for(const pat of [new RegExp('\\b('+parts+')\\s*(?:is\\s+|to\\s+|in\\s+|color\\s+|colour\\s+|=\\s*|:\\s*)?('+colors+')\\b','g'),new RegExp('\\b('+colors+')\\s+(?:(?:flat|gable|pitched|sloped|square|wide|wider|tall|single|double)\\s+)?('+parts+')\\b','g')]){
     for(const m of s.matchAll(pat)){
       const forward=Object.hasOwn(palette,normalize(m[2])),target=targets[normalize(forward?m[1]:m[2])],name=normalize(forward?m[2]:m[1]);
       if(target&&palette[name])matches.push({at:m.index,target,name});
     }
   }
   for(const m of matches.sort((a,b)=>a.at-b.at)){result.colors[m.target]=palette[m.name];result.changes.push(m.target+' '+m.name)}
   const roof=[...s.matchAll(/\b(flat|gable|pitched|sloped)\s+roof\b|\broof\s+(?:style\s+)?(?:to\s+)?(flat|gable|pitched|sloped)\b/g)].pop();
   if(roof){result.roofShape=(roof[1]||roof[2])==='flat'?'flat':'gable';result.changes.push(result.roofShape+' roof')}
   const window=[...s.matchAll(/\b(square|wide|wider|tall)\s+windows?\b|\bwindows?\s+(?:shape\s+|to\s+)?(square|wide|wider|tall)\b/g)].pop();
   if(window){result.windowShape=(window[1]||window[2]).replace('wider','wide');result.changes.push(result.windowShape+' windows')}
   const count=[...s.matchAll(/\b([1-8])\s+(?:(?:wide|wider|square|tall)\s+)?windows?\b|\bwindows?\s+(?:count\s+|to\s+)?([1-8])\b/g)].pop();
   if(count){result.windows=Number(count[1]||count[2]);result.changes.push(result.windows+' openings per facade/floor')}
   const door=[...s.matchAll(/\b(wide|double|single)\s+doors?\b|\bdoors?\s+(?:to\s+)?(wide|double|single)\b/g)].pop();
   if(door){result.doorShape=(door[1]||door[2])==='single'?'single':'double';result.changes.push(result.doorShape+' door')}
   const rateRE=new RegExp('\\b('+parts+')\\s+(?:quote|rate|cost)\\s*(?:=|:|rs\\.?|₹|inr)?\\s*(\\d+(?:\\.\\d{1,2})?)\\b','g');
   for(const m of s.matchAll(rateRE)){const name=targets[normalize(m[1])],rate=Number(m[2]);if(rate>0&&rate<=1e7){result.rates[name]=rate;result.changes.push(name+' quoted rate ₹'+rate)}}
   return result;
 }
 const count=(len,s)=>s.windows||Math.max(1,Math.min(5,Math.floor(len/8)));
 function qty(d,s,part){
   switch(part){
     case 'wall':return {quantity:2*(d.W+d.D)*d.height*d.floors*(1-d.opening),unit:'sq ft',note:'Estimated exterior face less assumed openings'};
     case 'roof':return {quantity:d.area,unit:'sq ft',note:'Projected footprint coverage, not sloped roof surface'};
     case 'window':return {quantity:(2*count(d.W,s)+2*count(d.D,s))*d.floors-1,unit:'window',note:'Illustrative openings only, one replaced by entrance'};
     case 'door':return {quantity:1,unit:'entrance',note:'Visible entrance only; internal doors not quantified'};
   }
   const rooms=d.rooms.filter(r=>part==='bed'?r.kind==='bed':/^bed[1-3]$/.test(part)?r.name==='Bedroom '+part.slice(-1):r.kind===part);
   return {quantity:rooms.reduce((a,r)=>a+r.area,0)*d.floors,unit:'sq ft',note:'Gross room grid across repeated floors; confirm clear finish area'};
 }
 function estimate(d,s,rates){
   return Object.entries(rates).filter(([,rate])=>Number.isFinite(rate)&&rate>0).map(([part,rate])=>{const q=qty(d,s,part);return {part,rate,...q,amount:Math.round(q.quantity*rate*100)/100}}).filter(r=>r.quantity>0);
 }
 return {palette,parse,count,qty,estimate};
})();
if(typeof module!=='undefined')module.exports=HouseStyle;
