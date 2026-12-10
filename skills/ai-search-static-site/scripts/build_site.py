"""Build the real site into ./site from tools/site_content.py.

    python tools/build_site.py            production files (open robots.txt, indexable)
    python tools/build_site.py --preview  same pages, but robots.txt and a header keep the
                                          preview address out of search engines

Writes, for every page: <slug>.html (flat, so the address has no trailing slash), <slug>.md
(Markdown mirror for AI readers), plus sitemap.xml, robots.txt, llms.txt, _headers, 404.html.
Page dates live in tools/page-dates.json: a page's "modified" date moves only when its content does.
"""
import datetime
import hashlib
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import site_content as C  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "site")
LEDGER = os.path.join(ROOT, "tools", "page-dates.json")
PREVIEW = "--preview" in sys.argv
TODAY = datetime.date.today().isoformat()

PAL = [("#06080f", "#7aa2ff"), ("#0a0d14", "#e8edf7"), ("#170c02", "#ff9a3d"), ("#04130d", "#5ff0b0"), ("#10081c", "#b79cff"), ("#150610", "#ff7ab0"), ("#04121a", "#5fd4ff")]
ARROW = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>'
LOGO = '<svg class="logo" viewBox="0 0 40 40" aria-hidden="true"><path d="M20 22 34 28 20 34 6 28Z"/><path d="M20 14 34 20 20 26 6 20Z"/><path d="M20 6 34 12 20 18 6 12Z"/></svg>'
AI_BOTS = "GPTBot,OAI-SearchBot,ChatGPT-User,ClaudeBot,Claude-User,Claude-SearchBot,Claude-Web,anthropic-ai,PerplexityBot,Perplexity-User,Googlebot,Google-Extended,GoogleOther,Google-CloudVertexBot,Bingbot,MicrosoftPreview,Applebot,Applebot-Extended,Meta-ExternalAgent,Meta-ExternalFetcher,FacebookBot,Amazonbot,NovaAct,MistralAI-User,cohere-ai,cohere-training-data-crawler,Bytespider,TikTokSpider,DuckDuckBot,DuckAssistBot,AI2Bot,Ai2Bot-Dolma,CCBot,YouBot,Kagibot,Diffbot,Timpibot,omgili,omgilibot,Webzio-Extended,PetalBot,PanguBot,ICC-Crawler,LinerBot,QualifiedBot,Devin,Operator".split(",")
LINK = re.compile(r"\[([^\]]+)\]\(((?:/|https?://|mailto:)[^)]*)\)")


def url(slug):
    return C.DOMAIN + ("/" + slug if slug else "")


def esc(s):
    return html.escape(str(s), quote=False)


def rich(s):
    """Escape text, then turn [label](/path) into a link."""
    return LINK.sub(lambda m: '<a href="%s">%s</a>' % (m.group(2), m.group(1)), esc(s))


def plain(s):
    return LINK.sub(lambda m: m.group(1), str(s))


def md_abs(s):
    return LINK.sub(lambda m: "[%s](%s)" % (m.group(1), C.DOMAIN + m.group(2) if m.group(2).startswith("/") else m.group(2)), str(s))


def asset_v(name):
    with open(os.path.join(OUT, "assets", name), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:10]


def img_size(name):
    try:
        from PIL import Image
        with Image.open(os.path.join(OUT, "assets", "work", name)) as im:
            return im.size
    except Exception:
        return (1440, 1080)


# ---------------------------------------------------------------- sections -> HTML
def attrs(i, word="", side=""):
    bg, fg = PAL[i % len(PAL)]
    return 'data-word="%s" data-side="%s" data-bg="%s" data-fg="%s"' % (esc(word), side, bg, fg)


def btn(label, href, style=""):
    return '<a class="btn %s" href="%s"><span>%s</span>%s</a>' % (style, href, esc(label), ARROW)


def render_section(s, i, page, state):
    t = s["t"]
    if t == "hero":
        crumbs = ""
        if s.get("crumbs"):
            crumbs = '<nav class="crumbs" aria-label="Breadcrumb">' + " / ".join('<a href="%s">%s</a>' % (h, esc(n)) for n, h in s["crumbs"]) + " / <span>%s</span></nav>" % esc(page["h1short"])
        acts = "".join(btn(*a) for a in s.get("acts", []))
        hint = '<span class="hint">%s</span>' % esc(s["hint"]) if s.get("hint") else ""
        by = "" if page["type"] == "home" else '<p class="byline">By <a href="/about">%s</a>. Updated <time datetime="%s">%s</time>.</p>' % (C.NAME, page["modified"], nice_date(page["modified"]))
        return '<section class="ch hero" %s><div class="col wide">%s<h1 class="rv">%s</h1><p class="lead">%s</p><div class="acts">%s%s</div>%s</div></section>' % (
            attrs(i, s.get("word", ""), s.get("side", "right")), crumbs, esc(s["h1"]), rich(s["lead"]), acts, hint, by)
    if t == "chap":
        state["flip"] = not state.get("flip", False)
        text_side = "left" if state["flip"] else "right"
        word_side = "right" if state["flip"] else "left"
        body = "".join("<p>%s</p>" % rich(p) for p in s.get("p", []))
        if s.get("ticks"):
            body += '<ul class="ticks">' + "".join("<li><span>%s</span></li>" % rich(x) for x in s["ticks"]) + "</ul>"
        if s.get("tags"):
            body += '<div class="tagrow">' + "".join("<span>%s</span>" % esc(x) for x in s["tags"]) + "</div>"
        if s.get("quote"):
            body += "<blockquote>%s<cite>%s</cite></blockquote>" % (esc(s["quote"][0]), esc(s["quote"][1]))
        if s.get("link"):
            body += '<div class="acts">%s</div>' % btn(s["link"][0], s["link"][1], "ghost")
        return '<section class="ch" %s><div class="col %s"><h2 class="rv">%s</h2>%s</div></section>' % (attrs(i, s["word"], word_side), text_side, esc(s["h2"]), body)
    if t == "end":
        return '<section class="ch end" id="contact" %s><div class="col center"><h2 class="rv">%s</h2><p>%s</p>%s</div></section>' % (
            attrs(i, s.get("word", ""), "top"), esc(s["h2"]), rich(s["p"]), '<a class="btn big" href="%s"><span>%s</span>%s</a>' % (s["btn"][1], esc(s["btn"][0]), ARROW))
    # sections that are chapters of their own: the particles take part in each one
    k = s["kind"]
    h2 = '<h2 class="rv">%s</h2>' % esc(s["h2"]) + ("<p>%s</p>" % rich(s["p"]) if s.get("p") else "")
    if k == "nums":      # pinned: the particles form each number in turn as you scroll
        lis = "".join('<li data-w="%s%s"><b>%s%s</b><span>%s</span></li>' % (n, suf, n, suf, esc(lab)) for n, suf, lab in s["items"])
        return '<section class="ch count" %s><div class="pin"><div class="col left">%s<ol class="countlist">%s</ol></div></div></section>' % (attrs(i, "%s%s" % s["items"][0][:2], "right"), h2, lis)
    if k == "steps":     # cards that stack as you scroll; the particles show the step number
        lis = "".join('<li style="--i:%d"><h3>%s</h3><p>%s</p></li>' % (n, esc(a), rich(b)) for n, (a, b) in enumerate(s["items"]))
        return '<section class="ch stk" %s><div class="col left bare"><div class="pane">%s</div><ol class="stack">%s</ol></div></section>' % (attrs(i, "01", "right"), h2, lis)
    if k == "quotes":    # one review at a time
        figs = "".join('<figure%s><blockquote>%s</blockquote><cite>%s</cite></figure>' % (' class="on"' if n == 0 else "", esc(q), esc(c)) for n, (q, c) in enumerate(s["items"]))
        return '<section class="ch" %s><div class="col right spot">%s<div class="q">%s</div><div class="dots"></div></div></section>' % (attrs(i, "\u2605\u2605\u2605\u2605\u2605", "left"), h2, figs)
    if k == "faq":       # the question mark is made of particles
        body = '<div class="faq">' + "".join("<details><summary>%s</summary><p>%s</p></details>" % (esc(q), rich(a)) for q, a in s["items"]) + "</div>"
        return '<section class="ch" %s><div class="col right faqcol">%s%s</div></section>' % (attrs(i, "?", "left"), h2, body)
    if k == "table" and s["table"].get("zones"):   # regions: pick one and the particles spell it, with the time there now
        tb = s["table"]
        lis = "".join('<li data-w="%s" data-tz="%s" data-city="%s"%s><button type="button"><b>%s</b><span class="hrs">%s</span><span class="how">%s <span class="now"></span></span></button></li>' % (
            z[0], z[1], z[2], ' class="on"' if n == 0 else "", esc(r[0]), esc(r[1]), esc(r[2])) for n, (z, r) in enumerate(zip(tb["zones"], tb["rows"])))
        return '<section class="ch" %s><div class="col left">%s<ul class="zones">%s</ul></div></section>' % (attrs(i, tb["zones"][0][0], "right"), h2, lis)
    if k == "form":      # contact form; posts to /api/lead (src/worker.js). Works with scripts off too.
        return ('<section class="ch auto" id="write" %s><div class="panel formpanel">%s'
                '<form id="lead" action="/api/lead" method="post" novalidate>'
                '<div class="frow"><label>Your name<input name="name" type="text" maxlength="100" autocomplete="name"></label>'
                '<label>Email<input name="email" type="email" maxlength="200" autocomplete="email" required></label></div>'
                '<label>Website or account <i>(optional)</i><input name="website" type="text" maxlength="200" autocomplete="url" placeholder="yoursite.com, or the tool: GoHighLevel, Stripe, Shopify"></label>'
                '<label>What is broken, or what do you want built?<textarea name="message" rows="6" maxlength="4000" required></textarea></label>'
                '<div class="hp" aria-hidden="true"><label>Company website<input name="company_website" type="text" tabindex="-1" autocomplete="off"></label></div>'
                '<div class="acts"><button class="btn" type="submit"><span>Send message</span>%s</button><p class="fstatus" role="status" aria-live="polite"></p></div>'
                '<p class="fnote">I reply by email. Your details are used only to answer you: see the <a href="/privacy">privacy page</a>. You can also write to <a href="mailto:%s">%s</a>.</p>'
                '<div class="fdone" hidden tabindex="-1"><h3>Sent. Thank you.</h3><p>Your message reached me and a confirmation is on its way to your inbox. I reply with the first thing I would check and a fixed price, usually the same day.</p></div>'
                '</form></div></section>') % (attrs(i), h2, ARROW, C.EMAIL, C.EMAIL)
    if k == "say":       # one paragraph whose words light up with the scroll
        return '<section class="ch words" %s><div class="col full"><h2 class="saylabel">%s</h2><p class="say">%s</p></div></section>' % (attrs(i), esc(s["h2"]), esc(s["text"]))
    if k == "term":      # a terminal that answers real questions; the particles spell the subject
        chips = "".join('<button type="button" data-w="%s" data-k="%s" data-a="%s">%s</button>' % (esc(w), esc(keys), html.escape(a, quote=True), esc(q)) for q, w, keys, a in s["items"])
        return ('<section class="ch" %s><div class="col right termcol">%s<div class="term" data-fallback="%s"><div class="tbar"><i></i><i></i><i></i><span>shah@mysite ~</span></div>'
                '<div class="tout" aria-live="polite"><p class="sys">Ready. Pick a question below or type one.</p></div>'
                '<form class="tin"><span aria-hidden="true">$</span><input type="text" name="q" aria-label="Type a question" placeholder="type a question" autocomplete="off" spellcheck="false"></form></div>'
                '<div class="chips">%s</div></div></section>') % (attrs(i, ">_", "left"), h2, html.escape(s["fallback"], quote=True), chips)
    if k == "own":       # a diagram that draws itself: boxes are HTML, the wires are drawn by /assets/show.js
        nodes = "".join('<div class="node n-%s" data-id="%s"><b>%s</b><span>%s</span>%s</div>' % (nid, nid, esc(a), esc(b), "<i>yours</i>" if mine else "") for nid, a, b, mine in s["nodes"])
        return '<section class="ch auto own" %s><div class="col full"><div class="pane ownhead">%s</div><div class="owngrid" data-links="%s"><svg class="wires" aria-hidden="true"></svg>%s</div></div></section>' % (attrs(i), h2, ",".join(s["links"]), nodes)
    if k == "work" and s.get("gallery"):   # pinned: the projects pass sideways and the particles spell each name
        slides = ['<div class="slide intro">%s</div>' % h2]
        for n, w in enumerate(C.WORK, 1):
            wd, ht = img_size(w["img"] + ".jpg")
            slides.append('<article class="slide" data-w="%s"><a class="shot" href="%s" rel="noopener" data-cursor="Visit"><picture><source srcset="/assets/work/%s.webp" type="image/webp"><img src="/assets/work/%s.jpg" alt="%s website, built by Your Name" width="%d" height="%d" loading="lazy" decoding="async"></picture></a><div><span class="n">%02d / %02d</span><h3>%s</h3><p>%s</p><p class="built">%s</p></div></article>' % (
                esc(w["name"].split()[0]), w["url"], w["img"], w["img"], esc(w["name"]), wd, ht, n, len(C.WORK), esc(w["name"]), esc(w["did"]), esc(w["stack"])))
        slides.append('<div class="slide outro"><h3>Each of these has its own page of detail.</h3><div class="acts">%s</div></div>' % btn(s["link"][0], s["link"][1]))
        return '<section class="ch gal" %s><div class="pin"><div class="track">%s</div></div></section>' % (attrs(i, "Work", "top"), "".join(slides))
    if k == "lab":       # pinned: the background engine itself changes as you scroll
        lis = []
        for n, (eng, name, text) in enumerate(s["items"]):
            extra = '<label class="slider"><span>Particles <output>16,000</output></span><input type="range" min="2000" max="60000" step="1000" value="16000" aria-label="Number of particles"></label>' if not eng else ""
            lis.append('<li data-eng="%s"%s><b>%s</b><span class="how">%s</span>%s</li>' % (eng, ' class="on"' if n == 0 else "", esc(name), esc(text), extra))
        return '<section class="ch lab" %s><div class="pin"><div class="col left">%s<ol class="englist">%s</ol></div></div></section>' % (attrs(i, "Rust", "right"), h2, "".join(lis))
    head = '<h2 class="rv">%s</h2>' % esc(s["h2"]) + ("<p>%s</p>" % rich(s["p"]) if s.get("p") else "")
    body = ""
    if k == "nums":
        body = '<div class="nums">' + "".join('<div><b data-n="%s" data-suf="%s">%s%s</b><span>%s</span></div>' % (n, suf, n, suf, esc(lab)) for n, suf, lab in s["items"]) + "</div>"
    elif k == "cards":
        cls = "cards two" if s.get("cols") == 2 else "cards"
        out = []
        for n, item in enumerate(s["items"], 1):
            title, text, href = item[:3]
            word = item[3] if len(item) > 3 else ""
            inner = '<h3>%s</h3><p>%s</p>' % (esc(title), rich(text) if not href else esc(plain(text)))
            if href:
                out.append('<a class="card" href="%s" data-cursor="%s"%s><span class="n">%02d%s</span>%s<span class="go">Read more %s</span></a>' % (
                    href, s.get("cursor", "Open"), ' data-form="%s"' % esc(word) if word else "", n, " / " + esc(word) if word else "", inner, ARROW))
            else:
                out.append('<div class="card">%s</div>' % inner)
        body = '<div class="%s">%s</div>' % (cls, "".join(out))
    elif k == "steps":
        body = '<ol class="steps">' + "".join("<li><h3>%s</h3><p>%s</p></li>" % (esc(a), rich(b)) for a, b in s["items"]) + "</ol>"
    elif k == "table":
        tb = s["table"]
        body = '<div class="tw"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (
            "".join('<th scope="col">%s</th>' % esc(h) for h in tb["head"]),
            "".join("<tr>" + "".join("<td>%s</td>" % rich(c) for c in r) + "</tr>" for r in tb["rows"]))
    elif k == "faq":
        body = '<div class="faq">' + "".join("<details><summary>%s</summary><p>%s</p></details>" % (esc(q), rich(a)) for q, a in s["items"]) + "</div>"
    elif k == "quotes":
        body = '<div class="quotes">' + "".join("<figure><blockquote>%s</blockquote><cite>%s</cite></figure>" % (esc(q), esc(c)) for q, c in s["items"]) + "</div>"
    elif k == "work":
        rows = "".join('<a href="%s" rel="noopener" data-img="%s" data-cursor="Visit"><b>%s</b><span>%s</span></a>' % (w["url"], w["img"], esc(w["name"]), esc(w["short"])) for w in C.WORK)
        body = '<div class="wl">%s</div><div class="acts">%s</div>' % (rows, btn(s["link"][0], s["link"][1], "ghost"))
    elif k == "cases":
        out = []
        for n, w in enumerate(C.WORK):
            wd, ht = img_size(w["img"] + ".jpg")
            out.append('<article class="case%s"><a class="shot" href="%s" rel="noopener" data-cursor="Visit"><picture><source srcset="/assets/work/%s.webp" type="image/webp"><img src="/assets/work/%s.jpg" alt="%s website, built by Your Name" width="%d" height="%d" loading="lazy" decoding="async"></picture></a><div><h3>%s</h3><p>%s</p><dl><dt>Built with</dt><dd>%s</dd><dt>Live at</dt><dd><a href="%s" rel="noopener">%s</a></dd></dl></div></article>' % (
                " flip" if n % 2 else "", w["url"], w["img"], w["img"], esc(w["name"]), wd, ht, esc(w["name"]), esc(w["did"]), esc(w["stack"]), w["url"], esc(re.sub(r"^https?://(www\.)?", "", w["url"]))))
        body = '<div style="display:grid;gap:9vh;margin-top:6vh">%s</div>' % "".join(out)
    return '<section class="ch auto" %s><div class="panel">%s%s</div></section>' % (attrs(i), head, body)


# ---------------------------------------------------------------- sections -> Markdown
def md_section(s):
    t = s["t"]
    o = []
    if t == "hero":
        o += [md_abs(s["lead"]), ""]
        return o
    o += ["## " + s["h2"], ""]
    if t == "chap":
        for p in s.get("p", []):
            o += [md_abs(p), ""]
        o += ["- " + md_abs(x) for x in s.get("ticks", [])]
        if s.get("quote"):
            o += ["", '> "%s" (%s)' % s["quote"]]
        if s.get("link"):
            o += ["", "[%s](%s)" % (s["link"][0], C.DOMAIN + s["link"][1])]
    elif t == "end":
        o += [md_abs(s["p"]), "", "Email: " + C.EMAIL]
    else:
        if s.get("p"):
            o += [md_abs(s["p"]), ""]
        k = s["kind"]
        if k == "nums":
            o += ["- %s%s %s" % (n, suf, lab) for n, suf, lab in s["items"]]
        elif k == "cards":
            for title, text, href in [i[:3] for i in s["items"]]:
                o.append("- **%s**: %s%s" % (title, md_abs(text), " [Read more](%s)" % (C.DOMAIN + href) if href else ""))
        elif k == "steps":
            o += ["%d. **%s** %s" % (n, a, md_abs(b)) for n, (a, b) in enumerate(s["items"], 1)]
        elif k == "table":
            tb = s["table"]
            o.append("| " + " | ".join(h or " " for h in tb["head"]) + " |")
            o.append("|" + "---|" * len(tb["head"]))
            o += ["| " + " | ".join(md_abs(c) for c in r) + " |" for r in tb["rows"]]
        elif k == "faq":
            for q, a in s["items"]:
                o += ["### " + q, "", md_abs(a), ""]
        elif k == "quotes":
            o += ['- "%s" (%s)' % (q, c) for q, c in s["items"]]
        elif k == "form":
            o += ["The contact form asks for your name, your email, your website or account (optional) and your message. Email: " + C.EMAIL]
        elif k == "say":
            o += [s["text"]]
        elif k == "term":
            for q, _, _, a in s["items"]:
                o += ["### " + q, "", a, ""]
        elif k == "own":
            o += ["- **%s**: %s%s" % (a, b, " (yours)" if mine else "") for _, a, b, mine in s["nodes"]]
        elif k == "lab":
            o += ["- **%s**: %s" % (name, text) for _, name, text in s["items"]]
        elif k in ("work", "cases"):
            for w in C.WORK:
                o.append("- **[%s](%s)**: %s Built with: %s." % (w["name"], w["url"], w["did"], w["stack"]))
    o.append("")
    return o


MD_FOOT = ["---", "", "%s is a freelance developer in %s, working with clients in the United States, the United Kingdom, Europe, the UAE and Australia." % (C.NAME, C.CITY), "",
           "- Services: %s/services" % C.DOMAIN, "- Work: %s/work" % C.DOMAIN, "- About: %s/about" % C.DOMAIN, "- Contact: %s/contact (email %s)" % (C.DOMAIN, C.EMAIL), ""]


# ---------------------------------------------------------------- structured data
def person():
    p = {"@type": "Person", "@id": C.DOMAIN + "/#person", "name": C.NAME, "url": C.DOMAIN + "/about", "jobTitle": "Freelance developer",
         "description": "Freelance developer with seven years of experience in websites, GoHighLevel automation, Cloudflare Workers, Rust and AI automation with Claude.",
         "address": {"@type": "PostalAddress", "addressLocality": C.CITY, "addressCountry": C.COUNTRY},
         "knowsAbout": ["GoHighLevel", "A2P 10DLC", "Cloudflare Workers", "GitHub", "Stripe", "Rust", "WebAssembly", "Claude", "AI automation", "Technical SEO", "Generative engine optimisation", "JavaScript", "SQL"],
         "knowsLanguage": ["en", "ur"]}
    if C.SAME_AS:
        p["sameAs"] = C.SAME_AS
    return p


def jsonld(page):
    u = url(page["slug"])
    g = [person(), {"@type": "WebSite", "@id": C.DOMAIN + "/#website", "url": C.DOMAIN, "name": C.NAME, "inLanguage": "en", "publisher": {"@id": C.DOMAIN + "/#person"}}]
    wp = {"@type": "ProfilePage" if page["type"] == "about" else "WebPage", "@id": u + "#webpage", "url": u, "name": page["title"], "description": page["desc"], "inLanguage": "en",
          "isPartOf": {"@id": C.DOMAIN + "/#website"}, "author": {"@id": C.DOMAIN + "/#person"}, "datePublished": page["published"], "dateModified": page["modified"]}
    if page["type"] in ("about", "home"):
        wp["mainEntity"] = {"@id": C.DOMAIN + "/#person"}
    g.append(wp)
    hero = page["sections"][0]
    if hero.get("crumbs"):
        items = [{"@type": "ListItem", "position": n, "name": nm, "item": url(h.strip("/"))} for n, (nm, h) in enumerate(hero["crumbs"], 1)]
        items.append({"@type": "ListItem", "position": len(items) + 1, "name": page["h1short"], "item": u})
        g.append({"@type": "BreadcrumbList", "@id": u + "#breadcrumb", "itemListElement": items})
    if page["type"] == "service":
        g.append({"@type": "Service", "@id": u + "#service", "name": page["service"], "serviceType": page["service"], "description": page["desc"], "url": u,
                  "provider": {"@id": C.DOMAIN + "/#person"}, "areaServed": [{"@type": "Country", "name": a} for a in C.AREAS]})
    faqs = [qa for s in page["sections"] if s.get("kind") == "faq" for qa in s["items"]]
    if faqs:
        g.append({"@type": "FAQPage", "@id": u + "#faq", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": plain(a)}} for q, a in faqs]})
    return json.dumps({"@context": "https://schema.org", "@graph": g}, ensure_ascii=False, separators=(",", ":"))


def nice_date(iso):
    d = datetime.date.fromisoformat(iso)
    return "%d %s %d" % (d.day, d.strftime("%B"), d.year)


# ---------------------------------------------------------------- page shell
def shell(page, main, v):
    u = url(page["slug"])
    md = "/" + (page["slug"] or "index") + ".md"
    nav = "".join('<a href="%s"%s>%s</a>' % (h, ' aria-current="page"' if h == page.get("nav") else "", n) for n, h in C.NAV)
    og = '<meta property="og:image" content="%s/assets/og.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:image" content="%s/assets/og.jpg">' % (C.DOMAIN, C.DOMAIN) if os.path.exists(os.path.join(OUT, "assets", "og.jpg")) else ""
    svc = "".join('<a href="%s">%s</a>' % (h, esc(t)) for t, _, h, _ in C.SERVICES)
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
<meta name="description" content="%(desc)s">
<meta name="robots" content="index, follow">
<meta name="author" content="%(name)s">
<link rel="canonical" href="%(u)s">
<link rel="alternate" type="text/markdown" href="%(md)s">
<meta property="og:type" content="website"><meta property="og:site_name" content="%(name)s"><meta property="og:title" content="%(title)s"><meta property="og:description" content="%(desc)s"><meta property="og:url" content="%(u)s"><meta property="og:locale" content="en_US">%(og)s
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="%(title)s"><meta name="twitter:description" content="%(desc)s">
<meta name="theme-color" content="#06080f">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="preload" href="/assets/fonts/sora.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/site.css?v=%(vc)s">
<script type="application/ld+json">%(ld)s</script>
</head>
<body class="%(cls)s">
<a class="skip" href="#main">Skip to content</a>
<canvas id="field" aria-hidden="true"></canvas>%(labcv)s
<div class="cursor" aria-hidden="true"><i></i></div>
<header class="top">
 <a class="brand" href="/" aria-label="%(name)s, home">%(logo)s<b>%(name)s</b></a>
 <nav aria-label="Main">%(nav)s</nav>
 <a class="cta" href="/contact"><span>Send a project</span></a>
 <button class="menu" type="button" aria-expanded="false" aria-label="Menu">Menu</button>
</header>
<div class="hud" aria-hidden="true"><span>Rust + WebAssembly</span><span id="hn"></span><span id="hf"></span><span id="hk"></span></div>
<div class="rail" aria-hidden="true"><i></i></div>
<main id="main">
%(main)s
</main>
<footer>
 <div class="fgrid">
  <div><a class="brand" href="/" aria-label="%(name)s, home">%(logo)s<b>%(name)s</b></a><p style="margin-top:16px">One line about who you are and what you do.</p></div>
  <div><h2>Services</h2>%(svc)s</div>
  <div><h2>Site</h2><a href="/">Home</a><a href="/services">All services</a><a href="/work">Work</a><a href="/about">About</a><a href="/contact">Contact</a><a href="/privacy">Privacy</a></div>
  <div><h2>Contact</h2><a href="mailto:%(email)s">%(email)s</a>%(profiles)s<p style="margin-top:10px">Karachi, Pakistan (UTC+5). Replies usually the same day.</p></div>
 </div>
 <div class="fine"><span>&copy; %(year)s %(name)s. All rights reserved.</span><span>The particles on this site are simulated in Rust.</span></div>
</footer>
<script src="/assets/vendor/gsap.min.js" defer></script>
<script src="/assets/vendor/ScrollTrigger.min.js" defer></script>
<script src="/assets/vendor/SplitText.min.js" defer></script>
<script src="/assets/vendor/ScrambleTextPlugin.min.js" defer></script>
<script src="/assets/vendor/lenis.min.js" defer></script>
<script src="/assets/site.js?v=%(vj)s" defer></script>%(show)s
</body>
</html>
""" % dict(title=esc(page["title"]), desc=html.escape(page["desc"], quote=True), name=C.NAME, u=u, md=md, og=og, vc=v["css"], vj=v["js"], ld=jsonld(page).replace("</", "<\\/"),
           show=('\n<script src="/assets/show.js?v=%s" defer></script>' % asset_v("show.js") if page["type"] == "home" else "") +
                ('\n<script src="/assets/form.js?v=%s" defer></script>' % asset_v("form.js") if any(s.get("kind") == "form" for s in page["sections"]) else ""),
           profiles="".join('<a href="%s" rel="noopener me">%s</a>' % (u, n) for n, u in C.PROFILES),
           labcv='\n<canvas id="lab" aria-hidden="true"></canvas>' if page["type"] == "home" else "",
           cls="home" if page["type"] == "home" else "inner", logo=LOGO, nav=nav, main=main, svc=svc, email=C.EMAIL, year=TODAY[:4])


def write(rel, text):
    p = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def main():
    ledger = json.load(open(LEDGER, encoding="utf-8")) if os.path.exists(LEDGER) else {}
    v = {"css": asset_v("site.css"), "js": asset_v("site.js")}
    words = 0
    for page in C.PAGES:
        key = "/" + page["slug"]
        page["h1short"] = page["sections"][0]["h1"].rstrip(".")
        if page["type"] == "service":
            page["h1short"] = page["service"]
        # the hash covers the words only, so a date or asset version never moves a date
        digest = hashlib.sha256(json.dumps([page["title"], page["desc"], page["sections"]], sort_keys=True, default=str).encode()).hexdigest()[:16]
        row = ledger.get(key) or {"published": TODAY, "modified": TODAY, "hash": digest}
        if row["hash"] != digest:
            row.update(modified=TODAY, hash=digest)
        ledger[key] = row
        page["published"], page["modified"] = row["published"], row["modified"]
        state = {}
        main_html = "\n".join(render_section(s, i, page, state) for i, s in enumerate(page["sections"]))
        # last chapter on every page: the name, made of particles
        main_html += '\n<section class="ch sign" %s><p class="hint">The name is made of particles. Click it.</p></section>' % attrs(len(page["sections"]), C.NAME, "center")
        if any(s.get("kind") == "work" and not s.get("gallery") for s in page["sections"]):  # outside the panels: a blurred panel would trap a fixed element
            main_html += '\n<div class="peek" aria-hidden="true"><img id="peek" src="/assets/work/%s.webp" alt="" width="1440" height="1080" loading="lazy"></div>' % C.WORK[0]["img"]
        write((page["slug"] or "index") + ".html", shell(page, main_html, v))
        md = ["# " + page["title"], "> " + page["desc"], "Canonical page: " + url(page["slug"]), "", "# " + page["sections"][0]["h1"], ""]
        for s in page["sections"]:
            md += md_section(s)
        md += ["By %s. Updated %s." % (C.NAME, nice_date(page["modified"])), ""] + MD_FOOT
        write((page["slug"] or "index") + ".md", "\n".join(md))
        words += len(re.sub(r"<[^>]+>", " ", main_html).split())
    json.dump(ledger, open(LEDGER, "w", encoding="utf-8", newline="\n"), indent=1, sort_keys=True)

    # 404
    nf = dict(slug="404", nav="", type="inner", title="Page not found | " + C.NAME, desc="This page does not exist.", published=TODAY, modified=TODAY, h1short="Not found",
              sections=[dict(t="hero", h1="That page is not here.", lead="The address may have changed. The links below will get you where you were going.")])
    body = '<section class="ch hero" %s><div class="col wide"><h1 class="rv">That page is not here.</h1><p class="lead">The address may have changed. Start again from the home page, or go straight to the services.</p><div class="acts">%s%s</div></div></section>' % (attrs(0, "404", "right"), btn("Home", "/"), btn("Services", "/services", "ghost"))
    write("404.html", shell(nf, body, v).replace('content="index, follow"', 'content="noindex, follow"').replace('<link rel="alternate" type="text/markdown" href="/404.md">\n', ""))

    write("favicon.svg", '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40"><rect width="40" height="40" rx="9" fill="#06080f"/><g fill="none" stroke="#7aa2ff" stroke-width="1.8" stroke-linejoin="round"><path d="M20 22 34 28 20 34 6 28Z"/><path d="M20 14 34 20 20 26 6 20Z"/><path d="M20 6 34 12 20 18 6 12Z" fill="#7aa2ff"/></g></svg>\n')

    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm += ["<url><loc>%s</loc><lastmod>%s</lastmod></url>" % (url(p["slug"]), p["modified"]) for p in C.PAGES]
    write("sitemap.xml", "\n".join(sm + ["</urlset>", ""]))

    if PREVIEW:
        write("robots.txt", "# Preview address. The real site is %s\nUser-agent: *\nDisallow: /\n" % C.DOMAIN)
    else:
        rb = ["# %s. Every crawler is welcome, AI crawlers included." % C.DOMAIN, "# Page list for AI systems: %s/llms.txt" % C.DOMAIN, "", "User-agent: *", "Allow: /", ""]
        for b in AI_BOTS:
            rb += ["User-agent: " + b, "Allow: /", ""]
        write("robots.txt", "\n".join(rb + ["Sitemap: %s/sitemap.xml" % C.DOMAIN, ""]))

    ll = ["# " + C.NAME, "", "> Freelance developer in %s with seven years of experience. GoHighLevel automation and API work, A2P 10DLC registration, websites on GitHub and Cloudflare, custom web apps with Stripe and member logins, Rust and WebAssembly, AI automation with Claude, and technical SEO. Works with clients in the United States, the United Kingdom, Europe, the UAE and Australia." % C.CITY, "",
          "Contact: %s" % C.EMAIL, "", "## Pages", ""]
    ll += ["- [%s](%s): %s" % (p["title"].split(" | ")[0], url(p["slug"]), p["desc"]) for p in C.PAGES]
    ll += ["", "## Docs", "", "Markdown copies of every page:", ""]
    ll += ["- [%s](%s/%s.md)" % (p["title"].split(" | ")[0], C.DOMAIN, p["slug"] or "index") for p in C.PAGES]
    write("llms.txt", "\n".join(ll + [""]))

    hd = ["/*.md", "  Content-Type: text/markdown; charset=utf-8", "  X-Robots-Tag: noindex, follow", '  Link: <%s/:splat>; rel="canonical"' % C.DOMAIN, "",
          "/index.md", "  ! Link", '  Link: <%s>; rel="canonical"' % C.DOMAIN, "",
          "/assets/fonts/*", "  Cache-Control: public, max-age=31536000, immutable", "", "/assets/vendor/*", "  Cache-Control: public, max-age=31536000, immutable", "",
          "/assets/work/*", "  Cache-Control: public, max-age=2592000", "",
          "/*", "  X-Content-Type-Options: nosniff", "  Referrer-Policy: strict-origin-when-cross-origin", "  X-Frame-Options: DENY",
          "  Permissions-Policy: camera=(), microphone=(), geolocation=(), interest-cohort=()",
          "  Content-Security-Policy: default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"]
    if PREVIEW:
        hd.append("  X-Robots-Tag: noindex")
    write("_headers", "\n".join(hd + [""]))
    print("%d pages, about %d words, %s build" % (len(C.PAGES), words, "PREVIEW" if PREVIEW else "production"))


if __name__ == "__main__":
    main()
