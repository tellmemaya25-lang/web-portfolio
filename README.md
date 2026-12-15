# web-portfolio

Static HTML, CSS, JavaScript, and GSAP recreation of the **Jeremiah Sabihon** light-mode portfolio hero (`Light mode.png`), featuring:

- Dual-layer GSAP staggered slot-machine text hover animations on navigation links (`About`, `Works`, `Contact`), display headings (`JEREMIAH` / `SABIHON`, including the embedded monogram inside `O`), and pill CTA buttons.
- Top-left pill navigation with the custom monogram, active state indicators, and a light/dark mode toggle (defaults to Light mode).
- Hand-drawn mascot perched above `H` with an independently animated lightbulb (`assets/bulb.png`) that glows and bounces on hover/click.
- Six-card ascending stacked showcase with smooth GSAP hover peeking, click focus/selection, and `Works` ripple motion.
- Minimalist contact dialog triggered from `Contact` or `Contact me` (front-end preview ready to wire to a backend/form endpoint).

## Run locally

Serve the repository root with any static HTTP server, for example:

```bash
python3 -m http.server 8000
```

Then open `http://localhost:8000`.
