import hashlib, time
from datetime import datetime
import numpy as np
import yaml
from storage_control.models import KeyChangeAuditLog

YAML_PATH = "storage_control/data/gesn_fer_solutions.yaml"

def load_and_validate_yaml() -> dict:
    raw = open(YAML_PATH, encoding="utf-8").read()
    data = yaml.safe_load(raw)
    if not isinstance(data, dict) or "nodes" not in data:
        raise ValueError("YAML schema violation: missing nodes")
    codes = {n["code"] for n in data["nodes"]}
    for n in data["nodes"]:
        if float(n["norm_hours_per_unit"]) <= 0:
            raise ValueError(f"Norm distortion detected in {n['code']}")
        for dep in n.get("depends_on", []):
            if dep not in codes:
                raise ValueError(f"Broken DAG edge: {n['code']} -> {dep}")
    data["integrity_sha256"] = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
    return data

def register_qr_pass(worker: str, brigade: str, node_code: str, mode: str = "EXISTING_NODE", event: str = "IN") -> dict:
    data = load_and_validate_yaml()
    valid_codes = {n["code"] for n in data["nodes"]}
    if mode == "EXISTING_NODE" and node_code not in valid_codes:
        node_code = next(iter(valid_codes))
    now_ts = int(time.time())
    KeyChangeAuditLog.objects.create(
        action=f"QR_PASS_{event.upper()}",
        canonical_key=f"BRIGADE:{brigade[:30]}",
        old_alias=f"{node_code}|{mode}",
        new_alias=f"{worker[:35]}@{now_ts}",
        scope="dag_qr_pass",
    )
    return {"ok": True, "worker": worker, "brigade": brigade, "node_code": node_code, "mode": mode, "event": event, "ts": now_ts}

def get_brigade_pace_factor(brigade: str = "DEFAULT") -> float:
    logs = list(KeyChangeAuditLog.objects.filter(scope="dag_qr_pass", canonical_key=f"BRIGADE:{brigade[:30]}").order_by("id"))
    if len(logs) < 2:
        return 1.0
    in_ts, durations = None, []
    for lg in logs:
        try:
            ts = int(lg.new_alias.split("@")[-1])
            if lg.action == "QR_PASS_IN":
                in_ts = ts
            elif lg.action == "QR_PASS_OUT" and in_ts and ts > in_ts:
                durations.append((ts - in_ts) / 3600.0)
                in_ts = None
        except Exception:
            pass
    if not durations:
        return 1.0
    avg_fact_h = sum(durations) / len(durations)
    # Compare against baseline 8h shift -> real brigade rhythm multiplier (clamped safely 0.65..1.65)
    return round(min(max(avg_fact_h / 8.0, 0.65), 1.65), 3)

def run_yozhik_dag_montecarlo(brigade: str = "DEFAULT", area_m2: float = 90.0, deadline_days: float = 28.0, n_sims: int = 1000) -> dict:
    data = load_and_validate_yaml()
    pace_k = get_brigade_pace_factor(brigade)
    rng = np.random.default_rng()
    node_finish = {}
    node_stats = []

    for n in data["nodes"]:
        qty = round(area_m2 * 2.7, 1) if "PLASTER" in n["code"] else (round(area_m2 * 0.35, 1) if "TILE" in n["code"] else area_m2)
        base_hours = qty * float(n["norm_hours_per_unit"]) * pace_k
        # Stochastic perturbation around real brigade pace (sigma = 12% of adjusted norm)
        sim_days = rng.normal(loc=base_hours / 8.0, scale=max((base_hours / 8.0) * 0.12, 0.15), size=n_sims)
        sim_days = np.clip(sim_days, 0.2, None)
        deps = n.get("depends_on", [])
        start_after = np.zeros(n_sims) if not deps else np.maximum.reduce([node_finish[d] for d in deps])
        finish = start_after + sim_days
        node_finish[n["code"]] = finish
        node_stats.append({
            "code": n["code"],
            "title": n["title"],
            "gesn_code": n["gesn_code"],
            "depends_on": deps,
            "qty": qty,
            "unit": n["unit"],
            "p50_days": round(float(np.percentile(finish, 50)), 1),
            "p90_days": round(float(np.percentile(finish, 90)), 1),
            "typical_solutions": n.get("typical_solutions", []),
        })

    total_finish = np.maximum.reduce(list(node_finish.values()))
    prob_on_time = round(float(np.mean(total_finish <= deadline_days) * 100.0), 1)
    return {
        "yaml_integrity": data["integrity_sha256"],
        "norms_standard": data["norms_standard"],
        "brigade": brigade,
        "brigade_pace_k": pace_k,
        "simulations": n_sims,
        "deadline_days": deadline_days,
        "prob_on_time_pct": prob_on_time,
        "p50_total_days": round(float(np.percentile(total_finish, 50)), 1),
        "p90_total_days": round(float(np.percentile(total_finish, 90)), 1),
        "nodes": node_stats,
    }
