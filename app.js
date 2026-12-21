// Renders catalog.json (the file Daintree reads) in the browser, so this page cannot drift from it.
// Names, descriptions and icons come from each plugin's plugin.json at its release tag.
"use strict";
(function () {
  var ORG = "https://github.com/Digital-Frontier-LDA/";
  var RAW = "https://raw.githubusercontent.com/Digital-Frontier-LDA/";
  var grid = document.getElementById("grid");
  var statusEl = document.getElementById("status");
  var countEl = document.getElementById("count");
  var q = document.getElementById("q");
  var catalogUrl = new URL("catalog.json", location.href).href;
  document.getElementById("catalog-url").textContent = catalogUrl;

  document.addEventListener("click", function (ev) {
    var b = ev.target.closest("button[data-copy]");
    if (!b) return;
    var text = b.getAttribute("data-copy-text") || document.getElementById(b.getAttribute("data-copy")).textContent;
    navigator.clipboard.writeText(text).then(function () {
      var old = b.textContent; b.textContent = "Copied"; setTimeout(function () { b.textContent = old; }, 1200);
    });
  });

  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function link(href, text, cls) { var a = el("a", cls, text); a.href = href; a.rel = "noopener"; return a; }
  function valid(e) {
    return e && /^digitalfrontier\.[a-z0-9-]+$/.test(e.id) && /^[0-9a-f]{64}$/.test(e.sha256) &&
      /^[0-9]+\.[0-9]+\.[0-9]+$/.test(e.version) && typeof e.url === "string" && e.url.indexOf(ORG) === 0 &&
      typeof e.repo === "string" && /^https:\/\/github\.com\/Digital-Frontier-LDA\/[A-Za-z0-9._-]+$/.test(e.repo);
  }
  function safePath(p) { p = String(p || "").replace(/^\.\//, ""); return /^[A-Za-z0-9._\/-]+$/.test(p) && p.indexOf("..") < 0 ? p : null; }

  function card(e) {
    var li = el("li", "card");
    li.dataset.search = e.id;
    var head = el("div", "head");
    var icon = el("div", "icon"); icon.setAttribute("aria-hidden", "true");
    var t = el("div");
    var title = el("div", "title", e.id.replace(/^digitalfrontier\./, ""));
    title.appendChild(el("span", "ver", "v" + e.version));
    t.appendChild(title);
    t.appendChild(el("div", "meta", e.id));
    head.appendChild(icon); head.appendChild(t);
    var desc = el("p", "desc", "");
    var deep = "daintree://plugin/install?url=" + encodeURIComponent(e.url) + "&sha256=" + e.sha256;
    var actions = el("div", "actions");
    actions.appendChild(link(deep, "Install in Daintree", "btn primary"));
    actions.appendChild(link(e.url, "Download .dntr", "btn"));
    actions.appendChild(link(e.repo, "Repository", "btn"));
    var sha = el("div", "meta", "SHA-256 " + e.sha256.slice(0, 12) + "…");
    sha.title = e.sha256;
    var copy = el("button", null, "Copy SHA-256"); copy.type = "button";
    copy.setAttribute("data-copy", "x"); copy.setAttribute("data-copy-text", e.sha256);
    actions.appendChild(copy);
    li.appendChild(head); li.appendChild(desc); li.appendChild(sha);
    if (Array.isArray(e.capabilities) && e.capabilities.length) li.appendChild(el("div", "meta", "Capabilities: " + e.capabilities.join(", ")));
    li.appendChild(actions);
    enrich(e, li, title, desc, icon);
    return li;
  }

  function enrich(e, li, title, desc, icon) {
    var repo = e.repo.slice(ORG.length);
    var base = RAW + repo + "/v" + e.version + "/";
    fetch(base + "plugin.json", { credentials: "omit", referrerPolicy: "no-referrer" })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (pj) {
        if (typeof pj.displayName === "string") title.firstChild.textContent = pj.displayName;
        if (typeof pj.description === "string") desc.textContent = pj.description;
        li.dataset.search = [e.id, pj.displayName, pj.description].join(" ").toLowerCase();
        var agents = pj.contributes && Array.isArray(pj.contributes.agents) ? pj.contributes.agents : [];
        var path = agents.length ? safePath(agents[0].iconId) : null;
        if (!path || !/\.svg$/.test(path)) return;
        return fetch(base + path, { credentials: "omit", referrerPolicy: "no-referrer" })
          .then(function (r) { if (!r.ok) throw new Error(r.status); return r.text(); })
          .then(function (svg) {
            // Shown as Daintree shows it: a one-colour silhouette of the mark.
            var url = URL.createObjectURL(new Blob([svg], { type: "image/svg+xml" }));
            var s = el("div", "silhouette");
            s.style.webkitMaskImage = s.style.maskImage = "url(" + url + ")";
            icon.appendChild(s);
          });
      })
      .catch(function () { /* the card still works from catalog.json alone */ });
  }

  function filter() {
    var term = q.value.trim().toLowerCase(), shown = 0;
    Array.prototype.forEach.call(grid.children, function (li) {
      var hit = !term || (li.dataset.search || "").toLowerCase().indexOf(term) >= 0;
      li.hidden = !hit; if (hit) shown++;
    });
    countEl.textContent = shown + " of " + grid.children.length;
  }
  q.addEventListener("input", filter);

  fetch("catalog.json", { cache: "no-cache" })
    .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
    .then(function (cat) {
      var entries = (cat && Array.isArray(cat.entries) ? cat.entries : []).filter(valid);
      entries.sort(function (a, b) { return a.id < b.id ? -1 : 1; });
      entries.forEach(function (e) { grid.appendChild(card(e)); });
      statusEl.hidden = true;
      filter();
    })
    .catch(function (err) { statusEl.textContent = "Could not load catalog.json (" + err.message + ")."; });
})();
