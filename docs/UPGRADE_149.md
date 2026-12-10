# SILO 1.49.0-alpha

## Changes
- Create and Library retain their complete content controls and have direct workflow navigation.
- Space has a dedicated banner/visibility shortcut, separate compose/posts/structure/media tabs, and direct prepare/save/review actions.
- About retains its independent Identity tabs and Professional Profile editor; save and review goes directly to Execute.
- Collaboration has a dedicated navigation entry and focused visibility, artwork, and proposal editor. Questions & Ideas has its own focused correspondence view. These views share the existing public configuration form to retain unsaved edits; saving includes all changes in that form. All release candidates still include every eligible saved public change.
- Questions & Ideas and Kit remove duplicate page headers, retaining their panel banners.
- NEXUS has original abstract cubist face textures, a stylized Sun and all eight planets, destination selection, randomized visual encounters and pointer/touch controls. It is an artistic simulation, not an astronomical model. Drag rotates the cube, shift-drag or touch-hold then drag moves it, background drag travels, pinch zooms. Keyboard controls remain available for accessibility.
- Terminal command entry has an integrated prompt and Enter button.

## Upgrade
Stop Desk, back up data and preserve uncommitted changes. Extract separately, run `SILO apply-source-update -Workspace <extracted SILO>`, then `SILO check`, `SILO test-powershell`, `git diff --check`, and `SILO desk -Rebuild`. Inspect Author Preview and build/review/approve a release through Execute. Existing public URLs, profile data and saved farms are retained. For a fresh repository use docs/START_HERE.md.

## Validation
48 targeted Python regression tests, six JavaScript suites, JavaScript syntax, Jinja template parse, 14 Ruby SEO assertions and archive integrity checked. Full Django/Celery, Jekyll, Windows PowerShell, Docker and live deployment require environment verification. Browser fixture execution was not completed.
