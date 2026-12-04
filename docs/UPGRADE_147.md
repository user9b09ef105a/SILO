# SILO 1.47.0 — Focused visual refinements

Based on the owner's working SILO upload (1.46.1), including the verified runtime repairs. No backend/publication workflow changes were made.

## Changes

- Knowledge Graph: remove the redundant page heading and summary; keep the existing panel artwork and graph.
- Space: four-tile navigation icon; name, route, channels and content unchanged.
- NEXUS: original six-symbol cube appearance in a perspective-projected galaxy, no puzzle, ideas form, score or target. Drag the cube to rotate; drag the background to travel; Shift-drag the cube to translate. Arrow keys rotate, W/A/S/D pan through the galaxy, Q/E move through depth, and 1–6 energize faces. The lower movement controls work on touch devices. Toggle drift or spin, change galaxy colors, zoom and reset. Animation respects reduced-motion preferences and stops when the tool is deactivated. The scene uses CSS 3D and a Canvas 2D perspective projection, not an external 3D engine.
- Terminal: restore original bilingual heading and intro, with a new built-in terminal banner. Retain the dark-green command theme, original command logic and bounded scrolling window.
- PELAGOS: eight species, new foliage variation, and backward-compatible farm saves. The original four species IDs, prices and growth rates are unchanged.

## Existing installation

1. Finish any in-flight release operation and publish existing reviewed repairs if not already published. Check `git status --short` before replacing source. Source-owned uncommitted changes must be preserved and resolved, not overwritten with a forced update.
2. Stop SILO: `SILO desk-stop -StopPreview`.
3. Create a private backup: `SILO backup-data` and keep an external copy of your working source/runtime data.
4. Extract this archive into a separate directory. Run `SILO apply-source-update -Workspace "R:\SILO-UPDATES\1.47.0\SILO"` (adjust to actual extraction path). This preserves local data-owned files.
5. Run `SILO check`, `SILO test-powershell`, and `git diff --check`.
6. Run `SILO desk -Rebuild`. Inspect Author Preview (port 4000), then use Execute to build/inspect the release candidate (port 4001), approve, and publish. Verify the live revision and release marker.

For a fresh installation see START_HERE.md. The distribution retains the owner's supplied public settings, source and soundtrack; private `.silo` runtime files and backups, Git metadata and caches are excluded. Only publish media you have rights to distribute. The previous host-agent, Docker tag detection, CSRF endpoint and packaging dependency repairs are carried over unchanged.

## Validation

Six Node regression suites, 46 explicitly selected Python regression tests, 14 Ruby SEO assertions, Ruby syntax check and a Chromium fixture exercising the cube/galaxy and farm species selection passed. The full Jekyll site build could not run here because Jekyll is not installed; Windows PowerShell, Docker and live GitHub deployment require validation on the target machine. The old puzzle math helpers remain for compatibility/regression coverage but no puzzle UI is mounted.
