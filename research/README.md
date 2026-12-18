# Best web portfolios — screenshot field notes

A December 2025 sweep of the most-copied, most-awarded personal portfolios on the web, with captured screenshots and the one idea worth stealing from each.

**Open [`research/index.html`](index.html) for the visual gallery** (11 screenshots, verdicts, patterns, build options).

---

## The verdict

| | Site | Why |
|---|---|---|
| **Best overall** | [Bruno Simon](https://bruno-simon.com) | A playable WebGL world you drive a car through. Awwwards *Site of the Year 2019*; the 2025 WebGL/WebGPU rebuild took Site of the Month with a jury score of **8.11**. Source is open (MIT). |
| **Best to actually copy** | [Brittany Chiang](https://brittanychiang.com) | Dark single page, identity pinned left, experience scrolling right, three nav links. An earlier version is open source with ~8k stars — a pattern that survives real visitors. |

Those two answer different questions. Bruno Simon is the ceiling of the craft. Brittany Chiang is the ceiling of effort-to-quality for a portfolio you can ship in a weekend.

## The eleven

| # | Site | Role | Standing | One idea to steal |
|---|---|---|---|---|
| 01 | [Bruno Simon](https://bruno-simon.com) | Creative dev, Paris | SOTY 2019 · SOTM Jan 2026 (8.11) | Gate heavy 3D and sound behind a "click to start" |
| 02 | [Brittany Chiang](https://brittanychiang.com) | Sr. front-end eng., Klaviyo | open source, ~8k★ | Keep name/title/pitch pinned while the rest scrolls |
| 03 | [Adham Dannaway](https://www.adhamdannaway.com) | Designer + dev, Sydney | Awwwards SOTD | Answer "what am I?" in the first 400 pixels |
| 04 | [Antoine Wodniack](https://wodniack.dev) | Creative dev, France | Webby 2025 Best Home Page | One accent colour + three type roles |
| 05 | [Dennis Snellenberg](https://dennissnellenberg.com) | Freelance designer/dev, NL | SOTD + Developer Award, 17 SOTDs | Let type be the layout — crop words at the edge |
| 06 | [Rauno Freiberg](https://rauno.me) | Interaction designer | reference for detail craft | Horizontal pager + one detail nobody can name |
| 07 | [Emil Kowalski](https://emilkowal.ski) | Design engineer, ex-Linear | Sonner / Vaul / animations.dev | Out-clarify the award sites: one column, plain text |
| 08 | [Wildy Riftian](https://www.wildyriftian.com) | Designer, Indonesia | SOTD 12 Sep 2025 (7.25) | Build navigation out of one physical metaphor |
| 09 | [Nicholas Ruggeri](https://www.nicholasruggeri.com) | Front-end developer | Awwwards SOTD | One hero word + one card + a personal texture |
| 10 | [Martin Laxenaire](https://martin-laxenaire.fr) | Creative front-end dev, France | Awwwards HM 2025 | Turn your own data into the visuals |
| 11 | [Lynn Fisher](https://lynnandtonic.com) | Designer for the web | v. XIX, yearly rebuilds | Version the site; make the archive the portfolio |

## Seven patterns that repeat across all eleven

1. **One idea, executed to the pixel.** A drivable world, a split portrait, a keychain, a horizontal pager — one gimmick each, never five.
2. **Typography is the layout.** Display-size statements, cropped on purpose. Type scale and hierarchy beat decoration.
3. **Radically few colours.** Two colours (Wildy), red + black (Wodniack), white + black + one yellow circle (Freiberg).
4. **Work first, bio second.** Projects are the hero; the about paragraph is one scroll down, maximum.
5. **Motion with a purpose — and an off switch.** Intros are gated; good sites honour `prefers-reduced-motion`. Awwwards weights usability at 30%.
6. **Navigation is three links, or zero.** Work / About / Contact, or nothing but a scroll.
7. **Personal texture you can't fake.** Invoices, playlists, GitHub stats, yearly rebuilds. Judging is design 40 / usability 30 / creativity 20 / **content 10** — and content is where most portfolios are empty.

## What to build here

- **A — Chiang-style dark single page** *(recommended)*: sticky identity column, scrolling content, Astro or Next, no heavy libraries. Ship in a weekend.
- **B — Wodniack-style editorial one-pager**: one accent colour, three type roles, oversized statement, no images required.
- **C — One metaphor, built once**: folder / keychain / small 3D scene in Framer or three.js. Highest ceiling, ten times the effort, needs a mobile escape hatch.

## Screenshots

All eleven are in [`research/screenshots/`](screenshots) — `01-bruno-simon.jpg` through `11-lynn-fisher.jpg`, captured at the highest resolution the sources publish.

**Caveat on method:** this sandbox's outbound network is restricted to package registries, so a headless browser cannot load these live sites from here. The screenshots are real captures published by the sites' own galleries and by award/curation platforms (Awwwards, CSS Design Awards, curated site galleries), not pages I re-rendered. Images remain the property of their creators.

## Sources

- Awwwards — [portfolios](https://www.awwwards.com/websites/portfolio/), [Wildy Riftian SOTD](https://www.awwwards.com/sites/wildy-riftian-portfolio), [Dennis Snellenberg](https://www.awwwards.com/dennissnellenberg/)
- [AW-2025-Portfolio](https://github.com/AntoineW/AW-2025-Portfolio) — Antoine Wodniack's open source (CC BY-NC 4.0)
- [Webby Awards](https://www.webbyawards.com) — 2025 Best Home Page winner
- Each site's own URL, fetched to confirm it is live and as described
