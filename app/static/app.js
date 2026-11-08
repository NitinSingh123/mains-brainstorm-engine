"use strict";
/* Single-page UI. All user-supplied text goes through esc() before touching innerHTML. */

const $ = (s, r = document) => r.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const main = $("#main");
let user = null;
let status = null;
let timerHandle = null;

const store = {
  get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* storage unavailable: fine */ } },
};

async function api(path, body) {
  const opt = body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
  let res;
  try { res = await fetch(path, opt); } catch (e) { throw new Error("Can't reach the local server. Is run.py still running?"); }
  let data = {};
  try { data = await res.json(); } catch (e) { /* non-JSON error */ }
  if (!res.ok) throw new Error(data.error || `Server error (${res.status})`);
  return data;
}

function stopTimer() { if (timerHandle) { clearInterval(timerHandle); timerHandle = null; } }
const BOXES = ["intro", "body", "conclusion"];
const BOX_LABEL = { intro: "Intro", body: "Body", conclusion: "Conclusion" };
const mmss = (n) => `${Math.floor(n / 60)}:${String(n % 60).padStart(2, "0")}`;
const words = (t) => (String(t).match(/[A-Za-z0-9\u0900-\u097F][A-Za-z0-9\u0900-\u097F'’-]*/g) || []).length;
/* A running (count-up) clock from timestamps, never from counting ticks, so a locked screen can't drift it. */
function runClock(target, onTick) {
  const t0 = Date.now();
  const tick = () => {
    const el = Math.floor((Date.now() - t0) / 1000);
    const c = $("#tm"); if (!c) return;
    c.textContent = mmss(el);
    c.classList.toggle("warn", el >= target && el < target + 30);
    c.classList.toggle("low", el >= target + 30);
    const br = $("#br"); if (br) br.style.width = `${Math.min(100, (el / target) * 100)}%`;
    if (onTick) onTick(el);
  };
  stopTimer(); tick(); timerHandle = setInterval(tick, 500);
  return { elapsed: () => Math.floor((Date.now() - t0) / 1000) };
}
function b64(buf) { let bin = ""; const u = new Uint8Array(buf); for (let i = 0; i < u.length; i += 0x8000) bin += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000)); return btoa(bin); }
function readFile(file, asText) { return new Promise((res, rej) => { const r = new FileReader(); r.onerror = () => rej(new Error("Couldn't read that file.")); r.onload = () => res(r.result); asText ? r.readAsText(file) : r.readAsArrayBuffer(file); }); }
function fmt(secs) { const m = Math.floor(Math.abs(secs) / 60), s = Math.abs(secs) % 60; return `${secs < 0 ? "+" : ""}${m}:${String(s).padStart(2, "0")}`; }
function showError(el, msg) { el.innerHTML = msg ? `<div class="err">${esc(msg)}</div>` : ""; }

/* ---------- boot / navigation ---------- */
async function boot() {
  try { status = await api("/api/status"); } catch (e) { main.innerHTML = `<div class="card err">${esc(e.message)}</div>`; return; }
  const b = $("#banner");
  b.hidden = false;
  if (status.map_errors.length) {
    b.className = "banner err";
    b.textContent = "Some question maps failed to load: " + status.map_errors.join(" | ");
  } else if (status.live) {
    b.className = "banner live";
    b.textContent = `Live evaluation · model ${status.model} · ${status.questions} question map(s) loaded`;
  } else {
    b.className = "banner";
    b.textContent = "DEMO mode: no API key, so feedback uses simple keyword matching (not real evaluation). It lets you test the flow and screens at no cost.";
  }
  const saved = store.get("mains_user");
  if (saved) { try { user = JSON.parse(saved); } catch (e) { user = null; } }
  user ? go("practice") : loginView();
}

document.addEventListener("click", (e) => {
  const t = e.target.closest("nav button");
  if (t) go(t.dataset.view);
});

function go(view) {
  stopTimer();
  $("#nav").hidden = false;
  $("#who").innerHTML = `${esc(user.name)} · <button class="link" id="switch">switch</button>`;
  $("#switch").onclick = () => { store.set("mains_user", ""); user = null; $("#nav").hidden = true; $("#who").textContent = ""; loginView(); };
  document.querySelectorAll("nav button").forEach((b) => b.classList.toggle("on", b.dataset.view === view));
  ({ practice: practiceView, syllabus: syllabusView, knowledge: knowledgeView, profile: profileView }[view])();
}

function loginView() {
  main.innerHTML = `
    <h1>Welcome</h1>
    <p class="sub">A coach for the first two minutes of a Mains answer: thinking, not writing. Everything stays on this computer.</p>
    <div class="card">
      <label for="nm">Your name</label>
      <input type="text" id="nm" maxlength="60" autofocus placeholder="e.g. Nitin">
      <div id="le"></div>
      <p><button class="primary" id="go">Start</button></p>
    </div>`;
  const submit = async () => {
    try { user = await api("/api/login", { name: $("#nm").value }); store.set("mains_user", JSON.stringify(user)); go("knowledge"); }
    catch (e) { showError($("#le"), e.message); }
  };
  $("#go").onclick = submit;
  $("#nm").onkeydown = (e) => { if (e.key === "Enter") submit(); };
}

/* ---------- knowledge inputs ---------- */
async function knowledgeView() {
  main.innerHTML = `<p class="empty">Loading…</p>`;
  let k;
  try { k = await api(`/api/knowledge?user_id=${user.id}`); } catch (e) { main.innerHTML = `<div class="card err">${esc(e.message)}</div>`; return; }
  const seg = (path, level) => ["no", "vaguely", "well"].map((l) =>
    `<button data-topic="${esc(path)}" data-level="${l}" class="${level === l ? "on" : ""}">${l === "no" ? "Not yet" : l === "vaguely" ? "Vaguely" : "Well"}</button>`).join("");
  const bar = (c) => { const t = Math.max(1, c.no_evidence + c.studied + c.recalled + c.applied);
    return `<span class="mini" title="not seen ${c.no_evidence} · studied ${c.studied} · recalled ${c.recalled} · applied ${c.applied}">` +
      ["no_evidence", "studied", "recalled", "applied"].map((s, i) => `<i class="c-${["no", "studied", "recalled", "applied"][i]}" style="width:${(c[s] / t) * 100}%"></i>`).join("") + `</span>`; };

  main.innerHTML = `
    <h1>What do you already know?</h1>
    <p class="sub">This builds your personal knowledge map. Hints get more useful when the app knows what you have studied. Your notes are used to <em>point you back</em> to your own material, never to hand you answers.</p>

    <h2>1. How well have you studied each topic?</h2>
    <div class="card">
      ${k.topics.length ? k.topics.map((t) => `
        <div class="tree-row" style="padding-left:${t.depth * 22}px">
          <div style="min-width:190px"><b>${esc(t.name)}</b> <span class="meta">${t.concepts} concepts · ${t.questions} question(s)</span></div>
          <div class="seg">${seg(t.path, t.level)}</div>
          ${bar(t.counts)}
        </div>`).join("") : `<p class="empty">No question maps loaded yet.</p>`}
      <p class="meta">Bar: grey = no evidence yet · yellow = studied · light green = recalled by you · dark green = applied.</p>
    </div>

    <h2>2. Add your notes</h2>
    <div class="card">
      <label for="nf">Upload a file (.txt, .md, .docx, or a text .pdf)</label>
      <input type="file" id="nf" accept=".txt,.md,.markdown,.docx,.pdf" multiple>
      <div id="nfe"></div>
      <p class="meta">Or paste text:</p>
      <label for="nt">Title</label>
      <input type="text" id="nt" placeholder="e.g. Polity: Governor and Centre-State relations" maxlength="120">
      <label for="nb">Paste your notes (use # headings so hints can point to a section)</label>
      <textarea id="nb" placeholder="# Governor&#10;Art 153 ...&#10;# Article 356 ..."></textarea>
      <div id="ne"></div>
      <p><button class="primary" id="addnote">Save note</button></p>
      <p class="meta">Only used by this app on this computer. Not shared. Scanned (image) PDFs can't be read yet.</p>
    </div>

    <h2>Your saved notes</h2>
    ${k.notes.length ? k.notes.map((n) => `
      <div class="card row"><div><b>${esc(n.title)}</b><div class="meta">${esc(n.preview)}…</div>
        <div class="meta">${n.chars} characters · overlaps ${n.matches_concepts} mapped concept(s)</div></div>
        <span class="spacer"></span><button class="ghost" data-del="${n.id}">Delete</button></div>`).join("") : `<p class="empty">No notes yet. Optional but helpful.</p>`}
    <p style="margin-top:24px" class="row"><button class="primary" id="gopractice">Go practise →</button><button class="ghost" id="gosyl">See syllabus coverage</button></p>`;

  main.querySelectorAll("[data-topic]").forEach((b) => b.onclick = async () => {
    try { await api("/api/topic", { user_id: user.id, topic: b.dataset.topic, level: b.dataset.level }); knowledgeView(); } catch (e) { alert(e.message); }
  });
  main.querySelectorAll("[data-del]").forEach((b) => b.onclick = async () => {
    if (!confirm("Delete this note?")) return;
    await api("/api/notes/delete", { user_id: user.id, note_id: Number(b.dataset.del) }); knowledgeView();
  });
  $("#nf").onchange = async (e) => {
    const box = $("#nfe"); const errs = [];
    for (const f of e.target.files) {
      box.innerHTML = `<p class="meta">Reading ${esc(f.name)}…</p>`;
      try { await api("/api/notes/upload", { user_id: user.id, filename: f.name, data_b64: b64(await readFile(f, false)) }); }
      catch (err) { errs.push(`${f.name}: ${err.message}`); }
    }
    if (errs.length) { showError(box, errs.join(" · ")); } else { knowledgeView(); }
  };
  $("#addnote").onclick = async () => {
    try { await api("/api/notes", { user_id: user.id, title: $("#nt").value, body: $("#nb").value }); knowledgeView(); }
    catch (e) { showError($("#ne"), e.message); }
  };
  $("#gopractice").onclick = () => go("practice");
  $("#gosyl").onclick = () => go("syllabus");
}

/* ---------- practice ---------- */
async function practiceView() {
  main.innerHTML = `<p class="empty">Loading…</p>`;
  let qs;
  try { qs = await api(`/api/questions?user_id=${user.id}`); } catch (e) { main.innerHTML = `<div class="card err">${esc(e.message)}</div>`; return; }
  if (!qs.length) { main.innerHTML = `<h1>No questions yet</h1><p class="sub">Add a question map under <code>knowledge/&lt;topic&gt;/answer-keys/</code> and restart.</p>`; return; }
  main.innerHTML = `
    <h1>Pick a question</h1>
    <p class="sub">A running clock, three boxes (Intro, Body, Conclusion), one round of feedback, then a second try. The suggested question is the one your history says you need most.</p>
    ${qs.map((q) => `
      <div class="card q-item" data-q="${esc(q.id)}">
        ${q.suggested ? `<span class="chip good">suggested</span>` : ""}${q.seen ? `<span class="chip">done before</span>` : ""}
        <span class="chip">${esc(q.paper)}</span><span class="chip">${esc(q.topic)}</span>
        ${q.marks ? `<span class="chip">${q.marks} marks · ${q.word_limit} words</span>` : ""}
        <p class="qtext">${esc(q.question)}</p>
        <div class="meta">${esc(q.source || "")}</div>
      </div>`).join("")}`;
  main.querySelectorAll(".q-item").forEach((el) => el.onclick = () => startSession(el.dataset.q));
}

async function startSession(qid) {
  let s;
  try { s = await api("/api/start", { user_id: user.id, question_id: qid }); } catch (e) { alert(e.message); return; }
  decodeStep(s);
}

function questionCard(q) {
  return `<div class="card"><span class="chip">${esc(q.paper || "")}</span>${q.marks ? `<span class="chip">${q.marks} marks · ${q.word_limit} words</span>` : ""}<p class="qtext">${esc(q.text)}</p></div>`;
}

function decodeStep(s) {
  main.innerHTML = `
    <h1>Step 1 · Decode</h1>
    <p class="sub">Read the question. In one line: what exactly is it asking you to do? Name the directive words.</p>
    ${questionCard(s.question)}
    <label for="dc">Your decode</label>
    <input type="text" id="dc" maxlength="400" autofocus placeholder="e.g. Discuss the Governor's position + examine why it's contentious">
    <p><button class="primary" id="next">Start the brainstorm — the clock starts →</button></p>
    <p class="meta">You'll get three boxes: Intro, Body, Conclusion. Target about ${mmss(s.target_secs)}. The clock never stops you; it just keeps running.</p>`;
  $("#next").onclick = () => brainstormStep(s, $("#dc").value);
  $("#dc").onkeydown = (e) => { if (e.key === "Enter") $("#next").click(); };
}

const BOX_HELP = {
  intro: ["Intro", "Keywords for how you'd open: what is the central term, and one concrete anchor."],
  body: ["Body", "Keywords, not sentences. One idea per line. Add an Article, case, committee or example wherever you can."],
  conclusion: ["Conclusion", "How you'd close: a concrete way forward, and the other side of the argument."],
};

function brainstormStep(s, decodeText) {
  const spent = { intro: 0, body: 0, conclusion: 0 }; let active = null, since = 0;
  const enter = (sec) => { leave(); active = sec; since = Date.now(); };
  const leave = () => { if (active) { spent[active] += Date.now() - since; active = null; } };
  main.innerHTML = `
    <div class="row"><h1 style="margin:0">Step 2 · Brainstorm</h1><span class="spacer"></span>
      <div class="clockwrap"><div class="timer" id="tm">0:00</div><div class="meta">target ${mmss(s.target_secs)}</div></div></div>
    <div class="bar"><i id="br" style="width:0%"></i></div>
    ${questionCard(s.question)}
    ${BOXES.map((k) => `
      <div class="card box"><div class="row"><b>${BOX_HELP[k][0]}</b><span class="spacer"></span>
        <span class="meta"><span id="w-${k}">0</span> words · <span id="t-${k}">0:00</span></span></div>
        <p class="meta" style="margin:4px 0 8px">${esc(BOX_HELP[k][1])}</p>
        <textarea id="bx-${k}" class="${k === "body" ? "big" : "short"}" data-box="${k}" ${k === "intro" ? "autofocus" : ""}></textarea></div>`).join("")}
    <div id="be"></div>
    <div class="row"><button class="primary" id="done">Done — get feedback</button><span class="meta" id="hint"></span></div>`;
  BOXES.forEach((k) => {
    const el = $(`#bx-${k}`);
    el.onfocus = () => enter(k); el.onblur = leave;
    el.oninput = () => { $(`#w-${k}`).textContent = words(el.value); };
  });
  const clock = runClock(s.target_secs, (el) => {
    BOXES.forEach((k) => { const ms = spent[k] + (active === k ? Date.now() - since : 0); const t = $(`#t-${k}`); if (t) t.textContent = mmss(Math.round(ms / 1000)); });
    const h = $("#hint"); if (h && el >= s.target_secs) h.textContent = "Past your target. Finish the thought you're on, then submit.";
  });
  $("#done").onclick = async () => {
    leave();
    const sections = Object.fromEntries(BOXES.map((k) => [k, $(`#bx-${k}`).value]));
    const total = clock.elapsed();
    const timing = { total, ...Object.fromEntries(BOXES.map((k) => [k, Math.round(spent[k] / 1000)])) };
    stopTimer(); $("#done").disabled = true; $("#done").textContent = "Analysing your brainstorm…";
    try { const r = await api("/api/attempt1", { session_id: s.session_id, decode_text: decodeText, sections, elapsed: total, timing }); feedbackStep(s, sections, r); }
    catch (e) { showError($("#be"), e.message); $("#done").disabled = false; $("#done").textContent = "Done — get feedback"; }
  };
}

function checkRow(it) {
  if (it.met) return `<div class="ok"><b>✓ ${esc(it.label)}</b>${it.quote ? `<br><span class="quote">“${esc(it.quote)}”</span>` : ""}</div>`;
  const cls = it.tier === "core" ? "bad" : it.tier === "strong" ? "warn" : "";
  return `<div class="miss"><span class="chip ${cls}">${it.tier === "bonus" ? "optional" : esc(it.tier)}</span><b>${esc(it.label)}</b>
    <div>${esc(it.message)}</div><div class="meta">Try: ${esc(it.how)}</div>
    ${it.repeat ? `<div class="habit">${esc(it.repeat)}</div>` : ""}${it.shape ? `<div class="meta">A shape that works: ${esc(it.shape)}</div>` : ""}</div>`;
}

function feedbackStep(s, sections, r) {
  const f = r.feedback, rv = r.review;
  if (!r.can_continue) {
    main.innerHTML = `<h1>Let's reset</h1>${questionCard(s.question)}
      <div class="flag">${esc(f.decode_comment)}</div><p>${esc(f.your_turn)}</p>
      <p><button class="primary" id="again">Try this question again</button></p>`;
    $("#again").onclick = () => startSession(s.question.id);
    return;
  }
  const tm = rv.time;
  const mine = (k) => sections[k].trim() ? `<details><summary>Show what I wrote</summary><pre style="white-space:pre-wrap">${esc(sections[k])}</pre></details>` : "";
  const itemsBox = (k) => `<div class="card"><div class="row"><h3 style="margin:0">${esc(rv[k].label)}</h3><span class="spacer"></span><span class="meta">${rv[k].words} words</span></div>
      <p>${esc(rv[k].summary)}</p>${rv[k].items.map(checkRow).join("")}${mine(k)}</div>`;
  const body = rv.body;
  main.innerHTML = `
    <div class="row"><h1 style="margin:0">Step 3 · Feedback</h1><span class="spacer"></span>
      <div class="clockwrap"><div class="timer" id="tm">0:00</div><div class="meta">add time</div></div></div>
    <div class="bar"><i id="br" style="width:0%"></i></div>
    ${f.decode_comment ? `<div class="flag"><b>Decode:</b> ${esc(f.decode_comment)}</div>` : ""}
    ${tm.notes.length ? `<div class="card"><h3 style="margin:0 0 6px">Time</h3>${tm.notes.map((n) => `<p style="margin:4px 0">${esc(n)}</p>`).join("")}
      <div class="meta">Intro ${mmss(tm.per_box.intro)} · Body ${mmss(tm.per_box.body)} · Conclusion ${mmss(tm.per_box.conclusion)}</div></div>` : ""}
    ${itemsBox("intro")}
    <div class="card"><div class="row"><h3 style="margin:0">Body</h3><span class="spacer"></span><span class="meta">${body.words} words</span></div>
      <p>${esc(body.summary)}</p>
      ${body.balance ? `<div class="flag">${esc(body.balance)}</div>` : ""}
      ${body.got_right.length ? `<h4>What you got right</h4>${body.got_right.map((g) => `<div class="ok"><span class="quote">“${esc(g.text)}”</span><br>${esc(g.note)}</div>`).join("")}` : ""}
      ${body.gaps.length ? `<h4>Look again</h4>${body.gaps.map((g) => `<div class="hint"><div class="lv">hint level ${g.level}</div>${esc(g.hint)}</div>`).join("")}`
        : (body.empty ? "" : `<div class="ok">No core gaps found against the reference map. Nice.</div>`)}
      ${body.sharpen.length ? `<h4>Make these sharper</h4>${body.sharpen.map((x) => `<div class="hint"><span class="quote">“${esc(x.text)}”</span><br>${esc(x.question)}</div>`).join("")}` : ""}
      ${body.fact_checks.length ? `<h4>Check these facts</h4>${body.fact_checks.map((x) => `<div class="flag">${esc(x.note)}</div>`).join("")}` : ""}
      ${mine("body")}</div>
    ${itemsBox("conclusion")}
    <h3>Your turn</h3><p>${esc(f.your_turn)}</p>
    ${BOXES.map((k) => `<label for="ad-${k}">Add to ${BOX_LABEL[k]}</label><textarea id="ad-${k}" class="short" placeholder="New points only."></textarea>`).join("")}
    <div id="ae"></div>
    <p class="row"><button class="primary" id="fin">Submit attempt 2</button><button class="link" id="skip">Skip: reveal the full map</button></p>`;
  const clock = runClock(90);
  const finish = async (skip) => {
    const added = Object.fromEntries(BOXES.map((k) => [k, skip ? "" : $(`#ad-${k}`).value]));
    const elapsed = clock.elapsed();
    stopTimer(); $("#fin").disabled = true; $("#fin").textContent = "Scoring…";
    try { resultStep(s, await api("/api/attempt2", { session_id: s.session_id, added, elapsed, timing: { total: elapsed } })); }
    catch (e) { showError($("#ae"), e.message); $("#fin").disabled = false; $("#fin").textContent = "Submit attempt 2"; }
  };
  $("#fin").onclick = () => finish(false);
  $("#skip").onclick = () => finish(true);
}

const KIND = {
  independent: ["good", "Found it yourself"], independent_unmapped: ["good", "Relevant, and not in the map. Flagged for review"],
  hinted: ["warn", "Found with a hint"], parroted: ["bad", "Repeats the hint's words"], not_relevant: ["bad", "Not relevant to this question"], other: ["", "Other"],
};

function resultStep(s, r) {
  const names = r.names, keys = Object.keys(names);
  const diff = (k) => { const d = r.after.scores[k] - r.before.scores[k]; return d > 0 ? `<span class="up">▲ ${d}</span>` : d < 0 ? `<span class="down">▼ ${-d}</span>` : `<span class="meta">–</span>`; };
  const boxCard = (k) => { const x = r.boxes[k];
    return `<div class="card"><b>${esc(x.label)}</b>
      ${x.fixed.map((l) => `<div class="ok">✓ Fixed after feedback: ${esc(l)}</div>`).join("")}
      ${x.still_missing.map((m) => `<div class="miss"><span class="chip ${m.tier === "core" ? "bad" : "warn"}">${esc(m.tier)}</span>${esc(m.label)}<div class="meta">Try: ${esc(m.how)}</div></div>`).join("")}
      ${!x.fixed.length && !x.still_missing.length ? `<div class="ok">Nothing missing.</div>` : ""}</div>`; };
  main.innerHTML = `
    <h1>Step 4 · Result</h1>
    <div class="card"><div class="row"><div><div class="meta">Attempt 1</div><b style="font-size:20px">${esc(r.before.band)}</b></div>
      <span style="font-size:22px">→</span><div><div class="meta">Attempt 2</div><b style="font-size:20px">${esc(r.after.band)}</b></div></div>
      <p class="meta">Bands are placeholders until calibrated against real attempts. Read the dimensions below, not the label.</p></div>
    <div class="card"><table><tr><th>Dimension</th><th>Before</th><th>After</th><th></th><th>Why</th></tr>
      ${keys.map((k) => `<tr><td>${esc(names[k])}</td><td class="score">${r.before.scores[k]}/3</td><td class="score">${r.after.scores[k]}/3</td><td>${diff(k)}</td><td class="meta">${esc(r.after.details[k])}</td></tr>`).join("")}</table></div>
    <h2>Intro and Conclusion, after your second go</h2>
    ${boxCard("intro")}${boxCard("conclusion")}
    <h2>What you added in attempt 2</h2>
    ${r.delta.length ? r.delta.map((d) => { const [cls, label] = KIND[d.kind] || ["", d.kind];
      return `<div class="card"><span class="chip ${cls}">${esc(label)}</span><span class="chip">${esc(BOX_LABEL[d.section] || "")}</span><span class="quote">“${esc(d.text)}”</span>${d.covers ? `<div class="meta">Covers: ${esc(d.covers)}</div>` : ""}</div>`; }).join("")
      : `<p class="empty">You didn't add anything.</p>`}
    ${r.fact_flags.length ? `<div class="flag">Facts to double-check: ${r.fact_flags.map((f) => esc(f.anchor)).join(", ")}.</div>` : ""}
    <h2>${r.reveal.length ? "What the reference map had that you didn't reach" : "Nothing missing"}</h2>
    ${r.reveal.length ? `<p class="sub">Read the trigger words first, and ask why they should have led you here.</p>` : `<p class="sub">You covered every core and strong dimension in the map.</p>`}
    ${r.reveal.map((g) => `<div class="card"><span class="chip ${g.tier === "core" ? "bad" : "warn"}">${esc(g.tier)}</span><b>${esc(g.label)}</b>
      <p class="meta">${esc(g.why)}</p>
      ${g.evidence.map((e) => `<div class="ev">• ${esc(e.text)}<span class="v chip ${e.verified ? "good" : "warn"}">${e.verified ? "verified" : "unverified"}</span></div>`).join("")}</div>`).join("")}
    ${r.self_report.length ? `<h2>One quick check</h2><div class="card"><p>For each idea you missed: had you seen it before?</p>
      ${r.self_report.map((x) => `<div class="row" style="margin:8px 0"><div style="flex:1">${esc(x.label)}</div>
        <div class="seg" data-dim="${esc(x.dimension_id)}">${["yes", "vaguely", "no"].map((v) => `<button data-v="${v}">${v === "yes" ? "Yes" : v === "vaguely" ? "Vaguely" : "No"}</button>`).join("")}</div></div>`).join("")}
      <p class="meta">This separates "never studied it" from "studied it and forgot it", which need different fixes.</p></div>` : ""}
    <p class="row"><button class="primary" id="save">Save and finish</button></p>`;
  const answers = {};
  main.querySelectorAll(".seg[data-dim]").forEach((seg) => seg.querySelectorAll("button").forEach((b) => b.onclick = () => {
    answers[seg.dataset.dim] = b.dataset.v; seg.querySelectorAll("button").forEach((x) => x.classList.toggle("on", x === b)); }));
  $("#save").onclick = async () => {
    try { if (Object.keys(answers).length) await api("/api/self_report", { session_id: s.session_id, answers }); } catch (e) { /* non-critical */ }
    go("profile");
  };
}

/* ---------- syllabus coverage ---------- */
async function syllabusView() {
  main.innerHTML = `<p class="empty">Loading…</p>`;
  let c;
  try { c = await api(`/api/coverage?user_id=${user.id}`); } catch (e) { main.innerHTML = `<div class="card err">${esc(e.message)}</div>`; return; }
  const NS = { none: ["bad", "not in your notes"], thin: ["warn", "thin in your notes"], covered: ["good", "in your notes"] };
  main.innerHTML = `
    <h1>Syllabus coverage</h1>
    <p class="sub">Your notes and the PYQs, laid against the syllabus. This is word matching, so treat it as a pointer to where to look, not a verdict on your notes.</p>
    <div class="card"><b>Add PYQs</b>
      <p class="meta">One question per line. Format: <code>2019 | 15 | Question text</code> (year and marks optional), or a CSV with a <code>question</code> column. Paste, or load a .csv / .txt file.</p>
      <textarea id="pq" class="short" placeholder="2019 | 15 | Discuss ..."></textarea>
      <div class="row"><input type="file" id="pqf" accept=".csv,.txt"><button class="primary" id="pqadd">Add PYQs</button></div><div id="pqe"></div></div>
    ${c.clusters.map((cl) => cl.error ? `<div class="card err">${esc(cl.error)}</div>` : `
      <h2>${esc(cl.exam)} · ${esc(cl.paper)} · ${esc(cl.cluster)}</h2>
      <div class="grid"><div class="stat"><b>${cl.pyq_total}</b>PYQs loaded</div><div class="stat"><b>${cl.pyq_with_map}</b>ready to practise</div>
        <div class="stat"><b>${cl.notes_count}</b>notes</div><div class="stat"><b>${cl.untagged.length}</b>not matched to a topic</div></div>
      ${Object.keys(cl.directives).length ? `<p class="meta" style="margin-top:12px">Directive words in these PYQs: ${Object.entries(cl.directives).map(([k, v]) => `${esc(k)} (${v})`).join(", ")}.</p>` : ""}
      ${cl.overall_missing_terms.length ? `<div class="flag"><b>Keeps recurring in the PYQs, never appears in your notes:</b> ${cl.overall_missing_terms.map(esc).join(", ")}</div>` : ""}
      ${cl.pyq_total === 0 ? `<p class="empty">No PYQs yet. Add them above and the topic cards will fill in.</p>` : ""}
      ${cl.topics.map((t) => { const [ncls, nlabel] = NS[t.notes.status]; return `
        <div class="card"><div class="row"><b>${esc(t.name)}</b><span class="spacer"></span>
          <span class="chip ${ncls}">${nlabel}</span><span class="chip">${t.pyq_count} PYQ${t.pyq_count === 1 ? "" : "s"}</span>${t.practised ? `<span class="chip good">practised ${t.practised}×</span>` : ""}</div>
          <p class="meta" style="margin:4px 0">UPSC syllabus: “${esc(t.line)}”</p>
          ${t.years.length ? `<div class="meta">Asked in: ${t.years.join(", ")}</div>` : ""}
          ${t.missing_terms.length ? `<div class="flag" style="margin-top:8px">Recurs in these PYQs, but not in your notes: ${t.missing_terms.map(esc).join(", ")}</div>` : ""}
          ${t.notes.keywords_found.length ? `<div class="meta">Syllabus words your notes already use: ${t.notes.keywords_found.map(esc).join(", ")}</div>` : ""}
          ${t.questions.length ? `<details><summary>${t.questions.length} PYQ(s)</summary>${t.questions.map((q) => `
            <div class="pyq"><span class="chip">${q.year || "year ?"}${q.marks ? ` · ${q.marks}m` : ""}</span>${q.source === "yours" ? `<span class="chip">yours</span>` : ""}
              ${esc(q.text)}
              <div class="row">${q.map_id ? `<button class="ghost" data-prac="${esc(q.map_id)}">Practise</button>` : `<span class="meta">no practice map yet</span>`}
              ${q.uid ? `<button class="link" data-rmq="${q.uid}">remove</button>` : ""}</div></div>`).join("")}</details>` : ""}
        </div>`; }).join("")}
      ${cl.untagged.length ? `<h3>Not matched to any topic</h3>${cl.untagged.map((q) => `<div class="card pyq">${esc(q.text)}</div>`).join("")}` : ""}`).join("")}`;
  $("#pqf").onchange = async (e) => { const f = e.target.files[0]; if (f) $("#pq").value = await readFile(f, true); };
  $("#pqadd").onclick = async () => {
    try { const r = await api("/api/pyqs", { user_id: user.id, text: $("#pq").value }); await syllabusView(); alert(`Added ${r.added} of ${r.found} question(s)${r.added < r.found ? " (the rest were already there)" : ""}.`); }
    catch (e) { showError($("#pqe"), e.message); }
  };
  main.querySelectorAll("[data-prac]").forEach((b) => b.onclick = () => startSession(b.dataset.prac));
  main.querySelectorAll("[data-rmq]").forEach((b) => b.onclick = async () => { await api("/api/pyqs/delete", { user_id: user.id, pyq_id: Number(b.dataset.rmq) }); syllabusView(); });
}

/* ---------- profile ---------- */
async function profileView() {
  main.innerHTML = `<p class="empty">Loading…</p>`;
  let p;
  try { p = await api(`/api/profile?user_id=${user.id}`); } catch (e) { main.innerHTML = `<div class="card err">${esc(e.message)}</div>`; return; }
  const stateChip = { no_evidence: ["bad", "not recalled yet"], studied: ["warn", "studied"], recalled: ["good", "recalled"], applied: ["good", "applied"] };
  const u = p.usage;
  main.innerHTML = `
    <h1>My profile</h1>
    <p class="sub">Built only from what you've actually done. It lists concepts you've already seen revealed, so it never spoils questions you haven't tried.</p>
    <div class="grid"><div class="stat"><b>${p.sessions_done}</b>sessions</div><div class="stat"><b>${p.dimensions.length}</b>concepts tracked</div>
      <div class="stat"><b>${p.dimensions.filter((d) => d.state === "recalled" || d.state === "applied").length}</b>recalled</div>
      <div class="stat"><b>${u.live_calls}</b>live AI calls</div></div>
    <h2>Writing habits (Intro and Conclusion)</h2>
    ${p.habits.length ? `<div class="card"><table><tr><th>Habit</th><th>Missed</th><th>Met</th><th>Last 3</th><th></th></tr>
      ${p.habits.map((h) => `<tr><td>${esc(h.label)}</td><td>${h.missed}</td><td>${h.met}</td><td>${h.recent.map((x) => (x ? "●" : "○")).join(" ")}</td>
        <td><span class="chip ${h.status === "habit" ? "bad" : h.status === "improving" ? "good" : ""}">${h.status === "habit" ? "recurring miss" : h.status === "improving" ? "improving" : "ok"}</span></td></tr>`).join("")}</table>
      <p class="meta">● = met on the first attempt, ○ = missed. A recurring miss gets a more concrete prompt next time.</p></div>` : `<p class="empty">Nothing yet.</p>`}
    <h2>Concepts</h2>
    ${p.dimensions.length ? `<div class="card"><table><tr><th>Concept</th><th>State</th><th>Missed</th><th>Needed hints</th><th>Own recalls</th></tr>
      ${p.dimensions.map((d) => { const [cls, label] = stateChip[d.state]; return `<tr><td>${esc(d.label)}<div class="meta">${esc(d.topic)} · ${esc(d.tier)}</div></td>
        <td><span class="chip ${cls}">${label}</span></td><td>${d.missed}</td><td>${d.prompted}</td><td>${d.independent}${d.confidence ? ` <span class="meta">(conf ${d.confidence})</span>` : ""}</td></tr>`; }).join("")}</table></div>`
      : `<p class="empty">Nothing yet. Finish a practice session first.</p>`}
    <h2>History</h2>
    ${p.history.length ? `<div class="card"><table><tr><th>Question</th><th>Attempt 1</th><th>Attempt 2</th></tr>
      ${p.history.map((h) => `<tr><td>${esc(h.question_id)}</td>${[1, 2].map((n) => { const a = h.attempts.find((x) => x.attempt_no === n); return `<td>${a ? esc(a.band) : "–"}</td>`; }).join("")}</tr>`).join("")}</table></div>` : `<p class="empty">No sessions yet.</p>`}
    ${u.live_calls ? `<h2>Usage (live mode)</h2><div class="card meta">${u.tokens_in.toLocaleString()} input tokens (+${u.tokens_cached.toLocaleString()} cached) · ${u.tokens_out.toLocaleString()} output tokens · average latency ${u.avg_latency_ms} ms. Use this to work out your cost per session.</div>` : ""}`;
}

boot();
