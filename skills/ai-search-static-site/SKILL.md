---
name: ai-search-static-site
description: Generate a fast static website from one content file with everything search engines and AI assistants read built in, including a Markdown copy of every page, structured data, llms.txt, an AI-open robots.txt, a clean sitemap and honest modified dates. Use this whenever the user wants a portfolio, service or brochure site that should rank on Google and be quoted by ChatGPT, Perplexity, Claude or AI Overviews, mentions SEO, GEO, AEO or "AI search", asks for llms.txt or Markdown mirrors, or wants to add pages to a site built this way. Prefer it over a framework when the site is under a few hundred pages and has no logged-in area.
---

# AI-search-ready static site

One Python file holds every word on the site. One script turns it into flat HTML plus all the
files that crawlers and AI systems look for. No framework, no build server: the output folder is
the site.

`scripts/build_site.py` is a complete working generator from a live site. It imports a
`site_content.py` module (same folder; start from `scripts/site_content.example.py`) that defines `DOMAIN`, `NAME`, `EMAIL`, `CITY`, `COUNTRY`,
`NAV`, `PROFILES`, `SAME_AS`, `AREAS`, `SERVICES`, `WORK` and `PAGES`. Read the script's section
renderer before writing content so the section kinds you use exist. Adapt the HTML shell and the
section kinds to the design; keep the search surfaces as they are.

## What every build must produce

| File | Rule |
|---|---|
| `<page>.html` | Flat files, never `page/index.html`. One `h1`. `<meta name="robots" content="index, follow">`. Canonical is the address without a trailing slash; the home page is the bare domain |
| `<page>.md` | Markdown copy beside each page: `# title`, `> description`, `Canonical page: <url>`, then the body. Linked from the page head with `rel="alternate" type="text/markdown"` |
| JSON-LD | One `@graph` per page: Person or Organization, WebSite, WebPage, BreadcrumbList, plus Service and FAQPage where the page has them. Only mark up what is visible on the page |
| `sitemap.xml` | HTML pages only. No `.md` files, no trailing slashes, real `lastmod` |
| `robots.txt` | `User-agent: *` allow, then each AI crawler named and allowed, the sitemap line and a pointer to `llms.txt` |
| `llms.txt` | Site summary, then every page with a one-line description, then the Markdown copies under `## Docs` |
| `_headers` | One `/*.md` rule: `text/markdown`, `X-Robots-Tag: noindex, follow`, `Link: <https://domain/:splat>; rel="canonical"`, and an override for `/index.md` pointing at the bare domain. Plus security headers and long cache for fonts |
| `404.html` | `noindex` |

## Rules that protect ranking

- **Dates must be true.** Keep a ledger (`page-dates.json`) of each page's content hash. The
  modified date moves only when the hash changes. Rebuilding must not make every page look new;
  search engines discount sites that do that.
- **Write for the question.** Each page opens with a direct two or three sentence answer to the
  query it targets, then detail. Question-style headings with short answers under them are what AI
  systems quote. Use tables for comparisons and numbered steps for processes.
- **Show who is behind it.** A named person, where they are, what they have done, real client
  quotes with their source, links to profiles (`sameAs`). No invented numbers, clients or reviews:
  a claim that cannot be backed gets cut.
- **No internal redirects.** Links are root-relative and extensionless (`/about`, never
  `/about/` or `/about.html`).
- **Never hardcode a preview address** in canonicals, social tags or structured data.
- **Preview builds are closed.** A `--preview` flag writes `Disallow: /` and a `noindex` header so
  a test address never competes with the real one. Make the deploy job refuse a preview build.

## Workflow

1. Research the queries first (what people ask, in which countries). One page per intent.
2. Write the content file. Keep facts in one place so pages cannot disagree.
3. Build, then check: every page has one `h1`, a canonical, a Markdown twin and JSON-LD that
   parses; the sitemap count equals the page count; no `.md` in the sitemap; no trailing slashes.
4. Deploy, then verify on the live address by fetching a deep page, not the home page:
   `/<deep-page>.md` returns `text/markdown` with exactly one canonical `Link` header, the
   slash and `.html` forms redirect to the clean form in one hop, and an unknown path returns 404.

## Common mistakes

- Listing Markdown copies in the sitemap (they are duplicates by design; the header marks them).
- Structured data for reviews or ratings that are not on the page.
- Repeating the `Content-Type` rule for `.md` in two header blocks: headers with the same name are
  joined, which ships a doubled value.
