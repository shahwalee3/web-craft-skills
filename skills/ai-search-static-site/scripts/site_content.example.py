"""Example content file. Copy to site_content.py beside build_site.py and replace everything.

build_site.py reads these names. Links inside text use [label](/path). Every fact must be true.
"""

DOMAIN = "https://example.com"          # no trailing slash
NAME = "Your Name"
EMAIL = "hello@example.com"
CITY = "Your City"
COUNTRY = "US"                          # two-letter country code
PROFILES = [("GitHub", "https://github.com/your-account")]
SAME_AS = [u for _, u in PROFILES]
AREAS = ["United States", "United Kingdom"]

NAV = [("Services", "/services"), ("Work", "/work"), ("Contact", "/contact")]

# (slug, name, one-line description): used for Service structured data and the services list
SERVICES = [("websites", "Websites", "Fast static websites that search engines and AI assistants can read.")]

# Projects shown on the work page
WORK = [dict(name="Example project", url="https://example.org", img="example", short="What it is", did="What you did, in two sentences.")]

PAGES = [
    dict(slug="", nav="Home", type="home",
         title="Your Name | What you do",
         desc="One or two sentences that answer who you are and what you offer.",
         sections=[
             dict(t="hero", h1="What you do, said plainly.", lead="A two-sentence direct answer to the question this page is for.",
                  acts=[("Write to me", "/contact")]),
             dict(t="panel", kind="faq", h2="Questions people ask.", items=[
                 ("How long does a site take?", "State the real range and what changes it."),
             ]),
             dict(t="end", word="Start", h2="Ready when you are.", p="Write to me at " + EMAIL + ".", btn=("Write to me", "/contact")),
         ]),
]
