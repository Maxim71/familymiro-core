(function () {
  if (!window.location.pathname.startsWith("/blog/")) return;
  if (document.getElementById("fm-blog-carousel")) return;

  var main = document.querySelector("main") || document.body;
  var reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  var bgGrid = document.createElement("div");
  bgGrid.style.cssText =
    "position:fixed;inset:-40px;z-index:-1;pointer-events:none;" +
    "background-image:linear-gradient(rgba(56,189,248,.06) 1px,transparent 1px)," +
    "linear-gradient(90deg,rgba(56,189,248,.06) 1px,transparent 1px);" +
    "background-size:44px 44px;will-change:transform;";
  document.body.appendChild(bgGrid);

  var SLIDES = [
    { key: "cable", title: "Кабельные трассы ЭС 0.4 кВ", note: "ПвБШвнг(А)-LS-1, барабаны, трубы Ø110 SN10, муфты СТп" },
    { key: "facade", title: "Вентилируемый фасад НВФ", note: "Кронштейны, минвата в 2 слоя, ветрозащита, облицовка RAL" },
    { key: "pto", title: "Узлы ОЦ и фотофиксация АОСР", note: "Пара снимков (общий + крупный) и проверка SHA-256" }
  ];

  var PHOTO_KEY = "fm_blog_slot_photos_v1";
  function loadPhotos() { try { return JSON.parse(localStorage.getItem(PHOTO_KEY) || "{}"); } catch (e) { return {}; } }
  function savePhotos(m) { try { localStorage.setItem(PHOTO_KEY, JSON.stringify(m)); } catch (e) {} }

  var cur = 0;
  var wrap = document.createElement("section");
  wrap.id = "fm-blog-carousel";
  wrap.style.cssText =
    "padding:14px;border-radius:14px;background:linear-gradient(135deg,#0b1222,#082f49);" +
    "border:1px solid #0284c7;display:grid;gap:10px;will-change:transform;";

  function renderSlide() {
    var s = SLIDES[cur];
    var photos = loadPhotos();
    var imgSrc = photos[s.key] || "";
    var mediaHtml = imgSrc
      ? "<img src='" + imgSrc + "' alt='" + s.title + "' style='width:100%;height:190px;object-fit:cover;border-radius:10px;border:1px solid #334155;'>"
      : "<div style='height:190px;border-radius:10px;border:1px dashed #38bdf8;background:#060c1a;display:flex;align-items:center;justify-content:center;color:#94a3b8;font-size:13px;'>Слот фото (img / photo): " + s.title + "</div>";

    wrap.innerHTML =
      mediaHtml +
      "<div style='display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;'>" +
      "<div><strong style='color:#f8fafc;font-size:15px;'>" + s.title + "</strong>" +
      "<div style='font-size:12px;color:#cbd5e1;'>" + s.note + "</div></div>" +
      "<div style='display:flex;gap:6px;align-items:center;flex-wrap:wrap;'>" +
      "<label style='padding:5px 9px;border-radius:7px;background:#0f766e;color:#fff;font-size:11px;font-weight:700;cursor:pointer;'>Добавить фото" +
      "<input id='fmSlideFile' type='file' accept='image/*' style='display:none;'></label>" +
      "<button type='button' id='fmCarPrev' style='padding:5px 10px;border-radius:7px;border:1px solid #334155;background:#0f172a;color:#fff;cursor:pointer;'>Назад</button>" +
      "<button type='button' id='fmCarNext' style='padding:5px 10px;border-radius:7px;border:1px solid #334155;background:#0f172a;color:#fff;cursor:pointer;'>Вперёд</button>" +
      "</div></div>";

    wrap.querySelector("#fmCarPrev").onclick = function () { cur = (cur - 1 + SLIDES.length) % SLIDES.length; renderSlide(); };
    wrap.querySelector("#fmCarNext").onclick = function () { cur = (cur + 1) % SLIDES.length; renderSlide(); };
    wrap.querySelector("#fmSlideFile").onchange = function (e) {
      var f = e.target.files && e.target.files[0];
      if (!f) return;
      var rd = new FileReader();
      rd.onload = function () {
        var m = loadPhotos();
        m[s.key] = String(rd.result || "");
        savePhotos(m);
        renderSlide();
      };
      rd.readAsDataURL(f);
    };
  }

  main.insertBefore(wrap, main.children[1] || main.firstChild);
  renderSlide();

  if (!reduced) {
    window.addEventListener("scroll", function () {
      var y = window.scrollY || 0;
      bgGrid.style.transform = "translate3d(0," + Math.min(36, y * 0.12).toFixed(1) + "px,0)";
      wrap.style.transform = "translate3d(0," + Math.min(14, y * 0.04).toFixed(1) + "px,0)";
    }, { passive: true });
  }

  var chatBtn = document.createElement("button");
  chatBtn.type = "button";
  chatBtn.textContent = "Чат инженера";
  chatBtn.style.cssText =
    "position:fixed;right:18px;bottom:18px;z-index:9995;padding:10px 14px;border-radius:999px;" +
    "border:1px solid #38bdf8;background:#0f172a;color:#f8fafc;font-weight:700;font-size:12px;cursor:pointer;";

  var chatBox = document.createElement("div");
  chatBox.style.cssText =
    "position:fixed;right:18px;bottom:62px;z-index:9995;width:300px;max-width:90vw;padding:12px;" +
    "border-radius:12px;background:#0b1222;border:1px solid #0284c7;display:none;gap:8px;flex-direction:column;font-size:12px;";
  chatBox.innerHTML =
    "<strong style='color:#38bdf8;'>Вопрос по кабелю, узлу или РД</strong>" +
    "<div id='fmChatLog' style='max-height:130px;overflow-y:auto;color:#cbd5e1;display:grid;gap:4px;'></div>" +
    "<div style='display:flex;gap:6px;'>" +
    "<input id='fmChatInp' type='text' placeholder='Например: ПвБШв 5x185 или Ø110' style='flex:1;padding:6px 8px;border-radius:7px;border:1px solid #334155;background:#020617;color:#fff;'>" +
    "<button type='button' id='fmChatSend' style='padding:6px 10px;border-radius:7px;border:none;background:#0f766e;color:#fff;font-weight:700;cursor:pointer;'>Ок</button></div>";

  chatBtn.onclick = function () {
    chatBox.style.display = chatBox.style.display === "flex" ? "none" : "flex";
  };
  chatBox.querySelector("#fmChatSend").onclick = function () {
    var inp = chatBox.querySelector("#fmChatInp");
    var txt = (inp.value || "").trim();
    if (!txt) return;
    var log = chatBox.querySelector("#fmChatLog");
    log.innerHTML +=
      "<div><b>Вы:</b> " + txt.replace(/</g, "&lt;") + "</div>" +
      "<div style='color:#6ee7b7;'><b>FM:</b> Загрузите лист в <a href='/new-client/' style='color:#38bdf8;'>/new-client/</a> для точного разбора и подбора.</div>";
    inp.value = "";
  };

  document.body.appendChild(chatBtn);
  document.body.appendChild(chatBox);
})();
