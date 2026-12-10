$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo

function Invoke-NativeChecked {
  param([string]$File,[string[]]$Arguments,[switch]$Capture)
  if ($Capture) {
    $out = @(& $File @Arguments 2>&1)
    if ($LASTEXITCODE -ne 0) { throw "Command failed: $File $($Arguments -join ' ')`n$(($out | ForEach-Object { "$_" }) -join "`n")" }
    return (($out | ForEach-Object { "$_" }) -join "`n").Trim()
  }
  & $File @Arguments
  if ($LASTEXITCODE -ne 0) { throw "Command failed: $File $($Arguments -join ' ')" }
}

if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw 'Git is required.' }
if (-not (Get-Command gh -ErrorAction SilentlyContinue)) { throw 'GitHub CLI (gh) is required.' }
Invoke-NativeChecked gh @('auth','status') | Out-Null
$branch = Invoke-NativeChecked git @('branch','--show-current') -Capture
if ([string]::IsNullOrWhiteSpace($branch) -or $branch -eq 'main') { throw 'No non-main publication branch is currently checked out.' }
$dirty = Invoke-NativeChecked git @('status','--porcelain=v1','--untracked-files=all') -Capture
if (-not [string]::IsNullOrWhiteSpace($dirty)) {
  throw 'Cancel refused because the publication branch has uncommitted changes. Preserve or discard them intentionally before canceling the PR.'
}
$repository = Invoke-NativeChecked gh @('repo','view','--json','nameWithOwner','--jq','.nameWithOwner') -Capture
$prJson = Invoke-NativeChecked gh @('pr','list','--repo',$repository,'--head',$branch,'--base','main','--state','open','--limit','1','--json','number,url') -Capture
$prs = @($prJson | ConvertFrom-Json)
if ($prs.Count -lt 1) { throw "No open PR found for branch: $branch" }
$prNumber = [int]$prs[0].number
$prUrl = [string]$prs[0].url
Invoke-NativeChecked gh @('pr','close',[string]$prNumber,'--repo',$repository,'--delete-branch')
Invoke-NativeChecked git @('switch','main')
Invoke-NativeChecked git @('fetch','origin','--prune')
Invoke-NativeChecked git @('pull','--ff-only','origin','main')
$local = Invoke-NativeChecked git @('branch','--list',$branch) -Capture
if (-not [string]::IsNullOrWhiteSpace($local)) { Invoke-NativeChecked git @('branch','-D',$branch) }
Write-Host ("Canceled PR #{0}: {1}" -f $prNumber, $prUrl) -ForegroundColor Green
Write-Warning 'The PR branch was public while it existed. Closing/deleting it is not a sensitive-data history purge.'
