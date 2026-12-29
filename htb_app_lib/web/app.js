(() => {
  const TABS = ["notes", "logs", "tools", "info", "evidence", "files", "report", "convert", "status", "ctf", "help", "lab", "settings", "checklab"];
  const SETTINGS_KEY = "htb-settings";
  // --no-save test mode: settings changes last only for this tab (sessionStorage).
  const NOSAVE = document.documentElement.getAttribute("data-nosave") === "1";
  const store = (() => {
    try { return NOSAVE ? window.sessionStorage : window.localStorage; } catch (err) { return null; }
  })();
  const storeGet = (k) => { try { return store ? store.getItem(k) : null; } catch (err) { return null; } };
  const storeSet = (k, v) => { try { if (store) store.setItem(k, v); } catch (err) { /* ignore */ } };
  const THEMES = [
    { id: "isl", name: "ISL blue", blurb: "Intelligent Systems Lab (default)" },
    { id: "field", name: "Field notebook", blurb: "Copper on dark paper" },
    { id: "phosphor", name: "Phosphor", blurb: "Green terminal on black" },
    { id: "midnight", name: "Midnight", blurb: "Navy and ice blue" },
    { id: "slate", name: "Slate", blurb: "Steel gray, low glare" },
    { id: "ember", name: "Ember", blurb: "Red-amber ICS night" },
    { id: "arctic", name: "Arctic", blurb: "High-contrast cyan" },
    { id: "custom", name: "Custom", blurb: "Pick your own colors" },
  ];
  const DEFAULT_CUSTOM = {
    chassis: "#14110d",
    text: "#efe6d4",
    copper: "#c9843a",
    copperHot: "#e2a45a",
    paper: "#f1e6c8",
    ink: "#231910",
    console: "#0e140f",
  };
  const CUSTOM_CSS_KEYS = [
    "chassis", "panel", "rail", "rule", "paper", "paper-edge", "ink", "muted-ink",
    "copper", "copper-hot", "signal", "warn", "rec", "quiet", "console", "phosphor",
    "blue", "text", "btn-bg", "input-bg", "header-from", "header-to", "rail-active-bg",
    "tape-bg", "tape-line", "paper-pre", "paper-pre-fg", "paper-code", "paper-link",
    "on-accent", "overlay", "tick-rule", "error-text",
  ];
  const DEFAULT_SETTINGS = {
    theme: "isl",
    speedUp: false,
    notesView: "split",
    startTab: "notes",
    logLive: true,
    includeToolNotes: false,
    includeToolCmd: true,
    includeToolFindings: true,
    defaultCategory: "NONE",
    shape: "rounded",
    menu: null,
    idleMinutes: 30,
    warnOnClose: true,
    customColors: DEFAULT_CUSTOM,
  };
  // Side menu: order, group and visibility (Settings → Side menu). Check Lab is managed separately.
  const MENU_GROUPS = [["work", "Work"], ["reference", "Reference"], ["lab", "Lab"]];
  const MENU_NAMES = {
    notes: "Notes", logs: "Logs", tools: "Tools", evidence: "Evidence", files: "Files", report: "Report",
    info: "Tool Info", ctf: "CTF", convert: "Convert", help: "Help", status: "Status", lab: "Lab details",
  };
  // Small line icons for the side menu (drawn here, no icon font or network).
  const RAIL_ICONS = {
    notes: '<path d="M5 4h10l4 4v12H5z"/><path d="M15 4v4h4M8.5 12.5h7M8.5 16h4.5"/>',
    logs: '<rect x="3.5" y="5" width="17" height="14" rx="1.5"/><path d="M7 10l3 2.2L7 14.4M12.5 15h4.5"/>',
    tools: '<path d="M14.5 6.5a3.8 3.8 0 0 0-5 4.6L4.2 16.4a1.6 1.6 0 0 0 2.3 2.3l5.3-5.3a3.8 3.8 0 0 0 4.6-5l-2.3 2.3-2.1-.5-.5-2.1z"/>',
    evidence: '<path d="M4 8h3.5l1.8-2.2h5.4L16.5 8H20v11H4z"/><circle cx="12" cy="13.3" r="3.1"/>',
    files: '<path d="M3.5 6.5h6l2 2h9v10.5h-17z"/>',
    report: '<rect x="6" y="4" width="12" height="16" rx="1.5"/><path d="M9 9h6M9 12.5h6M9 16h3.5"/>',
    info: '<path d="M5 5.5A1.5 1.5 0 0 1 6.5 4H18v14H6.5A1.5 1.5 0 0 0 5 19.5z"/><path d="M5 19.5A1.5 1.5 0 0 0 6.5 21H18v-3"/>',
    ctf: '<path d="M6 21V4M6 4.5h11l-2.2 4 2.2 4H6"/>',
    convert: '<path d="M5 8.5h13l-3-3M19 15.5H6l3 3"/>',
    help: '<circle cx="12" cy="12" r="8.5"/><path d="M9.6 9.6a2.5 2.5 0 1 1 3.4 2.3c-.6.3-1 .8-1 1.5v.4M12 16.8v.2"/>',
    status: '<path d="M3.5 12h3.8l2-5 4.2 10 2-5h5"/>',
    lab: '<circle cx="12" cy="12" r="7.5"/><circle cx="12" cy="12" r="2.2"/><path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3"/>',
    settings: '<path d="M4 7h9M17 7h3M4 17h4M12 17h8"/><circle cx="15" cy="7" r="2"/><circle cx="10" cy="17" r="2"/>',
    checklab: '<path d="M12 3.5l7 2.8v5.5c0 4-3 7-7 8.7-4-1.7-7-4.7-7-8.7V6.3z"/><path d="M9 12l2.1 2.1L15.2 10"/>',
  };
  const railIcon = (id) => `<svg class="rail-ico" viewBox="0 0 24 24" aria-hidden="true">${RAIL_ICONS[id] || ""}</svg>`;
  const CHEVRON = '<svg class="rail-chev" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 10l5 5 5-5"/></svg>';
  const DEFAULT_MENU = [
    ["notes", "work"], ["logs", "work"], ["tools", "work"], ["evidence", "work"], ["files", "work"], ["report", "work"],
    ["info", "reference"], ["ctf", "reference"], ["convert", "reference"], ["help", "reference"],
    ["status", "lab"], ["lab", "lab"],
  ].map(([id, group]) => ({ id, group, hidden: false }));
  const CATS = ["NONE", "RECON", "ENUMERATION", "FINDING", "DEAD END", "FOOTHOLD", "PRIVESC", "FLAG", "TOOL", "OTHER"];

  const $ = (id) => document.getElementById(id);
  const state = {
    dirty: false,
    category: "NONE",
    logOffset: 0,
    logName: "session.log",
    tools: [],
    currentTool: null,
    follow: true,
    setupSeeded: false,
    labChosen: false,
    labPick: "",
    toolsLoaded: false,
    reportDirty: false,
    cmdDirty: false,
    toolRunning: false,
    applyingPreview: false,
    lastOutFile: "",
    osName: "",
    openLabKey: "",
    labCheckEnabled: false,
  };

  const THEME_SWATCH = {
    isl: ["#070d1a", "#2b65ac", "#eaf0f8"],
    field: ["#14110d", "#c9843a", "#f1e6c8"],
    phosphor: ["#07110b", "#3dff7a", "#d7f0d0"],
    midnight: ["#0b1220", "#5b8def", "#e8eef8"],
    slate: ["#1a1d21", "#a8b3c2", "#eceff3"],
    ember: ["#140b0a", "#e85d3a", "#f6e4d4"],
    arctic: ["#0a1214", "#2ee6d6", "#e8f7f6"],
    custom: ["#2a2a2a", "#c9843a", "#efe6d4"],
  };

  function parseHex(h) {
    let s = String(h || "").replace("#", "").trim();
    if (s.length === 3) s = s[0] + s[0] + s[1] + s[1] + s[2] + s[2];
    if (!/^[0-9a-fA-F]{6}$/.test(s)) return { r: 20, g: 17, b: 13 };
    return { r: parseInt(s.slice(0, 2), 16), g: parseInt(s.slice(2, 4), 16), b: parseInt(s.slice(4, 6), 16) };
  }
  function rgbHex(r, g, b) {
    const c = (n) => Math.max(0, Math.min(255, n | 0)).toString(16).padStart(2, "0");
    return "#" + c(r) + c(g) + c(b);
  }
  function mixHex(a, b, t) {
    const pa = parseHex(a), pb = parseHex(b);
    const m = (x, y) => Math.round(x + (y - x) * t);
    return rgbHex(m(pa.r, pb.r), m(pa.g, pb.g), m(pa.b, pb.b));
  }
  function luma(h) {
    const p = parseHex(h);
    return (p.r * 299 + p.g * 587 + p.b * 114) / 1000;
  }
  function deriveCustomTheme(raw) {
    const c = Object.assign({}, DEFAULT_CUSTOM, raw || {});
    const chassis = c.chassis, text = c.text, copper = c.copper;
    const hot = c.copperHot || c["copper-hot"] || DEFAULT_CUSTOM.copperHot;
    const paper = c.paper, ink = c.ink, consoleBg = c.console;
    const dark = luma(chassis) < 140;
    return {
      chassis,
      panel: mixHex(chassis, text, dark ? 0.08 : 0.1),
      rail: mixHex(chassis, "#000000", 0.28),
      rule: mixHex(copper, chassis, 0.55),
      paper,
      "paper-edge": mixHex(paper, ink, 0.22),
      ink,
      "muted-ink": mixHex(ink, paper, 0.42),
      copper,
      "copper-hot": hot,
      signal: hot,
      warn: "#c45c3e",
      rec: copper,
      quiet: mixHex(text, chassis, 0.42),
      console: consoleBg,
      phosphor: mixHex(hot, "#ffffff", 0.28),
      blue: hot,
      text,
      "btn-bg": mixHex(chassis, text, 0.12),
      "input-bg": mixHex(chassis, "#000000", 0.18),
      "header-from": mixHex(chassis, text, 0.07),
      "header-to": chassis,
      "rail-active-bg": mixHex(chassis, copper, 0.16),
      "tape-bg": mixHex(chassis, "#000000", 0.16),
      "tape-line": mixHex(copper, chassis, 0.55),
      "paper-pre": mixHex(ink, paper, 0.12),
      "paper-pre-fg": paper,
      "paper-code": mixHex(paper, ink, 0.14),
      "paper-link": copper,
      "on-accent": luma(copper) > 160 ? chassis : "#1a120c",
      overlay: "rgba(0,0,0,0.82)",
      "tick-rule": mixHex(copper, chassis, 0.55),
      "error-text": "#f0a090",
    };
  }
  function clearCustomProperties() {
    CUSTOM_CSS_KEYS.forEach((k) => document.documentElement.style.removeProperty("--" + k));
  }
  function applyCustomColors(raw) {
    const derived = deriveCustomTheme(raw);
    const root = document.documentElement;
    root.setAttribute("data-theme", "custom");
    Object.entries(derived).forEach(([k, v]) => root.style.setProperty("--" + k, v));
    storeSet("htb-theme-vars", JSON.stringify(derived));
    document.querySelectorAll("#custom-colors [data-cvar]").forEach((input) => {
      const c = Object.assign({}, DEFAULT_CUSTOM, raw || {});
      if (c[input.dataset.cvar]) input.value = c[input.dataset.cvar];
    });
  }

  function loadSettings() {
    let stored = {};
    try { stored = JSON.parse(storeGet(SETTINGS_KEY) || "{}") || {}; } catch (err) { stored = {}; }
    if (stored.speedUp == null) {
      stored.speedUp = storeGet("htb-speed-up") === "1";
    }
    const next = Object.assign({}, DEFAULT_SETTINGS, stored);
    next.customColors = Object.assign({}, DEFAULT_CUSTOM, stored.customColors || {});
    return next;
  }

  function saveSettings(partial) {
    const cur = loadSettings();
    const next = Object.assign({}, cur, partial);
    if (partial && partial.customColors) {
      next.customColors = Object.assign({}, cur.customColors, partial.customColors);
    }
    storeSet(SETTINGS_KEY, JSON.stringify(next));
    return next;
  }

  function menuConfig(s) {
    const saved = Array.isArray(s && s.menu) ? s.menu : [];
    const groups = MENU_GROUPS.map((g) => g[0]);
    const out = [];
    saved.forEach((m) => {
      if (!m || !MENU_NAMES[m.id] || out.some((x) => x.id === m.id)) return;
      out.push({ id: m.id, group: groups.includes(m.group) ? m.group : "work", hidden: !!m.hidden });
    });
    DEFAULT_MENU.forEach((d) => { if (!out.some((x) => x.id === d.id)) out.push(Object.assign({}, d)); });
    return out;
  }
  function decorateRailButton(btn) {
    if (btn.querySelector(".rail-ico")) return;
    const id = btn.dataset.tab;
    const label = btn.textContent.trim();
    btn.innerHTML = `${railIcon(id)}<span class="rail-label">${escapeHtml(label)}</span>`;
    if (id === "settings") btn.insertAdjacentHTML("beforeend", '<small class="rail-sub">this browser</small>');
  }
  function renderRail(cfg) {
    const rail = document.querySelector(".rail");
    if (!rail) return;
    const s = loadSettings();
    const collapsed = Array.isArray(s.railCollapsed) ? s.railCollapsed : [];
    const check = rail.querySelector(".rail-check");
    const pinned = rail.querySelector('.rail-btn[data-tab="settings"]');
    rail.querySelectorAll(".rail-btn").forEach(decorateRailButton);
    rail.querySelectorAll(".rail-group").forEach((p) => p.remove());
    MENU_GROUPS.forEach(([gid, label]) => {
      const items = cfg.filter((m) => m.group === gid);
      if (!items.length) return;
      const isCollapsed = collapsed.includes(gid);
      const head = document.createElement("button");
      head.type = "button";
      head.className = "rail-group" + (isCollapsed ? " collapsed" : "");
      head.dataset.group = gid;
      head.setAttribute("aria-expanded", isCollapsed ? "false" : "true");
      head.title = isCollapsed ? `Show the ${label} tabs` : `Fold away the ${label} tabs`;
      head.innerHTML = `<span>${label}</span>${CHEVRON}`;
      if (items.every((m) => m.hidden)) head.classList.add("hidden");
      rail.appendChild(head);
      items.forEach((m) => {
        const btn = rail.querySelector(`.rail-btn[data-tab="${m.id}"]`);
        if (!btn) return;
        btn.classList.toggle("menu-hidden", !!m.hidden);
        btn.classList.toggle("folded", isCollapsed);
        btn.classList.toggle("compact", gid === "reference");
        rail.appendChild(btn);
      });
      if (gid === "lab" && check) {
        check.classList.toggle("folded", isCollapsed);
        rail.appendChild(check);
      }
    });
    if (pinned) {
      pinned.classList.add("rail-pin");
      pinned.classList.remove("menu-hidden", "folded", "compact");
      rail.appendChild(pinned);
    }
    const active = document.querySelector(".rail-btn.active");
    if (active && active.classList.contains("menu-hidden")) setTab("notes");
  }
  function toggleRailGroup(gid) {
    const s = loadSettings();
    const cur = Array.isArray(s.railCollapsed) ? s.railCollapsed.slice() : [];
    const at = cur.indexOf(gid);
    if (at >= 0) cur.splice(at, 1); else cur.push(gid);
    const next = saveSettings({ railCollapsed: cur });
    renderRail(menuConfig(next));
    const head = document.querySelector(`.rail-group[data-group="${gid}"]`);
    if (head) head.focus();
  }
  // Tabs in the order the menu shows them (for Ctrl+1–9).
  function visibleTabOrder() {
    return [...document.querySelectorAll(".rail .rail-btn[data-tab]")]
      .filter((b) => !b.classList.contains("menu-hidden") && !b.classList.contains("hidden"))
      .map((b) => b.dataset.tab);
  }
  function renderMenuEditor() {
    const box = $("menu-editor");
    if (!box) return;
    const cfg = menuConfig(loadSettings());
    box.innerHTML = MENU_GROUPS.map(([gid, label]) => {
      const items = cfg.filter((m) => m.group === gid);
      const rows = items.map((m, i) => {
        const name = MENU_NAMES[m.id];
        const opts = MENU_GROUPS.map(([g, l]) => `<option value="${g}"${g === m.group ? " selected" : ""}>${l}</option>`).join("");
        return `<div class="menu-row${m.hidden ? " is-hidden" : ""}" data-id="${m.id}">
          <span class="menu-name">${escapeHtml(name)}</span>
          <select data-act="group" aria-label="Group for ${escapeHtml(name)}">${opts}</select>
          <button type="button" class="move" data-act="up" aria-label="Move ${escapeHtml(name)} up"${i === 0 ? " disabled" : ""}>▲</button>
          <button type="button" class="move" data-act="down" aria-label="Move ${escapeHtml(name)} down"${i === items.length - 1 ? " disabled" : ""}>▼</button>
          <label class="check"><input type="checkbox" data-act="show"${m.hidden ? "" : " checked"} /> Show</label>
        </div>`;
      }).join("") || '<p class="menu-group-empty">No tabs in this group.</p>';
      return `<div class="menu-group"><h3>${label}</h3>${rows}</div>`;
    }).join("");
  }
  function updateMenu(id, act, value) {
    const cfg = menuConfig(loadSettings());
    const item = cfg.find((m) => m.id === id);
    if (!item) return;
    if (act === "show") item.hidden = !value;
    if (act === "group") {
      cfg.splice(cfg.indexOf(item), 1);
      item.group = value;
      cfg.push(item);
    }
    if (act === "up" || act === "down") {
      const same = cfg.filter((m) => m.group === item.group);
      const pos = same.indexOf(item);
      const other = same[act === "up" ? pos - 1 : pos + 1];
      if (other) {
        const a = cfg.indexOf(item), b = cfg.indexOf(other);
        cfg[a] = other; cfg[b] = item;
      }
    }
    const s = saveSettings({ menu: cfg });
    renderRail(menuConfig(s));
    renderMenuEditor();
    const row = document.querySelector(`.menu-row[data-id="${id}"] [data-act="${act}"]`);
    if (row && !row.disabled) row.focus();
  }

  function applyTheme(id, colors) {
    const theme = THEMES.some((t) => t.id === id) ? id : "isl";
    const panel = $("custom-colors");
    if (theme === "custom") {
      applyCustomColors(colors || loadSettings().customColors);
      if (panel) panel.classList.remove("hidden");
    } else {
      clearCustomProperties();
      document.documentElement.setAttribute("data-theme", theme);
      if (panel) panel.classList.add("hidden");
    }
    document.querySelectorAll(".theme-card").forEach((card) => {
      card.classList.toggle("active", card.dataset.theme === theme);
    });
    return theme;
  }

  function applyNotesView(mode) {
    const wrap = $("notes-split");
    if (!wrap) return;
    const allowed = ["split", "write", "nice"];
    if (!allowed.includes(mode)) mode = "split";
    wrap.classList.remove("mode-split", "mode-write", "mode-nice");
    wrap.classList.add("mode-" + mode);
    document.querySelectorAll("[data-notes-view]").forEach((b) => {
      b.classList.toggle("active", b.getAttribute("data-notes-view") === mode);
    });
  }

  function fillSettingsForm(s) {
    if ($("set-start-tab")) $("set-start-tab").value = s.startTab;
    if ($("set-notes-view")) $("set-notes-view").value = s.notesView;
    if ($("set-shape")) $("set-shape").value = s.shape === "square" ? "square" : "rounded";
    if ($("set-idle")) $("set-idle").value = String(Number(s.idleMinutes) || 0);
    if ($("set-warn-close")) $("set-warn-close").checked = s.warnOnClose !== false;
    if ($("set-category")) $("set-category").value = s.defaultCategory;
    if ($("set-speed-up")) $("set-speed-up").checked = !!s.speedUp;
    if ($("set-log-live")) $("set-log-live").checked = !!s.logLive;
    if ($("set-tool-notes")) $("set-tool-notes").checked = !!s.includeToolNotes;
    if ($("set-tool-cmd")) $("set-tool-cmd").checked = !!s.includeToolCmd;
    if ($("set-tool-findings")) $("set-tool-findings").checked = !!s.includeToolFindings;
    if ($("speed-up")) $("speed-up").checked = !!s.speedUp;
    if ($("log-live")) $("log-live").checked = !!s.logLive;
  }

  function applySettings(s) {
    applyTheme(s.theme, s.customColors);
    document.documentElement.setAttribute("data-shape", s.shape === "square" ? "square" : "rounded");
    renderRail(menuConfig(s));
    renderMenuEditor();
    applyNotesView(s.notesView);
    fillSettingsForm(s);
    state.category = CATS.includes(s.defaultCategory) ? s.defaultCategory : "NONE";
  }

  function renderThemeGrid() {
    const grid = $("theme-grid");
    if (!grid) return;
    const current = loadSettings().theme;
    grid.innerHTML = THEMES.map((t) => {
      const sw = (THEME_SWATCH[t.id] || []).map((c) => `<i style="background:${c}"></i>`).join("");
      return `<button type="button" class="theme-card${t.id === current ? " active" : ""}" data-theme="${t.id}">
        <span class="theme-swatch">${sw}</span>
        <span class="name">${escapeHtml(t.name)}</span>
        <span class="blurb">${escapeHtml(t.blurb)}</span>
      </button>`;
    }).join("");
  }

  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    }[c]));
  }

  function renderMarkdown(src) {
    const fences = [];
    let text = String(src || "").replace(/```(\w*)\n([\s\S]*?)```/g, (_, lang, code) => {
      const i = fences.length;
      fences.push(
        `<pre><div class="code-lang">${escapeHtml(lang)}</div><code>${escapeHtml(code.replace(/\n$/, ""))}</code></pre>`
      );
      return `\0F${i}\0`;
    });
    const lines = text.split("\n");
    const out = [];
    let list = null;
    const flushList = () => {
      if (list) {
        out.push(`<ul>${list.join("")}</ul>`);
        list = null;
      }
    };
    // Lines next to each other stay one block with line breaks (like the editor);
    // a blank line starts a new block, and each extra blank line adds space.
    let para = null;
    let blankRun = 0;
    const flushPara = () => {
      if (para) {
        out.push(`<p>${para.join("<br>")}</p>`);
        para = null;
      }
    };
    const flushAll = () => { flushPara(); flushList(); };
    const mediaSrc = (src) => {
      if (/^(https?:|data:|\/api\/)/i.test(src)) return src;
      return "/api/media?path=" + encodeURIComponent(src);
    };
    const inline = (s) => escapeHtml(s)
      .replace(/!\[([^\]]*)\]\(([^)]+)\)/g, (_, alt, src) =>
        `<img alt="${alt}" src="${mediaSrc(src.replace(/&amp;/g, "&"))}">`)
      .replace(/\[([^\]]+)\]\(([^)]+)\)/g, (_, label, href) =>
        `<a href="${href}" target="_blank" rel="noopener">${label}</a>`)
      .replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
      .replace(/\*([^*]+)\*/g, "<em>$1</em>");
    for (const line of lines) {
      if (line.trim()) blankRun = 0;
      const fence = line.match(/^\0F(\d+)\0$/);
      if (fence) {
        flushAll();
        out.push(fences[Number(fence[1])]);
        continue;
      }
      if (/^---+$/.test(line.trim())) {
        flushAll();
        out.push("<hr>");
        continue;
      }
      if (line.trim() === "<small>") {
        flushAll();
        out.push('<div class="hint-list">');
        continue;
      }
      if (line.trim() === "</small>") {
        flushAll();
        out.push("</div>");
        continue;
      }
      const h = line.match(/^\s*(#{1,6})\s*(.*)$/);
      if (h) {
        flushAll();
        out.push(`<h${h[1].length}>${inline(h[2])}</h${h[1].length}>`);
        continue;
      }
      const li = line.match(/^\s*[-*]\s+(.*)$/);
      if (li) {
        flushPara();
        list = list || [];
        list.push(`<li>${inline(li[1])}</li>`);
        continue;
      }
      if (!line.trim()) {
        flushAll();
        blankRun += 1;
        if (blankRun > 1) out.push('<div class="md-gap"></div>');
        continue;
      }
      flushList();
      para = para || [];
      para.push(inline(line));
    }
    flushAll();
    return out.join("\n");
  }

  let connFailures = 0;
  function setConnLost(lost) {
    const bar = $("conn-bar");
    if (bar) bar.classList.toggle("hidden", !lost);
  }
  async function api(path, opts) {
    let res;
    try {
      res = await fetch(path, opts);
    } catch (err) {
      connFailures += 1;
      if (connFailures >= 2) setConnLost(true);
      throw new Error("HTB Helper isn't responding. Is its terminal still open?");
    }
    if (connFailures) {
      connFailures = 0;
      setConnLost(false);
    }
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const err = new Error(data.error || res.statusText);
      err.needsAck = !!data.needs_ack;
      err.headline = data.headline || "";
      err.detail = data.message || data.error || "";
      throw err;
    }
    return data;
  }

  function applyLabCheckChrome() {
    const on = !!state.labCheckEnabled;
    const rail = document.querySelector(".rail-btn.rail-check");
    const wrap = $("meta-lab-wrap");
    if (rail) rail.classList.toggle("hidden", !on);
    if (wrap) wrap.classList.toggle("hidden", !on);
  }

  function setTab(name) {
    if (name === "checklab" && !state.labCheckEnabled) name = "help";
    TABS.forEach((tab) => {
      $(`tab-${tab}`).classList.toggle("active", tab === name);
      document.querySelector(`[data-tab="${tab}"]`).classList.toggle("active", tab === name);
    });
    if (name === "logs") {
      refreshLogs(true).catch(() => {});
      refreshTerminals().catch(() => {});
    }
    if (name === "files") refreshFiles();
    if (name === "evidence") refreshEvidence();
    if (name === "status") {
      refreshStatus();
      if (!$("validate-out").textContent.trim()) setTimeout(() => $("btn-validate").click(), 0);
    }
    updateScrollNav();
    if (name === "checklab") loadApprovedLabs();
    if (name === "info") renderInfo();
    if (name === "ctf") renderCtf();
    if (name === "tools" && !state.toolsLoaded) loadTools();
    if (name === "report" && !state.reportDirty) loadReport();
    if (name === "lab") {
      api("/api/state").then((data) => fillLabConfig(data.config || {})).catch(() => {});
    }
  }

  function insertAtCursor(textarea, text, cursorOffset) {
    const start = textarea.selectionStart;
    const end = textarea.selectionEnd;
    const before = textarea.value.slice(0, start);
    const after = textarea.value.slice(end);
    textarea.value = before + text + after;
    const pos = start + (cursorOffset == null ? text.length : cursorOffset);
    textarea.setSelectionRange(pos, pos);
    textarea.focus();
    if (textarea.id === "notes-editor") onNotesInput();
    if (textarea.id === "report-editor") onReportInput();
  }

  function onNotesInput() {
    state.dirty = true;
    $("save-state").textContent = "unsaved";
    $("notes-preview").innerHTML = renderMarkdown($("notes-editor").value);
    drawTape($("notes-editor").value);
  }

  function drawTape(text) {
    const stamps = [...text.matchAll(/^\[(\d{2}:\d{2})\]/gm)].map((m) => m[1]);
    $("tape").innerHTML = stamps.map((s, i) => (
      `<button type="button" data-i="${i}" title="Go to this note">${escapeHtml(s)}</button>`
    )).join("");
  }

  function scrollEditorTo(ta, pos) {
    const lh = parseFloat(getComputedStyle(ta).lineHeight) || 20;
    const line = ta.value.slice(0, pos).split("\n").length;
    ta.scrollTop = Math.max(0, line * lh - ta.clientHeight / 2);
  }

  // Put "[HH:MM] [TAG] " on its own line where you are typing (or at the end if you
  // haven't clicked into the notes yet), and leave the cursor right after it.
  async function stampNote(category) {
    const ta = $("notes-editor");
    const data = await api("/api/notes/stamp", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ category, text: ta.value }),
    });
    const value = ta.value;
    let pos = state.notesCaret == null ? value.length : Math.min(state.notesCaret, value.length);
    const lineEnd = value.indexOf("\n", pos);
    pos = lineEnd === -1 ? value.length : lineEnd;
    const before = value.slice(0, pos);
    const stamp = String(data.heading || "").replace(/^\n+/, "");
    const text = (before === "" || before.endsWith("\n") ? "" : "\n") + stamp;
    ta.value = before + text + value.slice(pos);
    const caret = before.length + text.length;
    ta.focus();
    ta.setSelectionRange(caret, caret);
    state.notesCaret = caret;
    scrollEditorTo(ta, caret);
    onNotesInput();
    ta.classList.add("just-stamped");
    setTimeout(() => ta.classList.remove("just-stamped"), 700);
  }

  async function saveNotes() {
    await api("/api/notes", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: $("notes-editor").value }),
    });
    state.dirty = false;
    $("save-state").textContent = "saved";
  }

  function applyNotesText(text) {
    state.notesCaret = null;
    $("notes-editor").value = text || "";
    state.dirty = false;
    $("save-state").textContent = "saved";
    $("notes-preview").innerHTML = renderMarkdown(text || "");
    drawTape(text || "");
  }

  async function loadNotes() {
    const data = await api("/api/notes");
    applyNotesText(data.text || "");
  }

  function whenWorked(epoch) {
    if (!epoch) return "not started";
    const d = new Date(epoch * 1000);
    const now = new Date();
    const day = (x) => new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime();
    const diff = Math.round((day(now) - day(d)) / 86400000);
    const hm = d.toTimeString().slice(0, 5);
    if (diff === 0) return "today " + hm;
    if (diff === 1) return "yesterday " + hm;
    if (diff < 7) return diff + " days ago";
    return d.toISOString().slice(0, 10);
  }
  function labsByRecent(labs) {
    return (labs || []).slice().sort((a, b) => (b.updated || 0) - (a.updated || 0));
  }
  function renderLabCards(labs) {
    const box = $("lab-cards");
    if (!box) return;
    const key = JSON.stringify(labs.map((l) => [l.id, l.updated, l.current, l.target_ip]));
    if (box.dataset.key === key) return;
    box.dataset.key = key;
    box.innerHTML = labsByRecent(labs).map((lab) => {
      const port = lab.target_port ? ":" + lab.target_port : "";
      return `<button type="button" class="lab-card" role="listitem" data-lab="${escapeHtml(lab.id)}">
        <span class="lc-name">${escapeHtml(lab.machine_name || lab.id)}${lab.current ? '<span class="lc-badge">last open</span>' : ""}</span>
        <span class="lc-meta">${escapeHtml(lab.student_id || "")} · ${escapeHtml((lab.target_ip || "") + port)} · ${escapeHtml(whenWorked(lab.updated))}</span>
        <span class="lc-go">Open →</span>
      </button>`;
    }).join("");
  }

  function fillLabSelect(labs, current) {
    const sel = $("lab-select");
    const block = $("existing-labs-block");
    state.labs = labs || [];
    if (!labs || !labs.length) {
      block.classList.add("hidden");
      sel.innerHTML = "";
      return;
    }
    renderLabCards(labs);
    block.classList.remove("hidden");
    const keep = state.labPick || sel.value;
    sel.innerHTML = labs.map((lab) => {
      const label = lab.machine_name || lab.id;
      return `<option value="${escapeHtml(lab.id)}">${escapeHtml(label)}</option>`;
    }).join("");
    if (keep && labs.some((lab) => lab.id === keep)) sel.value = keep;
    else if (current) sel.value = current;
  }

  async function refreshState() {
    const data = await api("/api/state");
    fillLabSelect(data.labs || [], data.current_lab);
    state.currentLab = data.current_lab || "";
    $("btn-dismiss-setup").classList.toggle("hidden", !data.configured);
    if (state.labChosen) {
      $("setup-overlay").classList.add("hidden");
    } else {
      $("setup-overlay").classList.remove("hidden");
    }
    if (!state.setupSeeded) {
      const c = data.config || {};
      const form = $("setup-form");
      if (c.student_id && c.student_id !== "YOUR_STUDENT_ID") form.student_id.value = c.student_id;
      if (c.machine_name && c.machine_name !== "MachineName") form.machine_name.value = c.machine_name;
      if (c.target_ip && c.target_ip !== "10.10.10.10") form.target_ip.value = c.target_ip;
      if (c.target_port) form.target_port.value = c.target_port;
      if (c.research_project) form.research_project.value = c.research_project;
      state.setupSeeded = true;
    }
    if (data.os_name) state.osName = data.os_name;
    if ($("zip-my-data-wrap")) $("zip-my-data-wrap").classList.toggle("hidden", !data.my_data);
    $("meta-machine").textContent = (data.config && data.config.machine_name) || "—";
    if ($("lab-folder-name")) {
      const folder = data.workspace ? String(data.workspace).split(/[\\/]/).filter(Boolean).pop() : "";
      $("lab-folder-name").textContent = folder ? "machines/" + folder + "/" : "machines/…";
    }
    $("meta-target").textContent = (data.config && data.config.target_ip) || "—";
    $("meta-port").textContent = (data.config && data.config.target_port) || "—";
    state.labCheckEnabled = !!data.lab_check_enabled;
    applyLabCheckChrome();
    if (state.labCheckEnabled) syncOpenLabMark((data.config && data.config.machine_name) || "");

    let sessionLabel = "idle";
    if (data.session_active && data.session_paused) sessionLabel = "PAUSED";
    else if (data.session_active) sessionLabel = "LIVE";
    else if (data.session_log) sessionLabel = "ended";
    $("meta-session").textContent = sessionLabel;
    $("btn-session-menu").textContent = "Session " + sessionLabel + " ▾";
    $("session-menu-hint").textContent = data.session_active
      ? (data.session_paused ? "Logging is paused. Terminal still works." : "Logging every command in this terminal.")
      : "No live session. Start with ./htb (not --gui-only).";
    $("rec-dot").classList.toggle("live", !!data.session_active && !data.session_paused);
    if (data.configured && state.labChosen && !$("notes-editor").value && !state.dirty) await loadNotes();
    return data;
  }

  async function chooseLabDone(checkName) {
    state.labChosen = true;
    state.toolsLoaded = false;
    state.currentTool = null;
    $("setup-overlay").classList.add("hidden");
    await refreshState();
    await loadNotes();
    await loadReport();
    const name = (checkName || "").trim();
    if (state.labCheckEnabled && name && name !== "—") {
      await showLabCheck(name);
      return;
    }
    const s0 = loadSettings();
    const start = s0.startTab;
    const hiddenTabs = menuConfig(s0).filter((m) => m.hidden).map((m) => m.id);
    setTab(TABS.includes(start) && !hiddenTabs.includes(start) ? start : "notes");
  }

  function labKey(name) {
    return String(name || "")
      .replace(/\([^)]*\)/g, " ")
      .replace(/[_-]/g, " ")
      .replace(/[^a-z0-9]+/gi, "")
      .toLowerCase();
  }

  function paintOpenLabMark(tone) {
    const rail = document.querySelector(".rail-btn.rail-check");
    const mark = $("meta-approval");
    if (rail) {
      rail.classList.toggle("unapproved", tone === "rejected");
      rail.classList.toggle("unsure", tone === "unsure");
    }
    if (!mark) return;
    mark.classList.remove("approved", "rejected", "unsure");
    if (tone === "approved") {
      mark.textContent = "Approved";
      mark.classList.add("approved");
    } else if (tone === "rejected") {
      mark.textContent = "Not approved";
      mark.classList.add("rejected");
    } else if (tone === "unsure") {
      mark.textContent = "Ask Team Lead";
      mark.classList.add("unsure");
    } else {
      mark.textContent = "—";
    }
  }

  function paintLabCheck(data, forOpen) {
    const head = $("lab-check-headline");
    const detail = $("lab-check-detail");
    const tone = (data && data.tone) || "";
    if (head && detail) {
      head.className = "lab-verdict" + (tone ? " " + tone : "");
      head.textContent = (data && data.headline) || "";
      detail.textContent = (data && data.message) || "";
      detail.classList.toggle("warning", tone === "rejected");
      detail.classList.toggle("caution", tone === "unsure");
    }
    if (forOpen) paintOpenLabMark(tone);
  }

  function openLabMatches(query) {
    const openName = ($("meta-machine") && $("meta-machine").textContent) || "";
    const key = labKey(query);
    return !!key && key !== "machinename" && key === labKey(openName);
  }

  async function syncOpenLabMark(machineName) {
    const key = labKey(machineName);
    if (!key || key === "machinename") {
      if (state.openLabKey) {
        state.openLabKey = "";
        paintOpenLabMark("");
      }
      return;
    }
    if (key === state.openLabKey) return;
    state.openLabKey = key;
    try {
      const data = await api("/api/lab-check?name=" + encodeURIComponent(machineName));
      if (labKey($("meta-machine").textContent) !== key) return;
      paintOpenLabMark((data && data.tone) || "");
    } catch (err) {
      if (labKey($("meta-machine").textContent) === key) paintOpenLabMark("");
    }
  }

  async function runLabCheck(name, forOpen) {
    const query = (name || "").trim();
    if ($("lab-check-name") && query) $("lab-check-name").value = query;
    const head = $("lab-check-headline");
    const detail = $("lab-check-detail");
    if (head) {
      head.className = "lab-verdict";
      head.textContent = query ? "Checking…" : "";
    }
    if (detail) {
      detail.textContent = "";
      detail.classList.remove("warning", "caution");
    }
    const sticks = !!forOpen || openLabMatches(query);
    try {
      const data = await api("/api/lab-check?name=" + encodeURIComponent(query));
      paintLabCheck(data, sticks && openLabMatches(query || name));
      if (sticks && openLabMatches(query || name)) state.openLabKey = labKey(query);
    } catch (err) {
      paintLabCheck({
        tone: "",
        headline: "COULD NOT CHECK",
        message: err.message || "Couldn't reach the approved lab list. Check with the Team lead. You can still go on.",
      }, !!(forOpen && openLabMatches(query)));
    }
  }

  async function showLabCheck(name) {
    setTab("checklab");
    await runLabCheck(name, true);
  }

  async function loadApprovedLabs() {
    const box = $("approved-lab-list");
    if (!box) return;
    const catalog = await api("/api/lab-check").catch(() => null);
    if (!catalog || !catalog.ok) {
      box.innerHTML = "<p class='quiet'>Approved list could not be loaded. Check with the Team lead. You can still go on.</p>";
      return;
    }
    if ($("block-unapproved")) $("block-unapproved").checked = !!catalog.block_unapproved_labs;
    const approved = (catalog.names || []).filter((lab) => lab.status === "approved");
    const fieldOrder = ["ICS", "AI", "General"];
    const diffOrder = ["V-Easy", "Easy", "Medium", "Hard", "Insane"];
    const groups = new Map();
    approved.forEach((lab) => {
      const field = lab.field || "General";
      if (!groups.has(field)) groups.set(field, []);
      groups.get(field).push(lab);
    });
    const fields = [...groups.keys()].sort((a, b) => {
      const ia = fieldOrder.indexOf(a);
      const ib = fieldOrder.indexOf(b);
      return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib);
    });
    box.innerHTML = fields.map((field) => {
      const labs = groups.get(field).slice().sort((a, b) => {
        const da = diffOrder.indexOf(a.difficulty);
        const db = diffOrder.indexOf(b.difficulty);
        const byDiff = (da < 0 ? 99 : da) - (db < 0 ? 99 : db);
        if (byDiff) return byDiff;
        return String(a.name).localeCompare(String(b.name));
      });
      const buttons = labs.map((lab) => {
        const meta = [lab.field || field, lab.difficulty].filter(Boolean).join(" · ");
        return `<button type="button" data-lab="${escapeHtml(lab.name)}"><span class="lab-chip-name">${escapeHtml(lab.name)}</span><span class="lab-chip-meta">${escapeHtml(meta)}</span></button>`;
      }).join("");
      return `<section class="lab-field"><h4>${escapeHtml(field)}</h4><div class="approved-lab-list">${buttons}</div></section>`;
    }).join("");
  }

  function speedUpOn() {
    return !!($("speed-up") && $("speed-up").checked);
  }

  async function refreshTerminals() {
    const box = $("term-list");
    if (!box) return [];
    const data = await api("/api/terminals");
    const list = data.terminals || [];
    state.terminals = list;
    const label = { open: "open", closed: "closed", unknown: "open or closed?" };
    box.innerHTML = list.length ? list.map((t) => {
      const st = t.open === true ? "open" : t.open === false ? "closed" : "unknown";
      const name = escapeHtml(t.name);
      const tip = st === "unknown" ? ' title="Started before open/closed tracking. Only reopen it if its window is closed."' : "";
      return `<div class="term-row ${st}"${tip}><span class="dot" aria-hidden="true"></span>
        <button type="button" class="t-name" data-view="${name}" title="Show this log below">${name}</button>
        <span class="t-state">${label[st]}</span>
        ${st === "open" ? "" : `<button type="button" class="btn ghost" data-reopen="${name}">Reopen</button>`}</div>`;
    }).join("") : '<p class="quiet">No terminal logs yet. Start <code>./htb</code>, or use New terminal.</p>';
    return list;
  }

  async function reopenTerminal(name) {
    let data = await api("/api/terminal/reopen", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name }),
    });
    if (data.needs_confirm) {
      if (!confirm(data.message + "\n\nReopen it?")) return;
      data = await api("/api/terminal/reopen", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name, confirm: true }),
      });
    }
    state.logName = name;
    state.logOffset = 0;
    await refreshLogs(true);
    setTimeout(() => refreshTerminals().catch(() => {}), 1500);
  }

  async function refreshLogs(reset) {
    const sel = $("log-select");
    const tail = !reset && speedUpOn();
    const data = await api(
      `/api/logs?name=${encodeURIComponent(state.logName)}&offset=${reset ? 0 : state.logOffset}&tail=${tail ? "1" : "0"}`
    );
    if (data.files) {
      const current = state.logName;
      sel.innerHTML = data.files.map((n) => `<option ${n === current ? "selected" : ""}>${escapeHtml(n)}</option>`).join("");
      if (!data.files.includes(current) && data.files[0]) {
        state.logName = data.files[0];
        sel.value = data.files[0];
      }
    }
    const view = $("log-view");
    if (reset || data.replace) {
      view.textContent = data.text || "";
      state.logOffset = data.offset || 0;
    } else if (data.text) {
      view.textContent += data.text;
      state.logOffset = data.offset;
    }
    view.scrollTop = view.scrollHeight;
  }

  async function refreshFiles() {
    const data = await api("/api/files");
    const list = $("file-names");
    list.innerHTML = (data.files || []).map((f) => `<option value="${escapeHtml(f.path)}"></option>`).join("");
    $("file-list").innerHTML = (data.files || []).map((f) => (
      `<div class="rowline"><span>${escapeHtml(f.path)}</span><span>${f.size.toLocaleString()} B</span></div>`
    )).join("") || "<p class='quiet'>No files yet.</p>";
  }

  async function refreshEvidence() {
    const data = await api("/api/evidence");
    $("evidence-view").innerHTML = renderMarkdown(data.text || "_No evidence yet._");
    refreshFiles();
  }

  async function refreshStatus() {
    const release = await api("/api/release").catch(() => null);
    if (release && $("release-line")) {
      $("release-line").textContent = release.status_line || "";
      const lines = release.dev
        ? (release.detail_lines || [])
        : (release.update_available ? (release.terminal_lines || []) : (release.detail_lines || []));
      $("release-detail").textContent = lines.join("\n");
    }
    const pre = await api("/api/preflight");
    $("preflight-list").innerHTML = (pre.checks || []).map((c) => (
      `<li>${c.ok ? "PASS" : "FAIL"} — ${escapeHtml(c.name)} <span class="quiet">${escapeHtml(c.detail || "")}</span></li>`
    )).join("");
    const stats = await api("/api/stats").catch(() => ({}));
    $("stats-list").innerHTML = [
      ["Session logs", stats.session_logs],
      ["Tool runs", stats.tool_runs],
      ["Timeline notes", stats.timeline_notes],
      ["Evidence", stats.evidence],
      ["Screenshots", stats.screenshots],
      ["Workspace", stats.workspace],
    ].map(([k, v]) => `<dt>${escapeHtml(k)}</dt><dd>${escapeHtml(v == null ? "—" : String(v))}</dd>`).join("");
  }

  let infoCache = null;
  let infoGroup = 0;
  let ctfGroup = 0;

  function isCtfGroup(g) {
    return /^CTF\b/i.test(String(g.group || ""));
  }

  function ctfNavLabel(name) {
    return String(name || "").replace(/^CTF\s+/i, "");
  }

  function infoBuckets() {
    const groups = (infoCache && infoCache.groups) || [];
    return {
      info: groups.filter((g) => !isCtfGroup(g)),
      ctf: groups.filter(isCtfGroup),
    };
  }

  function renderCheatCards(groups, q, target) {
    return groups.map((g) => {
      const tools = g.tools.filter((t) => {
        const blob = `${t.name} ${t.bin} ${t.blurb} ${t.syntax} ${(t.options || []).join(" ")} ${(t.examples || []).join(" ")}`.toLowerCase();
        return !q || blob.includes(q);
      });
      if (!tools.length) return `<p class="quiet">No tools in this group match the filter.</p>`;
      const cards = tools.map((t) => {
        const opts = (t.options || []).map((o) => `<li>${escapeHtml(o)}</li>`).join("");
        const ex = (t.examples || []).map((e) => `<code>${escapeHtml(e.replaceAll("$TARGET", target))}</code>`).join("");
        return `<article class="info-card">
          <header><h3>${escapeHtml(t.name)}</h3><span class="badge">${escapeHtml(t.bin)}</span></header>
          <p class="blurb">${escapeHtml(t.blurb)}</p>
          <pre class="syntax">${escapeHtml(t.syntax)}</pre>
          <ul>${opts}</ul>
          <div class="examples">${ex}</div>
        </article>`;
      }).join("");
      return `<section class="info-group"><h2>${escapeHtml(g.group)}</h2>${cards}</section>`;
    }).join("");
  }

  async function ensureInfoCache() {
    if (!infoCache) infoCache = await api("/api/info");
    return infoCache;
  }

  function wireGroupNav(nav, stateKey, onChange) {
    if (!nav || nav.dataset.ready) return;
    nav.addEventListener("click", (e) => {
      const btn = e.target.closest("[data-info-g]");
      if (!btn) return;
      if (stateKey === "ctf") ctfGroup = Number(btn.dataset.infoG);
      else infoGroup = Number(btn.dataset.infoG);
      [...nav.children].forEach((b, i) => b.classList.toggle("active", i === Number(btn.dataset.infoG)));
      onChange();
    });
    nav.dataset.ready = "1";
  }

  async function renderInfo() {
    const cache = await ensureInfoCache();
    const groups = infoBuckets().info;
    const q = ($("info-search").value || "").toLowerCase();
    const target = cache.target || "$TARGET";
    const nav = $("info-nav");
    if (nav && !nav.dataset.ready) {
      nav.innerHTML = groups.map((g, i) => (
        `<button type="button" data-info-g="${i}" class="${i === 0 ? "active" : ""}">${escapeHtml(g.group)}</button>`
      )).join("");
      wireGroupNav(nav, "info", renderInfo);
    }
    const idx = Math.min(infoGroup, Math.max(0, groups.length - 1));
    $("info-groups").innerHTML = renderCheatCards(groups.filter((_, i) => i === idx), q, target);
  }

  async function renderCtf() {
    const cache = await ensureInfoCache();
    const groups = infoBuckets().ctf;
    const q = ($("ctf-search").value || "").toLowerCase();
    const target = cache.target || "$TARGET";
    const nav = $("ctf-nav");
    if (nav && !nav.dataset.ready) {
      nav.innerHTML = groups.map((g, i) => (
        `<button type="button" data-info-g="${i}" class="${i === 0 ? "active" : ""}">${escapeHtml(ctfNavLabel(g.group))}</button>`
      )).join("");
      wireGroupNav(nav, "ctf", renderCtf);
    }
    const idx = Math.min(ctfGroup, Math.max(0, groups.length - 1));
    $("ctf-groups").innerHTML = renderCheatCards(groups.filter((_, i) => i === idx), q, target);
  }

  async function loadTools() {
    const data = await api("/api/tools");
    state.tools = data;
    state.toolsLoaded = true;
    const nav = $("tool-nav");
    nav.innerHTML = data.groups.map((g, i) => (
      `<button type="button" data-g="${i}" class="${i === 0 ? "active" : ""}">${escapeHtml(g.name)}</button>`
    )).join("");
    showGroup(0);
  }

  function showGroup(index) {
    const group = state.tools.groups[index];
    [...$("tool-nav").children].forEach((btn, i) => btn.classList.toggle("active", i === index));
    $("tool-group-title").textContent = group.name;
    $("tool-group-blurb").textContent = group.blurb;
    $("tool-form").classList.add("hidden");
    $("tool-list").innerHTML = group.tools.map((t) => (
      `<div class="tool-card">
        <div><div class="name">${escapeHtml(t.name)}</div><div class="quiet">${escapeHtml(t.summary || "")}</div></div>
        <div>
          <span class="badge ${t.installed ? "" : "missing"}">${t.installed ? (t.bin || "ready") : "not installed"}</span>
          <button type="button" class="btn ghost" data-tool="${escapeHtml(t.id)}">Use</button>
        </div>
      </div>`
    )).join("");
  }

  function openTool(id) {
    let found = null;
    for (const g of state.tools.groups) {
      found = g.tools.find((t) => t.id === id);
      if (found) break;
    }
    if (!found) return;
    state.currentTool = found;
    $("tool-form").classList.remove("hidden");
    $("tool-name").textContent = found.name;
    $("tool-summary").textContent = found.summary || "";
    $("tool-purpose").value = found.purpose || "";
    $("tool-target").value = state.tools.target || "";
    $("tool-port").value = found.kind === "nmap-port" ? (state.tools.port || "") : "";
    $("tool-missing").classList.toggle("hidden", found.installed);
    const fields = $("tool-fields");
    const lists = state.tools.wordlists || [];
    fields.innerHTML = (found.fields || []).map((f) => {
      let def = f.default || "";
      if (def.includes("{target}") && state.tools.target) def = def.replaceAll("{target}", state.tools.target);
      if (f.name === "wordlist") {
        if (def && lists.indexOf(def) === -1 && !lists.some((w) => w.replace(/\\/g, "/") === def.replace(/\\/g, "/"))) {
          const match = lists.find((w) => w.endsWith(def.replace(/\\/g, "/").split("/").pop()));
          def = match || lists[0] || "";
        } else if (!def && lists[0]) {
          def = lists[0];
        }
        return `<label>${escapeHtml(f.label)}${wordlistSelectHtml(lists, def)}</label>`;
      }
      const placeholder = f.placeholder ? ` placeholder="${escapeHtml(f.placeholder)}"` : "";
      return `<label>${escapeHtml(f.label)}<input data-field="${escapeHtml(f.name)}" value="${escapeHtml(def)}"${placeholder}></label>`;
    }).join("");
    bindWordlistSelect();
    $("tool-out").textContent = "";
    $("tool-cmd-preview").textContent = "";
    $("tool-copy").value = "";
    $("tool-extra").value = "";
    const prefs = loadSettings();
    if ($("tool-notes")) $("tool-notes").checked = !!prefs.includeToolNotes;
    if ($("tool-notes-cmd")) $("tool-notes-cmd").checked = prefs.includeToolCmd !== false;
    if ($("tool-notes-findings")) $("tool-notes-findings").checked = prefs.includeToolFindings !== false;
    syncNotesOptions();
    if (found.kind === "custom") {
      $("tool-cmd").value = "";
      $("tool-copy").value = "";
      $("tool-cmd-preview").textContent = "Type the full command in the Command box.";
      state.cmdDirty = true;
      return;
    }
    state.cmdDirty = false;
    previewCommand(true);
  }

  function wordlistLabel(path) {
    const parts = String(path).replace(/\\/g, "/").split("/");
    if (parts.length >= 2) return parts.slice(-2).join("/");
    return path;
  }

  function wordlistSelectHtml(lists, selected) {
    if (!lists.length) {
      return `<select data-field="wordlist" id="tool-wordlist">
        <option value="__custom__" selected>Custom path…</option>
      </select>
      <input data-field="wordlist_custom" id="tool-wordlist-custom" placeholder="/path/to/wordlist.txt">`;
    }
    const groups = new Map();
    for (const w of lists) {
      const norm = String(w).replace(/\\/g, "/");
      const slash = norm.lastIndexOf("/");
      const group = slash > 0 ? norm.slice(0, slash) : "Other";
      if (!groups.has(group)) groups.set(group, []);
      groups.get(group).push(w);
    }
    let html = `<select data-field="wordlist" id="tool-wordlist">`;
    for (const [group, items] of groups) {
      const gLabel = group.replace(/\\/g, "/").split("/").slice(-3).join("/");
      html += `<optgroup label="${escapeHtml(gLabel)}">`;
      for (const w of items) {
        const sel = w === selected ? " selected" : "";
        html += `<option value="${escapeHtml(w)}"${sel}>${escapeHtml(wordlistLabel(w))}</option>`;
      }
      html += `</optgroup>`;
    }
    html += `<option value="__custom__">Custom path…</option></select>
      <input data-field="wordlist_custom" id="tool-wordlist-custom" class="hidden" placeholder="/path/to/wordlist.txt">`;
    return html;
  }

  function bindWordlistSelect() {
    const sel = $("tool-wordlist");
    const custom = $("tool-wordlist-custom");
    if (!sel || !custom) return;
    const toggle = () => {
      const isCustom = sel.value === "__custom__";
      custom.classList.toggle("hidden", !isCustom);
      if (isCustom) custom.focus();
    };
    sel.addEventListener("change", toggle);
    toggle();
  }

  function toolFields() {
    const fields = {};
    $("tool-fields").querySelectorAll("[data-field]").forEach((el) => {
      fields[el.getAttribute("data-field")] = el.value;
    });
    if (fields.wordlist === "__custom__") {
      fields.wordlist = (fields.wordlist_custom || "").trim();
    }
    delete fields.wordlist_custom;
    fields.target = $("tool-target").value.trim();
    fields.port = $("tool-port").value.trim();
    return fields;
  }

  function notesIncludePayload() {
    const include = !!($("tool-notes") && $("tool-notes").checked);
    return {
      include_notes: include,
      include_command: !!(include && $("tool-notes-cmd") && $("tool-notes-cmd").checked),
      include_findings: !!(include && $("tool-notes-findings") && $("tool-notes-findings").checked),
      include_txt: !!($("tool-capture-txt") && $("tool-capture-txt").checked),
    };
  }

  function syncNotesOptions() {
    const extra = $("tool-notes-extra");
    if (!extra || !$("tool-notes")) return;
    extra.classList.toggle("hidden", !$("tool-notes").checked);
  }

  function setToolRunning(running) {
    state.toolRunning = running;
    $("btn-tool-run").disabled = running;
    $("btn-tool-stop").disabled = !running;
  }

  let previewTimer = null;
  let previewSeq = 0;
  function schedulePreview() {
    clearTimeout(previewTimer);
    previewTimer = setTimeout(() => previewCommand(true).catch(() => {}), 80);
  }

  function teeCopy(cmd, outFile) {
    const dest = outFile || "logs/tool.txt";
    if (!cmd) return "";
    if (cmd.includes("| tee ") || cmd.endsWith("| tee")) return cmd;
    const wantTxt = !!($("tool-capture-txt") && $("tool-capture-txt").checked);
    if (!wantTxt || state.osName === "nt") return cmd;
    return `${cmd} | tee "${dest}"`;
  }

  async function previewCommand(force) {
    if (!state.currentTool) return;
    if (state.cmdDirty && !force) return;
    const seq = ++previewSeq;
    try {
      const data = await api("/api/tools/preview", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          id: state.currentTool.id,
          extra: $("tool-extra").value,
          fields: toolFields(),
          include_txt: !!($("tool-capture-txt") && $("tool-capture-txt").checked),
        }),
      });
      if (seq !== previewSeq) return;
      state.applyingPreview = true;
      $("tool-cmd").value = data.command || "";
      $("tool-copy").value = data.copy_command || teeCopy(data.command, data.output_file);
      $("tool-cmd-preview").textContent = data.output_file ? "saves " + data.output_file : "";
      if (data.os_name) state.osName = data.os_name;
      state.lastOutFile = data.output_file || state.lastOutFile;
      state.applyingPreview = false;
      if (force) state.cmdDirty = false;
    } catch (err) {
      if (seq !== previewSeq) return;
      state.applyingPreview = true;
      $("tool-cmd").value = "";
      $("tool-copy").value = "";
      state.applyingPreview = false;
      $("tool-cmd-preview").textContent = err.message;
    }
  }

  async function runTool(ev) {
    ev.preventDefault();
    if (!state.currentTool || state.toolRunning) return;
    const payload = {
      id: state.currentTool.id,
      purpose: $("tool-purpose").value,
      extra: $("tool-extra").value,
      fields: toolFields(),
      command: $("tool-cmd").value,
      command_edited: state.cmdDirty,
      ...notesIncludePayload(),
    };
    $("tool-out").textContent = "";
    setToolRunning(true);
    try {
      const res = await fetch("/api/tools/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({ error: res.statusText }));
        $("tool-out").textContent = err.error || "failed";
        return;
      }
      const reader = res.body.getReader();
      const dec = new TextDecoder();
      let buf = "";
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buf += dec.decode(value, { stream: true });
        const parts = buf.split("\n\n");
        buf = parts.pop();
        for (const part of parts) {
          const line = part.replace(/^data: /, "");
          if (!line) continue;
          let msg;
          try { msg = JSON.parse(line); } catch { continue; }
          if (msg.type === "command") {
            $("tool-cmd-preview").textContent = msg.command || "";
            if (msg.copy_command) $("tool-copy").value = msg.copy_command;
            if (msg.output_file) $("tool-cmd-preview").textContent = (msg.command || "") + "  →  " + msg.output_file;
          }
          if (msg.type === "line") $("tool-out").textContent += msg.text;
          if (msg.type === "done") {
            $("tool-out").textContent += `\n[exit ${msg.exit_code}] ${msg.output_file || ""}\n`;
            setToolRunning(false);
            if (msg.notes != null) applyNotesText(msg.notes);
          }
          if (msg.type === "error") {
            $("tool-out").textContent += `\n[-] ${msg.error}`;
            setToolRunning(false);
          }
          $("tool-out").scrollTop = $("tool-out").scrollHeight;
        }
      }
      loadNotes();
    } finally {
      setToolRunning(false);
    }
  }

  async function stopTool() {
    if (!state.toolRunning) return;
    try {
      await api("/api/tools/stop", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: "{}",
      });
      $("tool-out").textContent += "\n[stop requested]\n";
    } catch (err) {
      $("tool-out").textContent += `\n[-] ${err.message}\n`;
    }
  }

  function onReportInput() {
    state.reportDirty = true;
    $("report-save-state").textContent = "unsaved";
    $("report-view").innerHTML = renderMarkdown($("report-editor").value);
  }

  async function saveReport() {
    await api("/api/report", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: $("report-editor").value }),
    });
    state.reportDirty = false;
    $("report-save-state").textContent = "saved";
  }

  async function loadReport() {
    const data = await api("/api/report");
    $("report-editor").value = data.text || "";
    state.reportDirty = false;
    $("report-save-state").textContent = "saved";
    $("report-view").innerHTML = renderMarkdown(data.text || "_Insert the template, then write here._");
  }

  function bindImagePaste(textarea) {
    textarea.addEventListener("paste", async (e) => {
      const items = e.clipboardData && e.clipboardData.items;
      if (!items) return;
      for (const item of items) {
        if (!item.type || !item.type.startsWith("image/")) continue;
        e.preventDefault();
        const file = item.getAsFile();
        if (!file) continue;
        const reader = new FileReader();
        reader.onload = async () => {
          try {
            const data = await api("/api/image", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({
                mime: file.type,
                data: reader.result,
                dest: textarea.id === "notes-editor" ? "notes" : "report",
              }),
            });
            insertAtCursor(textarea, `\n![pasted image](${data.path})\n`);
            if (textarea.id === "report-editor") onReportInput();
            if (textarea.id === "notes-editor") onNotesInput();
          } catch (err) {
            alert(err.message);
          }
        };
        reader.readAsDataURL(file);
        return;
      }
    });
  }

  function fillLabConfig(c) {
    if (!$("lab-target-ip")) return;
    $("lab-machine").value = c.machine_name || "";
    $("lab-student").value = c.student_id || "";
    $("lab-target-ip").value = c.target_ip || "";
    $("lab-target-port").value = c.target_port || "";
  }

  function applySavedTarget(config) {
    if (state.tools) {
      state.tools.target = config.target_ip || "";
      state.tools.port = config.target_port || "";
    }
    if ($("tool-target") && document.activeElement !== $("tool-target")) {
      $("tool-target").value = config.target_ip || "";
    }
    if ($("tool-port") && document.activeElement !== $("tool-port") && state.currentTool && state.currentTool.kind === "nmap-port") {
      $("tool-port").value = config.target_port || "";
    }
  }

  function wire() {
    document.querySelectorAll(".rail-btn").forEach((btn) => {
      btn.addEventListener("click", () => setTab(btn.dataset.tab));
    });
    $("lab-config-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const errEl = $("lab-config-error");
      const msgEl = $("lab-config-msg");
      errEl.classList.add("hidden");
      errEl.textContent = "";
      msgEl.textContent = "";
      try {
        const data = await api("/api/lab/target", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            student_id: $("lab-student").value,
            machine_name: $("lab-machine").value,
            target_ip: $("lab-target-ip").value,
            target_port: $("lab-target-port").value,
          }),
        });
        fillLabConfig(data.config || {});
        applySavedTarget(data.config || {});
        await refreshState();
        if (!state.dirty) await loadNotes();
        if (!state.reportDirty) await loadReport();
        const bits = ["Saved. Header and Tools defaults now use the new values."];
        if (data.renamed && data.folder) bits.push("Lab folder is now " + data.folder + ".");
        if (data.archives && data.archives.length) {
          bits.push("Renamed " + data.archives.length + " export archive(s).");
        }
        msgEl.textContent = bits.join(" ");
        if (state.labCheckEnabled) {
          await showLabCheck((data.config && data.config.machine_name) || $("lab-machine").value);
        }
      } catch (err) {
        errEl.classList.remove("hidden");
        errEl.textContent = err.message;
      }
    });
    $("notes-editor").addEventListener("input", onNotesInput);
    $("notes-editor").addEventListener("keydown", (e) => {
      if (e.key === "Tab") {
        e.preventDefault();
        insertAtCursor($("notes-editor"), "    ");
      }
    });
    $("btn-save").addEventListener("click", () => saveNotes().catch((err) => alert(err.message)));
    $("btn-help").addEventListener("click", () => setTab("help"));
    $("btn-session-menu").addEventListener("click", (e) => {
      e.stopPropagation();
      $("session-pop").classList.toggle("hidden");
    });
    document.addEventListener("click", () => $("session-pop").classList.add("hidden"));
    $("session-pop").addEventListener("click", (e) => e.stopPropagation());
    async function setSession(action) {
      try {
        await api("/api/session", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ action }),
        });
        $("session-pop").classList.add("hidden");
        await refreshState();
      } catch (err) {
        alert(err.message);
      }
    }
    $("btn-session-pause").addEventListener("click", () => setSession("pause"));
    $("btn-session-resume").addEventListener("click", () => setSession("resume"));
    document.querySelectorAll("[data-notes-view]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const mode = btn.getAttribute("data-notes-view");
        applyNotesView(mode);
        saveSettings({ notesView: mode });
        if ($("set-notes-view")) $("set-notes-view").value = mode;
      });
    });
    CATS.forEach((cat) => {
      const chip = document.createElement("button");
      chip.type = "button";
      chip.className = "chip" + (cat === state.category ? " active" : "");
      chip.textContent = cat === "NONE" ? "Time only" : cat;
      chip.title = cat === "NONE"
        ? "Put the time into your notes at the cursor"
        : `Put the time and [${cat}] into your notes at the cursor`;
      chip.addEventListener("click", () => {
        state.category = cat;
        document.querySelectorAll("#note-cats .chip").forEach((c) => c.classList.toggle("active", c === chip));
        // While Quick add has text, the tag is for that line, so don't stamp the notes too.
        if (!$("quick-body").value.trim()) stampNote(cat).catch((err) => alert(err.message));
      });
      $("note-cats").appendChild(chip);
    });
    if ($("set-category")) {
      $("set-category").innerHTML = CATS.map((cat) =>
        `<option value="${cat}">${cat === "NONE" ? "None (time only)" : cat}</option>`
      ).join("");
    }
    $("btn-stamp").addEventListener("click", () => stampNote(state.category).catch((err) => alert(err.message)));
    ["mouseup", "keyup", "input", "select"].forEach((ev) => {
      $("notes-editor").addEventListener(ev, () => { state.notesCaret = $("notes-editor").selectionStart; });
    });
    $("tape").addEventListener("click", (e) => {
      const btn = e.target.closest("button[data-i]");
      if (!btn) return;
      const ta = $("notes-editor");
      const hits = [...ta.value.matchAll(/^\[(\d{2}:\d{2})\]/gm)];
      const hit = hits[Number(btn.dataset.i)];
      if (!hit) return;
      const end = ta.value.indexOf("\n", hit.index);
      const lineEnd = end === -1 ? ta.value.length : end;
      ta.focus();
      ta.setSelectionRange(hit.index, lineEnd);
      state.notesCaret = lineEnd;
      scrollEditorTo(ta, hit.index);
    });
    $("btn-heading").addEventListener("click", () => insertAtCursor($("notes-editor"), "## "));
    $("btn-code").addEventListener("click", () => {
      const open = "```python\n";
      const close = "\n```";
      insertAtCursor($("notes-editor"), open + close, open.length);
    });
    $("btn-notes-example").addEventListener("click", () => {
      window.open("/examples/view?doc=notes", "_blank", "noopener");
    });
    $("btn-report-example").addEventListener("click", () => {
      window.open("/examples/view?doc=report", "_blank", "noopener");
    });
    $("btn-list").addEventListener("click", () => insertAtCursor($("notes-editor"), "- "));
    $("btn-append").addEventListener("click", async () => {
      const body = $("quick-body").value;
      const data = await api("/api/notes/append", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ category: state.category, body }),
      });
      $("quick-body").value = "";
      $("notes-editor").value = data.text;
      onNotesInput();
      state.dirty = false;
      $("save-state").textContent = "saved";
    });
    $("quick-body").addEventListener("keydown", (e) => {
      if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
        e.preventDefault();
        $("btn-append").click();
      }
    });
    function hideUnapprovedAck() {
      const box = $("setup-unapproved");
      if (!box) return;
      box.classList.add("hidden");
      box.classList.remove("unsure");
    }

    function showUnapprovedAck(headline, message, tone) {
      const box = $("setup-unapproved");
      if (!box) return;
      const unsure = tone === "unsure";
      $("setup-unapproved-headline").className = "lab-verdict " + (unsure ? "unsure" : "rejected");
      $("setup-unapproved-headline").textContent = headline || (unsure ? "NOT ON THE LIST" : "NOT APPROVED");
      $("setup-unapproved-detail").textContent = message || (
        unsure
          ? "This lab is not on the approved list. Reach out to the Team Lead."
          : "This lab is not approved. You can keep using HTB Helper."
      );
      box.classList.toggle("unsure", unsure);
      box.classList.remove("hidden");
      $("setup-error").hidden = true;
    }

    function workspaceBody(fd, acknowledge) {
      return {
        student_id: fd.get("student_id"),
        machine_name: fd.get("machine_name"),
        target_ip: fd.get("target_ip"),
        target_port: fd.get("target_port"),
        research_project: fd.get("research_project"),
        acknowledge_unapproved: !!acknowledge,
      };
    }

    async function postWorkspace(fd, acknowledge) {
      return api("/api/config", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(workspaceBody(fd, acknowledge)),
      });
    }

    const machineInput = $("setup-form").elements.machine_name;
    if (machineInput) {
      machineInput.addEventListener("input", () => hideUnapprovedAck());
    }

    $("setup-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      $("setup-error").hidden = true;
      hideUnapprovedAck();
      const fd = new FormData($("setup-form"));
      const name = String(fd.get("machine_name") || "").trim();
      const createBtn = $("btn-create-workspace");
      if (createBtn) createBtn.disabled = true;
      try {
        if (state.labCheckEnabled) {
          const checked = await api("/api/lab-check?name=" + encodeURIComponent(name));
          if (checked && (checked.tone === "rejected" || checked.tone === "unsure")) {
            showUnapprovedAck(checked.headline, checked.message, checked.tone);
            return;
          }
        }
        await postWorkspace(fd, false);
        await chooseLabDone(name);
      } catch (err) {
        if (err.needsAck) {
          showUnapprovedAck(err.headline, err.detail || err.message, "rejected");
          return;
        }
        $("setup-error").hidden = false;
        $("setup-error").textContent = err.message;
      } finally {
        if (createBtn) createBtn.disabled = false;
      }
    });

    if ($("btn-ack-continue")) {
      $("btn-ack-continue").addEventListener("click", async () => {
        $("setup-error").hidden = true;
        const fd = new FormData($("setup-form"));
        const name = String(fd.get("machine_name") || "").trim();
        const ackBtn = $("btn-ack-continue");
        ackBtn.disabled = true;
        try {
          await postWorkspace(fd, true);
          await chooseLabDone(name);
        } catch (err) {
          $("setup-error").hidden = false;
          $("setup-error").textContent = err.message;
        } finally {
          ackBtn.disabled = false;
        }
      });
    }
    $("lab-select").addEventListener("change", () => {
      state.labPick = $("lab-select").value;
    });
    $("btn-open-lab").addEventListener("click", async () => {
      $("setup-error").hidden = true;
      try {
        const opened = await api("/api/labs/select", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ id: $("lab-select").value }),
        });
        const openedName = opened && opened.config && opened.config.machine_name;
        await chooseLabDone(openedName || "");
      } catch (err) {
        $("setup-error").hidden = false;
        $("setup-error").textContent = err.message;
      }
    });
    $("btn-dismiss-setup").addEventListener("click", async () => {
      try {
        await api("/api/labs/ready", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: "{}",
        });
        const ready = await api("/api/state");
        const readyName = ready && ready.config && ready.config.machine_name;
        await chooseLabDone(readyName || "");
      } catch (err) {
        $("setup-error").hidden = false;
        $("setup-error").textContent = err.message;
      }
    });
    function openLabChooser() {
      state.labChosen = false;
      $("setup-overlay").classList.remove("hidden");
      refreshState().catch(() => {});
      loadExports().catch(() => {});
    }
    function closeLabPop() {
      $("lab-pop").classList.add("hidden");
      $("btn-switch-lab").setAttribute("aria-expanded", "false");
    }
    async function openLabPop() {
      const labs = labsByRecent(state.labs).slice(0, 8);
      $("lab-pop-list").innerHTML = labs.length ? labs.map((lab) => `
        <button type="button" role="menuitem" class="lp-item${lab.current ? " current" : ""}" data-lab="${escapeHtml(lab.id)}">
          ${escapeHtml(lab.machine_name || lab.id)}${lab.current ? " (open now)" : ""}
          <small>${escapeHtml(lab.student_id || "")} · ${escapeHtml(lab.target_ip || "")} · ${escapeHtml(whenWorked(lab.updated))}</small>
        </button>`).join("") : '<p class="quiet menu-warn">No saved labs yet.</p>';
      $("lab-pop-warn").classList.add("hidden");
      $("lab-pop").classList.remove("hidden");
      $("btn-switch-lab").setAttribute("aria-expanded", "true");
      try {
        const open = (await refreshTerminals()).filter((t) => t.open === true);
        if (open.length) {
          const cur = $("meta-machine").textContent;
          const many = open.length > 1;
          $("lab-pop-warn").textContent = `${open.length} logged terminal${many ? "s are" : " is"} open in ${cur} and will keep logging there. After switching, type exit in ${many ? "them" : "it"} and use New terminal (Logs) in the other lab.`;
          $("lab-pop-warn").classList.remove("hidden");
        }
      } catch (err) { /* ignore */ }
    }
    $("btn-switch-lab").addEventListener("click", (e) => {
      e.stopPropagation();
      if ($("lab-pop").classList.contains("hidden")) openLabPop(); else closeLabPop();
    });
    $("lab-pop").addEventListener("click", async (e) => {
      e.stopPropagation();
      const item = e.target.closest("[data-lab]");
      if (!item) return;
      closeLabPop();
      if (item.classList.contains("current")) return;
      try {
        const opened = await api("/api/labs/select", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ id: item.dataset.lab }),
        });
        await chooseLabDone((opened && opened.config && opened.config.machine_name) || "");
      } catch (err) {
        alert(err.message);
      }
    });
    $("btn-lab-pop-details").addEventListener("click", () => { closeLabPop(); setTab("lab"); });
    $("btn-lab-pop-all").addEventListener("click", () => { closeLabPop(); openLabChooser(); });
    document.addEventListener("click", closeLabPop);
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeLabPop(); });

    $("lab-cards").addEventListener("click", (e) => {
      const card = e.target.closest("[data-lab]");
      if (!card) return;
      $("lab-select").value = card.dataset.lab;
      $("btn-open-lab").click();
    });

    // Continue from an exported ZIP / 7z
    const restore = { path: "", encrypted: false };
    function updateRestoreForm() {
      const file = $("restore-file").files[0];
      const enc = file ? /\.7z$/i.test(file.name) : restore.encrypted;
      $("restore-pass-wrap").classList.toggle("hidden", !enc);
      $("btn-restore").disabled = !(file || restore.path);
    }
    function sizeText(bytes) {
      return bytes > 1048576 ? (bytes / 1048576).toFixed(1) + " MB" : Math.max(1, Math.round(bytes / 1024)) + " KB";
    }
    async function loadExports() {
      const data = await api("/api/labs/exports");
      const list = data.exports || [];
      $("export-list").innerHTML = list.length ? list.map((x) => `
        <label class="export-item${x.already_here ? " disabled" : ""}">
          <input type="radio" name="restore-pick" value="${escapeHtml(x.path)}" data-enc="${x.encrypted ? 1 : 0}"${x.already_here ? " disabled" : ""} />
          <span class="ex-name">${escapeHtml(x.name)}</span>
          <span class="ex-meta">${escapeHtml(x.where)} · ${sizeText(x.size)} · ${escapeHtml(whenWorked(x.modified))}${x.already_here ? " · this lab is already here, open it from Your labs" : ""}</span>
        </label>`).join("") : '<p class="quiet">No exports found in machines/, ~/my_data, ~/Downloads or ~/Desktop. Choose the file below.</p>';
      restore.path = "";
      restore.encrypted = false;
      updateRestoreForm();
      if (!data.has_labs && list.some((x) => !x.already_here)) $("restore-block").open = true;
    }
    $("export-list").addEventListener("change", (e) => {
      const radio = e.target.closest('input[name="restore-pick"]');
      if (!radio) return;
      restore.path = radio.value;
      restore.encrypted = radio.dataset.enc === "1";
      $("restore-file").value = "";
      updateRestoreForm();
    });
    $("restore-file").addEventListener("change", () => {
      if ($("restore-file").files[0]) {
        document.querySelectorAll('input[name="restore-pick"]').forEach((r) => { r.checked = false; });
        restore.path = "";
        restore.encrypted = false;
      }
      updateRestoreForm();
    });
    $("restore-block").addEventListener("toggle", () => {
      if ($("restore-block").open) loadExports().catch(() => {});
    });
    $("btn-restore").addEventListener("click", async () => {
      const msg = $("restore-msg");
      const file = $("restore-file").files[0];
      const password = $("restore-pass").value;
      const ip = $("restore-ip").value.trim();
      $("btn-restore").disabled = true;
      msg.textContent = "Restoring…";
      try {
        let data;
        if (file) {
          const res = await fetch("/api/labs/restore-upload", {
            method: "POST",
            headers: {
              "Content-Type": "application/octet-stream",
              "X-File-Name": encodeURIComponent(file.name),
              "X-Archive-Password": encodeURIComponent(password),
              "X-Target-IP": encodeURIComponent(ip),
            },
            body: file,
          });
          data = await res.json().catch(() => ({}));
          if (!res.ok) throw new Error(data.error || res.statusText);
        } else {
          data = await api("/api/labs/restore", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ path: restore.path, password, target_ip: ip }),
          });
        }
        msg.textContent = `Restored ${data.slug}.`;
        $("restore-pass").value = "";
        $("restore-file").value = "";
        await chooseLabDone((data.config && data.config.machine_name) || "");
      } catch (err) {
        msg.textContent = err.message;
        if (/target IP/i.test(err.message)) $("restore-ip").focus();
      } finally {
        updateRestoreForm();
      }
    });
    loadExports().catch(() => {});

    $("log-select").addEventListener("change", () => {
      state.logName = $("log-select").value;
      state.logOffset = 0;
      refreshLogs(true);
    });
    $("btn-log-refresh").addEventListener("click", () => {
      refreshLogs(true);
      refreshTerminals().catch(() => {});
    });
    $("term-list").addEventListener("click", (e) => {
      const view = e.target.closest("[data-view]");
      if (view) {
        state.logName = view.dataset.view;
        state.logOffset = 0;
        refreshLogs(true).catch(() => {});
        return;
      }
      const again = e.target.closest("[data-reopen]");
      if (again) reopenTerminal(again.dataset.reopen).catch((err) => alert(err.message));
    });
    setInterval(() => {
      if (document.querySelector("#tab-logs.active") && !document.hidden) refreshTerminals().catch(() => {});
    }, 5000);
    $("btn-new-terminal").addEventListener("click", async () => {
      try {
        const data = await api("/api/terminal/spawn", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: "{}",
        });
        if (data.file) {
          state.logName = data.file;
          state.logOffset = 0;
          await refreshLogs(true);
          setTimeout(() => refreshTerminals().catch(() => {}), 1500);
        }
      } catch (err) {
        alert(err.message);
      }
    });
    $("tool-nav").addEventListener("click", (e) => {
      const btn = e.target.closest("[data-g]");
      if (btn) showGroup(Number(btn.dataset.g));
    });
    $("tool-list").addEventListener("click", (e) => {
      const btn = e.target.closest("[data-tool]");
      if (btn) openTool(btn.dataset.tool);
    });
    $("tool-form").addEventListener("submit", (e) => runTool(e).catch((err) => {
      $("tool-out").textContent = err.message;
      setToolRunning(false);
    }));
    $("btn-tool-stop").addEventListener("click", () => stopTool().catch((err) => {
      $("tool-out").textContent += `\n[-] ${err.message}\n`;
    }));
    $("btn-tool-rebuild").addEventListener("click", () => {
      state.cmdDirty = false;
      previewCommand(true).catch(() => {});
    });
    if ($("tool-notes")) {
      $("tool-notes").addEventListener("change", syncNotesOptions);
    }
    if ($("tool-capture-txt")) {
      $("tool-capture-txt").addEventListener("change", () => schedulePreview());
    }
    $("btn-tool-send").addEventListener("click", async () => {
      const cmd = ($("tool-cmd").value || "").trim();
      if (!cmd) {
        alert("Command is empty.");
        return;
      }
      try {
        const data = await api("/api/tools/inject", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            id: state.currentTool ? state.currentTool.id : "",
            purpose: $("tool-purpose").value,
            extra: $("tool-extra").value,
            fields: toolFields(),
            command: cmd,
            command_edited: state.cmdDirty,
            ...notesIncludePayload(),
          }),
        });
        if (data.copy_command) $("tool-copy").value = data.copy_command;
        if (data.output_file) {
          state.lastOutFile = data.output_file;
          $("tool-cmd-preview").textContent = "saves " + data.output_file;
        }
        if (data.notes != null) applyNotesText(data.notes);
        $("tool-out").textContent += "\n[sent to logged terminal]\n" + (data.send_command || cmd) + "\n";
        if (data.output_file) $("tool-out").textContent += "[capture] " + data.output_file + "\n";
        if (data.pending_id) {
          $("tool-out").textContent += "[notes] waiting for the command to finish so findings can be parsed\n";
          pollPendingNotes(data.pending_id);
        }
        $("tool-out").scrollTop = $("tool-out").scrollHeight;
      } catch (err) {
        alert(err.message);
      }
    });
    async function pollPendingNotes(pendingId) {
      const deadline = Date.now() + 45 * 60 * 1000;
      while (Date.now() < deadline) {
        await new Promise((r) => setTimeout(r, 1000));
        try {
          const data = await api(`/api/tools/pending?id=${encodeURIComponent(pendingId)}`);
          if (!data.done) continue;
          if (data.notes != null && !state.dirty) applyNotesText(data.notes);
          if (data.error) {
            $("tool-out").textContent += `[findings] ${data.error}\n`;
          } else if (data.summary) {
            $("tool-out").textContent += `[findings] ${data.summary}\n`;
          } else {
            $("tool-out").textContent += "[findings] parsed\n";
          }
          $("tool-out").scrollTop = $("tool-out").scrollHeight;
          return;
        } catch (err) {
          $("tool-out").textContent += `[findings] ${err.message}\n`;
          $("tool-out").scrollTop = $("tool-out").scrollHeight;
          return;
        }
      }
    }
    function onToolFieldsChanged(e) {
      if (state.applyingPreview) return;
      const id = e.target && e.target.id;
      const isField = e.target && e.target.hasAttribute && e.target.hasAttribute("data-field");
      if (id === "tool-purpose" || id === "tool-notes" || id === "tool-notes-cmd" || id === "tool-notes-findings") return;
      if (id === "tool-copy") return;
      if (id === "tool-cmd") {
        state.cmdDirty = true;
        $("tool-copy").value = teeCopy($("tool-cmd").value.trim(), state.lastOutFile);
        return;
      }
      if (id === "tool-target" || id === "tool-port" || id === "tool-extra" || isField) {
        state.cmdDirty = false;
        schedulePreview();
      }
    }
    $("tool-form").addEventListener("input", onToolFieldsChanged);
    $("tool-form").addEventListener("change", onToolFieldsChanged);
    $("info-search").addEventListener("input", () => renderInfo());
    $("ctf-search").addEventListener("input", () => renderCtf());
    $("source-na").addEventListener("change", () => {
      $("evidence-source").disabled = $("source-na").checked;
      if ($("source-na").checked) $("evidence-source").value = "";
    });
    function parseNums(text, base) {
      const cleaned = String(text || "")
        .replace(/[\[\](){}<>'"]/g, " ")
        .replace(/0x/gi, " ");
      const tokens = cleaned.split(/[\s,;|]+/).map((t) => t.trim()).filter(Boolean);
      const re = base === 16 ? /^-?[0-9a-f]+$/i : /^-?\d+$/;
      return tokens.map((t) => (re.test(t) ? parseInt(t, base) : NaN));
    }
    $("btn-conv-from-dec").addEventListener("click", () => {
      const nums = parseNums($("conv-decimal").value, 10);
      if (!nums.length || nums.some((n) => Number.isNaN(n))) {
        $("conv-text").value = "Invalid decimal list";
        return;
      }
      $("conv-text").value = nums.map((n) => String.fromCharCode(n)).join("");
    });
    $("btn-conv-from-hex").addEventListener("click", () => {
      const nums = parseNums($("conv-hex").value, 16);
      if (!nums.length || nums.some((n) => Number.isNaN(n))) {
        $("conv-text").value = "Invalid hex";
        return;
      }
      $("conv-text").value = nums.map((n) => String.fromCharCode(n)).join("");
    });
    $("btn-conv-to-dec").addEventListener("click", () => {
      const text = $("conv-text").value;
      $("conv-decimal").value = [...text].map((c) => c.charCodeAt(0)).join(" ");
      $("conv-hex").value = [...text].map((c) => c.charCodeAt(0).toString(16).padStart(2, "0")).join(" ");
    });
    $("evidence-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData($("evidence-form"));
      const data = await api("/api/evidence", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          phase: fd.get("phase"),
          description: fd.get("description"),
          source: fd.get("source"),
          source_na: $("source-na").checked,
        }),
      });
      e.target.reset();
      $("source-na").checked = false;
      $("evidence-source").disabled = false;
      refreshEvidence();
      loadNotes();
      if (data.finding) {
        if (state.reportDirty) {
          applyFindingsBlock(data.finding + "\n");
        } else if (data.report != null) {
          $("report-editor").value = data.report;
          onReportInput();
          state.reportDirty = false;
          $("report-save-state").textContent = "saved";
        }
      }
    });
    $("report-editor").addEventListener("input", onReportInput);
    $("report-editor").addEventListener("keydown", (e) => {
      if (e.key === "Tab") {
        e.preventDefault();
        insertAtCursor($("report-editor"), "    ");
      }
    });
    bindImagePaste($("report-editor"));
    bindImagePaste($("notes-editor"));
    $("btn-save-report").addEventListener("click", () => saveReport().catch((err) => alert(err.message)));
    $("report-display").addEventListener("change", () => {
      const mode = $("report-display").value;
      const wrap = $("report-split");
      wrap.classList.remove("mode-write", "mode-view", "mode-both");
      wrap.classList.add("mode-" + mode);
    });
    $("btn-report-reset").addEventListener("click", async () => {
      if ($("report-editor").value.trim() && !confirm("Replace the whole report with a blank template?")) return;
      const data = await api("/api/report", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
      $("report-editor").value = data.text || "";
      onReportInput();
      state.reportDirty = false;
      $("report-save-state").textContent = "saved";
    });
    function applyFindingsBlock(block) {
      const ed = $("report-editor");
      const text = ed.value;
      const already = new Set();
      const idRe = /\bE-\d+\b/gi;
      let m;
      while ((m = idRe.exec(text))) already.add(m[0].toUpperCase());
      const lines = String(block || "").split("\n");
      const fresh = lines.filter((line) => {
        const hit = line.match(/\bE-\d+\b/i);
        if (!hit) return line.trim().length > 0;
        return !already.has(hit[0].toUpperCase());
      });
      const hasNew = fresh.some((line) => /^\s*-\s/.test(line) && /\bE-\d+\b/i.test(line));
      if (!hasNew) return false;
      const chunk = fresh.join("\n").replace(/\n+$/, "") + "\n";
      const marker = "## Findings";
      const i = text.indexOf(marker);
      if (i < 0) {
        ed.value = text + (text.endsWith("\n") || !text ? "" : "\n") + "\n## Findings\n\n" + chunk;
        onReportInput();
        return true;
      }
      const after = text.indexOf("\n", i);
      const start = after >= 0 ? after + 1 : text.length;
      const rest = text.slice(start);
      const next = rest.search(/^## /m);
      const insertAt = next < 0 ? text.length : start + next;
      const head = text.slice(0, insertAt).replace(/\s+$/, "") + "\n\n";
      let tail = text.slice(insertAt);
      if (tail.startsWith("##")) tail = "\n" + tail;
      ed.value = head + chunk + tail;
      onReportInput();
      return true;
    }
    $("btn-report-insert").addEventListener("click", async () => {
      try {
        const data = await api("/api/report/findings", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
        if (data.report && !state.reportDirty) {
          $("report-editor").value = data.report;
          onReportInput();
          state.reportDirty = false;
          $("report-save-state").textContent = "saved";
          return;
        }
        if (!applyFindingsBlock(data.block || "")) {
          alert("No new evidence IDs to insert. Existing E-numbers are already in the report.");
        }
      } catch (err) {
        alert(err.message);
      }
    });
    $("btn-validate").addEventListener("click", async () => {
      const data = await api("/api/validate", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
      $("validate-out").textContent = data.text || "";
    });
    function rebuildScp() {
      const host = ($("pwn-host").value || "htb-xxxxx.htb-cloud.com").trim();
      const user = ($("pwn-user").value || "htb-username").trim();
      const path = ($("pwn-path").value || "/home/USER/.../file.zip").trim().replace(/\\/g, "/");
      const remote = user + "@" + host + ":" + path;
      $("zip-scp").textContent =
        "Windows Command Prompt:\n" +
        "scp " + remote + " %USERPROFILE%\\Downloads\\\n\n" +
        "Windows PowerShell:\n" +
        "scp " + remote + " $env:USERPROFILE\\Downloads\\";
    }
    function wantsMyData() {
      return !$("zip-my-data-wrap").classList.contains("hidden") && $("zip-my-data").checked;
    }
    function showExport(data, dest, wormhole) {
      dest.textContent = "Saved: " + (data.file || "") + (data.copied && data.copied.length ? "  [" + data.copied.join(", ") + "]" : "");
      if (data.my_data && data.my_data.message) dest.textContent += "  " + data.my_data.message;
      if (wormhole) {
        dest.textContent += "  Upload that file at https://wormhole.app for one download (not SCP).";
      } else if (data.file) {
        $("pwn-path").value = data.file;
        rebuildScp();
      }
    }
    ["pwn-host", "pwn-user", "pwn-path"].forEach((id) => {
      $(id).addEventListener("input", rebuildScp);
    });
    $("btn-zip").addEventListener("click", async () => {
      try {
        const data = await api("/api/backup", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            hostname: $("pwn-host").value,
            username: $("pwn-user").value,
            copy_my_data: wantsMyData(),
          }),
        });
        showExport(data, $("zip-out"));
      } catch (err) {
        $("zip-out").textContent = err.message;
      }
    });
    $("btn-7z").addEventListener("click", async () => {
      const password = $("zip-pass").value;
      if (!password) {
        $("zip7-out").textContent = "Set a 7z password first.";
        return;
      }
      try {
        const data = await api("/api/backup", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            encrypt: true,
            password,
            copy_my_data: wantsMyData(),
            hostname: $("pwn-host").value,
            username: $("pwn-user").value,
          }),
        });
        showExport(data, $("zip7-out"), true);
      } catch (err) {
        $("zip7-out").textContent = err.message;
      }
    });
    if ($("btn-screenshot")) $("btn-screenshot").addEventListener("click", async () => {
      const description = ($("shot-desc").value || "").trim();
      if (!description) {
        $("shot-out").textContent = "Description is required.";
        return;
      }
      const btn = $("btn-screenshot");
      btn.disabled = true;
      try {
        for (let n = 3; n > 0; n -= 1) {
          $("shot-out").textContent = `Capturing in ${n}… switch to the terminal if that is the shot you want.`;
          await new Promise((r) => setTimeout(r, 1000));
        }
        $("shot-out").textContent = "Capturing…";
        const data = await api("/api/screenshot", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            milestone: $("shot-milestone").value,
            description,
          }),
        });
        $("shot-out").textContent = "Saved " + (data.file || "screenshot");
        if (data.notes != null && !state.dirty) applyNotesText(data.notes);
        refreshFiles().catch(() => {});
        refreshStatus().catch(() => {});
      } catch (err) {
        $("shot-out").textContent = err.message;
      } finally {
        btn.disabled = false;
      }
    });
    $("btn-bootstrap").addEventListener("click", async () => {
      const data = await api("/api/bootstrap", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
      alert(data.message || JSON.stringify(data));
      refreshStatus();
    });
    if ($("btn-lab-check")) {
      $("btn-lab-check").addEventListener("click", () => {
        runLabCheck($("lab-check-name").value, false).catch((err) => {
          paintLabCheck({
            tone: "",
            headline: "COULD NOT CHECK",
            message: err.message,
          }, false);
        });
      });
    }
    if ($("approved-lab-list")) {
      $("approved-lab-list").addEventListener("click", (e) => {
        const btn = e.target.closest("[data-lab]");
        if (!btn) return;
        runLabCheck(btn.getAttribute("data-lab")).catch(() => {});
      });
    }
    if ($("block-unapproved")) {
      $("block-unapproved").addEventListener("change", async () => {
        try {
          await api("/api/config/block", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ block_unapproved_labs: $("block-unapproved").checked }),
          });
        } catch (err) {
          alert(err.message);
        }
      });
    }
    document.addEventListener("keydown", (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") {
        e.preventDefault();
        if ($("tab-report").classList.contains("active")) {
          saveReport().catch((err) => alert(err.message));
        } else {
          saveNotes().catch((err) => alert(err.message));
        }
      }
      if (((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "n") || (e.altKey && !e.ctrlKey && e.code === "KeyN")) {
        e.preventDefault();
        $("btn-stamp").click();
      }
      const typing = e.target.closest && e.target.closest("input, textarea, select, [contenteditable='true']");
      if (e.key === "?" && !typing && !e.ctrlKey && !e.altKey && !e.metaKey) {
        e.preventDefault();
        openHelpAt("h-keys");
      }
      if ((e.ctrlKey || e.metaKey) && e.key >= "1" && e.key <= "9") {
        const tab = visibleTabOrder()[Number(e.key) - 1];
        if (tab) {
          e.preventDefault();
          setTab(tab);
        }
      }
    });
    setInterval(() => {
      if (state.dirty) saveNotes().catch(() => {});
      if (state.reportDirty) saveReport().catch(() => {});
    }, 8000);
    $("log-live").addEventListener("change", () => {
      if ($("log-live").checked && $("tab-logs").classList.contains("active")) {
        refreshLogs(true).catch(() => {});
      }
    });
    $("speed-up").addEventListener("change", () => {
      const on = !!$("speed-up").checked;
      saveSettings({ speedUp: on });
      if ($("set-speed-up")) $("set-speed-up").checked = on;
      storeSet("htb-speed-up", on ? "1" : "0");
      if (!on) refreshState().catch(() => {});
    });
    renderThemeGrid();
    $("theme-grid").addEventListener("click", (e) => {
      const card = e.target.closest("[data-theme]");
      if (!card) return;
      const s = saveSettings({ theme: card.dataset.theme });
      applyTheme(s.theme, s.customColors);
    });
    $("custom-colors").addEventListener("input", (e) => {
      const input = e.target.closest("[data-cvar]");
      if (!input) return;
      const s = saveSettings({ theme: "custom", customColors: { [input.dataset.cvar]: input.value } });
      applyTheme("custom", s.customColors);
    });
    document.querySelector(".rail").addEventListener("click", (e) => {
      const head = e.target.closest(".rail-group");
      if (head) toggleRailGroup(head.dataset.group);
    });
    const metaBar = $("meta-bar");
    if (metaBar) {
      metaBar.setAttribute("role", "button");
      metaBar.tabIndex = 0;
      const openLab = () => setTab("lab");
      metaBar.addEventListener("click", openLab);
      metaBar.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); openLab(); } });
    }
    if (NOSAVE) {
      $("nosave-pill").classList.remove("hidden");
      document.body.classList.add("nosave");
      document.title = "TEST · " + document.title;
    }
    // ---- Help: find, quick links, contents
    function openHelpAt(id) {
      setTab("help");
      const target = document.getElementById(id);
      if (!target) return;
      $("help-search").value = "";
      filterHelp("");
      requestAnimationFrame(() => {
        target.scrollIntoView({ block: "start", behavior: "auto" });
        target.classList.remove("flash");
        void target.offsetWidth;
        target.classList.add("flash");
      });
    }
    function filterHelp(q) {
      const words = String(q || "").toLowerCase().split(/\s+/).filter(Boolean);
      let shown = 0;
      document.querySelectorAll("#tab-help .help-sec").forEach((sec) => {
        const text = sec.textContent.toLowerCase();
        const hit = words.every((w) => text.includes(w));
        sec.classList.toggle("hidden", !hit);
        if (hit) shown += 1;
        const link = document.querySelector(`.help-toc a[href="#${sec.id}"]`);
        if (link) link.parentElement.classList.toggle("hidden", !hit);
      });
      document.querySelectorAll("#tab-help .help-group").forEach((g) => {
        const any = g.querySelector(".help-sec:not(.hidden)");
        g.classList.toggle("hidden", !any);
        const link = document.querySelector(`.help-toc a[href="#${g.id}"]`);
        if (link) link.parentElement.classList.toggle("hidden", !any);
      });
      $("help-search-count").textContent = words.length ? (shown ? `${shown} section${shown > 1 ? "s" : ""}` : "No matches. Try another word.") : "";
      document.querySelector("#tab-help .help-quick").classList.toggle("hidden", words.length > 0);
    }
    $("help-search").addEventListener("input", () => filterHelp($("help-search").value));
    $("tab-help").addEventListener("click", (e) => {
      const open = e.target.closest("[data-open-tab]");
      if (open) {
        e.preventDefault();
        setTab(open.dataset.openTab);
        return;
      }
      const link = e.target.closest('a[href^="#h"]');
      if (link) {
        e.preventDefault();
        openHelpAt(link.getAttribute("href").slice(1));
      }
    });

    // ---- Connection lost: copy what isn't saved yet
    $("btn-conn-copy").addEventListener("click", async () => {
      const parts = [];
      if (state.dirty) parts.push($("notes-editor").value);
      if (state.reportDirty && $("report-editor")) parts.push($("report-editor").value);
      const text = parts.length ? parts.join("\n\n----- report -----\n\n") : $("notes-editor").value;
      try {
        await navigator.clipboard.writeText(text);
        $("conn-copy-msg").textContent = "Copied. Paste it somewhere safe.";
      } catch (err) {
        $("notes-editor").focus();
        $("notes-editor").select();
        $("conn-copy-msg").textContent = "Your notes are selected: press Ctrl+C.";
      }
    });

    // ---- Ask before closing or reloading
    window.addEventListener("beforeunload", (e) => {
      if (state.dirty) {
        try {
          fetch("/api/notes", {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ text: $("notes-editor").value }),
            keepalive: true,
          });
        } catch (err) { /* ignore */ }
      }
      if (!state.labChosen || loadSettings().warnOnClose === false) return;
      e.preventDefault();
      e.returnValue = "";
    });

    // ---- Idle reminder
    const idle = { last: Date.now(), shown: false, logBytes: null, title: "" };
    const markActive = () => { if (!idle.shown) idle.last = Date.now(); };
    ["mousemove", "mousedown", "keydown", "wheel", "touchstart", "input"].forEach((ev) => {
      document.addEventListener(ev, markActive, { passive: true, capture: true });
    });
    function closeIdle() {
      idle.shown = false;
      idle.last = Date.now();
      $("idle-overlay").classList.add("hidden");
      if (idle.title) document.title = idle.title;
    }
    async function showIdle(mins) {
      idle.shown = true;
      try { if (state.dirty) await saveNotes(); } catch (err) { /* shown below */ }
      try { if (state.reportDirty) await saveReport(); } catch (err) { /* ignore */ }
      const facts = [];
      facts.push(state.dirty ? "Notes: not saved (the helper may not be reachable)" : "Notes: saved");
      try {
        const data = await api("/api/labs/exports");
        const mine = (data.exports || []).filter((x) => x.slug === state.currentLab);
        const newest = mine.reduce((m, x) => Math.max(m, x.modified || 0), 0);
        facts.push("Last export of this lab: " + (newest ? whenWorked(newest) : "never"));
      } catch (err) { /* ignore */ }
      $("idle-lede").textContent = `No activity for ${mins >= 60 ? (mins / 60) + (mins === 60 ? " hour" : " hours") : mins + " minutes"}, in this page or your logged terminals.`;
      $("idle-facts").innerHTML = facts.map((f) => `<li>${escapeHtml(f)}</li>`).join("");
      $("idle-out").textContent = "";
      $("idle-overlay").classList.remove("hidden");
      idle.title = document.title;
      document.title = "Still working? · " + idle.title;
      $("btn-idle-ok").focus();
    }
    async function checkIdle() {
      const mins = Number(loadSettings().idleMinutes) || 0;
      if (!mins || idle.shown || !state.labChosen) return;
      try {
        const list = await api("/api/terminals");
        const total = (list.terminals || []).reduce((n, t) => n + (t.size || 0), 0);
        if (idle.logBytes !== null && total !== idle.logBytes) idle.last = Date.now();
        idle.logBytes = total;
      } catch (err) { /* ignore */ }
      if (Date.now() - idle.last >= mins * 60000) showIdle(mins);
    }
    setInterval(() => checkIdle().catch(() => {}), 30000);
    $("btn-idle-ok").addEventListener("click", closeIdle);
    document.addEventListener("keydown", (e) => { if (e.key === "Escape" && idle.shown) closeIdle(); });
    $("idle-settings").addEventListener("click", (e) => {
      e.preventDefault();
      closeIdle();
      setTab("settings");
      $("set-idle").focus();
    });
    $("btn-idle-export").addEventListener("click", async () => {
      $("idle-out").textContent = "Exporting…";
      try {
        const data = await api("/api/backup", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ copy_my_data: wantsMyData() }),
        });
        $("idle-out").textContent = "Saved " + (data.name || data.file || "") + "." + (data.my_data && data.my_data.message ? " " + data.my_data.message : "") + " Copy it off the box too (Status tab).";
      } catch (err) {
        $("idle-out").textContent = err.message;
      }
    });
    $("menu-editor").addEventListener("click", (e) => {
      const btn = e.target.closest("button[data-act]");
      if (!btn || btn.disabled) return;
      updateMenu(btn.closest(".menu-row").dataset.id, btn.dataset.act);
    });
    $("menu-editor").addEventListener("change", (e) => {
      const el = e.target.closest("[data-act]");
      if (!el) return;
      updateMenu(el.closest(".menu-row").dataset.id, el.dataset.act, el.type === "checkbox" ? el.checked : el.value);
    });
    $("btn-menu-reset").addEventListener("click", () => {
      const s = saveSettings({ menu: null });
      renderRail(menuConfig(s));
      renderMenuEditor();
    });
    $("btn-custom-reset").addEventListener("click", () => {
      const s = saveSettings({ theme: "custom", customColors: DEFAULT_CUSTOM });
      applyTheme("custom", s.customColors);
    });
    [
      ["set-start-tab", "startTab", false],
      ["set-notes-view", "notesView", false],
      ["set-shape", "shape", false],
      ["set-idle", "idleMinutes", false],
      ["set-warn-close", "warnOnClose", true],
      ["set-category", "defaultCategory", false],
      ["set-speed-up", "speedUp", true],
      ["set-log-live", "logLive", true],
      ["set-tool-notes", "includeToolNotes", true],
      ["set-tool-cmd", "includeToolCmd", true],
      ["set-tool-findings", "includeToolFindings", true],
    ].forEach(([id, key, isCheck]) => {
      const el = $(id);
      if (!el) return;
      el.addEventListener("change", () => {
        const value = isCheck ? !!el.checked : el.value;
        saveSettings({ [key]: value });
        if (key === "notesView") applyNotesView(value);
        if (key === "shape") document.documentElement.setAttribute("data-shape", value === "square" ? "square" : "rounded");
        if (key === "speedUp") {
          if ($("speed-up")) $("speed-up").checked = value;
          storeSet("htb-speed-up", value ? "1" : "0");
        }
        if (key === "logLive" && $("log-live")) $("log-live").checked = value;
        if (key === "defaultCategory" && CATS.includes(value)) {
          state.category = value;
          document.querySelectorAll("#note-cats .chip").forEach((c, i) => {
            c.classList.toggle("active", CATS[i] === value);
          });
        }
        if (key === "theme") applyTheme(value);
      });
    });
    applySettings(loadSettings());
    setInterval(() => {
      if (!speedUpOn()) refreshState().catch(() => {});
      if ($("tab-logs").classList.contains("active") && $("log-live").checked) {
        refreshLogs(false).catch(() => {});
      }
    }, 2500);
  }

  // Top / Down buttons: shown only when the open tab (or the page, on short windows) can scroll.
  function scrollTarget() {
    const tab = document.querySelector("main > .tab.active");
    if (tab && tab.scrollHeight - tab.clientHeight > 4 && getComputedStyle(tab).overflowY !== "visible") return tab;
    return document.scrollingElement;
  }
  function updateScrollNav() {
    const top = document.querySelector("header.top");
    if (top) document.documentElement.style.setProperty("--header-h", Math.ceil(top.getBoundingClientRect().height) + "px");
    const nav = $("scroll-nav");
    if (!nav) return;
    const el = scrollTarget();
    const room = el.scrollHeight - el.clientHeight;
    const overlay = $("setup-overlay");
    const blocked = overlay && !overlay.classList.contains("hidden");
    const showUp = !blocked && room >= 60 && el.scrollTop > 40;
    const showDown = !blocked && room >= 60 && el.scrollTop < room - 40;
    $("scroll-top").classList.toggle("hidden", !showUp);
    $("scroll-down").classList.toggle("hidden", !showDown);
    nav.classList.toggle("hidden", !showUp && !showDown);
    document.body.classList.toggle("scroll-room", room >= 60);
  }
  const motion = () => (matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth");
  function wireScrollNav() {
    if (!$("scroll-nav")) return;
    $("scroll-top").addEventListener("click", () => scrollTarget().scrollTo({ top: 0, behavior: motion() }));
    $("scroll-down").addEventListener("click", () => {
      const el = scrollTarget();
      el.scrollBy({ top: Math.round(el.clientHeight * 0.85), behavior: motion() });
    });
    let queued = false;
    const soon = () => { if (queued) return; queued = true; requestAnimationFrame(() => { queued = false; updateScrollNav(); }); };
    document.addEventListener("scroll", soon, true);
    window.addEventListener("resize", soon);
    new MutationObserver(soon).observe(document.querySelector("main"), { childList: true, subtree: true });
    new MutationObserver(soon).observe($("setup-overlay"), { attributes: true, attributeFilter: ["class"] });
    setTimeout(updateScrollNav, 300);
  }

  wire();
  wireScrollNav();
  refreshState().catch((err) => {
    $("setup-overlay").classList.remove("hidden");
    $("setup-error").hidden = false;
    $("setup-error").textContent = err.message;
  });
})();
