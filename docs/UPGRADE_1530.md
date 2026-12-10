# SILO 1.53.0 — Heritage Forest

Source baseline: the supplied SILO 1.52.8-alpha archive. The repository owner, founder notice, current profile, media, content, original brand artwork, public access settings, Docker architecture, source ownership, publication boundary and private workspace separation remain in place. The archive excludes `.silo` runtime credentials and caches. No Git history is included. This is a complete source distribution, not a patch. No remote or local machine was changed by preparing it.

## Changes

- FDEIV manifesto: Identity → Brand & Appearance. Edit the acronym, bilingual wording, bilingual closing, bilingual optional note and visibility. Clear removes a line, Use original restores the built-in default. Save locally, inspect homepage in Author Preview, then Execute. Default Persian note is empty as requested. The original hero artwork and other sections are preserved.
- Heritage Forest is the third theme in public site and Desk. Ocean and Mist remain available; each origin stores its own selection. The original artwork and garden scene colors are intentionally preserved. `assets/css/heritage-forest.v1.json` is the palette and rendering configuration; `assets/css/heritage-forest.v1.css` is the standalone base CSS. Scoped component overrides adapt legacy hard-coded cool colors. The maintainer generator `scripts/generate-heritage-theme.py` requires tinycss2 only when regenerating component overrides; normal site build and Desk use do not require it. Color distribution and lighting targets are design guidance, not measured page-pixel quotas.
- VERDANT / Island Garden replaces PELAGOS as its display name. Eight original layered botanical SVG sprites use crossed planes, with growth and rotation. Existing simulation rules, storage key, plot state, species and gameplay are retained. The renderer is lightweight stylized 3D, not a photorealistic engine. Rename under Website → Names.
- Kit → Calendar explorer → select a date → Prayer times. Tehran is the initial location and Tehran the initial method. Select another city or custom latitude/longitude and IANA time zone, plus calculation method and Asr shadow factor. Times are local astronomical estimates, not official religious rulings. Fajr, sunrise, Dhuhr, Asr, sunset, Maghrib, Isha and religious midnight appear for the selected date. No external API or geolocation, choices stored in the browser. Methods use Tehran (17.7° Fajr, 4.5° Maghrib, 14° Isha estimate), MWL (18°/17°), ISNA (15°/15°). Midnight uses sunset to next Fajr for Tehran and sunset to next sunrise otherwise. High-latitude unavailable events are displayed as —; no high-latitude convention is assumed. Verify with a local authority before observance. Method reference: https://praytimes.org/docs/manual-v2 and https://praytimes.org/calculation.

## Clean installation with an existing repository

The approved production slug in this source is `user9b09ef105a/SILO`. Do not change the owner or migrate to an organization implicitly. The old remote's deletion is irreversible for many metadata and collaboration purposes. Git history, releases, issues, stars, PRs, repository settings and secrets may be lost; a Git bundle alone does not capture all of those. Back up or export anything you want to retain first. Prefer preserving the remote if its history matters.

1. In Windows PowerShell, stop old SILO from its existing folder with `powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\desk-stop.ps1 -StopPreview`. Close IDE/terminal processes using the folder. Do not remove unrelated Docker containers or volumes.
2. Save an external private backup of the old working tree including any unpublished changes and runtime data you need. `git bundle create <outside-path>.bundle --all` in the old Git repo preserves committed refs. Verify the bundle with `git bundle verify <outside-path>.bundle`. Also consider separately exporting remote metadata and release assets. Keep credentials and private archives out of the public tree. The supplied source contained a local agent token; do not reuse it.
3. Extract this release into a new staging folder outside the old repository. Inspect it, run the checks and the Docker integration test in START_HERE.md before deleting the old remote. This protects your recovery path if a test fails. The ZIP includes a top-level SILO folder.
4. After stopping old containers, archive or move the old local SILO directory outside the workspace (do not mix .git or .silo into the new installation). Place the new SILO directory at `R:\9\0E9\kit\SILOHOME\SILO-WORKSPACE\SILO`. Leave sibling SILO-dev, SILO-records and Control.ps1 unchanged. Those sibling repositories may need a separately reviewed sync/rebase after a fresh production history is created; do not force-push them.
5. Only after backup and validation, if you still want a fresh remote, delete exactly `user9b09ef105a/SILO` in GitHub Settings → General → Danger Zone. Check authenticated identity and verify the remote is gone. A network failure is not proof of deletion. Then run the existing setup script in START_HERE.md. Do not run setup against an unrelated repo.
6. Launch Desk and verify source checks, Quality Gate, Pages workflow, public live revision and a test save/preview/review before day-to-day use.

## روزمره

- بیانیه: Desk → Identity → Brand & Appearance؛ ذخیره، پیش‌نمایش، سپس Execute.
- پوسته: Ocean / Mist / Heritage Forest؛ انتخاب در مرورگر ذخیره می‌شود.
- باغ: Kit → VERDANT / Island Garden؛ پیشرفت بازی در مرورگر حفظ می‌شود.
- اوقات شرعی: Kit → Calendar explorer؛ انتخاب روز، شهر و روش محاسبه. نتایج تقریبی‌اند و باید با مرجع محلی تطبیق داده شوند.

## Validation boundary

The archive was prepared and tested in a Linux environment. JavaScript and Python unit/regression suites and Ruby foundation/SEO tests were run. Full Windows PowerShell 5.1, Docker/Jekyll integration, GitHub Pages deployment, and actual Desk operation on the target machine require the included preflight and Quality workflow; no claim of successful live deployment is made.

> Historical release instructions only. For the current two-repository workspace see [1.53.1](UPGRADE_1531.md).
