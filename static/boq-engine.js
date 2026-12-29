'use strict';
// Pure comparison engine. Never infer a material/grade or convert units.
const BOQ = (() => {
  const headers=['product','variant','unit','quantity','quoted_rate'];
  const norm=x=>String(x??'').normalize('NFKC').trim().replace(/\s+/g,' ').toLowerCase();
  const key=x=>JSON.stringify([norm(x.product),norm(x.variant),norm(x.unit)]);
  function csv(text){
    text=text.replace(/^\uFEFF/,'');
    let rows=[],row=[],field='',quoted=false,closed=false;
    const finish=()=>{row.push(field);field='';closed=false};
    for(let i=0;i<text.length;i++){
      const ch=text[i];
      if(quoted){if(ch==='"'){if(text[i+1]==='"'){field+='"';i++}else{quoted=false;closed=true}}else field+=ch;continue}
      if(ch===','||ch==='\r'||ch==='\n'){
        finish();if(ch!==','){rows.push(row);row=[];if(ch==='\r'&&text[i+1]==='\n')i++}
      }else if(ch==='"'&&!field&&!closed){quoted=true}
      else{if(closed||ch==='"')throw Error('Invalid CSV quoting');field+=ch}
      if(rows.length>1002||row.length>100||field.length>2000)throw Error('Spreadsheet exceeds limits');
    }
    if(quoted)throw Error('Unclosed CSV quote');if(row.length||field||closed){finish();rows.push(row)}
    return rows;
  }
  function parse(rows){
    rows=rows.filter(r=>r.some(v=>String(v??'').trim()!==''));
    if(rows.length<2||rows.length>1001)throw Error('Include a header and 1–1,000 material rows');
    const names=rows[0].map(norm);
    const index=headers.map(h=>names.indexOf(h));
    if(index.some(i=>i<0)||headers.some(h=>names.filter(n=>n===h).length!==1))throw Error('Use the exact template headings: '+headers.join(', '));
    return rows.slice(1).map((r,i)=>{
      const [product,variant,unit,qty,rate]=index.map(j=>String(r[j]??'').trim());
      const decimal=(s,places,max,zero)=>s.length<=15&&new RegExp('^\\d+(?:\\.\\d{1,'+places+'})?$').test(s)&&Number(s)<=max&&(zero?Number(s)>=0:Number(s)>0);
      if(!product||!variant||!unit||[product,variant,unit].some(s=>s.length>250)||!decimal(qty,3,1000000,false)||!decimal(rate,2,1000000,false))throw Error('Invalid values in data row '+(i+1)+'. Enter product, variant, unit, positive quantity and positive quoted rate (no currency symbols/commas).');
      return {product,variant,unit,quantity:Number(qty),quoted_rate:Number(rate)};
    });
  }
  const amount=(qty,price)=>Number((BigInt(Math.round(qty*1000))*BigInt(Math.round(price*100))+500n)/1000n);
  function compare(rows,items,basis){
    let lookup=new Map();
    for(const x of items){const k=key(x);lookup.set(k,lookup.has(k)?null:x)}
    let quoted=0,matchedQuoted=0,market=0,matched=0;
    const results=rows.map(r=>{
      const candidate=lookup.get(key(r)),x=candidate&&Number.isFinite(candidate.price)&&candidate.price>0&&candidate.price<=1000000?candidate:null;
      const q=amount(r.quantity,r.quoted_rate);quoted+=q;
      if(!x)return {...r,quoted:q,market:null,market_rate:null,difference:null};
      const m=amount(r.quantity,x.price);market+=m;matchedQuoted+=q;matched++;
      return {...r,quoted:q,market:m,market_rate:x.price,difference:basis?q-m:null};
    });
    if(![quoted,matchedQuoted,market].every(Number.isSafeInteger))throw Error('Total exceeds safe calculation limits');
    return {results,quoted,matchedQuoted,market,matched,unmatched:rows.length-matched,difference:basis&&matched?matchedQuoted-market:null};
  }
  const escape=x=>'"'+String(x??'').replace(/^[\s]*[=+\-@]/,"'$&").replace(/"/g,'""')+'"';
  const toCsv=rows=>rows.map(r=>r.map(escape).join(',')).join('\r\n');
  return {headers,csv,parse,compare,toCsv};
})();
if(typeof module!=='undefined')module.exports=BOQ;

