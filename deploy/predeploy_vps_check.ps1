$ErrorActionPreference = "Stop"
python tests_pipeline_smoke.py
python tests_wagons_stage_acceptance.py
python tests_bot_yozhik_crumbs.py
Write-Host "PREDEPLOY_VPS_CHECK_ALL_GREEN" -ForegroundColor Green
