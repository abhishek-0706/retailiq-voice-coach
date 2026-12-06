const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

function toast(msg) {
  const t = document.createElement("div");
  t.className = "toast";
  t.textContent = msg;
  $("toast").appendChild(t);
  setTimeout(() => t.remove(), 6000);
}

async function api(path, opts) {
  const r = await fetch(path, opts);
  if (!r.ok) {
    let m = await r.text();
    try { m = JSON.parse(m).detail || m; } catch (e) { /* plain text */ }
    throw new Error(m || r.status);
  }
  return r.json();
}

const FLAVOURS = {
  Matcha: { color: "#5fbf5a", letter: "M", tag: "Calm focus, lighter taste" },
  Unflavoured: { color: "#8b9ab8", letter: "U", tag: "Just protein, mixes anywhere" },
  Hazelnut: { color: "#c07a38", letter: "H", tag: "Dessert-style, creamy" },
};
const CATS = {
  feature: "Features", benefit: "Benefits", price: "Pricing", offer: "Offer", nutrition: "Nutrition",
  ingredient: "Ingredients", usage: "How to use", storage: "Shelf life and storage", other: "Other details",
};
const CAT_ORDER = ["feature", "benefit", "price", "offer", "nutrition", "ingredient", "usage", "storage", "other"];

const S = { products: [], pid: null, rec: null, lang: "ta", scenario: "hurried", sessionPid: null, step: 1, feedbackDone: false };
let factsLoadVersion = 0;

function flavourOf(id) {
  const key = id.replace("PureFuel_Whey_", "");
  return { key, ...(FLAVOURS[key] || { color: "#4f8cff", letter: key[0], tag: "" }) };
}

// ---------- workspace navigation ----------
function showWorkspace(view, userInitiated = false) {
  if (userInitiated && (running || feedbackPending)) {
    toast("Finish the current session and feedback before switching tabs.");
    return;
  }
  const previousPanel = document.activeElement?.closest('[role="tabpanel"]');
  window.scrollTo({top: 0, behavior: "instant"});
  for (const id of ["s1", "s2", "s3", "handoffs", "insights"]) $(id).hidden = id !== view;
  document.querySelectorAll('[role="tab"]').forEach(tab => {
    const selected = tab.getAttribute("aria-controls") === view;
    tab.classList.toggle("active", selected);
    tab.setAttribute("aria-selected", String(selected));
    tab.tabIndex = selected ? 0 : -1;
  });
  const selectedTab = document.querySelector('[role="tab"][aria-selected="true"]');
  selectedTab?.scrollIntoView({block:"nearest", inline:"nearest", behavior:"instant"});
  if (previousPanel && previousPanel.id !== view) {
    const title = $(view).querySelector("h2, summary");
    title.tabIndex = -1;
    title.focus({preventScroll:true});
  }
  if (view === "handoffs" || view === "insights") {
    // Reopening refreshes the existing lazy-loaded queue / reports.
    const detail = $(view);
    if (detail.open) detail.dispatchEvent(new Event("toggle"));
    else detail.open = true;
  }
}
document.querySelectorAll("[data-view]").forEach(tab => tab.onclick = () => showWorkspace(tab.dataset.view, true));
const compactNavigation = matchMedia("(max-width:800px)");
function updateTabOrientation() { document.querySelector('[role="tablist"]').setAttribute("aria-orientation", compactNavigation.matches ? "horizontal" : "vertical"); }
compactNavigation.addEventListener("change",updateTabOrientation);
updateTabOrientation();
document.querySelector('[role="tablist"]').addEventListener("keydown", event => {
  if (!["ArrowDown", "ArrowUp", "ArrowRight", "ArrowLeft", "Home", "End"].includes(event.key)) return;
  event.preventDefault();
  const tabs = [...document.querySelectorAll('[role="tab"]')].filter(tab => tab.getAttribute("aria-disabled") !== "true");
  let i = tabs.indexOf(document.activeElement);
  if (event.key === "Home") i = 0;
  else if (event.key === "End") i = tabs.length - 1;
  else i = (i + (["ArrowDown", "ArrowRight"].includes(event.key) ? 1 : -1) + tabs.length) % tabs.length;
  tabs[i].focus();
});
// ---------- stepper ----------
function setStep(n) {
  S.step = n;
  const approved = !!(S.rec && S.rec.approved);
  document.querySelectorAll(".step").forEach((b) => {
    const k = Number(b.dataset.step);
    const locked = (k === 2 && !approved) || (k === 3 && !S.feedbackDone);
    b.classList.toggle("locked", locked);
    b.setAttribute("aria-disabled", String(locked));
    b.classList.toggle("active", k === n);
    b.classList.toggle("done", (k === 1 && approved && n > 1) || (k === 2 && S.feedbackDone && n > 2));
  });
  showWorkspace("s" + n);
  $("veil2").classList.toggle("hidden", approved);
  $("veil3").classList.toggle("hidden", S.feedbackDone);
}
document.querySelectorAll(".step").forEach((b) => (b.onclick = () => {
  if (b.classList.contains("locked")) return toast((b.dataset.step === "2" ? "Approve the product facts to unlock the voice studio." : "Complete a practice session to unlock feedback."));
  if (running || feedbackPending) return toast("Finish the current session and feedback before switching tabs.");
  setStep(Number(b.dataset.step));
}));

// ---------- step 1: products + facts ----------
async function loadProducts() {
  S.products = await api("/api/products");
  if (!S.pid && S.products.length) S.pid = S.products[0].id;
  renderProducts();
}

function renderProducts() {
  $("products").innerHTML = S.products.map((p) => {
    const f = flavourOf(p.id);
    const st = p.approved ? ["ok", "Approved"] : p.ingested ? ["review", "Needs review"] : ["none", "Not extracted"];
    return `<button class="pcard ${p.id === S.pid ? "sel" : ""}" aria-pressed="${p.id === S.pid}" data-id="${esc(p.id)}" style="--fl:${f.color}">
      ${p.id === "PureFuel_Whey_" + f.key && FLAVOURS[f.key] ? `<img class="product-photo" src="/product-images/${f.key.toLowerCase()}-product.jpg" alt="" width="80" height="100">` : `<div class="dot">${esc(f.letter)}</div>`}<h3>${esc(p.name || f.key)}</h3><small>${esc(p.id.startsWith("PureFuel_") ? "Fictional training sample" : "Your product flyer")}</small>
      <span class="status ${st[0]}">${st[1]}</span></button>`;
  }).join("");
  document.querySelectorAll(".pcard").forEach((el) => (el.onclick = () => selectProduct(el.dataset.id)));
}

async function selectProduct(id) {
  if (running || feedbackPending) return toast("Finish this practice and feedback before switching products.");
  S.feedbackDone = false;
  $("fb").innerHTML = "";
  $("sessionExports").classList.add("hidden");
  $("btnRetry").disabled = true;
  S.step = 1;
  S.pid = id;
  renderProducts();
  await loadFacts();
}

async function loadFacts() {
  const id = S.pid;
  const version = ++factsLoadVersion;
  $("flyerFrame").src = `/api/flyer/${id}`;
  $("flyerLink").href = `/api/flyer/${id}`;
  S.rec = null;
  $("btnApprove").disabled = $("btnSaveFacts").disabled = $("btnStart").disabled = true;
  $("factEditor").classList.add("hidden");
  $("missing").classList.add("hidden");
  $("facts").innerHTML = `<p class="note">Loading product facts...</p>`;
  $("factsStatus").textContent = "Loading product facts...";
  let record = null;
  try { record = await api(`/api/facts/${id}`); } catch (e) { /* not extracted yet */ }
  if (S.pid !== id || version !== factsLoadVersion) return;
  S.rec = record;
  renderFacts();
}

function renderFacts() {
  const r = S.rec;
  $("btnSaveFacts").disabled = !r;
  $("factEditor").classList.toggle("hidden", !r);
  if (r) renderEditor();
  if (!r) {
    $("facts").innerHTML = `<div class="group"><p class="sub" style="margin:0">No facts yet. Click <b>Extract facts from flyer</b> and Gemini will read the PDF and cite the page for each fact.</p></div>`;
    $("missing").classList.add("hidden");
    $("factsStatus").textContent = "";
    $("btnApprove").disabled = true;
    $("btnStart").disabled = true;
    setStep(1);
    return;
  }
  const p = r.pack;
  const groups = {};
  p.facts.forEach((f) => (groups[f.category] = groups[f.category] || []).push(f));
  const cats = [...CAT_ORDER.filter((c) => groups[c]), ...Object.keys(groups).filter((c) => !CAT_ORDER.includes(c))];
  $("facts").innerHTML = cats.map((c) => `<div class="group"><h4>${esc(CATS[c] || c)}</h4>` +
    groups[c].map((f) => `<div class="fact"><span>${esc(f.statement)}<small class="note" style="display:block">Source: &ldquo;${esc(f.source_quote)}&rdquo;</small></span>
      <a class="chip link" href="/api/flyer/${esc(S.pid)}#page=${Number(f.source_page)}" data-page="${Number(f.source_page)}">p${Number(f.source_page)}</a></div>`).join("") + `</div>`).join("");
  document.querySelectorAll(".chip.link").forEach((a) => (a.onclick = (e) => {
    e.preventDefault();
    $("flyerFrame").src = `/api/flyer/${S.pid}#page=${a.dataset.page}`;
  }));
  $("missing").classList.remove("hidden");
  $("missing").innerHTML = `<b>Not stated in the flyer</b> (associates should say they will check, not guess)<ul>${p.missing_info.map((m) => `<li>${esc(m)}</li>`).join("")}</ul>`;
  $("factsStatus").innerHTML = r.approved
    ? `<span style="color:var(--green)">Approved. Ready for practice.</span>`
    : `<span style="color:var(--amber)">Review the facts, then approve.</span>`;
  $("btnApprove").disabled = r.approved;
  $("btnStart").disabled = !r.approved;
  setStep(r.approved && S.step === 1 ? 1 : S.step);
}

$("btnIngest").onclick = async () => {
  if (running || feedbackPending) return toast("Finish the current session first.");
  const id = S.pid, version = factsLoadVersion;
  S.feedbackDone = false;
  $("sessionExports").classList.add("hidden");
  $("btnIngest").disabled = true;
  $("btnApprove").disabled = true;
  $("facts").innerHTML = `<div class="group"><div class="skeleton"></div><div class="skeleton" style="width:80%"></div><div class="skeleton" style="width:90%"></div><div class="skeleton" style="width:60%"></div></div>`;
  $("factsStatus").textContent = "Gemini is reading the flyer...";
  try {
    await api(`/api/ingest/${id}`, { method: "POST" });
    if (S.pid !== id || version !== factsLoadVersion) return;
    await loadProducts();
    if (S.pid !== id || version !== factsLoadVersion) return;
    await loadFacts();
  } catch (e) {
    toast("Extraction failed: " + e.message);
    renderFacts();
  }
  finally { $("btnIngest").disabled = false; }
};

$("btnApprove").onclick = async () => {
  if (!S.rec) return;
  const id = S.pid, version = factsLoadVersion;
  try {
    const record = await api(`/api/facts/${id}`, {
      method: "PUT", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pack: S.rec.pack, approved: true }),
    });
    if (S.pid !== id || version !== factsLoadVersion) return;
    S.rec = record;
    await loadProducts();
    if (S.pid !== id || version !== factsLoadVersion) return;
    renderFacts();
    setStep(2);
  } catch (e) { toast("Could not approve: " + e.message); }
};

function renderEditor() {
  const pack = S.rec.pack;
  $("editFields").innerHTML = `<label>Product name<input id="editName" value="${esc(pack.product_name)}"></label>` + pack.facts.map(f=>`<div class="edit-fact" data-fid="${esc(f.id)}"><b>${esc(f.id)}</b><label>Product fact<textarea data-field="statement">${esc(f.statement)}</textarea></label><label>Exact source quote<textarea data-field="source_quote">${esc(f.source_quote)}</textarea></label><label>Source page<input type="number" min="1" max="100" data-field="source_page" value="${f.source_page}"></label></div>`).join("");
}
$("btnSaveFacts").onclick = async () => {
  if (running || feedbackPending) return toast("Finish the current session first.");
  if (!S.rec) return;
  const id = S.pid, version = factsLoadVersion;
  const pack = structuredClone(S.rec.pack);
  pack.product_name = $("editName").value.trim();
  document.querySelectorAll(".edit-fact").forEach(el=>{
    const f = pack.facts.find(f=>f.id===el.dataset.fid);
    el.querySelectorAll("[data-field]").forEach(input=>f[input.dataset.field] = input.dataset.field==="source_page" ? Number(input.value) : input.value.trim());
  });
  try {
    const record = await api(`/api/facts/${id}`,{method:"PUT",headers:{"Content-Type":"application/json"},body:JSON.stringify({pack,approved:false})});
    if (S.pid !== id || version !== factsLoadVersion) return;
    S.rec = record;
    S.feedbackDone=false; $("sessionExports").classList.add("hidden");
    await loadProducts();
    if (S.pid !== id || version !== factsLoadVersion) return;
    renderFacts(); setStep(1); toast("Saved. Review the source, then approve the updated facts.");
  } catch(e) {toast("Could not save: "+e.message);}
};
$("uploadForm").onsubmit = async e => {
  e.preventDefault();
  if (running || feedbackPending) return toast("Finish the current session first.");
  const file = $("flyerUpload").files[0];
  if (!file || file.size>5*1024*1024) return toast("Choose a PDF, PNG or JPEG up to 5 MB.");
  $("btnUpload").disabled=true;
  try {
    const form=new FormData();form.append("file",file);
    const result=await api("/api/flyers",{method:"POST",body:form});
    await loadProducts(); await selectProduct(result.product_id);
    $("flyerUpload").value=""; toast("Flyer uploaded. Extract its facts, review them, then approve.");
  } catch(e) {toast("Upload failed: "+e.message);} finally {$("btnUpload").disabled=false;}
};

// ---------- step 2: language + scenario ----------
async function loadLanguages() {
  const langs = await api("/api/languages");
  $("langs").innerHTML = Object.entries(langs).map(([c, l]) =>
    `<button class="lchip ${c === S.lang ? "sel" : ""}" aria-pressed="${c === S.lang}" data-c="${c}">${esc(l.name)} <small>${esc(l.native)}${l.tier === "beta" ? " &middot; beta" : ""}</small></button>`).join("");
  document.querySelectorAll(".lchip").forEach((b) => (b.onclick = () => {
    if (running || feedbackPending) return toast("Change language before starting your next practice.");
    S.lang = b.dataset.c;
    document.querySelectorAll(".lchip").forEach((x) => {x.classList.toggle("sel", x === b);x.setAttribute("aria-pressed",String(x === b));});
  }));
}
document.querySelectorAll("#scenario button").forEach((b) => (b.onclick = () => {
  if (running || feedbackPending) return toast("Change customer type before starting your next practice.");
  S.scenario = b.dataset.v;
  document.querySelectorAll("#scenario button").forEach((x) => {x.classList.toggle("sel", x === b);x.setAttribute("aria-pressed",String(x === b));});
}));

// ---------- live practice ----------
let ws, micCtx, micStream, node, mute, micAn, playCtx, custAn, playHead = 0, sources = [], timerId, startedAt, maxSec = 90, pttDown = false, running = false, liveReady = false, feedbackPending = false;
const RING = 628;

function addTurn(role, text) {
  const box = $("transcript");
  const empty = $("chatEmpty");
  if (empty) empty.remove();
  let last = box.lastElementChild;
  if (!last || !last.classList.contains(role)) {
    last = document.createElement("div");
    last.className = `bubble ${role}`;
    last.innerHTML = `<small>${role === "customer" ? (S.liveMode === "assist" ? "Copilot" : "Customer") : "You"}</small><span></span>`;
    box.appendChild(last);
  }
  last.querySelector("span").textContent += text;
  box.scrollTop = box.scrollHeight;
}

let lastVoiceFrameAt = null, pttReleasedAt = null, speechResponsePending = false, clientLatencySamples = [];

function playPcm24k(buf) {
  if (!playCtx) return;
  const i16 = new Int16Array(buf);
  const f32 = new Float32Array(i16.length);
  for (let i = 0; i < i16.length; i++) f32[i] = i16[i] / 32768;
  const ab = playCtx.createBuffer(1, f32.length, 24000);
  ab.copyToChannel(f32, 0);
  const src = playCtx.createBufferSource();
  src.buffer = ab;
  src.connect(custAn);
  playHead = Math.max(playHead, playCtx.currentTime + 0.02);
  const now = performance.now();
  const origin = pttReleasedAt ?? lastVoiceFrameAt;
  if (speechResponsePending && origin !== null && (pttReleasedAt !== null || now-origin >= 300)) {
    const explicit = pttReleasedAt !== null;
    const milliseconds = Math.max(0, Math.round(now-origin+(playHead-playCtx.currentTime)*1000));
    const measurement = explicit ? "ptt_release_to_scheduled_playback" : "last_mic_activity_to_scheduled_playback";
    clientLatencySamples.push({milliseconds, measurement});
    $("latencyStatus").textContent = explicit
      ? `Response delay: ${milliseconds} ms (push-to-talk release to scheduled audio playback).`
      : `Estimated response delay: ${milliseconds} ms (last detected mic activity to scheduled audio playback).`;
    if (ws?.readyState === 1) ws.send(JSON.stringify({type:"client_latency",milliseconds,measurement}));
    speechResponsePending = false; pttReleasedAt = lastVoiceFrameAt = null;
  }
  src.start(playHead);
  playHead += ab.duration;
  sources.push(src);
  src.onended = () => (sources = sources.filter((s) => s !== src));
}
function stopPlayback() {
  sources.forEach((s) => { try { s.stop(); } catch (e) { /* already stopped */ } });
  sources = []; playHead = 0;
}

function resetChat() {
  $("transcript").innerHTML = `<div class="empty" id="chatEmpty">Your conversation will appear here.<br>${S.liveMode === "assist" ? "The copilot greets you first." : "The customer speaks first."}</div>`;
}

$("btnStart").onclick = async () => {
  if (running || feedbackPending || !S.rec?.approved) return;
  const learnerId = $("learnerId").value.trim();
  if (!/^[A-Za-z0-9_-]{1,64}$/.test(learnerId)) return toast("Use an associate ID with letters, numbers, hyphens or underscores.");
  const sessionConfig = {mode:$("voiceMode").value, product_id:S.pid, language:S.lang, scenario:S.scenario, learner_id:learnerId,
    environment:$("testEnvironment").value, push_to_talk:$("ptt").checked};
  running = true;
  liveReady = false;
  lastVoiceFrameAt = pttReleasedAt = null; speechResponsePending = false; clientLatencySamples = [];
  S.feedbackDone = false;
  $("sessionExports").classList.add("hidden");
  $("btnRetry").disabled = true;
  $("fb").innerHTML = "";
  resetChat();
  $("liveActions").innerHTML=""; $("liveActions").classList.add("hidden");
  $("latencyStatus").textContent="Response latency appears after your first spoken turn.";
  $("btnStart").disabled = true;
  $("ring").style.strokeDashoffset = RING;
  $("timer").textContent = `0:00 / ${Math.floor(maxSec / 60)}:${String(maxSec % 60).padStart(2, "0")}`;
  VoiceOrb.setLabel("Connecting...");
  S.sessionPid = S.pid;
  try {
    micStream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 },
    });
  } catch (e) {
    toast("Microphone blocked: " + e.message);
    running = false; $("btnStart").disabled = false; VoiceOrb.stop();
    return;
  }
  try {
  if (playCtx) playCtx.close().catch(() => {});
  playCtx = new AudioContext({ sampleRate: 24000 });
  await playCtx.resume();
  custAn = playCtx.createAnalyser(); custAn.fftSize = 512;
  custAn.connect(playCtx.destination);
  playHead = 0; sources = [];

  micCtx = new AudioContext();
  await micCtx.resume();
  await micCtx.audioWorklet.addModule("pcm-worklet.js");
  const src = micCtx.createMediaStreamSource(micStream);
  micAn = micCtx.createAnalyser(); micAn.fftSize = 512;
  node = new AudioWorkletNode(micCtx, "pcm-downsampler");
  mute = micCtx.createGain(); mute.gain.value = 0;
  src.connect(micAn);
  src.connect(node);
  node.connect(mute); mute.connect(micCtx.destination); // keeps the worklet pulled without echoing the mic
  node.port.onmessage = (e) => {
    if (!liveReady || !ws || ws.readyState !== 1) return;
    if ($("ptt").checked && !pttDown) return;
    if (ws.bufferedAmount > 128000) return;
    if (!$("ptt").checked) {
      const pcm = new Int16Array(e.data);
      let energy = 0;
      for (const sample of pcm) energy += (sample/32768)**2;
      if (pcm.length && Math.sqrt(energy/pcm.length) > 0.02) {
        lastVoiceFrameAt = performance.now(); speechResponsePending = true;
      }
    }
    ws.send(e.data);
  };

  const proto = location.protocol === "https:" ? "wss" : "ws";
  ws = new WebSocket(`${proto}://${location.host}/ws/practice`);
  ws.binaryType = "arraybuffer";
  ws.onopen = () => ws.send(JSON.stringify(sessionConfig));
  ws.onmessage = (ev) => {
    if (typeof ev.data !== "string") return playPcm24k(ev.data);
    const m = JSON.parse(ev.data);
    if (m.type === "ready") {
      liveReady = true;
      maxSec = m.max_seconds;
      $("btnEnd").disabled = false;
      VoiceOrb.start(micAn, custAn);
      startedAt = Date.now();
      timerId = setInterval(() => {
        const el = Math.min(maxSec, (Date.now() - startedAt) / 1000);
        $("ring").style.strokeDashoffset = RING * (el / maxSec);
        const s = Math.floor(el);
        $("timer").textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")} / ${Math.floor(maxSec / 60)}:${String(maxSec % 60).padStart(2, "0")}`;
      }, 250);
    } else if (m.type === "transcript") addTurn(m.role, m.text);
    else if (m.type === "interrupted") {stopPlayback(); $("latencyStatus").textContent="Interruption received: queued assistant audio stopped.";}
    else if (m.type === "latency" && !clientLatencySamples.length) $("latencyStatus").textContent=`Server diagnostic: ${m.milliseconds} ms (last transcript fragment to first audio; not end-to-end latency).`;
    else if (m.type === "action") {
      $("liveActions").classList.remove("hidden");
      const result=m.result;
      if (m.name==="retrieve_product_evidence") {
        $("liveActions").innerHTML=`<b>Retrieved approved flyer evidence</b>`+(result.facts||[]).slice(0,3).map(f=>`<p>${esc(f.statement)} <a target="_blank" rel="noopener" href="/api/flyer/${esc(S.sessionPid)}#page=${Number(f.source_page)}">${esc(f.id)} / p${f.source_page}</a></p>`).join("");
      } else if (result.ticket_id) {
        $("liveActions").innerHTML=`<b>Clarification draft ${esc(result.ticket_id)}</b><p>Review the draft in the manager queue after this session, or confirm it here.</p><button class="btn" id="confirmLiveHandoff">Confirm manager handoff</button>`;
        $("confirmLiveHandoff").onclick=()=>ticketAction(result.ticket_id,"confirm");
        $("handoffs").open=true; loadTickets();
      }
    }
    else if (m.type === "error") { toast(m.message); finish("Something went wrong"); }
    else if (m.type === "ended") {
      finish("Session complete");
      if(m.mode!=="assist" && !m.connection_failed) getFeedback(m.session_id);
      else if(m.mode==="assist") {loadTickets(); toast("Assist conversation saved. Confirm any draft handoff in the manager queue.");}
    }
  };
  ws.onclose = () => finish();
  ws.onerror = () => { toast("Connection problem. Check the server and try again."); finish("Connection ended"); };
  } catch (e) { toast("Could not start audio: " + e.message); finish("Ready to retry"); }
};

$("btnEnd").onclick = () => { if (ws && ws.readyState === 1) { liveReady = false; ws.send(JSON.stringify({ type: "audio_stream_end" })); ws.send(JSON.stringify({ type: "end" })); } $("btnEnd").disabled = true; };

function finish(label) {
  if (!running && !micStream) return;
  running = false;
  liveReady = false;
  pttDown = false;
  $("btnTalk").classList.remove("talking");
  clearInterval(timerId);
  stopPlayback();
  if (playCtx) playCtx.close().catch(() => {});
  playCtx = null;
  if (micStream) micStream.getTracks().forEach((t) => t.stop());
  if (micCtx) micCtx.close().catch(() => {});
  micStream = micCtx = null;
  VoiceOrb.stop(label || "Ready when you are");
  $("btnEnd").disabled = true;
  $("btnStart").disabled = feedbackPending || !(S.rec && S.rec.approved);
}

window.addEventListener("keydown", (e) => {
  if (e.code === "Space" && $("ptt").checked && !["SELECT", "INPUT", "BUTTON", "TEXTAREA"].includes(e.target.tagName)) { pttDown = true; e.preventDefault(); }
});
function releaseTalk() {
  const wasDown = pttDown;
  pttDown = false; $("btnTalk").classList.remove("talking");
  if (wasDown && liveReady && ws?.readyState === 1) {
    pttReleasedAt = performance.now(); speechResponsePending = true;
    ws.send(JSON.stringify({type:"audio_stream_end"}));
  }
}
window.addEventListener("keyup", (e) => { if (e.code === "Space") releaseTalk(); });
window.addEventListener("blur", releaseTalk);
$("ptt").onchange = () => { $("btnTalk").classList.toggle("hidden", !$("ptt").checked); releaseTalk(); };
$("btnTalk").onpointerdown = (e) => { if (!liveReady) return; e.preventDefault(); $("btnTalk").setPointerCapture(e.pointerId); pttDown=true; $("btnTalk").classList.add("talking"); };
$("btnTalk").onpointerup = releaseTalk;
$("btnTalk").onpointercancel = releaseTalk;

// ---------- step 3: feedback ----------
const STATUS = {
  supported: "Supported", unsupported: "Contradicts flyer", not_in_flyer: "Not in flyer",
};

function gauge(label, pct, text) {
  const gc = pct >= 70 ? "var(--green)" : pct >= 40 ? "var(--amber)" : "var(--red)";
  return `<div class="gauge"><div class="gring" style="--p:${Math.round(pct)};--gc:${gc}"><span>${esc(text)}</span></div><small>${esc(label)}</small></div>`;
}

async function getFeedback(sessionId) {
  if (feedbackPending) return;
  feedbackPending = true;
  $("btnStart").disabled = true;
  S.feedbackDone = true;
  setStep(3);
  $("fbHint").textContent = "The coach is checking your pitch against the approved flyer...";
  $("fb").innerHTML = `<div class="skeleton"></div><div class="skeleton" style="width:70%"></div><div class="skeleton" style="width:85%"></div>`;
  const feedbackStarted = performance.now();
  const waitingTimer = setInterval(() => {
    const seconds = Math.floor((performance.now()-feedbackStarted)/1000);
    $("fbHint").textContent = `Checking your claims against the approved facts: ${seconds}s elapsed. Your practice is saved.`;
  }, 1000);
  try {
    const { feedback: f, cached } = await api(`/api/feedback/${sessionId}`, { method: "POST" });
    const total = f.claims.length;
    const sup = f.claims.filter((c) => c.status === "supported").length;
    const acc = total ? Math.round((100 * sup) / total) : null;
    const list = (title, arr) => arr.length ? `<div class="group"><h4>${title}</h4>${arr.map((x) => `<div class="fact"><span>${esc(x)}</span></div>`).join("")}</div>` : "";
    $("fbHint").textContent = `${cached ? "Saved coaching loaded" : "Coaching ready in " + ((performance.now()-feedbackStarted)/1000).toFixed(1) + "s"}. Based on this session's approved facts; trainer review is available.`;
    $("fb").innerHTML = `
      <div class="score">
        ${acc === null ? "" : gauge("Fact accuracy", acc, acc + "%")}
        ${gauge("Objections handled", (f.objections_handled / 2) * 100, f.objections_handled + "/2")}
        ${gauge("Benefit explanation", (f.benefit_explanation_score / 5) * 100, f.benefit_explanation_score + "/5")}
      </div>
      <div class="summary">${esc(f.summary)}</div>
      <div class="claims">${total ? f.claims.map((c) => `
        <div class="claim ${esc(c.status)}">
          <div class="top"><span class="tag">${esc(STATUS[c.status] || c.status)}</span>
            ${c.source_page ? `<a class="chip link" target="_blank" rel="noopener" href="/api/flyer/${esc(S.sessionPid)}#page=${Number(c.source_page)}">flyer p${Number(c.source_page)}${c.fact_id ? " &middot; " + esc(c.fact_id) : ""}</a>` : ""}</div>
          <strong>${esc(c.claim)}</strong><p>${esc(c.note)}</p></div>`).join("") : `<p class="emptyfb">No product claims were detected in your pitch. Try stating features, price and benefits.</p>`}</div>
      <div class="twocol">${list("Benefits you did not mention", f.missed_benefits)}${list("Not in the flyer: say you will check, do not guess", f.clarify)}</div>
      <div class="tip"><b>Try next:</b> ${esc(f.retry_focus)}</div>`;
    $("btnRetry").disabled = false;
    $("exportReadiness").href = `/api/integrations/${sessionId}`;
    $("exportXapi").href = `/api/integrations/${sessionId}/xapi`;
    $("sessionExports").classList.remove("hidden");
  } catch (e) {
    $("fbHint").textContent = "";
    $("fb").innerHTML = `<p class="emptyfb">${esc(e.message)}</p>`;
    $("btnRetry").disabled = false;
  } finally {
    clearInterval(waitingTimer);
    feedbackPending = false;
    $("btnStart").disabled = !S.rec?.approved;
  }
}

$("btnRetry").onclick = () => {
  $("btnRetry").disabled = true;
  setStep(2);
  $("btnStart").disabled = false;
  $("btnStart").click();
};

$("voiceMode").onchange = () => {
  if(running || feedbackPending) {$("voiceMode").value = S.liveMode || "practice"; return toast("End the current session before changing modes.");}
  S.liveMode=$("voiceMode").value;
  $("voiceHeading").textContent=S.liveMode==="assist"?"Ask your frontline copilot":"Practise with a live customer";
  $("scenario").parentElement.classList.toggle("hidden",S.liveMode==="assist");
  $("btnStart").textContent=S.liveMode==="assist"?"Start frontline assist":"Start practice";
};
async function loadTickets() {
  try {
    const tickets=await api("/api/tickets");
    $("ticketList").innerHTML=tickets.length ? tickets.map(t=>`<div class="group" style="margin-top:12px"><h4>${esc(t.ticket_id)} / ${esc(t.status.replaceAll("_"," "))}</h4><p>${esc(t.question)}</p><p class="note">${esc(t.reason)} / ${esc(t.learner_id)}</p>${t.status==="awaiting_confirmation"?`<button class="btn go" data-confirm="${esc(t.ticket_id)}">Confirm manager handoff</button>`:t.status==="pending_manager"?`<label>Manager response<textarea id="note-${esc(t.ticket_id)}" placeholder="Record the reviewed response or required next step"></textarea></label><button class="btn" data-resolve="${esc(t.ticket_id)}">Resolve as manager</button>`:`<p>Manager response: ${esc(t.manager_note)}</p>`}</div>`).join("") : `<p class="note">No handoffs yet. In frontline-assist mode, ask about a detail absent from the flyer, then confirm a clarification request.</p>`;
    document.querySelectorAll("[data-confirm]").forEach(b=>b.onclick=()=>ticketAction(b.dataset.confirm,"confirm"));
    document.querySelectorAll("[data-resolve]").forEach(b=>b.onclick=()=>ticketAction(b.dataset.resolve,"resolve",$("note-"+b.dataset.resolve).value));
  } catch(e) {toast(e.message);}
}
async function ticketAction(id,action,note="") {
  try {await api(`/api/tickets/${id}`,{method:"PATCH",headers:{"Content-Type":"application/json"},body:JSON.stringify({action,note})});await loadTickets(); if(action==="confirm" && $("confirmLiveHandoff")) {$("confirmLiveHandoff").disabled=true;$("confirmLiveHandoff").textContent="Handoff confirmed";}}
  catch(e){toast(e.message);}
}
$("handoffs").addEventListener("toggle",()=>{if($("handoffs").open)loadTickets();});

// ---------- insights ----------
$("insights").addEventListener("toggle", async () => {
  if (!$("insights").open) return;
  try {
    const c = await api("/api/cost");
    const plan = c.planning_scenario;
    $("planningCost").innerHTML = plan.estimated_model_cost_per_practice_usd == null
      ? `<b>Planning estimate unavailable</b><p>A configured model has no verified rate. Its price has not been estimated.</p>`
      : `<b>Planning scenario: $${plan.estimated_model_cost_per_practice_usd.toFixed(4)} per 90-second practice</b><p>90s input audio, 45s customer audio, text context, feedback and 1/50 of flyer extraction. About $${plan.estimated_1000_practices_usd.toFixed(2)} per 1,000 practices. This is a model-cost estimate, not measured spend; hosting, taxes, retries and extra context are excluded.</p><a href="${esc(c.pricing_source)}" target="_blank" rel="noopener">Rates verified ${esc(c.rates_verified_on)}</a>`;
    const readiness = await api("/api/readiness");
    $("readinessBody").innerHTML = `<h3 style="margin-top:16px">Practice history</h3><p class="note">Formative readiness indicators for trainer review; completion does not certify competence.</p>` + (readiness.length ? `<table class="mini"><tr><th>Associate</th><th>Language</th><th>Attempt</th><th>Claims supported</th><th>Environment</th><th>Follow-up</th></tr>${readiness.slice(-10).reverse().map(r=>`<tr><td>${esc(r.learner_id)}</td><td>${esc(r.language)}</td><td>${r.attempt}</td><td>${r.fact_accuracy_pct ?? "-"}%</td><td>${esc(r.environment)}</td><td>${esc(r.retry_focus)}</td></tr>`).join("")}</table>` : `<p class="note">Complete a practice to see learner-specific history and export a readiness record.</p>`);
    const rows = c.sessions.slice(-8).reverse().map((s) => `<tr><td>${esc(s.language)}</td><td>${esc(String(s.product_id).replace("PureFuel_Whey_", ""))}</td><td>${s.duration_s}s</td><td>${s.live_tokens}</td><td>${s.feedback_tokens}</td><td>${s.cost_total_usd != null ? "$" + s.cost_total_usd + " est." : "unavailable"}</td></tr>`).join("");
    $("insightsBody").innerHTML = `<p class="sub" style="margin:8px 0 0">Completed practices: <b>${c.completed_practices}</b>
      ${c.avg_cost_per_completed_practice_usd != null && c.rates_configured ? ` &middot; average audio + feedback estimate: <b>$${c.avg_cost_per_completed_practice_usd}</b>` : ""}</p>
      <p class="note">${esc(c.estimate_basis)}</p>
      <table class="mini"><tr><th>Lang</th><th>Product</th><th>Time</th><th>Live tokens</th><th>Feedback tokens</th><th>Cost</th></tr>${rows || ""}</table>`;
  } catch (e) { $("insightsBody").innerHTML = `<p class="note">${esc(e.message)}</p>`; }
});

// ---------- init ----------
(async function init() {
  try {
    const health = await api("/api/health");
    $("serviceStatus").textContent = (health.model_configured ?? health.gemini_key_set) ? "Gemini is configured. Review a sample or upload your own flyer." : "Sample facts are available for review. Configure Gemini on the server for extraction, live practice and feedback.";
    await Promise.all([loadLanguages(), loadProducts()]);
    await loadFacts();
    setStep(1);
  } catch (e) { toast("Could not load the app: " + e.message); }
})();
