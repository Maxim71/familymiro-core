# FamilyMiro — Актуальная выжимка состояния (29.12.2026)

- Последний отправленный тег: `v1.0.3-vps` (плюс локальные доработки словарей, отчёта по комментарию и логистики).
- База: SQLite в режиме `WAL` (переключение на PostgreSQL / MySQL через `DB_ENGINE` в `core/settings_vps.py`).
- Состояние клиентских таблиц: очищено под нового клиента скриптом `clean_for_new_client.ps1 -Execute`; страховочная копия в `_backup_before_clean/20261229_150313`.
- Словари и обучение: единый реестр `KeyAliasRegistry` (приоритет 1 в `load_engine_terms()`), далее `config/fm_ontology.json`, константы `storage_control/services/spec_matcher.py` и `storage_control/data/gesn_fer_solutions.yaml`.
- Ключевые маршруты: `/intake/`, `/client/<id>/?t=<token>`, `/manager-project/`, `/train/`, `/wagon/1/`..`/wagon/9/`, `/export/aosr/?client_id=<id>&format=individual`, `/dashboard/`, `/turtle-audit/`, `/eternity/`, `/blog/`, `/manifest.webmanifest`, `/sw.js`.
- Проверки перед релизом: `python deploy/quality_audit.py` и `powershell -ExecutionPolicy Bypass -File deploy/predeploy_vps_check.ps1`.
