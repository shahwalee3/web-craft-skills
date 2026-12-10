//! Fluid ink, after Jos Stam's "stable fluids" solver.
//!
//! A grid holds a velocity field and a dye density. Each frame: add forces, move the
//! velocity along itself (advect), remove divergence so the flow swirls instead of
//! piling up (project), then carry the dye along the flow. The pointer stirs and adds
//! dye; `apply_mask` pours dye in the shape of a word, which then drifts apart.
//!
//! Shared interface with the other engines: init, pixels, mask, apply_mask, set_mode,
//! pointer, burst, frame.

use std::cell::UnsafeCell;

struct State {
    w: usize,
    h: usize,
    u: Vec<f32>,
    v: Vec<f32>,
    u0: Vec<f32>,
    v0: Vec<f32>,
    d: Vec<f32>,
    d0: Vec<f32>,
    p: Vec<f32>,
    div: Vec<f32>,
    px: Vec<u8>,
    mask: Vec<u8>,
    ptr: (f32, f32, f32, f32, bool), // x, y, previous x, previous y, on
    rng: u32,
}

struct Cell(UnsafeCell<Option<State>>);
unsafe impl Sync for Cell {} // single threaded: the page calls in from one thread
static STATE: Cell = Cell(UnsafeCell::new(None));
fn st() -> &'static mut State {
    unsafe { (*STATE.0.get()).as_mut().expect("init first") }
}
fn rand(r: &mut u32) -> f32 {
    let mut x = *r;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    *r = x;
    (x >> 8) as f32 / 16_777_216.0
}

#[no_mangle]
pub extern "C" fn init(w: u32, h: u32, _n: u32) {
    let (w, h) = (w.max(8) as usize, h.max(8) as usize);
    let z = || vec![0.0f32; w * h];
    let s = State {
        w,
        h,
        u: z(),
        v: z(),
        u0: z(),
        v0: z(),
        d: z(),
        d0: z(),
        p: z(),
        div: z(),
        px: vec![0; w * h * 4],
        mask: vec![0; w * h],
        ptr: (0.0, 0.0, 0.0, 0.0, false),
        rng: 0x1234_ABCD,
    };
    unsafe { *STATE.0.get() = Some(s) };
}
#[no_mangle]
pub extern "C" fn pixels() -> *const u8 {
    st().px.as_ptr()
}
#[no_mangle]
pub extern "C" fn mask() -> *mut u8 {
    st().mask.as_mut_ptr()
}
#[no_mangle]
pub extern "C" fn set_mode(_m: u32) {}

/// Pour dye wherever the mask is lit, with a small random stir so it starts to move.
#[no_mangle]
pub extern "C" fn apply_mask() {
    let s = st();
    for i in 0..s.w * s.h {
        if s.mask[i] > 100 {
            s.d[i] = (s.d[i] + 0.95).min(1.4);
            s.u[i] += (rand(&mut s.rng) - 0.5) * 0.8;
            s.v[i] += (rand(&mut s.rng) - 0.5) * 0.8;
        }
    }
}
#[no_mangle]
pub extern "C" fn pointer(x: f32, y: f32, on: u32) {
    let s = st();
    let was = s.ptr.4;
    s.ptr = (x, y, if was { s.ptr.0 } else { x }, if was { s.ptr.1 } else { y }, on != 0);
}

/// Add velocity (fx, fy) and dye in a soft disc.
fn splat(s: &mut State, cx: f32, cy: f32, fx: f32, fy: f32, dye: f32, radius: f32) {
    let r = radius.ceil() as i32;
    let (ix, iy) = (cx as i32, cy as i32);
    for y in (iy - r).max(1)..(iy + r).min(s.h as i32 - 1) {
        for x in (ix - r).max(1)..(ix + r).min(s.w as i32 - 1) {
            let (dx, dy) = (x as f32 - cx, y as f32 - cy);
            let g = (-(dx * dx + dy * dy) / (radius * radius * 0.4)).exp();
            let i = y as usize * s.w + x as usize;
            s.u[i] += fx * g;
            s.v[i] += fy * g;
            s.d[i] = (s.d[i] + dye * g).min(1.4);
        }
    }
}
#[no_mangle]
pub extern "C" fn burst(x: f32, y: f32, power: f32) {
    let s = st();
    let n = 14;
    for k in 0..n {
        let a = k as f32 / n as f32 * 6.2832;
        splat(s, x + a.cos() * 4.0, y + a.sin() * 4.0, a.cos() * power, a.sin() * power, 0.5, 7.0);
    }
}

/// Move a quantity along the velocity field: look back along the flow and sample there.
fn advect(w: usize, h: usize, out: &mut [f32], src: &[f32], u: &[f32], v: &[f32], step: f32) {
    let (mx, my) = (w as f32 - 1.5, h as f32 - 1.5);
    for y in 1..h - 1 {
        for x in 1..w - 1 {
            let i = y * w + x;
            let bx = (x as f32 - step * u[i]).clamp(0.5, mx);
            let by = (y as f32 - step * v[i]).clamp(0.5, my);
            let (x0, y0) = (bx as usize, by as usize);
            let (fx, fy) = (bx - x0 as f32, by - y0 as f32);
            let j = y0 * w + x0;
            out[i] = (src[j] * (1.0 - fx) + src[j + 1] * fx) * (1.0 - fy)
                + (src[j + w] * (1.0 - fx) + src[j + w + 1] * fx) * fy;
        }
    }
}

/// Remove divergence from the velocity field (pressure solve, a few relaxation passes).
fn project(s: &mut State) {
    let (w, h) = (s.w, s.h);
    for y in 1..h - 1 {
        for x in 1..w - 1 {
            let i = y * w + x;
            s.div[i] = -0.5 * (s.u[i + 1] - s.u[i - 1] + s.v[i + w] - s.v[i - w]);
            s.p[i] = 0.0;
        }
    }
    for _ in 0..18 {
        for y in 1..h - 1 {
            for x in 1..w - 1 {
                let i = y * w + x;
                s.p[i] = (s.div[i] + s.p[i - 1] + s.p[i + 1] + s.p[i - w] + s.p[i + w]) * 0.25;
            }
        }
    }
    for y in 1..h - 1 {
        for x in 1..w - 1 {
            let i = y * w + x;
            s.u[i] -= 0.5 * (s.p[i + 1] - s.p[i - 1]);
            s.v[i] -= 0.5 * (s.p[i + w] - s.p[i - w]);
        }
    }
}

#[no_mangle]
pub extern "C" fn frame(t: f32, dt: f32, bg: u32, fg: u32) {
    let s = st();
    let (w, h) = (s.w, s.h);
    let step = (dt * 60.0).clamp(0.2, 2.5);

    // forces: the pointer drags the fluid and leaves dye; two slow emitters keep it alive
    if s.ptr.4 {
        let (x, y, px, py, _) = s.ptr;
        let (fx, fy) = ((x - px) * 0.6, (y - py) * 0.6);
        let speed = (fx * fx + fy * fy).sqrt();
        splat(s, x, y, fx, fy, (0.08 + speed * 0.12).min(0.6), 6.0);
        s.ptr.2 = x;
        s.ptr.3 = y;
    }
    for k in 0..2 {
        let a = t * (0.23 + k as f32 * 0.11) + k as f32 * 3.1;
        let (cx, cy) = (w as f32 * (0.5 + 0.36 * a.cos()), h as f32 * (0.5 + 0.34 * (a * 1.3).sin()));
        splat(s, cx, cy, -a.sin() * 0.5, (a * 1.3).cos() * 0.5, 0.05, 7.0);
    }

    // a word, once poured, keeps bleeding a little ink so it stays readable
    for i in 0..w * h {
        if s.mask[i] > 100 && s.d[i] < 0.9 {
            s.d[i] += 0.05 * step;
        }
    }

    // velocity: advect, then project
    s.u0.copy_from_slice(&s.u);
    s.v0.copy_from_slice(&s.v);
    advect(w, h, &mut s.u, &s.u0, &s.u0, &s.v0, step);
    advect(w, h, &mut s.v, &s.v0, &s.u0, &s.v0, step);
    for i in 0..w * h {
        s.u[i] *= 0.996;
        s.v[i] *= 0.996;
    }
    project(s);

    // dye: advect and let it thin out slowly
    s.d0.copy_from_slice(&s.d);
    advect(w, h, &mut s.d, &s.d0, &s.u, &s.v, step);
    let fade = 0.9955f32.powf(step);
    for x in s.d.iter_mut() {
        *x *= fade;
    }

    // draw
    let (br, bgc, bb) = ((bg >> 16 & 255) as f32, (bg >> 8 & 255) as f32, (bg & 255) as f32);
    let (fr, fgc, fb) = ((fg >> 16 & 255) as f32, (fg >> 8 & 255) as f32, (fg & 255) as f32);
    for i in 0..w * h {
        let c = s.d[i].clamp(0.0, 1.0);
        let c = c * (2.0 - c); // ease so thin dye still shows
        let p = &mut s.px[i * 4..i * 4 + 4];
        p[0] = (br + (fr - br) * c) as u8;
        p[1] = (bgc + (fgc - bgc) * c) as u8;
        p[2] = (bb + (fb - bb) * c) as u8;
        p[3] = 255;
    }
}
