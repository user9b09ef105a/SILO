# Publication History

Open Desk → History. The ledger reads the last fetched `origin/main` first-parent history. Select a release and file to inspect its before/after, current main and working copy; select individual changed configuration fields or Space records where offered. Export a manifest from the release controls. Deployment receipts distinguish verified live releases from merged or unverified commits.

Use the current editor for updates. Reversal, restoration and removal prepare local changes only; newer edits or uncommitted changes can block an action. A whole-release reversal is limited to eligible managed data changes. Recovery backups are stored privately under `.silo`. Review every resulting change in Execute, build the exact candidate, inspect port 4001 and approve `EXECUTE RELEASE`. Never bypass the protected PR.

Removing a file or record from a new release is not historical erasure. Old Git commits, forks, caches and downloads may remain accessible. Shared attachment checks are conservative and cannot prove absence of all external references. Do not publish private data. Preserve your Git repository and private receipts when upgrading.
