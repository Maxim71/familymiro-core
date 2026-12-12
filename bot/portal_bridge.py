import os, sys, django

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
django.setup()

from storage_control.services.assistant_copilot import ask_builder_copilot
from storage_control.services.photo_stream_judge import archive_and_judge_site_photo
from storage_control.services.integration_gateway import build_1c_bitrix_packet

def process_tg_text(text: str) -> str:
    low = (text or "").lower()
    if "/approve" in low or "\u0430\u043f\u0440\u0443\u0432" in low:
        pkt = build_1c_bitrix_packet(None, approve=True)
        return (
            f"\u2705 \u041f\u0420\u041e\u0415\u041a\u0422 \u0410\u041f\u0420\u0423\u0412\u041d\u0423\u0422 (\u041a\u043e\u043c\u043f\u043b\u0435\u043a\u0442\u043d\u043e\u0441\u0442\u044c: {pkt['completeness_pct']}%)\n"
            f"\u0410\u043a\u0442: {pkt['numbers']['act_number']} | \u0421\u043f\u0438\u0441\u043e\u043a: {pkt['numbers']['list_number']}\n"
            f"\u0418\u0442\u043e\u0433\u043e \u041a\u041f: {pkt['total_kp_sum']:,.2f} \u0440\u0443\u0431.\n"
            f"\u0416\u0443\u0440\u043d\u0430\u043b\u044b \u0438 XML 1\u0421 \u0441\u0444\u043e\u0440\u043c\u0438\u0440\u043e\u0432\u0430\u043d\u044b!"
        )
    res = ask_builder_copilot(None, text)
    return f"{res['reply']}\n\n\U0001f4ca \u041a\u041f: {res['kp_sum']:,.2f} \u0440\u0443\u0431. | \u0417\u0430\u0434\u0430\u0447: {res['tasks_count']}"

def process_tg_photo(filename: str, caption: str, raw_bytes: bytes) -> str:
    res = archive_and_judge_site_photo(None, filename, caption, raw_bytes)
    icon = "\u2705" if res["accepted"] else "\U0001f6ab"
    return (
        f"{icon} {res['bot_reply']}\n"
        f"\U0001f4c1 \u0410\u0440\u0445\u0438\u0432: {res['archive_folder']}\n"
        f"\U0001f422 {res['turtle_topology']}\n"
        f"\U0001f477 {res['brigade_next']}"
    )
