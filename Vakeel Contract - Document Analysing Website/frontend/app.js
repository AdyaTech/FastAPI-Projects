const $ = (s) => document.querySelector(s);
const API = ""; // same origin
let contracts = [], activeId = null;

function el(tag, props = {}, ...kids) {
  const n = Object.assign(document.createElement(tag), props);
  kids.flat().forEach((k) => n.append(k));
  return n;
}
async function api(path, opts) {
  let res;
  try { res = await fetch(API + path, opts); } catch { throw new Error("Cannot reach the server. Is it running?"); }
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(typeof body.detail === "string" ? body.detail : "Request failed (" + res.status + ")");
  return body;
}
function banner(msg) { const b = $("#banner"); b.textContent = msg || ""; b.hidden = !msg; }
const when = (iso) => new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });

// ---- sidebar ----
async function loadList() {
  try { contracts = (await api("/contracts/")).contracts; } catch (e) { banner(e.message); return; }
  $("#list-empty").hidden = contracts.length > 0;
  $("#list").replaceChildren(...contracts.map((c) =>
    el("li", {}, el("button", { className: "item" + (c.id === activeId ? " active" : ""), onclick: () => select(c.id) },
      el("span", {}, el("b", { textContent: c.original_name }), el("small", { textContent: `${c.word_count} words · ${when(c.upload_date)}` })),
      el("span", { className: "dot " + c.status, textContent: c.status })))));
}

// ---- upload ----
async function upload(file) {
  if (!file) return;
  banner("");
  const fd = new FormData(); fd.append("file", file);
  try {
    const r = await api("/contracts/upload", { method: "POST", body: fd });
    await loadList(); select(r.id);
  } catch (e) { banner(e.message); }
}
$("#file").onchange = (e) => { upload(e.target.files[0]); e.target.value = ""; };
const drop = $("#drop");
drop.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); $("#file").click(); } });
["dragover", "dragenter"].forEach((t) => drop.addEventListener(t, (e) => { e.preventDefault(); drop.classList.add("over"); }));
["dragleave", "drop"].forEach((t) => drop.addEventListener(t, () => drop.classList.remove("over")));
drop.addEventListener("drop", (e) => { e.preventDefault(); upload(e.dataTransfer.files[0]); });

// ---- report ----
async function select(id) {
  activeId = id; banner("");
  const c = contracts.find((x) => x.id === id);
  $("#welcome").hidden = true; $("#report").hidden = false;
  document.querySelectorAll(".item").forEach((b, i) => b.classList.toggle("active", contracts[i]?.id === id));
  let analysis = null;
  try { analysis = (await api("/analysis/contract/" + id)).analyses[0] || null; } catch (e) { banner(e.message); }
  draw(c, analysis);
}

function head(c, analysis) {
  const right = analysis
    ? el("div", { className: "stamp " + analysis.overall_risk_level }, el("small", { textContent: "Overall risk" }), analysis.overall_risk_level)
    : el("button", { className: "btn", id: "analyse", textContent: "Analyse with Gemini", onclick: () => analyse(c.id) });
  const del = el("button", { className: "btn ghost", textContent: "Delete", onclick: () => remove(c.id) });
  return el("div", { className: "head" },
    el("div", {}, el("h2", { textContent: c.original_name }),
      el("p", { className: "muted", textContent: `${c.page_count} page${c.page_count === 1 ? "" : "s"} · ${c.word_count} words · uploaded ${when(c.upload_date)}` }), el("div", { style: "margin-top:.6rem" }, del)),
    right);
}

function draw(c, a) {
  const out = [head(c, a)];
  if (!a) {
    out.push(el("p", { className: "working", textContent: "Not analysed yet. This takes 10 to 30 seconds." }));
  } else {
    out.push(el("div", { className: "card" }, el("h3", { textContent: "Summary" }), el("p", { className: "summary", textContent: a.summary }), el("span", { className: "type", textContent: a.contract_type })));
    if (a.risk_flags.length) out.push(el("div", { className: "card" }, el("h3", { textContent: `Risks (${a.risk_flags.length})` }),
      a.risk_flags.map((r) => el("div", { className: "risk " + r.risk_level },
        el("header", {}, el("b", { textContent: r.risk_title }), el("span", { className: "lvl", textContent: r.risk_level }), el("span", { className: "ref", textContent: r.clause_reference })),
        el("p", { textContent: r.description }), el("p", { className: "rec", textContent: "Suggested: " + r.recommendation })))));
    if (a.key_clauses.length) out.push(el("div", { className: "card" }, el("h3", { textContent: "Key clauses" }),
      a.key_clauses.map((k) => el("details", {},
        el("summary", {}, k.clause_title, el("span", { className: "std" + (k.is_standard ? "" : " no"), textContent: k.is_standard ? "standard" : "unusual" })),
        el("p", { textContent: k.explanation }), el("blockquote", { textContent: k.clause_text })))));
    if (a.recommendations.length) out.push(el("div", { className: "card" }, el("h3", { textContent: "Recommendations" }), el("ol", { className: "recs" }, a.recommendations.map((r) => el("li", { textContent: r })))));
  }
  $("#report").replaceChildren(...out);
}

async function analyse(id) {
  const btn = $("#analyse"); btn.disabled = true; btn.textContent = "Analysing…"; banner("");
  try {
    const r = await api("/analysis/analyse/" + id, { method: "POST" });
    await loadList(); draw(contracts.find((x) => x.id === id), r.analysis);
  } catch (e) { banner(e.message); await loadList(); btn.disabled = false; btn.textContent = "Analyse with Gemini"; }
}

async function remove(id) {
  if (!confirm("Delete this contract and its analyses?")) return;
  try { await api("/contracts/" + id, { method: "DELETE" }); } catch (e) { return banner(e.message); }
  activeId = null; $("#report").hidden = true; $("#welcome").hidden = false; loadList();
}

loadList();
