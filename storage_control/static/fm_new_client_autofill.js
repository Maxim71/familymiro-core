(function () {
  if (!window.location.pathname.startsWith("/new-client/")) return;

  var fileInp = document.querySelector("input[type='file']");
  if (!fileInp || document.getElementById("fm-nc-risk-passport")) return;

  var box = document.createElement("div");
  box.id = "fm-nc-risk-passport";
  box.style.cssText =
    "margin:12px 0;padding:10px 14px;border-radius:10px;background:#0b1222;" +
    "border:1px solid #0284c7;color:#e2e8f0;font-family:system-ui;font-size:12px;display:none;";
  fileInp.parentNode.appendChild(box);

  function findField(hints) {
    var result = null;
    document.querySelectorAll("input[type='text'], input:not([type]), textarea").forEach(function (el) {
      if (result) return;
      var lbl = "";
      if (el.id) {
        var lEl = document.querySelector("label[for='" + el.id + "']");
        if (lEl) lbl += " " + lEl.textContent;
      }
      if (el.parentElement) lbl += " " + el.parentElement.textContent;
      lbl += " " + (el.getAttribute("placeholder") || "") + " " + (el.name || "");
      var low = lbl.toLowerCase();
      if (hints.some(function (h) { return low.indexOf(h) !== -1; })) {
        result = el;
      }
    });
    return result;
  }

  function fill(el, val) {
    if (!el || !val) return false;
    el.value = val;
    el.dispatchEvent(new Event("input", { bubbles: true }));
    el.dispatchEvent(new Event("change", { bubbles: true }));
    el.style.borderColor = "#10b981";
    return true;
  }

  fileInp.addEventListener("change", function () {
    var f = fileInp.files && fileInp.files[0];
    if (!f) return;
    var reader = new FileReader();
    reader.onload = function () {
      var raw = String(reader.result || "") + "\n" + (f.name || "");
      var mFloors = raw.match(/(\d{1,2})\s*(?:-?\s*ти\s*этаж|этаж(?:а|ей|н)|эт\.)/i);
      var mH = raw.match(/этажного здания[\s\S]{0,40}?(\d+(?:[.,]\d+)?)\s*м/i);
      var mFlH = raw.match(/высота типового этажа[\s\S]{0,40}?(\d+(?:[.,]\d+)?)\s*м/i);
      var mAxes = raw.match(/оси\s*[:\-]?\s*([0-9]+\s*[-–]\s*[0-9]+(?:\s*[/,]\s*[А-ЯA-Z]\s*[-–]\s*[А-ЯA-Z])?)/i);
      var mDims = raw.match(/(\d+(?:[.,]\d+)?)\s*[xх×]\s*(\d+(?:[.,]\d+)?)\s*м/i);

      var floorParts = [];
      if (mFloors) floorParts.push(mFloors[1] + " эт.");
      if (mH) floorParts.push("высота " + mH[1].replace(",", ".") + " м");
      if (mFlH) floorParts.push("этаж " + mFlH[1].replace(",", ".") + " м");

      var filled = [];
      if (mAxes && fill(findField(["оси", "координацион"]), "Оси " + mAxes[1])) {
        filled.push("оси");
      }
      if (floorParts.length && fill(findField(["этаж", "высот"]), floorParts.join(", "))) {
        filled.push("этажность и высоты");
      }
      if (mDims && fill(findField(["габарит", "длина", "ширина"]), "Длина " + mDims[1] + " м x Ширина " + mDims[2] + " м")) {
        filled.push("габариты");
      }

      var ocMatches = raw.match(/(?:^|[\s(>])ОЦ-\d+/gi) || [];
      var uniqueOc = Array.from(new Set(ocMatches.map(function (x) { return x.trim().toUpperCase(); })));
      var hasKgInsul = /(утеплит|минват)[^\n]{0,60}кг/i.test(raw);
      var hasTonAnchor = /(анкер|ejot)[^\n]{0,60}\s[ТT]\b/i.test(raw);

      var risks = [];
      if (uniqueOc.length) {
        risks.push("Узлы ПТО (" + uniqueOc.length + " шт.: " + uniqueOc.slice(0, 4).join(", ") + ") - вынести прорабу отдельно от закупки");
      }
      if (hasKgInsul) {
        risks.push("Утеплитель указан в кг / плотности - проверить перевод в площадь (м2) и толщину");
      }
      if (hasTonAnchor) {
        risks.push("Крепёж/анкеры имеют единицу 'Т' - перевести в 'шт.' до запроса цен у дилеров");
      }
      if (!risks.length) {
        risks.push("Явных конфликтов единиц в текстовом слое файла не найдено - полная сверка выполнится после импорта");
      }

      box.style.display = "block";
      box.innerHTML =
        "<div style='font-weight:700;color:#38bdf8;margin-bottom:4px;'>Паспорт рисков альбома: " +
        f.name.replace(/</g, "&lt;") +
        (filled.length ? " (подставлено: " + filled.join(", ") + ")" : "") +
        "</div><ul style='margin:4px 0 0 18px;padding:0;display:grid;gap:3px;'>" +
        risks.map(function (r) { return "<li>" + r + "</li>"; }).join("") +
        "</ul>";
    };
    reader.readAsText(f.slice(0, 262144), "utf-8");
  });
})();
