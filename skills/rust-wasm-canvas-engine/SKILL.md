---
name: rust-wasm-canvas-engine
description: Build a full-page animated background or interactive visual (particles that form words, fluid ink, slime networks, reaction-diffusion, 3D point clouds) as a tiny Rust engine compiled to WebAssembly and drawn on a canvas, with no wasm-bindgen and no JavaScript glue. Use this whenever the user wants a "Rust background", a WebAssembly effect, a particle hero, a generative or simulation background, "something more impressive than CSS animation", or asks why their canvas effect is slow on phones. Also use it when adding a second engine to a page that already has one.
---

# Rust + WebAssembly canvas engine

A page that draws tens of thousands of moving points in JavaScript drops frames on phones. The same
loop in Rust, compiled to WebAssembly, holds 60 frames a second and ships as a 30 to 60 KB file.
This skill is the pattern that makes that work without a toolchain beyond `cargo`.

Working code is in `assets/`: `particles/` (flow field plus "assemble into a word"), `fluid/`
(ink simulation with a text mask) and `host.js` (the page side). Read the one closest to what you
are building before writing anything.

## The contract between page and engine

Keep the engine a plain `cdylib` with exported C functions. No `wasm-bindgen`, no generated glue:
the page calls functions and reads the engine's memory directly. That keeps the file tiny and the
build one command.

| Export | Purpose |
|---|---|
| `init(w, h, n)` | Allocate the pixel buffer (`w*h*4` RGBA) and the simulation state |
| `pixels() -> *const u8` | Address of the RGBA buffer. The page wraps it in `ImageData` |
| `frame(t, dt, bg, fg)` | Advance and draw one frame. Colours arrive as `0xRRGGBB` |
| `pointer(x, y, on)` | Pointer position in buffer coordinates |
| `burst(x, y, power)` | One-off push (click, section change) |
| `set_mode(m)` | Switch behaviour without re-allocating |
| `targets() -> *mut f32` or `mask() -> *mut u8` | A buffer the page fills (word shape, text mask), followed by `apply_mask()` if needed |

Give every engine the same exports, even as no-ops. Then one host script can swap engines by file
name, which is how a page offers several effects with one loader.

State lives in a `static` behind an `UnsafeCell` (WebAssembly in a page is single threaded).
`Cargo.toml` needs `crate-type = ["cdylib"]`, `opt-level = "s"` or `3`, `lto = true`,
`panic = "abort"`, `strip = true`.

Build:

```bash
cargo build --release --target wasm32-unknown-unknown
```

Copy `target/wasm32-unknown-unknown/release/<name>.wasm` into the site's assets and commit it. The
deploy should not need Rust installed.

## The page side

1. `WebAssembly.instantiateStreaming(fetch(url))`, then `init`.
2. Each frame: call `frame`, build a `Uint8ClampedArray` view on `memory.buffer` at `pixels()`,
   `putImageData`. Re-create the view if `memory.buffer` changed (memory grew).
3. Shape text by drawing the word on a hidden 2D canvas, sampling lit pixels, and writing the
   points into `targets()` (or the alpha into `mask()`).
4. Pause when the tab is hidden or the canvas is off screen. Honour `prefers-reduced-motion` by
   drawing one still frame.
5. The server must send `.wasm` as `application/wasm` and the page's policy needs
   `script-src 'self' 'wasm-unsafe-eval'`.

## Making it fast on phones

These are the mistakes that cost frames, in the order they usually appear:

- **Size the buffer by the longest side, not the width.** A phone is tall: scaling by width gives a
  small-looking grid that is still huge in rows. Pick a target for `max(w, h)` (about 900 for
  particles, 270 to 330 for grid simulations) and let CSS stretch the canvas.
- **Scale the count to the device.** Start near 16,000 particles on desktop and 7,000 on phones,
  then measure. Do not use the device pixel ratio for the buffer.
- **Grid simulations pay per cell per iteration.** If a reaction-diffusion or fluid engine is at 45
  frames a second, shrink the grid before touching the maths.
- **Fade instead of clearing.** Blend the old frame toward the background for trails; it is cheaper
  than sorting or blurring.
- **Measure on the real page with the cache off.** A cached old script will show "no change" after
  a real fix. Count `requestAnimationFrame` callbacks over two seconds at a phone viewport.

## Letting the rest of the page talk to it

Expose a small object on `window` (set colour, set word, burst at a point, run on each frame) so
sections can change the background as the reader scrolls. Keep the "current value" on the section
element and apply it only while that section is the active one; otherwise two sections fight.

## Checks before calling it done

- 58 to 60 frames a second at 1440 wide and at 390 wide, cache disabled.
- No console errors, the `.wasm` request returns 200 with the right content type.
- Leaving the section stops the loop (frame counter stops rising).
- The text shape is readable at phone width (thin trails and small masks vanish there).
