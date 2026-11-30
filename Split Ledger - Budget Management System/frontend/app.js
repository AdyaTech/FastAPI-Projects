const $ = (s) => document.querySelector(s);
let current = null;

function el(tag, props = {}, ...kids) {
  const n = Object.assign(document.createElement(tag), props);
  kids.flat().forEach((k) => n.append(k));
  return n;
}
const inr = (p) => {
  const neg = p < 0, v = Math.abs(p) / 100;
  return (neg ? "-" : "") + "₹" + v.toLocaleString("en-IN", { minimumFractionDigits: v % 1 ? 2 : 0, maximumFractionDigits: 2 });
};
function banner(msg) { const b = $("#banner"); b.textContent = msg || ""; b.hidden = !msg; }
async function api(path, method = "GET", body) {
  let res;
  try {
    res = await fetch(path, { method, headers: body ? { "Content-Type": "application/json" } : {}, body: body ? JSON.stringify(body) : undefined });
  } catch { throw new Error("Cannot reach the server. Is it running?"); }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Please check the form and try again.");
  return data;
}

async function loadGroups() {
  const list = await api("/api/groups");
  $("#groups").replaceChildren(...list.map((g) => el("li", {}, el("button", {
    className: "gitem" + (current && current.id === g.id ? " active" : ""), onclick: () => openGroup(g.id),
  }, el("span", { textContent: g.name }), el("small", { textContent: g.members + " people" })))));
}

async function openGroup(id) {
  try { current = await api("/api/groups/" + id); banner(""); } catch (e) { return banner(e.message); }
  $("#welcome").hidden = true; $("#group").hidden = false;
  render(); loadGroups();
}

function render() {
  const g = current, name = (id) => g.members.find((m) => m.id === id).name;
  const total = g.expenses.reduce((s, e) => s + e.amount, 0);

  // add-expense form
  const desc = el("input", { placeholder: "What was it? e.g. Dinner", required: true, maxLength: 80 });
  const amount = el("input", { type: "number", min: "0.01", step: "0.01", placeholder: "₹ Amount", required: true, className: "num" });
  const paid = el("select", {}, g.members.map((m) => el("option", { value: m.id, textContent: m.name })));
  const checks = g.members.map((m) => el("input", { type: "checkbox", value: m.id, checked: true }));
  const form = el("form", { className: "xform", onsubmit: async (e) => {
    e.preventDefault();
    const ids = checks.filter((c) => c.checked).map((c) => +c.value);
    if (!ids.length) return banner("Pick at least one person to split with.");
    try {
      current = await api(`/api/groups/${g.id}/expenses`, "POST", { description: desc.value, amount: +amount.value, paid_by: +paid.value, split_among: ids });
      banner(""); render(); loadGroups();
    } catch (ex) { banner(ex.message); }
  } },
    el("div", { className: "full" }, desc), amount,
    el("div", {}, el("span", { className: "lbl", textContent: "Paid by" }), paid),
    el("div", { className: "full" }, el("span", { className: "lbl", textContent: "Split equally between" }),
      el("div", { className: "who" }, g.members.map((m, i) => el("label", {}, checks[i], m.name)))),
    el("button", { className: "btn full", type: "submit", textContent: "Add expense" }));

  // expenses
  const exps = g.expenses.length ? g.expenses.map((e) => el("div", { className: "exp" },
    el("div", {}, el("b", { textContent: e.description }),
      el("small", { textContent: `${name(e.paid_by)} paid · split ${Object.keys(e.shares).length} way${Object.keys(e.shares).length > 1 ? "s" : ""}` })),
    el("div", { className: "amt" }, el("span", { className: "num", textContent: inr(e.amount) }),
      el("button", { className: "x", title: "Delete expense", "aria-label": "Delete " + e.description, textContent: "✕", onclick: async () => {
        try { current = await api(`/api/groups/${g.id}/expenses/${e.id}`, "DELETE"); render(); } catch (ex) { banner(ex.message); }
      } })))) : [el("p", { className: "empty", textContent: "No expenses yet." })];

  // balances
  const max = Math.max(1, ...Object.values(g.balances).map(Math.abs));
  const bals = g.members.map((m) => {
    const b = g.balances[m.id], w = (Math.abs(b) / max) * 50;
    return el("div", { className: "bal" }, el("b", { textContent: m.name }),
      el("div", { className: "bar" }, el("i", { style: `background:var(${b < 0 ? "--coral" : "--lime"});width:${w}%;${b < 0 ? "right" : "left"}:50%` })),
      el("span", { className: "num " + (b > 0 ? "pos" : b < 0 ? "neg" : "zero"), textContent: b === 0 ? "settled" : (b > 0 ? "gets " : "owes ") + inr(Math.abs(b)) }));
  });

  // settle up
  const pays = g.settlements.length ? g.settlements.map((s) => el("div", { className: "pay" },
    el("span", {}, el("b", { textContent: name(s.from) }), el("span", { className: "arrow", textContent: "  pays  " }), el("b", { textContent: name(s.to) })),
    el("b", { className: "num", textContent: inr(s.amount) }))) : [el("p", { className: "empty", textContent: "All settled. Nothing to pay." })];

  $("#group").replaceChildren(
    el("div", { className: "head" },
      el("div", {}, el("h2", { textContent: g.name }), el("p", { textContent: g.members.map((m) => m.name).join(", ") })),
      el("div", { className: "total" }, el("b", { className: "num", textContent: inr(total) }), el("span", { textContent: "total spent" }))),
    el("div", { className: "cols" },
      el("div", {}, el("div", { className: "card" }, el("h3", { textContent: "Add an expense" }), form),
        el("div", { className: "card" }, el("h3", { textContent: "Expenses" }), exps)),
      el("div", {}, el("div", { className: "card" }, el("h3", { textContent: "Balances" }), bals),
        el("div", { className: "card" }, el("h3", { textContent: "Settle up" }), pays),
        el("button", { className: "btn ghost", textContent: "Delete group", onclick: async () => {
          if (!confirm("Delete this group and all its expenses?")) return;
          try { await api("/api/groups/" + g.id, "DELETE"); } catch (ex) { return banner(ex.message); }
          current = null; $("#group").hidden = true; $("#welcome").hidden = false; loadGroups();
        } }))));
}

$("#new-group").addEventListener("submit", async (e) => {
  e.preventDefault();
  const members = $("#g-members").value.split(",").map((s) => s.trim()).filter(Boolean);
  try {
    const g = await api("/api/groups", "POST", { name: $("#g-name").value, members });
    e.target.reset(); await openGroup(g.id);
  } catch (ex) { banner(ex.message); }
});

loadGroups().catch((e) => banner(e.message));
