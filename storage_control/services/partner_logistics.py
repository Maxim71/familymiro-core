from django.db import connection, transaction
from storage_control.services.brain_schema import _enable_fk, ensure_brain_schema

SEED_LEAGUES = [
    ("metal_base", "Metal League MSK", "Moscow", 4500.0, 85.0, 15000.0, 1),
    ("fastener_base", "Fastener League MSK", "Podolsk", 2200.0, 60.0, 5000.0, 1),
    ("partner_demo", "Partner YML Hub", "Khimki", 3000.0, 70.0, 10000.0, 2),
    ("base_ref", "Reserve Base", "Moscow", 3800.0, 75.0, 10000.0, 3),
]

def ensure_leagues_schema() -> None:
    ensure_brain_schema()
    with transaction.atomic():
        with connection.cursor() as cur:
            _enable_fk(cur)
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS bp_partner_leagues (
                    supplier TEXT PRIMARY KEY,
                    league_name TEXT NOT NULL,
                    hub_city TEXT NOT NULL,
                    base_delivery_rub REAL NOT NULL DEFAULT 0,
                    per_km_rub REAL NOT NULL DEFAULT 0,
                    min_order_rub REAL NOT NULL DEFAULT 0,
                    lead_days INTEGER NOT NULL DEFAULT 1,
                    active INTEGER NOT NULL DEFAULT 1
                );
                """
            )
            for row in SEED_LEAGUES:
                cur.execute(
                    """
                    INSERT INTO bp_partner_leagues
                        (supplier, league_name, hub_city, base_delivery_rub, per_km_rub, min_order_rub, lead_days, active)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, 1)
                    ON CONFLICT (supplier) DO NOTHING
                    """,
                    list(row),
                )

def compare_offers_with_logistics(pattern_query: str, qty: float, distance_km: float = 25.0) -> list[dict]:
    ensure_leagues_schema()
    q = f"%{str(pattern_query or '').strip().lower()}%"
    with connection.cursor() as cur:
        cur.execute(
            """
            SELECT s.pattern, s.cost_price, s.margin_pct, s.supplier,
                   COALESCE(l.league_name, s.supplier),
                   COALESCE(l.hub_city, ''),
                   COALESCE(l.base_delivery_rub, 0),
                   COALESCE(l.per_km_rub, 0),
                   COALESCE(l.min_order_rub, 0),
                   COALESCE(l.lead_days, 2)
            FROM bp_sku_prices s
            LEFT JOIN bp_partner_leagues l ON l.supplier = s.supplier
            WHERE lower(s.pattern) LIKE %s AND COALESCE(l.active, 1) = 1
            """,
            [q],
        )
        rows = cur.fetchall()

    out = []
    for pat, cost, margin, sup, lname, city, base_del, per_km, min_ord, days in rows:
        unit_price = round(float(cost) * (1.0 + float(margin) / 100.0), 2)
        goods_rub = round(unit_price * float(qty), 2)
        delivery_rub = round(float(base_del) + float(distance_km) * float(per_km), 2)
        landed_rub = round(goods_rub + delivery_rub, 2)
        out.append(
            {
                "pattern": pat,
                "supplier": sup,
                "league": lname,
                "hub_city": city,
                "goods_rub": goods_rub,
                "delivery_rub": delivery_rub,
                "landed_total_rub": landed_rub,
                "meets_min_order": goods_rub >= float(min_ord),
                "min_order_rub": float(min_ord),
                "lead_days": int(days),
            }
        )
    out.sort(key=lambda x: (not x["meets_min_order"], x["landed_total_rub"], x["lead_days"]))
    return out
