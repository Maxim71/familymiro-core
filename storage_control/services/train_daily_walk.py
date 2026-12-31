import os
import json
from datetime import datetime
from pathlib import Path
import django

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
django.setup()

from storage_control.models import Document, PortalComposerProfile, PurchaseRequest
from storage_control.ops_models import ObjectStageEvent
from storage_control.services.fleet_standby_dispatcher import get_fleet_state
from storage_control.services.pin_card_addon import build_pin_addon


def run_daily_walk():
    now_str = datetime.now().strftime("%d.%m.%Y %H:%M")
    state = get_fleet_state() or {}
    cid = int(state.get("active_id") or 0)
    prof = PortalComposerProfile.objects.filter(id=cid).first() if cid else PortalComposerProfile.objects.order_by("-id").first()
    if prof and not cid:
        cid = prof.id

    doc = Document.objects.order_by("-id").first()
    rows = list(PurchaseRequest.objects.filter(material_name__startswith=f"[#{cid} ").order_by("id")) if cid else []
    if not rows and doc:
        rows = list(PurchaseRequest.objects.filter(document=doc).order_by("id"))

    clean_buy = 0
    pin_hits = []
    for r in rows:
        nm = str(r.material_name or "").strip()
        if "[+ЛОГИКА]" in nm:
            continue
        addon = build_pin_addon(nm, float(r.required_qty or 0.0), str(r.unit or ""))
        if addon:
            syn_txt = ", ".join(addon.get("synonyms") or [])
            pin_hits.append(
                f"[{addon.get('card_mark', 'PIN-MARK')}] {nm[:48]} ({addon['parsed_qty']})"
                f" -> {addon.get('target_stage', addon['domain'])}"
                + (f" | синонимы: {syn_txt}" if syn_txt else "")
            )
        else:
            clean_buy += 1

    inbox_p = Path("storage_control/data/prorab_nodes_inbox.json")
    inbox = json.loads(inbox_p.read_text(encoding="utf-8")) if inbox_p.is_file() else {}
    nodes = inbox.get(str(cid), []) if isinstance(inbox, dict) else []
    open_nodes = sum(1 for n in nodes if n.get("status") != "closed")
    closed_nodes = len(nodes) - open_nodes

    pin_p = Path("storage_control/data/pinned_addons.json")
    pins = json.loads(pin_p.read_text(encoding="utf-8")) if pin_p.is_file() else {}
    pinned_cnt = len(pins.get(str(cid), [])) if isinstance(pins, dict) else 0

    done_events = ObjectStageEvent.objects.filter(client_id=cid, stage_action="STAGE_DONE").count() if cid else 0

    print(f"=== ОБХОД БРОНЕПОЕЗДА · {now_str} ===")
    print(f"Активный состав: #{cid or '-'} · {getattr(prof, 'customer_name', 'без имени')} · последний лист: {getattr(doc, 'title', '-')}")
    print(f"Вагон 2 (Склад и приёмка): чистых позиций {clean_buy} · оторванных сносок под PIN A/B: {len(pin_hits)} (закреплено: {pinned_cnt})")
    for h in pin_hits[:4]:
        print(f"   • {h}")
    print(f"Вагон 3 (Прораб и узлы): в работе {open_nodes} · закрыто {closed_nodes} · сдвигов STAGE_DONE: {done_events}")
    print(f"Вагоны 5–6 (Лига и КП): готово к расчёту по {clean_buy} чистым строкам")


if __name__ == "__main__":
    run_daily_walk()

def render_train_walk_response():
    import html
    import io
    from contextlib import redirect_stdout
    from django.http import HttpResponse

    buf = io.StringIO()
    with redirect_stdout(buf):
        run_daily_walk()
    text = html.escape(buf.getvalue().strip())
    page = (
        "<!doctype html><html lang='ru'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<title>Обход бронепоезда | FM</title></head>"
        "<body style='margin:0;background:#050914;color:#e2e8f0;font-family:system-ui,sans-serif;padding:24px;'>"
        "<main style='max-width:960px;margin:0 auto;display:grid;gap:12px;'>"
        "<div style='display:flex;gap:8px;flex-wrap:wrap;align-items:center;'>"
        "<a href='/train-walk/' style='padding:6px 12px;border-radius:8px;background:#0f766e;color:#fff;text-decoration:none;font-size:12px;font-weight:700;'>Обновить срез</a>"
        "<a href='/manager-project/' style='padding:6px 10px;border-radius:8px;border:1px solid #334155;color:#cbd5e1;text-decoration:none;font-size:12px;'>Менеджер</a>"
        "<a href='/wagon/2/' style='padding:6px 10px;border-radius:8px;border:1px solid #334155;color:#cbd5e1;text-decoration:none;font-size:12px;'>Вагон 2 (Склад)</a>"
        "<a href='/wagon/3/' style='padding:6px 10px;border-radius:8px;border:1px solid #334155;color:#cbd5e1;text-decoration:none;font-size:12px;'>Вагон 3 (Прораб)</a>"
        "<a href='/partner-league/' style='padding:6px 10px;border-radius:8px;border:1px solid #334155;color:#cbd5e1;text-decoration:none;font-size:12px;'>Вагоны 5-6 (Лига)</a>"
        "</div>"
        f"<pre style='margin:0;padding:16px;border-radius:12px;background:#0b1222;border:1px solid #1e293b;white-space:pre-wrap;font-family:ui-monospace,Consolas,monospace;font-size:13px;line-height:1.55;color:#e2e8f0;'>{text}</pre>"
        "</main></body></html>"
    )
    resp = HttpResponse(page)
    resp["Cache-Control"] = "no-store"
    return resp
