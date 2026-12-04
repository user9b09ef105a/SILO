# SILO SEO and discoverability

SILO uses a custom GitHub Actions Jekyll build. The SEO generator runs at build time; it requires no new runtime service.

## Owner controls

- Desk → Identity → Brand & appearance: SEO homepage title, English/Persian site descriptions, social sharing card, Google verification token and Bing verification token. Enter the token value only, not a whole HTML tag. Empty fields use the existing defaults or omit verification.
- Desk → Create → Details → Advanced: optional SEO title, SEO description, permalink and robots directives. The normal title, summary and excerpt remain the fallback. Use `noindex,follow` to exclude a public post from the sitemap and request that search engines not index it. Do not use this as access control.
- For actual English/Persian translations, create distinct published posts with the same translation key and correct language fields. The existing hreflang relationships link these posts. Shared UI language switching does not create independent translated URLs.
- Space: give posts meaningful titles, text, captions or reference descriptions. Stable `/space/entry/<id>/` pages are generated from visible channels, with native media and escaped text. The main Space page includes a collapsible HTML publication index. Media-only entries without descriptive text are excluded from the sitemap and marked noindex until descriptive content is added. Existing hash links remain usable.
- Scheduled workspaces are conservatively excluded from the sitemap; no static Space entries are generated when Space is disabled or scheduled. A new build is needed for sitemap changes. Hidden source data is still public in a public Git repository.

## Publication checks

Execute invokes the existing full-site regression and local pre-publish build; the latter now checks actual sitemap targets, canonical URLs, titles, descriptions, JSON-LD parsing and noindex conflicts. GitHub Pages repeats the audit with its real deployment base path before uploading the Pages artifact. `scripts/test-seo-rules.rb` tests visibility, links and JSON escaping; the Jekyll fixture checks static entry generation and hidden channels. These checks are technical safeguards, not an SEO score or ranking guarantee.

## Register search engines

1. Publish the release with Execute.
2. Open https://search.google.com/search-console/ and add the URL-prefix property `https://user9b09ef105a.github.io/SILO/`.
3. Choose HTML-tag verification; copy only its content value into Desk. Publish and verify. Bing Webmaster Tools (https://www.bing.com/webmasters/) supports a similar verification flow.
4. Submit `https://user9b09ef105a.github.io/SILO/sitemap.xml` after deployment. Inspect representative URLs and use the indexing reports.

The GitHub project is hosted below `/SILO/`. A robots.txt placed inside that project is not the origin-root robots.txt, so SILO does not pretend to control root-level crawler directives. Use sitemap submission and page-level robots metadata instead. A custom domain is optional; if migrating, configure Pages first, then verify the new canonical origin and submit its sitemap. Existing URLs should remain stable wherever possible.

Search engines choose whether to index and rank pages, and may rewrite snippets. Avoid keyword stuffing, fabricated schema, duplicate thin pages and private content. Use original useful content, clear headings, descriptive summaries, meaningful media alt text and relevant internal links. No analytics or tracking scripts are added.
