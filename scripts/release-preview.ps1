param([Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40,64}$')][string]$Tree)
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo
. (Join-Path $PSScriptRoot 'docker-preview-common.ps1')
Assert-SiloDocker
$release = Join-Path $repo '.silo\desk\release'
New-Item -ItemType Directory -Force -Path (Join-Path $release 'site') | Out-Null
$archive = Join-Path $release 'candidate.tar'
try {
  & git archive --format=tar --output=$archive $Tree
  if ($LASTEXITCODE -ne 0) { throw 'Cannot archive reviewed Git tree.' }
  $compose = Get-SiloPreviewComposeArgs -Repo $repo
  # A separate build container only sees the candidate archive, not the live source.
  $scriptFile = Join-Path $release 'build-candidate.sh'
  $scriptText = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'build-release-preview.sh')).Replace("`r`n","`n")
  [IO.File]::WriteAllText($scriptFile,$scriptText,(New-Object Text.UTF8Encoding($false)))
  Invoke-SiloDockerChecked ($compose + @('run','--rm','--no-deps','-e',"SILO_CANDIDATE_TREE=$Tree",'release-preview','bash','/release/build-candidate.sh'))
  Invoke-SiloDockerChecked ($compose + @('up','-d','--no-deps','release-preview'))
  $ready = $false
  for ($i=0; $i -lt 15; $i++) {
    try {
      $marker = Invoke-RestMethod -Uri ('http://127.0.0.1:4001/SILO/release.json?tree=' + $Tree) -TimeoutSec 2
      if ($marker.tree -ceq $Tree) { $ready=$true; break }
    } catch {}
    Start-Sleep -Seconds 1
  }
  if (-not $ready) { throw 'Release preview did not serve the expected Git tree.' }
  Write-Host "Release preview ready: http://127.0.0.1:4001/SILO/ (tree $Tree)"
} finally { Remove-Item -LiteralPath $archive,(Join-Path $release 'build-candidate.sh') -ErrorAction SilentlyContinue }
