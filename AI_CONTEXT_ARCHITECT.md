# FAMILYMIRO / БРОНЕПОЕЗД — АРХИТЕКТУРА ДЛЯ AI (БЕЗ 413)
## 1. Правила общения и точности
- Корень проекта: C:\FAMILYMIRO\app (Windows PowerShell, Django 6 + Waitress :8080 + Django Ninja).
- Все файлы писать только через `Set-Content -Encoding UTF8` или HTML-шаблоны `storage_control/templates/` (не использовать `python -c` с кириллицей и вложенными кавычками).
- Не трогать базовое ядро без нужды: новые типы объектов и маршруты подключать через атрибуты (`storage_control/async_registry.py`) и `Django Ninja` (`storage_control/maneuver_gatekeeper.py`).
- Всегда сверять геометрию за человеком через Черепаху (`turtle_geometry_auditor.py`).

## 2. Карта рабочих модулей и URL
- `/` — Главный пульт 9 Вагонов Бронепоезда; `/wagon/1/` (Холодный взор `__turtle` + `::cuts`), `/wagon/2/`, `/wagon/3/`, `/wagon/9/aosr/`.
- `/client/` и `/client/<id>/` — Кабинет Заказчика (сметы, выбор материалов, план, 10% страховка).
- `/turtle-audit/` — Аудит помещений, высоты H, окон/дверей и перегородок (x2) за человеком.
- `/business/` — Бизнес-Ядро (DAG + ГЭСН/ФЕР + QR-пропуск бригад + Monte Carlo NumPy 1000 + Маржа).
- `/maneuver/` — Обход манёвра Ёжика (переброска бригад A-B при задержке поставки + автозапись в ОЖР).
- `/warehouse/m15/` — Ветвь Склада (привязка к узлу DAG, BBox, ::cuts, выдача QR-накладной М-15 в бригаду).
- `/seo-feed/`, `/sitemap.xml`, `/partner-seo/` — Асинхронный SEO SSR + Партнёрская Лига дилеров.
- `/api/ninja/docs`, `/api/ninja/route-audit`, `/api/ninja/scale-object`, `/api/ninja/explain` — OpenAPI 3.1 + GateKeeper (хук `.git/hooks/pre-commit` проверяет все маршруты перед коммитом).
