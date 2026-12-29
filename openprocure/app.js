"use strict";
const $=id=>document.getElementById(id);
let data=[], file=null, requestId=0;
const fmt=new Intl.NumberFormat(undefined,{maximumFractionDigits:1});
const localDate=()=>{const d=new Date();return [d.getFullYear(),String(d.getMonth()+1).padStart(2,"0"),String(d.getDate()).padStart(2,"0")].join("-")};
$("date").value=localDate();
function query(){return new URLSearchParams({date:$("date").value,window:$("window").value,horizon:$("horizon").value}).toString()}
function notice(text,error=false){$("notice").textContent=text;$("notice").classList.toggle("error",error)}
function cell(tr,text){const td=document.createElement("td");td.textContent=text;tr.append(td);return td}
function render(){
  $("total").textContent=data.length;
  $("urgent").textContent=data.filter(r=>["Order today","Expedite / review"].includes(r.status)).length;
  $("scheduled").textContent=data.filter(r=>r.status==="Scheduled").length;
  $("stockout").textContent=data.filter(r=>r.stockout).length;
  $("export").disabled=!data.length;
  $("rows").replaceChildren();
  const search=$("search").value.toLowerCase();
  for(const r of data.filter(r=>[r.sku,r.name,r.supplier].join(" ").toLowerCase().includes(search))){
    const tr=document.createElement("tr"), td=cell(tr,"");
    const btn=document.createElement("button");btn.className="material";btn.textContent=r.name;btn.addEventListener("click",()=>detail(r));td.append(btn);
    const meta=document.createElement("span");meta.className="meta";meta.textContent=r.sku+" · "+r.supplier;td.append(meta);
    const status=cell(tr,"");const pill=document.createElement("span");pill.className="pill "+(r.status==="Expedite / review"?"red":r.status==="Order today"?"amber":"");pill.textContent=r.status;status.append(pill);
    for(const key of ["on_hand","forecast_daily","safety_stock","reorder_point"])cell(tr,fmt.format(r[key])+" "+r.unit);
    cell(tr,r.order_date||"—");cell(tr,r.arrival_date||"—");cell(tr,r.order_quantity?fmt.format(r.order_quantity)+" "+r.unit:"—");
    $("rows").append(tr);
  }
}
function svgNode(name,attrs,text){const n=document.createElementNS("http://www.w3.org/2000/svg",name);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v);if(text!==undefined)n.textContent=text;return n}
function detail(r){
 $("detail").hidden=false;$("detail-name").textContent=r.name+" · projected inventory";
 $("detail-info").textContent="First safety-stock breach: "+(r.first_risk||"none in horizon")+" | First stockout: "+(r.stockout||"none in horizon")+(r.warning?" | "+r.warning:"");
 const svg=svgNode("svg",{viewBox:"0 0 840 220",role:"img","aria-label":"Projected inventory, safety stock and zero balance"});
 const values=r.projection.map(p=>p.stock),lo=Math.min(0,...values),hi=Math.max(1,r.safety_stock,...values);
 const x=i=>75+i*735/Math.max(1,values.length-1),y=v=>15+(hi-v)*170/(hi-lo);
 for(const [v,label,color] of [[hi,fmt.format(hi),"#dbe3dd"],[0,"0","#9eaba5"],[r.safety_stock,"Safety","#b47e24"],[lo,fmt.format(lo),"#dbe3dd"]]){
  svg.append(svgNode("line",{x1:75,x2:810,y1:y(v),y2:y(v),stroke:color,"stroke-dasharray":label==="Safety"?"5 5":"none"}));
  if(label!=="Safety" && !(v===lo && lo===0))svg.append(svgNode("text",{x:5,y:y(v)+5,fill:"#647770","font-size":12},label));
 }
 svg.append(svgNode("text",{x:810,y:Math.max(12,y(r.safety_stock)-5),"text-anchor":"end",fill:"#8a5b09","font-size":12},"Safety stock"));
 svg.append(svgNode("polyline",{points:values.map((v,i)=>x(i)+","+y(v)).join(" "),fill:"none",stroke:"#14574f","stroke-width":2.5}));
 svg.append(svgNode("text",{x:75,y:213,fill:"#647770","font-size":12},r.projection[0].date));
 svg.append(svgNode("text",{x:810,y:213,fill:"#647770","font-size":12,"text-anchor":"end"},r.projection.at(-1).date));
 $("chart").replaceChildren(svg);
}
async function run(){
 const id=++requestId;
 $("template").href="/template.xlsx?"+query();
 $("detail").hidden=true;$("export").disabled=true;notice("Calculating plan…");
 try{
  const chosen=file;
  const options=chosen?{method:"POST",headers:{"Content-Type":"application/octet-stream"},body:await chosen.arrayBuffer()}:{};
  const response=await fetch((chosen?"/api/plan?":"/api/sample?")+query(),options);
  const result=await response.json();
  if(id!==requestId)return;
  if(!response.ok)throw Error(result.error||"Calculation failed");
  data=result;notice(chosen?"Imported "+chosen.name:"Demo workspace · synthetic sample data");
  render();if(data.length)detail(data[0]);
 }catch(e){if(id!==requestId)return;data=[];render();notice(e.message,true)}
}
$("refresh").addEventListener("click",run);
$("sample").addEventListener("click",()=>{file=null;$("file").value="";run()});
$("file").addEventListener("change",()=>{file=$("file").files[0]||null;run()});
$("search").addEventListener("input",render);
$("date").addEventListener("change",()=>{$("template").href="/template.xlsx?"+query()});
function csvCell(v){let s=String(v??"");if(typeof v==="string"&&/^[\s]*[=+@-]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"'}
$("export").addEventListener("click",()=>{
 const keys=["sku","name","supplier","unit","status","on_hand","forecast_daily","safety_stock","reorder_point","first_risk","stockout","order_date","arrival_date","order_quantity","warning"];
 const csv=[keys.join(","),...data.map(r=>keys.map(k=>csvCell(typeof r[k]==="number"?Math.round(r[k]*1000)/1000:r[k])).join(","))].join("\r\n");
 const url=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"}));
 const a=document.createElement("a");a.href=url;a.download="openprocure-plan.csv";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
});
run();
