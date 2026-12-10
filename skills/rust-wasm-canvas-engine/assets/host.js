/* Shared loader for the Rust-engine pages (v6 to v9).
   The engine named on <body data-engine> is a WebAssembly file built from Rust. It simulates
   and draws; this file feeds it the pointer, the colours, and a word or shape per chapter. */
(function () {
  'use strict';
  var $ = function (s, c) { return (c || document).querySelector(s); };
  var $$ = function (s, c) { return Array.prototype.slice.call((c || document).querySelectorAll(s)); };
  var reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var cfg = document.body.dataset, root = document.documentElement;
  var cv = $('#field'), ctx = cv.getContext('2d'), chapters = $$('.ch');
  var hex = function (h) { return parseInt(h.slice(1), 16); };
  var rgb = function (n) { return { r: n >> 16 & 255, g: n >> 8 & 255, b: n & 255 }; };
  var c0 = { b: rgb(hex(chapters[0].dataset.bg)), f: rgb(hex(chapters[0].dataset.fg)) };
  var tw = { br: c0.b.r, bg: c0.b.g, bb: c0.b.b, fr: c0.f.r, fg: c0.f.g, fb: c0.f.b };
  var col = { bg: hex(chapters[0].dataset.bg), fg: hex(chapters[0].dataset.fg) };

  /* ---------- text motion ---------- */
  if (window.gsap && !reduce) {
    gsap.registerPlugin(ScrollTrigger, SplitText);
    var lenis = new Lenis({ lerp: 0.1 });
    lenis.on('scroll', ScrollTrigger.update);
    gsap.ticker.add(function (t) { lenis.raf(t * 1000); });
    gsap.ticker.lagSmoothing(0);
    $$('a[href^="#"]').forEach(function (a) { a.addEventListener('click', function (e) { var el = $(a.getAttribute('href')); if (el) { e.preventDefault(); lenis.scrollTo(el, { duration: 1.4 }); } }); });
    $$('.rv').forEach(function (h, i) {
      SplitText.create(h, { type: 'lines,words', mask: 'lines', autoSplit: true, onSplit: function (s) {
        return gsap.from(s.words, { yPercent: 115, duration: 1.1, stagger: 0.045, ease: 'expo.out', delay: i ? 0 : 0.3, scrollTrigger: i ? { trigger: h, start: 'top 85%', once: true } : null });
      } });
    });
    chapters.forEach(function (c) {
      var items = $$('p, li, .acts, blockquote, .wl a, .tagrow', c);
      if (items.length) gsap.from(items, { autoAlpha: 0, y: 34, duration: 1, stagger: 0.06, ease: 'expo.out', scrollTrigger: { trigger: c, start: 'top 62%', once: true } });
    });
    if ($('.rail i')) gsap.to('.rail i', { scaleY: 1, ease: 'none', scrollTrigger: { start: 0, end: 'max', scrub: 0.3 } });
    var peek = $('.peek'), pimg = $('#peek');
    if (peek && matchMedia('(hover:hover) and (pointer:fine)').matches) {
      var px = gsap.quickTo(peek, 'x', { duration: 0.5, ease: 'power3' }), py = gsap.quickTo(peek, 'y', { duration: 0.5, ease: 'power3' });
      window.addEventListener('pointermove', function (e) { px(e.clientX + 28); py(e.clientY - 120); }, { passive: true });
      $$('.wl a').forEach(function (a) {
        a.addEventListener('mouseenter', function () { pimg.src = '/assets/work/' + a.dataset.img + '.jpg'; gsap.to(peek, { opacity: 1, scale: 1, duration: 0.5, ease: 'expo.out' }); });
        a.addEventListener('mouseleave', function () { gsap.to(peek, { opacity: 0, scale: 0.6, duration: 0.35 }); });
      });
    }
  }

  /* ---------- colours follow the chapter ---------- */
  function setColours(c) {
    var b = rgb(hex(c.dataset.bg)), f = rgb(hex(c.dataset.fg));
    var to = { br: b.r, bg: b.g, bb: b.b, fr: f.r, fg: f.g, fb: f.b };
    var apply = function () {
      var R = Math.round;
      col.bg = (R(tw.br) << 16) | (R(tw.bg) << 8) | R(tw.bb); col.fg = (R(tw.fr) << 16) | (R(tw.fg) << 8) | R(tw.fb);
      root.style.setProperty('--bg', 'rgb(' + R(tw.br) + ',' + R(tw.bg) + ',' + R(tw.bb) + ')');
      root.style.setProperty('--fg', 'rgb(' + R(tw.fr) + ',' + R(tw.fg) + ',' + R(tw.fb) + ')');
    };
    if (window.gsap && !reduce) gsap.to(tw, Object.assign({ duration: 1.1, ease: 'power2.out', onUpdate: apply }, to)); else { Object.assign(tw, to); apply(); }
  }

  /* ---------- the engine ---------- */
  var api = null, mem = null, W = 0, H = 0, N = 0, img = null, scale = 1, current = chapters[0];
  var useMask = cfg.mask === '1', font = cfg.font || 'sans-serif';

  function box(side) {
    var b = { x: W * 0.5, y: H * 0.16, w: W * 0.46, h: H * 0.68 };
    if (side === 'left') b.x = W * 0.04;
    if (side === 'center') b = { x: W * 0.1, y: H * 0.2, w: W * 0.8, h: H * 0.6 };
    if (side === 'top' || window.innerWidth < 900) b = { x: W * 0.06, y: H * 0.09, w: W * 0.88, h: H * 0.3 };
    return b;
  }
  function show(c) {
    current = c; if (!api) return;
    if (c.dataset.mode !== undefined && api.set_mode) api.set_mode(+c.dataset.mode);
    var b = box(c.dataset.side || 'right');
    if (api.place) api.place(b.x + b.w / 2, b.y + b.h / 2, Math.min(b.w, b.h) * (window.innerWidth < 900 ? 0.5 : 0.46));
    if (!useMask) return;
    var m = new Uint8Array(mem.buffer, api.mask(), W * H), text = c.dataset.word || '';
    m.fill(0);
    if (text) {
      var oc = document.createElement('canvas'); oc.width = W; oc.height = H;
      var o = oc.getContext('2d'), size = b.h;
      o.font = '800 ' + size + 'px ' + font; size = Math.min(size, size * b.w / o.measureText(text).width);
      o.font = '800 ' + size + 'px ' + font; o.textAlign = 'center'; o.textBaseline = 'middle'; o.fillStyle = '#fff';
      o.fillText(text, b.x + b.w / 2, b.y + b.h / 2);
      var d = o.getImageData(0, 0, W, H).data;
      for (var i = 0; i < W * H; i++) m[i] = d[i * 4 + 3];
    }
    api.apply_mask();
  }

  function build() {
    var simw = +(cfg.simw || 1200);
    scale = Math.min(1, simw / Math.max(window.innerWidth, window.innerHeight)); // longest side, so a tall phone gets no more cells than a desktop
    W = Math.max(8, Math.round(window.innerWidth * scale)); H = Math.max(8, Math.round(window.innerHeight * scale));
    N = +(window.innerWidth < 900 ? (cfg.nm || cfg.n || 0) : (cfg.n || 0));
    cv.width = W; cv.height = H;
    api.init(W, H, N); img = null;
    var hn = $('#hn'); if (hn) hn.textContent = N ? N.toLocaleString('en-US') + ' ' + (cfg.unit || 'points') : W + ' x ' + H + ' ' + (cfg.unit || 'cells');
    show(current);
  }

  function start(bytes, wasm) {
    api = wasm.instance.exports; mem = api.memory;
    var hk = $('#hk'); if (hk) hk.textContent = Math.round(bytes / 1024) + ' KB engine';
    build();
    var rz; window.addEventListener('resize', function () { clearTimeout(rz); rz = setTimeout(build, 220); });
    window.addEventListener('pointermove', function (e) { api.pointer(e.clientX * scale, e.clientY * scale, 1); }, { passive: true });
    document.addEventListener('pointerleave', function () { api.pointer(0, 0, 0); });
    window.addEventListener('pointerdown', function (e) { if (!e.target.closest('a,button')) api.burst(e.clientX * scale, e.clientY * scale, +(cfg.burst || 900)); });
    var last = performance.now(), t0 = last, frames = 0, fpsAt = last, hf = $('#hf');
    function loop(now) {
      var dt = Math.min(0.05, (now - last) / 1000); last = now;
      if (!document.hidden) {
        api.frame((now - t0) / 1000, dt, col.bg, col.fg);
        if (!img || img.data.buffer !== mem.buffer || img.width !== W) img = new ImageData(new Uint8ClampedArray(mem.buffer, api.pixels(), W * H * 4), W, H);
        ctx.putImageData(img, 0, 0);
        frames++; if (hf && now - fpsAt > 500) { hf.textContent = Math.round(frames * 1000 / (now - fpsAt)) + ' fps'; frames = 0; fpsAt = now; }
      }
      if (!reduce) requestAnimationFrame(loop);
    }
    if (reduce) { for (var i = 0; i < 300; i++) api.frame(i / 60, 1 / 60, col.bg, col.fg); loop(performance.now()); }
    else requestAnimationFrame(loop);
  }

  function chapter(c) { setColours(c); show(c); }
  if (window.ScrollTrigger && !reduce) {
    chapters.forEach(function (c) { ScrollTrigger.create({ trigger: c, start: 'top 55%', end: 'bottom 55%', onToggle: function (s) { if (s.isActive && c !== current) chapter(c); } }); });
  } else {
    var io = new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting) chapter(e.target); }); }, { rootMargin: '-45% 0px -45% 0px' });
    chapters.forEach(function (c) { io.observe(c); });
  }

  fetch(cfg.engine + '.wasm').then(function (r) { if (!r.ok) throw new Error('engine ' + r.status); return r.arrayBuffer(); })
    .then(function (buf) { return document.fonts.ready.then(function () { return WebAssembly.instantiate(buf, {}).then(function (w) { start(buf.byteLength, w); }); }); })
    .catch(function (e) { var h = $('.hud'); if (h) h.textContent = 'Engine did not load'; console.error(e); });
})();
