"use strict";
(() => {
  const find = document.querySelector(".find");
  const base = new URL("guide/", document.currentScript.src);
  const modal = document.createElement("dialog");
  modal.setAttribute("aria-label", "Search the research library");
  modal.innerHTML = `<form method="dialog"><input type="search" aria-label="Search documentation"
    placeholder="Search the paper and guides" autofocus><button>Close</button></form>
    <p role="status"></p><section aria-label="Results"></section>`;
  document.body.append(modal);
  const input = modal.querySelector("input");
  const list = modal.querySelector("section");
  const status = modal.querySelector("p");
  function search() {
    if (!window.fpIndex) return;
    const words = input.value.toLowerCase().trim().split(/\s+/);
    const results = [];
    for (const [slug, title, desc, text] of window.fpIndex) {
      const content = (title + " " + desc + " " + text).toLowerCase();
      if (!words.every(w => content.includes(w))) continue;
      const score = words.filter(w => title.toLowerCase().includes(w)).length;
      const pos = text.toLowerCase().indexOf(words[0]);
      const excerpt = words[0] && pos >= 0 ? (pos > 45 ? "…" : "") +
        text.slice(Math.max(0, pos - 45), pos + 95) + "…" : desc;
      const link = document.createElement("a");
      link.href = new URL(slug + ".html", base);
      const label = document.createElement("b");
      label.textContent = title;
      const small = document.createElement("small");
      small.textContent = excerpt;
      link.append(label, small);
      results.push({score, link});
    }
    status.textContent = results.length ? results.length + " documents · Search runs locally" : "No matches. Try revocation, workflow or proof.";
    list.replaceChildren(...results.sort((a,b) => b.score - a.score).map(r => r.link));
    list.scrollTop = 0;
  }
  find.hidden = false;
  find.onclick = () => {
    modal.showModal();
    input.select();
    if (window.fpIndex) return search();
    status.textContent = "Loading documentation…";
    const script = document.createElement("script");
    script.src = new URL("search.js", base);
    script.onload = search;
    script.onerror = () => {status.textContent = "Search unavailable. Browse the documentation index.";};
    document.head.append(script);
  };
  input.oninput = search;
  input.onkeydown = e => {
    if (e.key === "Escape") { e.preventDefault(); modal.close(); }
    if (e.key === "Enter" || e.key === "ArrowDown") {
      e.preventDefault();
      if (e.key === "Enter") list.firstElementChild?.click();
      else list.firstElementChild?.focus();
    }
  };
  document.addEventListener("keydown", e => {
    if (e.key === "/" && !modal.open && !e.ctrlKey && !e.metaKey &&
        !e.target.matches("input,textarea,select")) {
      e.preventDefault();
      find.click();
    }
  });
  const print = document.querySelector(".print");
  if (print) {
    print.hidden = false;
    print.onclick = () => window.print();
  }
  const sections = [...document.querySelectorAll("article h2, article h3")];
  if (!sections.length) return;
  function track() {
    const percent = 100 * window.scrollY / Math.max(1, document.documentElement.scrollHeight - innerHeight);
    document.documentElement.style.setProperty("--progress", percent + "%");
    const current = sections.filter(h => h.getBoundingClientRect().top < 140).pop();
    for (const a of document.querySelectorAll(".contents a")) {
      if (current && a.hash === "#" + current.id) a.setAttribute("aria-current", "location");
      else a.removeAttribute("aria-current");
    }
  }
  window.addEventListener("scroll", track, {passive:true});
  track();
})();

(() => {
  const copy = document.querySelector(".find-copy");
  if (!copy) return;
  copy.hidden = false;
  copy.onclick = async () => {
    const source = document.querySelector("#bibtex");
    const status = document.querySelector("#copy-status");
    try {
      await navigator.clipboard.writeText(source.textContent);
      status.textContent = "Citation copied.";
    } catch {
      window.getSelection().selectAllChildren(source);
      status.textContent = "Citation selected. Use your device’s Copy command.";
    }
  };
})();
