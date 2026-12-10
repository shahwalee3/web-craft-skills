---
name: site-check-battery
description: Run a repeatable check of every page of a website in a real browser at desktop and phone widths (console errors, failed requests, sideways scrolling, heading count, structured data, frame rate) plus plain HTTP checks of addresses, redirects and headers, and report only what failed. Use this before saying any site or change is finished, after every deploy, when the user asks "is it working", "check the whole site", "test on mobile" or "did the fix work", and whenever a page has animation whose smoothness needs a number.
---

# Site check battery

"It loads" is not a result. This battery turns "the site works" into a short list of things that
were measured, and makes the same measurement repeatable after every change.

## Two layers

**Plain HTTP, no browser** (fast, exact about addresses and headers). Do not follow redirects, or
you will never see them.

- Every page: status 200, title, canonical, robots tag.
- Each page's slash form and `.html` form: one redirect to the clean address.
- An unknown path: 404.
- Text assets (`robots.txt`, `sitemap.xml`, `llms.txt`, Markdown copies): status, content type,
  and for the sitemap the count of addresses against the count of pages.
- Binary assets the page depends on (`.wasm`, fonts, the social image): status and content type.
- Response headers on a deep page, not only the home page.

**Real browser** (the only way to see what a visitor sees). Loop over every page at 1440 by 900
and 390 by 844 and collect:

```js
const info = await page.evaluate(() => ({
  overflow: document.documentElement.scrollWidth > innerWidth,
  h1: document.querySelectorAll('h1').length,
}));
```

along with console errors, page errors and any response with status 400 or above. Print a line
only for a page that fails something, then one summary line per width. A passing run should be
five lines long.

## Things that make results lie

- **Cache.** Disable it for the session before testing a fix, or the old script runs and the fix
  "does nothing".
- **Waiting.** Wait for network idle and then a short pause; animated pages are not ready at load.
- **Local servers.** A simple local file server cannot serve extensionless addresses or apply
  header rules. Test those on a deployed preview.
- **Preview against real domain.** Zone features (injected scripts, redirects, mail scrambling)
  only run on the real domain. Run the browser layer again after launch.
- **Listeners.** Attach console and response listeners per page and remove them after, so one
  page's error is not blamed on the next.

## Measuring animation

Count animation frames over two seconds while the effect is running:

```js
const fps = await page.evaluate(() => new Promise(done => {
  let n = 0; const t0 = performance.now();
  const tick = () => { n++; performance.now() - t0 < 2000 ? requestAnimationFrame(tick) : done(Math.round(n / 2)); };
  requestAnimationFrame(tick);
}));
```

Measure at both widths. Below about 55 on the phone width, fix it before shipping. A hidden or
background tab throttles frames, so the page must be in front.

## Interactions

For each interactive piece, read a value, act, read it again: hover then scroll (is the hover
state gone), submit a form (did the success state appear, what was actually sent), drag a control
(did the number change). Use real pointer movement and wheel scrolling; scripted `scrollTo` skips
the events that cause most bugs.

## Reporting

State what was checked and the count, list failures with the page and the value, and say what was
not checked. Numbers cannot judge whether motion feels right or text reads well: say that those
were not looked at by eye if they were not.
