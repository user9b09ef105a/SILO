# Synchronize reviewed GitHub changes only. Never stash, reset, rebase or force.
$ErrorActionPreference='Stop'
$env:GIT_TERMINAL_PROMPT='0'
$env:GCM_INTERACTIVE='Never'
$env:GIT_SSH_COMMAND='ssh -o BatchMode=yes -o ConnectTimeout=10 -o ServerAliveInterval=10 -o ServerAliveCountMax=2'
$repo=Split-Path -Parent $PSScriptRoot
Set-Location $repo
function Check-Git([string[]]$Arguments) {
    & git @Arguments
    if ($LASTEXITCODE -ne 0) { throw ('Git operation failed: '+($Arguments -join ' ')) }
}
$remote=(& git remote get-url origin | Out-String).Trim()
if ($LASTEXITCODE -ne 0 -or $remote -notmatch '^(https://github\.com/|git@github\.com:)[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(\.git)?$') { throw 'Expected a trusted GitHub origin.' }
$branch=(& git branch --show-current | Out-String).Trim()
if ($LASTEXITCODE -ne 0 -or $branch -ne 'main') { throw 'Switch to main after completing or cancelling your current review branch.' }
$dirty=@(& git status --porcelain --untracked-files=all)
if ($LASTEXITCODE -ne 0 -or $dirty.Count -gt 0) { throw 'Working tree is not clean. Save/review/publish or discard intended local changes first. Nothing overwritten.' }
Check-Git @('-c','http.lowSpeedLimit=1000','-c','http.lowSpeedTime=20','fetch','origin','refs/heads/main:refs/remotes/origin/main')
$divergence=(& git rev-list --left-right --count HEAD...origin/main | Out-String).Trim() -split '\s+'
if ($LASTEXITCODE -ne 0 -or $divergence.Count -ne 2 -or [int]$divergence[0] -ne 0) { throw 'Local main contains commits not on remote main. Manual review required.' }
$dirty=@(& git status --porcelain --untracked-files=all)
if ($LASTEXITCODE -ne 0 -or $dirty.Count -gt 0) { throw 'Working tree changed during synchronization. Nothing overwritten.' }
Check-Git @('merge','--ff-only','origin/main')
Write-Host 'Local main synchronized with reviewed GitHub commits. Refresh Desk and local preview. Rebuild if application source changed.'
