'use strict';
// Concept planning only. Room modules use gross grid dimensions, not clear wall-to-wall measurements.
const House=(()=>{
 const ft=n=>Math.round(n*100)/100;
 function number(v,name,min,max){const n=Number(v);if(v===''||!Number.isFinite(n)||n<min||n>max)throw Error(name+' must be '+min+'–'+max);return n}
 function design(i){
  const plotW=number(i.plotW,'Plot width',15,200),plotD=number(i.plotD,'Plot depth',20,250);
  const left=number(i.left,'Left open space',0,50),right=number(i.right,'Right open space',0,50),front=number(i.front,'Front open space',0,60),back=number(i.back,'Back open space',0,60);
  const W=plotW-left-right,D=plotD-front-back;
  const beds=number(i.beds,'Bedrooms',1,3),floors=number(i.floors,'Floors',1,4),height=number(i.height,'Floor height',8,15);
  if(!Number.isInteger(beds)||!Number.isInteger(floors))throw Error('Use whole numbers for bedrooms and floors');
  if(W<Math.max(18,8*beds)||D<24)throw Error('Concept footprint is too small for this layout. Adjust room count or open-space assumptions.');
  const living=i.livingDepth===''||i.livingDepth==null?D*.30:number(i.livingDepth,'Living depth',6,D-12),service=i.serviceDepth===''||i.serviceDepth==null?D*.25:number(i.serviceDepth,'Service depth',5,D-12),hall=Math.max(3,D*.12),rear=D-living-service-hall,pass=Math.max(3.5,W*.17),side=(W-pass)/2;
  if(rear<6||service<5||living<6)throw Error('Room depth assumptions leave too little space. Reduce living/service depth or enlarge footprint.');
  const rooms=[];
  const room=(name,x,y,w,d,kind)=>rooms.push({name,x,y,w,d,kind,area:w*d});
  room('Living / dining',0,0,W,living,'living');
  room('Kitchen',0,living,side,service,'kitchen');
  room('Access',side,living,pass,service,'hall');
  room(floors>1?'Bath / stair reserve':'Bath / utility',side+pass,living,side,service,'bath');
  room('Passage',0,living+service,W,hall,'hall');
  for(let b=0;b<beds;b++)room('Bedroom '+(b+1),W*b/beds,living+service+hall,W/beds,rear,'bed');
  let shared=0;const eps=.00001;
  for(let a=0;a<rooms.length;a++)for(let b=a+1;b<rooms.length;b++){
   const x=rooms[a],y=rooms[b];
   if(Math.abs(x.x+x.w-y.x)<eps||Math.abs(y.x+y.w-x.x)<eps)shared+=Math.max(0,Math.min(x.y+x.d,y.y+y.d)-Math.max(x.y,y.y));
   if(Math.abs(x.y+x.d-y.y)<eps||Math.abs(y.y+y.d-x.y)<eps)shared+=Math.max(0,Math.min(x.x+x.w,y.x+y.w)-Math.max(x.x,y.x));
  }
  const area=W*D,total=area*floors,plot=plotW*plotD;
  const opening=number(i.opening,'Assumed opening deduction (%)',0,40)/100;
  const waste=number(i.waste,'Waste allowance (%)',0,25)/100;
  const blockW=number(i.blockW,'Block face width (in)',4,48),blockH=number(i.blockH,'Block face height (in)',2,24);
  const cement=number(i.cementAllowance,'Cement allowance (bags/sq ft)',0,3),steel=number(i.steelAllowance,'Steel allowance (kg/sq ft)',0,25);
  const external=2*(W+D)*height*floors,partition=shared*height*floors;
  const wall=(external+partition)*(1-opening);
  const quantities={floorFinish:total*(1+waste),wallFace:wall,blocks:Math.ceil(wall*(1+waste)/(blockW*blockH/144)),paintFace:(external+partition*2)*(1-opening),cementBags:Math.ceil(total*cement),steelKg:Math.ceil(total*steel)};
  const rate=number(i.buildRate,'Planning construction rate',0,150000);
  return {plotW,plotD,W,D,left,right,front,back,beds,floors,height,rooms,plot,area,total,open:plot-area,shared,opening,waste,blockW,blockH,cement,steel,quantities,rate,cost:total*rate};
 }
 function parseBrief(text){
  // Local rule parser only. All detected changes must be reviewed by a human.
  const s=String(text).toLowerCase(),out={};
  const size=s.match(/(?:\bplot\s*)?(\d+(?:\.\d+)?)\s*(ft|feet|m|metres?|meters?)?\s*(?:x|×|by)\s*(\d+(?:\.\d+)?)\s*(ft|feet|m|metres?|meters?)?\b/);
  if(size){const factor=u=>u&&/^m/.test(u)?3.280839895:1;out.plotW=ft(Number(size[1])*factor(size[2]||size[4]));out.plotD=ft(Number(size[3])*factor(size[4]||size[2]))}
  const b=s.match(/\b([1-3])\s*bhk\b/);if(b)out.beds=Number(b[1]);
  const f=s.match(/\b([1-4])\s*(?:floors?|storeys?|stories?)\b/);if(f)out.floors=Number(f[1]);
  const g=s.match(/\bg\s*\+\s*([0-3])\b/);if(g)out.floors=Number(g[1])+1;
  return out;
 }
 function priced(d,rates){
  let total=0;const list=[['Cement',d.quantities.cementBags,'bag',rates.cement],['Steel',d.quantities.steelKg,'kg',rates.steel],['AAC blocks',d.quantities.blocks,'block',rates.blocks]];
  const rows=list.map(([name,qty,unit,item])=>{
   const rate=item&&item.unit===unit&&Number.isFinite(item.price)&&item.price>0?item.price:null;
   const amount=rate===null?null:Math.round(qty*rate*100)/100;if(amount!==null)total+=amount;
   return {name,qty,unit,rate,amount,item:rate===null?null:item};
  });
  return {rows,total:Math.round(total*100)/100,matched:rows.filter(r=>r.rate!==null).length};
 }
 return {design,parseBrief,priced,ft};
})();
if(typeof module!=='undefined')module.exports=House;
