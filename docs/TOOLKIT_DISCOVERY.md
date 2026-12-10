# SILO Kit Discovery — v1.38.0-alpha

The three additions are static browser programs. They do not require SILOBOT, a public backend, user accounts, API credentials, third-party runtime libraries or new services. Once published, GitHub Pages serves the files. A current browser with Intl calendar and CSS 3D support is recommended. The programs do not assess IQ, EQ or personality; NEXUS is an abstract interactive pattern puzzle, and PELAGOS is a fictional simulation.

## Calendar Explorer: holidays and occasions

1. Open Kit and select a calendar: Gregorian, Solar Hijri or civil Lunar Hijri.
2. Select a region: all, Iran, US federal, England & Wales, or selected world occasions.
3. Browse months or jump to a Gregorian date. The selected day displays equivalent dates in all three calendar systems, bilingual holiday/occasion labels and their categories. Month markers and the scrollable month list distinguish holidays/observed dates, lunar estimates and cultural occasions. Fridays are marked for Iran.
4. Change the site's language to Persian for Persian labels and RTL. Region is separate from language: English is not a single holiday jurisdiction.

### Scope and accuracy

- The Iran catalog includes 10 recurring solar holiday entries, 17 recurring religious holiday entries, Friday weekly rest and selected cultural/national occasions (including Yalda, Chaharshanbe Suri, Saadi, Ferdowsi, Hafez, Khayyam and Teachers' Day).
- A fixed published-date reference snapshot for Iranian year 1405 (March 21, 2026–March 20, 2027) replaces civil estimates of the religious holiday dates for that year. Solar and lunar observances may coincide; the snapshot yields 26 distinct holiday dates, excluding ordinary Fridays. This is a transcribed reference, not a live government feed. The date converter itself continues to show *civil* lunar dates, which can differ from Iranian official reckoning. All other years' religious holidays are estimates.
- US federal and England & Wales regular holiday rules are implemented with normal substitute/observed-date rules. Fixed dates on weekends and substitute dates are both listed, with different labels. Special bank holidays, jurisdiction-specific holidays, inauguration exceptions, ad hoc closures and historical law changes are not represented. England & Wales is not all of the UK. The international occasions are a curated selection, not all UN observances.
- Rules reflect current-era conventions and are not an authoritative historical record. The date-conversion range is 1900–2200; an annual official holiday calendar must be consulted for legal, payroll, travel or time-critical use. No network request is made to holiday websites; the source links are for independent verification.

Reference sources consulted on 2026-12-02:

- US Office of Personnel Management federal holidays and observed-day rules: https://www.opm.gov/policy-data-oversight/pay-leave/federal-holidays/
- GOV.UK regular England and Wales bank holidays and substitutes: https://www.gov.uk/bank-holidays
- Iran's Calendar Center, University of Tehran (official source to verify updates): https://calendar.ut.ac.ir/
- Published-date reference used for 1405 religious holidays: https://calendar.rooy.dad/en/1405 ; cross-check list at https://taghvimshamsi.ir/en/holidays/1405/
- Selected cultural/national occasions: https://taghvimshamsi.ir/en/occasions/1405/ and https://www.persian-calendar.com/en/events/1404

The program implements its own rules and bilingual labels; no third-party library or bulk dataset was bundled.

## NEXUS / 3D Cube — نکسوس / مکعب سه‌بعدی

A single six-face energy cube without face icons or painted artwork, floating in a stylized galaxy with stars and distant ringed planets. Drag the cube to rotate; drag empty space to travel; Shift-drag or touch-hold and drag to translate the cube. Pinch to zoom. Tap a face to change coupled energy illumination. Optional keyboard controls: arrows rotate, W/A/S/D travel, Q/E change depth and 1–6 energize faces. Toolbar controls provide drift, rotation, palette, zoom, reset and sound. No required puzzle, score, timer, Solar System simulation or saved cube progress. The scene uses CSS 3D and Canvas perspective projection, not a physical universe simulation.

## PELAGOS / Ocean Grove — پلاگوس / باغ اقیانوس

Start with eight available plots, 20 credits and 12 freshwater units on a stylized, rotatable floating island. Select a plot in the 3D scene or numbered accessible plot controls. Plant a species, advance days and harvest mature plants. Expand twice (8 → 12 → 16 plots), for 15 credits each. Trees remain planted and regrow after harvest. Species and resource values are game mechanics, not real agricultural recommendations.

| Species | Planting credits | Growth days | Water per growth day | Harvest credits |
|---|---:|---:|---:|---:|
| Mangrove | 3 | 4 | 1 | 8 |
| Coconut | 5 | 5 | 1 | 13 |
| Citrus | 4 | 3 | 2 | 9 |
| Sea lavender | 2 | 2 | 1 | 5 |
| Cypress | 4 | 4 | 1 | 10 |
| Cherry blossom | 5 | 4 | 2 | 12 |
| Olive | 4 | 5 | 1 | 12 |
| Jacaranda | 6 | 5 | 2 | 16 |

Every simulated day waters growing plants in plot order if enough freshwater is available, then adds six units (capacity 24). Desalinate for 2 credits to recover 12 units; collect driftwood once per day for 2 credits, preventing a resource dead end. Harvests earn credits; clearing a plot is confirmed and does not refund its cost. Select **Rotate island** or **Change angle** to explore the scene. Milestones track the first harvest, all species and full island expansion. There are no real-time penalties, purchases or forced waiting. The farm is saved locally, and reset requires confirmation.

## Desk control and publishing

Desk → Website → Kit features has three new independent settings: Holidays & occasions (`occasions`, requires Calendar), NEXUS 3D Cube (`cube`), and PELAGOS Ocean Grove (`farm`). These are separate from the existing Cognition Lab controls. The global optional-sections and Kit switches still apply. New controls default to enabled for clean installations and older valid public settings that do not yet contain those keys. Save locally; author preview reflects the new configuration after rebuild/refresh. Open Execute, review pending source changes, build the release, inspect port 4001 and approve publication. Static visibility settings are not authentication or access-control boundaries.

The original public SILO artwork, homepage, legal files and publishing workflow are preserved. No game progress or private ideas become Git content; the only game-related public configuration is the feature flags. Browser storage is isolated by origin, so the public site, port 4000 and port 4001 have independent progress. Clearing site data or using another browser removes/changes progress. Storage may be unavailable in private browsing; in that case play remains in memory. All source and bundled assets are hosted on the site; a reload without network is not guaranteed because no service worker is installed.

## Updating an existing installation

Do not delete the GitHub repository. Extract the new archive to a separate directory, e.g. `R:\silo-release-137\SILO`. Stop Desk from your existing installation, ensure you have no pending release or unresolved local source changes, back up your content, and run the existing source-only update script from your current SILO directory:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\desk-stop.ps1 -StopPreview
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\backup-data.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\apply-source-update.ps1 -Workspace 'R:\silo-release-137\SILO'
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\check.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\desk.ps1 -Rebuild
```

This generic source-only update preserves data-owned posts, drafts, media, profile and public settings, but replaces source-owned files with the release versions. Back up or reconcile any custom source changes first; do not use `-Force` casually. New feature keys are filled by the public settings reader and runtime fallback; save Website settings once to persist them. Use Desk Execute to publish the update. If the repository was already deleted, follow `docs/START_HERE.md` for a fresh installation instead.

## Tests

The Quality Gate now runs `node scripts/test-toolkit-experiences.js` alongside its previous checks. The original v1.37 Discovery release was tested with 26 Desk unit tests, static runtime regression, 400 generated cube puzzle cases, calendar rules, 1405 dates, and farm lifecycle/resource-state tests. An offline Chromium fixture loaded the actual toolkit scripts/CSS with mock same-origin settings and storage; it exercised advanced cube hints, idea saving/restoration, farming/harvest/expansion, language switching, mobile overflow and disabled-feature behavior. It is not a deployed Jekyll site test. Full Windows PowerShell, Docker startup, Jekyll builds and GitHub deployment still require verification on the target host/CI. CSS 3D uses browser transforms and procedural stylized scenery, not a WebGL photorealistic engine.
