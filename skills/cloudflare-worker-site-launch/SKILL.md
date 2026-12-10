---
name: cloudflare-worker-site-launch
description: Take a finished static site from a preview address to its real domain on Cloudflare Workers with deploys from GitHub Actions, covering the repository and secrets, the custom domain, replacing a registrar parking record, the www and http redirects, and the header and console checks that catch silent launch failures. Use this whenever the user says launch, go live, point the domain, connect the domain, set up automatic deploys or CI for a Cloudflare site, or reports that headers, redirects or scripts behave differently on the real domain than on the preview.
---

# Launching a site on Cloudflare Workers

A site that worked on a preview address can break on its real domain in ways that return a clean
200. This is the order that avoids that, and the checks that prove it.

`assets/deploy.yml` and `assets/wrangler.site.jsonc` are a working pair. `scripts/launch_dns.py`
removes a parking record from the domain root and adds the www redirect through the API.

## Before touching the domain

1. **Production build.** No preview flag: `robots.txt` allows crawling and there is no `noindex`
   header. Have the deploy job refuse a preview build (one `grep` on `robots.txt`).
2. **Look at what the domain serves now** and list its DNS records. Note every mail record so
   nothing mail-related is touched.
3. **Config.** One Worker, static assets with `html_handling: "drop-trailing-slash"`, a custom
   domain route for the root, `workers_dev: false` so the only public address is the domain. If a
   Worker script handles some paths, list them under `run_worker_first`.

## Repository and deploys

- Private repository, the built site committed, a workflow that deploys on push to the main
  branch. Store the API token and account id as repository secrets.
- **Pin the wrangler version in the workflow** to the one you tested by hand. The deploy action's
  default can be much older, and an older version may ignore the `_headers` file for Worker
  assets. Nothing fails; the site just ships without its security headers, its Markdown canonical
  headers and its cache rules.
- Once the workflow exists, never deploy by hand again: the next push would overwrite it.

## The domain

1. Remove the registrar's parking record on the root (usually an `A` record). A custom domain
   cannot be attached while another record holds the name.
2. Deploy. The custom domain route creates the record and certificate.
3. Add one redirect rule: host equals `www.<domain>`, 301 to
   `concat("https://<domain>", http.request.uri.path)`, keep the query string.
4. Turn on "Always use HTTPS". A custom domain does not redirect plain http by itself.
5. Check the zone for features that inject scripts: visitor analytics set to install
   automatically, and email-address obfuscation. With a strict content security policy both are
   blocked and log an error on every page. Either allow them in the policy and say so on the
   privacy page, or switch them off. For analytics, the site record has an auto-install flag and
   an enabled flag; turn off both.

## Checks on the real domain

Fetch without following redirects:

| Request | Expect |
|---|---|
| `/`, a deep page | 200, canonical is the clean address, `index, follow` |
| deep page with trailing slash, with `.html` | one redirect to the clean form |
| unknown path | 404 |
| `/<deep-page>.md` | `text/markdown`, one canonical `Link` header, `noindex, follow` |
| a font file | long `Cache-Control` |
| any page | content security policy and frame headers present |
| `https://www.<domain>/<path>?q=1` | one 301 to the root domain, path and query kept |
| `http://<domain>/<path>` | 301 to https |
| the `workers.dev` address | not serving the site |

Then load every page in a real browser at desktop and phone widths and require zero console
errors and zero failed requests. This is the only check that catches injected scripts.

Compare the first automatic deploy with a hand deploy of the same commit if the headers differ:
that difference is the tool version, not the code.

## After launch

Submit the sitemap to the search consoles, run any forms once on the real domain, and write down
where the deploy secrets live so a rotated token gets updated in both places.
