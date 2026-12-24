// Renders catalog.json (the file Daintree reads) in the browser, so this page cannot drift from it.
// Names and descriptions come from each plugin's plugin.json at its release tag, icons from agents/, and who
// makes each agent from page/makers.json.
"use strict";
(function () {
  var ORG = "https://github.com/Digital-Frontier-LDA/";
  var RAW = "https://raw.githubusercontent.com/Digital-Frontier-LDA/";
  var PINNED = "digitalfrontier.flynn"; // listed first when the catalog has it
  var US = "Digital Frontier"; // the maker of every plugin here; of an agent only where makers.json says so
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

  // makers: the maker of each agent by plugin id, or null when the file could not be read.
  function makerOf(makers, id) {
    var m = makers && Object.prototype.hasOwnProperty.call(makers, id) ? makers[id] : null;
    return typeof m === "string" && m.length > 0 && m.length <= 60 ? m : null;
  }

  function card(e, maker) {
    var short = e.id.replace(/^digitalfrontier\./, "");
    var li = el("li", "row");
    li.dataset.search = [e.id, maker].join(" ").toLowerCase();

    var line = el("div", "line");
    var heading = el("h3");
    var toggle = el("button", "toggle"); toggle.type = "button";
    toggle.setAttribute("aria-expanded", "false"); toggle.setAttribute("aria-controls", "details-" + short);
    var icon = el("span", "icon"); icon.setAttribute("aria-hidden", "true");
    var name = el("span", "name", short);
    var img = el("img"); img.alt = ""; img.width = img.height = 28;
    img.addEventListener("error", function () { icon.textContent = name.textContent.charAt(0).toUpperCase(); });
    img.src = "agents/" + short + ".svg";
    icon.appendChild(img);
    var who = el("span", "who"); who.appendChild(name);
    if (maker) who.appendChild(maker === US ? el("span", "ours", "Agent and plugin by us") : el("span", "maker", "by " + maker));
    toggle.appendChild(chevron()); toggle.appendChild(icon); toggle.appendChild(who);
    heading.appendChild(toggle);
    var deep = "daintree://plugin/install?url=" + encodeURIComponent(e.url) + "&sha256=" + e.sha256;
    var end = el("div", "end");
    end.appendChild(el("span", "tag", "v" + e.version));
    var install = link(deep, "Install", "install");
    install.appendChild(el("span", "where", " in Daintree")); // left out on a narrow phone, the label below stays whole
    install.setAttribute("aria-label", "Install in Daintree: " + short);
    end.appendChild(install);
    line.appendChild(heading); line.appendChild(end);

    var details = el("div", "details"); details.id = "details-" + short; details.hidden = true;
    var desc = el("p", "desc", "");
    var meta = el("div", "meta");
    meta.appendChild(el("span", null, "v" + e.version));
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
    enrich(e, maker, { li: li, name: name, desc: desc, meta: meta, install: install });
    return li;
  }

  function enrich(e, maker, ui) {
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
        ui.li.dataset.search = [e.id, maker, pj.displayName, pj.description, agent.id].join(" ").toLowerCase();
        if (q.value) filter();
      })
      .catch(function () {}); // the row still works from catalog.json alone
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

  function json(r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); }
  // The list never waits long for the makers: without them the rows show no maker.
  var makersFile = Promise.race([
    fetch("page/makers.json", { cache: "no-cache" }).then(json).catch(function () { return null; }),
    new Promise(function (done) { setTimeout(done, 3000, null); })
  ]);
  Promise.all([fetch("catalog.json", { cache: "no-cache" }).then(json), makersFile])
    .then(function (got) {
      var cat = got[0], makers = got[1];
      var all = cat && Array.isArray(cat.entries) ? cat.entries : [];
      var entries = all.filter(valid);
      skipped = all.length - entries.length;
      if (skipped) console.warn("catalog.json: skipped invalid entries", all.filter(function (e) { return !valid(e); }));
      entries.sort(function (a, b) {
        return (b.id === PINNED) - (a.id === PINNED) || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0);
      });
      entries.forEach(function (e) { grid.appendChild(card(e, makerOf(makers, e.id))); });
      // Said only when it is true of every row.
      document.getElementById("who").hidden = !entries.length || !entries.every(function (e) { return makerOf(makers, e.id); });
      loaded = true;
      filter();
    })
    .catch(function (err) { statusEl.textContent = "Could not load catalog.json (" + err.message + ")."; });
})();
