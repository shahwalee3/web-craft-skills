/* Contact form (contact page only). The form also works with scripts off: it then posts to
   /api/lead as an ordinary form and the server answers with a page. */
(function () {
  'use strict';
  var form = document.querySelector('#lead'); if (!form) return;
  var status = form.querySelector('.fstatus'), btn = form.querySelector('button[type="submit"]'), label = btn.querySelector('span');
  var CAPS = { name: 100, email: 200, website: 200, message: 4000 };
  // "No link in any form field" rule, byte-identical to the server (src/worker.js).
  var LINK_RX = /\b[a-z][a-z0-9+.-]{0,31}:\/\/|\bwww\.|\b[a-z0-9-]{1,63}(?:\.[a-z0-9-]{1,63}){0,8}\.(?:com|net|org|info|biz|io|co|me|ly|ru|cn|xyz|ph|tk|gl|gd|cc|tv|ai|uk|ca|ws|su|pw|icu|top|site|online|app|shop|store|vip)\b|\b\d{1,3}(?:\.\d{1,3}){3}\b/i;
  var EMAIL_STRIP_RX = /[a-z0-9._%+-]{1,64}@[a-z0-9-]{1,63}(?:\.[a-z0-9-]{1,63}){0,8}\.[a-z]{2,24}/gi;
  function hasLink(value) { return LINK_RX.test(String(value || '').replace(EMAIL_STRIP_RX, ' ')); }

  function field(n) { return form.elements[n]; }
  /* cut to the server's cap and turn control characters into spaces, by character code */
  function clamp(v, cap, multiline) {
    var out = '';
    for (var i = 0; i < v.length; i++) { var c = v.charCodeAt(i); out += (c === 10 && multiline) ? '\n' : (c < 32 || c === 127) ? ' ' : v.charAt(i); }
    return out.trim().slice(0, cap);
  }
  function say(text, bad) { status.textContent = text; status.classList.toggle('bad', !!bad); }
  function mark(el, bad) { if (bad) el.setAttribute('aria-invalid', 'true'); else el.removeAttribute('aria-invalid'); }
  ['name', 'email', 'website', 'message'].forEach(function (n) { field(n).addEventListener('input', function () { mark(field(n), false); }); });

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var v = { name: clamp(field('name').value, CAPS.name), email: clamp(field('email').value, CAPS.email), website: clamp(field('website').value, CAPS.website), message: clamp(field('message').value, CAPS.message, true) };
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v.email)) { mark(field('email'), true); field('email').focus(); return say('Please enter an email address I can reply to.', true); }
    if (!v.message) { mark(field('message'), true); field('message').focus(); return say('Please write a short message.', true); }
    var linked = ['name', 'message'].filter(function (n) { return hasLink(v[n]); })[0];
    if (linked) { mark(field(linked), true); field(linked).focus(); return say('Please remove the web link. Links cannot be sent through this form. Put your site address in the website box.', true); }

    var tz = ''; try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch (err) { /* older browser */ }
    // the trap field is always sent empty: browser autofill can fill hidden inputs for real people
    var body = { name: v.name, email: v.email, website: v.website, message: v.message, tz: tz, page: location.pathname, company_website: '' };
    btn.disabled = true; label.textContent = 'Sending'; say('');
    var opts = { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) };
    if (window.AbortSignal && AbortSignal.timeout) opts.signal = AbortSignal.timeout(30000);
    fetch('/api/lead', opts).then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { return { ok: r.ok && j.ok, j: j, status: r.status }; }); })
      .then(function (res) {
        if (res.ok) {
          form.classList.add('sent');
          form.querySelector('.fdone').hidden = false; form.querySelector('.fdone').focus();
          if (window.__sw && window.__sw.burstAt) window.__sw.burstAt(window.innerWidth / 2, window.innerHeight / 2, 1400);
          return;
        }
        btn.disabled = false; label.textContent = 'Send message';
        if (res.j && res.j.field) { mark(field(res.j.field), true); field(res.j.field).focus(); }
        say(res.status === 429 ? 'Too many messages from this connection in the last hour. Please email me instead: the address is below.' : res.j && res.j.field === 'email' ? 'Please enter an email address I can reply to.' : 'That did not send. Your text is still here. Please try again, or email me: the address is below.', true);
      })
      .catch(function () { btn.disabled = false; label.textContent = 'Send message'; say('That did not send. Your text is still here. Please try again, or email me: the address is below.', true); });
  });
})();
