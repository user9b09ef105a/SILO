param(
  [Parameter(Mandatory = $true)]
  [string]$Message,

  [string]$BaseBranch = 'main',
  [string]$Remote = 'origin',

  [ValidateSet('rebase','squash')]
  [string]$MergeMethod = 'rebase',

  [ValidateRange(1,65535)]
  [int]$Port = 4000,

  [string]$BaseUrl = '/SILO',

  [switch]$NoOpen,
  [switch]$KeepPreview
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo

function Invoke-NativeChecked {
  param(
    [Parameter(Mandatory = $true)][string]$File,
    [Parameter(Mandatory = $true)][string[]]$Arguments,
    [switch]$Capture
  )

  if ($Capture) {
    $output = @(& $File @Arguments 2>&1)
    $code = $LASTEXITCODE
    if ($code -ne 0) {
      $details = ($output | ForEach-Object { "$_" }) -join "`n"
      throw ("Command failed ({0}): {1} {2}`n{3}" -f $code, $File, ($Arguments -join ' '), $details)
    }
    return (($output | ForEach-Object { "$_" }) -join "`n").Trim()
  }

  & $File @Arguments
  if ($LASTEXITCODE -ne 0) {
    throw ("Command failed ({0}): {1} {2}" -f $LASTEXITCODE, $File, ($Arguments -join ' '))
  }
}

function Get-CurrentBranch {
  $branch = Invoke-NativeChecked -File 'git' -Arguments @('branch','--show-current') -Capture
  if ([string]::IsNullOrWhiteSpace($branch)) {
    throw 'Detached HEAD is not supported.'
  }
  return $branch.Trim()
}

function Get-RepositoryName {
  $name = Invoke-NativeChecked -File 'gh' -Arguments @(
    'repo','view','--json','nameWithOwner','--jq','.nameWithOwner'
  ) -Capture

  if ([string]::IsNullOrWhiteSpace($name)) {
    throw 'Could not determine GitHub repository.'
  }

  return $name.Trim()
}

function Get-OpenPr {
  param(
    [string]$Repository,
    [string]$Branch
  )

  $json = Invoke-NativeChecked -File 'gh' -Arguments @(
    'pr','list',
    '--repo',$Repository,
    '--head',$Branch,
    '--base',$BaseBranch,
    '--state','open',
    '--limit','1',
    '--json','number,url,title'
  ) -Capture

  $items = @($json | ConvertFrom-Json)
  if ($items.Count -lt 1) {
    return $null
  }

  return $items[0]
}

function Get-SnapshotRoot {
  $base = [Environment]::GetFolderPath('LocalApplicationData')
  if ([string]::IsNullOrWhiteSpace($base)) {
    $base = $env:TEMP
  }

  $repoName = (Split-Path -Leaf $repo) -replace '[^A-Za-z0-9._-]', '_'
  $path = Join-Path $base 'SILO\review-sessions'
  $path = Join-Path $path $repoName

  New-Item -ItemType Directory -Force -Path $path | Out-Null
  return $path
}

function Save-WorkingTreeSnapshot {
  param(
    [string]$Label
  )

  $snapshotRoot = Get-SnapshotRoot
  $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
  $safeLabel = $Label -replace '[^A-Za-z0-9._-]', '_'
  $target = Join-Path $snapshotRoot ("{0}-{1}" -f $stamp, $safeLabel)
  New-Item -ItemType Directory -Force -Path $target | Out-Null

  $branch = Get-CurrentBranch
  $head = Invoke-NativeChecked -File 'git' -Arguments @('rev-parse','HEAD') -Capture
  $status = Invoke-NativeChecked -File 'git' -Arguments @(
    'status','--short','--untracked-files=all'
  ) -Capture

  @(
    "created=$(Get-Date -Format o)"
    "repo=$repo"
    "branch=$branch"
    "head=$head"
    ''
    'git status --short --untracked-files=all'
    $status
  ) | Set-Content -LiteralPath (Join-Path $target 'manifest.txt') -Encoding UTF8

  $patchPath = Join-Path $target 'tracked.patch'
  $gitPatchPath = $patchPath.Replace('\','/')
  Invoke-NativeChecked -File 'git' -Arguments @(
    'diff','--binary',"--output=$gitPatchPath",'HEAD','--'
  )

  $untracked = Invoke-NativeChecked -File 'git' -Arguments @(
    '-c','core.quotepath=false',
    'ls-files','--others','--exclude-standard'
  ) -Capture

  $untrackedRoot = Join-Path $target 'untracked'
  if (-not [string]::IsNullOrWhiteSpace($untracked)) {
    foreach ($relative in ($untracked -split '\r?\n')) {
      if ([string]::IsNullOrWhiteSpace($relative)) { continue }

      $source = Join-Path $repo $relative
      if (-not (Test-Path -LiteralPath $source -PathType Leaf)) { continue }

      $destination = Join-Path $untrackedRoot $relative
      $destinationDir = Split-Path -Parent $destination
      New-Item -ItemType Directory -Force -Path $destinationDir | Out-Null
      Copy-Item -LiteralPath $source -Destination $destination -Force
    }
  }

  Write-Host ("Safety snapshot: {0}" -f $target) -ForegroundColor DarkGray
  return $target
}

function Stop-PreviewSafe {
  if ($KeepPreview) { return }

  try {
    & (Join-Path $PSScriptRoot 'preview-stop.ps1')
  }
  catch {
    Write-Warning ("Could not stop local preview automatically: {0}" -f $_.Exception.Message)
  }
}

function Invoke-LocalGate {
  Write-Host ''
  Write-Host '=== SILO LOCAL GATE ===' -ForegroundColor Cyan

  & (Join-Path $PSScriptRoot 'prepublish-local.ps1') -BaseUrl $BaseUrl
  if ($LASTEXITCODE -ne 0) {
    throw 'SILO local pre-publish gate failed.'
  }

  $previewArgs = @{
    Port = $Port
    BaseUrl = $BaseUrl
    PublishedOnly = $true
  }
  if ($NoOpen) {
    $previewArgs['NoOpen'] = $true
  }

  & (Join-Path $PSScriptRoot 'preview.ps1') @previewArgs
  if ($LASTEXITCODE -ne 0) {
    throw 'SILO local preview failed.'
  }

  Write-Host ''
  Write-Host 'Local review is ready.' -ForegroundColor Green
  Write-Host ("Preview: http://127.0.0.1:{0}{1}/" -f $Port, $BaseUrl.TrimEnd('/')) -ForegroundColor Cyan
  Write-Host 'Nothing has been pushed by this review gate.' -ForegroundColor DarkGray
}

function Show-WorkingTree {
  Write-Host ''
  Write-Host 'Current Git state:' -ForegroundColor Cyan
  Invoke-NativeChecked -File 'git' -Arguments @('status','--short','--untracked-files=all')
  Write-Host ''
  Write-Host 'Diff summary:' -ForegroundColor Cyan
  Invoke-NativeChecked -File 'git' -Arguments @('diff','--stat')
}

function Assert-BaseBranchSynchronized {
  Invoke-NativeChecked -File 'git' -Arguments @('fetch',$Remote,'--prune')

  $local = Invoke-NativeChecked -File 'git' -Arguments @('rev-parse','HEAD') -Capture
  $remoteHead = Invoke-NativeChecked -File 'git' -Arguments @(
    'rev-parse',"$Remote/$BaseBranch"
  ) -Capture

  if ($local.Trim() -ne $remoteHead.Trim()) {
    throw ("Local {0} is not exactly synchronized with {1}/{0}. Synchronize main before starting a reviewed publication." -f $BaseBranch, $Remote)
  }
}

function Confirm-Exact {
  param(
    [string]$Prompt,
    [string]$RequiredText
  )

  $answer = Read-Host $Prompt
  return ($answer -ceq $RequiredText)
}

function Reset-LocalChangesToHead {
  Save-WorkingTreeSnapshot -Label 'before-local-discard' | Out-Null

  Invoke-NativeChecked -File 'git' -Arguments @('reset','--hard','HEAD')
  Invoke-NativeChecked -File 'git' -Arguments @('clean','-fd')

  $remaining = Invoke-NativeChecked -File 'git' -Arguments @(
    'status','--porcelain=v1','--untracked-files=all'
  ) -Capture

  if (-not [string]::IsNullOrWhiteSpace($remaining)) {
    throw 'Repository is not clean after discard. Inspect git status manually.'
  }
}

function Cancel-PublicPr {
  param(
    [string]$Repository,
    [int]$PrNumber,
    [string]$Branch
  )

  Save-WorkingTreeSnapshot -Label 'before-public-pr-cancel' | Out-Null

  $dirty = Invoke-NativeChecked -File 'git' -Arguments @(
    'status','--porcelain=v1','--untracked-files=all'
  ) -Capture

  if (-not [string]::IsNullOrWhiteSpace($dirty)) {
    Invoke-NativeChecked -File 'git' -Arguments @('reset','--hard','HEAD')
    Invoke-NativeChecked -File 'git' -Arguments @('clean','-fd')
  }

  Invoke-NativeChecked -File 'gh' -Arguments @(
    'pr','close',"$PrNumber",'--repo',$Repository,'--delete-branch'
  )

  Invoke-NativeChecked -File 'git' -Arguments @('switch',$BaseBranch)
  Invoke-NativeChecked -File 'git' -Arguments @('fetch',$Remote,'--prune')
  Invoke-NativeChecked -File 'git' -Arguments @('pull','--ff-only',$Remote,$BaseBranch)

  $localBranch = Invoke-NativeChecked -File 'git' -Arguments @(
    'branch','--list',$Branch
  ) -Capture

  if (-not [string]::IsNullOrWhiteSpace($localBranch)) {
    Invoke-NativeChecked -File 'git' -Arguments @('branch','-D',$Branch)
  }

  Stop-PreviewSafe

  Write-Host ''
  Write-Host 'Pull request canceled and local repository returned to clean main.' -ForegroundColor Green
  Write-Warning 'The PR branch was public while it existed. Closing/deleting it is not a sensitive-data history purge.'
}

if (-not (Test-Path -LiteralPath '.git')) {
  throw 'This folder is not a Git repository.'
}
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
  throw 'Git is required.'
}
if (-not (Get-Command gh -ErrorAction SilentlyContinue)) {
  throw 'GitHub CLI (gh) is required.'
}

foreach ($required in @(
  'publish.ps1',
  'prepublish-local.ps1',
  'preview.ps1',
  'preview-stop.ps1'
)) {
  $path = Join-Path $PSScriptRoot $required
  if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
    throw "Required SILO script not found: $path"
  }
}

Invoke-NativeChecked -File 'gh' -Arguments @('auth','status') | Out-Null

$repository = Get-RepositoryName
$currentBranch = Get-CurrentBranch

Write-Host ''
Write-Host 'SILO Review -> Publish -> Finalize' -ForegroundColor Green
Write-Host ("Repository: {0}" -f $repository) -ForegroundColor DarkGray
Write-Host ("Branch:     {0}" -f $currentBranch) -ForegroundColor DarkGray
Write-Host ''

if ($currentBranch -eq $BaseBranch) {
  Assert-BaseBranchSynchronized

  $state = Invoke-NativeChecked -File 'git' -Arguments @(
    'status','--porcelain=v1','--untracked-files=all'
  ) -Capture

  if ([string]::IsNullOrWhiteSpace($state)) {
    throw 'There are no local changes to review or publish.'
  }

  Save-WorkingTreeSnapshot -Label 'session-start' | Out-Null

  $localStageDone = $false
  while (-not $localStageDone) {
    try {
      Invoke-LocalGate
      Show-WorkingTree
    }
    catch {
      Write-Host ''
      Write-Host 'Local gate failed. Nothing was pushed.' -ForegroundColor Red
      Write-Host $_.Exception.Message -ForegroundColor Red
    }

    Write-Host ''
    Write-Host 'LOCAL REVIEW - nothing public yet' -ForegroundColor Yellow
    Write-Host '  [E] Edit files, then re-check and preview'
    Write-Host '  [R] Re-run local gate and preview'
    Write-Host '  [P] Publish a public PR for final review'
    Write-Host '  [K] Keep local changes and exit'
    Write-Host '  [X] Discard all current non-ignored changes and return to clean main'
    Write-Host ''

    $choice = (Read-Host 'Choose').Trim().ToUpperInvariant()

    switch ($choice) {
      'E' {
        Read-Host 'Edit/save your files now. Press Enter when ready to validate again' | Out-Null
      }
      'R' {
      }
      'K' {
        Write-Host 'Local changes kept. Nothing was pushed.' -ForegroundColor Green
        return
      }
      'X' {
        Write-Warning 'This discards ALL current non-ignored changes in this repository.'
        if (Confirm-Exact -Prompt 'Type DISCARD to continue' -RequiredText 'DISCARD') {
          Stop-PreviewSafe
          Reset-LocalChangesToHead
          Write-Host 'Local changes discarded. Repository is clean.' -ForegroundColor Green
          return
        }
        Write-Host 'Discard canceled.' -ForegroundColor Yellow
      }
      'P' {
        Write-Warning 'The next step pushes a branch to the PUBLIC GitHub repository.'
        if (-not (Confirm-Exact -Prompt 'Type PUBLISH to cross the public boundary' -RequiredText 'PUBLISH')) {
          Write-Host 'Public push canceled.' -ForegroundColor Yellow
          continue
        }

        & (Join-Path $PSScriptRoot 'publish.ps1') `
          -Message $Message `
          -BaseBranch $BaseBranch `
          -Remote $Remote `
          -MergeMethod $MergeMethod `
          -NoMerge

        if ($LASTEXITCODE -ne 0) {
          throw 'SILO protected publish failed before final review.'
        }

        $localStageDone = $true
      }
      default {
        Write-Host 'Unknown choice.' -ForegroundColor Yellow
      }
    }
  }

  $currentBranch = Get-CurrentBranch
}
else {
  Write-Host 'Non-main branch detected. Looking for an existing open PR to resume.' -ForegroundColor Yellow
}

if ($currentBranch -eq $BaseBranch) {
  throw 'Expected a publication branch after public review stage.'
}

$pr = Get-OpenPr -Repository $repository -Branch $currentBranch
if ($null -eq $pr) {
  throw ("Branch '{0}' has no open PR. This controller only resumes branches with an open PR." -f $currentBranch)
}

$prNumber = [int]$pr.number
$prUrl = [string]$pr.url

Write-Host ''
Write-Host ("PUBLIC PR REVIEW #{0}" -f $prNumber) -ForegroundColor Yellow
Write-Host $prUrl -ForegroundColor Cyan
Write-Warning 'This branch is already public. Canceling it later does not guarantee sensitive data was never copied.'

if (-not $NoOpen) {
  Start-Process $prUrl
}

$publicReviewDone = $false
while (-not $publicReviewDone) {
  try {
    Invoke-LocalGate
    Write-Host ''
    Write-Host 'GitHub checks:' -ForegroundColor Cyan
    & gh pr checks $prNumber --repo $repository
    if ($LASTEXITCODE -ne 0) {
      Write-Warning 'One or more GitHub checks are not currently passing.'
    }
  }
  catch {
    Write-Host ''
    Write-Host 'PR review validation failed. The PR was NOT merged.' -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
  }

  Write-Host ''
  Write-Host 'PUBLIC PR REVIEW' -ForegroundColor Yellow
  Write-Host '  [E] Edit current PR branch, validate, commit/push, and re-run Quality'
  Write-Host '  [R] Re-run local preview/gates/checks without changing the PR'
  Write-Host '  [F] Finalize: merge the existing PR and wait for main Quality + Pages'
  Write-Host '  [C] Cancel PR, delete publication branch, and return to clean main'
  Write-Host '  [L] Leave PR open and exit'
  Write-Host ''

  $choice = (Read-Host 'Choose').Trim().ToUpperInvariant()

  switch ($choice) {
    'E' {
      Read-Host 'Edit/save your files now. Press Enter when ready to validate and update the PR' | Out-Null

      Invoke-LocalGate

      & (Join-Path $PSScriptRoot 'publish.ps1') `
        -Message $Message `
        -BaseBranch $BaseBranch `
        -Remote $Remote `
        -MergeMethod $MergeMethod `
        -NoMerge

      if ($LASTEXITCODE -ne 0) {
        throw 'PR update failed. The PR remains open and was not merged.'
      }
    }
    'R' {
    }
    'F' {
      if (-not (Confirm-Exact -Prompt 'Type MERGE to finalize this public PR' -RequiredText 'MERGE')) {
        Write-Host 'Merge canceled.' -ForegroundColor Yellow
        continue
      }

      Stop-PreviewSafe

      & (Join-Path $PSScriptRoot 'publish.ps1') `
        -Message $Message `
        -BaseBranch $BaseBranch `
        -Remote $Remote `
        -MergeMethod $MergeMethod

      if ($LASTEXITCODE -ne 0) {
        throw 'Final merge/deployment workflow failed. Inspect the open PR or GitHub Actions.'
      }

      $finalBranch = Get-CurrentBranch
      if ($finalBranch -ne $BaseBranch) {
        throw ("Finalize completed but local branch is '{0}', expected '{1}'." -f $finalBranch, $BaseBranch)
      }

      $finalState = Invoke-NativeChecked -File 'git' -Arguments @(
        'status','--porcelain=v1','--untracked-files=all'
      ) -Capture

      if (-not [string]::IsNullOrWhiteSpace($finalState)) {
        Write-Warning 'Merge completed, but local working tree is not completely clean. Inspect git status.'
      }
      else {
        Write-Host 'Finalized. Local main is clean and synchronized.' -ForegroundColor Green
      }

      $publicReviewDone = $true
    }
    'C' {
      Write-Warning 'This closes the public PR and deletes its branch, then returns local SILO to main.'
      if (Confirm-Exact -Prompt 'Type CANCEL to continue' -RequiredText 'CANCEL') {
        Cancel-PublicPr `
          -Repository $repository `
          -PrNumber $prNumber `
          -Branch $currentBranch
        return
      }

      Write-Host 'PR cancellation canceled.' -ForegroundColor Yellow
    }
    'L' {
      Write-Host ("PR #{0} remains open: {1}" -f $prNumber, $prUrl) -ForegroundColor Green
      return
    }
    default {
      Write-Host 'Unknown choice.' -ForegroundColor Yellow
    }
  }
}

Write-Host ''
Write-Host 'SILO reviewed publication workflow complete.' -ForegroundColor Green
