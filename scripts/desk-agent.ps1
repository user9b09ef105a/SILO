param(
  [string]$Repo = '',
  [string]$DeskUrl = 'http://127.0.0.1:8787',
  [Parameter(Mandatory = $true)]
  [string]$Token,
  [ValidateRange(250,5000)]
  [int]$PollMilliseconds = 800
)

$ErrorActionPreference = 'Stop'
if ([string]::IsNullOrWhiteSpace($Repo)) {
  $Repo = Split-Path -Parent $PSScriptRoot
}
$Repo = (Resolve-Path -LiteralPath $Repo).Path
$DeskUrl = $DeskUrl.TrimEnd('/')
if ([string]::IsNullOrWhiteSpace($Token)) { throw 'SILO Desk agent token is required.' }

$deskRoot = Join-Path $Repo '.silo\desk'
$stopFile = Join-Path $deskRoot 'agent.stop'
New-Item -ItemType Directory -Force -Path $deskRoot | Out-Null
Remove-Item -LiteralPath $stopFile -Force -ErrorAction SilentlyContinue

$headers = @{ 'X-SILO-Desk-Agent' = $Token }
$lastHeartbeat = [DateTime]::MinValue

function Convert-ToJsonBody {
  param([object]$Value)
  return ($Value | ConvertTo-Json -Depth 10 -Compress)
}

function Invoke-DeskApi {
  param(
    [Parameter(Mandatory = $true)] [string]$Path,
    [Parameter(Mandatory = $true)] [ValidateSet('GET','POST')] [string]$Method,
    [object]$Body = $null,
    [int]$Retries = 1
  )

  $uri = $DeskUrl + $Path
  for ($attempt = 1; $attempt -le $Retries; $attempt++) {
    try {
      if ($Method -eq 'GET') {
        return Invoke-RestMethod -Uri $uri -Method Get -Headers $headers -TimeoutSec 5
      }
      $json = if ($null -eq $Body) { '{}' } else { Convert-ToJsonBody $Body }
      return Invoke-RestMethod -Uri $uri -Method Post -Headers $headers -ContentType 'application/json; charset=utf-8' -Body $json -TimeoutSec 10
    }
    catch {
      if ($attempt -ge $Retries) { throw }
      Start-Sleep -Milliseconds ([Math]::Min(1500, 250 * $attempt))
    }
  }
}

function Send-Heartbeat {
  param([bool]$Busy = $false, [string]$Operation = '')
  $payload = [ordered]@{
    pid = $PID
    busy = $Busy
    operation = $Operation
  }
  try {
    Invoke-DeskApi -Path '/api/host/heartbeat' -Method POST -Body $payload -Retries 2 | Out-Null
    $script:lastHeartbeat = Get-Date
  }
  catch {
    # Desk may still be starting. The polling loop will retry without mutating the repository.
  }
}

function Update-Operation {
  param(
    [Parameter(Mandatory = $true)] [string]$Id,
    [Parameter(Mandatory = $true)] [ValidateSet('running','success','failed')] [string]$State,
    [string]$Log = '',
    [string]$ErrorMessage = ''
  )
  $payload = [ordered]@{ state = $State; log = $Log; error = $ErrorMessage }
  Invoke-DeskApi -Path ("/api/host/jobs/{0}" -f $Id) -Method POST -Body $payload -Retries 8 | Out-Null
}

function Invoke-ChildPowerShell {
  param(
    [string]$Script,
    [string[]]$Arguments = @()
  )

  $nativeArgs = @(
    '-NoProfile',
    '-ExecutionPolicy',
    'Bypass',
    '-File',
    $Script
  ) + $Arguments

  $lines = New-Object 'System.Collections.Generic.List[string]'
  $lastReport = [DateTime]::MinValue
  $previousPreference = $ErrorActionPreference
  $code = -1

  try {
    # Native stderr can contain ordinary Docker/Git progress.
    # Determine command success using the process exit code.
    $ErrorActionPreference = 'Continue'

    & powershell.exe @nativeArgs 2>&1 | ForEach-Object {
      if ($_ -is [System.Management.Automation.ErrorRecord]) {
        $line = $_.Exception.Message
      } else {
        $line = [string]$_
      }

      $lines.Add($line)

      if (
        $script:activeJobId -and
        ((Get-Date) - $lastReport).TotalSeconds -ge 2
      ) {
        $lastReport = Get-Date

        $tail = (
          $lines | Select-Object -Last 120
        ) -join [Environment]::NewLine

        if ($tail.Length -gt 30000) {
          $tail = $tail.Substring($tail.Length - 30000)
        }

        try {
          Update-Operation `
            -Id $script:activeJobId `
            -State running `
            -Log $tail

          Send-Heartbeat `
            -Busy $true `
            -Operation $script:activeJobAction
        } catch {}
      }
    }

    $code = $LASTEXITCODE
  }
  finally {
    $ErrorActionPreference = $previousPreference
  }

  $output = @($lines.ToArray())

  if ($code -ne 0) {
    $details = (
      $output | ForEach-Object { "$_" }
    ) -join [Environment]::NewLine

    throw "Host operation failed ($code): $Script`n$details"
  }

  return $output
}

# Git tree identity, including newly added source and deletions. The live index is never changed here.
function Get-SiloReleaseFingerprint {
  if ($env:GIT_INDEX_FILE) { throw 'Unexpected custom Git index.' }
  $tempIndex = Join-Path $deskRoot ('release-index-' + [Guid]::NewGuid().ToString('N'))
  $env:GIT_INDEX_FILE = $tempIndex
  try {
    & git read-tree HEAD
    if ($LASTEXITCODE -ne 0) { throw 'Release requires an initialized Git repository.' }
    & git add --all
    if ($LASTEXITCODE -ne 0) { throw 'Cannot construct release snapshot.' }
    & (Join-Path $PSScriptRoot 'assert-public-index.ps1') -Repo $Repo
    $tree = (& git write-tree | Out-String).Trim()
    if ($LASTEXITCODE -ne 0 -or $tree -notmatch '^[0-9a-f]{40,64}$') { throw 'Cannot identify release snapshot.' }
    return $tree
  } finally {
    Remove-Item Env:GIT_INDEX_FILE -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $tempIndex -ErrorAction SilentlyContinue
  }
}
function Get-SiloRemoteBase {
  & git fetch origin main --quiet
  if ($LASTEXITCODE -ne 0) { throw 'Cannot refresh remote main.' }
  $base = (& git rev-parse origin/main | Out-String).Trim()
  if ($LASTEXITCODE -ne 0 -or $base -notmatch '^[0-9a-f]{40,64}$') { throw 'Cannot resolve remote main.' }
  return $base
}
function Assert-SiloReleaseReviewed {
  param([string]$ExpectedTree,[string]$ExpectedBase)
  if ($ExpectedTree -notmatch '^[0-9a-f]{40,64}$' -or $ExpectedBase -notmatch '^[0-9a-f]{40,64}$') { throw 'No specific candidate approved. Rebuild and review the release.' }
  $path = Join-Path $deskRoot 'release-reviewed.json'
  if (-not (Test-Path -LiteralPath $path)) { throw 'Build and review a release candidate first.' }
  if (-not (Test-Path -LiteralPath (Join-Path $deskRoot 'release\site\SILO\index.html') -PathType Leaf)) { throw 'Release preview is missing. Build it again.' }
  $review = Get-Content -LiteralPath $path -Raw | ConvertFrom-Json
  if ($review.tree -cne $ExpectedTree -or $review.base -cne $ExpectedBase) { throw 'A different candidate was built after approval. Reopen Execute and review it.' }
  $marker = Invoke-RestMethod -Uri ('http://127.0.0.1:4001/SILO/release.json?tree=' + $ExpectedTree) -TimeoutSec 5
  if ($marker.tree -cne $ExpectedTree) { throw 'The preview server is not serving the approved tree. Build again.' }
  if ($review.tree -ne (Get-SiloReleaseFingerprint) -or $review.base -ne (Get-SiloRemoteBase)) { throw 'Source or remote main changed. Synchronize if necessary, review preview and run preflight again.' }
  & git merge-base --is-ancestor $review.base HEAD
  if ($LASTEXITCODE -ne 0) { throw 'Local branch does not contain current remote main. Synchronize before publication.' }
  return $review
}

function Invoke-SiloHostOperation {
  param([pscustomobject]$Job)

  $action = [string]$Job.action
  $message = [string]$Job.message
  switch ($action) {
    'sync_public_source' { return @(Invoke-ChildPowerShell -Script (Join-Path $PSScriptRoot 'sync-public-source.ps1')) }
    'preflight' {
      $receipt = Join-Path $deskRoot 'release-reviewed.json'
      Remove-Item -LiteralPath $receipt -ErrorAction SilentlyContinue
      $base = Get-SiloRemoteBase
      & git merge-base --is-ancestor $base HEAD
      if ($LASTEXITCODE -ne 0) { throw 'Local branch is behind remote main. Synchronize before building the release.' }
      $before = Get-SiloReleaseFingerprint
      $output = @(Invoke-ChildPowerShell -Script (Join-Path $PSScriptRoot 'prepublish-local.ps1'))
      if ($before -ne (Get-SiloReleaseFingerprint)) { throw 'Source changed during preflight. Run again.' }
      $output += @(Invoke-ChildPowerShell -Script (Join-Path $PSScriptRoot 'release-preview.ps1') -Arguments @('-Tree',$before))
      if ($before -ne (Get-SiloReleaseFingerprint) -or $base -ne (Get-SiloRemoteBase)) { throw 'Source or remote main changed during preview build. Run again.' }
      @{tree=$before;base=$base;at=[DateTime]::UtcNow.ToString('o')} | ConvertTo-Json | Set-Content -LiteralPath $receipt -Encoding ASCII
      return @($output + 'Release snapshot verified. Open port 4001 and review it before Execute.')
    }
    'execute_release' {
      $review = Assert-SiloReleaseReviewed -ExpectedTree ([string]$Job.review_tree) -ExpectedBase ([string]$Job.review_base)
      if ([string]::IsNullOrWhiteSpace($message)) { throw 'Publication message is required.' }
      $env:SILO_REVIEW_TREE = $review.tree
      $env:SILO_REVIEW_BASE = $review.base
      try { return @(Invoke-ChildPowerShell -Script (Join-Path $PSScriptRoot 'publish.ps1') -Arguments @('-Message',$message)) }
      finally { Remove-Item Env:SILO_REVIEW_TREE,Env:SILO_REVIEW_BASE -ErrorAction SilentlyContinue }
    }
    'prepare_pr' {
      $review = Assert-SiloReleaseReviewed -ExpectedTree ([string]$Job.review_tree) -ExpectedBase ([string]$Job.review_base)
      if ([string]::IsNullOrWhiteSpace($message)) { throw 'Publication message is required.' }
      $env:SILO_REVIEW_TREE = $review.tree
      $env:SILO_REVIEW_BASE = $review.base
      try { return @(Invoke-ChildPowerShell -Script (Join-Path $PSScriptRoot 'publish.ps1') -Arguments @('-Message',$message,'-NoMerge')) }
      finally { Remove-Item Env:SILO_REVIEW_TREE,Env:SILO_REVIEW_BASE -ErrorAction SilentlyContinue }
    }
    'finalize_pr' {
      $review = Assert-SiloReleaseReviewed -ExpectedTree ([string]$Job.review_tree) -ExpectedBase ([string]$Job.review_base)
      if ((& git branch --show-current) -eq 'main') { throw 'Create the reviewed pull request before merging.' }
      if (@(& git status --porcelain --untracked-files=all).Count -ne 0) { throw 'Working tree changed after PR preparation. Review and prepare again.' }
      if ([string]::IsNullOrWhiteSpace($message)) { throw 'Publication message is required.' }
      $env:SILO_REVIEW_TREE = $review.tree
      $env:SILO_REVIEW_BASE = $review.base
      try { return @(Invoke-ChildPowerShell -Script (Join-Path $PSScriptRoot 'publish.ps1') -Arguments @('-Message',$message)) }
      finally { Remove-Item Env:SILO_REVIEW_TREE,Env:SILO_REVIEW_BASE -ErrorAction SilentlyContinue }
    }
    'cancel_pr' {
      return @(Invoke-ChildPowerShell -Script (Join-Path $PSScriptRoot 'desk-cancel-pr.ps1'))
    }
    default {
      throw "Unknown SILO Desk operation: $action"
    }
  }
}

Set-Location $Repo
Send-Heartbeat

while (-not (Test-Path -LiteralPath $stopFile)) {
  if (((Get-Date) - $lastHeartbeat).TotalSeconds -ge 2) { Send-Heartbeat }

  $response = $null
  try {
    $response = Invoke-DeskApi -Path '/api/host/jobs/next' -Method POST -Body @{} -Retries 1
  }
  catch {
    Start-Sleep -Milliseconds $PollMilliseconds
    continue
  }

  $job = $response.job
  if ($null -eq $job) {
    Start-Sleep -Milliseconds $PollMilliseconds
    continue
  }

  $id = [string]$job.id
  if ($id -notmatch '^[a-f0-9]{32}$') { continue }

  try {
    $script:activeJobId = $id
    $script:activeJobAction = [string]$job.action
    Send-Heartbeat -Busy $true -Operation ([string]$job.action)
    Update-Operation -Id $id -State running -Log ("SILO Desk host operation started: {0}" -f $job.action)
    $output = Invoke-SiloHostOperation -Job $job
    $log = ($output | ForEach-Object { "$_" }) -join [Environment]::NewLine
    Update-Operation -Id $id -State success -Log $log
  }
  catch {
    $message = $_.Exception.Message
    $detail = ($_ | Out-String).Trim()
    try { Update-Operation -Id $id -State failed -Log $detail -ErrorMessage $message } catch {}
  }
  finally {
    $script:activeJobId = $null
    $script:activeJobAction = $null
    Send-Heartbeat
  }
}
