(function () {
  if (window.location.pathname !== "/foreman-lab/") return;
  if (document.getElementById("fm-foreman-tags")) return;

  var signInp =
    document.querySelector("input[placeholder*='Подпись']") ||
    document.querySelectorAll("input[type='text']")[1] ||
    document.querySelector("input[type='text']");
  var fileInp = document.querySelector("input[type='file']");
  var anchor = (signInp && signInp.closest("form")) || (fileInp && fileInp.parentElement);
  if (!anchor) return;

  var TAGS = [
    { label: "Узел под АОСР", prefix: "[АОСР-344/пр | Узел] ", folder: "01_Узлы_под_АОСР", basis: "Приказ Минстроя РФ № 344/пр", color: "#0284c7" },
    { label: "Бирка в ЖВК", prefix: "[ЖВК | Бирка/сертификат] ", folder: "02_Бирки_и_ЖВК", basis: "СП 48.13330.2019 / ГОСТ 24297", color: "#0f766e" },
    { label: "Брак / пересортица", prefix: "[АКТ-РАСХОЖДЕНИЯ | Брак] ", folder: "03_Брак_и_пересортица", basis: "Акт о расхождении / рекламация", color: "#b45309" }
  ];

  var STORE = "fm_foreman_festival_v1";
  function loadItems() { try { return JSON.parse(localStorage.getItem(STORE) || "[]"); } catch (e) { return []; } }
  function saveItems(list) { try { localStorage.setItem(STORE, JSON.stringify(list.slice(0, 60))); } catch (e) {} }

  function sha256File(file) {
    if (!window.crypto || !window.crypto.subtle || !file.arrayBuffer) {
      return Promise.resolve("no-crypto");
    }
    return file.arrayBuffer().then(function (buf) {
      return window.crypto.subtle.digest("SHA-256", buf);
    }).then(function (hashBuf) {
      return Array.from(new Uint8Array(hashBuf)).map(function (b) {
        return b.toString(16).padStart(2, "0");
      }).join("");
    }).catch(function () { return "hash-err"; });
  }

  var activeTag = TAGS[0];
  var activeFolder = "all";
  var modalIdx = 0;

  var tagBar = document.createElement("div");
  tagBar.id = "fm-foreman-tags";
  tagBar.style.cssText = "display:flex;gap:8px;flex-wrap:wrap;margin:10px 0 6px;font-family:system-ui;font-size:12px;";
  TAGS.forEach(function (t, idx) {
    var b = document.createElement("button");
    b.type = "button";
    b.textContent = t.label;
    b.style.cssText = "padding:6px 11px;border-radius:8px;border:1px solid " + t.color + ";background:" + (idx === 0 ? t.color : "#0b1222") + ";color:#f8fafc;cursor:pointer;font-weight:700;";
    b.onclick = function () {
      activeTag = t;
      tagBar.querySelectorAll("button").forEach(function (x) { x.style.background = "#0b1222"; });
      b.style.background = t.color;
      if (signInp) {
        signInp.value = t.prefix + String(signInp.value || "").replace(/^\[[^\]]+\]\s*/, "");
        signInp.focus();
      }
    };
    tagBar.appendChild(b);
  });
  anchor.parentNode.insertBefore(tagBar, anchor.nextSibling);

  var hub = document.createElement("section");
  hub.id = "fm-festival-hub";
  hub.style.cssText = "margin:14px 0;padding:14px;border-radius:12px;background:#070d1c;border:1px solid #1e293b;color:#e2e8f0;font-family:system-ui;font-size:12px;";
  tagBar.parentNode.insertBefore(hub, tagBar.nextSibling);
  var modal = document.createElement("div");
  modal.style.cssText = "position:fixed;inset:0;background:rgba(2,6,23,.92);display:none;align-items:center;justify-content:center;flex-direction:column;gap:10px;z-index:9999;padding:20px;font-family:system-ui;";
  modal.innerHTML =
    "<img id='fmFestModalImg' style='max-width:90vw;max-height:70vh;border-radius:10px;border:1px solid #334155;'>" +
    "<div id='fmFestModalCap' style='color:#e2e8f0;font-size:13px;text-align:center;'></div>" +
    "<div style='display:flex;gap:8px;flex-wrap:wrap;'>" +
    "<button type='button' id='fmFestPrev'>Назад</button><button type='button' id='fmFestNext'>Вперёд</button>" +
    "<a href='/export/aosr/?format=aosr' style='color:#38bdf8;'>АОСР (344/пр)</a>" +
    "<a href='/export/aosr/?format=ojr' style='color:#93c5fd;'>ОЖР (1026/пр)</a>" +
    "<a href='/export/aosr/?format=jvk' style='color:#34d399;'>ЖВК</a>" +
    "<button type='button' id='fmFestClose'>Закрыть</button></div>";
  document.body.appendChild(modal);

  function visible() {
    var all = loadItems();
    return activeFolder === "all" ? all : all.filter(function (x) { return x.folder === activeFolder; });
  }
  function showSlide(i) {
    var list = visible();
    if (!list.length) return;
    modalIdx = (i + list.length) % list.length;
    var cur = list[modalIdx];
    var hShort = cur.sha256 ? " | sha256:" + cur.sha256.slice(0, 12) : "";
    document.getElementById("fmFestModalImg").src = cur.src;
    document.getElementById("fmFestModalCap").textContent = cur.folder + " - " + cur.caption + hShort;
    modal.style.display = "flex";
  }
  document.getElementById("fmFestPrev").onclick = function () { showSlide(modalIdx - 1); };
  document.getElementById("fmFestNext").onclick = function () { showSlide(modalIdx + 1); };
  document.getElementById("fmFestClose").onclick = function () { modal.style.display = "none"; };
  document.addEventListener("keydown", function (e) {
    if (modal.style.display !== "flex") return;
    if (e.key === "Escape") modal.style.display = "none";
    if (e.key === "ArrowLeft") showSlide(modalIdx - 1);
    if (e.key === "ArrowRight") showSlide(modalIdx + 1);
  });

  function render() {
    var all = loadItems();
    var list = visible();
    var cnt = {};
    all.forEach(function (x) { cnt[x.folder] = (cnt[x.folder] || 0) + 1; });

    var aosrCnt = cnt["01_Узлы_под_АОСР"] || 0;
    var jvkCnt = cnt["02_Бирки_и_ЖВК"] || 0;
    var defectCnt = cnt["03_Брак_и_пересортица"] || 0;
    var gateOpen = jvkCnt >= 1 && aosrCnt >= 2 && defectCnt === 0;
    var gateColor = defectCnt > 0 ? "#ef4444" : (gateOpen ? "#10b981" : "#f59e0b");
    var gateText = defectCnt > 0
      ? "СТОП ГПР: открыт брак (" + defectCnt + ")"
      : (gateOpen
          ? "ГПР ОТКРЫТ: можно закрывать этап"
          : "ГПР ЖДЁТ: ЖВК " + jvkCnt + "/1, пара АОСР " + aosrCnt + "/2, Брак " + defectCnt + "/0");

    var btns = "<button type='button' data-ff='all'>Все (" + all.length + ")</button>" +
      TAGS.map(function (t) {
        var c = cnt[t.folder] || 0;
        return "<button type='button' data-ff='" + t.folder + "'>" + t.folder + " (" + c + ")</button>";
      }).join("");

    var thumbs = list.map(function (it, idx) {
      var shortHash = it.sha256 ? it.sha256.slice(0, 10) : "pending";
      var dupMark = it.duplicate ? " [ДУБЛЬ]" : "";
      return "<div data-slide='" + idx + "' style='min-width:144px;max-width:144px;cursor:pointer;border:1px solid " + (it.duplicate ? "#f59e0b" : "#334155") + ";border-radius:8px;overflow:hidden;background:#0f172a;'>" +
        "<img src='" + it.src + "' style='width:144px;height:84px;object-fit:cover;display:block;'>" +
        "<div style='padding:4px 6px;font-size:10px;color:#94a3b8;font-family:monospace;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;'>#" + shortHash + dupMark + "</div></div>";
    }).join("") || "<span style='color:#94a3b8;'>Выберите тег и прикрепите фото.</span>";

    hub.innerHTML =
      "<div style='display:flex;gap:8px;flex-wrap:wrap;margin-bottom:8px;align-items:center;'>" +
      "<strong style='color:#38bdf8;'>Архив объекта</strong>" +
      "<span id='fm-gpr-gate' data-gate-open='" + (gateOpen ? "1" : "0") + "' style='padding:3px 8px;border-radius:6px;border:1px solid " + gateColor + ";color:" + gateColor + ";font-weight:700;'>" + gateText + "</span>" +
      "<a href='/export/aosr/?format=aosr' style='color:#38bdf8;'>АОСР 344/пр</a>" +
      "<a href='/export/aosr/?format=ojr' style='color:#93c5fd;'>ОЖР 1026/пр</a>" +
      "<a href='/export/aosr/?format=jvk' style='color:#34d399;'>ЖВК</a>" +
      "<button type='button' id='fmExportManifest'>Опись JSON</button></div>" +
      "<div style='display:flex;gap:6px;flex-wrap:wrap;margin-bottom:8px;'>" + btns + "</div>" +
      "<div style='display:flex;gap:8px;overflow-x:auto;'>" + thumbs + "</div>";

    hub.querySelectorAll("button[data-ff]").forEach(function (b) {
      b.onclick = function () { activeFolder = b.getAttribute("data-ff"); render(); };
    });
    hub.querySelectorAll("div[data-slide]").forEach(function (el) {
      el.onclick = function () { showSlide(parseInt(el.getAttribute("data-slide"), 10) || 0); };
    });
    document.getElementById("fmExportManifest").onclick = function () {
      var payload = {
        gpr_gate: { open: gateOpen, jvk: jvkCnt, aosr_pair: aosrCnt, defect: defectCnt },
        files: all.map(function (x) {
          return { folder: x.folder, tag: x.tag, file: x.file, caption: x.caption, basis: x.basis, sha256: x.sha256 || "", duplicate: !!x.duplicate, ts: x.ts };
        })
      };
      var blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
      var a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "archive_manifest_aosr.json";
      a.click();
    };
  }

  if (fileInp) {
    fileInp.addEventListener("change", function () {
      Array.from(fileInp.files || []).slice(0, 6).forEach(function (f) {
        if (!/^image\//.test(f.type)) return;
        sha256File(f).then(function (digest) {
          var rd = new FileReader();
          rd.onload = function () {
            var list = loadItems();
            var isDup = digest.length === 64 && list.some(function (x) { return x.sha256 === digest; });
            list.unshift({
              folder: activeTag.folder,
              tag: activeTag.label,
              file: f.name,
              basis: activeTag.basis,
              caption: (signInp && signInp.value.trim()) || (activeTag.prefix + f.name),
              sha256: digest,
              duplicate: isDup,
              src: String(rd.result || ""),
              ts: new Date().toISOString()
            });
            saveItems(list);
            render();
          };
          rd.readAsDataURL(f);
        });
      });
    });
  }
  render();
})();
