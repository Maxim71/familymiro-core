import re
from django.db import connection

MISMATCH_COMMENT = 'Это не аналог по назначению. Требуется согласование'

def is_pair_allowed(src_title: str, cand_title: str) -> tuple[bool, str, str, str]:
    with connection.cursor() as cur:
        cur.execute("SELECT type_code, match_tokens FROM bp_item_types ORDER BY priority ASC")
        rules = [(c, [t.strip().lower() for t in (m or "").split(",") if t.strip()]) for c, m in cur.fetchall()]
        cur.execute("SELECT src_type, dst_type FROM bp_analog_whitelist")
        wl = {(a, b) for a, b in cur.fetchall()}

    def _type_of(txt: str) -> str:
        low = (txt or "").lower()
        for code, toks in rules:
            if any(re.search(r"(?<![0-9a-z\u0430-\u044f\u0451])" + re.escape(t), low) for t in toks):
                return code
        return "untyped"

    st, ct = _type_of(src_title), _type_of(cand_title)
    if st != "untyped" and (st == ct or (st, ct) in wl):
        return True, st, ct, ""
    return False, st, ct, MISMATCH_COMMENT
