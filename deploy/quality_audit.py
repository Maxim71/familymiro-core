import ast
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(".")
score = 0
checks = []

def record(name: str, ok: bool, weight: int, detail: str) -> None:
    global score
    if ok:
        score += weight
    checks.append((name, ok, weight, detail))

# 1. AST syntax + zero UTF-8 BOM across core & storage_control
bad_files = []
bom_files = []
for folder in ("core", "storage_control"):
    base = ROOT / folder
    if not base.is_dir():
        continue
    for p in base.rglob("*"):
        if p.suffix not in (".py", ".html"):
            continue
        raw = p.read_text(encoding="utf-8", errors="ignore")
        if "\ufeff" in raw:
            bom_files.append(str(p))
        if p.suffix == ".py":
            try:
                ast.parse(raw, filename=str(p))
            except SyntaxError as exc:
                bad_files.append(f"{p}:{exc.lineno}")

record("syntax_and_bom_clean", not bad_files and not bom_files, 25, f"syntax_err={len(bad_files)}, bom={len(bom_files)}")

# 2. Production settings security flags
vps_txt = (ROOT / "core" / "settings_vps.py").read_text(encoding="utf-8", errors="ignore")
sec_ok = all(
    k in vps_txt
    for k in (
        'os.environ["DJANGO_SECRET_KEY"]',
        "SESSION_COOKIE_SECURE = True",
        "CSRF_COOKIE_SECURE = True",
        'X_FRAME_OPTIONS = "DENY"',
    )
)
record("vps_security_hardening", sec_ok, 20, "env secret + secure cookies + DENY")

# 3. Access contour middlewares active
st_txt = (ROOT / "core" / "settings.py").read_text(encoding="utf-8", errors="ignore")
mw_ok = all(
    k in st_txt
    for k in (
        "InternalStaffAuthMiddleware",
        "ClientTokenAndAdaptiveStyleMiddleware",
        "KzhClientCabinetMiddleware",
    )
)
record("access_contours_wired", mw_ok, 20, "staff + signed client + kzh cabinet")

# 4. Migrations consistency
env = dict(os.environ, DJANGO_SETTINGS_MODULE="core.settings")
mig = subprocess.run(
    [sys.executable, "manage.py", "makemigrations", "--check", "--dry-run"],
    env=env,
    capture_output=True,
    text=True,
)
record("migrations_in_sync", mig.returncode == 0, 15, f"exit={mig.returncode}")

# 5. Tests and deploy artifacts present
required_artifacts = [
    "tests_pipeline_smoke.py",
    "tests_wagons_stage_acceptance.py",
    "tests_bot_yozhik_crumbs.py",
    "deploy/nginx_vps.conf",
    "deploy/familymiro-web.service",
    "deploy/familymiro-bot.service",
    "deploy/install_vps.sh",
]
missing = [a for a in required_artifacts if not (ROOT / a).is_file()]
record("tests_and_deploy_artifacts", not missing, 20, f"missing={missing}")

for name, ok, weight, detail in checks:
    print(f"[{'PASS' if ok else 'FAIL'}] {name:28s} ({weight:2d} pts) — {detail}")
print(f"QUALITY_SCORE: {score}/100")
if bad_files:
    print("SYNTAX_ERRORS:", bad_files)
sys.exit(0 if score >= 80 else 1)
