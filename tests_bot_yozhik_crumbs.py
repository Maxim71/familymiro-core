import importlib.util
import os
import pathlib
import django

os.environ["DJANGO_SETTINGS_MODULE"] = "core.settings"
django.setup()

from storage_control.services.yozhik_eternity_keeper import yozhik_move_to_eternity

bot_files = [
    pathlib.Path("bot/main.py").is_file(),
    pathlib.Path("bot/portal_bridge.py").is_file(),
]
aiogram_ok = importlib.util.find_spec("aiogram") is not None
crumbs_count = 0
try:
    import urllib.request
    req = urllib.request.Request("https://minstroyrf.gov.ru", headers={"User-Agent": "YozhikCrumbCheck/1.0"})
    with urllib.request.urlopen(req, timeout=4) as resp:
        crumbs_count = 1 if resp.status < 400 else 0
except Exception:
    crumbs_count = 0

print("BOT_FILES_OK:", all(bot_files), "| AIOGRAM:", aiogram_ok, "| YOZHIK_KEEPER:", callable(yozhik_move_to_eternity), "| WEB_CRUMBS_REACHABLE:", crumbs_count)
assert all(bot_files) and aiogram_ok and callable(yozhik_move_to_eternity)
print("BOT_AND_YOZHIK_ASSISTANT_PASSED")
