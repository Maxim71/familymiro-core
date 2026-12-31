import html
import json
from datetime import datetime
from pathlib import Path

from django.http import HttpResponse, JsonResponse

HIST_PATH = Path("storage_control/data/chat_bot_history.json")


def _load_hist():
    if not HIST_PATH.is_file():
        return {}
    raw = json.loads(HIST_PATH.read_text(encoding="utf-8"))
    return raw if isinstance(raw, dict) else {}


def _save_hist(data):
    HIST_PATH.parent.mkdir(parents=True, exist_ok=True)
    HIST_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _build_reply(msg: str, cid: int) -> str:
    from storage_control.models import PurchaseRequest
    from storage_control.services.pin_card_addon import build_pin_addon

    low = msg.lower()
    rows = list(PurchaseRequest.objects.filter(material_name__startswith=f"[#{cid} ")) if cid else []
    clean_cnt = 0
    pin_cnt = 0
    for r in rows:
        nm = str(r.material_name or "")
        if "[+ЛОГИКА]" in nm:
            continue
        if build_pin_addon(nm, float(r.required_qty or 0.0), str(r.unit or "")):
            pin_cnt += 1
        else:
            clean_cnt += 1

    if any(k in low for k in ("сброс", "очист", "нов")):
        return (
            f"Активный состав #{cid}: чистых строк {clean_cnt}, сносок PIN A/B {pin_cnt}. "
            "Для полного сброса без хвостов вызовите POST /api/clean-slate/ или run_full_reset(), затем откройте /new-client/."
        )
    if any(k in low for k in ("pin", "лк", "лестнич", "транше", "лист 7", "дгу", "ктп", "ввод")):
        return (
            f"По составу #{cid} отделено {pin_cnt} сносок PIN A/B. "
            "Площадь ЛК относится к АР/отделке (не склад), ссылки на лист 7 идут в ПТО, а ДГУ/КТП принимаются как 1 комплектная единица по опросному листу."
        )
    if any(k in low for k in ("кабел", "пвбш", "ввг", "sn10", "муфт", "изоляц", "сопротив")):
        return (
            "Для линий до 1 кВ до включения измеряют сопротивление изоляции мегаомметром (не ниже 0,5 МОм по ПУЭ), "
            "фазировку и петлю фаза-ноль; бронированный ПвБШвнг(А)-LS соединяют муфтами СТп с заземлением брони."
        )
    if any(k in low for k in ("узел", "прораб", "аоср", "вагон 3", "гпр")):
        return (
            f"Узлы ОЦ изолированы по client_id=#{cid} в /wagon/3/. "
            "Ворота ГПР открываются при наличии бирки ЖВК, пары фото АОСР (общий + крупный, Приказ № 344/пр) и нуле открытого брака."
        )
    return (
        f"Состав #{cid or '-'}: чистых позиций к расчёту {clean_cnt}, сносок PIN A/B {pin_cnt}. "
        "Спросите про статус, сноски PIN A/B, кабель/ПУЭ, узлы АОСР или сброс — отвечу по живым данным базы."
    )


def handle_chat_bot(request):
    from storage_control.services.fleet_standby_dispatcher import get_fleet_state

    cid = int(get_fleet_state().get("active_id") or 0)
    hist = _load_hist()
    bucket = hist.setdefault(str(cid), [])

    if request.method == "POST":
        q = (request.POST.get("message") or "").strip()
        if q:
            reply = _build_reply(q, cid)
            ts = datetime.now().strftime("%H:%M")
            bucket.append({"role": "user", "text": q, "ts": ts})
            bucket.append({"role": "bot", "text": reply, "ts": ts})
            hist[str(cid)] = bucket[-40:]
            _save_hist(hist)
            if request.path.startswith("/api/"):
                return JsonResponse({"ok": True, "client_id": cid, "reply": reply, "history": hist[str(cid)]})

    if request.path.startswith("/api/"):
        return JsonResponse({"ok": True, "client_id": cid, "history": bucket})

    msgs_html = "".join(
        "<div style='padding:9px 12px;border-radius:10px;"
        + (
            "background:#0c2240;border:1px solid #0284c7;justify-self:end;max-width:85%;'>"
            if m["role"] == "user"
            else "background:#0b1222;border:1px solid #1e293b;justify-self:start;max-width:90%;'>"
        )
        + f"<div style='font-size:11px;color:#94a3b8;margin-bottom:2px;'>{'Вы' if m['role'] == 'user' else 'Инженер FM'} · {html.escape(m.get('ts', ''))}</div>"
        + f"<div style='font-size:13px;line-height:1.5;color:#e2e8f0;'>{html.escape(m['text'])}</div></div>"
        for m in bucket
    ) or "<div style='color:#94a3b8;font-size:13px;'>Задайте вопрос по составу, PIN A/B, кабелям, узлам АОСР или сбросу.</div>"

    page = (
        "<!doctype html><html lang='ru'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<title>Профессиональный чат-бот | FM</title></head>"
        "<body style='margin:0;background:#050914;color:#e2e8f0;font-family:system-ui,sans-serif;padding:24px;'>"
        "<main style='max-width:820px;margin:0 auto;display:grid;gap:12px;'>"
        "<header style='display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;'>"
        f"<h1 style='margin:0;font-size:20px;'>Инженерный чат-бот · Состав #{cid or '-'}</h1>"
        "<div style='display:flex;gap:8px;font-size:12px;'>"
        "<a href='/train-walk/' style='color:#38bdf8;'>Обход состава</a>"
        "<a href='/blog/' style='color:#34d399;'>Блог</a>"
        "<a href='/partner-league/' style='color:#fbbf24;'>Лига партнёров</a></div></header>"
        f"<section style='display:grid;gap:8px;min-height:220px;align-content:start;'>{msgs_html}</section>"
        "<form method='post' style='display:flex;gap:8px;'>"
        "<input name='message' required placeholder='Статус состава, сноски PIN A/B, кабель, АОСР или сброс...' "
        "style='flex:1;padding:10px 12px;border-radius:9px;border:1px solid #334155;background:#020617;color:#f8fafc;font-size:13px;'>"
        "<button type='submit' style='padding:10px 16px;border:none;border-radius:9px;background:#0f766e;color:#fff;font-weight:700;cursor:pointer;'>Отправить</button>"
        "</form></main></body></html>"
    )
    resp = HttpResponse(page)
    resp["Cache-Control"] = "no-store"
    return resp
