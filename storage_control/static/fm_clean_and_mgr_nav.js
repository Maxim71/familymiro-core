(function () {
  var bus = typeof BroadcastChannel !== "undefined" ? new BroadcastChannel("fm_sync_bus") : null;

  function clearLocalFmKeys() {
    try {
      Object.keys(localStorage).forEach(function (k) {
        if (k.indexOf("fm_") === 0) localStorage.removeItem(k);
      });
    } catch (e) {}
  }

  function onSyncSignal(msg) {
    if (!msg || !msg.type) return;
    if (msg.type === "CLEAN_SLATE") {
      clearLocalFmKeys();
      if (window.location.pathname !== "/new-client/") {
        window.location.href = "/new-client/";
      } else {
        window.location.reload();
      }
    }
  }

  if (bus) {
    bus.onmessage = function (ev) { onSyncSignal(ev.data); };
  }
  window.addEventListener("storage", function (ev) {
    if (ev.key === "fm_sync_pulse" && ev.newValue) {
      try { onSyncSignal(JSON.parse(ev.newValue)); } catch (e) {}
    }
  });

  var p = window.location.pathname;
  var showSwitch = p.indexOf("/new-client/") === 0 || p.indexOf("/manager-project/") === 0;
  if (!showSwitch || document.getElementById("fm-quick-top-nav")) return;
  if (window.matchMedia && window.matchMedia("print").matches) return;

  var bar = document.createElement("div");
  bar.id = "fm-quick-top-nav";
  bar.style.cssText =
    "position:sticky;top:0;z-index:9990;display:flex;gap:8px;align-items:center;flex-wrap:wrap;" +
    "padding:6px 12px;background:#020617;border-bottom:1px solid #1e293b;" +
    "font-family:system-ui,sans-serif;font-size:12px;color:#e2e8f0;";

  var mgrLink = document.createElement("a");
  mgrLink.href = "/manager-project/";
  mgrLink.textContent = "Кабинет менеджера ->";
  mgrLink.style.cssText =
    "padding:5px 10px;border-radius:7px;background:#0f766e;color:#fff;" +
    "text-decoration:none;font-weight:700;";

  var cleanBtn = document.createElement("button");
  cleanBtn.type = "button";
  cleanBtn.textContent = "Общий выключатель: сбросить всё";
  cleanBtn.style.cssText =
    "margin-left:auto;padding:5px 10px;border-radius:7px;border:1px solid #b45309;" +
    "background:#451a03;color:#fde68a;cursor:pointer;font-weight:700;";

  cleanBtn.onclick = function () {
    var payload = { type: "CLEAN_SLATE", ts: Date.now() };
    clearLocalFmKeys();
    try { localStorage.setItem("fm_sync_pulse", JSON.stringify(payload)); } catch (e) {}
    if (bus) bus.postMessage(payload);
    fetch("/api/clean-slate/", { method: "POST" }).finally(function () {
      window.location.href = "/new-client/";
    });
  };

  bar.appendChild(mgrLink);
  bar.appendChild(cleanBtn);

  if (document.body) {
    document.body.insertBefore(bar, document.body.firstChild);
  }
})();
