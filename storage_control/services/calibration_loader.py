import json
from pathlib import Path

DEFAULTS = {
    "concrete_reserve_pct": 3.0,
    "rebar_reserve_pct": 5.0,
    "formwork_k_per_m3": 6.8,
    "rebar_ratio_min": 60.0,
    "rebar_ratio_max": 190.0,
    "ocr_min_text_chars": 40,
    "ocr_dpi_scale": 2.0,
    "large_pdf_threshold_pages": 26,
    "default_region": "TULA",
    "default_scale": "1:20",
    "standby_when_all_archived": True,
}

_CACHE = {"mtime_ns": -1, "data": dict(DEFAULTS)}

def get_calibration() -> dict:
    cal_path = Path(__file__).resolve().parents[2] / "parser_calibration.json"
    try:
        mtime_ns = cal_path.stat().st_mtime_ns
    except OSError:
        return dict(DEFAULTS)

    if mtime_ns == _CACHE["mtime_ns"]:
        return dict(_CACHE["data"])

    merged = dict(DEFAULTS)
    try:
        raw = json.loads(cal_path.read_text(encoding="utf-8-sig"))
        if isinstance(raw, dict):
            for key, default_val in DEFAULTS.items():
                if key not in raw or raw[key] is None:
                    continue
                if isinstance(default_val, bool):
                    merged[key] = bool(raw[key])
                elif isinstance(default_val, int):
                    merged[key] = max(1, int(float(raw[key])))
                elif isinstance(default_val, float):
                    merged[key] = max(0.0, float(raw[key]))
                else:
                    merged[key] = str(raw[key]).strip() or default_val
    except Exception:
        pass

    _CACHE["mtime_ns"] = mtime_ns
    _CACHE["data"] = merged
    return dict(merged)
