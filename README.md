# SILO

**Knowledge · Insight · Execution**

[SILO](assets/brand/silo-brand-master.png) is an independent brand identity established, developed and used by [user9](https://github.com/user9b09ef105a).

This repository contains a knowledge and publishing platform operating under the SILO brand. It combines a private, Docker-based owner workspace with a bilingual English/Persian static Jekyll site, Git-backed version history and reviewed GitHub Pages deployment.

Current release: **1.54.0** · [Implementation guide](docs/START_HERE.md) · [Publication history](docs/PUBLICATION_HISTORY.md) · [License](LICENSE) · [SILO9 brand assets and preview](docs/UPGRADE_1515.md) · [Minimal homepage](docs/UPGRADE_1516.md) · [Heritage Forest release](docs/UPGRADE_1530.md) · [1.54.0 lifecycle release](docs/UPGRADE_1540.md)

## Platform

| Workspace | Purpose |
| --- | --- |
| Knowledge Hub | Articles, research, documentation, projects, domains, topics, archives and connected knowledge |
| Space | Owner-curated categories, channels, statements, media and pinned references |
| Out of the Box | Minimal personal identity and direct public contact |
| About | Identity, README, CV, social links and configurable Professional Profile |
| Collaboration | Configurable professional correspondence and proposals |
| Questions & Ideas | Configurable questions and correspondence, with Klaus workspace switch |
| Klaus | Browser-local retrieval of published SILO knowledge, not a hosted LLM |
| Kit | Calendar, NEXUS energy cube, VERDANT / Island Garden, ARCHIVE 86 and local discovery programs |
| Terminal | Read-only browser command interface for public knowledge and navigation |
| Desk | Local authoring, content management, settings, undo/discard, release review, history and maintenance |

## Implementation

Windows PowerShell 5.1, Docker Desktop, Git and authenticated GitHub CLI are required. Python, Ruby and supporting runtime services are containerized; no host language runtime installation is needed.

For a **fresh** installation, extract the archive to a clean directory, verify the intended remote is absent and run the complete Docker-based static-site test before creating the public repository. See [START_HERE](docs/START_HERE.md) for the exact commands, runtime directory initialization and setup recovery. If a repository already exists, preserve its history and follow the source-update procedure instead.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\check.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\test-powershell.ps1
# After the full integration test and GitHub setup:
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\desk.ps1 -Rebuild
```

| Endpoint | URL |
| --- | --- |
| Desk (private) | http://127.0.0.1:8787/ |
| Author Preview | http://127.0.0.1:4000/SILO/ |
| Release Preview | http://127.0.0.1:4001/SILO/ (after candidate build) |
| Public SILO | https://user9b09ef105a.github.io/SILO/ |

## Publishing lifecycle

Create or edit content and settings in Desk, save locally, inspect Author Preview, then open Execute. Review all pending Git-visible changes, build and validate the release, inspect the exact Release Preview and explicitly approve with `EXECUTE RELEASE`. The host agent uses a protected pull request, required checks and live revision verification. Settings-only changes do not require a post title. See [Publishing](docs/PUBLISHING.md).

Desk → **Local changes** records local saves privately and supports undo or discarding selected saves without publishing. **Discard editor edits** reloads the latest saved values. Undo is conflict-checked and limited to the recorded local Git revision; use Publication History for published changes. See [Local recovery](docs/LOCAL_CHANGES.md).

History reads the last fetched `origin/main` first-parent commit history and distinguishes deployment receipts from unverified commits. Inspect releases and changes, prepare updates or supported reversals/removals, then publish through Execute. Removing content from the current site does not erase historical Git commits, forks, caches or downloads. Preserve `.git` and private receipts when upgrading.

## Documentation

- [Start here / implementation and maintenance](docs/START_HERE.md)
- [Publication History](docs/PUBLICATION_HISTORY.md)
- [Space](docs/SPACE.md), [Domains](docs/DOMAINS.md), [SEO](docs/SEO.md)
- [Professional Profile](docs/UPGRADE_148.md), [Focused studios](docs/UPGRADE_149.md)
- [Kit](docs/TOOLKIT_DISCOVERY.md), [Audio](docs/AUDIO.md), [Connect and Terminal](docs/CONNECT_TERMINAL.md)
- [Final release notes](docs/UPGRADE_1506.md), [Local recovery](docs/LOCAL_CHANGES.md)

## Public and private boundaries

Desk is local-only; SILO has no public visitor account system or write API. Public settings control presentation, not authentication. Private drafts, credentials, recovery backups and runtime receipts must remain outside public Git content. All staged public files and public Git history are visible. See the implementation guide for backup and recovery. Confirm rights to any media before publication.

## License and attribution

Original SILO software is source-available under the [PolyForm Noncommercial License 1.0.0](LICENSE) (`PolyForm-Noncommercial-1.0.0`), subject to rights held by the licensor; it is not OSI-approved open source. Commercial use outside the grant requires separate authorization. Certain institutions are expressly permitted under the license regardless of funding. Prior Apache-2.0 grants remain valid where applicable. Third-party dependencies and media retain their own terms.

Copyright 2026 user9b09ef105a (original SILO work). See [NOTICE](NOTICE), [licensing and ownership](licensing/README.md), [third-party notices](THIRD_PARTY_NOTICES.md) and [contribution terms](CONTRIBUTING.md).
