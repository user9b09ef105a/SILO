$ErrorActionPreference = 'Stop'

function Test-SiloNativeSuccess {
  param(
    [string]$File,
    [string[]]$Arguments
  )

  $previous = $ErrorActionPreference
  try {
    $ErrorActionPreference = 'SilentlyContinue'
    & $File @Arguments *> $null
    return ($LASTEXITCODE -eq 0)
  }
  finally {
    $ErrorActionPreference = $previous
  }
}

function Assert-SiloDocker {
  if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw 'Docker is required for SILO local preview. Install/start Docker Desktop, then retry.'
  }

  if (-not (Test-SiloNativeSuccess 'docker' @('compose','version'))) {
    throw 'Docker Compose v2 is required. Verify with: docker compose version'
  }

  if (-not (Test-SiloNativeSuccess 'docker' @('info'))) {
    throw 'Docker is installed but the Docker engine is not reachable. Start Docker Desktop, then retry.'
  }
}

function Invoke-SiloDockerChecked {
  param([string[]]$Arguments)
  & docker @Arguments
  $exitCode = $LASTEXITCODE
  if ($exitCode -ne 0) {
    if ($Arguments -contains 'build') {
      Write-Warning 'If the output reports metadata_v2.db, meta.db or input/output error, Docker storage may be unhealthy. See docs/DOCKER_STORAGE_RECOVERY.md. Do not delete volumes or reset Docker before backing up data.'
    }
    throw "Docker command failed ($exitCode): docker $($Arguments -join ' ')"
  }
}

function Get-SiloPreviewComposeArgs {
  param([string]$Repo)
  return @(
    'compose',
    '--project-directory', $Repo,
    '-p', 'silo-publishing',
    '-f', (Join-Path $Repo 'compose.preview.yml')
  )
}

# Cooperatively stop the verified host process before rebuilding or shutting down.
function Stop-SiloDeskAgent {
  param([string]$Repo)
  $root = Join-Path $Repo '.silo\desk'
  $pidFile = Join-Path $root 'agent.pid'
  $stopFile = Join-Path $root 'agent.stop'
  if (Test-Path -LiteralPath $pidFile) {
    $agentPid = 0
    $pidText = ([string](Get-Content -LiteralPath $pidFile -Raw)).Trim()
    if (-not [int]::TryParse($pidText, [ref]$agentPid) -or $agentPid -le 0) { throw 'Invalid Desk agent PID file. Inspect local runtime before proceeding.' }
    $proc = Get-Process -Id $agentPid -ErrorAction SilentlyContinue
    if ($proc) {
      $details = Get-CimInstance Win32_Process -Filter "ProcessId = $agentPid"
      $expected = Join-Path $Repo 'scripts\desk-agent.ps1'
      if (-not $details -or -not $details.CommandLine -or $details.CommandLine.IndexOf($expected, [StringComparison]::OrdinalIgnoreCase) -lt 0) { throw 'Desk PID does not identify this workspace agent. Inspect it; no process was terminated.' }
      Set-Content -LiteralPath $stopFile -Value 'stop' -Encoding ASCII
      for ($i = 0; $i -lt 40; $i++) {
        Start-Sleep -Milliseconds 200
        if (-not (Get-Process -Id $agentPid -ErrorAction SilentlyContinue)) { break }
      }
      if (Get-Process -Id $agentPid -ErrorAction SilentlyContinue) { throw 'Desk agent is finishing an operation. Stop was requested; inspect its result and retry after it exits. No process was forcibly terminated.' }
    }
    Remove-Item -LiteralPath $pidFile -Force
  }
  Remove-Item -LiteralPath (Join-Path $root 'agent-heartbeat.json') -Force -ErrorAction SilentlyContinue
}
