---
name: worker-contact-form
description: Add a contact or enquiry form to a static site with its own backend on a Cloudflare Worker, which stores every message in a D1 database first and then emails the owner and the visitor, with spam handled by a honeypot, a rate limit and a no-links rule instead of a CAPTCHA. Use this whenever the user wants a contact form, quote form or lead form on a Cloudflare-hosted site, wants to stop using a third-party form service, asks why form emails are not arriving, or needs form spam reduced without annoying real visitors.
---

# Contact form on a Cloudflare Worker

The principle is capture first: a real person's message is saved before anything else can fail.
Email is a notification on top of the saved row, never the only copy.

`assets/` holds a working set from a live site: `worker.js` (serves the static site and handles
`POST /api/lead`), `form.js` (the page side) and `schema.sql`. Replace the placeholder domain,
addresses and database id.

## Order of work in the handler

The order is the design. Each step exists because of a specific way forms get abused or break.

1. **Method and origin.** Only `POST`, only from the site's own origin. Browsers send `Origin` on
   form posts; scripts usually do not.
2. **Size cap** (about 16 KB) before parsing.
3. **Honeypot, before any validation.** A hidden field real people never see. If it has a value,
   return the normal success response and store nothing. Checking it first means a bot learns
   nothing from validation errors.
4. **Rate limit** per visitor per hour, keyed on a one-way hash of the network address so the
   address itself is not stored.
5. **Clean and clamp.** Trim, strip control characters, cut each field to its limit. Reject only
   what makes a reply impossible: no usable email, or an empty message. Do not reject for length
   or format quirks; clamp instead. Name the field in every rejection.
6. **Hold messages containing links.** Store them with status `held`, send no email, return the
   same success. Nearly all form spam carries a link; nearly no first enquiry needs one.
7. **Insert the row.** From here the message is safe.
8. **Daily ceiling on emails** so a flood cannot run up a bill. Storing never stops.
9. **Send two emails after responding** (`ctx.waitUntil`): one to the owner with every field and
   `Reply-To` set to the visitor, one confirmation to the visitor. Record the result on the row
   (`sent`, `notify_failed`, `confirm_failed`).

## The page side

- Run the same link check in the browser and say why the message cannot be sent, so an honest
  visitor can fix it. The pattern must be identical on both sides.
- Always send the honeypot as an empty string from script. Browser autofill sometimes fills hidden
  fields, which would silently discard real people.
- Give the request a 30 second ceiling. On failure keep everything the visitor typed and show an
  email address they can use instead.
- On success replace the form with a confirmation and move focus to it.
- Link the privacy page next to the button, and make sure that page says what is stored and where.

## Email setup

Send from a real, watched address on the site's own domain through the Worker's `send_email`
binding. The domain needs its sending records in place and the owner address must be able to
receive. Put the business name in the From name. Keep the template plain: it has to render in
every mail client.

## Test before calling it live

Run all of these against the deployed address, not a local server:

| Test | Expect |
|---|---|
| Real submission in a browser | Success panel; row stored with status `sent` |
| Owner email and visitor confirmation | Both arrive (check the inbox, not the log) |
| `POST` with no `Origin` | 403 |
| `GET` | 405 |
| Oversized body | 413 |
| Honeypot filled | 200 with the normal body, no row |
| Bad email, empty message | 400 naming the field |
| Link in the message, typed in the browser | Message shown, no request sent |
| Link in the message, posted directly | 200, row stored as `held`, no email |
| Over-long values planted in fields | Stored clamped, still sent |

Then repeat the browser submission on the real domain after launch: zone settings can differ from
a preview address.
