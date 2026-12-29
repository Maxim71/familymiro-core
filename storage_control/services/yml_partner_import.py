import xml.etree.ElementTree as ET
from django.db import connection, transaction
from storage_control.services.brain_schema import _enable_fk, ensure_brain_schema

def ensure_partner_columns() -> None:
    ensure_brain_schema()
    with transaction.atomic():
        with connection.cursor() as cur:
            _enable_fk(cur)
            cur.execute("PRAGMA table_info(bp_sku_prices)")
            cols = {r[1] for r in cur.fetchall()}
            for col in ("image_url", "partner_url"):
                if col not in cols:
                    cur.execute(f"ALTER TABLE bp_sku_prices ADD COLUMN {col} TEXT NOT NULL DEFAULT ''")

def import_yml_text(xml_text: str, supplier: str = "partner_yml", margin_pct: float = 15.0) -> int:
    ensure_partner_columns()
    root = ET.fromstring(xml_text.strip())
    imported = 0
    with transaction.atomic():
        with connection.cursor() as cur:
            _enable_fk(cur)
            for offer in root.findall(".//offer"):
                name = (offer.findtext("name") or offer.findtext("model") or "").strip().lower()
                raw_price = (offer.findtext("price") or "").strip().replace(",", ".")
                pic = (offer.findtext("picture") or "").strip()
                url = (offer.findtext("url") or "").strip()
                if not name or not raw_price:
                    continue
                price = float(raw_price)
                pat = name[:40]
                cur.execute(
                    """
                    INSERT INTO bp_sku_prices (pattern, priority, cost_price, margin_pct, supplier, image_url, partner_url)
                    VALUES (%s, 12, %s, %s, %s, %s, %s)
                    ON CONFLICT (pattern) DO UPDATE SET
                        cost_price = excluded.cost_price,
                        margin_pct = excluded.margin_pct,
                        supplier = excluded.supplier,
                        image_url = excluded.image_url,
                        partner_url = excluded.partner_url
                    """,
                    [pat, price, float(margin_pct), supplier, pic, url],
                )
                imported += 1
    return imported
