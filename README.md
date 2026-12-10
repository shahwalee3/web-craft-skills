# Web craft skills for Claude

Eight agent skills for building, checking and launching websites that do not look generated.
Each one was written after doing the job for real on a live site:
[stackworkspace.site](https://stackworkspace.site), a portfolio whose background is a particle
engine written in Rust, served from one Cloudflare Worker with its own contact form.

The skills are small on purpose. Each covers one job, says when to use it, and carries working
code where code helps.

| Skill | Use it to |
|---|---|
| [rust-wasm-canvas-engine](skills/rust-wasm-canvas-engine) | Build particle, fluid and simulation backgrounds in Rust and WebAssembly that hold 60 frames a second on phones. Includes two working engines |
| [ai-search-static-site](skills/ai-search-static-site) | Generate a static site with Markdown copies, structured data, `llms.txt` and honest dates, so Google and AI assistants can both read it. Includes the generator |
| [scroll-showcase-sections](skills/scroll-showcase-sections) | Give every section of a long page its own scroll mechanic instead of a stack of identical panels |
| [motion-bug-hunt](skills/motion-bug-hunt) | Find and fix animation bugs (hover effects that stay after scrolling, invisible reveals, broken sticky sections) by reproducing them in a browser |
| [worker-contact-form](skills/worker-contact-form) | Add a contact form with its own backend: saved to a database first, then emailed, with spam handled without a CAPTCHA. Includes the Worker |
| [cloudflare-worker-site-launch](skills/cloudflare-worker-site-launch) | Move a site from preview to its real domain with automatic deploys, and catch the launch failures that return a clean 200 |
| [design-variants-preview](skills/design-variants-preview) | Build several genuinely different designs on one private address so an owner can compare and choose |
| [site-check-battery](skills/site-check-battery) | Check every page in a real browser at desktop and phone widths and report only what failed |

## Install

Copy the skills you want into your skills folder.

For every project on your machine:

```bash
git clone https://github.com/shahwalee3/web-craft-skills
cp -r web-craft-skills/skills/* ~/.claude/skills/
```

For one project only, copy them into that project's `.claude/skills/` folder instead.

Then ask for the job in plain words ("add a contact form to this site", "why does this hover
preview stay on screen when I scroll"). The skill loads when its description matches.

## How they fit together

A typical site build uses them in this order: `design-variants-preview` to choose a direction,
`ai-search-static-site` and `scroll-showcase-sections` to build it, `rust-wasm-canvas-engine` for
the signature visual, `worker-contact-form` for enquiries, `site-check-battery` and
`motion-bug-hunt` before every release, and `cloudflare-worker-site-launch` to go live.

Each one also works alone.

## Notes

- Code in `assets/` and `scripts/` uses placeholders (`example.com`, `hello@example.com`,
  `<your-d1-database-id>`). Replace them before use.
- The skills describe Cloudflare Workers, GSAP and plain Rust because that is what they were
  proven on. The methods carry over to other hosts and libraries.

## Author

Shah Walee builds websites, automations and Rust and WebAssembly features for clients worldwide.
See the work at [stackworkspace.site](https://stackworkspace.site).

Found a mistake or have a better pattern? Open an issue or a pull request.

## Licence

MIT. See [LICENSE](LICENSE).
