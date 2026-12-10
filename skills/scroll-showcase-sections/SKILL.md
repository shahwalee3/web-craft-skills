---
name: scroll-showcase-sections
description: Design a long page where every section behaves differently as the reader scrolls (chapters that recolour the page, pinned counting numbers, stacking step cards, a sideways gallery, a working terminal, a paragraph that lights up word by word) instead of a stack of look-alike panels. Use this whenever the user says the page looks traditional, templated, generic or "AI-made", wants a portfolio or landing page that impresses more the further people scroll, asks for unique section or card animations, or wants scroll effects built with GSAP ScrollTrigger and Lenis.
---

# Scroll showcase sections

A page reads as templated when every section is the same shape: heading, paragraph, three cards,
fade up. The fix is not more animation. It is giving each section its own mechanic, chosen because
it suits what that section says, and keeping everything between them quiet.

## Pick the mechanic from the content

| The section is... | Give it... | Why it fits |
|---|---|---|
| A list of things you do or tools you use | Full-height chapters: one idea per screen, each sets the page colour and a large word | Each item gets attention; the colour change marks progress |
| Proof in numbers | A pinned panel where figures count up while the reader scrolls through it | Numbers are worth a pause; pinning creates one |
| A process | Sticky cards that stack, the earlier ones dimming | The order is the message |
| Many projects | A track that moves sideways while the page is pinned | Browsing, not reading |
| Something technical you built | A live control: a slider, a switch, a terminal that answers | Showing beats claiming |
| One important paragraph | Words that light up as it crosses the screen | Slows the reader down exactly once |
| Who owns what, or how parts connect | A diagram whose lines draw as it enters | Structure is easier seen than read |
| Questions | One question per screen with the answer under it | Matches how people ask |

Use each mechanic once. Two pinned sections in a row feel like the page is stuck. Follow a heavy
section with a plain one.

## Build rules

- **Libraries:** GSAP with ScrollTrigger (pin, scrub), SplitText for per-word and per-line work,
  Lenis for smooth scrolling. Tell ScrollTrigger about Lenis (`lenis.on('scroll', ScrollTrigger.update)`
  and drive Lenis from GSAP's ticker) or pinned sections drift.
- **Reveal with `fromTo`, never `from`.** A `from` tween created while the element is mid-way
  through another state can end at opacity 0 and leave content invisible. State the end values.
- **Sideways galleries on wide screens only.** Wrap them in `gsap.matchMedia('(min-width: 900px)')`
  and let phones scroll the items vertically. Decide the highlighted item inside the tween's own
  `onUpdate`, not from a separate trigger.
- **Sticky stacks:** work out which card is on top from each card's live position on screen. A
  trigger attached to a sticky element measures the wrong place once it sticks. Dim with
  brightness, not opacity, so cards do not show through each other.
- **One owner for shared state.** If sections change a page colour, a background word or a counter,
  store the value on the section and let one function apply it only for the active section.
- **Hover effects must close on scroll.** See the `motion-bug-hunt` skill.
- **Everything works without motion.** With `prefers-reduced-motion`, show final states and skip
  pins. With JavaScript off, the content is still all there in order.
- **Search engines read the plain HTML.** Never put words only in a canvas or build them in
  script. The effect decorates text that already exists.

## Removing the generated look

Cut these on sight: a small all-caps label above every heading, the same rounded card with the same
shadow everywhere, one accent word in every headline, an arrow on every link, numbered markers on
things that are not a sequence, fade-and-slide on every block, and three-item lists that exist
because three feels complete. Replace vague claims with the specific fact or delete them.

## Check it like a visitor

Scroll the whole page slowly and then fast, at 1440 wide and 390 wide. For each section confirm
that it enters, does its one thing, and releases the page. Then scroll back up: reversed pins are
where most breakage hides. No sideways scrollbar at any point.
