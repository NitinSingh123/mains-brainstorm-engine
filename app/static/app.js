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
  ({ practice: practiceView, knowledge: knowledgeView, profile: profileView }[view])();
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
      <label for="nt">Title</label>
      <input type="text" id="nt" placeholder="e.g. Polity: Governor and Centre-State relations" maxlength="120">
      <label for="nb">Paste your notes (use # headings so hints can point to a section)</label>
      <textarea id="nb" placeholder="# Governor&#10;Art 153 ...&#10;# Article 356 ..."></textarea>
      <div id="ne"></div>
      <p><button class="primary" id="addnote">Save note</button></p>
      <p class="meta">Only used by this app on this computer. Not shared.</p>
    </div>

    <h2>Your saved notes</h2>
    ${k.notes.length ? k.notes.map((n) => `
      <div class="card row"><div><b>${esc(n.title)}</b><div class="meta">${esc(n.preview)}…</div>
        <div class="meta">${n.chars} characters · overlaps ${n.matches_concepts} mapped concept(s)</div></div>
        <span class="spacer"></span><button class="ghost" data-del="${n.id}">Delete</button></div>`).join("") : `<p class="empty">No notes yet. Optional but helpful.</p>`}
    <p style="margin-top:24px"><button class="primary" id="gopractice">Go practise →</button></p>`;

  main.querySelectorAll("[data-topic]").forEach((b) => b.onclick = async () => {
    try { await api("/api/topic", { user_id: user.id, topic: b.dataset.topic, level: b.dataset.level }); knowledgeView(); } catch (e) { alert(e.message); }
  });
  main.querySelectorAll("[data-del]").forEach((b) => b.onclick = async () => {
    if (!confirm("Delete this note?")) return;
    await api("/api/notes/delete", { user_id: user.id, note_id: Number(b.dataset.del) }); knowledgeView();
  });
  $("#addnote").onclick = async () => {
    try { await api("/api/notes", { user_id: user.id, title: $("#nt").value, body: $("#nb").value }); knowledgeView(); }
    catch (e) { showError($("#ne"), e.message); }
  };
  $("#gopractice").onclick = () => go("practice");
}

/* ---------- practice ---------- */
async function practiceView() {
  main.innerHTML = `<p class="empty">Loading…</p>`;
  let qs;
  try { qs = await api(`/api/questions?user_id=${user.id}`); } catch (e) { main.innerHTML = `<div class="card err">${esc(e.message)}</div>`; return; }
  if (!qs.length) { main.innerHTML = `<h1>No questions yet</h1><p class="sub">Add a question map under <code>knowledge/&lt;topic&gt;/answer-keys/</code> and restart.</p>`; return; }
  main.innerHTML = `
    <h1>Pick a question</h1>
    <p class="sub">Two minutes to brainstorm, one round of hints, then a second try. The suggested question is the one your history says you need most.</p>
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
    <p><button class="primary" id="next">Start the 2-minute brainstorm →</button></p>`;
  $("#next").onclick = () => brainstormStep(s, $("#dc").value);
  $("#dc").onkeydown = (e) => { if (e.key === "Enter") $("#next").click(); };
}

function brainstormStep(s, decodeText) {
  main.innerHTML = `
    <div class="row"><h1 style="margin:0">Step 2 · Brainstorm</h1><span class="spacer"></span><div class="timer" id="tm">${fmt(s.brainstorm_secs)}</div></div>
    <div class="bar"><i id="br" style="width:100%"></i></div>
    ${questionCard(s.question)}
    <textarea id="bs" class="big" autofocus placeholder="Keywords, not sentences. One idea per line. Add an Article, case, committee or example wherever you can. Don't polish."></textarea>
    <div id="be"></div>
    <div class="row"><button class="primary" id="done">Done — get feedback</button><span class="meta" id="hint"></span></div>`;
  const t0 = Date.now(), total = s.brainstorm_secs;
  const tick = () => {
    const el = Math.floor((Date.now() - t0) / 1000), left = total - el;
    $("#tm").textContent = fmt(left); $("#tm").classList.toggle("low", left <= 15);
    $("#br").style.width = `${Math.max(0, (left / total) * 100)}%`;
    if (left < 0) $("#hint").textContent = "Time's up. Finish the thought you're on, then submit.";
  };
  stopTimer(); timerHandle = setInterval(tick, 500);
  $("#done").onclick = async () => {
    const text = $("#bs").value, elapsed = Math.floor((Date.now() - t0) / 1000);
    stopTimer(); $("#done").disabled = true; $("#done").textContent = "Analysing your brainstorm…";
    try { const r = await api("/api/attempt1", { session_id: s.session_id, decode_text: decodeText, text, elapsed }); feedbackStep(s, text, r); }
    catch (e) { showError($("#be"), e.message); $("#done").disabled = false; $("#done").textContent = "Done — get feedback"; }
  };
}

function feedbackStep(s, text, r) {
  const f = r.feedback;
  if (!r.can_continue) {
    main.innerHTML = `<h1>Let's reset</h1>${questionCard(s.question)}
      <div class="flag">${esc(f.decode_comment)}</div><p>${esc(f.your_turn)}</p>
      <p><button class="primary" id="again">Try this question again</button></p>`;
    $("#again").onclick = () => startSession(s.question.id);
    return;
  }
  main.innerHTML = `
    <div class="row"><h1 style="margin:0">Step 3 · Feedback</h1><span class="spacer"></span><div class="timer" id="tm">1:00</div></div>
    <div class="bar"><i id="br" style="width:100%"></i></div>
    ${f.decode_comment ? `<div class="flag"><b>Decode:</b> ${esc(f.decode_comment)}</div>` : ""}
    ${f.got_right.length ? `<h3>What you got right</h3>${f.got_right.map((g) => `<div class="ok"><span class="quote">“${esc(g.text)}”</span><br>${esc(g.note)}</div>`).join("")}` : ""}
    ${f.gaps.length ? `<h3>Look again</h3>${f.gaps.map((g) => `<div class="hint"><div class="lv">hint level ${g.level}</div>${esc(g.hint)}</div>`).join("")}`
      : `<div class="ok">No core gaps found against the reference map. Nice.</div>`}
    ${f.sharpen.length ? `<h3>Make these sharper</h3>${f.sharpen.map((x) => `<div class="hint"><span class="quote">“${esc(x.text)}”</span><br>${esc(x.question)}</div>`).join("")}` : ""}
    ${f.fact_checks.length ? `<h3>Check these facts</h3>${f.fact_checks.map((x) => `<div class="flag">${esc(x.note)}</div>`).join("")}` : ""}
    <h3>Your turn</h3><p>${esc(f.your_turn)}</p>
    <details><summary>Show my first brainstorm</summary><pre style="white-space:pre-wrap">${esc(text)}</pre></details>
    <label for="add">Add to your brainstorm (don't rewrite)</label>
    <textarea id="add" autofocus placeholder="New points only."></textarea>
    <div id="ae"></div>
    <p class="row"><button class="primary" id="fin">Submit attempt 2</button><button class="link" id="skip">Skip: reveal the full map</button></p>`;
  const t0 = Date.now(), total = 60;
  const tick = () => { const left = total - Math.floor((Date.now() - t0) / 1000);
    $("#tm").textContent = fmt(left); $("#tm").classList.toggle("low", left <= 10); $("#br").style.width = `${Math.max(0, (left / total) * 100)}%`; };
  stopTimer(); timerHandle = setInterval(tick, 500);
  const finish = async (added) => {
    const elapsed = Math.floor((Date.now() - t0) / 1000);
    stopTimer(); $("#fin").disabled = true; $("#fin").textContent = "Scoring…";
    try { resultStep(s, await api("/api/attempt2", { session_id: s.session_id, added_text: added, elapsed })); }
    catch (e) { showError($("#ae"), e.message); $("#fin").disabled = false; $("#fin").textContent = "Submit attempt 2"; }
  };
  $("#fin").onclick = () => finish($("#add").value);
  $("#skip").onclick = () => finish("");
}

const KIND = {
  independent: ["good", "Found it yourself"], independent_unmapped: ["good", "Relevant, and not in the map. Flagged for review"],
  hinted: ["warn", "Found with a hint"], parroted: ["bad", "Repeats the hint's words"], not_relevant: ["bad", "Not relevant to this question"], other: ["", "Other"],
};

function resultStep(s, r) {
  const names = r.names, keys = Object.keys(names);
  const diff = (k) => { const d = r.after.scores[k] - r.before.scores[k]; return d > 0 ? `<span class="up">▲ ${d}</span>` : d < 0 ? `<span class="down">▼ ${-d}</span>` : `<span class="meta">–</span>`; };
  main.innerHTML = `
    <h1>Step 4 · Result</h1>
    <div class="card"><div class="row"><div><div class="meta">Attempt 1</div><b style="font-size:20px">${esc(r.before.band)}</b></div>
      <span style="font-size:22px">→</span><div><div class="meta">Attempt 2</div><b style="font-size:20px">${esc(r.after.band)}</b></div></div>
      <p class="meta">Bands are placeholders until calibrated against real attempts. Read the dimensions below, not the label.</p></div>
    <div class="card"><table><tr><th>Dimension</th><th>Before</th><th>After</th><th></th><th>Why</th></tr>
      ${keys.map((k) => `<tr><td>${esc(names[k])}</td><td class="score">${r.before.scores[k]}/3</td><td class="score">${r.after.scores[k]}/3</td><td>${diff(k)}</td><td class="meta">${esc(r.after.details[k])}</td></tr>`).join("")}</table></div>
    <h2>What you added in attempt 2</h2>
    ${r.delta.length ? r.delta.map((d) => { const [cls, label] = KIND[d.kind] || ["", d.kind];
      return `<div class="card"><span class="chip ${cls}">${esc(label)}</span><span class="quote">“${esc(d.text)}”</span>${d.covers ? `<div class="meta">Covers: ${esc(d.covers)}</div>` : ""}</div>`; }).join("")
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
