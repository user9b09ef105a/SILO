# SILO correspondence and terminal — 1.46.0

See [Upgrade guide](UPGRADE_145.md) for the independent Desk → Website → Forms schemas and the image-only Collaboration header and full-width Terminal. Earlier configuration details follow; custom form schemas supersede the old fixed form fields.

# SILO v1.39.0 — Terminal & Connect Edition

## Configure contact information

Open local SILO Desk → Identity → Personal. Enter a public email address (Gmail supported), a public Telegram username such as `your_username` (no token, phone or numeric Telegram account ID), and a Discord username and/or approved Discord profile or invite URL. All are optional and left blank in the clean source. The Telegram field accepts a leading @, normalized on save. Discord accepts a username and optional profile/invite URL; if only a username is supplied the link opens the Discord app, not a direct private-message conversation. Use Copy Discord to copy the username.

Each shared contact has a visibility selector. `hide` suppresses its shared cards and terminal contact result; it is not confidentiality. Values in the public Git repository, earlier Git history, or any separate social links/README remain public. Clear the value to remove it from the next public revision. Never enter private credentials. An old generic Discord or Telegram social link should be moved into the dedicated contact fields for use across all three pages.

Identity → Media, CV & links contains About header banner and About header visibility. Upload PNG, JPG, GIF or WebP; a wide 4:1 image works best. The independent avatar and existing README cover are unchanged. Clearing the header path removes its display. Header visibility can be hidden without deleting the source file. Save locally; use Author Preview to inspect.

Website → panel visibility controls Collaboration, Questions & Ideas, Terminal independently, as well as Graph and Kit. Optional panel master must be enabled. Existing schedules remain presentation controls. The previously approved Collaboration and Questions & Ideas banners are included and replaceable. Terminal has no default photographic banner; you can upload artwork in Website. No server, Telegram bot, public API, account or inbox is added.

## Collaboration and Questions & Ideas

- `/cooperate/`: structured proposals, project scope, category, organization, timeline, references and reply contact.
- `/requests/`: questions, ideas, personal/professional guidance, mentorship, problem solving, research and feedback.
- Required subject and details. Other fields optional. The forms do not store typed content, send it to a backend, or claim delivery.
- Download Markdown produces editable UTF-8 text. Download PDF creates a real multipage A4 PDF locally (not a browser print dialog). It uses raster page images to preserve Persian shaping without shipping third-party PDF libraries or fonts. Text is not selectable in the PDF; use Markdown for accessibility or editing. Browser fonts determine the exact appearance. The export is bounded to 30 pages and 10,000 detail characters.
- Copy text; open a configured email draft through `mailto:` (the visitor's default mail handler). For lengthy messages, copy or attach the exported file manually. Telegram and Discord contact cards open the configured service; the visitor must send their document themselves. No automatic attachment or delivery is claimed.
- Personal guidance is correspondence, not an emergency service. Do not enter highly sensitive information on shared devices. The form does not retain drafts across page reloads.

## Terminal

Open `/terminal/` from the side navigation, mobile menu or directly. Green-on-dark interface with keyboard navigation, safe clickable links, no operating-system access, no private workspace, and no server execution. Command history lives in memory for the current page. Tab completes commands/destinations; arrow keys recall commands; Ctrl+L clears output. Terminal effects share the site-wide sound-effect setting. UI guidance supports English and Persian; commands remain English.

| Command | Behavior |
|---|---|
| `help` | Command reference |
| `ls`, `tree` | List currently visible workspaces and links |
| `cd knowledge` | Set virtual working directory and display a navigation link |
| `pwd` | Show virtual path |
| `open kit` | Display link to the enabled Kit |
| `search architecture`, `find network` | Search public index titles, summaries, metadata, tags and content IDs |
| `cat content-id`, `cat slug` | Read text of an unambiguously matched published article, up to 18,000 characters, with link to complete article |
| `open content-id` | Link to unambiguously matched published article |
| `topics`, `domains` | List published metadata and links to filtered Library |
| `projects`, `archive` | List public publications and workspace links |
| `contact` | Configured, visible shared contact cards |
| `about`, `kit` | Show workspace links and enabled Kit keys |
| `date`, `cal` | Local time/date and Gregorian, Persian, civil Islamic dates |
| `history`, `clear` | Session command history and clear output |
| `whoami`, `status` | Read-only visitor/session information |

Search uses the existing generated `search.json` (metadata and summaries; not full-text body indexing). Up to 20,000 catalog records are considered, 30 search results displayed per command, and 100 history entries retained per session. Standard and custom public post permalinks work if valid and not within reserved/private namespaces. Article content is obtained only by fetching a URL from the published catalog, with same-origin checks, no redirects and an article layout check. There are no arbitrary commands, URLs, credentials, real filesystem or network shells. The contact links intentionally open third-party communication services only when selected by the visitor.

## Upgrade from v1.38

Extract the new source separately. Stop Desk and preview, back up content and media, and apply source update from existing SILO:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\desk-stop.ps1 -StopPreview
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\backup-data.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\apply-source-update.ps1 -Workspace "R:\silo-release-139\SILO"
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\check.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\desk.ps1 -Rebuild
```

This retains data-owned posts, drafts, media, profile, public settings and Git history. Back up customized source separately; source-owned directories are replaced. Older public settings missing the three features receive default enabled entries in Desk and in the browser runtime. Save Website settings to persist the new controls. Review before publishing. Desk image tags are kept consistent across worker, beat and web services; the current release supersedes this historical version.

Use Execute → review → build release preview → inspect port 4001 → Execute approved release → type `EXECUTE RELEASE`. See START_HERE.md and PUBLISHING.md. Do not delete the existing repository. If it is already deleted, follow fresh installation in START_HERE.md.

## Verification

31 Desk unit tests passed (including the new shared contact/header and old-settings migration cases). Static runtime, Toolkit and Connect/Terminal Node regressions passed. An offline Chromium fixture using actual scripts and styles, simulated static responses and a fixed fixture origin exercised PDF/Markdown downloads, Persian RTL, mobile, contact results, search, article retrieval, command completion/history, and hidden feature behavior. `pdfinfo` verified multipage output and a rendered Persian page was inspected. Full Jekyll build, Windows PowerShell, Docker and live GitHub deployment remain to be verified; the source includes updated Jekyll integration tests. No fake contact values, PDFs, screenshots or fixture content are packaged in production content directories.

In v1.40, `open space` and `cd space` provide navigation to the new Space workspace when enabled. The Terminal search index remains focused on Knowledge Hub publications.

## Klaus
Website → Klaus enables or disables source-backed local search in Questions & Ideas. No remote AI inference, private vault access, or stored chat history. See [the upgrade guide](UPGRADE_146.md).
