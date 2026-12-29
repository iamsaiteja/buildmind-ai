const values=form=>Object.fromEntries([...new FormData(form)].map(([k,v])=>[k,Number(v)]))
function line(id,label,value){
 const row=document.createElement('div'),b=document.createElement('b')
 row.className='part';b.textContent=value;row.append(label,b);$(id).append(row);return row
}
function explain(id,d){
 $(id).replaceChildren();line(id,'Baseline',d.base)
 for(const [k,v] of Object.entries(d.effects).sort((a,b)=>Math.abs(b[1])-Math.abs(a[1])))line(id,k,(v>0?'+':'')+v)
 line(id,'Prediction',d.prediction)
}
function showBill(d){
 explain('why',d.shap)
 for(const [item,unit,q,r,a] of d.boq)line('boq',item+' · '+q+' '+unit+' × '+money(r),money(a))
 line('boq','Partial subtotal',money(d.subtotal))
 $('bill').disabled=false
 $('bill').onclick=()=>{
 const a=document.createElement('a');a.download='Draft-BOQ.csv'
 a.href=URL.createObjectURL(new Blob([['Draft item,Unit,Qty,Rate INR,Amount INR',...d.boq.map(r=>r.join(',')),'Partial subtotal,,,,'+d.subtotal].join('\n')]))
 a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)}
}
$('concrete').onsubmit=async e=>{
 e.preventDefault();$('effects').replaceChildren();$('validation').textContent=''
 try{const d=await post('strength',values(e.target));$('mpa').textContent=d.prediction+' MPa';explain('effects',d)
 $('validation').textContent='Mean absolute error '+d.metrics.mae+' MPa on '+d.metrics.test+' held-out records. Split by mix formulation.'}
 catch(e){$('mpa').textContent=e.message}
}
$('concrete').oninput=()=>{$('effects').replaceChildren();$('mpa').textContent='Recalculate';$('validation').textContent=''}
$('extract').onclick=async()=>{
 const f=$('upload').files[0];if(!f){$('ocrstatus').textContent='Select a file first.';return}
 const data=new FormData();data.append('file',f)
 $('extract').disabled=true;$('ocrstatus').textContent='Reading…'
 try{const d=await post('ocr',data);$('input').value=d.text;$('input').dispatchEvent(new Event('input'));$('ocrstatus').textContent=(d.truncated?'First 20,000 characters. ':'')+'Check the text before classifying.'}
 catch(e){$('ocrstatus').textContent=e.message}finally{$('extract').disabled=false}
}
async function team(action,data={}){
 $('msg').textContent='Working…';$('saved').replaceChildren()
 try{
 const d=await post('team/'+action,data)
 if(['join','login'].includes(action)){$('login').reset();return team('list')}
 $('actions').hidden=action==='logout';$('login').hidden=!$('actions').hidden
 $('who').textContent=d.handle?d.handle+' · '+d.role:'My estimates'
 $('msg').textContent=d.rows?'Latest saved totals · '+d.rows.length:'Logged out'
 for(const [id,amount,done,own] of d.rows||[]){
 const row=line('saved','#'+id+' '+money(amount),done?'Reviewed':'Pending')
 if(!own&&!done&&d.role==='reviewer'){const b=document.createElement('button');b.textContent='Mark reviewed';b.onclick=()=>team('review',{id});row.append(b)}
 }
 }catch(e){$('msg').textContent=e.message;if(e.message==='Log in first'){$('login').hidden=false;$('actions').hidden=true}}
}
$('login').onsubmit=e=>{e.preventDefault();team(e.submitter.value,{handle:$('alias').value,password:$('pw').value})}
$('out').onclick=()=>team('logout');$('save').onclick=()=>team('save',values($('rates')));$('refresh').onclick=()=>team('list')
if(location.hash==="#team")team("list")
let stream,tick,epoch=0
const video=$('feed')
function stop(msg='Stopped'){
 epoch++;clearTimeout(tick);stream?.getTracks().forEach(t=>t.stop());stream=null;video.srcObject=null;video.className='';$('monitor').textContent='Start camera';$('signal').textContent=msg;$('frame').hidden=true;$('frame').removeAttribute('src')
}
async function sample(id){
 if(id!==epoch)return
 try{
 const c=document.createElement('canvas');c.width=640;c.height=Math.round(640*video.videoHeight/video.videoWidth)
 c.getContext('2d').drawImage(video,0,0,c.width,c.height)
 const data=new FormData();data.append('image',await new Promise(r=>c.toBlob(r,'image/jpeg')),'frame.jpg')
 if(id!==epoch)return
 const d=await post('vision/helmets',data);if(id!==epoch)return
 const alert=d.hits.some(h=>h.label.includes('missing'))
 $('signal').className=alert?'warn':'';$('signal').textContent=new Date().toLocaleTimeString()+(alert?' · Possible missing helmet. Review immediately.':' · No alert on this frame. Check manually.')
 $('frame').src=d.preview;$('frame').hidden=false
 tick=setTimeout(()=>sample(id),5000)
 }catch(e){if(id===epoch)stop('Monitoring stopped. '+e.message)}
}
$('monitor').onclick=async()=>{
 if(stream)return stop()
 const id=++epoch
 try{
 const s=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'}},audio:false})
 if(id!==epoch){s.getTracks().forEach(t=>t.stop());return}
 stream=s;video.srcObject=s;video.className='on';$('monitor').textContent='Stop camera'
 await video.play();sample(id)
 }catch(e){if(id===epoch)stop('Camera unavailable. Check permission.')}
}
window.addEventListener('pagehide',()=>stop())
window.addEventListener('hashchange',()=>{stop();if(location.hash==='#team')team('list')})
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()})
$('monitor').closest('details').ontoggle=e=>{if(!e.target.open)stop()}
$('mycsv').onclick=async()=>{
 try{
 const d=await post('team/export',{})
 const a=document.createElement('a')
 a.download='BuildMind-my-totals.csv'
 a.href=URL.createObjectURL(new Blob([['Report,INR,Reviewed',...d.rows.map(row=>row.join(','))].join('\n')],{type:'text/csv'}))
 a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)
 }catch(e){$('msg').textContent=e.message}
}
