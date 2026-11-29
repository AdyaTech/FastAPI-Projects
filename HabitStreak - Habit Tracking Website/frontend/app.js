const $ = (s) => document.querySelector(s);
const COLORS = ["#ff7a59", "#7b61ff", "#12b886", "#f59f00", "#e64980", "#228be6"];
const todayISO = () => new Date().toLocaleDateString("en-CA"); // local date as YYYY-MM-DD
let habits = [];

function el(tag, props = {}, ...kids) {
  const n = Object.assign(document.createElement(tag), props);
  kids.flat().forEach((k) => n.append(k));
  return n;
}
function banner(msg) { const b = $("#banner"); b.textContent = msg || ""; b.hidden = !msg; }
async function api(path, method = "GET", body) {
  const url = path + (path.includes("?") ? "&" : "?") + "today=" + todayISO();
  let res;
  try {
    res = await fetch(url, { method, headers: body ? { "Content-Type": "application/json" } : {}, body: body ? JSON.stringify(body) : undefined });
  } catch { throw new Error("Cannot reach the server. Is it running?"); }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Please check the form and try again.");
  return data;
}

function header() {
  const done = habits.filter((h) => h.done_today).length, total = habits.length;
  $("#date").textContent = new Date().toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long" });
  $("#sub").textContent = !total ? "Start with one small habit." : done === total ? "All done for today. Nicely done!" : `${total - done} left to do today.`;
  const r = 44, C = 2 * Math.PI * r, frac = total ? done / total : 0;
  $("#ring").setAttribute("aria-label", `${done} of ${total} habits done today`);
  $("#ring").innerHTML = `<svg width="104" height="104" viewBox="0 0 104 104"><circle cx="52" cy="52" r="${r}" fill="none" stroke="#ffffff44" stroke-width="10"/>
    <circle cx="52" cy="52" r="${r}" fill="none" stroke="#fff" stroke-width="10" stroke-linecap="round" stroke-dasharray="${C}" stroke-dashoffset="${C * (1 - frac)}"/></svg>
    <b>${done}/${total}<small>today</small></b>`;
}

async function toggle(h, day, done) {
  try {
    const updated = await api(`/api/habits/${h.id}/days/${day}`, "PUT", { done });
    habits = habits.map((x) => (x.id === h.id ? updated : x)); banner(""); render();
  } catch (e) { banner(e.message); }
}

function card(h) {
  const today = todayISO();
  const fmt = (d) => new Date(d + "T00:00").toLocaleDateString(undefined, { day: "numeric", month: "short" });
  return el("article", { className: "card", style: `--c:${COLORS[(h.id - 1) % COLORS.length]}` },
    el("button", { className: "check" + (h.done_today ? " done" : ""), "aria-pressed": String(h.done_today), "aria-label": `${h.name}: mark ${h.done_today ? "not done" : "done"} today`,
      onclick: () => toggle(h, today, !h.done_today) }, el("span", { textContent: "✓" })),
    el("div", { className: "meta" },
      el("h2", {}, h.emoji, " ", h.name),
      el("div", { className: "chips" },
        el("span", { className: "chip" + (h.current_streak ? " fire" : ""), textContent: h.current_streak ? `🔥 ${h.current_streak}-day streak` : "No streak yet" }),
        el("span", { className: "chip", textContent: `Best ${h.longest_streak}` }),
        el("span", { className: "chip", textContent: `${h.rate_30}% this month` }),
        el("button", { className: "del", "aria-label": "Delete " + h.name, textContent: "Delete", onclick: async () => {
          if (!confirm(`Delete "${h.name}" and its history?`)) return;
          try { await api("/api/habits/" + h.id, "DELETE"); habits = habits.filter((x) => x.id !== h.id); render(); } catch (e) { banner(e.message); }
        } }))),
    el("div", { className: "heat", role: "group", "aria-label": "Last 12 weeks, click a day to change it" },
      h.history.map((d) => el("button", { className: "cell" + (d.done ? " done" : "") + (d.date === today ? " today" : ""),
        title: `${fmt(d.date)}: ${d.done ? "done" : "not done"}`, "aria-label": `${fmt(d.date)}, ${d.done ? "done" : "not done"}`, onclick: () => toggle(h, d.date, !d.done) }))));
}

function render() {
  header();
  $("#empty").hidden = habits.length > 0;
  $("#list").replaceChildren(...habits.map(card));
}

$("#form").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    const h = await api("/api/habits", "POST", { name: $("#name").value, emoji: $("#emoji").value || "✅" });
    habits.push(h); e.target.reset(); $("#emoji").value = "✅"; banner(""); render();
  } catch (ex) { banner(ex.message); }
});

api("/api/habits").then((list) => { habits = list; render(); }).catch((e) => { banner(e.message); render(); });
