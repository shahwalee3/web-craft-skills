---
name: design-variants-preview
description: Produce several genuinely different designs for the same page and put them side by side on one private preview address so the owner can compare and choose, then build the real site from the winner. Use this whenever the user asks for options, variations, "a few different looks", "show me more examples", cannot describe what they want until they see it, or is choosing a direction for a homepage, hero or visual effect. Also use it when a round of options has been rejected and a new round is needed without losing the earlier ones.
---

# Design variants on a preview address

People choose faster between things they can open than between descriptions. The job is to make
the options different enough that the choice means something, and cheap enough that throwing
most of them away does not hurt.

## Make the options actually different

Five versions of one layout with different colours is one option. Vary a different axis in each:

- **Structure:** one long story, a grid of work, a single screen, a document.
- **Voice of the type:** large display type, quiet text-first, mono and technical.
- **The signature element:** what the visitor remembers (a particle field, a fluid simulation, a
  photograph, nothing moving at all).
- **Density:** sparse and slow against compact and scannable.

Write one sentence per option saying what it is betting on. If two sentences sound alike, replace
one of the options. Use the real name, real services and real proof in every option; placeholder
text makes all of them look the same.

## Layout on disk and on the address

```
public/
  index.html        chooser page: one card per option, grouped by round
  shared/           scripts and styles used by more than one option
  v1/ v2/ ...       one folder per option, each a complete page
```

- One preview Worker serves the folder. Send `X-Robots-Tag: noindex` on everything and a
  `robots.txt` that disallows all, so experiments never appear in search.
- The chooser page says in one line what each option is and links to it. Add a new block per
  round with the date.
- When several options share an engine or script, generate them from one small build script and a
  table of differences, so a fix to the shared part reaches all of them.

## Rules that keep the comparison honest

- **Never edit an option after showing it.** The owner will come back and compare. A new idea is
  a new folder with a new number, even if it is a small change.
- **Keep rejected rounds.** They are the record of what was tried, and owners often return to an
  early one.
- **Same checks for every option:** loads without errors, works at phone width, holds its frame
  rate. An option that only looks good on the machine it was built on is not an option.
- **Report in the owner's terms:** the link, what is different, anything that is weaker (slower on
  phones, harder to read). Recommend one and say why.

## After the choice

Build the real site in a separate folder with its own deploy. Take the chosen option's ideas, not
its files: an experiment has shortcuts a production site should not inherit. Leave the preview
address running, since the options double as a public record of range, and link to it from the
portfolio if the owner wants.
