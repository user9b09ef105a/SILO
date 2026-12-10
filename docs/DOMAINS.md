# Domains, hierarchy, and connected knowledge

SILO uses a small set of independent metadata axes instead of a fixed folder taxonomy.

```text
domain        broad long-lived area or namespace
kind          what the entry is
nature        why/how the entry exists
taxonomy_path unlimited hierarchical location
content_id    stable identity
parent_id     structural parent
related_ids   lateral connections
series        ordered sequence
tags          fine-grained labels
```

## Domains are open

A domain is an arbitrary normalized ID such as:

```text
example-domain
software
ai
consulting
food
social
research-lab
```

`_data/taxonomy.yml` is only an optional EN/FA **label registry**. It is not an allowlist.
A new domain, nature, or kind works without editing that file. Add a registry entry only
when you want custom display text or casing.

## Recommended domain hub pattern

For a long-lived area, create one root entry:

```yaml
kind: domain
domain: example-domain
nature: hub
content_id: domain-example-domain-en
taxonomy_path: domains/example-domain
```

Then keep related material beneath it:

```text
domains/example-domain/
├── projects/
├── articles/
├── notes/
├── docs/
├── research/
├── media/
├── tips/
├── learning/
├── versions/
├── reference/
├── logs/
└── any future branch
```

There is no depth limit:

```text
domains/example-domain/projects/platform-x/backend/api/rest/auth/oauth/notes
```

## Create a domain

```powershell
.\scripts\new-domain.ps1 `
  -DomainId example-domain `
  -Title "Example domain" `
  -Summary "Organized home for Example domain-related work and knowledge." `
  -Open `
  -Preview
```

The root is created under `_posts` locally by default. That means it can be previewed
as a real publishable entry but is still not public until the reviewed workflow crosses
the explicit `PUBLISH` boundary.

## Add domain content

```powershell
.\scripts\new-domain-content.ps1 `
  -DomainId example-domain `
  -Section article `
  -Title "Example domain Architecture Notes" `
  -Slug "architecture-notes" `
  -Summary "Working architecture notes." `
  -Open
```

New domain content defaults to `_drafts`.

For a local `_posts` entry:

```powershell
.\scripts\new-domain-content.ps1 `
  -DomainId example-domain `
  -Section project `
  -Title "Platform X" `
  -Slug "platform-x" `
  -Publishable `
  -Open
```

`-Publishable` still means local only. GitHub exposure starts only after `PUBLISH`
inside `review-publish.ps1`.

## Custom sections, kinds, and natures

`Section` is also open. For example:

```powershell
.\scripts\new-domain-content.ps1 `
  -DomainId example-domain `
  -Section field-notes `
  -Type field-note `
  -Nature observation `
  -SubPath "network/edge/session-01" `
  -Title "Edge Session Observation" `
  -Slug "edge-session-observation"
```

That produces a path like:

```text
domains/example-domain/field-notes/network/edge/session-01/edge-session-observation
```

No SILO source change is required.

For complete control over the path beneath the domain, use `-RelativePath`:

```powershell
.\scripts\new-domain-content.ps1 `
  -DomainId example-domain `
  -Section article `
  -Type post `
  -Nature architecture `
  -ParentId example-domain-platform-x-en `
  -RelativePath "projects/platform-x/backend/api/rest/authentication" `
  -Title "Platform X Authentication" `
  -Slug "platform-x-authentication"
```

`RelativePath` overrides the normal `Section/SubPath/Slug` path builder while the
entry still keeps its independent `kind`, `nature`, `parent_id`, tags, and relationships.

## Nested parent relationships

`taxonomy_path` controls navigational hierarchy. `parent_id` controls explicit entry-to-entry
relationships.

For a project under a domain:

```yaml
content_id: example-domain-platform-x-en
parent_id: domain-example-domain-en
taxonomy_path: domains/example-domain/projects/platform-x
```

For an article inside that project:

```yaml
content_id: example-domain-platform-x-api-en
parent_id: example-domain-platform-x-en
taxonomy_path: domains/example-domain/projects/platform-x/backend/api
```

Use both when you want clean navigation **and** a meaningful knowledge graph.

## Inspect a domain

```powershell
.\scripts\domain-status.ps1 -DomainId example-domain
```

List all domain hubs:

```powershell
.\scripts\list-domains.ps1
```

## Domain authoring in Desk

SILO Desk can create a domain hub or any connected domain content without requiring command construction. Choose the **Domain hub** preset or enter an arbitrary `domain`, `kind`, `nature`, `taxonomy_path`, `parent_id` and related metadata in Compose. Presets are convenience only; the taxonomy remains open.
