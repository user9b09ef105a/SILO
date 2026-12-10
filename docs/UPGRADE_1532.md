# SILO 1.53.2 — Theme Artwork Studio

An incremental source upgrade from 1.53.1. Do not initialize a new repository, recreate records, reset the Desk runtime, or overwrite live `_data/profile.json`, `_data/public_access.json`, posts, drafts or media. Existing profile data acquires new theme fields only when saved in Desk.

## Owner workflow / روند مدیریت

1. Open Desk → Identity → Themes & artwork (or Website → Themes & artwork).
2. Select default visitor theme. Existing visitors' browser choice takes precedence.
3. Choose Ocean, Mist or Heritage Forest. Each has 15 individually managed artwork slots and two master visibility controls.
4. For each slot: Theme matched / inherited, Original shared artwork, Custom artwork (upload PNG/JPEG/WebP/GIF or use an existing local public asset path / HTTP(S) URL), Hide, or Remove theme reference. Hide preserves the saved custom reference; Remove clears the reference and hides the slot. Neither deletes shared assets or old public Git history.
5. Save locally. Open saved Author Preview in each theme. The preview links temporarily select the requested theme on the loopback host; the public theme selector still works normally.
6. Execute → review all pending changes → Build & validate → inspect Release Preview in all three themes → approve and publish. Verify GitHub Pages.

در Desk وارد بخش Identity و سپس Themes & artwork شوید. پوسته پیش‌فرض را مشخص کنید، سپس برای هر پوسته تصویر مستقل انتخاب کنید. Hide تصویر را پنهان و مرجع را حفظ می‌کند؛ Remove مرجع همان پوسته را پاک می‌کند. ابتدا ذخیره محلی، سپس پیش‌نمایش، بررسی و انتشار از Execute انجام شود. برای انتشار نیازی به ساخت دوباره مخزن یا تغییر شواهد قبلی نیست.

## Scope and precedence

Theme-specific artwork covers homepage, navigation logos, About header/avatar/README cover, Out of the Box portrait, Knowledge Hub, Klaus banner and avatar, Collaboration, Questions & Ideas, Knowledge Graph, Space, Terminal, and Kit. Optional panel/section visibility and existing Website global banner-hide settings remain authoritative. Theme-level visibility and slot policy then apply. Shared art edits remain meaningful for inherited slots; theme overrides win for custom slots if the section is enabled. Published post/README/Space imagery has a separate per-theme display switch; it is never automatically recolored or replaced. The canonical brand artwork viewer, favicon, global SEO/social card, document files, and game graphics remain independent (not theme-specific). Theme hide/remove is not access control. Existing public URLs and history may still reveal prior assets. For actual removal of an unused uploaded file, review all references and make a deliberate source/data deletion in a separate reviewed release; do not delete the original brand files.

Ocean built-in assets remain byte-for-byte unchanged. Mist and Heritage Forest include 32 derived WebP assets (16 each). SVG terminal and Klaus artwork use a scoped tone filter. The forest treatment is a deterministic color grade of original compositions, not a new artwork redesign. Custom uploads are displayed without automatic tinting. The original theme palette definitions are unchanged.

## Data and publishing

Settings are saved via the existing authenticated profile API to `_data/profile.json`; uploads go under `assets/media/profile/` with content-hashed filenames. Both are managed data paths included in the existing data backup. No new database, service, repository or records schema is introduced. One source commit/PR for the upgrade, followed by ordinary Desk publication for chosen settings, is the recommended path.

## Verification

Run `Control.ps1 -Action Check` and `Control.ps1 -Action Test` from the workspace. The supplied upgrade also updates the controller's test image selection to read the installed version, keeping it compatible with later versions. The existing private evidence baseline remains 1.53.1, as historical evidence. After a successful 1.53.2 deployment, optionally capture a new milestone with `CaptureRelease -ArchiveSource`, review, unstage only if the existing records script requires it, then `PublishRecords` and `VerifyRecords`. Do not replace the baseline manifest or its source archive.

Local verification in the packaging environment: JavaScript regression tests and 85 Python tests passed; Ruby foundation and SEO checks passed. Full Jekyll rendering, Windows PowerShell, Docker and browser acceptance remain host checks. Do not merge until those tests pass.
