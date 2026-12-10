# SILO Space — owner-controlled channel publishing

Space is a public, read-only workspace distinct from Knowledge Hub. No visitor accounts, comments, chat server, live submissions, external processing or new service are introduced. The public route is `/space/`; Terminal supports `open space` and `cd space` when Space is enabled. English and Iranian Persian interface labels are provided. Content is authored in English, Persian or both, and text is displayed as plain text with preserved line breaks (not executable HTML).

## Start here

Open SILO Desk → Space. Four tabs: Compose, Posts, Categories & channels, and Media. The clean release includes six starter categories and fourteen empty channels, not sample posts. Categories and channels are owner-defined, with editable English/Persian names, ordering, visibility and channel format. Channel IDs are stable; rename the visible names without breaking references. A category with channels or a channel with posts cannot be deleted until its contents are moved or removed. Moving or changing the format of a post is subject to the target channel's format restriction.

| Category | Starting channels |
|---|---|
| Perspectives | Statements, Field Notes, Perspectives |
| Engineering | Systems & Architecture, Implementation |
| Security | Security Research, Operations & Resilience |
| Research & Intelligence | Findings, Experiments |
| Strategy & Leadership | Leadership, Consulting |
| Resources | Resources, Curated Collections, References |

## Compose

1. Select New post and a channel. Channels permit a single format or Any; a restricted channel enforces its format during save.
2. Write a title (optional), text/caption, language and comma-separated tags; choose the UTC timestamp. Statements support up to 500 characters of body text and no attachments or link. Text posts support up to 12,000 characters and no attachments or link. Other formats permit an optional caption.
3. For image, video, audio, document, link or mixed posts, upload or select media. Attach up to eight files. Image channels accept images only, video channels video only, audio channels audio only, document channels PDF only, links accept a URL and optional image preview. Mixed allows combinations of text, media and an optional link.
4. Check Pin this post if desired. Prepare local post adds it to the editor's working catalog. It is not yet saved. Click Save locally to persist the catalog. Unsaved Space forms or catalog changes block the Desk Execute action.
5. Open Space preview. Edit or pin/unpin from Posts, then Save locally. Delete a post to remove its catalog entry; unused media remains until explicitly removed in Media. Inspect and remove unused files before building the release.
6. Open Execute. Review the changed `assets/media/space/catalog.json` and media additions/deletions along with every other pending public-source change. Build & validate release, inspect the release preview, check the exact candidate and click Execute approved release, confirming `EXECUTE RELEASE`. The same existing GitHub Quality Gate, protected PR, merge and deployment verification are used.

Space has its own catalog with an optimistic SHA-256 revision check. The local API serializes mutations with a file lock. A stale browser cannot overwrite a more recent catalog; reload after reconciling your unsaved changes. Space saves are not a separate private draft database. Unprepared forms are in browser memory; saved Space posts and uploaded media are public-source candidates, not private records. The existing Knowledge Hub private draft system is unchanged.

## Media

Accepted images: PNG, JPEG, GIF, WebP. Video: MP4, WebM. Audio/voice files: MP3, OGG, WAV, M4A. Documents: PDF. Maximum 20 MiB per file; up to eight attachments per post; 2,000 files and 500 MiB for Space's media library. Existing SILO's aggregate site size budget still applies. Uploads receive unique filename IDs and undergo basic format-header screening, not malware scanning or transcoding. The browser's codec support determines playback; H.264/AAC MP4, WebM and MP3 are generally suitable choices. Voice recordings are uploaded from files; there is no in-browser microphone recorder in this release. Larger videos can be represented by an HTTPS link card. There is no automatic video hosting or streaming backend.

Media uploads immediately enter the local public source; they can be included in Execute even if not attached. Review and remove unused uploads before publishing. Save the catalog before deleting unused media. Do not upload confidential files, unpublished private material or content you lack permission to distribute. Hidden categories/channels and the Space visibility switch affect presentation only. The repository and committed media remain public, including past Git history. Deleting a post is not erasure of Git history.

## Pinned references

Use the References channel under Resources, or any channel allowing link/mixed posts. Enter a SILO-relative path (without `/SILO` prefix) such as `/library/`, `/utilities/#program`, `/2026/12/02/my-publication/` or `/space/#post-...`, or an external HTTPS link. The composer can normalize a copied local preview or canonical SILO URL and offers quick destinations. Optional link title, description and uploaded preview image override defaults. Built-in SILO routes use local metadata and, where available, approved artwork. For published Knowledge Hub posts, the browser matches the path against SILO's existing public search index to obtain title and summary. External cards do not scrape the destination or contact a preview provider; supply their title, description and optional image yourself. The Pinned view automatically includes all pinned visible posts. A reference does not copy the linked publication.

## Visitor experience

Use the channel rail, All activity, Pinned and Bookmarks. Search covers saved public titles, text, tags and reference metadata supplied by the owner; select All activity for global Space search or a channel for scoped search. Type, tag, newest/oldest and feed/gallery filters combine. Posts load in batches of 30. A direct `#post-ID` link selects one visible post; choose Return to all activity to return. Bookmarks are saved in the visitor's browser storage, per site origin, and are not shared across devices. The page has a responsive channel list for mobile, and inherits SILO's Ocean/Mist themes and EN/FA switch. Audio and video controls are native browser media controls, not autoplay.

## Owner configuration

Desk → Website controls Space visibility, optional start/end times, headings, descriptions and custom banner artwork. The built-in Space design is a text-led heading and channel interface; no new photographic banner was bundled. A custom banner can be uploaded if wanted. Save Website settings, then publish through Execute. Optional panel master must also be enabled. Existing saved public settings missing Space receive the default enabled setting at runtime and in Desk; save Website once to persist it.

## Data layout and maintenance

- `assets/media/space/catalog.json`: saved owner posts, categories and channels (public candidate).
- `assets/media/space/<unique-id>.<extension>`: public media.
- `assets/js/space-defaults.json`: empty starter catalog (source-owned). If older installations have no catalog, the public browser uses the starter structure and Desk creates the catalog on Save locally.
- `desk/space_studio.py`, `desk/static/space-studio.js`: local authoring; excluded from generated public website.
- `space.md`, `assets/js/space.js`, `assets/css/space.css`: static visitor workspace.

The existing source/data ownership rules preserve the entire `assets/media` tree during source updates. Content backups include Space catalog and media. Clean-source exports initialize empty Space data, not your actual posts or attachments. Restore an older backup lacking Space data to the default structure. Use existing data-backup procedures and keep backups private.

## Verification and release limits

This v1.40.0-alpha release passed 39 Python Desk regression tests, Space Node filtering/link tests, existing public-runtime, calendar/cube/farm and Connect/Terminal regressions. Offline Chromium exercised actual Desk and public scripts/styles using a fixture with Python Space storage, simulated other APIs and in-memory browser storage; it covered authoring, an uploaded image, pins, references, categories, feed/gallery, filters, bookmark controls, and Persian mobile layout. The fixture did not serve real network media playback. Full Jekyll production rendering, Docker/Windows PowerShell execution, actual media delivery/codecs, GitHub Pages and live deployment remain unverified in this environment. CI includes Space catalog/media validation and a Jekyll integration regression. No fixture media or test posts are included in the release. All previously approved artwork and original legal files are unchanged.
