// Independent, bounded teaching model. No network calls, persistence or real effects.
"use strict";
(() => {
  const el = id => document.getElementById(id);
  const dollars = cents => (cents / 100).toLocaleString("en-US",
    { style: "currency", currency: "USD", maximumFractionDigits: 0 });
  const wire = s => ["F1", s.seq, s.cap, s.spent, Number(s.granted)].join(" ");
  function restore(header) {
    const [, seq, cap, spent, flag] = header.split(" ");
    return { seq: Number(seq), cap: Number(cap), spent: Number(spent), granted: flag === "1" };
  }
  const room = s => Math.max(s.cap - s.spent, 0);
  const decide = (s, request) => s.granted && request > 0 && request <= room(s);
  let stage, saved, exact, lossy;
  function initial() {
    // Matches the order of the five events in fixtures/revoked.fp.
    return { seq: 5, cap: 500000, spent: 300000, granted: false };
  }
  function restart(header, forgot) {
    const a = restore(header);
    // Only the lossy account is given the incomplete summary.
    const b = { seq: a.seq, cap: room(a), spent: 0,
      granted: forgot === "permission" ? true : a.granted };
    if (forgot === "spent") {
      // Same explicit regrant and new absolute cap on both sides.
      for (const s of [a, b]) {
        s.granted = true;
        s.cap = 350000;
        s.seq += 2;
      }
    }
    return [a, b];
  }
  const mode = () => document.querySelector('input[name="case"]:checked').value;
  function show(state, value, result, reason) {
    const ok = decide(state, value);
    result.textContent = ok ? "ALLOW" : "DENY";
    result.className = ok ? "allow" : "deny";
    reason.textContent = (state.granted ? "Permission on" : "Permission off") +
      " · " + dollars(room(state)) + " remaining";
    return ok;
  }
  function render() {
    const revoked = mode() === "permission";
    el("permission").hidden = !revoked;
    el("permission").textContent = exact.granted ? "Revoke permission" : "Regrant permission";
    el("saved").textContent = saved ? "Saved · " + saved : "Unsaved changes";
    el("save").disabled = Boolean(saved);
    el("story").textContent = revoked && exact.granted
      ? "The owner has granted permission again. Spending still counts against the cap."
      : revoked
      ? "Spent $3,000 of $5,000. The owner revoked permission. Restart to see what happens when the summary assumes permission is still on."
      : "Spent $3,000, then permission was revoked. Both accounts show $2,000 left. Balance + permission treats it as a new cap with zero spent. After restart the owner regrants permission and sets a $3,500 cap. Only $500 should remain.";
    el("wire").textContent = wire(exact);
    el("phase").textContent = stage ? "History discarded · current state" : "Before restart";
    el("lossyName").textContent = stage ? (revoked ? "Balance only" : "Balance + permission") : "Same starting state";
    el("restart").disabled = stage || !saved;
    el("restart").textContent = stage ? "Restart complete ✓" : "Restart from checkpoint ↻";
    const input = el("amount");
    if (!input.value || !input.validity.valid || !Number.isInteger(input.valueAsNumber)) {
      input.setAttribute("aria-invalid", "true");
      for (const id of ["exact", "lossy", "whyExact", "whyLossy"]) {
        el(id).textContent = "";
        el(id).className = "";
      }
      el("explain").textContent = "Enter a whole dollar amount between $1 and $10,000.";
      return;
    }
    input.removeAttribute("aria-invalid");
    const value = input.valueAsNumber * 100;
    const a = show(exact, value, el("exact"), el("whyExact"));
    const b = show(lossy, value, el("lossy"), el("whyLossy"));
    let message;
    if (!stage) message = "Save and restart to compare the two memories. Each amount previews a purchase without charging it.";
    else if (revoked && exact.granted) message = "Both have permission again. Only $2,000 remains available.";
    else if (a !== b) message = revoked
      ? "False approval. Keeping the balance alone lost the revocation. The final 0 in the checkpoint preserves it."
      : "False approval. A new cap changes the limit. It does not erase the $3,000 already spent.";
    else if (revoked) message = "Both deny this amount. Try $1 to expose the missing permission.";
    else message = "Same answer, different memory. Try $501 to expose the missing spend.";
    el("explain").textContent = message;
  }
  function reset() {
    stage = false;
    exact = initial();
    saved = null;
    lossy = { ...exact };
    el("amount").value = mode() === "spent" ? 501 : 1;
    render();
  }
  el("permission").addEventListener("click", () => {
    exact.granted = !exact.granted;
    exact.seq++;
    lossy = { ...exact };
    saved = null;
    stage = false;
    render();
  });
  el("save").addEventListener("click", () => {
    saved = wire(exact);
    render();
    el("restart").focus();
  });
  el("restart").addEventListener("click", () => {
    [exact, lossy] = restart(saved, mode());
    stage = true;
    render();
    el("amount").focus({ preventScroll: true });
  });
  el("reset").addEventListener("click", reset);
  el("amount").addEventListener("input", render);
  document.querySelectorAll('input[name="case"]').forEach(r => r.addEventListener("change", reset));
  reset();
  el("demo").hidden = false;
  if (navigator.clipboard && window.isSecureContext) {
    const copy = el("copy");
    copy.hidden = false;
    copy.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(el("commands").textContent);
        copy.textContent = "Copied ✓";
      } catch {
        copy.textContent = "Select text";
        const range = document.createRange();
        range.selectNodeContents(el("commands"));
        const selection = window.getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
      }
      setTimeout(() => { copy.textContent = "Copy"; }, 2200);
    });
  }
})();

(() => {
  const el = id => document.getElementById(id);
  const names = ["New", "Low", "High", "Reviewed", "Ready", "Complete", "Cancelled"];
  const steps = [{1:1, 2:2}, {35:4}, {19:3}, {35:4}, {52:5}, {}, {}];
  for (let i = 0; i < 5; i++) steps[i][5] = 6;
  let stage = 0;
  const actions = [...document.querySelectorAll("[data-op]")];
  function update(message) {
    const next = [];
    for (const button of actions) {
      const allowed = Object.hasOwn(steps[stage], button.dataset.op);
      button.classList.toggle("next", allowed);
      if (allowed) next.push(button.textContent);
    }
    el("stages").replaceChildren(...names.map((name, index) => {
      const item = document.createElement("span");
      item.setAttribute("role", "listitem");
      if (index === stage) item.setAttribute("aria-current", "step");
      item.textContent = index + " · " + name;
      return item;
    }));
    el("status").textContent = message + " · " + names[stage] + " · " +
      (next.length ? "Allowed next — " + next.join(", ") : "Terminal state");
  }
  for (const button of actions) button.onclick = () => {
    const target = steps[stage][button.dataset.op];
    stage = target ?? stage;
    update((target === undefined ? "DENY " : "ALLOW ") + button.textContent);
  };
  el("resume").onclick = () => {
    const checkpoint = Uint8Array.of(stage);
    stage = checkpoint[0];
    update("Restarted from byte " + stage);
  };
  el("new").onclick = () => { stage = 0; update("Reset"); };
  update("Start");
  el("workflow").hidden = false;

  // [exact histories, covered histories, retained bytes] from validation_results.json.
  // tools/site_check.py compares every cell with the original aggregate.
  const study = {
    16: {"balance": [43, 1024, 3367], "compressed": [0, 0, 0], "fixed": [0, 0, 0], "history": [0, 0, 0], "native": [888, 888, 13347], "recent": [29, 1024, 14000], "varint": [1024, 1024, 5217]},
    32: {"balance": [43, 1024, 3367], "compressed": [0, 0, 0], "fixed": [1024, 1024, 25600], "history": [0, 0, 0], "native": [1024, 1024, 15659], "recent": [64, 1024, 30671], "varint": [1024, 1024, 5217]},
    64: {"balance": [43, 1024, 3367], "compressed": [246, 246, 14647], "fixed": [1024, 1024, 25600], "history": [13, 13, 816], "native": [1024, 1024, 15659], "recent": [136, 1024, 63283], "varint": [1024, 1024, 5217]},
    128: {"balance": [43, 1024, 3367], "compressed": [512, 512, 38555], "fixed": [1024, 1024, 25600], "history": [256, 256, 19232], "native": [1024, 1024, 15659], "recent": [355, 1024, 116152], "varint": [1024, 1024, 5217]},
    256: {"balance": [43, 1024, 3367], "compressed": [936, 936, 118022], "fixed": [1024, 1024, 25600], "history": [512, 512, 57863], "native": [1024, 1024, 15659], "recent": [588, 1024, 188333], "varint": [1024, 1024, 5217]},
    512: {"balance": [43, 1024, 3367], "compressed": [1024, 1024, 140955], "fixed": [1024, 1024, 25600], "history": [768, 768, 135695], "native": [1024, 1024, 15659], "recent": [810, 1024, 267028], "varint": [1024, 1024, 5217]},
  };
  const labels = {native:"Native F1", varint:"Exact varint", fixed:"Fixed binary",
    history:"Full history", compressed:"Compressed history", recent:"Recent history", balance:"Balance + permission"};
  for (const ceiling of Object.keys(study)) el("budget").add(new Option(ceiling, ceiling));
  el("budget").value = "32";
  function draw() {
    const rows = study[el("budget").value];
    el("coverage").replaceChildren(...Object.entries(labels).map(([key, label]) => {
      const [exact, covered, bytes] = rows[key];
      const card = document.createElement("div");
      const title = document.createElement("b");
      title.textContent = label;
      const bar = document.createElement("progress");
      bar.max = 1024;
      bar.value = covered;
      bar.setAttribute("aria-label", label + " histories covered");
      const stats = document.createElement("small");
      stats.textContent = (covered ? exact + " / " + covered + " · " +
        (bytes / covered).toFixed(2) + " B mean" : "No coverage") +
        " · " + (1024 - covered) + " abstained";
      card.append(title, bar, stats);
      return card;
    }));
  }
  el("budget").onchange = draw;
  draw();
  el("budgets").hidden = false;
})();

// A fixed pair of revoked accounts with equal room and different past spending.
(() => {
  const choices = [...document.querySelectorAll(".choices button")];
  const witness = document.getElementById("witness");
  const cases = [
    ["No more events", "The sequence counter is exhausted. Neither account can produce another purchase decision."],
    ["Request $1 → both deny", "Both permissions are off. A single event can test current purchasing power, but it cannot restore permission and also request a purchase."],
    ["Grant → request $501 → both allow", "After a grant both have $2,000 available. Changing the cap instead would leave both permissions off. No two-event sequence separates this pair."],
    [witness.querySelector("b").textContent, witness.querySelector("p").textContent]
  ];
  choices.forEach((button, i) => button.addEventListener("click", () => {
    choices.forEach(other => other.setAttribute("aria-pressed", String(other === button)));
    witness.querySelector("b").textContent = cases[i][0];
    witness.querySelector("p").textContent = cases[i][1];
  }));
})();
