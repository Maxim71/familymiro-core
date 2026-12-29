from django.core.management.base import BaseCommand
from django.db import connections
from storage_control.models import PurchaseRequest
from storage_control.views import _is_valid_ks2_name


def _label_position(name: str, unit: str) -> str:
    low = (name or "").lower()
    if any(w in low for w in ("?????", "????", "?????", "?????", "????????", "ral", "????")):
        return "finishing_paint"
    if any(w in low for w in ("???? 8509", "???? 103", "??-", "????", "?????", "???? ", "???????")):
        return "metal"
    if any(w in low for w in ("???", "??", "qf", "??1", "??2", "?????", "??????", "???????")):
        return "electric"
    if any(w in low for w in ("?????", "????", "????", "??????", "???????", "??????????")):
        return "fastener"
    return "other"


class Command(BaseCommand):
    help = "????????? ????????? ??????? PurchaseRequest ? PostgresML ? ??????? ?????????????"

    def add_arguments(self, parser):
        parser.add_argument("--train", action="store_true", help="????????? ???????? pgml.train ????? ????????")

    def handle(self, *args, **options):
        conn = connections["pgml"]
        rows = PurchaseRequest.objects.values_list(
            "id", "document_id", "material_name", "unit", "required_qty", "deficit_qty"
        )
        clean_batch = []
        skipped = 0
        for pr_id, doc_id, name, unit, req_qty, def_qty in rows.iterator(chunk_size=500):
            if not _is_valid_ks2_name(name):
                skipped += 1
                continue
            unit_s = (unit or "").strip().lower()
            req_f = float(req_qty or 0.0)
            def_f = float(def_qty or 0.0)
            clean_batch.append(
                (
                    int(pr_id),
                    int(doc_id or 0),
                    str(name).strip(),
                    unit_s,
                    req_f,
                    def_f,
                    len(str(name).strip()),
                    _label_position(name, unit_s),
                )
            )

        with conn.cursor() as cur:
            cur.execute("CREATE EXTENSION IF NOT EXISTS pgml;")
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS clean_positions_ml (
                    pr_id BIGINT PRIMARY KEY,
                    doc_id BIGINT NOT NULL,
                    material_name TEXT NOT NULL,
                    unit TEXT NOT NULL,
                    required_qty DOUBLE PRECISION NOT NULL,
                    deficit_qty DOUBLE PRECISION NOT NULL,
                    name_len INTEGER NOT NULL,
                    category TEXT NOT NULL
                );
                """
            )
            cur.executemany(
                """
                INSERT INTO clean_positions_ml
                    (pr_id, doc_id, material_name, unit, required_qty, deficit_qty, name_len, category)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (pr_id) DO UPDATE SET
                    material_name = EXCLUDED.material_name,
                    unit = EXCLUDED.unit,
                    required_qty = EXCLUDED.required_qty,
                    deficit_qty = EXCLUDED.deficit_qty,
                    name_len = EXCLUDED.name_len,
                    category = EXCLUDED.category;
                """,
                clean_batch,
            )
            if options["train"] and len(clean_batch) >= 20:
                cur.execute(
                    """
                    CREATE OR REPLACE VIEW clean_positions_train_v AS
                    SELECT unit, required_qty, deficit_qty, name_len, category
                    FROM clean_positions_ml;
                    """
                )
                cur.execute(
                    """
                    SELECT * FROM pgml.train(
                        project_name => 'familymiro_position_classifier',
                        task => 'classification',
                        relation_name => 'clean_positions_train_v',
                        y_column_name => 'category'
                    );
                    """
                )
        self.stdout.write(
            self.style.SUCCESS(f"PGML_SYNCED={len(clean_batch)} SKIPPED_NOISE={skipped}")
        )
