param(
    [switch]$Execute
)

$ErrorActionPreference = "Stop"
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$backupDir = "_backup_before_clean\$stamp"
New-Item -ItemType Directory -Force -Path $backupDir | Out-Null

if (Test-Path "db.sqlite3") {
    Copy-Item "db.sqlite3" (Join-Path $backupDir "db.sqlite3") -Force
}
if (Test-Path "media") {
    Copy-Item "media" (Join-Path $backupDir "media") -Recurse -Force
}
Write-Host "BACKUP_READY -> $backupDir" -ForegroundColor Cyan

$env:FM_CLEAN_EXECUTE = if ($Execute) { "1" } else { "0" }
python _clean_tables.py
Remove-Item Env:FM_CLEAN_EXECUTE -ErrorAction SilentlyContinue
