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
    el("story").textContent = revoked
      ? "Spent $3,000 of $5,000. The owner revoked permission. Restart to see what happens when the summary assumes permission is still on."
      : "Spent $3,000, then permission was revoked. After restart the owner grants permission and sets a new $3,500 cap. Only $500 should remain.";
    el("wire").textContent = wire(exact);
    el("phase").textContent = stage ? "Restored state" : "Before restart";
    el("lossyName").textContent = stage ? (revoked ? "Balance only" : "Forgot past spending") : "Full history";
    el("restart").disabled = stage;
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
    if (!stage) message = "Both have the revocation. Restart to compare the two saved memories.";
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
    saved = wire(exact);
    lossy = { ...exact };
    el("amount").value = mode() === "spent" ? 501 : 1;
    render();
  }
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
