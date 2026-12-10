# SILO 1.46.0-alpha — Space, NEXUS, Klaus and release review

Preserve your existing Git repository and private data. Stop Desk and preview, create a private backup, extract this source separately, run `SILO apply-source-update -Workspace "<extracted SILO folder>"`, then `SILO check`, `SILO test-powershell`, and `SILO desk -Rebuild`. Review and publish through Execute, not a fresh GitHub setup. Keep a separate backup of custom source and private runtime. The legacy `migrate-signal-defaults` command remains optional for untouched factory channel catalogs; never delete existing channels or posts to rename the workspace.

## Configure
- Website → Names: English and Persian display names for supported public sections and programs. Empty restores factory names. Stable URLs, IDs, taxonomy and command aliases remain unchanged. Space is the default `/space/` label. Channel/category names remain in Space Studio; identity, banner and form labels retain their own editors.
- Website → Klaus: Klaus enabled by default unless explicitly disabled. Save and review. Klaus is an extractive browser search over published indexable articles, eligible Space entries and enabled public navigation, not a generative model. Index limits: 2,000 posts, 1,000 Space entries, 6,000 characters per body; answers may be incomplete. No external AI or private vault access.
- NEXUS: single coupled-energy cube. Drag to orbit, tap faces or use accessible face controls; free exploration and optional pattern challenges; select complexity/ring, undo, randomize, reset view. No text on cube faces.
- Terminal: existing read-only command engine, full-window green console.

## Settings-only release
Save the actual settings first (Website/Identity/Space). Website also offers Save & review release. Open Execute, refresh, Build & validate release, inspect the candidate preview and exact changes, tick approval, Execute approved release, type `EXECUTE RELEASE`, verify the deployed revision. No article title is required. A blank article cannot queue article preview/publish tasks. Unsaved private article sessions are saved separately. A verified candidate must match current public source; changes require a new build. If the host agent is offline run `SILO desk`, inspect `SILO desk-logs`, then refresh. Never bypass review, branch protection, or checks. Live environment tests remain required.
