(function () {
  if (document.getElementById("wagon-engine-bar")) return;
  var params = new URLSearchParams(window.location.search);
  var docId = params.get("doc_id") || "83";

  var bar = document.createElement("div");
  bar.id = "wagon-engine-bar";
  bar.style.cssText =
    "position:fixed;bottom:10px;right:10px;z-index:9999;max-width:560px;" +
    "background:#0b1220;color:#e2e8f0;border:1px solid #334155;border-radius:10px;" +
    "padding:8px 12px;font:12px/1.4 system-ui,sans-serif;box-shadow:0 6px 20px rgba(0,0,0,.45)";
  document.body.appendChild(bar);

  var colors = {
    done: "#16a34a",
    running: "#2563eb",
    waiting_warehouse: "#d97706",
    failed: "#dc2626",
    pending: "#475569",
    queued: "#475569"
  };

  function refresh() {
    fetch("/api/wagon-status/" + encodeURIComponent(docId) + "/", { credentials: "same-origin" })
      .then(function (r) { return r.ok \u00b7 r.json() : null; })
      .then(function (data) {
        if (!data || !data.wagons) return;
        var chips = Object.keys(data.wagons).sort().map(function (k) {
          var w = data.wagons[k];
          var bg = colors[w.status] || "#475569";
          var title = (w.note || w.status || "").replace(/"/g, "&quot;");
          return '<span title="' + title + '" style="display:inline-block;margin:2px 3px 2px 0;' +
            'padding:2px 6px;border-radius:5px;background:' + bg + ';color:#fff">\u0412' + k + ":" + w.count + "</span>";
        }).join("");
        var summary = data.assistant_summary
          \u00b7 '<div style="margin-top:4px;color:#94a3b8;max-height:36px;overflow:hidden">' +
            data.assistant_summary.replace(/</g, "&lt;") + "</div>"
          : "";
        bar.innerHTML =
          '<div><b>\u0414\u0432\u0438\u0436\u043e\u043a doc #' + docId + "</b> \u00b7 " + (data.source || "-") + " \u00b7 " + (data.status || "idle") + "</div>" +
          '<div style="margin-top:4px">' + chips + "</div>" + summary;
      })
      .catch(function () {});
  }

  refresh();
  setInterval(refresh, 2500);
})();


(function () {
  function getCookie(name) {
    var m = document.cookie.match(new RegExp("(^| )" + name + "=([^;]+)"));
    return m ? decodeURIComponent(m[2]) : "";
  }
  function bindFactForm() {
    var btns = document.querySelectorAll("button, input[type='submit']");
    for (var i = 0; i < btns.length; i++) {
      var b = btns[i];
      var label = (b.innerText || b.value || "").trim();
      if (label.indexOf("\u0417\u0430\u0444\u0438\u043a\u0441\u0438\u0440\u043e\u0432\u0430\u0442\u044c \u0444\u0430\u043a\u0442") === -1) continue;
      if (b.dataset.bpBound) continue;
      b.dataset.bpBound = "1";
      var wrap = document.createElement("label");
      wrap.style.cssText = "margin-left:8px;font:12px system-ui,sans-serif;color:#e2e8f0;cursor:pointer;display:inline-flex;align-items:center;gap:4px";
      var cb = document.createElement("input");
      cb.type = "checkbox";
      cb.id = "bp-add-schedule";
      wrap.appendChild(cb);
      wrap.appendChild(document.createTextNode("\u0412 \u0433\u0440\u0430\u0444\u0438\u043a (LOGS_TO)"));
      if (b.parentNode) b.parentNode.insertBefore(wrap, b.nextSibling);

      var form = b.closest("form");
      if (form) {
        form.addEventListener("submit", function () {
          var params = new URLSearchParams(window.location.search);
          var docId = params.get("doc_id") || "83";
          var sel = form.querySelector("select");
          var mat = sel ? (sel.options[sel.selectedIndex] ? sel.options[sel.selectedIndex].text : sel.value) : "";
          var qtyInput = form.querySelector("input[type='number'], input[name*='qty'], input[name*='fact'], input[type='text']");
          var qty = qtyInput ? qtyInput.value : "0";
          fetch("/api/record-fact/", {
            method: "POST",
            credentials: "same-origin",
            headers: {
              "Content-Type": "application/json",
              "X-CSRFToken": getCookie("csrftoken")
            },
            body: JSON.stringify({
              doc_id: docId,
              material_name: mat,
              fact_qty: qty || "0",
              add_to_journal: true,
              add_to_schedule: cb.checked
            })
          }).catch(function () {});
        });
      }
    }
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bindFactForm);
  } else {
    bindFactForm();
  }
})();


(function () {
  function getCookie(name) {
    var m = document.cookie.match(new RegExp("(^| )" + name + "=([^;]+)"));
    return m ? decodeURIComponent(m[2]) : "";
  }
  function updateMeta() {
    var bar = document.getElementById("wagon-engine-bar");
    if (!bar) return;
    var params = new URLSearchParams(window.location.search);
    var docId = params.get("doc_id") || "83";
    fetch("/api/wagon-status/" + encodeURIComponent(docId) + "/", { credentials: "same-origin" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (data) {
        if (!data) return;
        var row = document.getElementById("bp-meta-row");
        if (!row) {
          row = document.createElement("div");
          row.id = "bp-meta-row";
          row.style.cssText = "margin-top:5px;padding-top:4px;border-top:1px solid #334155;display:flex;align-items:center;justify-content:space-between;gap:8px;font-size:11px;color:#cbd5e1";
          bar.appendChild(row);
        }
        var j = data.journal_count || 0;
        var s = data.schedule_count || 0;
        var c = (data.seo_forecast && data.seo_forecast.clusters) || 0;
        row.innerHTML =
          "<span>\u0416\u0443\u0440\u043d\u0430\u043b: <b>" + j +
          "</b> \u00b7 \u0413\u0440\u0430\u0444\u0438\u043a: <b>" + s +
          "</b> \u00b7 SEO: <b>" + c + "</b></span>";
        var btn = document.createElement("button");
        btn.id = "bp-wipe-btn";
        btn.type = "button";
        btn.textContent = "\u0421\u0431\u0440\u043e\u0441 doc";
        btn.style.cssText = "background:#7f1d1d;color:#fecaca;border:1px solid #dc2626;border-radius:4px;padding:1px 6px;font-size:11px;cursor:pointer";
        btn.onclick = function () {
          fetch("/api/wipe-doc/", {
            method: "POST",
            credentials: "same-origin",
            headers: {
              "Content-Type": "application/json",
              "X-CSRFToken": getCookie("csrftoken")
            },
            body: JSON.stringify({ doc_id: docId })
          }).then(function () { updateMeta(); });
        };
        row.appendChild(btn);
      })
      .catch(function () {});
  }
  setTimeout(updateMeta, 600);
  setInterval(updateMeta, 3000);
})();


(function () {
  if (window.location.pathname.indexOf("/wagon/2") === -1) return;
  function csrf() {
    var m = document.cookie.match(/(^| )csrftoken=([^;]+)/);
    return m ? decodeURIComponent(m[2]) : "";
  }
  function mountV2Qc() {
    if (document.getElementById("bp-v2-qc-panel")) return;
    var params = new URLSearchParams(window.location.search);
    var docId = params.get("doc_id") || "83";
    fetch("/api/attach-qc/?doc_id=" + encodeURIComponent(docId), { credentials: "same-origin" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) {
        if (!d || !d.ok) return;
        var panel = document.createElement("div");
        panel.id = "bp-v2-qc-panel";
        panel.style.cssText =
          "margin:12px 18px;padding:10px 12px;background:#0f172a;color:#e2e8f0;" +
          "border:1px solid #334155;border-radius:10px;font:12px/1.4 system-ui,sans-serif;" +
          "display:flex;flex-wrap:wrap;gap:8px;align-items:center";
        var opts = (d.nodes || []).map(function (n) {
          return '<option value="' + n.id + '">' + n.title.slice(0, 48) + " (" + n.fact_qty + "/" + n.plan_qty + ")</option>";
        }).join("");
        panel.innerHTML =
          "<b>QC ???? 24297 (" + d.rules_count + " cat ? deficit: " + d.deficit_count + ")</b>" +
          '<select id="qc-node" style="max-width:260px;background:#111827;color:#e2e8f0;border:1px solid #475569;border-radius:5px;padding:4px">' + opts + "</select>" +
          '<select id="qc-cat" style="background:#111827;color:#e2e8f0;border:1px solid #475569;border-radius:5px;padding:4px">' +
          '<option value="metal">metal</option><option value="paint">paint</option><option value="fastener">fastener</option>' +
          '<option value="electric">electric</option><option value="doors_fire">doors_fire</option><option value="concrete">concrete</option>' +
          '<option value="insulation">insulation</option><option value="masonry">masonry</option><option value="hvac">hvac</option>' +
          '<option value="plumbing">plumbing</option><option value="low_current">low_current</option><option value="sitework">sitework</option></select>' +
          '<select id="qc-kind" style="background:#111827;color:#e2e8f0;border:1px solid #475569;border-radius:5px;padding:4px">' +
          '<option value="passport">passport</option><option value="fire_cert">fire_cert</option>' +
          '<option value="cert_conform">cert_conform</option><option value="decl_conform">decl_conform</option><option value="sgr">sgr</option></select>' +
          '<input id="qc-num" placeholder="doc #" style="width:100px;background:#111827;color:#e2e8f0;border:1px solid #475569;border-radius:5px;padding:4px">' +
          '<input id="qc-qty" type="number" step="0.01" placeholder="qty" style="width:80px;background:#111827;color:#e2e8f0;border:1px solid #475569;border-radius:5px;padding:4px">' +
          '<input id="qc-batch" placeholder="batch" style="width:90px;background:#111827;color:#e2e8f0;border:1px solid #475569;border-radius:5px;padding:4px"><input id="qc-sup" placeholder="from / supplier" style="width:120px;background:#111827;color:#e2e8f0;border:1px solid #475569;border-radius:5px;padding:4px"><input id="qc-exp" type="date" style="background:#111827;color:#e2e8f0;border:1px solid #475569;border-radius:5px;padding:4px">' +
          '<button id="qc-save" type="button" style="background:#f59e0b;color:#111827;font-weight:600;border:none;border-radius:5px;padding:5px 10px;cursor:pointer">+ QC</button>' +
          '<span id="qc-res" style="color:#93c5fd"></span>';
        document.body.insertBefore(panel, document.body.firstChild);
        document.getElementById("qc-save").onclick = function () {
          fetch("/api/attach-qc/", {
            method: "POST",
            credentials: "same-origin",
            headers: { "Content-Type": "application/json", "X-CSRFToken": csrf() },
            body: JSON.stringify({
              doc_id: docId,
              node_id: document.getElementById("qc-node").value,
              category: document.getElementById("qc-cat").value,
              doc_kind: document.getElementById("qc-kind").value,
              doc_number: document.getElementById("qc-num").value,
              covered_qty: document.getElementById("qc-qty").value || "0",
              batch_no: document.getElementById("qc-batch").value || "",
              supplier: document.getElementById("qc-sup").value || "",
              valid_until: document.getElementById("qc-exp").value || ""
            })
          })
            .then(function (r) { return r.json(); })
            .then(function (out) {
              var g = out.gate || {};
              document.getElementById("qc-res").textContent = out.ok
                ? g.status + " | release=" + g.releasable_to_work + " | missing=" + (g.missing || []).join(",")
                : (out.error || "err");
            });
        };
      })
      .catch(function () {});
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", mountV2Qc);
  } else {
    mountV2Qc();
  }
})();


(function () {
  if (window.location.pathname.indexOf("/wagon/2") === -1) return;

  function parsePlan(text) {
    var m = (text || "").match(/(\d+[.,]?\d*)\s*(?:\u0448\u0442|\u043c|\u043a\u0433|\u043b|\u0442)/i);
    if (!m) return 0;
    return parseFloat(m[1].replace(",", ".")) || 0;
  }

  function mountWmsPackAndGuard() {
    if (document.getElementById("bp-pack-mult")) return;
    var qtyInput = document.querySelector("input[placeholder*='\u0424\u0430\u043a\u0442'], input[name*='fact'], input[name*='qty']");
    if (!qtyInput || !qtyInput.parentNode) return;
    var form = qtyInput.closest("form");
    var sel = form ? form.querySelector("select") : null;

    var mult = document.createElement("select");
    mult.id = "bp-pack-mult";
    mult.title = "\u041a\u0440\u0430\u0442\u043d\u043e\u0441\u0442\u044c \u0442\u0430\u0440\u044b";
    mult.style.cssText = "margin-left:6px;background:#111827;color:#e2e8f0;border:1px solid #475569;border-radius:6px;padding:5px 6px;font:12px system-ui,sans-serif";
    var opts = [
      ["1", "\u00d71 \u0431\u0430\u0437."],
      ["6", "\u00d76 \u0445\u043b\u044b\u0441\u0442"],
      ["20", "\u00d720 \u0432\u0435\u0434\u0440\u043e"],
      ["25", "\u00d725 \u043c\u0435\u0448\u043e\u043a"],
      ["100", "\u00d7100 \u0431\u0443\u0445\u0442\u0430/\u0443\u043f."]
    ];
    opts.forEach(function (o) {
      var el = document.createElement("option");
      el.value = o[0];
      el.textContent = o[1];
      mult.appendChild(el);
    });

    var badge = document.createElement("span");
    badge.id = "bp-delta-guard";
    badge.style.cssText = "margin-left:6px;font:11px system-ui,sans-serif;color:#93c5fd";

    qtyInput.parentNode.insertBefore(mult, qtyInput.nextSibling);
    mult.parentNode.insertBefore(badge, mult.nextSibling);

    function calcEffective() {
      var raw = parseFloat(String(qtyInput.value || "").replace(",", "."));
      var k = parseFloat(mult.value) || 1;
      if (isNaN(raw) || raw <= 0) return { eff: 0, plan: 0, pct: 0 };
      var eff = Math.round(raw * k * 1000) / 1000;
      var optText = sel && sel.options[sel.selectedIndex] ? sel.options[sel.selectedIndex].text : "";
      var plan = parsePlan(optText);
      var pct = plan > 0 ? Math.round(((eff - plan) / plan) * 1000) / 10 : 0;
      return { eff: eff, plan: plan, pct: pct };
    }

    function refreshBadge() {
      var st = calcEffective();
      if (st.eff <= 0) {
        badge.textContent = "";
        return;
      }
      var warn = st.plan > 0 && Math.abs(st.pct) > 10;
      badge.style.color = warn ? "#fbbf24" : "#86efac";
      badge.textContent = "= " + st.eff + (st.plan > 0 ? " (" + (st.pct >= 0 ? "+" : "") + st.pct + "%)" : "");
    }

    qtyInput.addEventListener("input", refreshBadge);
    mult.addEventListener("change", refreshBadge);
    if (sel) sel.addEventListener("change", refreshBadge);

    if (form) {
      form.addEventListener("submit", function (ev) {
        var st = calcEffective();
        if (st.eff <= 0) return;
        if (st.plan > 0 && Math.abs(st.pct) > 10) {
          var msg = "\u041e\u0442\u043a\u043b\u043e\u043d\u0435\u043d\u0438\u0435 " +
            (st.pct >= 0 ? "+" : "") + st.pct + "% (\u0444\u0430\u043a\u0442 " + st.eff +
            " \u043f\u0440\u043e\u0442\u0438\u0432 \u043f\u043b\u0430\u043d\u0430 " + st.plan +
            "). \u041f\u043e\u0434\u0442\u0432\u0435\u0440\u0434\u0438\u0442\u044c?";
          if (!window.confirm(msg)) {
            ev.preventDefault();
            ev.stopImmediatePropagation();
            return;
          }
        }
        if ((parseFloat(mult.value) || 1) > 1) {
          qtyInput.value = String(st.eff);
          mult.value = "1";
        }
      }, true);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", mountWmsPackAndGuard);
  } else {
    mountWmsPackAndGuard();
  }
})();


(function () {
  if (window.location.pathname.indexOf("/wagon/2") === -1) return;
  function renderBuckets() {
    var params = new URLSearchParams(window.location.search);
    var docId = params.get("doc_id") || "83";
    fetch("/api/wms-buckets/" + encodeURIComponent(docId) + "/", { credentials: "same-origin" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) {
        if (!d || !d.ok) return;
        var byTitle = {};
        (d.buckets || []).forEach(function (b) {
          var k = (b.title || "").trim().toLowerCase();
          if (!byTitle[k]) byTitle[k] = {};
          byTitle[k][b.bucket_type] = b;
        });
        document.querySelectorAll("table tbody tr").forEach(function (tr) {
          if (tr.dataset.bpBktDone) return;
          var txt = (tr.innerText || "").toLowerCase();
          var hitKey = Object.keys(byTitle).find(function (k) { return k && txt.indexOf(k.slice(0, 22)) !== -1; });
          if (!hitKey) return;
          tr.dataset.bpBktDone = "1";
          var g = byTitle[hitKey];
          var wrap = document.createElement("div");
          wrap.className = "bp-v2-buckets";
          wrap.style.cssText = "margin-top:4px;display:flex;flex-wrap:wrap;gap:4px;font:10px system-ui,sans-serif";
          [["available", "#14532d", "#86efac", "OK"], ["quarantine", "#78350f", "#fde68a", "QC"], ["shortage", "#7f1d1d", "#fecaca", "DEF"]].forEach(function (x) {
            var obj = g[x[0]];
            if (!obj) return;
            var sp = document.createElement("span");
            sp.title = obj.id + " [" + obj.category + "]";
            sp.style.cssText = "padding:1px 5px;border-radius:4px;background:" + x[1] + ";color:" + x[2];
            sp.textContent = x[3] + ":" + obj.qty;
            wrap.appendChild(sp);
          });
          (tr.querySelector("td:last-child") || tr).appendChild(wrap);
        });
      })
      .catch(function () {});
  }
  setTimeout(renderBuckets, 700);
})();


(function () {
  if (window.location.pathname.indexOf("/wagon/2") === -1) return;
  function syncV2Cards() {
    var params = new URLSearchParams(window.location.search);
    var docId = params.get("doc_id") || "83";
    fetch("/api/attach-qc/?doc_id=" + encodeURIComponent(docId), { credentials: "same-origin" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) {
        if (!d || !d.ok) return;
        var vals = [String(d.positions_count), String(d.deficit_count), String(d.rules_count)];
        var idx = 0;
        document.querySelectorAll("div, span").forEach(function (el) {
          if (idx >= 3 || el.children.length > 0) return;
          var t = (el.textContent || "").trim();
          if (t === "61" || t === "0" || t === "1") {
            el.dataset.bpV2LiveKpi = "1";
            el.textContent = vals[idx++];
          }
        });
      })
      .catch(function () {});
  }
  setTimeout(syncV2Cards, 300);
  window.addEventListener("pageshow", syncV2Cards);
})();


(function () {
  if (window.location.pathname.indexOf("/warehouse/m15") === -1) return;
  function csrf() {
    var m = document.cookie.match(/(^| )csrftoken=([^;]+)/);
    return m ? decodeURIComponent(m[2]) : "";
  }
  function mountM15() {
    if (document.getElementById("bp-m15-form")) return;
    var params = new URLSearchParams(window.location.search);
    var docId = params.get("doc_id") || "83";
    fetch("/api/attach-qc/?doc_id=" + encodeURIComponent(docId), { credentials: "same-origin" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) {
        if (!d || !d.ok) return;
        var box = document.createElement("div");
        box.id = "bp-m15-form";
        box.style.cssText =
          "margin:12px 18px;padding:10px 12px;background:#0f172a;color:#e2e8f0;" +
          "border:1px solid #334155;border-radius:10px;font:12px/1.4 system-ui,sans-serif;" +
          "display:flex;flex-wrap:wrap;gap:8px;align-items:center";
        var opts = (d.nodes || []).map(function (n) {
          return '<option value="' + n.id + '">' + n.title.slice(0, 44) + " (plan=" + n.plan_qty + ")</option>";
        }).join("");
        box.innerHTML =
          "<b>M-15 / FEFO</b>" +
          '<select id="m15-node" style="max-width:250px;background:#111827;color:#e2e8f0;border:1px solid #475569;border-radius:5px;padding:4px">' + opts + "</select>" +
          '<select id="m15-op" style="background:#111827;color:#e2e8f0;border:1px solid #475569;border-radius:5px;padding:4px">' +
          '<option value="issue_m15">issue_m15</option><option value="reserve">reserve</option></select>' +
          '<select id="m15-rtype" style="background:#111827;color:#e2e8f0;border:1px solid #475569;border-radius:5px;padding:4px">' +
          '<option value="member">member</option><option value="foreman">foreman</option>' +
          '<option value="subcontractor">subcontractor</option><option value="organization">organization</option>' +
          '<option value="shop_order">shop_order</option></select>' +
          '<input id="m15-rid" placeholder="recipient_id" value="brigade-1" style="width:95px;background:#111827;color:#e2e8f0;border:1px solid #475569;border-radius:5px;padding:4px">' +
          '<input id="m15-ref" placeholder="M15-#" value="M15-001" style="width:85px;background:#111827;color:#e2e8f0;border:1px solid #475569;border-radius:5px;padding:4px">' +
          '<input id="m15-qty" type="number" step="0.01" placeholder="fact qty" style="width:80px;background:#111827;color:#e2e8f0;border:1px solid #475569;border-radius:5px;padding:4px">' +
          '<input id="m15-reason" placeholder="reason (delta)" style="width:140px;background:#111827;color:#e2e8f0;border:1px solid #475569;border-radius:5px;padding:4px">' +
          '<button id="m15-send" type="button" style="background:#2563eb;color:#fff;border:none;border-radius:5px;padding:5px 10px;cursor:pointer">OK</button>' +
          '<span id="m15-out" style="color:#93c5fd"></span>';
        document.body.insertBefore(box, document.body.firstChild);

        function refreshBal() {
          var nid = document.getElementById("m15-node").value;
          var rid = document.getElementById("m15-rid").value;
          fetch("/api/stock-allocate/?doc_id=" + encodeURIComponent(docId) + "&node_id=" + encodeURIComponent(nid) + "&viewer_id=" + encodeURIComponent(rid), { credentials: "same-origin" })
            .then(function (r) { return r.json(); })
            .then(function (b) {
              var x = b.balance || {};
              document.getElementById("m15-out").textContent =
                "proj=" + x.project_qty + " | fact=" + x.issued_m15_deducted +
                " | delta=" + x.delta_qty + " (" + x.delta_kind + ") | free=" + x.free_qty;
            });
        }
        document.getElementById("m15-node").onchange = refreshBal;
        document.getElementById("m15-rid").onchange = refreshBal;
        refreshBal();

        document.getElementById("m15-send").onclick = function () {
          fetch("/api/stock-allocate/", {
            method: "POST",
            credentials: "same-origin",
            headers: { "Content-Type": "application/json", "X-CSRFToken": csrf() },
            body: JSON.stringify({
              doc_id: docId,
              node_id: document.getElementById("m15-node").value,
              op_kind: document.getElementById("m15-op").value,
              recipient_type: document.getElementById("m15-rtype").value,
              recipient_id: document.getElementById("m15-rid").value,
              doc_ref: document.getElementById("m15-ref").value,
              qty: document.getElementById("m15-qty").value || "0",
              reason: document.getElementById("m15-reason").value || ""
            })
          })
            .then(function (r) { return r.json(); })
            .then(function (res) {
              if (res.ok) {
                refreshBal();
              } else {
                document.getElementById("m15-out").textContent = res.error + " (usable=" + (res.usable || 0) + ")";
              }
            });
        };
      })
      .catch(function () {});
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", mountM15);
  } else {
    mountM15();
  }
})();


(function () {
  if (window.location.pathname.indexOf("/manager-console") === -1) return;
  function csrf() {
    var m = document.cookie.match(/(^| )csrftoken=([^;]+)/);
    return m ? decodeURIComponent(m[2]) : "";
  }
  function fillBlocked() {
    var tb = document.querySelector("#blocked-tbl tbody");
    if (!tb) return;
    fetch("/api/blocked-analogs/", { credentials: "same-origin" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) {
        if (!d || !d.items) return;
        tb.innerHTML = "";
        d.items.forEach(function (x) {
          var tr = document.createElement("tr");
          tr.dataset.bpForceBlockedLoad = "1";
          [
            String(x.event_id),
            String(x.source_title || "").slice(0, 34) + " (" + x.source_type + ")",
            String(x.candidate_pattern || "") + " (" + x.candidate_category + ")",
            String(x.decision_comment || x.auto_comment || ""),
            x.decision === "pending" ? "Blocked" : String(x.decision)
          ].forEach(function (val) {
            var td = document.createElement("td");
            td.textContent = val;
            tr.appendChild(td);
          });
          var tdAct = document.createElement("td");
          var hint = document.createElement("div");
          hint.style.cssText = "font-size:11px;color:#93c5fd;margin-bottom:3px";
          hint.textContent = x.route_to || "";
          tdAct.appendChild(hint);
          var okBtn = document.createElement("button");
          okBtn.type = "button";
          okBtn.textContent = "OK";
          okBtn.onclick = function () {
            var c = window.prompt("Comment", "") || "";
            fetch("/api/blocked-analogs/", {
              method: "POST",
              credentials: "same-origin",
              headers: { "Content-Type": "application/json", "X-CSRFToken": csrf() },
              body: JSON.stringify({ event_id: x.event_id, decision: "approved_exception", comment: c, src_type: x.source_type, dst_type: x.candidate_category })
            }).then(fillBlocked);
          };
          var noBtn = document.createElement("button");
          noBtn.type = "button";
          noBtn.textContent = "NO";
          noBtn.style.marginLeft = "4px";
          noBtn.onclick = function () {
            var c = window.prompt("Comment", "") || "";
            fetch("/api/blocked-analogs/", {
              method: "POST",
              credentials: "same-origin",
              headers: { "Content-Type": "application/json", "X-CSRFToken": csrf() },
              body: JSON.stringify({ event_id: x.event_id, decision: "rejected_final", comment: c })
            }).then(fillBlocked);
          };
          tdAct.appendChild(okBtn);
          tdAct.appendChild(noBtn);
          tr.appendChild(tdAct);
          tb.appendChild(tr);
        });
      });
  }
  /* replaced by renderSmart */
})();


(function () {
  if (window.location.pathname.indexOf("/manager-console") === -1) return;
  function csrf() {
    var m = document.cookie.match(/(^| )csrftoken=([^;]+)/);
    return m ? decodeURIComponent(m[2]) : "";
  }
  function mountFilter() {
    var tbl = document.getElementById("blocked-tbl");
    if (!tbl || document.getElementById("bp-sev-filter")) return;
    var bar = document.createElement("div");
    bar.className = "row";
    bar.innerHTML =
      '<select id="bp-sev-filter" style="background:#111827;color:#e2e8f0;border:1px solid #475569;border-radius:6px;padding:5px 8px">' +
      '<option value="">ALL (P1/P2/P3)</option>' +
      '<option value="P1">P1</option><option value="P2">P2</option><option value="P3">P3</option></select>' +
      '<input id="bp-doc-filter" placeholder="doc_id (83)" style="width:110px">';
    tbl.parentNode.insertBefore(bar, tbl);
    function applyFilter() {
      var sev = document.getElementById("bp-sev-filter").value;
      var did = document.getElementById("bp-doc-filter").value.trim();
      var url = "/api/blocked-analogs/?severity=" + encodeURIComponent(sev) + "&doc_id=" + encodeURIComponent(did);
      fetch(url, { credentials: "same-origin" })
        .then(function (r) { return r.json(); })
        .then(function (d) {
          var tb = tbl.querySelector("tbody");
          if (!tb) return;
          tb.innerHTML = "";
          (d.items || []).forEach(function (x) {
            var tr = document.createElement("tr");
            [
              "doc#" + x.doc_id,
              String(x.source_title || "").slice(0, 30) + " (" + x.source_type + ")",
              x.candidate_pattern + " (" + x.candidate_category + ")",
              x.decision_comment || x.auto_comment,
              x.decision === "pending" ? x.verdict : x.decision
            ].forEach(function (v) {
              var td = document.createElement("td");
              td.textContent = v;
              tr.appendChild(td);
            });
            var tdA = document.createElement("td");
            [["OK", "approved_exception", x.source_type, x.candidate_category], ["NO", "rejected_final", "", ""]].forEach(function (b, idx) {
              var btn = document.createElement("button");
              btn.type = "button";
              btn.textContent = b[0];
              if (idx > 0) btn.style.marginLeft = "4px";
              btn.onclick = function () {
                var c = window.prompt("Comment", "") || "";
                fetch("/api/blocked-analogs/", {
                  method: "POST",
                  credentials: "same-origin",
                  headers: { "Content-Type": "application/json", "X-CSRFToken": csrf() },
                  body: JSON.stringify({ event_id: x.event_id, decision: b[1], comment: c, src_type: b[2], dst_type: b[3] })
                }).then(applyFilter);
              };
              tdA.appendChild(btn);
            });
            tr.appendChild(tdA);
            tb.appendChild(tr);
          });
        });
    }
    document.getElementById("bp-sev-filter").onchange = applyFilter;
    document.getElementById("bp-doc-filter").oninput = applyFilter;
    setTimeout(applyFilter, 350);
  }
  setTimeout(mountFilter, 400);
})();


(function () {
  if (window.location.pathname.indexOf("/manager-console") === -1) return;
  function csrf() {
    var m = document.cookie.match(/(^| )csrftoken=([^;]+)/);
    return m ? decodeURIComponent(m[2]) : "";
  }
  function renderSmart() {
    var tbl = document.getElementById("blocked-tbl");
    if (!tbl) return;
    var sevEl = document.getElementById("bp-sev-filter");
    var docEl = document.getElementById("bp-doc-filter");
    var sev = sevEl ? sevEl.value : "";
    var did = docEl ? docEl.value.trim() : "";
    fetch("/api/blocked-analogs/?severity=" + encodeURIComponent(sev) + "&doc_id=" + encodeURIComponent(did), { credentials: "same-origin" })
      .then(function (r) { return r.json(); })
      .then(function (d) {
        var tb = tbl.querySelector("tbody");
        if (!tb) return;
        tb.innerHTML = "";
        (d.items || []).forEach(function (x) {
          var tr = document.createElement("tr");
          tr.dataset.bpRiskNsiV2 = "1";
          var riskFmt = Math.round(x.risk_rub || 0).toLocaleString("ru-RU") + " \u20bd";
          var cols = [
            "docs:" + (x.doc_ids || [x.doc_id]).join(","),
            String(x.source_title || "").slice(0, 28) + " (" + x.source_type + ")",
            x.candidate_pattern + " (" + x.candidate_category + ")",
            (x.decision_comment || x.auto_comment) + " | " + riskFmt,
            x.decision === "pending" ? x.verdict : x.decision
          ];
          cols.forEach(function (val, idx) {
            var td = document.createElement("td");
            td.textContent = val;
            if (idx === 3 && (x.risk_rub || 0) >= 500000) {
              td.style.color = "#fca5a5";
              td.style.fontWeight = "600";
            }
            tr.appendChild(td);
          });
          var tdAct = document.createElement("td");
          var btns = x.severity === "P3"
            ? [["\u0412 \u041d\u0421\u0418", "sent_to_nsi"]]
            : [["OK (" + (x.event_ids || [x.event_id]).length + ")", "approved_exception"], ["NO", "rejected_final"]];
          btns.forEach(function (b, bi) {
            var btn = document.createElement("button");
            btn.type = "button";
            btn.textContent = b[0];
            if (bi > 0) btn.style.marginLeft = "4px";
            if (b[1] === "sent_to_nsi") btn.style.background = "#d97706";
            btn.onclick = function () {
              var c = window.prompt("Comment", "") || "";
              fetch("/api/blocked-analogs/", {
                method: "POST",
                credentials: "same-origin",
                headers: { "Content-Type": "application/json", "X-CSRFToken": csrf() },
                body: JSON.stringify({
                  event_ids: x.event_ids || [x.event_id],
                  doc_id: x.doc_id,
                  source_title: x.source_title,
                  decision: b[1],
                  comment: c,
                  src_type: x.source_type,
                  dst_type: x.candidate_category
                })
              }).then(renderSmart);
            };
            tdAct.appendChild(btn);
          });
          tr.appendChild(tdAct);
          tb.appendChild(tr);
        });
      });
  }
  setTimeout(renderSmart, 150); window.addEventListener('load', renderSmart);
  setTimeout(function () {
    var sevEl = document.getElementById("bp-sev-filter");
    var docEl = document.getElementById("bp-doc-filter");
    if (sevEl) sevEl.onchange = renderSmart;
    if (docEl) docEl.oninput = renderSmart;
  }, 600);
})();


(function () {
  if (window.location.pathname.indexOf("/manager-console") === -1) return;
  function ensureRows() {
    var tb = document.querySelector("#blocked-tbl tbody");
    if (!tb || tb.children.length > 0) return;
    tb.dataset.bpDirectDiag = "1";
    fetch("/api/blocked-analogs/", { credentials: "same-origin" })
      .then(function (r) {
        if (!r.ok) throw new Error("HTTP " + r.status);
        return r.json();
      })
      .then(function (d) {
        if (!d || !d.items || !d.items.length) {
          tb.innerHTML = '<tr><td colspan="6">0 rows in /api/blocked-analogs/</td></tr>';
          return;
        }
        tb.innerHTML = "";
        d.items.forEach(function (x) {
          var tr = document.createElement("tr");
          var riskFmt = Math.round(x.risk_rub || 0).toLocaleString("ru-RU") + " \u20bd";
          [
            "docs:" + (x.doc_ids || [x.doc_id]).join(","),
            String(x.source_title || "").slice(0, 28) + " (" + x.source_type + ")",
            String(x.candidate_pattern || "") + " (" + x.candidate_category + ")",
            String(x.decision_comment || x.auto_comment || "") + " | " + riskFmt,
            x.decision === "pending" ? String(x.verdict || "") : String(x.decision || "")
          ].forEach(function (v) {
            var td = document.createElement("td");
            td.textContent = v;
            tr.appendChild(td);
          });
          var tdA = document.createElement("td");
          var b = document.createElement("button");
          b.type = "button";
          b.textContent = x.severity === "P3" ? "\u0412 \u041d\u0421\u0418" : "OK (" + (x.event_ids || [x.event_id]).length + ")";
          tdA.appendChild(b);
          tr.appendChild(tdA);
          tb.appendChild(tr);
        });
      })
      .catch(function (err) {
        tb.innerHTML = '<tr><td colspan="6">ERR: ' + String(err.message || err) + "</td></tr>";
      });
  }
  setTimeout(ensureRows, 900);
})();


(function () {
  if (window.location.pathname.indexOf("/market-hub/seo") === -1) return;
  function linkChips() {
    document.querySelectorAll("span, a, button").forEach(function (el) {
      if (el.dataset.bpSeoChipLink || el.children.length > 0) return;
      var txt = (el.textContent || "").trim();
      if (!txt || txt.length > 28 || txt.indexOf(":") !== -1) return;
      var parentText = (el.parentElement && el.parentElement.textContent) || "";
      if (parentText.indexOf("\u0424\u0438\u043b\u044c\u0442\u0440\u044b") === -1) return;
      el.dataset.bpSeoChipLink = "1";
      el.style.cursor = "pointer";
      el.title = "Partner League: " + txt;
      el.addEventListener("click", function (ev) {
        ev.preventDefault();
        window.location.href = "/partner-go/?q=" + encodeURIComponent(txt);
      });
    });
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", linkChips);
  } else {
    linkChips();
  }
})();


(function () {
  if (window.location.pathname.indexOf("/market-hub/seo") === -1) return;
  function injectJsonLd() {
    var params = new URLSearchParams(window.location.search);
    var docId = params.get("doc_id") || "83";
    fetch("/api/shop-feed/?doc_id=" + encodeURIComponent(docId), { credentials: "same-origin" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) {
        if (!d || !d.seo_jsonld || document.getElementById("bp-seo-jsonld-tag")) return;
        var sc = document.createElement("script");
        sc.id = "bp-seo-jsonld-tag";
        sc.type = "application/ld+json";
        sc.text = JSON.stringify(d.seo_jsonld);
        document.head.appendChild(sc);
      })
      .catch(function () {});
  }
  document.querySelectorAll("[data-bp-seo-chip-link='1'], a[href*='/partner-go/']").forEach(function (el) {
    el.setAttribute("rel", "nofollow sponsored");
  });
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", injectJsonLd);
  } else {
    injectJsonLd();
  }
})();


(function () {
  if (window.location.pathname.indexOf("/market-hub/seo") === -1) return;
  function renderQuietCards() {
    var params = new URLSearchParams(window.location.search);
    var docId = params.get("doc_id") || "83";
    fetch("/api/shop-feed/?doc_id=" + encodeURIComponent(docId), { credentials: "same-origin" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) {
        if (!d || d.channel !== "catalog_direct_no_pdf" || !d.offers || !d.offers.length) return;
        if (document.getElementById("bp-clean-shop-grid")) return;
        var grid = document.createElement("div");
        grid.id = "bp-clean-shop-grid";
        grid.style.cssText =
          "display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));" +
          "gap:14px;padding:18px;max-width:1200px;margin:0 auto;font-family:system-ui,sans-serif";
        d.offers.forEach(function (o) {
          var card = document.createElement("div");
          card.style.cssText =
            "background:#0f172a;border:1px solid #334155;border-radius:14px;" +
            "padding:14px;color:#f8fafc;display:flex;flex-direction:column;gap:8px";
          var title = document.createElement("div");
          title.style.cssText = "font-size:15px;font-weight:700";
          title.textContent = o.title;
          var meta = document.createElement("div");
          meta.style.cssText = "font-size:13px;color:#94a3b8";
          meta.textContent = o.price + " \u20bd \u00b7 " + o.pack_label;
          var link = document.createElement("a");
          link.href = "/partner-go/?q=" + encodeURIComponent(o.title);
          link.setAttribute("rel", "nofollow sponsored");
          link.style.cssText =
            "margin-top:auto;display:inline-block;text-align:center;padding:8px 10px;" +
            "border-radius:8px;background:#0284c7;color:#fff;text-decoration:none;font-size:13px;font-weight:600";
          link.textContent = "\u041f\u0435\u0440\u0435\u0439\u0442\u0438 \u043a \u043f\u043e\u043a\u0443\u043f\u043a\u0435";
          card.appendChild(title);
          card.appendChild(meta);
          card.appendChild(link);
          grid.appendChild(card);
        });
        document.querySelectorAll("div, section, article").forEach(function (el) {
          if (el.children.length > 0 && el.textContent.indexOf("SEO Title:") !== -1 && el.textContent.length < 900) {
            el.style.display = "none";
          }
        });
        document.body.insertBefore(grid, document.body.firstChild);
      })
      .catch(function () {});
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", renderQuietCards);
  } else {
    renderQuietCards();
  }
})();
