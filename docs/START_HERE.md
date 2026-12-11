# SILO v1.54.1 — Standalone implementation

Production is `user9b09ef105a/SILO`. Development uses Git branches or an optional local worktree, not a separate development repository. Desk remains production-only. Keep private records in a separate repository. See [1.54.1 notes](UPGRADE_1541.md).

Run `ruby scripts/test-foundation.rb` inside the preview container before deployment.

## Fresh installation

Only SILO is needed. Stop any previous installation using its original stop command (for an old combined workspace, `powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\platform.ps1 -Action StopAll`). Inspect `docker ps` and resolve old SILO port conflicts. Do not remove unrelated containers or volumes. Archive the old workspace and private runtime securely if you may need its content. Do not copy its .git or runtime into the new installation.

Extract the clean ZIP to a new directory, for example `R:\9\0E9\kit\SILOHOME\SILO-WORKSPACE\SILO`. Start Docker Desktop. In Windows PowerShell:

```powershell
Set-Location 'R:\9\0E9\kit\SILOHOME\SILO-WORKSPACE\SILO'
git --version
gh auth status
docker version
docker compose version
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\check.ps1
```

Before creating the remote repository, run the full rendered-site test in Docker (no local Git repository required):

```powershell
New-Item -ItemType Directory -Path .\.silo -Force | Out-Null
$compose = @('compose','-p','silo-publishing','-f','compose.preview.yml')
& docker @compose build preview
if ($LASTEXITCODE -ne 0) { throw 'Preview image build failed.' }
& docker @compose run --rm --no-deps preview bundle exec ruby /workspace/scripts/test-site-build.rb
if ($LASTEXITCODE -ne 0) { throw 'Static site integration test failed; do not create the remote yet.' }
```

Expect `SILO site integration regression passed`. This checks the actual Jekyll-rendered pages, not only syntax.

Check that the parent folder is not a Git repository and that the intended remote is absent (`gh repo view user9b09ef105a/SILO`). A network/authentication error is not proof of deletion. Never overwrite an existing remote. Inspect public source before creation; all nonignored staged files and Git history are public.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\setup-github.ps1 -Owner user9b09ef105a -Repo SILO -Visibility public
```

The script initializes Git, commits source, creates the repository, enables Pages, waits for Quality and attempts the protected-main ruleset. If it stops after repository creation, do not repeat creation: inspect `gh run list --repo user9b09ef105a/SILO` and `gh run view RUN_ID --log-failed --repo user9b09ef105a/SILO`. Repair on a branch/PR, merge after checks, then return to clean local main and run the same setup command with `-Resume`. Resume checks the existing remote, waits for the current main Quality run, verifies or configures protection and requests Pages deployment. It never pushes source or recreates the repository. Verify Settings > Pages > GitHub Actions. Check `curl.exe -I https://user9b09ef105a.github.io/SILO/` and `gh api repos/user9b09ef105a/SILO/rulesets`.

## Start Desk

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\desk.ps1 -Rebuild
```

Subsequent starts omit `-Rebuild`. Local Desk uses containerized Django and internal task services. No host Python, Ruby or Node installation is necessary. Desk is local-only, not a public server.

- Desk: http://127.0.0.1:8787/
- Author preview: http://127.0.0.1:4000/SILO/
- Release preview: http://127.0.0.1:4001/SILO/ (after preflight)
- Public: https://user9b09ef105a.github.io/SILO/

## Daily use

Use **Discard editor edits** in the Desk header to reload the latest saved form values. **Local changes** lets you undo a recorded save or discard multiple selected saves, before publishing. See [LOCAL_CHANGES.md](LOCAL_CHANGES.md) for private recovery retention, conflict checks, supported actions and backups.

Overview leads to Create, Library, Space, Website, Identity, Execute and Publication History. See [PUBLICATION_HISTORY.md](PUBLICATION_HISTORY.md) for per-release changes, restoration, removal and privacy boundaries. Create a workspace, enter title, language, domain, nature, kind and tags, compose Markdown, attach images/audio/video/documents as needed and save. Use the content preview. Prepare the content as a local post (execute-to-post) rather than leaving it as a private draft. Open Execute, review the pending public files, enter a commit message, build and validate the release, inspect port 4001 and confirm `EXECUTE RELEASE`. The host agent creates a protected PR, waits for checks, merges and verifies the deployed revision and Git tree. Failed checks leave the publication incomplete; inspect logs instead of bypassing protection. Changes after preview require rebuilding. All saved Git-visible changes are included, not just the selected post.

Website controls Graph, Kit, Collaboration, Questions & Ideas, Space and Terminal visibility and artwork. Identity edits public profile, shared contact methods, independent About header, README, CV and branding. See [CONNECT_TERMINAL.md](CONNECT_TERMINAL.md) for forms and commands. Save locally, then use the same Execute flow. No live audience settings exist. Graph and Kit run in the browser; published settings are presentation controls, not security boundaries. Source snapshot equivalence is verified; clocks, dependencies and browser behavior can differ from production.

## Maintenance

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\desk-logs.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\check.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\backup-data.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\desk-stop.ps1 -StopPreview
```

Use `scripts/sync-public-source.ps1` only with clean local main to fast-forward remote changes. Backups and private runtime must stay private. Old combined-installation configuration schemas are not compatible wholesale; selectively import reviewed public content and media rather than restoring old engine configuration. Do not delete the repository for updates. Use reviewed Git changes and backups.

Local validation of this release is not a certification of Windows/Docker or GitHub deployment; the included CI runs the full site tests.

## Out of the Box

The ocean-green owner signature action opens `/out-of-the-box/`. Configure its independent portrait and identity in Identity → Out of the Box, and shared contact channels in Identity → Personal. The badge is owner branding, not external verification. See [UPGRADE_1504.md](UPGRADE_1504.md).

## Owner workflow

In Desk, use the labeled workspaces, including Collaboration and History. Create is split into Details, Write, Attachments, Organize. Use Prepare local post to make content eligible for publication, or save as a private draft. Identity groups personal information, README/portfolio, media/CV/links and brand/appearance; Website keeps optional panel and Kit controls. The Library links to Topics, Domains, Projects and Archive.

Execute now shows pending additions, modifications and deletions relative to last fetched main; untracked source is listed by name before build. The built candidate's own Git diff includes new file contents and deletions; patches are bounded to 64 KB and file lists to 500 records. Inspect full local Git output for larger releases. Select Build & validate release, open the independent preview (or Preview inside Desk, including viewport-width controls), review the candidate files and check the approval checkbox. Click Execute approved release and type `EXECUTE RELEASE`. The preview serves its own Git tree marker. The queued approval includes the reviewed tree and base commit; the host checks both against the receipt and current source. A changed candidate or remote main requires a new review. Advanced PR controls are optional.

Publication record shows the last merge receipt and whether the live revision was verified; it does not claim that a merged but unverified deployment is live. It compares the pre-publication main to the merged commit, and provides links to the latest 12 locally fetched main commits. Receipts stay in `.silo/desk`, not Git. Old releases from before this feature have no receipt; the latest fetched main change list is labeled as such. GitHub commits remain the authoritative historical record. The standard LICENSE is unchanged; the current distribution NOTICE uses SILO; the third-party inventory has been cleaned of retired engine entries; the generated site contains plain-text notice files but no `/legal/` page or About/footer legal navigation. This is not a legal compliance audit.

The embedded preview sets viewport width, not an actual device emulator. Public rendering still requires production build verification. All authoring and publishing remain local/GitHub-only.

## Clean source

No sample posts, starter packs, or retired brand presets ship with this release. `scripts/defaults/` contains only operational factory configuration for clean exports and missing-settings recovery; scripts are excluded from Jekyll output. Test fixtures are generated in disposable directories. If you already have a working remote, do not delete it: retain your Git history and review a source update on a branch. This fresh archive is not an in-place migration of custom assets.

## Kit Discovery

See [Kit Discovery](TOOLKIT_DISCOVERY.md) for calendar explorer, prayer times, 3D NEXUS 3D Cube, VERDANT / Island Garden, local progress and source-only upgrade instructions.

See [Audio guide](AUDIO.md) for site-wide music and game sounds.

## Space Studio

Use Desk → Space for short statements, media, channel-based publishing and pinned references. Create categories/channels, prepare local posts, save the catalog, inspect the Space preview and use Execute. See [SPACE.md](SPACE.md) for all formats, controls, upload limits, link previews and the public-data boundary.

## Space & ARCHIVE 86 (introduced in earlier releases)

Space now uses a connected channel rail, central content feed and contextual pinned-reference panel on wide screens. On small screens open Channels to switch views; the rail collapses after selection. Existing catalog, media, filters, bookmarks, channel controls and Desk authoring are unchanged. The new Kit experience ARCHIVE 86 is a fictional CSS 3D vintage workstation adventure: rotate the computer, inspect the case, recover a disk with power off, boot, read the archive and solve a binary-code puzzle. Sound uses the existing SILO Soundscape controls; progress is local to the browser. Enable or hide it in Desk > Website > Kit features, then publish through Execute. Older configurations default to enabled. This is a lightweight stylized short adventure, not a hardware emulator or a photorealistic 3D engine.

To upgrade an existing installation, extract this archive separately, stop Desk and previews, back up data, then run `scripts/apply-source-update.ps1 -Workspace <path-to-extracted-SILO>` from the working repository. Review any custom source before updating. Run source checks and rebuild Desk. Publish through Execute. No repository recreation is necessary.

## Final release safeguards

- The index guard blocks ignored files, private runtime and draft paths, key files, symlinks and nested repositories even if manually staged. It is not a scanner for arbitrary secrets in otherwise public files. Inspect the complete candidate before publishing.
- Content edits validate and stage new media before replacing an existing entry; prior text and managed attachments are copied to private recovery snapshots. Stale edits and duplicate content IDs are rejected. Do not edit the same file directly in another editor while a Desk write is active. Git commits remain the recovery source for published content. Unused media may remain after a draft promotion or a changed content ID; review it manually rather than deleting shared assets automatically.
- Stop and rebuild request cooperative shutdown of the identified host agent, rather than killing an active publication. If the agent is busy, inspect the operation and retry once it exits. Finish editor tasks and save before stopping Docker.
- Initial setup supports `-Resume`. For a previous setup that stopped after creating the remote, fix the failure, merge the repair, synchronize local main, ensure it is clean, and run:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\setup-github.ps1 -Owner user9b09ef105a -Repo SILO -Visibility public -Resume
```

If the existing ruleset is customized, review it in GitHub Settings; require the Quality check and up-to-date branches, prohibit direct pushes and configure scope and bypass actors appropriately. Resume will not overwrite a customized named ruleset.

## Backups and license

`backup-data.ps1` is a data pack, not a complete runtime backup. It covers the declared data-owned paths, but not every in-progress editor session, private attachment or container volume. Save or prepare important work first. For full owner recovery, stop Desk and securely retain the local working source, `.git`, `.silo`, private preview attachments and the `silo-publishing_silo-desk-runtime-v2` Docker volume (inspect the actual volume name first). Never publish these private backups or use `docker compose down -v` to stop Desk.

The original SILO work retains PolyForm Noncommercial 1.0.0, copyright 2026 and the original founder notice. It is source-available under noncommercial terms, not OSI-approved open source. Prior Apache-2.0 grants are not revoked by this release. Third-party dependencies retain their own licenses. The public website includes LICENSE, NOTICE and THIRD_PARTY_NOTICES.md as plain files, without a separate Legal page. Review any third-party media rights before publication. This is a source consistency check, not legal certification.

## Daily operating reference

| Task | Desk workflow |
|---|---|
| New article or mixed-media post | Create → Details → Write → Media → Organize → Prepare local post |
| Edit/remove publication | Library → select entry → edit or confirmed delete |
| Short statements and media channels | Space → Compose / Posts / Channels / Media → Save locally |
| Change banners, features, soundtrack | Website → relevant section → Save locally |
| Change identity, contacts, About and CV | Identity → relevant section → Save locally |
| Discard unsaved form edits | Desk header → Discard editor edits |
| Undo or discard saved local changes | Desk header → Local changes |
| Inspect local work | Author Preview (4000) |
| Publish all saved public changes | Execute → Build & validate → Release Preview (4001) → approve → Execute approved release |
| Inspect result | Execute publication record, History and public website |
| Manage historical publication | History → select release and change → prepare local update, reversal or removal → Execute |
| Update source from remote | System / Sync published source, clean local main only |

A successful reviewed release verifies the source tree served by the release preview, the merged commit's tree, and the public deployment's revision/tree marker. This does not promise byte-identical rendered HTML between builds: dependency resolution, build timestamps, browsers, and live/local settings may differ. If a merge succeeds but deployment verification fails, inspect the recorded merge and Actions before trying anything again. Do not create another repository or blindly repeat the merge.

See [v1.45 upgrade and operation](UPGRADE_145.md).

## Out of the Box

Desk → Identity → Out of the Box: configure the independent portrait, optional real name, username, badge, navigation visibility, headline and contact heading. Contact identifiers are shared with Personal. Upload a portrait or enter a validated asset URL; clear the field to remove the portrait from the next rendered page. Hidden data and old images can remain in public Git history. Do not enter private names or images unless you intend to publish them.

The two old signature statements and technical code no longer appear, including when a legacy profile contains them. See [UPGRADE_1506.md](UPGRADE_1506.md) for the simplified identity and local recovery.
