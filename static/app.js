const $=id=>document.getElementById(id);
const money=value=>"₹"+value.toLocaleString("en-IN",{maximumFractionDigits:2});
const colors=["#115d59","#0b9779","#e8aa48","#7794be","#b5bfae"];
const buttons=document.querySelectorAll("[data-tab]");
function navigate(){
 const key=["budget","photo","docs","mixlab","team"].includes(location.hash.slice(1))?location.hash.slice(1):"budget";
 for(const b of buttons){
   const active=key===b.dataset.tab;
   b.setAttribute("aria-pressed",String(active));
   $(b.dataset.tab).hidden=!active;
 }
}
for(const b of buttons)b.onclick=()=>location.hash=b.dataset.tab;
window.onhashchange=navigate;
navigate();
async function post(path, data){
 const form=data instanceof FormData;
 const response=await fetch("/api/"+path,{method:"POST",body:form?data:JSON.stringify(data),
   headers:form?{}:{"Content-Type":"application/json"},signal:AbortSignal.timeout(75000)});
 const body=await response.json().catch(()=>({error:"Service is starting. Please retry."}));
 if(!response.ok||body.error)throw Error(body.error||"Could not process this request.");
 return body;
}
let seq=0,timer,download;
function clearBudget(){
 seq++;clearTimeout(timer);$("amount").textContent="—";$("unit").textContent="";
 $("boq").replaceChildren();$("why").replaceChildren();$("bill").disabled=true;
 $("mix").replaceChildren();$("export").disabled=true;$("err").textContent="";
}
async function calculate(){
 clearBudget();
 if(!$("rates").checkValidity()){$("err").textContent="Check the allowed range for each field.";return}
 const rev=seq;
 const inputs=Object.fromEntries([...new FormData($("rates"))].map(([k,v])=>[k,Number(v)]));
 try{
  const result=await post("estimate",inputs);
  if(rev!==seq)return;
  $("amount").textContent=money(result.total);
  $("unit").textContent=money(result.per_sqft)+" / sq ft  ·  "+inputs.area.toLocaleString("en-IN")+" sq ft";
  const bar=document.createElement("div");bar.className="bar";$("mix").append(bar);
  Object.entries(result.shares).forEach(([name,pct],i)=>{
   const s=document.createElement("span");s.style.background=colors[i];s.style.flex=pct;bar.append(s);
   const row=document.createElement("div");row.className="part";
   const dot=document.createElement("i");dot.style.background=colors[i];
   const b=document.createElement("b");b.textContent=pct+"%";row.append(dot,name,b);$("mix").append(row);
  });
  download=["BuildMind AI,Illustrative estimate",...Object.entries(inputs).map(([k,v])=>k+","+v),"Rate INR per sq ft,"+result.per_sqft,"Total INR,"+result.total,"Synthetic demo only. Excludes land permits taxes and financing."].join("\r\n");
  $("export").disabled=false;
  showBill(result);
 }catch(e){if(rev===seq)$("err").textContent=e.message}
}
$("rates").oninput=()=>{clearBudget();timer=setTimeout(calculate,400)};
$("rates").onsubmit=e=>{e.preventDefault();calculate();if(innerWidth<721&&$("rates").checkValidity())$("amount").scrollIntoView({block:"center",behavior:"smooth"})};
$("rates").onreset=()=>setTimeout(calculate,0);
$("export").onclick=()=>{
 const a=document.createElement("a");a.download="BuildMind-estimate.csv";
 a.href=URL.createObjectURL(new Blob([download],{type:"text/csv"}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)
};
window.addEventListener("DOMContentLoaded",calculate);
$("example").onclick=()=>{$("input").value="Tax Invoice\nGSTIN: SAMPLE\nCement supply, 50 bags\nTaxable value ₹20,000\nAmount payable ₹23,600";$("input").dispatchEvent(new Event("input"))};
$("input").oninput=()=>{$("label").textContent="Ready to classify";$("terms").textContent=""};
$("textform").onsubmit=async e=>{
 e.preventDefault();const text=$("input").value;
 $("label").textContent="Classifying…";$("terms").textContent="";
 try{
  const result=await post("classify",{text});
  if(text!==$("input").value)return;
  $("label").textContent=result.label;
  $("terms").textContent=result.terms.length?"Model score "+result.score+"% · Matched words: "+result.terms.join(", "):"Add a heading and more document text.";
 }catch(e){$("label").textContent=e.message}
};
function clearPhoto(){
 $("hits").replaceChildren();$("preview").hidden=true;$("preview").removeAttribute("src");$("findings").textContent="Ready for review.";
}
$("task").onchange=clearPhoto;$("image").onchange=clearPhoto;
$("scan").onsubmit=async e=>{
 e.preventDefault();clearPhoto();
 const file=$("image").files[0];if(!file||file.size>=5*1024*1024){$("findings").textContent="Select a photo below 5 MiB.";return}
 const form=new FormData($("scan"));const task=$("task").value;
 const controls=[...$("scan").elements];controls.forEach(c=>c.disabled=true);
 $("findings").textContent="Reviewing image…";
 try{
  const result=await post("vision/"+task,form);
  $("preview").src=result.preview;$("preview").hidden=false;
  $("findings").textContent=result.hits.length+" possible matches. "+result.notice;
  if(task==="segment")$("findings").textContent="Orange mask · "+result.hits[0].coverage+"% of image pixels. Test Dice "+result.hits[0].test_dice+". Review manually. No structural assessment.";
  if(task==="helmets")result.hits.forEach((hit,i)=>{const p=document.createElement("p");p.textContent=(i+1)+". "+hit.label+" · "+hit.score+"%";$("hits").append(p)})
 }catch(e){$("findings").textContent=e.message}
 finally{controls.forEach(c=>c.disabled=false)}
};
