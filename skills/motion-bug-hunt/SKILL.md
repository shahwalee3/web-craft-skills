---
name: motion-bug-hunt
description: Find and fix bugs in animated web pages by reproducing each one in a real browser before and after the fix. Covers hover previews, tooltips and cursor labels that stay on screen after scrolling, content left invisible by reveal animations, sticky and pinned sections that overlap or highlight the wrong item, and frame-rate drops. Use this whenever the user reports that something "doesn't disappear", "stays stuck", "is invisible", "jumps", "lags" or "breaks when I scroll", or asks for a bug hunt on a page that uses GSAP, ScrollTrigger, Lenis, canvas or WebAssembly effects.
---

# Motion bug hunt

Animation bugs are state bugs: something was turned on and the event that should turn it off never
arrived. They rarely show in a screenshot, so the method matters more than the fix.

## Method

1. **Find.** List every effect that has an "on" state: hover previews, cursor labels, magnetic
   buttons, open menus, pinned sections, playing loops.
2. **Challenge each finding.** For each, ask which event turns it off, and name a way a visitor
   can leave without firing it. Scrolling with the wheel while the pointer stays still is the
   classic one: no `mouseleave` fires, because the pointer never moved.
3. **Reproduce.** Drive a real browser: move the pointer onto the element, read the computed style
   to confirm the effect is on, scroll with the wheel, read it again. A bug you have not reproduced
   is a guess.
4. **Fix the class, not the instance.** If one hover effect leaks, they all do.
5. **Re-run the same script.** The number that was wrong must now be right.

## Fixes that recur

**Hover effects that survive a scroll.** Keep a registry: every effect that turns something on
registers a function that turns it off. One scroll listener calls them all.

```js
const open = new Set();
const hover = (el, on, off) => {
  el.addEventListener('pointerenter', () => { on(); open.add(off); });
  el.addEventListener('pointerleave', () => { off(); open.delete(off); });
};
addEventListener('scroll', () => { open.forEach(f => f()); open.clear(); }, { passive: true });
```

**Content that stays invisible.** A reveal written with `gsap.from` reads the element's current
state as its end state. If that state was already opacity 0, it animates from 0 to 0. Use
`gsap.fromTo` with explicit end values.

**A floating preview in the wrong place.** `position: fixed` is relative to the nearest ancestor
with a transform, filter or backdrop blur, not the window. Move the floating element out of that
ancestor.

**Sticky cards showing through each other, or the wrong one active.** Give the cards a solid
background and a minimum height, dim by brightness rather than opacity, and compute the active
card from live `getBoundingClientRect` positions.

**The wrong slide highlighted in a pinned gallery.** Work it out in the tween's `onUpdate` from
the tween's progress, not from a second scroll trigger that updates on a different schedule.

**Low frame rate on phones.** Canvas and simulation buffers sized from the width are too large on
a tall screen. Size from the longest side and lower the grid before changing the maths.

**"The fix changed nothing."** The browser served the old script from cache. Disable the cache in
the test (`Network.setCacheDisabled`) before concluding anything.

## What to report

For each bug: how to trigger it, the value before, the fix, the value after. Say plainly which
things were checked only by script and not by eye, because smoothness cannot be read from a number.
