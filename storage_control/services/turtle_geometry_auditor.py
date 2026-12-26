from dataclasses import dataclass
from typing import List, Dict

@dataclass
class RoomSpec:
    name: str
    length_m: float
    width_m: float
    height_m: float
    windows: int = 1
    doors: int = 1

def audit_building_geometry(
    claimed_floor_m2: float,
    claimed_walls_m2: float,
    ceiling_height_m: float = 2.85,
    rooms: List[Dict] | None = None,
) -> dict:
    if not rooms:
        rooms = [
            {"name": "Кухня-гостиная", "length_m": 6.5, "width_m": 5.0, "height_m": ceiling_height_m, "windows": 2, "doors": 1},
            {"name": "Спальня 1", "length_m": 4.2, "width_m": 3.6, "height_m": ceiling_height_m, "windows": 1, "doors": 1},
            {"name": "Спальня 2", "length_m": 4.0, "width_m": 3.5, "height_m": ceiling_height_m, "windows": 1, "doors": 1},
            {"name": "Санузел / Душ", "length_m": 2.8, "width_m": 2.2, "height_m": ceiling_height_m, "windows": 0, "doors": 1},
            {"name": "Коридор / Прихожая", "length_m": 5.5, "width_m": 2.1, "height_m": ceiling_height_m, "windows": 0, "doors": 3},
        ]

    exact_floor = 0.0
    gross_walls = 0.0
    openings_area = 0.0
    slopes_lm = 0.0
    room_rows = []

    for r in rooms:
        L = float(r.get("length_m", 0))
        W = float(r.get("width_m", 0))
        H = float(r.get("height_m", ceiling_height_m))
        win = int(r.get("windows", 0))
        drs = int(r.get("doors", 0))

        area = round(L * W, 2)
        perim = round(2.0 * (L + W), 2)
        w_gross = round(perim * H, 2)
        # Standard window 1.5x1.4m = 2.1m2 (slopes 4.3lm), door 0.9x2.1m = 1.89m2 (slopes 5.1lm)
        op_m2 = round(win * 2.10 + drs * 1.89, 2)
        w_net = round(max(0.0, w_gross - op_m2), 2)
        sl_m = round(win * 4.30 + drs * 5.10, 2)

        exact_floor += area
        gross_walls += w_gross
        openings_area += op_m2
        slopes_lm += sl_m
        room_rows.append({
            "name": r.get("name", "Помещение"),
            "dims": f"{L}x{W}x{H} м",
            "floor_m2": area,
            "walls_gross_m2": w_gross,
            "walls_net_m2": w_net,
            "slopes_lm": sl_m,
        })

    exact_floor = round(exact_floor, 2)
    gross_walls = round(gross_walls, 2)
    net_walls = round(gross_walls - openings_area, 2)
    floor_delta = round(exact_floor - float(claimed_floor_m2), 2)
    walls_delta = round(net_walls - float(claimed_walls_m2), 2)
    has_human_error = abs(floor_delta) > 1.5 or abs(walls_delta) > 3.0

    return {
        "auditor": "TURTLE_COLD_GAZE_GEOMETRY",
        "verdict": "HUMAN_ERROR_CORRECTED" if has_human_error else "PASS_EXACT",
        "ceiling_height_m": ceiling_height_m,
        "claimed": {"floor_m2": claimed_floor_m2, "walls_m2": claimed_walls_m2},
        "turtle_exact": {
            "floor_m2": exact_floor,
            "walls_gross_m2": gross_walls,
            "openings_deducted_m2": round(openings_area, 2),
            "walls_net_m2": net_walls,
            "slopes_lm": round(slopes_lm, 2),
        },
        "human_error_delta": {"floor_m2": floor_delta, "walls_m2": walls_delta},
        "rooms": room_rows,
    }
