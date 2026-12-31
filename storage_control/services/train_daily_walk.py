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
