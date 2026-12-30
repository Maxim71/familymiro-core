(function () {
  function fmHash6(s) {
    var h = 2166136261;
    for (var i = 0; i < s.length; i++) {
      h ^= s.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    return (h >>> 0).toString(16).toUpperCase().padStart(6, "0").slice(0, 6);
  }

  function resolveMeta(txt) {
    var l = txt.toLowerCase();
    if (/(анкер|ejot|дюбел|болт|гайк|саморез|шуруп|шайб)/.test(l)) {
      return {
        g: "FST",
        crewKey: "facade",
        crew: "Фасадчики",
        seq: "1.Разметка -> 2.Бурение -> 3.Анкер -> 4.Контроль",
        c1: "#38bdf8",
        c2: "#0f766e",
        ico1: "<path d='M8 2v9M5 5l3-3 3 3M4 13h8' stroke='#38bdf8' stroke-width='1.5' fill='none'/>"
      };
    }
    if (/(утеплит|минват|эппс|мембран|пароизол|гидроизол)/.test(l)) {
      return {
        g: "INS",
        crewKey: "insul",
        crew: "Теплоизоляция",
        seq: "1.Грунт -> 2.Плита -> 3.Дюбели -> 4.Мембрана",
        c1: "#fbbf24",
        c2: "#b45309",
        ico1: "<rect x='2' y='3' width='12' height='10' rx='1.5' stroke='#fbbf24' stroke-width='1.4' fill='none'/><path d='M2 8h12' stroke='#fbbf24' stroke-width='1.2'/>"
      };
    }
    if (/(плитк|керамогран|фиброцемент|кассет|облицов|ral|ncs)/.test(l)) {
      return {
        g: "CLD",
        crewKey: "clad",
        crew: "Облицовщики",
        seq: "1.Партия/RAL -> 2.Раскрой -> 3.Навеска -> 4.Швы",
        c1: "#34d399",
        c2: "#047857",
        ico1: "<rect x='2' y='2' width='5' height='5' stroke='#34d399' stroke-width='1.3' fill='none'/><rect x='9' y='2' width='5' height='5' stroke='#34d399' stroke-width='1.3' fill='none'/><rect x='2' y='9' width='12' height='5' stroke='#34d399' stroke-width='1.3' fill='none'/>"
      };
    }
    if (/(^|\s)оц-\d+/.test(l)) {
      return {
        g: "NOD",
        crewKey: "pto",
        crew: "ПТО",
        seq: "1.Проверка ПТО -> 2.Примерка -> 3.Фиксация -> 4.АОСР",
        c1: "#60a5fa",
        c2: "#1d4ed8",
        ico1: "<path d='M8 2l6 3-6 3-6-3 6-3zM2 9l6 3 6-3' stroke='#60a5fa' stroke-width='1.3' fill='none'/>"
      };
    }
    return {
      g: "MAT",
      crewKey: "facade",
      crew: "Фасадчики",
      seq: "1.ЖВК -> 2.Подъём -> 3.Монтаж -> 4.Приёмка",
      c1: "#94a3b8",
      c2: "#334155",
      ico1: "<rect x='3' y='3' width='10' height='10' rx='2' stroke='#94a3b8' stroke-width='1.4' fill='none'/>"
    };
  }

  var NSTORE = "fm_node_decisions_v1";
  function loadNodes() { try { return JSON.parse(localStorage.getItem(NSTORE) || "{}"); } catch (e) { return {}; } }
  function saveNodes(m) { try { localStorage.setItem(NSTORE, JSON.stringify(m)); } catch (e) {} }

  var table = document.querySelector("table");
  if (!table) return;

  if (!document.getElementById("fm-crew-filter")) {
    var fbar = document.createElement("div");
    fbar.id = "fm-crew-filter";
    fbar.style.cssText = "display:flex;gap:6px;flex-wrap:wrap;align-items:center;margin:10px 0;font-family:system-ui;font-size:12px;";
    var groups = [
      ["all", "Все"],
      ["facade", "Фасадчики"],
      ["insul", "Теплоизоляция"],
      ["clad", "Облицовщики"],
      ["pto", "ПТО"]
    ];
    groups.forEach(function (pair) {
      var btn = document.createElement("button");
      btn.type = "button";
      btn.setAttribute("data-crew-filter", pair[0]);
      btn.textContent = pair[1];
      btn.style.cssText = "padding:5px 10px;border-radius:7px;border:1px solid #334155;background:#0f172a;color:#e2e8f0;cursor:pointer;font-weight:600;";
      btn.addEventListener("click", function () {
        var key = pair[0];
        var shown = 0;
        document.querySelectorAll("tbody tr").forEach(function (tr) {
          var ok = key === "all" || tr.getAttribute("data-fm-crew-key") === key;
          tr.style.display = ok ? "" : "none";
          if (ok) shown++;
        });
        var cnt = document.getElementById("fm-crew-count");
        if (cnt) cnt.textContent = "Показано: " + shown;
      });
      fbar.appendChild(btn);
    });
    var cntSpan = document.createElement("span");
    cntSpan.id = "fm-crew-count";
    cntSpan.style.cssText = "margin-left:6px;color:#94a3b8;";
    fbar.appendChild(cntSpan);
    table.parentNode.insertBefore(fbar, table);
  }

  document.querySelectorAll("tbody tr").forEach(function (tr) {
    var td = tr.querySelector("td:nth-child(2)");
    if (!td || td.querySelector(".fm-id-badge")) return;
    var raw = (td.textContent || "").split("\n")[0].trim();
    if (!raw) return;

    var m = resolveMeta(raw);
    var idKey = "FM-" + m.g + "-" + fmHash6(raw.toLowerCase().replace(/\s+/g, " "));
    var qtyCell = tr.querySelector("td:nth-child(3)");
    var qtyTxt = qtyCell ? qtyCell.textContent.trim() : "";

    tr.setAttribute("data-fm-id", idKey);
    tr.setAttribute("data-fm-crew-key", m.crewKey);

    var bar = document.createElement("div");
    bar.className = "fm-id-badge";
    bar.style.cssText = "display:flex;align-items:center;gap:6px;flex-wrap:wrap;margin-bottom:5px;font-size:11px;";

    var codeEl = document.createElement("code");
    codeEl.textContent = idKey;
    codeEl.title = "Нажмите, чтобы скопировать JSON карточки";
    codeEl.style.cssText = "cursor:pointer;padding:1px 6px;border-radius:5px;background:#0f172a;border:1px solid #334155;color:#f8fafc;font-weight:700;";

    var seqEl = document.createElement("span");
    seqEl.style.cssText = "display:inline-flex;align-items:center;gap:4px;padding:1px 6px;border-radius:5px;background:#0f172a;border:1px solid " + m.c1 + ";color:#e2e8f0;";
    seqEl.innerHTML = "<svg width='14' height='14' viewBox='0 0 16 16'>" + m.ico1 + "</svg>" + m.seq;

    var crewEl = document.createElement("span");
    crewEl.textContent = m.crew;
    crewEl.style.cssText = "padding:1px 6px;border-radius:5px;background:" + m.c2 + "33;border:1px solid " + m.c2 + ";color:#e2e8f0;";

    var readyEl = document.createElement("span");
    readyEl.style.cssText = "padding:1px 6px;border-radius:5px;font-weight:700;";

    function isReady() {
      if (m.g === "NOD") {
        var st = loadNodes()[idKey] || "";
        return st === "Согласовано ПТО" || st === "Отправлено прорабу в работу";
      }
      var inp = tr.querySelector("input");
      return inp ? (parseFloat(String(inp.value || "0").replace(",", ".")) || 0) > 0 : false;
    }

    function refreshReady() {
      var ok = isReady();
      readyEl.textContent = ok ? "Готово к смене" : (m.g === "NOD" ? "Ждёт ПТО" : "Ждёт цену");
      readyEl.style.background = ok ? "#064e3b" : "#451a03";
      readyEl.style.border = "1px solid " + (ok ? "#10b981" : "#f59e0b");
      readyEl.style.color = ok ? "#6ee7b7" : "#fcd34d";
    }

    codeEl.addEventListener("click", function (ev) {
      ev.stopPropagation();
      var payload = JSON.stringify({
        id: idKey,
        name: raw,
        qty: qtyTxt,
        crew: m.crew,
        seq: m.seq,
        ready: isReady()
      });
      if (navigator.clipboard) navigator.clipboard.writeText(payload);
      codeEl.style.borderColor = "#34d399";
      codeEl.title = "JSON скопирован";
    });

    var priceInp = tr.querySelector("input");
    if (priceInp) {
      priceInp.addEventListener("input", refreshReady);
      priceInp.addEventListener("change", refreshReady);
    }

    bar.appendChild(codeEl);
    bar.appendChild(seqEl);
    bar.appendChild(crewEl);
    bar.appendChild(readyEl);
    td.insertBefore(bar, td.firstChild);

    if (m.g === "NOD") {
      var ns = loadNodes();
      var st = ns[idKey] || "На проверке инженера";
      var box = document.createElement("details");
      box.style.cssText = "margin-top:5px;padding:6px 8px;border-radius:7px;background:#0f172a;border:1px solid #1d4ed8;font-size:11px;color:#cbd5e1;";
      box.innerHTML =
        "<summary style='cursor:pointer;color:#93c5fd;font-weight:700;'>Карточка узла: " + st + "</summary>" +
        "<select style='margin-top:5px;padding:4px;border-radius:5px;background:#020617;color:#e2e8f0;border:1px solid #334155;'>" +
        "<option>На проверке инженера</option><option>Согласовано ПТО</option><option>Отправлено прорабу в работу</option>" +
        "</select>";
      var sel = box.querySelector("select");
      sel.value = st;
      sel.addEventListener("change", function () {
        var mem = loadNodes();
        mem[idKey] = sel.value;
        saveNodes(mem);
        box.querySelector("summary").textContent = "Карточка узла: " + sel.value;
        refreshReady();
      });
      td.appendChild(box);
    }

    refreshReady();
  });
})();
(function () {
  var qCid = (new URLSearchParams(window.location.search).get("client_id") || "").trim();
  var h1Txt = ((document.querySelector("h1") || {}).textContent || "default").trim().toLowerCase();
  var h = 2166136261;
  var seed = qCid ? "cid_" + qCid : "obj_" + h1Txt;
  for (var i = 0; i < seed.length; i++) {
    h ^= seed.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  var objKey = qCid ? "OBJ-" + qCid : "OBJ-" + (h >>> 0).toString(16).toUpperCase().slice(0, 6);
  var modeKey = "fm_mode_" + objKey;

  var anchor = document.getElementById("fm-crew-filter") || document.querySelector("table");
  if (!anchor || document.getElementById("fm-object-vein")) return;

  var bar = document.createElement("div");
  bar.id = "fm-object-vein";
  bar.setAttribute("data-fm-object", objKey);
  bar.style.cssText =
    "display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:10px 0;padding:8px 12px;" +
    "border-radius:10px;background:linear-gradient(120deg,#0b1222 0%,#0f172a 60%,#082f49 100%);" +
    "border:1px solid #0284c7;color:#e2e8f0;font-family:system-ui;font-size:12px;" +
    "will-change:transform;transition:transform .12s ease-out;";

  var tag = document.createElement("strong");
  tag.textContent = "Жила объекта: " + objKey;
  tag.style.color = "#38bdf8";
  bar.appendChild(tag);

  var modes = [
    ["supply", "Поставка"],
    ["mount", "Монтаж"],
    ["nodes", "Узлы ПТО"]
  ];

  function applyMode(mode) {
    try { localStorage.setItem(modeKey, mode); } catch (e) {}
    bar.querySelectorAll("button[data-vein-mode]").forEach(function (b) {
      var active = b.getAttribute("data-vein-mode") === mode;
      b.style.background = active ? "#0284c7" : "#0f172a";
      b.style.borderColor = active ? "#38bdf8" : "#334155";
    });
    document.querySelectorAll("tbody tr").forEach(function (tr) {
      var id = tr.getAttribute("data-fm-id") || "";
      var isNode = id.indexOf("FM-NOD-") === 0;
      if (mode === "nodes") {
        tr.style.display = isNode ? "" : "none";
      } else if (mode === "supply") {
        tr.style.display = isNode ? "none" : "";
      } else {
        tr.style.display = "";
      }
    });
  }

  modes.forEach(function (pair) {
    var b = document.createElement("button");
    b.type = "button";
    b.setAttribute("data-vein-mode", pair[0]);
    b.textContent = pair[1];
    b.style.cssText =
      "padding:4px 10px;border-radius:6px;border:1px solid #334155;" +
      "background:#0f172a;color:#f8fafc;cursor:pointer;font-weight:600;font-size:11px;";
    b.addEventListener("click", function () { applyMode(pair[0]); });
    bar.appendChild(b);
  });

  anchor.parentNode.insertBefore(bar, anchor);
  var savedMode = "supply";
  try { savedMode = localStorage.getItem(modeKey) || "supply"; } catch (e) {}
  applyMode(savedMode);

  var reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!reduced) {
    var ticking = false;
    function updateParallax() {
      ticking = false;
      var y = Math.min(24, (window.scrollY || 0) * 0.06);
      bar.style.transform = "translate3d(0," + y.toFixed(2) + "px,0)";
      document.querySelectorAll(".fm-id-badge").forEach(function (el, idx) {
        var shift = Math.sin((window.scrollY || 0) * 0.01 + idx * 0.6) * 2.5;
        el.style.transform = "translate3d(" + shift.toFixed(2) + "px,0,0)";
      });
    }
    window.addEventListener("scroll", function () {
      if (!ticking) {
        ticking = true;
        window.requestAnimationFrame(updateParallax);
      }
    }, { passive: true });
  }
})();
(function () {
  var noiseRe = /(этажного здания|высота типового|отклонение от|шаг крепления|выполнить с шагом|^\s*[35]\s*\(на)/i;
  document.querySelectorAll("tbody tr").forEach(function (tr) {
    var txt = (tr.textContent || "").trim();
    if (noiseRe.test(txt)) {
      tr.setAttribute("data-fm-noise", "1");
      tr.style.display = "none";
      return;
    }
    if (/(анкер|ejot)/i.test(txt)) {
      var qCell = tr.querySelector("td:nth-child(3)");
      if (qCell) {
        qCell.textContent = qCell.textContent.replace(/\s+[ТT]\b/, " шт.");
      }
    }
  });
})();
(function () {
  var btn = document.getElementById("fmSendAllNodesBtn");
  var stat = document.getElementById("fmSendNodesStat");
  function collectNodes() {
    var out = [];
    document.querySelectorAll("tbody tr").forEach(function (tr) {
      var td = tr.querySelector("td:nth-child(2)");
      if (!td) return;
      var line = (td.textContent || "").split("\n").map(function (s) { return s.trim(); }).filter(Boolean);
      var joined = line.join(" ");
      if (/(^|\s)оц-\d+/i.test(joined) || (tr.getAttribute("data-fm-id") || "").indexOf("FM-NOD-") === 0) {
        out.push({ id: tr.getAttribute("data-fm-id") || "", title: joined.slice(0, 140), status: "Отправлено прорабу" });
      }
    });
    return out;
  }
  if (stat) {
    stat.textContent = "Найдено узлов на листе: " + collectNodes().length;
  }
  if (btn) {
    btn.addEventListener("click", function () {
      var nodes = collectNodes();
      try { localStorage.setItem("fm_prorab_nodes_inbox_v1", JSON.stringify(nodes)); } catch (e) {}
      if (stat) stat.textContent = "Передано прорабу узлов: " + nodes.length;
      window.location.href = "/wagon/3/";
    });
  }
})();
