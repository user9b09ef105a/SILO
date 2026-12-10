# SILO 1.54.0 — Lifecycle & State Management

Upgrade from the owner's actual committed 1.53.2 source. The existing public-source architecture and private records repository remain independent. This release adds a private portable state library, selective isolated restoration and clean-baseline preparation. It does not erase historical public copies, automatically delete GitHub repositories, or move to private-source hosting.

## Identity / هویت

The Persian brand spelling is **سایلو**. Theme display names are single shared strings for both languages. Go to Desk → Identity → Themes & artwork. In each theme tab, set Theme display name, save locally, reload Desk to refresh its header labels, then preview and publish through Execute. Defaults: Ocean, Mist, Heritage Forest. Internal identifiers (`ocean`, `light`, `silo-heritage-forest`) and the existing 45 artwork policies are unchanged. Existing custom profile data is preserved; if a user-authored text still contains an old spelling, edit it through Desk.

## Lifecycle studio

Desk → System → Lifecycle & State. The normal host launch mounts only `SILO-BACKUPS/Lifecycle` into Desk at `/lifecycle`. All packages are private, potentially contain personal information, and are not encrypted automatically. Do not copy them into the public repository. Use a simple unique filename such as `SILO-State-20261210.zip`. Refresh package list to select existing ZIPs (including packages copied manually into that folder). Export requires a clean working tree and the phrase `EXPORT PRIVATE STATE`. Finish other edits/jobs first. Export includes current committed source and managed data on the working checkout, but no private drafts, Git history or runtime. Verify displays manifest and fingerprints. Compare lists added, removed and changed paths (second relative to first). Restore or Prepare clean baseline requires `PREPARE ISOLATED STATE`, a new directory name, optional base package, group selection and exact path exclusions. These operations never overwrite live SILO. Baseline excludes private drafts even if present in the input. Actual publication still requires review and the existing publishing process. For coherent state captures and large packages, prefer the offline controller; Desk requests are synchronous and may take time. If the browser disconnects, inspect the package library before retrying. No remote deletion or automatic live restoration endpoint is provided.

## Portable state vs backups

| Type | Content | Use |
|---|---|---|
| `Backup` | existing managed data pack | routine post/media/profile recovery |
| `ExportState` | tracked source + tracked managed data; optional local managed changes/drafts | portable baseline and migration |
| full workspace copy + Git bundles | Git history, local source and data | disaster recovery and rollback |
| runtime archive | Docker volume, private sessions/journal | separate recovery layer |
| SILO-records | signed, selected evidence | historical preservation |

The state format `silo-state/v1` is distinct from `silo-data-pack/v1`. It has a manifest and SHA-256 per file, revision, version and capture flags. Package verification checks paths, sizes, file hashes, ZIP inventory, duplicate names, Windows case collisions, and required files. Hashes detect corruption, not authenticity or secrecy. Use only trusted packages. Size limits: 100 MiB per file, 4 GiB total uncompressed, 30,000 files. Excluded paths include Git metadata, runtime/cache directories and common private key/credential filenames. Filename screening is not a secret scanner. Source is the tracked working tree (not a copy of untracked custom code); commit and review custom source before exporting. `IncludeLocalData` explicitly adds saved local managed changes under `_posts`, `assets/media` and tracked profile/access settings, but does not include untracked engineering files. `IncludeDrafts` adds local `_drafts` files; Desk private sessions and Docker runtime are separate. Uncommitted draft media might be under `assets/media`; inspect carefully before any baseline publication. Default export refuses a dirty Git tree. Stop Desk and external editors for a coherent capture; the engine detects common concurrent changes but is not a filesystem snapshot service.

## Offline controller (Windows PowerShell 5.1)

From `R:\9\0E9\kit\SILOHOME\SILO-WORKSPACE`, with Docker Desktop running. Define a shortcut for the current session:

```powershell
function SCtl { & powershell.exe -NoProfile -ExecutionPolicy Bypass -File 'R:\9\0E9\kit\SILOHOME\SILO-WORKSPACE\Control.ps1' @args; if ($LASTEXITCODE -ne 0) { throw 'SILO operation failed' } }
SCtl -Action Stop
SCtl -Action ExportState -Package current.zip
SCtl -Action VerifyState -Package current.zip
SCtl -Action LifecycleStatus
```

The existing versioned Desk image must exist (run Rebuild once after the upgrade, then Stop). The controller uses an isolated, network-disabled Docker container, read-only production bind, dedicated state-folder bind and no Docker socket. All operations except LifecycleStatus and VerifyProduction require local SILO services stopped. Use unique filenames; the engine refuses overwrite. `-Package` accepts a simple filename in `SILO-BACKUPS/Lifecycle`, not an absolute path. `-Destination` is a new simple directory name in that same folder.

```powershell
# Explicit private state including current managed edits and drafts
SCtl -Action ExportState -Package working-private.zip -IncludeLocalData -IncludeDrafts
SCtl -Action VerifyState -Package working-private.zip
# Compare old and new packages
SCtl -Action CompareState -Package current.zip -SecondPackage working-private.zip
# Restore full state to separate new directory
SCtl -Action RestoreState -Package current.zip -Destination recovered
# Restore only profile and website settings from donor over a full base
SCtl -Action RestoreState -Package working-private.zip -BasePackage current.zip -Groups 'profile,website' -Destination selected
# Prepare a baseline excluding specific files (use actual paths, not these examples)
SCtl -Action PrepareBaseline -Package current.zip -Destination baseline -ExcludePaths '_posts/example.md;assets/media/content/example.png'
# Or prepare all wanted state without exclusions
SCtl -Action PrepareBaseline -Package current.zip -Destination baseline-clean
SCtl -Action ReviewBaseline -Destination baseline-clean
SCtl -Action ExposureReview
```

Groups: `source` (including taxonomy, legal metadata and all tracked configuration outside other groups), `published` (`_posts`), `drafts`, `media` (including Space catalog, soundtrack and uploaded theme artwork), `profile`, `website` (`_data/public_access.json`). Selected groups replace the base's corresponding groups completely, not a merge of individual files; missing groups come from optional `BasePackage`. Without a base, required files must be present. Exclusions are exact relative paths, case-sensitive, no wildcards. `PrepareBaseline` always excludes private drafts. To select individual profile fields, edit the isolated `_data/profile.json` after restoration and revalidate. Removing an asset does not rewrite references automatically; fix broken links and review all references. Packages themselves remain unchanged. ReviewBaseline lists staged files and runs source checks, full fixture/regression suite and an actual Jekyll build of staged content. It does not certify secrets are absent or establish publication approval. Do not start a second Desk or host agent on staged files. It builds version-tagged images while production services are stopped; Rebuild from the intended active source afterward.

## Publication withdrawal and media review

Ordinary withdrawal remains through Desk Library or Publication History: prepare deletion/correction, review all affected files, build and inspect release candidate, Execute, verify live URL, feeds/search/graph indexes and any direct asset URL. Hide is not deletion. Unused-media inspection is heuristic (literal path/name references in small text files); dynamic references, drafts, historical data and external copies are not proven absent. Never automatically delete its candidate list. For actual private-data or credential exposure revoke/rotate credentials immediately; follow GitHub's sensitive-data removal procedure where appropriate. History rewriting or repository replacement cannot retrieve external copies.

## Repository replacement — separate manual owner operation

This is not required for installing 1.54.0. Use only when a new history is genuinely desired. Back up the entire current workspace including Git metadata, runtime and necessary settings separately; ensure an independent recovery copy. Export current wanted state, verify, prepare a baseline, review and test it before deletion. The package should not contain unwanted old information; delete/modify the relevant files in staging and check references. Review private evidence and backup retention separately; old archives may contain removed content. Do not destroy records indiscriminately.

After validation, record the old revision and repository settings (branch protection/rulesets, Pages, custom domains, secrets names, integrations, access policies). GitHub service metadata and secrets are not in state packages. Stop all SILO services and external editors. Ensure no `.git` in baseline. Move old local SILO checkout to a uniquely named private backup outside public source; move the reviewed baseline directory into the exact `SILO-WORKSPACE/SILO` location. If a move fails, restore the previous checkout; do not delete the remote. Use the same `Control.ps1` and independent `SILO-records`. Never copy the old `.git` into new baseline. Check and Test the active replacement before remote deletion. Only after independent backups, content review and tests succeed, manually delete the old public SILO repository using its GitHub Settings → Danger Zone. Do not delete SILO-records. Confirm the authenticated account and intended repository are correct. Then run `SetupProduction`; existing setup creates new main, configures GitHub Pages and checks. It is not safe to treat a failed network/auth request as proof that a repository is absent. If setup is interrupted after creation, inspect remote and use ResumeProduction as appropriate; never repeat deletion blindly. Reconfigure external integrations and verify new live revision. Rebuild and inspect Desk. Old runtime may contain sessions/journal tied to old Git revisions; do not assume undo history remains usable. Preserve and inspect runtime separately if necessary. Capture a new milestone if desired, without changing historical evidence manifests. Old forks, cached views, archives, search results and downloads may remain outside your control. This is a new repository history, not guaranteed irreversible erasure.

## فارسی — خلاصه اجرایی

برای تغییر نام پوسته به Identity → Themes & artwork بروید. نام پوسته در هر دو زبان یکسان است و شناسه داخلی آن تغییر نمی‌کند. نام فارسی برند سایلو است. برای مدیریت وضعیت وارد System → Lifecycle & State شوید. بسته خروجی شامل کد و داده‌های فعلی است، اما تاریخچه گیت، کلید خصوصی و محیط اجرایی Docker را شامل نمی‌شود. ابتدا بسته را بررسی کنید. بازیابی فقط در پوشه جدید انجام می‌شود و مخزن اصلی دست‌نخورده باقی می‌ماند. برای بازیابی انتخابی، گروه‌ها و بسته پایه را تعیین کنید. آماده‌سازی مبنای جدید پیش‌نویس خصوصی را کنار می‌گذارد. برای انتشار، بررسی محتوا و تست ضروری است. حذف مخزن راه دور تنها با اقدام دستی مالک انجام می‌شود؛ شواهد خصوصی و پشتیبان‌ها مستقل باقی می‌مانند. حذف از سایت به معنی حذف همه نسخه‌های قبلی در اینترنت نیست.
