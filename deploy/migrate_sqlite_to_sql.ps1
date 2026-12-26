param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("postgres", "mysql")]
    [string]$TargetEngine,
    [string]$DbName = "familymiro",
    [string]$DbUser = "familymiro",
    [string]$DbPassword = "",
    [string]$DbHost = "127.0.0.1",
    [string]$DbPort = "",
    [switch]$DumpOnly
)

$ErrorActionPreference = "Stop"
if (-not $DbPort) {
    $DbPort = if ($TargetEngine -eq "postgres") { "5432" } else { "3306" }
}

$dumpFile = "deploy\sqlite_export.json"
$env:DJANGO_SETTINGS_MODULE = "core.settings"
$env:PYTHONUTF8 = "1"
python manage.py dumpdata `
    --natural-foreign `
    --natural-primary `
    --exclude contenttypes `
    --exclude auth.permission `
    --exclude sessions.session `
    --exclude admin.logentry `
    --indent 2 `
    --output $dumpFile

if ($DumpOnly) {
    Write-Host "DUMP_ONLY_OK -> $dumpFile" -ForegroundColor Green
    exit 0
}

if (-not $DbPassword -or $DbPassword -notmatch '^[A-Za-z0-9!@#%^&*+=.:,_-]+$') {
    throw "Use an ASCII password without spaces (e.g. generated random hex/base62) for psycopg2 DSN compatibility."
}

$env:DJANGO_SETTINGS_MODULE = "core.settings_vps"
$env:DJANGO_SECRET_KEY = if ($env:DJANGO_SECRET_KEY) { $env:DJANGO_SECRET_KEY } else { "migration-temp-key-change-on-vps-0123456789abcdef0123456789" }
$env:DJANGO_SECURE_SSL_REDIRECT = "False"
$env:DB_ENGINE = $TargetEngine
$env:DB_NAME = $DbName
$env:DB_USER = $DbUser
$env:DB_PASSWORD = $DbPassword
$env:DB_HOST = $DbHost
$env:DB_PORT = $DbPort

python manage.py migrate --noinput
python manage.py loaddata $dumpFile
Write-Host "MIGRATION_DONE -> $TargetEngine ($DbName @ $DbHost`:$DbPort)" -ForegroundColor Green
