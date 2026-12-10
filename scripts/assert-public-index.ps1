param([string]$Repo = (Split-Path -Parent $PSScriptRoot))
$ErrorActionPreference = 'Stop'
$ignored = @(& git -C $Repo ls-files --cached --ignored --exclude-standard)
if ($LASTEXITCODE -ne 0) { throw 'Cannot inspect ignored tracked files.' }
if ($ignored.Count -gt 0) { throw "Ignored files are tracked or staged. Remove them from the index without deleting your local data:`n$($ignored -join "`n")" }
$paths = @(& git -C $Repo -c core.quotepath=false ls-files --cached)
if ($LASTEXITCODE -ne 0) { throw 'Cannot inspect the public index.' }
foreach ($path in $paths) {
  if ($path -eq '_drafts/.gitkeep') { continue }
  if ($path -match '(^|/)(\.silo|\.git|_drafts|_site|private-vault|approved-vault|SILO-IP|SILO-records|SILO-dev|SILO-stage|SILO-test|SILO-WORKSPACE|vendor|node_modules|__pycache__|\.pytest_cache)(/|$)' -or
      $path -match '(^|/)assets/silo-[^/]+-preview(/|$)' -or
      $path -match '(^|/)(\.env(\..*)?|credentials\.json|id_rsa|id_ed25519)(/|$)' -or
      $path -match '(^|/)(manifest-152[0-9]\.json|provenance\.json|brand-assets-manifest\.json|manifest-initial\.json|SILO-brand-pack-final\.zip|SILO_Private_Evidence_Starter\.zip)(/|$)' -or
      $path -match '\.(pem|key|p12|pfx|sqlite3?|db|py[co]|log|bak)$') {
    throw "Private/runtime file in public Git index: $path"
  }
}
$entries = @(& git -C $Repo ls-files --stage)
if ($LASTEXITCODE -ne 0) { throw 'Cannot inspect Git entry types.' }
if (@($entries | Where-Object { $_ -match '^(120000|160000) ' }).Count -gt 0) { throw 'Public SILO does not accept symlinks or nested Git repositories.' }
