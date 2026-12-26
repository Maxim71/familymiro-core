import asyncio
from dataclasses import dataclass, field
from typing import Callable, Dict, Any

OBJECT_TYPES: Dict[str, "ObjectBlueprint"] = {}
ASYNC_HANDLERS: Dict[str, Callable] = {}

@dataclass(frozen=True)
class ObjectBlueprint:
    code: str
    title: str
    wall_multiplier: float = 2.7
    wet_zone_ratio: float = 0.25
    insurance_pct: float = 10.0
    attrs: Dict[str, Any] = field(default_factory=dict)

def register_object_type(code: str, title: str, wall_multiplier: float = 2.7, wet_zone_ratio: float = 0.25, **attrs):
    def _wrap(cls):
        bp = ObjectBlueprint(code=code, title=title, wall_multiplier=wall_multiplier, wet_zone_ratio=wet_zone_ratio, attrs=attrs)
        OBJECT_TYPES[code] = bp
        cls._blueprint = bp
        return cls
    return _wrap

def register_async_action(name: str, **meta):
    def _wrap(fn):
        fn._action_meta = {"name": name, **meta}
        ASYNC_HANDLERS[name] = fn
        return fn
    return _wrap

@register_object_type("PRIVATE_HOUSE", "Частный дом / Коттедж", wall_multiplier=2.7, wet_zone_ratio=0.22, roof_control=True)
class PrivateHouseObject:
    pass

@register_object_type("APARTMENT", "Квартира / Апартаменты", wall_multiplier=2.55, wet_zone_ratio=0.18, noise_limit=True)
class ApartmentObject:
    pass

@register_object_type("COMMERCIAL", "Коммерческое помещение / Офис", wall_multiplier=3.1, wet_zone_ratio=0.12, fire_safety="EI60")
class CommercialObject:
    pass

@register_async_action("scale_estimate", scope="all_roles")
async def async_scale_object(type_code: str, area_m2: float) -> dict:
    bp = OBJECT_TYPES.get(type_code, OBJECT_TYPES["PRIVATE_HOUSE"])
    from storage_control.services.finishing_estimator_yozhik import build_house_finishing_kp
    from storage_control.services.dag_montecarlo_engine import run_yozhik_dag_montecarlo
    kp, sim = await asyncio.gather(
        asyncio.to_thread(build_house_finishing_kp, area_m2=area_m2, client_name=bp.title, save_to_db=False),
        asyncio.to_thread(run_yozhik_dag_montecarlo, brigade="BRIGADE-01", area_m2=area_m2, deadline_days=max(28.0, round(area_m2 * 0.32, 1)), n_sims=1000),
    )
    return {
        "type": bp.code,
        "title": bp.title,
        "area_m2": area_m2,
        "walls_m2": round(area_m2 * bp.wall_multiplier, 1),
        "wet_m2": round(area_m2 * bp.wet_zone_ratio, 1),
        "attributes": bp.attrs,
        "total_rub": round(kp["total_rub"]),
        "prob_on_time_pct": sim["prob_on_time_pct"],
    }
