(function(){
"use strict";
const $=id=>document.getElementById(id);
const pages=["Overview","Campaign intelligence","Growth simulator","Campaign management","Experiments & tasks","AI growth copilot","Data & methodology"];
const hints=["Attendance against the event plan","Compare acquisition and show-up across campaign cohorts","Model attendance for a proposed Bengaluru festival","Manage plans and record dated sandbox activity","Assign owners and review execution","Ask questions about the selected snapshot","Source coverage, attribution and counting rules"];
let page=0,boot,selected=null,sequence=0,sortKey="spend",sortDesc=true,focus="",scenario="Base",params,tab="tasks",recordStatus="",editing=null,history=[],session=null,scope="",lastSnapshot;
const fmt=new Intl.NumberFormat("en-IN",{maximumFractionDigits:1});
const esc=v=>String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const num=v=>v==null?"—":fmt.format(v);
const money=v=>v==null?"—":"₹"+num(v);
const pct=v=>v==null?"—":num(v*100)+"%";
const ratio=(a,b)=>a!=null&&b?a/b:null;
const show=(v,m)=>m==="₹"?money(v):m==="%"?pct(v):num(v);
const option=(v,t,s)=>`<option value="${esc(v)}"${v===s?" selected":""}>${esc(t)}</option>`;
const context=()=>({as_of:$("date").value,campaign_ids:selected,sandbox:$("sandbox").checked});
async function api(action,data={}){
 const res=await fetch("/api/"+action,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({...context(),...data})});
 const result=await res.json();if(!res.ok)throw Error(result.error||"Unable to complete request.");return result;
}
function notice(msg,bad=false){$("message").innerHTML=msg?`<div class="${bad?"err":"note"}">${esc(msg)}</div>`:""}
const cards=items=>`<div class="grid">${items.map(([title,val,hero])=>`<article class="${hero?"hero":"metric"}"><span>${esc(title)}</span><strong>${esc(val)}</strong></article>`).join("")}</div>`;
const panel=(title,sub,content)=>`<section class="panel"><h2>${esc(title)}</h2>${sub?`<p class="sub">${esc(sub)}</p>`:""}${content}</section>`;
const table=(head,rows)=>rows.length?`<div class="scroll"><table><thead><tr>${head.map(h=>`<th>${esc(h)}</th>`).join("")}</tr></thead><tbody>${rows.map(r=>`<tr>${r.map(c=>`<td>${esc(c)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`:`<p class="sub">No matching records in this view.</p>`;
function bars(rows){let max=Math.max(1,...rows.map(r=>r[1]||0));return rows.map(([k,n])=>`<div class="barrow"><span>${esc(k)}</span><div class="rail"><div class="fill" style="width:${Math.max(0,(n||0)/max*100)}%"></div></div><strong>${num(n)}</strong></div>`).join("")}
function spark(rows,keys){
 const colors=["#188674","#4a71b7","#bd8333"], w=550,h=156,points=rows.length;
 const max=Math.max(1,...rows.flatMap(r=>keys.map(([k])=>r[k]||0)));
 return `<svg viewBox="0 0 550 178" role="img" aria-label="Cumulative snapshot totals over time"><g fill="none" stroke="#d3dfde">${[12,76,140].map(y=>`<path d="M8 ${y} H540"/>`).join("")}</g>${keys.map(([k],j)=>`<polyline fill="none" stroke="${colors[j]}" stroke-width="3" points="${rows.map((r,i)=>`${8+i*532/Math.max(1,points-1)},${140-(r[k]||0)*128/max}`).join(" ")}"/>`).join("")}<g fill="#516779" font-size="13">${rows.map((r,i)=>`<text x="${8+i*532/Math.max(1,points-1)}" y="${h+13}" text-anchor="${i===0?"start":i===points-1?"end":"middle"}">${esc(r.date.slice(5))}</text>`).join("")}</g></svg><div class="hint">${keys.map(([,s],i)=>`<span style="color:${colors[i]}">● ${s}</span>`).join(" &nbsp; ")}</div>`;
}
function overview(data){
 let o=data.overview, rate=ratio(o.attendees,o.attendance_target), filter=selected!==null;
 const goals=[["Identified people",o.identified,o.identified_target],["Registrations",o.registrations,o.registration_target],["External visitors",o.attendees,o.attendance_target],["Marketing spend (₹)",o.spend,o.budget]];
 const signal=o.forecast!=null&&o.attendance_target!=null?(o.forecast<o.attendance_target?'<div class="warn">Forecast is '+num(o.attendance_target-o.forecast)+' visitors below the effective attendance target.</div>':'<div class="note">Forecast meets the effective attendance target.</div>'):"";
 return cards([["Verified external attendees",num(o.attendees),true],["Attendance target met",pct(rate)],["Final attendance forecast",num(o.forecast)],["Actual gap to target",num(o.attendance_target==null?null:Math.max(0,o.attendance_target-o.attendees))]])+signal+
 `<div class="split">${panel("Identified attendance funnel","Unique external people at each stage. Walk-ins can enter at admission.",bars([["Identified",o.identified],["Registered",o.registrations],["Confirmed",o.confirmed],["Admitted",o.attendees]]))}${panel("Funnel over time","Daily end-of-day totals over the last seven days.",spark(data.trend,[["identified","Identified"],["registrations","Registered"],["attendees","Admitted"]]))}</div>`+
 panel("Acquisition and spend","Reported reach is additive across campaign-day reports. The same person may appear more than once.",cards([["Reported reach",num(o.reach)],["Impressions",num(o.impressions)],["Clicks",num(o.clicks)],["Sessions",num(o.sessions)],["Form starts",num(o.registration_starts)],["Engaged external people",num(o.engaged_people)],["Net expenditure",money(o.spend)],["Approved budget left",money(o.remaining_budget)],["Cost per registrant",money(o.cost_per_registration)],["Cost per attendee",money(o.cost_per_attendee)]]))+
 panel("Target versus actual",filter?"Filtered cohorts. Missing source allocations are shown as a dash.":"Targets come from the plan in force at this snapshot.",table(["Metric","Actual","Target / limit","Progress"],goals.map(([k,v,t])=>[k,num(v),num(t),pct(ratio(v,t))])))+
 panel("Registration quality","Show-up counts registered people with a qualifying admission. Visitors without an eligible registration are tracked separately.",cards([["Registration submissions",num(o.submissions)],["Unique registered people",num(o.registrations)],["Currently confirmed people",num(o.confirmed)],["Confirmed submissions",num(o.confirmed_registrations)],["Cancelled submissions",num(o.cancellations)],["Registered show-up",pct(o.attendance_rate)],["Eligible walk-ins",num(o.walkins)]]));
}
const columns=[["spend","Spend","₹"],["reach","Reported reach"],["impressions","Impressions"],["clicks","Clicks"],["sessions","Sessions"],["identified","Identified"],["registrations","Registered"],["confirmed","Confirmed"],["attendees","Admitted"],["cost_per_registration","₹ / registrant","₹"],["cost_per_attendee","₹ / attendee","₹"],["attendance_rate","Show-up","%"],["attendance_target","Visitor target"],["forecast","Forecast"]];
function intelligence(data){
 const rs=data.campaigns, ranked=[...rs].sort((a,b)=>(a[sortKey]==null)-(b[sortKey]==null)||((sortDesc?-1:1)*((a[sortKey]||0)-(b[sortKey]||0))));
 if(!rs.some(r=>r.campaign_id===focus))focus=ranked[0]?.campaign_id||"";
 const r=rs.find(r=>r.campaign_id===focus), cp=rs.filter(r=>r.cost_per_registration!=null).sort((a,b)=>b.cost_per_registration-a.cost_per_registration);
 const changes=data.trend.slice(1).map((d,i)=>({date:d.date,net:d.spend-data.trend[i].spend}));const credits=changes.filter(d=>d.net<0);
 const ledger=panel("Recent spend postings",credits.length?"Negative daily net movement includes credits. Open the source ledger to verify the posting.":"Signed changes in cumulative expenditure over adjacent snapshots.",table(["Date (IST)","Daily net change"],changes.map(d=>[d.date,money(d.net)])));
 return panel("Campaign comparison","Sort the table and select a campaign to examine its funnel.",`<div class="row"><label>Sort by <select id="sort">${columns.map(([k,t])=>option(k,t,sortKey)).join("")}</select></label><button id="order">${sortDesc?"Highest first":"Lowest first"}</button></div>`+table(["Campaign",...columns.map(c=>c[1])],ranked.map(r=>[r.name,...columns.map(([k,t,m])=>show(r[k],m))])))+
 (r?panel("Campaign drill-down","Attributed counts describe the campaign cohort. Cross-channel influence requires an experiment.",`<select aria-label="Inspect campaign" id="focus">${rs.map(r=>option(r.campaign_id,r.name,focus)).join("")}</select><div class="split"><div>${bars([["People",r.identified],["Registered",r.registrations],["Confirmed",r.confirmed],["Admitted",r.attendees]])}</div><div><p class="sub">${esc(r.owner||"Unassigned")} ? ${esc(r.audience||"Audience unspecified")}</p><p class="sub">Click-through ${pct(r.click_rate)} · registrations per session ${pct(r.session_registration_ratio)} · net spend ${money(r.spend)}.</p><p>${esc(r.name)} has ${num(r.registrations)} attributed registrants at ${money(r.cost_per_registration)} each.</p><div id="campaignTrend"></div></div></div>`):"")+
 ledger+(cp.length?panel("Cost-efficiency watch","Investigate material differences before moving spend.",`<p>${esc(cp[0].name)} has the highest attributed cost per registrant (${money(cp[0].cost_per_registration)}). ${esc(cp.at(-1).name)} has the lowest (${money(cp.at(-1).cost_per_registration)}). Compare audience mix, spend timing and current volume.</p>`):"");
}
function inputField(k,t,v,step="any"){return `<label>${esc(t)}<input type="number" min="0" step="${step}" data-param="${esc(k)}" value="${esc(v)}"></label>`}
function simulator(){
 const labels={budget:"Total budget (₹)",capacity:"Unique two-day capacity",owned_reach:"Owned audience",target:"Attendance goal",registration_rate:"Reach → registration (0–1)",attendance_rate:"Registered show-up (0–1)",activation_lift:"Reminder lift (0–1)",overlap:"Audience overlap (0–1)",walk_ins:"Incremental walk-ins"};
 return panel("Bengaluru attendance model","Planning assumptions for a future event. Edit an input to recalculate.",`<label>Scenario <select id="preset">${Object.keys(boot.presets).map(k=>option(k,k,scenario)).join("")}</select></label><div class="forms">${Object.entries(labels).map(([k,t])=>inputField(k,t,params[k])).join("")}</div>`)+
 panel("Channel investment","Growth multiplier 1.0 uses the selected scenario’s channel response.",`<div class="scroll"><table><tr><th>Initiative</th><th>Allocation (₹)</th><th>Growth multiplier</th></tr>${boot.bets.map(b=>`<tr><td>${esc(b.name)}</td><td>${inputField("allocations."+b.key,"",params.allocations[b.key])}</td><td>${inputField("growth."+b.key,"",params.growth[b.key])}</td></tr>`).join("")}</table></div>`)+`<div id="simout" aria-live="polite">Calculating forecast…</div>`;
}
let simSeq=0;
async function recalc(){const req=++simSeq;try{let s=await api("simulate",{params});if(req!==simSeq||!$("simout"))return;
 $("simout").innerHTML=cards([["Forecast attendees",num(s.attendees),true],["Unique registrations",num(s.registrations)],["Incremental attendees",num(s.incremental)],["Cost per attendee",money(s.cost_per_attendee)],["Capacity utilization",pct(s.capacity_utilization)],["Gap to goal",num(s.gap)],["Unallocated",money(s.remaining)]])+ (s.overflow?`<div class="warn">${num(s.overflow)} attendees above capped two-day inventory.</div>`:"");}catch(e){if(req===simSeq&&$("simout"))$("simout").innerHTML=`<div class="err">${esc(e.message)}</div>`}}
const fields={campaigns:["name","description","owner","budget","target","start","deadline","status"],activity:["campaign_id","date","spend","impressions","reach","clicks","sessions","description"],tasks:["title","description","campaign_id","owner","priority","status","deadline","insight","impact"],experiments:["hypothesis","campaign_id","metric","control","treatment","sample","threshold","start","deadline","results","decision","next_action","simulated"]};
const fieldName={campaign_id:"Campaign",description:"Description",metric:"Primary outcome metric",control:"Control group",treatment:"Treatment group",sample:"Minimum sample / window",threshold:"Success threshold",next_action:"Next action",simulated:"Result provenance",insight:"Supporting insight",impact:"Expected impact",target:"Visitor target",budget:"Planned budget (₹)",spend:"Net spend adjustment (₹)",start:"Start date",date:"Activity date"};
const labels=k=>fieldName[k]||k[0].toUpperCase()+k.slice(1);
const choices={priority:["Medium","High","Low"],decision:["Insufficient Data","Scale","Change","Stop"],tasks:["Open","In progress","Done"],campaigns:["Planned","Active","Paused","Complete"]};
function form(kind,record){
 const controls=fields[kind].map(k=>{
 let v=record?.[k]??"", inner;
 if(k==="campaign_id")inner=`<select name="${k}">${option("",kind==="tasks"?"Unassigned":"Choose a campaign",v)}${Object.entries(boot.catalog).map(([id,n])=>option(id,n,v)).join("")}</select>`;
 else if(k==="simulated")inner=`<select name="${k}">${option("1","Simulated",v===0?"0":"1")}${option("0","Observed",v===0?"0":"1")}</select>`;
 else if(k==="status"||choices[k]){let opts=k==="status"?choices[kind]:choices[k];inner=`<select name="${k}">${opts.map(a=>option(a,a,v)).join("")}</select>`}
 else if(["date","start","deadline"].includes(k))inner=`<input type="date" name="${k}" required value="${esc(v||$("date").value)}">`;
 else if(["budget","target","spend","reach","impressions","clicks","sessions"].includes(k))inner=`<input type="number" ${k==="spend"?"":'min="0"'} step="${["spend","budget"].includes(k)?"0.01":"1"}" name="${k}" value="${esc(v||0)}">`;
 else inner=`<input name="${k}" maxlength="3000" value="${esc(v)}" ${["title","name","owner","hypothesis","metric","control","treatment","sample","threshold"].includes(k)?"required":""}>`;
 return `<label>${esc(labels(k))}${inner}</label>`;
 }).join("");
 return `<form id="recordform"><div class="forms">${controls}</div><button class="primary" type="submit">${record?"Save changes":"Save record"}</button> ${record?'<button type="button" id="cancelEdit">Cancel edit</button>':""}</form>`;
}
function records(all,kind){
 const names={campaigns:"Campaign plans",activity:"Sandbox performance entries",tasks:"Execution tasks",experiments:"Experiment register"};
 const date=$("date").value;
 let rows=all[kind]; if(recordStatus&&kind==="tasks")rows=rows.filter(r=>r.status===recordStatus);
 const head=kind==="campaigns"?["name","owner","budget","target","start","deadline","status"]:kind==="tasks"?["title","campaign_id","owner","priority","status","deadline","insight","impact"]:kind==="experiments"?["hypothesis","campaign_id","metric","threshold","results","decision","next_action","simulated"]:fields.activity;
 let record=all[kind].find(r=>r.id===editing);
 const source=kind==="campaigns"?boot.source_campaigns.filter(r=>r.campaign_id!=="unattributed"&&!all.campaigns.some(c=>c.id===r.campaign_id)):[];
 const origin=source.find(r=>r.campaign_id===editing);
 if(!record&&origin)record={name:origin.name,description:origin.objective,owner:origin.owner,start:origin.start,deadline:origin.deadline,status:"Active",target:0,budget:0};
 const others=page===3?["campaigns","activity"]:["tasks","experiments"];
 const summary=kind==="tasks"?cards([["Open tasks",num(all.tasks.filter(r=>r.status!=="Done").length)],["Overdue at snapshot",num(all.tasks.filter(r=>r.status!=="Done"&&r.deadline<date).length)],["Due within 7 days",num(all.tasks.filter(r=>r.status!=="Done"&&r.deadline>=date&&(Date.parse(r.deadline)-Date.parse(date))/86400000<=7).length)]]):"";
 return `<div class="buttons">${others.map(k=>`<button data-kind="${k}" class="${kind===k?"primary":""}">${names[k]}</button>`).join("")}</div>`+summary+
 panel(names[kind],kind==="activity"?"Signed expenditure and traffic adjustments appear when sandbox activity is included.":kind==="experiments"?"Decisions and reported results are entered by the experiment owner.":"Operational records are saved locally across restarts.",(kind==="tasks"?`<label>Status <select id="recordstatus">${option("","All",recordStatus)}${choices.tasks.map(s=>option(s,s,recordStatus)).join("")}</select></label>`:"")+table(["ID",...head.map(labels)],rows.map(r=>[r.id,...head.map(k=>k==="campaign_id"?boot.catalog[r[k]]||r[k]:k==="simulated"?(r[k]?"Simulated":"Observed"):r[k])])) )+
 panel(record?"Edit record":"Create record",kind==="campaigns"?"Choose a source campaign to create a sandbox plan or create a new campaign. Enter its planning budget and visitor target.":"",`<label>${kind==="activity"?"":`Select record <select id="editRecord">${option("","New record",editing)}${all[kind].map(r=>option(r.id,r.title||r.name||r.hypothesis,editing)).join("")+source.map(r=>option(r.campaign_id,"Plan for "+r.name,editing)).join("")}</select>`}</label>`+form(kind,record))+
 (page===3?panel("Recent changes","Every saved record has a timestamp and audit ID.",table(["Timestamp (UTC)","Record","Action"],all.audit.slice(0,8).map(a=>[a.timestamp,a.record_id,a.action]))):"");
}
function chat(){
 const suggestions=["Which campaign has the highest cost per registration?","What is the gap to target?","Which experiments are overdue?"];
 return panel("Growth analyst",boot.provider,`<p class="sub">The analyst uses the current snapshot and campaign filter. Preview and confirm proposed tasks before they are saved.</p><div class="buttons">${suggestions.map(s=>`<button data-question="${esc(s)}">${esc(s)}</button>`).join("")}</div><div id="thread">${history.map(([role,text])=>`<div class="bubble ${role==="You"?"user":""}"><b>${esc(role)}</b>${esc(text)}</div>`).join("")}</div><form id="ask"><label for="question">Ask about performance or request an action</label><textarea class="chatbox" id="question" required maxlength="2500"></textarea><button class="primary">Ask analyst</button></form>`);
}
async function ask(q){if(!q.trim())return;
 const oldScope=JSON.stringify(context());history.push(["You",q]);$("view").innerHTML=chat();$("question").disabled=true;$("ask").querySelector("button").disabled=true;
 try{const r=await api("chat",{question:q,conversation:session});if(oldScope!==JSON.stringify(context()))return;session=r.conversation;history.push([r.mode||"Growth analyst",r.text]);}catch(e){history.push(["Query error",e.message])}if(page===5)render();
}
function method(){return panel("Counting attendance","CampusFest 2025 · 15 January – 20 April 2025 · Asia/Kolkata",table(["Measure","Definition"],[
 ["North Star","Distinct eligible external person IDs with verified and admitted check-ins through end of day."],
 ["Unique registrations","Distinct eligible external people with submissions visible at the snapshot."],
 ["Confirmed registrations","Latest eligible full-state version per registration at the cutoff. Count distinct people."],
 ["Registered show-up","Registered people who attended divided by unique registered people."],
 ["Reach","Sum of campaign-day reported reach. Cross-day and cross-campaign overlap is unknown."],
 ["Net spend","Signed marketing ledger through the cutoff, including posted credits."],
 ["Attribution","Workbook campaign assignments link identified people to their acquisition cohort. Descriptive, not causal."],
 ["Forecast","See the methodology in docs/methodology.md for forecast assumptions and limitations."],
 ["Strategy","Bengaluru is the proposed future location. Scenario inputs and capacity are planning assumptions."],
 ["Sandbox","Dated operational entries overlay the imported data only when selected. Identity-level counts come from the workbook."]
 ]))+panel("Provenance","Reproduce the analysis from files in the local project.",`<p>Original source: <strong>data/raw/Attendee Dataset.xlsx</strong>. Review the field guide, data dictionary and quality report for source keys, eligibility and duplicate handling. The separate sponsor workbook was inspected for track selection.</p>`)}
function filterBox(){
 $("ids").innerHTML=`<div class="buttons"><button id="allIds">All</button><button id="noIds">None</button></div>`+Object.entries(boot.catalog).map(([id,n])=>`<label><input type="checkbox" value="${esc(id)}" ${selected===null||selected.includes(id)?"checked":""}>${esc(n)}</label>`).join("");
 $("allIds").onclick=()=>{selected=null;filterBox();render()};$("noIds").onclick=()=>{selected=[];filterBox();render()};
 $("ids").querySelectorAll("input").forEach(e=>e.onchange=()=>{selected=[...$("ids").querySelectorAll("input:checked")].map(i=>i.value);if(selected.length===Object.keys(boot.catalog).length)selected=null;render()});
}
async function render(){
 const req=++sequence,p=page; const current=JSON.stringify(context());if(scope!==current){session=null;history=[];scope=current}
 $("title").textContent=pages[p];$("mode").textContent=p===2?"Bengaluru · planning":$("sandbox").checked?"Sandbox overlay":"Historical snapshot";
 document.querySelectorAll("nav button").forEach((b,i)=>b.setAttribute("aria-current",String(p===i)));
 $("view").innerHTML="<p class='sub'>Loading "+esc(pages[p].toLowerCase())+"…</p>";
 try{
 if(p<=1){let data=await api("snapshot");if(req!==sequence)return;lastSnapshot=data;$("view").innerHTML=p===0?overview(data):intelligence(data);
 if(p===1){$("sort").onchange=e=>{sortKey=e.target.value;render()};$("order").onclick=()=>{sortDesc=!sortDesc;render()};if($("focus")){$("focus").onchange=e=>{focus=e.target.value;render()};const row=await api("snapshot",{campaign_ids:[focus]});if(req===sequence&&$("campaignTrend"))$("campaignTrend").innerHTML=spark(row.trend,[["registrations","Registrations"]])}}
 }else if(p===2){$("view").innerHTML=simulator();$("preset").onchange=e=>{scenario=e.target.value;params=structuredClone(boot.presets[scenario]);render()};document.querySelectorAll("[data-param]").forEach(i=>i.oninput=()=>{let [k,b]=i.dataset.param.split(".");let v=i.value===""?null:Number(i.value);if(b)params[k][b]=v;else params[k]=v;recalc()});await recalc()
 }else if(p===3||p===4){let kind=tab;let all=await api("records");if(req!==sequence)return;$("view").innerHTML=records(all,kind);
 document.querySelectorAll("[data-kind]").forEach(b=>b.onclick=()=>{tab=b.dataset.kind;editing=null;render()});if($("recordstatus"))$("recordstatus").onchange=e=>{recordStatus=e.target.value;render()};
 if($("editRecord"))$("editRecord").onchange=e=>{editing=e.target.value;render()};if($("cancelEdit"))$("cancelEdit").onclick=()=>{editing=null;render()};
 $("recordform").onsubmit=async e=>{e.preventDefault();const button=e.target.querySelector("button");button.disabled=true;try{let result=await api("save",{kind,id:editing,record:Object.fromEntries(new FormData(e.target))});boot=await api("boot");filterBox();editing=null;notice("Saved "+result.id);await render()}catch(err){notice(err.message,true);button.disabled=false}};
 }else if(p===5){$("view").innerHTML=chat();$("ask").onsubmit=e=>{e.preventDefault();ask($("question").value)};document.querySelectorAll("[data-question]").forEach(b=>b.onclick=()=>ask(b.dataset.question))
 }else{$("view").innerHTML=method()}
 }catch(e){if(sequence===req)$("view").innerHTML=`<div class="err">${esc(e.message)}</div>`}
}
async function init(){document.querySelector("nav").innerHTML=pages.map((p,i)=>`<button data-page="${i}">${p}</button>`).join("");document.querySelectorAll("[data-page]").forEach(b=>b.onclick=()=>{page=Number(b.dataset.page);tab=page===3?"campaigns":"tasks";editing=null;notice("");render()});
 boot=await api("boot");params=structuredClone(boot.presets.Base);filterBox();$("date").onchange=$("sandbox").onchange=()=>{notice("");if($("sandbox").checked){$("date").removeAttribute("max")}else{$("date").max="2025-04-20";if($("date").value>"2025-04-20")$("date").value="2025-04-20"}render()};$("final").onclick=()=>{$("date").value="2025-04-20";render()};await render()}
init().catch(e=>notice(e.message,true));
})();
