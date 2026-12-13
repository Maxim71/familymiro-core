import json, os, math
from datetime import datetime
from storage_control.services.sokol_quality_sanitizer import audit_sokol_parser_quality
from storage_control.services.commercial_matrix import build_commercial_matrix

STATE_FILE = os.path.join("config", "fm_live_pulse.json")

def get_or_update_fm_pulse(mode: str = None, toggle: bool = False) -> dict:
    os.makedirs("config", exist_ok=True)
    st = {"mode": "parallax_sync", "active": True, "pulse": 1}
    if os.path.exists(STATE_FILE):
        try:
            st.update(json.load(open(STATE_FILE, encoding="utf-8")))
        except Exception:
            pass
    if mode:
        st["mode"] = mode
    st["pulse"] = int(st.get("pulse", 0)) + 1
    shift_deg = round((st["pulse"] * 13.5) % 360, 1)
    json.dump(st, open(STATE_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    q = audit_sokol_parser_quality()
    kp = build_commercial_matrix(None)
    kp_sum = round(sum(r["kp_total"] for r in kp), 2)
    return {
        "@context": {"@vocab": "https://schema.org", "fm": "https://familymiro.local"},
        "@id": "urn:fm:sovereign-core:parallax",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "parallax": {"mode": st["mode"], "pulse": st["pulse"], "phase_shift_deg": shift_deg},
        "sokol": {"clean_pct": q["clean_pct"], "clean_items": q["clean_count"]},
        "yozhik": {"kp_total_rub": kp_sum, "positions": len(kp)},
    }
