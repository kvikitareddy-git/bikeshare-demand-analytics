"use strict";
const $ = id => document.getElementById(id);
const fmt = x => x.toLocaleString("en-US");
const one = x => x.toFixed(1);
const hm = h => String(h).padStart(2,"0")+":00";
const slot = h => hm(h)+"–"+hm(h+3);
const pct = (x,y) => one(100*x/y)+"%";
const days = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"];
let current="demand", byRides=false, monthRows;
const headings=["Month","Recorded hours","Registered","Casual","Total rides","Rides / hour"];
const compareHead=["Day type","Days","Fixed shift","Split schedule","Difference","Coverage change (pp)"];
const kpis = entries => entries.map(([title,value,detail]) =>
  `<div><span>${title}</span><b>${value}</b><small>${detail}</small></div>`).join("");
const tr = (cells, tag="td") => "<tr>"+cells.map(c=>`<${tag}>${c}</${tag}>`).join("")+"</tr>";
const table = (header, rows) => "<thead>"+tr(header,"th")+"</thead><tbody>"+rows.map(r=>tr(r)).join("")+"</tbody>";
function pool() { return {n:0,reg:0,cas:0,get total(){return this.reg+this.cas},get avg(){return this.n?this.total/this.n:null}}; }
function add(p,n,reg,cas) { p.n+=n; p.reg+=reg; p.cas+=cas; }
function interact(node,label,handler) {
  node.setAttribute("aria-label",label);
  for (const event of ["mouseenter","click","focus"]) node.addEventListener(event,handler);
}
function drawBars(hours,peak) {
  const box=$("hourly");
  const top=Math.ceil(hours[peak].avg/100)*100;
  box.innerHTML="";
  for(let t=0;t<=4;t++){
    const tick=document.createElement("div");
    tick.className="tick";
    tick.style.bottom="calc(23px + (100% - 28px) * "+(t/4)+")";
    tick.innerHTML="<small>"+top*t/4+"</small>";
    box.append(tick);
  }
  hours.forEach((p,h)=>{
    const btn=document.createElement("button");
    btn.className="bar";
    btn.innerHTML=`<span class="casual" style="height:${100*p.cas/p.n/top}%"></span>
      <span style="height:${100*p.reg/p.n/top}%"></span><em class="${h%3?'skip':''}">${String(h).padStart(2,'0')}</em>`;
    const info=one(p.avg)+" rides · "+one(p.reg/p.n)+" registered · "+one(p.cas/p.n)+" casual";
    const select=()=>{
      box.querySelector(".active")?.classList.remove("active");
      btn.classList.add("active");
      $("readout").innerHTML="<strong>"+hm(h)+"</strong> &nbsp; "+info;
    };
    interact(btn,hm(h)+", "+info,select);
    box.append(btn);
    if(h===peak)select();
  });
}
function heatmap(grid) {
  const box=$("heat");
  const max=Math.max(...grid.flat().map(x=>x.avg||0));
  box.innerHTML="<span></span>"+grid[0].map((_,h)=>`<small class="${h%3?'skip':''}">${String(h).padStart(2,'0')}</small>`).join("");
  $("heatinfo").textContent="Select an hour to see its ride count and sample size.";
  grid.forEach((row,d)=>{
    if(!row.some(x=>x.n))return;
    const label=document.createElement("small");
    label.className="day";label.textContent=days[d];box.append(label);
    row.forEach((p,h)=>{
      const node=document.createElement(p.n?"button":"span");
      if(p.n){
        const k=Math.sqrt(p.avg/max);
        node.className="cell";
        node.style.background="rgb("+[226-226*k,243-141*k,236-148*k].join(",")+")";
        const info=days[d]+" "+hm(h)+" · "+one(p.avg)+" rides per recorded hour · "+fmt(p.total)+" rides across "+p.n+" observations";
        interact(node,info,()=>{
          box.querySelector(".selected")?.classList.remove("selected");
          node.classList.add("selected");$("heatinfo").textContent=info;
        });
      }
      box.append(node);
    });
  });
}
function drawMonths(){
  monthRows.sort((a,b)=>byRides?b[4]-a[4]:a[0].localeCompare(b[0]));
  $("sort").textContent=byRides?"Sort by month ↑":"Sort by rides ↓";
  $("months").innerHTML=table(headings,monthRows.map(([m,n,r,c,t,a])=>[m,fmt(n),fmt(r),fmt(c),fmt(t),a]));
}
function render(){
  const year=+$("yr").value, work=$("days").value;
  const total=pool(), hours=Array.from({length:24},pool), monthly=new Map();
  const grid=days.map(()=>Array.from({length:24},pool));
  for(const [yr,m,d,w,h,n,cas,reg] of DATA.rows){
    if((year && year!==yr)||(work!=="all" && +work!==w))continue;
    const month=yr+"-"+String(m).padStart(2,"0");
    if(!monthly.has(month))monthly.set(month,pool());
    for(const p of [total,hours[h],grid[d][h],monthly.get(month)])add(p,n,reg,cas);
  }
  const peak=hours.reduce((best,p,h)=>p.avg>hours[best].avg?h:best,0);
  $("metrics").innerHTML=kpis([
    ["Total rides",fmt(total.total),fmt(total.n)+" recorded hours"],
    ["Rides per hour",one(total.avg),"Across observed hours"],
    ["Peak hour",hm(peak),one(hours[peak].avg)+" rides on average"],
    ["Registered share",pct(total.reg,total.total),fmt(total.cas)+" casual rides"]
  ]);
  const windows=hours.slice(0,22).map((_,h)=>hours.slice(h,h+3).reduce((s,p)=>s+p.total,0));
  const high=Math.max(...windows);
  $("window").textContent=slot(windows.indexOf(high));
  $("insight").textContent="This three-hour window accounts for "+pct(high,total.total)+" of selected rides, the largest share of any same-day window.";
  drawBars(hours,peak);heatmap(grid);
  monthRows=Array.from(monthly,([m,p])=>[m,p.n,p.reg,p.cas,p.total,one(p.avg)]);
  drawMonths();
}
const scores=DATA.scores, all=scores.find(s=>s.segment==="All days"), off=scores.find(s=>s.segment==="Weekend or holiday");
const picks=DATA.picks, qa=DATA.audit;
const scoresCsv=scores.map(s=>[s.segment,s.days,s.fixed,s.tailored,s.difference,s.change_pp]);
$("results").innerHTML=kpis([
  ["Rides in test",fmt(all.total),all.days+" complete days"],
  ["Fixed coverage",all.fixed_pct.toFixed(2)+"%",fmt(all.fixed)+" rides"],
  ["Split coverage",all.tailored_pct.toFixed(2)+"%",fmt(all.tailored)+" rides"],
  ["Coverage change","+"+all.change_pp.toFixed(2)+" pp",fmt(all.difference)+" more rides in shift"]
]);
$("strategy").textContent="The fixed shift runs "+slot(picks["All days"])+" every day. The split schedule uses "+slot(picks.Workday)+" on workdays and "+slot(picks[off.segment])+" on weekends and holidays.";
$("compare").innerHTML=table(compareHead,scoresCsv.map(r=>r.map(v=>typeof v==="number"?fmt(v):v)));
$("win").textContent="The midday window covered more rides than the evening window on "+off.days_ahead+" of "+off.days+" weekends and holidays. The coverage difference counts existing rides that fall inside the shift.";
$("qa").innerHTML=kpis([
  ["Source records",fmt(qa.source_rows),fmt(qa.duplicates_removed)+" duplicates removed"],
  ["Observed hours",fmt(qa.observed_hours),pct(qa.observed_hours,qa.calendar_slots)+" of calendar slots"],
  ["Missing slots",fmt(qa.absent_slots),qa.partial_days+" partial days"],
  ["Complete days",fmt(qa.complete_days),"24 records per day"]
]);
$("audit").innerHTML='<p class="copy">'+fmt(qa.registered)+' registered rides and '+fmt(qa.casual)+' casual rides add up to '+fmt(qa.total_rides)+' total rentals. Each hourly average uses only the hours reported. The shift test excludes all partial days. A gap could reflect zero activity or missing reporting.</p>';
function page(name){
  current=name;
  for(const section of document.querySelectorAll("main section")) section.hidden=section.id!==name;
  for(const btn of document.querySelectorAll("[data-page]")) btn.setAttribute("aria-pressed",String(btn.dataset.page===name));
  window.scrollTo(0,0);
}
document.querySelectorAll("[data-page]").forEach(btn=>btn.onclick=()=>page(btn.dataset.page));
$("testLink").onclick=()=>page("shifts");
$("yr").onchange=$("days").onchange=render;
$("reset").onclick=()=>{ $("yr").value="0";$("days").value="all";byRides=false;render(); };
$("sort").onclick=()=>{byRides=!byRides;drawMonths()};
$("download").onclick=()=>{
  const data=current==="demand"?[headings,...monthRows]:current==="shifts"?[compareHead,...scoresCsv]:[["Metric","Value"],...Object.entries(qa)];
  const csv=data.map(r=>r.join(",")).join("\r\n")+"\r\n";
  const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([csv],{type:"text/csv"}));
  a.download="ridestats-"+current+ (current==="demand"?"-"+($("yr").value==="0"?"2011-12":$("yr").value)+"-"+({all:"all",1:"workdays",0:"weekends-holidays"})[$("days").value]:"")+".csv";
  a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};
render();
