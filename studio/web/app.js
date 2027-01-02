'use strict';
const $=id=>document.getElementById(id), esc=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'",'&#39;');
const main=$('main'), token=document.querySelector('meta[name=token]').content;
let owner=Number(localStorage.getItem('av-profile')),home,tick,saveTimer,messageTimer,draft,active=false;
const tags=s=>'<span class="tag">'+esc(s)+'</span>';
const fmt=s=>Math.floor(s/60)+':'+String(s%60).padStart(2,'0');
const date=t=>new Date(t*1000).toLocaleDateString(undefined,{month:'short',day:'numeric'});
function notice(s){$('status').textContent=s;$('status').hidden=false;clearTimeout(messageTimer);messageTimer=setTimeout(()=>$('status').hidden=true,6500)}
async function api(op,args={},file){
 const headers={'X-Anviksha':token};
 if(file){headers['X-Owner']=String(owner);headers['X-Name']=encodeURIComponent(file.name)}
 const res=await fetch('/api/'+op,{method:'POST',headers,body:file||JSON.stringify({owner,...args})});
 if(op==='pdf'&&res.ok)return res.blob();
 const data=await res.json();if(!res.ok)throw Error(data.error||'Reload the page and try again.');return data
}
async function work(title,fn){
 if(active)return;active=true;const busy=$('busy');busy.hidden=false;busy.querySelector('b').textContent=title;
 let start=Date.now();const clock=()=>busy.querySelector('span').textContent='Please keep this tab open · '+fmt(Math.floor((Date.now()-start)/1000));clock();const id=setInterval(clock,1000);
 try{await fn()}catch(e){notice(e.message)}finally{clearInterval(id);active=false;busy.hidden=true}
}
async function go(path){if(location.hash==='#'+path)await render();else location.hash=path}
function recent(h){return '<div class="item"><a href="#review/'+h.id+'">'+esc(h.question)+'</a><div class="row">'+tags(h.outcome)+'<small>'+date(h.created)+' · '+fmt(h.elapsed)+'</small></div></div>'}
function topic(q){return q.question.split(/\s+/).slice(0,9).join(' ')+'…'}
function saved(){return home.pending||home.draft}
function resume(){return home.pending?'review/'+home.pending:'write'}
function dashboard(){
 const count=home.docs.length,h=home.history,rev=Object.values(Object.fromEntries([...h].reverse().map(x=>[x.concept,x]))).reverse().find(x=>x.outcome!=='Independent');
 const title=saved()?(home.pending?'Finish your review':'Continue your draft'):rev?'Revisit '+rev.concept:count?'Practise from your notes':'Start with one question';
 const why=saved()?'Your first attempt and any saved edits are here.':rev?'Last time you needed support. Try recalling the idea on another question.':count?'Choose a question or generate one from your own material.':'Try a question from the SHG set or add a question of your own. Notes are optional.';
 main.innerHTML='<div class="eyebrow">UPSC Mains · GS II</div><h1>Practice desk</h1><div class="grid"><div><section class="hero"><div class="eyebrow">Recommended practice</div><h2>'+esc(title)+'</h2><p>'+esc(why)+'</p><div class="buttons"><a class="button" href="#'+(saved()?resume():'setup')+'">'+(saved()?'Resume':'Set up practice')+' →</a></div></section><section><div class="row"><h2>Recent practice</h2><a href="#progress">See all →</a></div>'+(h.slice(0,3).map(recent).join('')||'<p class="muted">Your completed answers, feedback and retry history will appear here.</p>')+'</section></div><div><section><div class="eyebrow">Personal library</div><h2>'+count+' PDF'+(count===1?'':'s')+'</h2><p>'+home.docs.reduce((a,b)=>a+b.parts,0)+' searchable passages</p><a href="#notes" class="button alt">Manage notes →</a></section><section><div class="eyebrow">Practice record</div><div class="row"><div><span class="count">'+h.length+'</span><br>Completed</div><div><span class="count">'+h.filter(x=>x.outcome==='Independent').length+'</span><br>First attempt</div></div><p class="muted">First attempt counts answers judged sufficient before a hint.</p></section></div></div>';
 home.topic=rev?.concept
}
function notes(){
 main.innerHTML='<div class="eyebrow">Personal library</div><h1>My notes</h1><p>Upload a PDF. Check scanned pages before they enter your practice material.</p><section><input type="file" id="file" aria-label="Upload PDF" accept="application/pdf,.pdf" class="file"><small>PDF only · Up to 50 MB and 600 pages · English</small></section><section><h2>Find a passage</h2><form id="search"><input id="term" placeholder="Search a concept or phrase" required aria-label="Search notes"><button class="text">Search →</button></form><div id="hits"></div></section><section><h2>Files</h2>'+ (home.docs.map(d=>'<div class="item"><b>'+esc(d.name)+'</b><p class="muted">'+d.pages+' pages · '+d.parts+' passages · '+d.pending.length+' to check</p><div class="buttons"><button class="alt mini" data-pdf="'+d.id+'">Open PDF</button>'+(d.pending.length?'<select aria-label="Page to check" id="page'+d.id+'">'+d.pending.map(n=>'<option value="'+n+'">Page '+n+'</option>').join('')+'</select><button class="mini" data-scan="'+d.id+'">Read scan</button>':'')+'<button class="text danger" data-remove="'+d.id+'">Remove</button></div><div id="check'+d.id+'"></div></div>').join('')||'No PDFs yet.')+'</section>';
 $('file').onchange=()=>{const f=$('file').files[0];if(f)work('Reading and indexing your PDF',async()=>{await api('upload',{},f);await render();notice('PDF added')})};
 $('search').onsubmit=e=>{e.preventDefault();work('Searching',async()=>{const r=await api('search',{text:$('term').value});$('hits').innerHTML='<small>'+esc(r.method)+'</small>'+(r.items.map(passage).join('')||'<p>No results.</p>')})}
}
function passage(x){return '<div class="item"><div class="row"><b>'+esc(x.name)+' · p. '+x.page+' · #'+x.id+'</b>'+(x.doc?'<button class="alt mini" data-pdf="'+x.doc+'" data-page="'+x.page+'">Open page ↗</button>':'')+'</div><small>'+esc(x.paths.join(' · '))+'</small><p class="prose">'+esc(x.body)+'</p></div>'}
function setup(){
 if(saved())return go(resume());
 main.innerHTML='<div class="narrow"><h1>Set up practice</h1><form id="setup"><section><label for="source">Question source</label><select id="source"><option value="bank">Self-help groups · 20 questions</option><option value="custom">My own question</option><option value="notes">Generate from my PDFs</option></select><div id="bank"><label for="qid">Question</label><select id="qid">'+home.questions.map((q,i)=>'<option value="'+i+'">Q'+q.id+' · '+esc(q.source.split(']')[0].replace('[',''))+' · '+q.marks+' marks · '+esc(topic(q))+'</option>').join('')+'</select></div><div id="other" hidden><div id="custom"><label for="own">Your question</label><textarea id="own" rows="4"></textarea></div><div id="fromnotes"><label for="topic">Topic to find in your notes</label><input id="topic" value="'+esc(home.topic||'')+'" placeholder="e.g. Women’s empowerment"></div><label for="marks">Question size</label><select id="marks"><option>10</option><option>15</option></select></div><label for="format">Writing format</label><select id="format"><option>Brainstorm</option><option>Full answer</option></select><p id="target" class="box"></p><p class="muted">Practice continues after the target. You can revise freely until submission. Feedback starts only when you submit.</p><button>Start practice →</button></section></form></div>';
 function update(){const src=$('source').value;$('bank').hidden=src!=='bank';$('other').hidden=src==='bank';$('custom').hidden=src!=='custom';$('fromnotes').hidden=src!=='notes';
 const q=src==='bank'?home.questions[$('qid').value]:null,marks=q?.marks||Number($('marks').value),full=$('format').value==='Full answer';
 $('target').textContent=full?'Self-timed · '+(q?.maximum_words||(marks===10?150:250))+' words':(marks===10?'2':'3')+' min · timed outline';
 return q?{...q}:{marks,maximum_words:marks===10?150:250,source:src==='custom'?'Custom':'Generated from notes'} }
 $('setup').onchange=update;update();
 $('setup').onsubmit=e=>{e.preventDefault();const q=update();q.format=$('format').value;
 work('Preparing your question',async()=>{if(!q.question)q.question=$('source').value==='custom'?$('own').value.trim():(await api('generate',{topic:$('topic').value,marks:q.marks})).question;
 if(!q.question||q.question.length>1500)throw Error('Enter a question up to 1,500 characters.');
 draft={question:q,start:Date.now(),answer:{},keywords:[]};await api('draft',{draft});go('write')})}
}
function fields(a){return ['Intro','Body','Conclusion'].map((k,i)=>'<label for="'+k+'">'+k+'</label><textarea class="answer" id="'+k+'" rows="'+(i===1?9:3)+'" placeholder="'+['Set the context','Develop the question’s demands','Return to the central question'][i]+'">'+esc(a[k])+'</textarea>').join('')}
function persist(){clearTimeout(saveTimer);if(draft)return api('draft',{draft}).catch(e=>notice('Save failed. '+e.message))}
function writer(r){
 const retry=!!r;draft=retry?(home.draft?.id===r.id?home.draft:{id:r.id,start:Date.now(),question:r.question,answer:{...r.answer},keywords:[]}):home.draft;
 if(!draft)return go('home');
 const q=draft.question,limit=(q.format==='Brainstorm'?(q.marks===10?120:180):0)/(retry?2:1);
 main.innerHTML='<div class="narrow"><div class="clock row"><span class="eyebrow">'+(retry?'Retry':esc(q.format))+' · '+q.marks+' marks</span><span class="timer" id="timer"></span></div><section><p class="question" id="question"></p><small>'+esc(q.source.split(']')[0].replace('[',''))+' · '+q.maximum_words+' words in exam</small><br><button class="text" id="highlight">Highlight selected words</button> <button id="clear" class="text">Clear</button>'+(retry?'<div class="box">'+esc(r.hint)+'</div>':'')+fields(draft.answer)+'<div class="row"><small id="words"></small><small>Autosave on</small></div><div class="buttons"><button id="submit">'+(retry?'Finish retry':'Submit for feedback')+'</button>'+(retry?'<button class="alt" data-reveal="'+r.id+'">Reveal now</button>':'<button class="text danger" id="discard">Discard draft</button>')+'</div></section></div>';
 function update(){if(!draft)return 0;let t=Math.max(0,Math.floor((Date.now()-draft.start)/1000));$('timer').textContent=limit?(t>limit?'+':'')+fmt(Math.abs(limit-t)):fmt(t);$('timer').classList.toggle('danger',limit>0&&t>limit);
 $('words').textContent=(Object.values(draft.answer).join(' ').match(/\S+/g)||[]).length+' words';return t}
 function highlight(){const txt=$('question');txt.textContent=q.question;for(const s of draft.keywords){const walker=document.createTreeWalker(txt,NodeFilter.SHOW_TEXT);let t;while(t=walker.nextNode()){const i=t.data.indexOf(s);if(i<0||t.parentNode!==txt)continue;const m=document.createElement('mark');m.textContent=s;t.splitText(i).splitText(s.length);t.nextSibling.replaceWith(m);break}}}
 highlight();$('highlight').onmousedown=e=>e.preventDefault();$('highlight').onclick=()=>{const s=getSelection().toString().trim();if(s&&q.question.includes(s)){draft.keywords.push(s);highlight();persist()}else notice('First select a phrase in the question.')};$('clear').onclick=()=>{draft.keywords=[];highlight();persist()};
 update();tick=setInterval(update,1000);
 if(retry)persist();
 main.querySelectorAll('textarea').forEach(el=>el.oninput=()=>{draft.answer[el.id]=el.value;update();clearTimeout(saveTimer);saveTimer=setTimeout(persist,350)});
 if(!retry)$('discard').onclick=async()=>{if(confirm('Discard this draft?')){clearTimeout(saveTimer);draft=null;await api('draft',{draft:null});go('home')}};
 $('submit').onclick=()=>work(retry?'Checking your revision':'Reviewing your answer and notes',async()=>{
 const elapsed=update();await persist();const v=await api(retry?'retry':'submit',{id:r?.id,question:q,answer:draft.answer,elapsed});
 draft=null;clearInterval(tick);await go('review/'+v.id)})
}
function detail(title,body){return '<details><summary>'+esc(title)+'</summary>'+body+'</details>'}
function original(a){return Object.entries(a).map(([k,v])=>'<b>'+esc(k)+'</b><p class="prose">'+esc(v||'Not attempted')+'</p>').join('')}
function review(r){
 const q=r.question,over=r.elapsed-(q.marks===10?120:180);
 let html='<div class="narrow"><div class="eyebrow">'+esc(q.format)+' · '+fmt(r.elapsed)+' elapsed'+(over>0&&q.format==='Brainstorm'?' · '+fmt(over)+' extra':'')+'</div><h1>'+(r.state==='pending'?'Try recalling it':'Your feedback')+'</h1><section><p class="question">'+esc(q.question)+'</p><div class="box">'+esc(r.strength)+'</div>';
 if(r.state==='pending'){
  html+='<h3>'+esc(r.strategy)+'</h3><p id="hint">'+esc(r.hint)+'</p><div class="buttons"><a class="button" href="#retry/'+r.id+'">'+(home.draft?.id===r.id?'Resume retry':'Try again')+'</a><button class="alt" data-reveal="'+r.id+'">Reveal full feedback</button></div></section>';
 }else{
  html+=tags(r.outcome)+'<p class="muted">Review of your original attempt · '+esc(r.concept)+'</p>';
  if(r.correction)html+='<div class="box warn"><b>Correction</b><br>'+esc(r.correction)+'</div>';
  html+='<p id="feedback">'+esc(r.feedback)+'</p>'+(r.change?'<h3>After the hint</h3><p>'+esc(r.change)+'</p>':'')+(r.cue&&!r.sufficient?'<div class="box">Remember · '+esc(r.cue)+'</div>':'')+'</section>';
  const used=r.evidence.filter(e=>e.used),rest=r.evidence.filter(e=>!e.used);
  if(used.length)html+='<section><h2>From your notes</h2>'+used.map(passage).join('')+'</section>';
  else html+='<p class="muted">No specific note was cited. Treat outside factual suggestions as unverified.</p>';
  html+=detail('Seven-part review',Object.entries(r.review).map(([k,v])=>'<div class="item"><b>'+esc(k)+'</b><p>'+esc(v)+'</p></div>').join('')+'<h3>Answer potential</h3>'+esc(r.potential)+(r.original?'<p>Original insight · '+esc(r.original)+'</p>':''));
  html+=detail('Question demands and practice history','<b>Explicit</b><p>'+esc(r.demand.explicit)+'</p><b>Implicit</b><p>'+esc(r.demand.implicit)+'</p><b>'+esc(r.strategy)+' · '+esc(r.skill)+'</b><p>'+esc(r.hint)+'</p>'+ (r.prior.map(recent).join('')||'No matching completed practice yet.'));
  html+=detail('Retrieval and model details','<p>'+esc(r.model)+' · '+r.seconds+' seconds · '+esc(r.search)+' · '+r.evidence.reduce((n,e)=>n+e.tokens,0)+' evidence units</p><p>'+r.usage.reduce((n,u)=>n+(u.prompt_tokens||0)+(u.completion_tokens||0),0)+' evaluation tokens</p><small>Each passage shows which search found it. Note references are model suggestions. Check the original page before relying on a correction.</small><h3>Other retrieved passages</h3>'+rest.map(passage).join(''));
 }
 html+=detail('Original attempt',original(r.answer))+(r.retry?detail('Your retry',original(r.retry)):'')+'<div class="buttons"><a href="#home">← Practice desk</a></div></div>';main.innerHTML=html
}
function progress(){
 const h=home.history,concepts=new Map();for(const a of h){if(!concepts.has(a.concept))concepts.set(a.concept,[]);concepts.get(a.concept).push(a)}
 main.innerHTML='<h1>Progress</h1><p>Each entry reflects one answer. A single miss is a reason to check again.</p><div class="grid equal"><section><h2>Concepts</h2>'+([...concepts].map(([k,items])=>'<div class="item"><b>'+esc(k)+'</b><p>'+esc(items[0].skill)+' · '+items.length+' attempts</p>'+tags(items[0].outcome)+'<p class="muted">'+esc(items[0].cue)+'</p></div>').join('')||'Complete a question to start your record.')+'</section><section><h2>Practice history</h2>'+h.map(recent).join('')+'</section></div>'
}
function settings(){main.innerHTML='<div class="narrow"><h1>Profile settings</h1><section><h2>New local profile</h2><p>Use separate profiles for testing. Anyone with access to this app can switch profiles.</p><form id="create"><input required id="name" aria-label="New profile name" maxlength="50"><div class="buttons"><button>Create profile</button></div></form></section><section><h2>'+esc(home.profiles.find(p=>p.id===owner).name)+'</h2><p>Reset clears practice and keeps PDFs. Delete also removes all notes and searchable text.</p><div class="buttons"><button class="alt" data-control="reset">Reset practice</button><button class="danger alt" data-control="delete">Delete profile</button></div></section></div>';
 $('create').onsubmit=e=>{e.preventDefault();work('Creating profile',async()=>{owner=(await api('create',{name:$('name').value})).id;go('home')})}}
async function render(){
 clearInterval(tick);if(draft){await persist();draft=null}
 const [path,id]=location.hash.slice(1).split('/');home=await api('home');owner=home.owner;localStorage.setItem('av-profile',owner);
 $('profile').innerHTML=home.profiles.map(p=>'<option value="'+p.id+'">'+esc(p.name)+'</option>').join('')+'<option value="new">+ New profile</option>';$('profile').value=owner;
 $('engine').textContent=home.model.startsWith('Local')?home.model+' · On this Mac':'Cloud evaluation · '+home.model+' · Selected passages sent to OpenAI';
 document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('active',a.hash==='#'+(['notes','progress'].includes(path)?path:'home')));
 if(path==='write'&&home.pending)return go('review/'+home.pending);
 if(path==='retry'||path==='review'){const r=await api('review',{id});if(path==='retry'&&r.state==='pending')writer(r);else review(r)}
 else if(path==='write')writer();
 else if(path==='setup')setup();
 else if(path==='notes')notes();
 else if(path==='progress')progress();
 else if(path==='settings')settings();
 else dashboard();
 window.scrollTo(0,0)
}
$('profile').onchange=async e=>{if(draft){clearInterval(tick);await persist();draft=null}if(e.target.value==='new')go('settings');else{owner=Number(e.target.value);go('home')}};
main.onclick=e=>{
 const d=e.target.dataset;
 if(d.pdf){const tab=window.open('about:blank');api('pdf',{id:d.pdf}).then(b=>{const url=URL.createObjectURL(b);if(tab)tab.location=url+'#page='+(d.page||1);else notice('Allow this site to open PDFs in a new tab.');setTimeout(()=>URL.revokeObjectURL(url),120000)}).catch(err=>{tab?.close();notice(err.message)})}
 if(d.remove&&confirm('Remove this PDF and its passages? Prior feedback will remain.'))work('Removing file',async()=>{await api('remove',{id:d.remove});await render()});
 if(d.control&&confirm('Confirm '+d.control+' for this profile? This cannot be undone.'))work('Updating profile',async()=>{await api(d.control);go('home')});
 if(d.scan)work('Reading page locally',async()=>{const page=$('page'+d.scan).value,v=await api('scan',{id:d.scan,page});$('check'+d.scan).innerHTML='<label for="scan'+d.scan+'">Review page '+page+' · correct transcription errors only</label><textarea rows="10" id="scan'+d.scan+'">'+esc(v.text)+'</textarea><button data-confirm="'+d.scan+'" data-page="'+page+'">Confirm page</button>'});
 if(d.confirm)work('Indexing page',async()=>{await api('confirm',{id:d.confirm,page:d.page,text:$('scan'+d.confirm).value});await render()});
 if(d.reveal)work('Opening feedback',async()=>{clearTimeout(saveTimer);draft=null;await api('reveal',{id:d.reveal});await go('review/'+d.reveal)})
};
window.addEventListener('hashchange',()=>render().catch(e=>notice(e.message)));
window.addEventListener('pagehide',()=>{if(draft)fetch('/api/draft',{method:'POST',headers:{'X-Anviksha':token},body:JSON.stringify({owner,draft}),keepalive:true})});
render().catch(e=>notice(e.message));
