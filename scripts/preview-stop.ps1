$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo
. (Join-Path $PSScriptRoot 'docker-preview-common.ps1')

Assert-SiloDocker

$deskRoot = Join-Path $repo '.silo\desk'
$stopFile = Join-Path $deskRoot 'agent.stop'
$pidFile = Join-Path $deskRoot 'agent.pid'
if (Test-Path -LiteralPath $deskRoot) {
  Set-Content -LiteralPath $stopFile -Value 'stop' -Encoding ASCII -ErrorAction SilentlyContinue
  if (Test-Path -LiteralPath $pidFile) {
    $pidText = (Get-Content -LiteralPath $pidFile -Raw -ErrorAction SilentlyContinue).Trim()
    $agentPid = 0
    if ([int]::TryParse($pidText, [ref]$agentPid)) {
      $proc = Get-Process -Id $agentPid -ErrorAction SilentlyContinue
      if ($proc) {
        for ($i = 0; $i -lt 15; $i++) {
          Start-Sleep -Milliseconds 200
          $proc = Get-Process -Id $agentPid -ErrorAction SilentlyContinue
          if (-not $proc) { break }
        }
        $proc = Get-Process -Id $agentPid -ErrorAction SilentlyContinue
        if ($proc) { Stop-Process -Id $agentPid -Force }
      }
    }
    Remove-Item -LiteralPath $pidFile -Force -ErrorAction SilentlyContinue
  }
  Remove-Item -LiteralPath (Join-Path $deskRoot 'agent-heartbeat.json') -Force -ErrorAction SilentlyContinue
}

$compose = Get-SiloPreviewComposeArgs -Repo $repo
Invoke-SiloDockerChecked ($compose + @('down','--remove-orphans'))
Write-Host 'SILO local preview stopped.' -ForegroundColor Green
