/* example.com: serves the static site and runs the contact form backend at /api/lead.

   Order of work for a submission (a lead is never lost to this code):
     1. gates: method, same origin, body size
     2. honeypot, before any validation: a filled trap gets a fake success and nothing is stored
     3. rate limit per visitor
     4. every value is cleaned and cut to length, never rejected for length or content
     5. the only rejects: required field empty, email not shaped like an email
     6. a submission carrying a web link is HELD: stored, not emailed, same success shape
     7. the row is written to the database FIRST, then the two emails go out in the background
   Emails: one to the owner with every field (Reply-To the visitor), one confirmation to the visitor
   (Reply-To the owner). A daily ceiling stops emails, never the saving of leads, so the account
   stays inside its included email allowance. */

const SITE = 'https://example.com';
const PREVIEW = 'https://preview.example.workers.dev';   // the older preview Worker, kept for testing
const MAX_BODY = 16 * 1024;
const CAPS = { name: 100, email: 200, website: 200, message: 4000, tz: 60, page: 200 };
const PER_VISITOR_PER_HOUR = 5;
const EMAILED_LEADS_PER_DAY = 20;

// "No link in any form field" rule, byte-identical to the page script (assets/form.js).
const LINK_RX = /\b[a-z][a-z0-9+.-]{0,31}:\/\/|\bwww\.|\b[a-z0-9-]{1,63}(?:\.[a-z0-9-]{1,63}){0,8}\.(?:com|net|org|info|biz|io|co|me|ly|ru|cn|xyz|ph|tk|gl|gd|cc|tv|ai|uk|ca|ws|su|pw|icu|top|site|online|app|shop|store|vip)\b|\b\d{1,3}(?:\.\d{1,3}){3}\b/i;
const EMAIL_STRIP_RX = /[a-z0-9._%+-]{1,64}@[a-z0-9-]{1,63}(?:\.[a-z0-9-]{1,63}){0,8}\.[a-z]{2,24}/gi;
function hasLink(value) { return LINK_RX.test(String(value || '').replace(EMAIL_STRIP_RX, ' ')); }

function json(body, status) {
  return new Response(JSON.stringify(body), { status: status || 200, headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store', 'x-robots-tag': 'noindex' } });
}
function page(title, text, status) {
  const html = '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex"><title>' + esc(title) +
    '</title><body style="font-family:system-ui,sans-serif;background:#06080f;color:#f2f5fc;max-width:560px;margin:14vh auto;padding:0 24px;line-height:1.6"><h1 style="font-size:28px">' + esc(title) +
    '</h1><p>' + esc(text) + '</p><p><a style="color:#7aa2ff" href="/contact">Back to the contact page</a></p></body></html>';
  return new Response(html, { status: status || 200, headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store', 'x-robots-tag': 'noindex' } });
}
function esc(s) { return String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c])); }

/* Clean a value: accept a string or a finite number, control characters become spaces (newlines
   are kept only in the multiline field), trim, cut to the cap, drop a cut-through emoji half, trim again. */
function clean(v, cap, multiline) {
  if (typeof v === 'number' && Number.isFinite(v)) v = String(v);
  if (typeof v !== 'string') return '';
  let out = '';
  for (let i = 0; i < v.length; i++) {
    const c = v.charCodeAt(i);
    if (c === 10 && multiline) out += '\n';
    else if (c < 32 || c === 127) out += ' ';
    else out += v[i];
  }
  out = out.trim().slice(0, cap);
  const last = out.charCodeAt(out.length - 1);
  if (last >= 0xd800 && last <= 0xdbff) out = out.slice(0, -1);
  return out.trim();
}

async function sha(text) {
  const d = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text));
  return [...new Uint8Array(d)].map((b) => b.toString(16).padStart(2, '0')).join('').slice(0, 32);
}
/* Count one hit in a named bucket and return the new count. */
async function hit(env, key, windowStart) {
  const row = await env.DB.prepare('INSERT INTO buckets (k, w, n) VALUES (?1, ?2, 1) ON CONFLICT(k) DO UPDATE SET n = CASE WHEN w = ?2 THEN n + 1 ELSE 1 END, w = ?2 RETURNING n').bind(key, windowStart).first();
  return row ? row.n : 1;
}

function shell(inner) {
  return '<div style="font-family:Arial,Helvetica,sans-serif;background:#f3f5f9;padding:28px 12px;color:#1c2333"><div style="max-width:560px;margin:0 auto;background:#ffffff;border:1px solid #e1e6ef;border-radius:12px;padding:28px">' + inner +
    '<p style="margin:26px 0 0;font-size:13px;color:#6b7488">Your Name, developer. <a style="color:#3d5fc4" href="' + SITE + '">example.com</a></p></div></div>';
}
function row(label, value) {
  return '<tr><td style="padding:8px 14px 8px 0;font-size:13px;color:#6b7488;vertical-align:top;white-space:nowrap">' + esc(label) + '</td><td style="padding:8px 0;font-size:15px;white-space:pre-wrap">' + esc(value || 'not given') + '</td></tr>';
}

async function sendBoth(env, id, f) {
  const from = { email: env.MAIL_FROM, name: 'Your Name' };
  let status = 'sent';
  try {
    await env.EMAIL.send({
      to: env.LEAD_TO, from, replyTo: { email: f.email, name: f.name || f.email },
      subject: 'New project message from ' + (f.name || f.email),
      text: 'Name: ' + (f.name || 'not given') + '\nEmail: ' + f.email + '\nWebsite or account: ' + (f.website || 'not given') + '\nTime zone: ' + (f.tz || 'not given') + '\nSent from: ' + (f.page || 'not given') + '\n\n' + f.message + '\n\nReply to this email to answer them.',
      html: shell('<h1 style="margin:0 0 16px;font-size:20px">New project message</h1><table style="border-collapse:collapse;width:100%">' +
        row('Name', f.name) + row('Email', f.email) + row('Website or account', f.website) + row('Time zone', f.tz) + row('Sent from', f.page) + row('Message', f.message) +
        '</table><p style="margin:18px 0 0;font-size:14px;color:#6b7488">Reply to this email to answer them.</p>'),
    });
  } catch (e) { status = 'notify_failed'; console.error('owner email failed:', e && e.message); }
  try {
    await env.EMAIL.send({
      to: f.email, from, replyTo: { email: env.LEAD_TO, name: 'Your Name' },
      subject: 'I got your message',
      headers: { 'Auto-Submitted': 'auto-replied', 'X-Auto-Response-Suppress': 'All' },
      text: 'Hi' + (f.name ? ' ' + f.name.split(' ')[0] : '') + ',\n\nYour message reached me. I read every one myself and reply with the first thing I would check and a fixed price, usually the same day.\n\nIf you want to add anything, reply to this email.\n\nYour Name\n' + SITE,
      html: shell('<h1 style="margin:0 0 14px;font-size:20px">I got your message</h1><p style="margin:0 0 12px;font-size:15px;line-height:1.6">Hi' + (f.name ? ' ' + esc(f.name.split(' ')[0]) : '') +
        ', your message reached me. I read every one myself and reply with the first thing I would check and a fixed price, usually the same day.</p><p style="margin:0;font-size:15px;line-height:1.6">If you want to add anything, reply to this email.</p>'),
    });
  } catch (e) { if (status === 'sent') status = 'confirm_failed'; console.error('confirmation email failed:', e && e.message); }
  await env.DB.prepare('UPDATE leads SET status = ?1 WHERE id = ?2').bind(status, id).run();
}

async function lead(req, env, ctx) {
  if (req.method !== 'POST') return json({ ok: false, error: 'method' }, 405);
  const origin = req.headers.get('origin');
  if (origin !== SITE && origin !== PREVIEW) return json({ ok: false, error: 'origin' }, 403);
  const len = +(req.headers.get('content-length') || 0);
  if (len > MAX_BODY) return json({ ok: false, error: 'too large' }, 413);
  const raw = await req.text();
  if (raw.length > MAX_BODY) return json({ ok: false, error: 'too large' }, 413);

  const type = (req.headers.get('content-type') || '').toLowerCase();
  const isJson = type.includes('application/json');
  let b = {};
  try { b = isJson ? JSON.parse(raw) : Object.fromEntries(new URLSearchParams(raw)); } catch (e) { return json({ ok: false, error: 'body' }, 400); }
  if (!b || typeof b !== 'object') b = {};
  const done = () => (isJson ? json({ ok: true }) : page('Message sent', 'Thank you. Your message reached me and I will reply by email.'));

  // 2. honeypot first
  if (typeof b.company_website === 'string' ? b.company_website.trim() !== '' : b.company_website != null && b.company_website !== '') return done();

  // 3. rate limit per visitor
  const now = Date.now(), hour = Math.floor(now / 3600000), day = new Date(now).toISOString().slice(0, 10);
  const who = await sha((req.headers.get('cf-connecting-ip') || 'unknown') + '|' + day);
  if ((await hit(env, 'ip:' + who, hour)) > PER_VISITOR_PER_HOUR) {
    console.warn('rate limited');
    return isJson ? json({ ok: false, error: 'rate' }, 429) : page('Please wait a little', 'Too many messages came from this connection in the last hour. Email hello@example.com instead.', 429);
  }

  // 4. clean
  const f = { name: clean(b.name, CAPS.name), email: clean(b.email, CAPS.email).toLowerCase(), website: clean(b.website, CAPS.website), message: clean(b.message, CAPS.message, true), tz: clean(b.tz, CAPS.tz), page: clean(b.page, CAPS.page) };

  // 5. the only rejects
  if (!f.email || !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(f.email)) { console.error('validation reject: field: email'); return isJson ? json({ ok: false, error: 'email', field: 'email' }, 400) : page('One thing to fix', 'Please go back and enter an email address I can reply to.', 400); }
  if (!f.message) { console.error('validation reject: field: message'); return isJson ? json({ ok: false, error: 'message', field: 'message' }, 400) : page('One thing to fix', 'Please go back and write a short message.', 400); }

  // 6. links (the website field is exempt: a link is its purpose)
  const linked = ['name', 'message', 'tz'].find((k) => hasLink(f[k]));
  const id = crypto.randomUUID();
  const ua = clean(req.headers.get('user-agent'), 200), country = clean(req.headers.get('cf-ipcountry'), 4);
  if (linked) {
    console.warn('held: link in field ' + linked);
    await env.DB.prepare('INSERT INTO leads (id, created, name, email, website, message, tz, page, country, ua, status) VALUES (?1,?2,?3,?4,?5,?6,?7,?8,?9,?10,?11)').bind(id, new Date(now).toISOString(), f.name, f.email, f.website, f.message, f.tz, f.page, country, ua, 'held').run();
    return isJson ? json({ ok: true }) : page('Your message was not sent yet', 'Links cannot be sent through this form. Please go back, remove the web link from your message, and press Send again. Put your site address in the website box.', 422);
  }

  // 7. store first, then email in the background
  const emailed = (await hit(env, 'day', Math.floor(now / 86400000))) <= EMAILED_LEADS_PER_DAY;
  await env.DB.prepare('INSERT INTO leads (id, created, name, email, website, message, tz, page, country, ua, status) VALUES (?1,?2,?3,?4,?5,?6,?7,?8,?9,?10,?11)').bind(id, new Date(now).toISOString(), f.name, f.email, f.website, f.message, f.tz, f.page, country, ua, emailed ? 'new' : 'capped').run();
  if (emailed) ctx.waitUntil(sendBoth(env, id, f)); else console.warn('daily email ceiling reached: lead stored, not emailed');
  return done();
}

export default {
  async fetch(req, env, ctx) {
    const url = new URL(req.url);
    if (url.pathname === '/api/lead') {
      try { return await lead(req, env, ctx); } catch (e) { console.error('lead handler failed:', e && e.message); return json({ ok: false, error: 'server' }, 500); }
    }
    if (url.pathname.startsWith('/api/')) return json({ ok: false, error: 'not found' }, 404);
    return env.ASSETS.fetch(req);
  },
};
