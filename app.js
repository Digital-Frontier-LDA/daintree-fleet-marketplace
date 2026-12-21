// Renders catalog.json (the file Daintree reads) in the browser, so this page cannot drift from it.
// Names, descriptions and icons come from each plugin's plugin.json at its release tag.
"use strict";
(function () {
  var ORG = "https://github.com/Digital-Frontier-LDA/";
  var RAW = "https://raw.githubusercontent.com/Digital-Frontier-LDA/";
  var PINNED = "digitalfrontier.flynn"; // listed first when the catalog has it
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
    var old = b.textContent;
    function flash(msg) { b.textContent = msg; setTimeout(function () { b.textContent = old; }, 1200); }
    if (old === "Copied" || old === "Copy failed") return;
    if (!navigator.clipboard) { flash("Copy failed"); return; }
    navigator.clipboard.writeText(text).then(function () { flash("Copied"); }, function () { flash("Copy failed"); });
  });

  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function link(href, text, cls) { var a = el("a", cls, text); a.href = href; a.rel = "noopener"; return a; }
  // The download must be a .dntr release asset of the entry's own repo, at the entry's version.
  function validUrl(e) {
    var base = e.repo + "/releases/download/v" + e.version + "/";
    return typeof e.url === "string" && e.url.indexOf(base) === 0 && /^[A-Za-z0-9._-]+\.dntr$/.test(e.url.slice(base.length));
  }
  function valid(e) {
    return !!e && /^digitalfrontier\.[a-z0-9-]+$/.test(e.id) && /^[0-9a-f]{64}$/.test(e.sha256) &&
      /^[0-9]+\.[0-9]+\.[0-9]+$/.test(e.version) &&
      typeof e.repo === "string" && /^https:\/\/github\.com\/Digital-Frontier-LDA\/[A-Za-z0-9._-]+$/.test(e.repo) && validUrl(e);
  }
  function safePath(p) { p = String(p || "").replace(/^\.\//, ""); return /^[A-Za-z0-9._\/-]+$/.test(p) && p.indexOf("..") < 0 ? p : null; }

  // Accepts only a self-contained SVG document. It is used as a CSS mask image, where an SVG runs no
  // script and loads nothing; this check also refuses files that try.
  function validSvg(text) {
    if (typeof text !== "string" || text.length > 200000) return false;
    var doc = new DOMParser().parseFromString(text, "image/svg+xml"), root = doc.documentElement;
    if (!root || root.localName !== "svg" || root.namespaceURI !== "http://www.w3.org/2000/svg" || doc.querySelector("parsererror")) return false;
    return Array.prototype.every.call(doc.querySelectorAll("*"), function (n) {
      return !/^(script|foreignObject|iframe|image)$/i.test(n.localName) && Array.prototype.every.call(n.attributes, function (a) {
        return !/^on/i.test(a.localName) && !(a.localName === "href" && a.value.charAt(0) !== "#");
      });
    });
  }
  // The manifest's agent colour, when it is a plain #rgb or #rrggbb.
  function hexColor(c) { return typeof c === "string" && /^#(?:[0-9a-f]{3}|[0-9a-f]{6})$/i.test(c) ? c : null; }
  function chevron() {
    var ns = "http://www.w3.org/2000/svg", s = document.createElementNS(ns, "svg"), p = document.createElementNS(ns, "path");
    s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("class", "chev"); s.setAttribute("aria-hidden", "true");
    p.setAttribute("d", "m9 6 6 6-6 6"); p.setAttribute("fill", "none"); p.setAttribute("stroke", "currentColor");
    p.setAttribute("stroke-width", "2"); p.setAttribute("stroke-linecap", "round"); p.setAttribute("stroke-linejoin", "round");
    s.appendChild(p); return s;
  }
  // engines.daintree as a short label: ">=0.54.0" reads "Daintree ≥ 0.54.0".
  function minDaintree(range) {
    if (typeof range !== "string" || !/^[0-9A-Za-z.<>=^~|* +-]{1,40}$/.test(range)) return null;
    return "Daintree " + range.replace(/>=\s*/g, "≥ ");
  }

  function card(e) {
    var short = e.id.replace(/^digitalfrontier\./, "");
    var li = el("li", "row");
    li.dataset.search = e.id;

    var line = el("div", "line");
    var heading = el("h3");
    var toggle = el("button", "toggle"); toggle.type = "button";
    toggle.setAttribute("aria-expanded", "false"); toggle.setAttribute("aria-controls", "details-" + short);
    var icon = el("span", "icon"); icon.setAttribute("aria-hidden", "true");
    var name = el("span", "name", short);
    toggle.appendChild(chevron()); toggle.appendChild(icon); toggle.appendChild(name);
    heading.appendChild(toggle);
    var deep = "daintree://plugin/install?url=" + encodeURIComponent(e.url) + "&sha256=" + e.sha256;
    var end = el("div", "end");
    end.appendChild(el("span", "tag kind", "Plugin"));
    var install = link(deep, "Install in Daintree", "install");
    install.setAttribute("aria-label", "Install in Daintree: " + short);
    end.appendChild(install);
    line.appendChild(heading); line.appendChild(el("span", "tag", "v" + e.version)); line.appendChild(end);

    var details = el("div", "details"); details.id = "details-" + short; details.hidden = true;
    var desc = el("p", "desc", "");
    var meta = el("div", "meta");
    meta.appendChild(el("span", null, e.id));
    if (Array.isArray(e.capabilities) && e.capabilities.length) meta.appendChild(el("span", null, e.capabilities.join(", ")));
    var sha = el("span", null, "sha256 " + e.sha256.slice(0, 12) + "…");
    sha.title = e.sha256;
    meta.appendChild(sha);
    var links = el("div", "links");
    links.appendChild(link(e.url, "Download .dntr", null));
    links.appendChild(link(e.repo, "Repository", null));
    var copy = el("button", null, "Copy SHA-256"); copy.type = "button";
    copy.setAttribute("data-copy", "x"); copy.setAttribute("data-copy-text", e.sha256);
    links.appendChild(copy);
    details.appendChild(desc); details.appendChild(meta); details.appendChild(links);

    toggle.addEventListener("click", function () {
      var open = details.hidden;
      details.hidden = !open;
      li.classList.toggle("open", open);
      toggle.setAttribute("aria-expanded", String(open));
    });

    li.appendChild(line); li.appendChild(details);
    enrich(e, { li: li, name: name, desc: desc, meta: meta, icon: icon, install: install });
    return li;
  }

  function enrich(e, ui) {
    var repo = e.repo.slice(ORG.length);
    var base = RAW + repo + "/v" + e.version + "/";
    fetch(base + "plugin.json", { credentials: "omit", referrerPolicy: "no-referrer" })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (pj) {
        if (typeof pj.displayName === "string") {
          ui.name.textContent = pj.displayName;
          ui.install.setAttribute("aria-label", "Install in Daintree: " + pj.displayName);
        }
        if (typeof pj.description === "string") ui.desc.textContent = pj.description;
        var agents = pj.contributes && Array.isArray(pj.contributes.agents) ? pj.contributes.agents : [];
        var agent = agents[0] || {};
        var min = minDaintree(pj.engines && pj.engines.daintree);
        if (min) ui.meta.insertBefore(el("span", null, min), ui.meta.firstChild);
        if (typeof agent.id === "string") ui.meta.insertBefore(el("span", null, "agent id " + agent.id), ui.meta.firstChild);
        ui.li.dataset.search = [e.id, pj.displayName, pj.description, agent.id].join(" ").toLowerCase();
        if (q.value) filter();
        var path = safePath(agent.iconId);
        if (!path || !/\.svg$/.test(path)) throw new Error("no icon");
        return fetch(base + path, { credentials: "omit", referrerPolicy: "no-referrer" })
          .then(function (r) { if (!r.ok) throw new Error(r.status); return r.text(); })
          .then(function (svg) {
            if (!validSvg(svg)) throw new Error("invalid icon");
            // Shown as Daintree's picker shows it: a silhouette of the mark in the manifest's colour.
            var s = el("span", "silhouette"), color = hexColor(agent.color);
            s.style.webkitMaskImage = s.style.maskImage = "url(" + URL.createObjectURL(new Blob([svg], { type: "image/svg+xml" })) + ")";
            if (color) s.style.backgroundColor = color;
            ui.icon.appendChild(s);
          });
      })
      .catch(function () {
        // The row still works from catalog.json alone; show an initial instead of the icon.
        ui.icon.textContent = ui.name.textContent.charAt(0).toUpperCase();
      });
  }

  var loaded = false, skipped = 0; // skipped: catalog entries that failed valid()
  function filter() {
    if (!loaded) return; // keep the "Loading" or error message
    var term = q.value.trim().toLowerCase(), shown = 0, total = grid.children.length;
    Array.prototype.forEach.call(grid.children, function (li) {
      var hit = !term || (li.dataset.search || "").toLowerCase().indexOf(term) >= 0;
      li.hidden = !hit; if (hit) shown++;
    });
    countEl.textContent = (term ? shown + " of " + total : String(total)) + (skipped ? " (" + skipped + " invalid skipped)" : "");
    statusEl.hidden = shown > 0;
    statusEl.textContent = shown ? "" : total ? "No agent matches. Try another search." : "catalog.json has no valid entries to show.";
  }
  document.addEventListener("keydown", function (ev) {
    if (ev.key !== "/" || ev.metaKey || ev.ctrlKey || ev.altKey || ev.target === q) return;
    ev.preventDefault(); q.focus();
  });
  q.addEventListener("input", filter);

  fetch("catalog.json", { cache: "no-cache" })
    .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
    .then(function (cat) {
      var all = cat && Array.isArray(cat.entries) ? cat.entries : [];
      var entries = all.filter(valid);
      skipped = all.length - entries.length;
      if (skipped) console.warn("catalog.json: skipped invalid entries", all.filter(function (e) { return !valid(e); }));
      entries.sort(function (a, b) {
        return (b.id === PINNED) - (a.id === PINNED) || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0);
      });
      entries.forEach(function (e) { grid.appendChild(card(e)); });
      loaded = true;
      filter();
    })
    .catch(function (err) { statusEl.textContent = "Could not load catalog.json (" + err.message + ")."; });
})();
