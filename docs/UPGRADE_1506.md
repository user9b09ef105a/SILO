# SILO 1.50.6-alpha — Local recovery and minimal identity

This source-only refinement preserves the existing SILO public workspaces, approved Space artwork, licensing, publication infrastructure and owner-data format.

## Out of the Box

The dedicated owner signature keeps the independent expandable portrait, optional real name, username, ocean-green owner badge, Multidisciplinary headline, Straight to the point contact section, and approved closing quote with attribution. Existing contact and visibility controls remain. The three former statement/code lines are removed from the public template, SEO description, fresh defaults and Desk form. Old profile keys are accepted for data compatibility but ignored by the public template, so a preserved older profile cannot bring these lines back.

## Local recovery

Use the new header controls **Discard editor edits** and **Local changes** before Execute. See [LOCAL_CHANGES.md](LOCAL_CHANGES.md) for scope, limits, retention, private backups, conflict handling and the distinction from Publication History.

## Install or upgrade

- Fresh: follow [START_HERE.md](START_HERE.md), including the full Docker Jekyll integration before creating the remote.
- Existing repository: if initial setup stopped after a GitHub API timeout, check the exact Quality workflow, complete setup with `-Resume` on clean synchronized main, then upgrade. Do not recreate the repository. Stop Desk, preserve owner data and the private runtime volume, extract the new archive separately and use `scripts/apply-source-update.ps1 -Workspace <path>`. Keep custom profile/contacts/media. Run source checks and full integration, then `scripts/desk.ps1 -Rebuild` (required; the existing versioned image tag is intentionally unchanged). Review the update via Execute.
- Test local recovery on harmless settings or a private draft: save, open Local changes, inspect affected paths, undo, verify local preview; then make another save, select it, discard and verify the restored state. Test an overlapping later change and confirm the older undo is blocked. Confirm the live site and Git HEAD do not change until an approved publication.

The previous Git initial-setup whitespace failure in `scripts/test-site-build.rb` has also been corrected. The included Quality workflow executes the recovery unit tests and the updated static-site regression assertions. Full Windows, Docker, Jekyll and interactive browser integration still require runtime verification.
