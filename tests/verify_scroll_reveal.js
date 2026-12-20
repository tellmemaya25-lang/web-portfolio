/* Executes js/main.js against a real DOM (jsdom) to prove the Ask-34 scroll reveal actually
 * wires up, and — more importantly — that it stays out of the way when it cannot.
 *
 *   node tests/verify_scroll_reveal.js            # runs every scenario
 *   JSDOM_PATH=/path/to/jsdom node tests/verify_scroll_reveal.js
 *
 * Skips (exit 0) when jsdom is not installed, so it never turns the static gate red for an
 * optional dev dependency. It deliberately does NOT assert how the motion looks; it asserts
 * that no path through the new code can throw, hide content, or write to the DOM when the
 * feature is unavailable.
 */
'use strict';

const fs = require('fs');
const path = require('path');

let JSDOM;
try {
  const candidate = process.env.JSDOM_PATH
    ? path.join(process.env.JSDOM_PATH, 'jsdom')
    : 'jsdom';
  JSDOM = require(candidate).JSDOM;
} catch (e) {
  console.log('SKIP: jsdom not resolvable (' + e.code + '). Static gate still covers the CSS.');
  console.log('      install with: npm i --no-save jsdom   (or JSDOM_PATH=/tmp/jsd/node_modules)');
  process.exit(0);
}

const ROOT = path.resolve(__dirname, '..');
const read = (p) => fs.readFileSync(path.join(ROOT, p), 'utf8');
const HTML = read('index.html');
const GSAP = read('js/vendor/gsap.min.js');
const ST = read('js/vendor/ScrollTrigger.min.js');
const MAIN = read('js/main.js');

/* jsdom has no real window.scrollTo; ScrollTrigger calls it while measuring. */

let pass = 0;
let fail = 0;
const closeWin = (w) => { try { if (w && typeof w.close === 'function') w.close(); } catch (e) {} };
function chk(name, ok, detail) {
  if (ok) { pass++; console.log('PASS ' + name); }
  else { fail++; console.log('FAIL ' + name + (detail ? '  | ' + detail : '')); }
}

/* Synthetic layout: jsdom reports every rect as 0x0, which would collapse the travel maths to
 * its floor. Give the section and the 10 strips the geometry the shipped CSS produces at
 * desktop (container top -64px, height 200px, --step-y from the markup), so riseFor() is
 * exercised against real numbers instead of zeros. */
function installFakeLayout(window, sectionTopDoc) {
  const STEP = [34, 20, 6, 26, 33, 30, 41, 30, 20, 0];
  const strips = Array.from(window.document.querySelectorAll('.about__steps > span'));
  const sec = window.document.querySelector('.about');
  const rect = (top, height) => ({
    top, bottom: top + height, left: 0, right: 1024, width: 1024, height,
    x: 0, y: top, toJSON() { return this; },
  });
  if (sec) sec.getBoundingClientRect = () => rect(sectionTopDoc, 1400);
  strips.forEach((el, i) => {
    // span occupies [-64 + step, -64 + 200] relative to the section top
    el.getBoundingClientRect = () => rect(sectionTopDoc - 64 + STEP[i], 200 - STEP[i]);
  });
  return { strips, expectedVisible: STEP.map((v) => 64 - v) };
}

function boot(opts) {
  const { reduced = false, withPlugin = true, withGsap = true, layout = false } = opts || {};
  const dom = new JSDOM(HTML, {
    runScripts: 'outside-only',
    pretendToBeVisual: true,
    url: 'http://localhost/',
  });
  const { window } = dom;
  window.scrollTo = () => {};
  window.matchMedia = (q) => ({
    matches: /prefers-reduced-motion: reduce/.test(q) ? reduced : false,
    media: q, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {},
  });
  // patch BEFORE main.js runs, so the shipped initAboutReveal() sees the geometry
  if (layout) installFakeLayout(window, 2000);
  const errors = [];
  window.addEventListener('error', (e) => errors.push(String(e.message || e.error)));
  const run = (code, label) => {
    try { window.eval(code); } catch (e) { errors.push(label + ': ' + e.message); }
  };
  if (withGsap) run(GSAP, 'gsap');
  if (withPlugin) run(ST, 'ScrollTrigger');
  run(MAIN, 'main.js');
  if (window.document.readyState === 'loading') {
    try { window.document.dispatchEvent(new window.Event('DOMContentLoaded', { bubbles: true })); }
    catch (e) { errors.push('DOMContentLoaded: ' + e.message); }
  }
  return { window, errors };
}

/* GSAP writes `transform: translate(0px, -25.5px)` on these elements. Read the second value. */
function yOf(el) {
  const raw = (el.style && el.style.transform) || '';
  if (!raw) return 0;               // GSAP cleared it: identical to the CSS resting state
  // GSAP writes unitless zeros at rest (`translate(0, 0)`) and px while moving
  const m = raw.match(/translate\(\s*(-?[\d.]+)(?:px)?\s*,\s*(-?[\d.]+)(?:px)?\s*\)/);
  if (m) return parseFloat(m[2]);
  const m3 = raw.match(/translate3d\(\s*(-?[\d.]+)(?:px)?[^,]*,\s*(-?[\d.]+)(?:px)?/);
  if (m3) return parseFloat(m3[2]);
  const mm = raw.match(/matrix\(([^)]*)\)/);   // last element of a 2D matrix is the y offset
  if (mm) return parseFloat(mm[1].split(',')[5]);
  return NaN;
}

/* ── 1. happy path: both files present, layout faked, shipped code drives it ── */
{
  const { window, errors } = boot({ layout: true });
  chk('no exception loading gsap + ScrollTrigger + main.js', errors.length === 0, errors.join(' ; '));
  chk('window.gsap exposed', !!window.gsap, typeof window.gsap);
  chk('window.ScrollTrigger exposed', !!window.ScrollTrigger, typeof window.ScrollTrigger);

  const triggers = window.ScrollTrigger ? window.ScrollTrigger.getAll() : [];
  const starts = triggers.map((t) => String(t.vars && t.vars.start));
  const ends = triggers.map((t) => String(t.vars && t.vars.end));
  chk('main.js created exactly 2 ScrollTrigger instances (horizon + content)',
    triggers.length === 2, 'got ' + triggers.length + ' ' + JSON.stringify(starts));
  chk('horizon trigger uses the planned scrub window (top 85% -> top 25%)',
    starts.some((v) => /^top 85%$/.test(v)) && ends.some((v) => /^top 25%$/.test(v)),
    JSON.stringify([starts, ends]));
  chk('content reveal is a one-shot entry trigger (top 78%)',
    starts.some((v) => /^top 78%$/.test(v)), JSON.stringify(starts));

  const strips = Array.from(window.document.querySelectorAll('.about__steps > span'));
  const horizon = triggers.find((t) => /^top 85%$/.test(String(t.vars && t.vars.start)));
  // The start/end strings above prove the window, NOT that the ridge follows the wheel. A
  // toggleActions one-shot has the same start/end and passes them all -- it only differs when the
  // user scrolls back UP, which is exactly D4's requirement. So assert the built config.
  chk('horizon trigger really SCRUBS (vars.scrub is a positive number -> reversible lockstep)',
    !!horizon && typeof horizon.vars.scrub === 'number' && horizon.vars.scrub > 0,
    horizon ? 'scrub=' + horizon.vars.scrub : 'no horizon trigger');
  // NOT a toggleActions substring test: ScrollTrigger writes its default 'play none none none'
  // onto EVERY instance, and it is inert while scrub is set. Asserting the key's absence failed on
  // correct shipped code. Reversibility is proved behaviourally below (progress 1 -> 0.4 -> 0).
  chk('horizon trigger is not flagged once (that is the content reveal job, not this one)',
    !!horizon && !horizon.vars.once, horizon ? 'once=' + horizon.vars.once : '-');
  const content = triggers.find((t) => /^top 78%$/.test(String(t.vars && t.vars.start)));
  chk('content trigger IS once:true (scrolling back up must not re-hide the section)',
    !!content && content.vars.once === true, content ? 'once=' + content.vars.once : 'no content trigger');
  let rise = [];
  let rest = [];
  let mid = [];
  let back = [];
  try {
    const tw = horizon.tween || horizon.animation;
    chk('horizon tween targets all 10 strips', tw.targets().length === 10, tw.targets().length);
    tw.progress(0);
    rest = strips.map(yOf);
    tw.progress(1);
    rise = strips.map(yOf);
    // The lockstep proof a start/end check cannot give: at 40% of the scroll window the ridge must
    // sit at 40% of its travel (proportional), and returning to 0 must give y = 0 back. A
    // one-shot/toggle tween jumps to the end and stays there -- it fails both.
    tw.progress(0.4);
    mid = strips.map(yOf);
    tw.progress(0);
    back = strips.map(yOf);
  } catch (e) {
    chk('driving the shipped horizon tween does not throw', false, e.message);
  }
  chk('resting state (progress 0) writes y = 0 -- the no-JS and scroll-up state is today page',
    rest.length === 10 && rest.every((v) => Math.abs(v) < 0.001), JSON.stringify(rest));
  chk('every strip rise lands inside the chosen 12-40px band',
    rise.length === 10 && rise.every((v) => Number.isFinite(v) && v <= -11.99 && v >= -40.01),
    JSON.stringify(rise));
  chk('strips move UP (negative y)', rise.every((v) => v < 0), JSON.stringify(rise));
  chk('tall hump (--step-y 0, 64px visible) hits the 40px cap',
    Math.abs(rise[9] + 40) < 0.01, String(rise[9]));
  chk('valley (--step-y 41, 23px visible) rises 12 + 23*0.45 = 22.35px',
    Math.abs(rise[6] + 22.35) < 0.01, String(rise[6]));
  chk('--step-y 34 (30px visible) rises 25.5px',
    Math.abs(rise[0] + 25.5) < 0.01, String(rise[0]));
  chk('lockstep: at 40% of the window each strip sits at 40% of its travel',
    mid.length === rise.length && mid.every((v, i) => Math.abs(v - rise[i] * 0.4) < 0.02),
    JSON.stringify(mid.slice(0, 3)) + ' vs ' + JSON.stringify(rise.slice(0, 3).map((v) => v * 0.4)));
  chk('reversible: scrolling back up returns every strip to y = 0 (D4)',
    back.length === 10 && back.every((v) => Math.abs(v) < 0.01), JSON.stringify(back.slice(0, 4)));
  chk('ridge shears: tall humps travel further than the valley',
    Math.abs(rise[9]) > Math.abs(rise[6]), Math.abs(rise[9]) + ' vs ' + Math.abs(rise[6]));
  closeWin(window);
}

/* ── 2. reduced motion: nothing may be written ─────────────────────────────── */
{
  const { window, errors } = boot({ reduced: true, layout: true });
  const close = () => closeWin(window);
  chk('reduced motion: no exception', errors.length === 0, errors.join(' ; '));
  chk('reduced motion: zero ScrollTrigger instances created',
    !window.ScrollTrigger || window.ScrollTrigger.getAll().length === 0,
    window.ScrollTrigger ? window.ScrollTrigger.getAll().length : 'no plugin');
  chk('reduced motion: page still has its 10 horizon strips in the DOM',
    window.document.querySelectorAll('.about__steps > span').length === 10);
  let anyInline = 0;
  window.document.querySelectorAll('.about__steps > span, .about__bio-card, .about__persona, .skill-deck')
    .forEach((el) => { if (el.style.transform || el.style.opacity) anyInline++; });
  chk('reduced motion: no transform/opacity written to any reveal target', anyInline === 0, anyInline + ' styled');
  close();
}

/* ── 3. plugin missing: the whole feature must be inert, not half-applied ──── */
{
  const { window, errors } = boot({ withPlugin: false, layout: true });
  chk('no ScrollTrigger: main.js does not throw', errors.length === 0, errors.join(' ; '));
  chk('no ScrollTrigger: no reveal targets left invisible',
    Array.from(window.document.querySelectorAll('.about__bio-card, .about__persona, .skill-deck'))
      .every((el) => el.style.opacity !== '0'), 'opacity 0 found');
  closeWin(window);
}

/* ── 4. no GSAP at all (blocked vendor file): same as the static page ──────── */
{
  const { window, errors } = boot({ withGsap: false, withPlugin: false });
  chk('no GSAP: main.js still runs the non-motion code without throwing',
    errors.filter((e) => /SyntaxError|ReferenceError|TypeError/.test(e)).length === 0,
    errors.slice(0, 2).join(' ; '));
  closeWin(window);
}

console.log('');
console.log(pass + ' PASS / ' + (pass + fail) + ' checks');
process.exit(fail ? 1 : 0);
