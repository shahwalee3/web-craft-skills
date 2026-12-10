//! Particle field for the homepage, compiled to WebAssembly.
//!
//! The page owns a `<canvas>`. Each frame JavaScript calls `frame()`, then copies the RGBA
//! buffer at `pixels()` onto the canvas. All simulation and drawing happens here.
//!
//! Two behaviours:
//! * mode 0: particles drift along a slowly changing flow field.
//! * mode 1: each particle is pulled by a spring toward its own target point. JavaScript
//!   fills the target array (for example with points sampled from a word), so the swarm
//!   assembles into that shape.
//!
//! No dependencies and no JavaScript glue: only plain exported functions and linear memory.

use std::cell::UnsafeCell;

struct State {
    w: usize,
    h: usize,
    n: usize,
    pos: Vec<f32>,     // x, y per particle
    vel: Vec<f32>,     // vx, vy per particle
    target: Vec<f32>,  // x, y per particle (mode 1)
    seed: Vec<f32>,    // one stable random number per particle
    px: Vec<u8>,       // RGBA, w * h * 4
    mode: u32,
    ptr_x: f32,
    ptr_y: f32,
    ptr_on: bool,
    rng: u32,
}

struct Cell(UnsafeCell<Option<State>>);
// WebAssembly here is single threaded: the page calls in from one thread only.
unsafe impl Sync for Cell {}
static STATE: Cell = Cell(UnsafeCell::new(None));

fn state() -> &'static mut State {
    unsafe { (*STATE.0.get()).as_mut().expect("init() must be called first") }
}

fn rand(rng: &mut u32) -> f32 {
    // xorshift32, returns 0..1
    let mut x = *rng;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    *rng = x;
    (x >> 8) as f32 / 16_777_216.0
}

/// Create the simulation. `w` and `h` are the canvas size in pixels, `n` the particle count.
#[no_mangle]
pub extern "C" fn init(w: u32, h: u32, n: u32) {
    let (w, h, n) = (w.max(1) as usize, h.max(1) as usize, n as usize);
    let mut rng = 0x9E37_79B9u32;
    let mut pos = Vec::with_capacity(n * 2);
    let mut seed = Vec::with_capacity(n);
    for _ in 0..n {
        pos.push(rand(&mut rng) * w as f32);
        pos.push(rand(&mut rng) * h as f32);
        seed.push(rand(&mut rng));
    }
    let st = State {
        w,
        h,
        n,
        target: pos.clone(),
        pos,
        vel: vec![0.0; n * 2],
        seed,
        px: vec![0; w * h * 4],
        mode: 0,
        ptr_x: -1e6,
        ptr_y: -1e6,
        ptr_on: false,
        rng,
    };
    unsafe { *STATE.0.get() = Some(st) };
}

/// Address of the RGBA pixel buffer (`w * h * 4` bytes).
#[no_mangle]
pub extern "C" fn pixels() -> *const u8 {
    state().px.as_ptr()
}

/// Address of the target array (`n * 2` f32 values: x, y). JavaScript writes into it.
#[no_mangle]
pub extern "C" fn targets() -> *mut f32 {
    state().target.as_mut_ptr()
}

/// 0 = flow field, 1 = assemble on the targets.
#[no_mangle]
pub extern "C" fn set_mode(mode: u32) {
    state().mode = mode;
}

/// Pointer position in canvas pixels. `on` is 0 when the pointer left the page.
#[no_mangle]
pub extern "C" fn pointer(x: f32, y: f32, on: u32) {
    let s = state();
    s.ptr_x = x;
    s.ptr_y = y;
    s.ptr_on = on != 0;
}

/// Give every particle a push away from a point (used on click).
#[no_mangle]
pub extern "C" fn burst(x: f32, y: f32, power: f32) {
    let s = state();
    for i in 0..s.n {
        let dx = s.pos[i * 2] - x;
        let dy = s.pos[i * 2 + 1] - y;
        let d2 = dx * dx + dy * dy + 40.0;
        let f = power / d2;
        s.vel[i * 2] += dx * f;
        s.vel[i * 2 + 1] += dy * f;
    }
}

/// Advance one step and draw.
/// `t` seconds since start, `dt` seconds since the last frame.
/// `bg` and `fg` are 0xRRGGBB colours: the page background and the particle colour.
#[no_mangle]
pub extern "C" fn frame(t: f32, dt: f32, bg: u32, fg: u32) {
    let s = state();
    let (w, h) = (s.w as f32, s.h as f32);
    let step = (dt * 60.0).clamp(0.2, 3.0);

    // 1. fade the previous frame toward the background, which leaves short trails
    let (br, bg_g, bb) = ((bg >> 16 & 255) as i32, (bg >> 8 & 255) as i32, (bg & 255) as i32);
    let keep: i32 = if s.mode == 1 { 196 } else { 222 }; // out of 256
    for p in s.px.chunks_exact_mut(4) {
        p[0] = (br + (((p[0] as i32 - br) * keep) >> 8)) as u8;
        p[1] = (bg_g + (((p[1] as i32 - bg_g) * keep) >> 8)) as u8;
        p[2] = (bb + (((p[2] as i32 - bb) * keep) >> 8)) as u8;
        p[3] = 255;
    }

    // 2. move and draw every particle
    let (fr, fgc, fb) = ((fg >> 16 & 255) as i32, (fg >> 8 & 255) as i32, (fg & 255) as i32);
    let reach = (w.min(h) * 0.16).max(60.0);
    let reach2 = reach * reach;
    for i in 0..s.n {
        let (ix, iy) = (i * 2, i * 2 + 1);
        let (mut x, mut y) = (s.pos[ix], s.pos[iy]);
        let (mut vx, mut vy) = (s.vel[ix], s.vel[iy]);
        let sd = s.seed[i];

        if s.mode == 1 {
            // spring toward the target, with a little life left in it
            let k = 0.018 + sd * 0.022;
            vx += (s.target[ix] - x) * k * step;
            vy += (s.target[iy] - y) * k * step;
            vx += (t * 1.7 + sd * 40.0).sin() * 0.05;
            vy += (t * 1.3 + sd * 70.0).cos() * 0.05;
            let damp = 0.82f32.powf(step);
            vx *= damp;
            vy *= damp;
        } else {
            // flow field built from a few moving sine waves
            let (nx, ny) = (x / w, y / h);
            let a = (nx * 5.2 + t * 0.11).sin() * 1.9
                + (ny * 6.7 - t * 0.09).cos() * 1.9
                + ((nx + ny) * 3.1 + t * 0.07 + sd).sin() * 1.3;
            let sp = 0.55 + sd * 1.35;
            vx += (a.cos() * sp - vx) * 0.045 * step;
            vy += (a.sin() * sp - vy) * 0.045 * step;
        }

        // the pointer pushes particles aside
        if s.ptr_on {
            let dx = x - s.ptr_x;
            let dy = y - s.ptr_y;
            let d2 = dx * dx + dy * dy;
            if d2 < reach2 {
                let f = (1.0 - d2 / reach2) * 0.9 * step / (d2.sqrt() + 1.0);
                vx += dx * f;
                vy += dy * f;
            }
        }

        x += vx * step;
        y += vy * step;

        if s.mode == 0 {
            // wrap around, or respawn the occasional particle so the field never clumps
            if x < 0.0 || x >= w || y < 0.0 || y >= h || rand(&mut s.rng) < 0.0015 {
                x = rand(&mut s.rng) * w;
                y = rand(&mut s.rng) * h;
                vx = 0.0;
                vy = 0.0;
            }
        }

        s.pos[ix] = x;
        s.pos[iy] = y;
        s.vel[ix] = vx;
        s.vel[iy] = vy;

        // draw: blend toward the particle colour, brighter when moving fast
        let (xi, yi) = (x as i32, y as i32);
        if xi < 0 || yi < 0 || xi >= s.w as i32 - 1 || yi >= s.h as i32 - 1 {
            continue;
        }
        let speed = (vx * vx + vy * vy).sqrt();
        let amt = ((70.0 + sd * 90.0 + speed * 40.0) as i32).min(230); // out of 256
        let base = (yi as usize * s.w + xi as usize) * 4;
        for (off, a) in [(0usize, amt), (4, amt / 2), (s.w * 4, amt / 2)] {
            let p = &mut s.px[base + off..base + off + 3];
            p[0] = (p[0] as i32 + (((fr - p[0] as i32) * a) >> 8)) as u8;
            p[1] = (p[1] as i32 + (((fgc - p[1] as i32) * a) >> 8)) as u8;
            p[2] = (p[2] as i32 + (((fb - p[2] as i32) * a) >> 8)) as u8;
        }
    }
}
