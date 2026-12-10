# Local recovery — undo and discard

## Two different controls

- **Discard editor edits** reloads the latest saved values in the active editor. It discards unsaved form inputs, not saved source files. Create autosaves after a short delay, so an already autosaved private edit is recovered using Local changes. Native text undo (Ctrl+Z) remains available for ordinary input fields.
- **Local changes** opens the private save journal from any Desk workspace. Each record shows the local action, time and affected paths. Select **Undo save** to reverse one recorded save. Select several records and **Discard selected saves** to reverse them together, newest first. Confirm the exact selection before applying. Use the affected-file list to inspect its scope.

## Covered actions

Identity and appearance (including Out of the Box and About), Website and correspondence settings, Space catalog and media, audio, private Create workspace autosaves, private attachment changes/removal, prepared posts, private saved drafts, post/draft deletion, and local changes prepared through Publication History. File additions, replacements and removals are captured, including managed media. The journal stores bytes of repository files; private session JSON is restored semantically with a fresh update timestamp and without transient preview metadata. No-op saves do not create a record.

The journal starts with saves made after installing this release. It does not reconstruct already existing unrecorded local changes, directly edited files, external PowerShell imports or old releases. It does not provide unlimited keystroke history, redo, or Git history rewriting. A form's entire saved transaction is the undo unit; a single field inside a save is not a separate undo record. For older published data, use Publication History instead.

## Conflict and publication safeguards

- Undo never stages, commits, pushes, resets, force-pushes or rewrites Git. Unrelated source edits and local saves affecting different files are not reverted.
- The current Git HEAD, last fetched origin/main, branch and origin identity must match the record. A changed Git revision disables the record; this is intentional even if the change is unrelated. Published content is maintained via Publication History and a new approved release.
- The exact affected file contents must match the expected post-save bytes (or normalized session state). A later change to the same file blocks an older undo. Undo newer overlapping saves first, or select those saves together. Staged affected files and detected shared public/private media references also block undo.
- The whole selected set is simulated and checked before any file is changed. The restored state and rollback blobs are checked before application. Ordinary failed restores roll back already-applied writes; an interrupted or incomplete recovery retains a private recovery record for manual inspection. This is not a crash-proof filesystem transaction across multiple files.
- A cross-process lock serializes journaled Desk writes, restore actions and host operation enqueue/claim. Public saves/undo refuse a queued or active host operation. The UI also blocks undo while an editor/task is active or contains unsaved work. Use one Desk editing tab; finish queued tasks before recovery. Do not edit the same files directly or run external Git/publication commands concurrently.
- Undo invalidates the current reviewed release in Desk; refresh the author preview and build a new release candidate before approving. Nothing becomes public until Execute succeeds.

## Retention and backup

The latest 100 completed save records are retained; interrupted recovery records are kept for manual inspection. The journal deduplicates file blobs by SHA-256. Current safety limits are 64 MiB per scanned file, 20,000 files per checkpoint/reference scan and 2 GiB of blob storage. Large datasets can make a checkpoint expensive or exceed these limits. Use smaller scoped changes, preserve a separate backup and inspect the private journal if a storage error occurs. A save whose after-checkpoint cannot be completed may already have changed local files; its before-checkpoint is retained as an interrupted record. Do not retry blindly.

Docker stores the journal at `/desk-data/local-changes/` in the existing persistent `silo-desk-runtime-v2` volume, not in public source. Keep that volume and its backups private. `SILO backup-data` covers owner data, not this entire runtime volume or the journal. Stop Desk and preserve the volume for complete recovery; do not use `docker compose down -v`. Inspect the actual Compose volume name before making a private backup. A new clean source ZIP intentionally has no journal or private sessions.

If a record is marked interrupted/recovery-required, stop active editors and back up the runtime volume and working source. The JSON record under `local-changes/records/` lists before/after hashes; matching files under `local-changes/blobs/` are the saved bytes. Inspect with a trusted local administrator before restoring files manually. Do not delete the journal as an automatic repair.

Media-reference checks are conservative text matching, not a proof of every possible external or dynamically constructed link. Hiding or removing content does not erase public Git history, caches, forks or downloads.
