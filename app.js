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

  // The brand colour from plugin.json, lightened only as far as 3:1 on the icon tile, the floor
  // Daintree's own BrandMark keeps. Without a valid colour the icon stays in the text colour.
  function luminance(rgb) {
    var c = rgb.map(function (v) { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); });
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  }
  var TILE = luminance([0x15, 0x12, 0x11]); // --color-bg-sidebar
  function brandInk(hex) {
    if (typeof hex !== "string" || !/^#[0-9a-f]{6}$/i.test(hex)) return null;
    var base = [1, 3, 5].map(function (i) { return parseInt(hex.slice(i, i + 2), 16); }), rgb = base;
    for (var t = 0.05; (luminance(rgb) + 0.05) / (TILE + 0.05) < 3 && t <= 1; t += 0.05) {
      rgb = base.map(function (v) { return Math.round(v + (255 - v) * t); });
    }
    return "rgb(" + rgb.join(",") + ")";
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
    var icon = el("div", "icon"); icon.setAttribute("aria-hidden", "true");

    var body = el("div");
    var title = el("div", "title");
    var name = el("h3", "name", short);
    title.appendChild(name);
    var desc = el("p", "desc", "");
    var meta = el("div", "meta label");
    meta.appendChild(el("span", null, "v" + e.version));
    meta.appendChild(el("span", null, e.id));
    if (Array.isArray(e.capabilities) && e.capabilities.length) meta.appendChild(el("span", null, e.capabilities.join(", ")));
    var sha = el("span", null, "sha256 " + e.sha256.slice(0, 12) + "…");
    sha.title = e.sha256;
    meta.appendChild(sha);
    body.appendChild(title); body.appendChild(desc); body.appendChild(meta);

    var deep = "daintree://plugin/install?url=" + encodeURIComponent(e.url) + "&sha256=" + e.sha256;
    var actions = el("div", "actions");
    actions.appendChild(link(deep, "Install in Daintree", "btn primary"));
    var links = el("div", "links");
    links.appendChild(link(e.url, "Download .dntr", "quiet"));
    links.appendChild(link(e.repo, "Repository", "quiet"));
    var copy = el("button", "quiet", "Copy SHA-256"); copy.type = "button";
    copy.setAttribute("data-copy", "x"); copy.setAttribute("data-copy-text", e.sha256);
    links.appendChild(copy);
    actions.appendChild(links);

    li.appendChild(icon); li.appendChild(body); li.appendChild(actions);
    enrich(e, { li: li, title: title, name: name, desc: desc, meta: meta, icon: icon });
    return li;
  }

  function enrich(e, ui) {
    var repo = e.repo.slice(ORG.length);
    var base = RAW + repo + "/v" + e.version + "/";
    fetch(base + "plugin.json", { credentials: "omit", referrerPolicy: "no-referrer" })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (pj) {
        if (typeof pj.displayName === "string") ui.name.textContent = pj.displayName;
        if (typeof pj.description === "string") ui.desc.textContent = pj.description;
        var agents = pj.contributes && Array.isArray(pj.contributes.agents) ? pj.contributes.agents : [];
        var agent = agents[0] || {};
        if (typeof agent.id === "string") {
          var pill = el("span", "pill", agent.id); pill.title = "Agent id";
          ui.title.appendChild(pill);
        }
        var min = minDaintree(pj.engines && pj.engines.daintree);
        if (min) ui.meta.insertBefore(el("span", null, min), ui.meta.children[1]);
        ui.li.dataset.search = [e.id, pj.displayName, pj.description, agent.id].join(" ").toLowerCase();
        if (q.value) filter();
        var path = safePath(agent.iconId);
        if (!path || !/\.svg$/.test(path)) throw new Error("no icon");
        return fetch(base + path, { credentials: "omit", referrerPolicy: "no-referrer" })
          .then(function (r) { if (!r.ok) throw new Error(r.status); return r.text(); })
          .then(function (svg) {
            // Shown as Daintree shows it: a one-colour silhouette of the mark.
            var url = URL.createObjectURL(new Blob([svg], { type: "image/svg+xml" }));
            var s = el("div", "silhouette");
            s.style.webkitMaskImage = s.style.maskImage = "url(" + url + ")";
            var ink = brandInk(agent.color);
            if (ink) ui.icon.style.color = ink;
            ui.icon.appendChild(s);
          });
      })
      .catch(function () {
        // The row still works from catalog.json alone; show an initial instead of the icon.
        ui.icon.textContent = ui.name.textContent.charAt(0).toUpperCase();
      });
  }

  function filter() {
    var term = q.value.trim().toLowerCase(), shown = 0, total = grid.children.length;
    Array.prototype.forEach.call(grid.children, function (li) {
      var hit = !term || (li.dataset.search || "").toLowerCase().indexOf(term) >= 0;
      li.hidden = !hit; if (hit) shown++;
    });
    countEl.textContent = term ? shown + " of " + total : String(total);
    if (total) {
      statusEl.hidden = shown > 0;
      statusEl.textContent = shown ? "" : "No agent matches. Try another search.";
    }
  }
  document.addEventListener("keydown", function (ev) {
    if (ev.key !== "/" || ev.metaKey || ev.ctrlKey || ev.altKey || ev.target === q) return;
    ev.preventDefault(); q.focus();
  });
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
