# SILO Kit & Audio — v1.38.0-alpha

Kit (کیت) replaces the public name Toolkit. Existing `/utilities/` URLs and internal configuration keys remain unchanged. The site-wide Soundscape player is independent of Kit visibility. The owner can manage tracks in Desk → Website → Audio. It stores them in `assets/media/soundtrack/`, which is public data, included in backups and preserved by normal source upgrades.

## Add music

1. Open Desk → Website → Audio.
2. Select an MP3 and click Add MP3. Confirm that you have permission to publish the recording and composition.
3. Repeat for up to five tracks, no more than 20 MiB each. Names are normalized to lowercase ASCII slugs; duplicates are refused. Remove a track before replacing it with the same name. The playlist follows alphabetical filename order; prefix tracks with `01-`, `02-`, etc. to set order.
4. Local saves are immediate, but no Git commit or publication is made. Refresh the author preview (allow the Jekyll watcher to regenerate the layout). Click the music-note icon and press Play.
5. Open Execute, review added/deleted MP3 files, build and review the release, then Execute approved release with `EXECUTE RELEASE`.

Alternatively copy MP3 files directly into `assets/media/soundtrack/` using lowercase filenames containing only a-z, digits, hyphens and underscores; the same five-file and 20 MiB limits apply. Keep no private or unlicensed files there. Source checks enforce limits; Desk screens file signatures but does not decode or malware-scan audio. GitHub Pages serves the files publicly; visitors can retrieve them directly. Removing a track from the current site does not remove copies from Git history or caches.

## Visitor experience

The small audio icon opens the player on any public page, including home, articles and Kit. Music is off by default. Previous/next, direct selection, play/pause and a volume slider are provided. The playlist cycles back to the first track after the last; a single track repeats. Volume, track, position and playback preference persist in local browser storage, separately per site origin/base path. A normal Jekyll page navigation reloads the document: music resumes at its saved position if autoplay is allowed, otherwise the visitor must press Play again. This is not a continuous uninterrupted cross-page audio stream. Mobile browsers may override programmatic volume controls; device volume remains available.

The player works without MP3 files: it still offers optional independent game sounds and volume. No bundled music or third-party recordings are supplied. Game sound is initially off; users can enable it from the audio panel or open the panel using the Sound button in Cognition Lab, NEXUS and PELAGOS. Original Web Audio synthesis provides signal tile tones, cube movement, completion chimes, idea feedback, planting, water and harvest sounds. These are stylized procedural effects, not recorded ocean or studio sound libraries. Effects are bounded and event-driven, not persistent background sound, and no effect is emitted when the page is hidden. No external API or account is required.

## Install or upgrade

For an existing v1.37 installation, stop Desk and previews, back up content and source, extract this release separately, then run `scripts/apply-source-update.ps1 -Workspace <extracted SILO root>` from the current repository. Review any independently customized source first. The data-owned `assets/media` directory is retained; the Audio UI creates the soundtrack subdirectory if needed. Run `scripts/check.ps1` and `scripts/desk.ps1 -Rebuild`. Publish through Execute. Do not delete the GitHub repository.

For a fresh install see `START_HERE.md`. Keep the `.silo` runtime private. No music tracks are shipped because none were provided.
