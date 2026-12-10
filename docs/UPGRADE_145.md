# SILO 1.45.0-alpha — Signal and interaction edition

## Existing installations (do not recreate the repository)

Extract the complete archive to a separate directory, e.g. `R:\SILO-UPDATES\1.45.0\SILO`. Use the existing installation's PowerShell SILO helper, pointing to your existing working repository. Check `git status` and preserve any custom source changes separately. Do not force the source update. Confirm no release is pending.

```powershell
Set-Location 'R:\2026\12\2\SILO'
git status
SILO desk-stop -StopPreview
SILO backup-data
SILO apply-source-update -Workspace 'R:\SILO-UPDATES\1.45.0\SILO'
SILO migrate-signal-defaults
SILO check
SILO test-powershell
SILO desk -Rebuild
```

Run the commands individually and stop on error. Keep your backups private and outside the public source tree. The migration replaces only the untouched, empty 1.44 factory Space catalog. Existing customized catalogs or posts are retained; reorganize these manually in Desk → Signal → Categories & channels. The route `/space/` and stable post IDs remain unchanged. The source update preserves designated data-owned files but replaces source-owned files; retain a separate copy of custom source and private runtime/volumes.

Open http://127.0.0.1:8787/ and http://127.0.0.1:4000/SILO/. Website → Forms provides independent Proposal and Questions & Ideas templates. Add/remove/reorder fields; edit IDs, bilingual labels, required flags, character limits and select choices. Save locally. Website → Audio offers icon selection and the existing soundtrack controls. Verify actual playback and the frequency visualization in your browser. Review the full-width green terminal, Signal, both forms, NEXUS and ARCHIVE 86 on desktop/mobile and in Persian.

Open Execute, review all eligible changes, build and validate the release, inspect http://127.0.0.1:4001/SILO/, approve the exact candidate and enter `EXECUTE RELEASE`. Verify GitHub Quality and Pages runs, and compare the live release marker with local/remote main. No fresh setup-github is needed for an already configured repository. Verify protection using the raw `gh api repos/OWNER/REPO/rulesets` response. Do not bypass checks.

## Changes

- Collaboration uses an image-only header; Terminal has no introductory marketing copy and uses a full-width green-on-dark console. Collaboration uses a handshake, Questions & Ideas a question mark, and Signal a pulse-like icon.
- Signal uses professional topic-oriented factory categories; media formats remain optional. Existing links remain valid.
- Correspondence forms have independent, validated bilingual field schemas. Input remains browser-side; the visitor explicitly copies, exports or opens a contact method. No new public submission server, account system or database is introduced.
- NEXUS has a real six-face twist-puzzle state, animated face turns, orbit, scramble, undo, reset and free play. ARCHIVE 86 adds four selectable fictional scenarios and a simulated command console. These are local games, not access to a real computer.
- Audio icon options and a Web Audio frequency analyser are added. Visualization reflects actual decoded audio where browser playback and audio context are supported. Browser autoplay restrictions still apply.
- The prior UTF-8 BOM, SEO homepage path and GitHub ruleset inspection repairs are retained.

## Security and legal boundaries

Desk remains a loopback-only single-owner application; do not expose it directly to the Internet or untrusted local users. Django debug mode is disabled; the runtime secret is derived from installation-specific secret material or generated securely when unavailable. The loopback origin gate, CSRF, private/public publication boundaries, validation and protected PR workflow are retained; response hardening is added. Form labels and choices are rendered as text and validated before save. A hidden panel or noindex is not a confidentiality control. Public Git history and media can persist after deletion. Do not upload secrets, personal data without authorization, malware, or files without distribution rights. Basic file screening is not antivirus scanning. Review dependencies and hosting permissions regularly.

The existing PolyForm Noncommercial license and notices remain unchanged. A personal portfolio and knowledge site must remain within GitHub Pages usage limits; do not use Pages for a site primarily facilitating commercial transactions, e-commerce or commercial SaaS. Do not use the contact forms to collect payment, passwords or sensitive information. Review applicable privacy obligations when receiving correspondence or adding third-party services. Legal references: https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits ; https://docs.github.com/en/pages/getting-started-with-github-pages/securing-your-github-pages-site-with-https ; https://polyformproject.org/licenses/noncommercial/1.0.0/ . This is a scoped engineering review, not certification or legal advice. No guarantee of absence of vulnerabilities, dependency risks or legal concerns is made.

## Verification

Local Python unit regressions, JavaScript logic regressions, Ruby SEO-rule tests, and an offline Chromium fixture exercising the new forms, cube, retro console and terminal were used in development. Full Jekyll production integration, live GitHub deployment, native Windows PowerShell, Docker startup and actual audio playback are not validated by these local tests. Run the existing Quality Gate and local release preview before publishing. The version remains alpha.
