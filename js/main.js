(() => {
  'use strict';

  /**
   * Dual-layer GSAP staggered slot-machine text configuration
   * (matches the reference hover effect parameters).
   */
  const STAGGER_CONFIG = {
    stagger: 0.025,
    duration: 0.4,
    ease: 'power3.inOut',
    from: 'start',
  };

  const LOGO_SRC = './assets/icon_logo.png';
  const CONTACT_CONFIG = Object.freeze({
    recipientEmail: 'jeremiahsabihon057@gmail.com',
    githubUrl: 'https://github.com/tellmemaya25-lang',
    // Paste a free Web3Forms access_key (https://web3forms.com) tied to jeremiahsabihon057@gmail.com
    // for direct in-page JSON POST delivery; when empty, opens a pre-filled mailto draft.
    web3FormsAccessKey: '',
  });
  const prefersReducedMotion = () =>
    window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  const textTimelines = new Map();
  let selectedCardIndex = -1;
  let hoveredCardIndex = -1;
  let lastFocusedBeforeModal = null;
  let isMascotLit = false;

  /**
   * Creates a single glyph layer (original or clone).
   * Preserves the embedded monogram logo inside the "O" of SABIHON on both layers.
   */
  function createGlyphLayer(className, displayChar, isLogoO) {
    const layer = document.createElement('span');
    layer.classList.add(className);

    if (isLogoO) {
      const inner = document.createElement('span');
      inner.classList.add('char-o-inner');
      inner.appendChild(document.createTextNode(displayChar));

      const logo = document.createElement('img');
      logo.classList.add('o-logo');
      logo.src = LOGO_SRC;
      logo.alt = '';
      logo.setAttribute('aria-hidden', 'true');
      logo.draggable = false;
      inner.appendChild(logo);

      layer.appendChild(inner);
    } else {
      layer.textContent = displayChar;
    }

    return layer;
  }

  /**
   * Splits an element's text into dual-layer masked characters
   * (.char-wrap > .char-original + .char-clone) and attaches a paused GSAP timeline.
   */
  function buildStaggerText(element) {
    if (textTimelines.has(element)) {
      textTimelines.get(element).kill();
      textTimelines.delete(element);
    }

    const rawText = (element.dataset.text || element.textContent || '').trim();
    if (!rawText) return null;

    const embedLogoInO = element.dataset.logoO === 'true';
    element.dataset.text = rawText;
    element.setAttribute('aria-label', rawText);
    element.textContent = '';

    [...rawText].forEach((char) => {
      const displayChar = char === ' ' ? '\u00A0' : char;
      const isLogoO = embedLogoInO && char.toUpperCase() === 'O';

      const wrap = document.createElement('span');
      wrap.classList.add('char-wrap');
      wrap.setAttribute('aria-hidden', 'true');
      if (isLogoO) {
        wrap.classList.add('char-wrap--o');
      }

      wrap.appendChild(createGlyphLayer('char-original', displayChar, isLogoO));
      wrap.appendChild(createGlyphLayer('char-clone', displayChar, isLogoO));
      element.appendChild(wrap);
    });

    const originals = element.querySelectorAll('.char-original');
    const clones = element.querySelectorAll('.char-clone');

    const duration = prefersReducedMotion() ? 0.01 : STAGGER_CONFIG.duration;
    const each = prefersReducedMotion() ? 0 : STAGGER_CONFIG.stagger;

    const tl = window.gsap.timeline({ paused: true });
    tl.to(
      originals,
      {
        yPercent: -100,
        duration,
        ease: STAGGER_CONFIG.ease,
        stagger: { each, from: STAGGER_CONFIG.from },
      },
      0
    ).to(
      clones,
      {
        yPercent: -100,
        duration,
        ease: STAGGER_CONFIG.ease,
        stagger: { each, from: STAGGER_CONFIG.from },
      },
      0
    );

    textTimelines.set(element, tl);
    return tl;
  }

  /**
   * Plays a staggered timeline forward once, then reverses if the trigger is no longer hovered.
   */
  function pulseStagger(element, trigger) {
    const tl = textTimelines.get(element);
    if (!tl) return;
    const charCount = element.children.length || 1;
    const totalMs = (STAGGER_CONFIG.duration + STAGGER_CONFIG.stagger * charCount) * 1000 + 200;

    tl.play();
    window.setTimeout(() => {
      if (!trigger.matches(':hover')) {
        tl.reverse();
      }
    }, totalMs);
  }

  /**
   * Initializes all .stagger-text targets (nav links, JEREMIAH, SABIHON, CTA buttons).
   */
  function initStaggerText() {
    const targets = document.querySelectorAll('.stagger-text');

    targets.forEach((el) => {
      buildStaggerText(el);

      // For button labels, bind hover/focus on the enclosing button pill
      const trigger = el.closest('.cta-btn') || el;

      const play = () => {
        const tl = textTimelines.get(el);
        if (tl) tl.play();
      };

      const reverse = () => {
        const tl = textTimelines.get(el);
        if (tl) tl.reverse();
      };

      trigger.addEventListener('mouseenter', play);
      trigger.addEventListener('mouseleave', reverse);
      trigger.addEventListener('focus', () => {
        if (trigger.matches(':focus-visible')) play();
      });
      trigger.addEventListener('blur', reverse);

      // Touch/tap playback for non-nav display text lines
      if (el.dataset.staggerKind === 'display') {
        trigger.addEventListener('click', () => {
          const tl = textTimelines.get(el);
          if (!tl) return;
          if (tl.progress() === 0 || tl.reversed()) {
            pulseStagger(el, trigger);
          } else {
            tl.reverse();
          }
        });
      }
    });
  }

  /**
   * Initializes the mascot perched on top of the "H" in JEREMIAH
   * and its independently masked lightbulb (assets/bulb.png).
   */
  function initMascot() {
    const mascot = document.getElementById('hero-mascot');
    if (!mascot) return;

    const stage = mascot.querySelector('.mascot-stage');
    const bulbWrap = mascot.querySelector('.mascot-bulb-wrap');
    let squishTl = null;

    const squishMascot = () => {
      if (!stage || prefersReducedMotion()) return;
      if (squishTl) squishTl.kill();
      window.gsap.killTweensOf(stage);
      squishTl = window.gsap.timeline();
      squishTl
        .to(stage, { scaleX: 1.12, scaleY: 0.87, duration: 0.14, ease: 'power2.out' })
        .to(stage, { scaleX: 0.94, scaleY: 1.07, duration: 0.17, ease: 'power2.inOut' })
        .to(stage, { scaleX: 1, scaleY: 1, duration: 0.42, ease: 'elastic.out(1, 0.48)' });
    };

    const resetSquish = () => {
      if (!stage || prefersReducedMotion()) return;
      if (squishTl) {
        squishTl.kill();
        squishTl = null;
      }
      window.gsap.killTweensOf(stage);
      window.gsap.to(stage, {
        scaleX: 1,
        scaleY: 1,
        duration: 0.22,
        ease: 'power2.out',
      });
    };

    const popBulb = (active) => {
      if (!bulbWrap || prefersReducedMotion()) return;
      window.gsap.to(bulbWrap, {
        scale: active ? 1.12 : 1,
        rotation: active ? -8 : 0,
        duration: active ? 0.36 : 0.28,
        ease: active ? 'back.out(2.2)' : 'power2.out',
        overwrite: 'auto',
      });
    };

    const toggleIdea = (forceState) => {
      isMascotLit = typeof forceState === 'boolean' ? forceState : !isMascotLit;
      mascot.classList.toggle('is-lit', isMascotLit);
      mascot.setAttribute('aria-pressed', String(isMascotLit));
      popBulb(isMascotLit);
    };

    mascot.addEventListener('mouseenter', () => {
      squishMascot();
      popBulb(true);
    });
    mascot.addEventListener('mouseleave', () => {
      resetSquish();
      popBulb(isMascotLit);
    });
    mascot.addEventListener('focus', () => {
      if (mascot.matches(':focus-visible')) {
        squishMascot();
        popBulb(true);
      }
    });
    mascot.addEventListener('blur', () => {
      resetSquish();
      popBulb(isMascotLit);
    });
    mascot.addEventListener('click', () => toggleIdea());
  }

  /**
   * Initializes the ascending stacked showcase on the right. Card count is read
   * from the DOM (.deck-card), so adding or removing slots needs no change here.
   * Rest state stays 100% faithful to Light mode.png; hover peeks and fans
   * neighbors gently; click locks/releases a focused card.
   */
  function initCardDeck(onReveal) {
    const deck = document.getElementById('works');
    const cards = deck ? Array.from(deck.querySelectorAll('.deck-card')) : [];
    if (!deck || cards.length === 0) {
      return { reset: () => {}, ripple: () => {} };
    }
    // GSAP only drives the stacking tween and the ripple; the geometry is CSS
    // keyed to the deck's data-active attribute. A failed vendor bundle now costs
    // the ripple, not the whole interaction, so this does NOT bail on !window.gsap.
    // layoutDeck() and ripple() each guard their own gsap calls instead.

    const getRestZ = (idx) => idx + 1;

    /* The right edge of each RESTING column, as a percentage of the deck's width.
       Mirrors the .deck-card--1..5 left table in styles.css (0 / 19.5 / 39 /
       58.5 / 78 at width 22%); the 1080 / 860 / 460 breakpoints resize the deck
       container but never those percentages, so one array covers every viewport.

       This is the heart of the fix. Hit-testing the pointer against the REST
       columns rather than against the DOM means the active index is a pure
       function of the cursor position — it cannot be changed by the layout it
       causes, so the expansion can no longer cancel itself out (:hover could,
       and did: strips 4 and 5 lost 100% of their own hoverable area). */
    const REST_EDGES = [19.5, 39, 58.5, 78];
    const columnAt = (pct) => {
      for (let i = 0; i < REST_EDGES.length; i++) {
        if (pct < REST_EDGES[i]) return i;
      }
      return REST_EDGES.length;
    };

    // Cached because pointermove fires constantly and a getBoundingClientRect()
    // per event forces layout on every move. Only `left` and `width` are read, and
    // the deck never moves horizontally, so vertical scrolling cannot stale it.
    let deckRect = null;
    const measureDeck = () => {
      deckRect = deck.getBoundingClientRect();
    };

    /* Geometry lives in CSS: styles.css pairs every .deck-card--N with a
       .card-deck[data-active="N"] rule set that slides the active strip LEFT into
       the deck's frame — left 0, width 53.84%, Figma x 461→765 of 1024 — re-forms
       the other four at the artboard pitch of 11.51% (70.64 wide), and drops the
       vertical stagger so all five align to the deck's full height. Deactivating
       returns them to the staggered cascade.

       Keeping geometry in the stylesheet still matters: a rule cannot silently
       fail the way an inline GSAP tween can, and percentage geometry survives the
       1080/860/460 breakpoints with no resize bookkeeping. What changed is the
       SELECTOR — an attribute written here instead of :hover, so the trigger is
       independent of the geometry (see REST_EDGES).

       What JS still owns, because CSS cannot count "the n-th card after removing
       the active one": the z-order below, plus is-active for the styling that must
       agree with the geometry (dashes, maroon veil, colour vs B&W). */
    const layoutDeck = (activeIdx, isLocked) => {
      const reduced = prefersReducedMotion();
      // 0.5s mirrors --deck-dur in styles.css, so the stacking lands with the
      // geometry instead of a quarter-second early.
      const duration = reduced ? 0.01 : 0.5;

      // Collapsed strips keep their sequence whichever one is pulled out.
      const others = cards.map((_, i) => i).filter((i) => i !== activeIdx);
      deck.classList.toggle('is-playing', activeIdx !== -1);
      if (activeIdx === -1) {
        deck.removeAttribute('data-active');
      } else {
        // 1-based, so it reads like the .deck-card--N classes it selects.
        deck.setAttribute('data-active', String(activeIdx + 1));
      }

      cards.forEach((card, idx) => {
        const isSelected = idx === selectedCardIndex;
        card.classList.toggle('is-selected', isSelected);
        card.classList.toggle('is-active', idx === activeIdx);
        card.setAttribute('aria-pressed', String(isSelected));

        // The expanded card must clear neighbours with a higher static z-index;
        // styles.css also raises it to 20 !important for the no-JS case.
        const zIndex =
          activeIdx === -1 ? getRestZ(idx) : idx === activeIdx ? 20 : 10 + others.indexOf(idx);

        if (!window.gsap) return; // class writes above are the real state
        window.gsap.to(card, {
          zIndex,
          x: 0,
          // y stays 0. A -6px nudge on the locked card used to sit here; it is an
          // upward translation on a bottom-anchored strip, which the deck must not
          // do. Locking reads from the pinned state and the live status text.
          y: 0,
          scale: 1,
          duration,
          ease: reduced ? 'none' : 'power2.out',
          overwrite: 'auto',
        });
      });
    };

    /* Screen readers get no signal from data-active: the strips' visual expansion
       is the whole point of the component. Announced only for deliberate actions
       (click, keyboard focus) and never from pointermove, which would fire on every
       column the cursor sweeps past. */
    const deckStatus = deck.querySelector('.deck-status');
    const announce = (idx, opened) => {
      if (!deckStatus) return;
      if (idx === -1) {
        deckStatus.textContent = 'All project strips collapsed.';
        return;
      }
      const label = cards[idx].querySelector('.deck-card__label');
      deckStatus.textContent =
        // "Activate again" was the two-step instruction. A click now does both at once, so the
        // wording has to depend on what actually happened: focus/hover only expands a strip, while
        // a press also has the dialog coming up over it. Position stays unsaid here because the
        // dialog owns its own live counter, and two regions announcing the same index is noise.
        label
          ? `${label.textContent.trim()} expanded. ${opened ? 'Full poster open.' : 'Activate for the full poster.'}`
          : 'Strip expanded.';
    };

    const syncDeck = () => {
      if (selectedCardIndex !== -1) {
        layoutDeck(selectedCardIndex, true);
      } else if (hoveredCardIndex !== -1) {
        layoutDeck(hoveredCardIndex, false);
      } else {
        layoutDeck(-1, false);
      }
    };

    const reset = () => {
      deckRect = null;
      if (selectedCardIndex === -1 && hoveredCardIndex === -1) return;
      selectedCardIndex = -1;
      hoveredCardIndex = -1;
      layoutDeck(-1, false);
      announce(-1);
    };

    const ripple = () => {
      // Was hand-clearing is-selected / is-playing and bypassing layoutDeck(), so
      // the deck could end up resting with a stale data-active and orphaned
      // is-active. One syncDeck() is now the single writer of deck state.
      selectedCardIndex = -1;
      hoveredCardIndex = -1;
      syncDeck();
      announce(-1);
      if (!window.gsap || prefersReducedMotion()) return;
      window.gsap.fromTo(
        cards,
        { y: 0 },
        {
          y: -18,
          duration: 0.26,
          ease: 'power2.out',
          stagger: { each: 0.045, from: 'start' },
          yoyo: true,
          repeat: 1,
          overwrite: 'auto',
        }
      );
    };

    /* Pointer → column, on the DECK rather than per card.
       Per-card mouseenter/mouseleave could not work here: the strips move out
       from under the cursor, so a card's own mouseenter used to arrive after the
       mouseleave it caused, and the leave guard (`if (hoveredCardIndex === idx)`)
       could leave a strip expanded with nothing over it. The deck is a stable
       ancestor of every column, so it cannot be vacated. */
    const onDeckPointerEnter = () => {
      measureDeck();
    };

    const onDeckPointerMove = (e) => {
      if (!deckRect) measureDeck();
      if (!deckRect || deckRect.width === 0) return;
      const pct = ((e.clientX - deckRect.left) / deckRect.width) * 100;
      if (pct < 0 || pct > 100) return;
      const idx = columnAt(pct);
      if (idx === hoveredCardIndex) return; // no DOM writes inside one column
      hoveredCardIndex = idx;
      syncDeck();
    };

    // Unconditional: with one listener there is no identity to re-check.
    const onDeckPointerLeave = () => {
      hoveredCardIndex = -1;
      syncDeck();
    };

    /* Column tracking is for a real hovering pointer only. On a touch or stylus
       device there is no rest position, so tracking pointermove would leave a
       strip expanded after the finger lifts with nothing indicating how to undo
       it — tapping is already handled by the click listener below, which locks
       the card. Re-evaluated on change, because a laptop with a touchscreen
       flips this as soon as a finger touches down. */
    const hoverQuery = window.matchMedia
      ? window.matchMedia('(hover: hover) and (pointer: fine)')
      : null;
    let pointerTracking = null;

    const setPointerTracking = (on) => {
      if (pointerTracking === on) return;
      pointerTracking = on;
      const method = on ? 'addEventListener' : 'removeEventListener';
      deck[method]('pointerenter', onDeckPointerEnter);
      deck[method]('pointermove', onDeckPointerMove);
      deck[method]('pointerleave', onDeckPointerLeave);
      if (!on) {
        deckRect = null;
        if (hoveredCardIndex !== -1) {
          hoveredCardIndex = -1;
          syncDeck();
        }
      }
    };

    setPointerTracking(hoverQuery ? hoverQuery.matches : true);
    if (hoverQuery) {
      const onHoverChange = (e) => setPointerTracking(e.matches);
      if (hoverQuery.addEventListener) hoverQuery.addEventListener('change', onHoverChange);
      else hoverQuery.addListener(onHoverChange); // Safari < 14
    }

    cards.forEach((card, idx) => {
      card.addEventListener('focus', () => {
        if (card.matches(':focus-visible')) {
          hoveredCardIndex = idx;
          syncDeck();
          announce(idx);
        }
      });

      card.addEventListener('blur', () => {
        if (hoveredCardIndex === idx) {
          hoveredCardIndex = -1;
          syncDeck();
        }
      });

      card.addEventListener('click', (e) => {
        e.stopPropagation();
        /* ONE click now does both halves: pin the strip, then open the full-poster carousel
           on it. The pin is applied first so the deck is already on this strip while the
           dialog animates in, and still is after it closes. Nothing toggles off on a strip
           press any more — releasing a pin is what Escape, the outside click below and
           deck.reset() are for, and with a dialog arriving on top of the strip a same-press
           unpin would be unreachable in practice anyway. */
        if (selectedCardIndex !== idx) {
          selectedCardIndex = idx;
          syncDeck();
        }
        if (typeof onReveal === 'function') onReveal(idx, card);
        // after the pin, so the status line describes the state the visitor is now in
        announce(idx, true);
      });
    });

    // Clicking outside the deck clears any locked card selection
    document.addEventListener('click', (e) => {
      // While a dialog is open its clicks land outside the deck BY DESIGN (both are body-level
      // nodes), and must not be read as "clicked away" — that would collapse the very strip the
      // visitor is looking at, under a dialog that then closes onto an unpinned deck.
      if (
        selectedCardIndex !== -1 &&
        !document.body.classList.contains('modal-open') &&
        !deck.contains(e.target)
      ) {
        selectedCardIndex = -1;
        syncDeck();
        announce(-1);
      }
    });

    // Escape releases a locked strip, so touch and keyboard users have a way out
    // that does not require finding empty space to tap.
    deck.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && selectedCardIndex !== -1) {
        selectedCardIndex = -1;
        syncDeck();
        announce(-1);
      }
    });

    window.addEventListener('resize', () => {
      // Card geometry is percentage-based in CSS, so nothing needs re-slotting on
      // resize — but the column hit-test is measured in pixels, so the cached deck
      // rect is dropped and the stacking (which JS owns) is refreshed.
      deckRect = null;
      syncDeck();
    });

    return { reset, ripple };
  }

  /**
   * Initializes the light/dark mode toggle button in the top-left navbar.
   *
   * Theme changes animate as a circular View Transition expanding from the
   * toggle itself (adapted from RynuX's CodePen "Dark Mode Toggle - View
   * Transition API"). Falls back to an instant swap when the API is
   * unsupported or the user prefers reduced motion. The chosen theme persists
   * in localStorage and is restored before first paint by the inline script
   * in index.html.
   */
  function initThemeToggle() {
    const toggle = document.getElementById('theme-toggle');
    if (!toggle) return;

    const root = document.documentElement;
    const STORAGE_KEY = 'portfolio-theme';

    const applyTheme = (theme) => {
      root.setAttribute('data-theme', theme);
      const isDark = theme === 'dark';
      toggle.setAttribute('aria-pressed', String(isDark));
      toggle.setAttribute('aria-label', isDark ? 'Switch to light mode' : 'Switch to dark mode');
    };

    const readStoredTheme = () => {
      try {
        return window.localStorage.getItem(STORAGE_KEY);
      } catch (err) {
        return null; // private browsing / storage disabled
      }
    };

    applyTheme(readStoredTheme() === 'dark' ? 'dark' : 'light');


    toggle.addEventListener('click', () => {
      const next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';

      try {
        window.localStorage.setItem(STORAGE_KEY, next);
      } catch (err) {
        // Non-fatal: the theme still applies for this page view.
      }

      if (!document.startViewTransition || prefersReducedMotion()) {
        applyTheme(next);
        return;
      }

      // Set the reveal origin BEFORE the transition starts. The reference pen
      // assigns --x/--y inside transition.ready, which can paint one frame
      // clipped at the 50%/50% default before jumping to the real position.
      const rect = toggle.getBoundingClientRect();
      root.style.setProperty('--x', `${rect.left + rect.width / 2}px`);
      root.style.setProperty('--y', `${rect.top + rect.height / 2}px`);

      document.startViewTransition(() => applyTheme(next));
    });
  }

  /**
   * Contact form validation and client-side defense-in-depth input guards.
   *
   * Note: This site is currently static with no backend or SQL database.
   * Real SQL injection protection must always be enforced server-side using
   * parameterized queries / prepared statements (e.g. Supabase client or RPC),
   * since client-side checks can be bypassed.
   */
  const CONTACT_LIMITS = {
    nameMin: 2,
    nameMax: 80,
    emailMax: 254,
    emailLocalMax: 64,
    messageMin: 10,
    messageMax: 2000,
  };

  // Strip ASCII control characters (and optionally keep newlines/tabs for message body)
  const CONTROL_CHARS_STRICT_RE = /[\u0000-\u001F\u007F-\u009F\u200B-\u200D\uFEFF]/g;
  const CONTROL_CHARS_MULTILINE_RE = /[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F-\u009F\u200B-\u200D\uFEFF]/g;

  // Unicode letters with single spaces, hyphens, apostrophes, or periods (e.g. "O'Brien", "José", "Dr. Lee")
  const NAME_ALLOWED_RE = /^[\p{L}](?:[\p{L}\s'.\u2019-]{0,78}[\p{L}.])?$/u;
  const NAME_REPEAT_PUNCT_RE = /[.'\u2019-]{2,}/;

  // Practical strict email allowlist (avoids quotes/semicolons while permitting '+' tags)
  const EMAIL_ALLOWED_RE = /^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)+$/;
  const EMAIL_TLD_RE = /\.[a-zA-Z]{2,}$/;

  // High-precision SQL injection & dangerous HTML/script patterns (avoids blocking ordinary prose)
  const UNSAFE_INPUT_PATTERNS = [
    /(?:\/\*[\s\S]*?\*\/)|(?:['";)\]]\s*--)|(?:--\s*$)/m,
    /;\s*(?:SELECT|INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|TRUNCATE|REPLACE|MERGE|EXEC|EXECUTE|UNION|GRANT|REVOKE|DECLARE|SHUTDOWN)\b/i,
    /\bUNION\s+(?:ALL\s+)?SELECT\b/i,
    /\bSELECT\s+(?:DISTINCT\s+)?(?:\*|TOP\s+\d+|(?:[\d]+|[a-zA-Z_][\w$]*)(?:\s*\([^)]{0,40}\))?(?:\s*,\s*(?:[\d]+|[a-zA-Z_][\w$]*)(?:\s*\([^)]{0,40}\))?){0,15})\s+FROM\s+[`"\[]?[a-zA-Z_][\w$.]*[`"\]]?/i,
    /\bINSERT\s+INTO\b/i,
    /\bUPDATE\s+[`"\[]?[a-zA-Z_][\w.]*[`"\]]?\s+SET\b/i,
    /\bDELETE\s+FROM\s+[`"\[]?(?!my\b|the\b|your\b|our\b|this\b|that\b)[a-zA-Z_][\w$.]*[`"\]]?/i,
    /\b(?:DROP|ALTER|TRUNCATE|CREATE)\s+(?:TABLE|DATABASE|SCHEMA|VIEW|INDEX|USER|PROCEDURE|FUNCTION)\b/i,
    /\b(?:xp_cmdshell|sp_executesql|into\s+(?:outfile|dumpfile)|load_file\s*\(|benchmark\s*\(|sleep\s*\(|pg_sleep\s*\(|waitfor\s+delay|information_schema|sys\.objects)\b/i,
    /['"`]\s*\)?\s*(?:OR|AND)\s+(?:\(?['"`\d]|TRUE\b|FALSE\b)/i,
    /\b(?:OR|AND)\s+(['"`]?)(\w+)\1\s*=\s*\1\2\1/i,
    /['"`]\s*=\s*['"`]/,
    /<\/?(?:script|iframe|object|embed|svg|style)\b/i,
    /\bon[a-z]{3,}\s*=/i,
  ];

  function normalizeField(raw, multiline) {
    const str = String(raw || '').normalize('NFC').replace(/\r\n?/g, '\n');
    const cleaned = str.replace(multiline ? CONTROL_CHARS_MULTILINE_RE : CONTROL_CHARS_STRICT_RE, '');
    return multiline ? cleaned.trim() : cleaned.replace(/\s+/g, ' ').trim();
  }

  function hasUnsafePattern(value) {
    return UNSAFE_INPUT_PATTERNS.some((re) => re.test(value));
  }

  function validateContactField(fieldName, rawValue) {
    if (/\u0000/.test(String(rawValue || ''))) {
      return { ok: false, value: '', error: 'This field contains invalid characters.' };
    }

    if (fieldName === 'name') {
      const value = normalizeField(rawValue, false);
      if (!value) return { ok: false, value, error: 'Please enter your name.' };
      if (value.length < CONTACT_LIMITS.nameMin) {
        return { ok: false, value, error: `Name must be at least ${CONTACT_LIMITS.nameMin} characters.` };
      }
      if (value.length > CONTACT_LIMITS.nameMax) {
        return { ok: false, value, error: `Name must be ${CONTACT_LIMITS.nameMax} characters or fewer.` };
      }
      if (!NAME_ALLOWED_RE.test(value) || NAME_REPEAT_PUNCT_RE.test(value)) {
        return { ok: false, value, error: 'Name may only contain letters, spaces, hyphens, apostrophes, or periods.' };
      }
      if (hasUnsafePattern(value)) {
        return { ok: false, value, error: 'Name contains disallowed characters or syntax.' };
      }
      return { ok: true, value, error: '' };
    }

    if (fieldName === 'email') {
      const value = normalizeField(rawValue, false).toLowerCase();
      if (!value) return { ok: false, value, error: 'Please enter your email address.' };
      if (value.length > CONTACT_LIMITS.emailMax) {
        return { ok: false, value, error: `Email must be ${CONTACT_LIMITS.emailMax} characters or fewer.` };
      }
      const [localPart = '', domainPart = ''] = value.split('@');
      const hasBadLabel = domainPart.split('.').some((label) => label.startsWith('-') || label.endsWith('-'));
      if (
        !EMAIL_ALLOWED_RE.test(value) ||
        !EMAIL_TLD_RE.test(domainPart) ||
        hasBadLabel ||
        localPart.length > CONTACT_LIMITS.emailLocalMax ||
        localPart.startsWith('.') ||
        localPart.endsWith('.') ||
        value.includes('..')
      ) {
        return { ok: false, value, error: 'Please enter a valid email address.' };
      }
      if (hasUnsafePattern(value)) {
        return { ok: false, value, error: 'Email contains disallowed characters or syntax.' };
      }
      return { ok: true, value, error: '' };
    }

    if (fieldName === 'message') {
      const value = normalizeField(rawValue, true);
      if (!value) return { ok: false, value, error: 'Please enter a message.' };
      if (value.length < CONTACT_LIMITS.messageMin) {
        return { ok: false, value, error: `Message must be at least ${CONTACT_LIMITS.messageMin} characters.` };
      }
      if (value.length > CONTACT_LIMITS.messageMax) {
        return { ok: false, value, error: `Message must be ${CONTACT_LIMITS.messageMax} characters or fewer.` };
      }
      if (hasUnsafePattern(value)) {
        return { ok: false, value, error: 'Message contains disallowed code or SQL-like syntax.' };
      }
      return { ok: true, value, error: '' };
    }

    return { ok: true, value: '', error: '' };
  }

  /**
   * Initializes the minimalist Contact dialog with accessible focus handling and GSAP motion.
   */
  /**
   * Full-poster lightbox.
   *
   * Answers the geometry limit measured in DECK-REVEAL-PLAN.md Part B: inside the deck a
   * revealed strip can show at most 79.2% of a 760x1140 poster's width on a 16:9 desktop,
   * and closing that gap would have meant a 68% frame and collapsed strips of 8.0%. Instead
   * of choosing a loser, the whole poster is shown at 1:1 in a dialog. No extra bytes: the
   * <img> is pointed at the same URL the strip already decoded.
   *
   * Conventions are deliberately copied from initContactModal() below — hidden attribute plus
   * [hidden] display:none, role=dialog/aria-modal, body.modal-open scroll lock, focus restore
   * to the trigger, GSAP entrance gated on prefers-reduced-motion — so the page has one modal
   * language rather than two.
   */
  /* Full-poster CAROUSEL. One click on a strip opens it on that strip, and the deck stays
     pinned underneath while the dialog is up. Five ways to move: on-screen arrows, ArrowLeft /
     ArrowRight, Home / End, a horizontal swipe, and Escape to leave.

     The chromatic aberration has been removed. It was two layers of the same bitmap -- the <img>
     filtered to cyan and a red-only copy screen-blended over it, scaled up so the displacement grew
     with radius -- and both halves went together, because the cyan filter existed only so the red
     copy could be added back without doubling; keeping it alone would render every poster teal.

     What remains is blur only: a second copy of the artwork, blurred 7px and radially masked so the
     corners go soft while the centre stays sharp, plus the lb-focus ramp that pulls each poster out
     of blur(16px) on open and on every step. No url(#id) filter is referenced anywhere, so the old
     .has-lens capability gate is gone too -- there is no reference left that could fail to resolve. */
  function initPosterLightbox(onClose) {
    const box = document.getElementById('poster-lightbox');
    const img = document.getElementById('poster-lightbox-img');
    const title = document.getElementById('poster-lightbox-title');
    const project = document.getElementById('poster-lightbox-project');
    const count = document.getElementById('poster-lightbox-count');
    const dots = document.getElementById('poster-lightbox-dots');
    const stage = document.getElementById('poster-lightbox-stage');
    const closeBtn = document.getElementById('poster-lightbox-close');
    const prevBtn = document.getElementById('poster-lightbox-prev');
    const nextBtn = document.getElementById('poster-lightbox-next');
    const backdrop = box ? box.querySelector('.lightbox__backdrop') : null;
    const panel = box ? box.querySelector('.lightbox__panel') : null;

    if (!box || !img || !closeBtn) {
      return { open: () => {}, close: () => {}, isOpen: () => false };
    }

    const cards = Array.from(document.querySelectorAll('#works .deck-card'));
    const total = cards.length;
    // With one poster there is nothing to cycle: the arrows would be decoration, so they leave
    // the tab order and the layout instead of sitting there disabled.
    const carousel = total > 1;
    let lastFocusedBeforeLightbox = null;
    let index = -1;

    if (carousel && dots) {
      const frag = document.createDocumentFragment();
      cards.forEach(() => frag.appendChild(document.createElement('i')));
      dots.appendChild(frag);
    }
    const ticks = dots ? Array.from(dots.children) : [];

    if (!carousel) {
      if (prevBtn) prevBtn.hidden = true;
      if (nextBtn) nextBtn.hidden = true;
    }
    // Focus is only ever a rotation over these three; the dialog itself is reachable as the
    // entry point but is not part of the ring, so Tab never escapes onto the page behind.
    const focusables = [prevBtn, nextBtn, closeBtn].filter((b) => b && !b.hidden);

    const isOpen = () => !box.hidden;

    /* Read per render rather than cached at init: the strip's own currentSrc is only meaningful
       once it has loaded, and the deck owns the markup. aria-label split on the em dash stays the
       single source of truth for the caption, exactly as the strips name themselves. */
    const readSlide = (i) => {
      const card = cards[i];
      const poster = card ? card.querySelector('.deck-card__poster') : null;
      const alt = card ? card.getAttribute('aria-label') || 'Project poster' : 'Project poster';
      const parts = alt.split(' \u2014 ');
      return {
        // The strips' own URLs: the whole slideshow costs 0 added bytes and every frame is
        // already decoded by the browser, since it is the same image the deck is showing.
        src: poster ? poster.currentSrc || poster.src : '',
        w: poster ? poster.width : 0,
        h: poster ? poster.height : 0,
        alt,
        discipline: parts[0] || '',
        project: parts.slice(1).join(' \u2014 ') || ''
      };
    };

    /* Sets a layer's background image to the current slide. The variable used to be named after the
       aberration effect; it is --art-src now, since only the blurred copy consumes it. */
    const paintLayer = (sel, url) => {
      const el = stage ? stage.querySelector(sel) : null;
      if (el) el.style.setProperty('--art-src', url ? `url("${url}")` : 'none');
    };

    // Restart a CSS animation: drop the class, force a reflow, re-add it. Without the reflow the
    // class is already present from the previous step and nothing replays.
    const refocus = () => {
      box.classList.remove('is-focusing');
      void box.offsetWidth;
      box.classList.add('is-focusing');
    };

    const warmNeighbours = (i) => {
      if (!carousel) return;
      // Preload the two neighbours so the next press lands instantly. Same URLs as the strips,
      // so this is a decode hint, not a byte of network.
      [(i + 1) % total, (i - 1 + total) % total].forEach((k) => {
        const im = new Image();
        im.src = readSlide(k).src;
      });
    };

    const render = (i, dir) => {
      const slide = readSlide(i);
      img.src = slide.src;
      // Here the image IS the content, so it needs real alt text. Inside a strip the same file is
      // alt="" because the button is already labelled.
      img.alt = slide.alt;
      if (slide.w && slide.h) {
        // Carry the intrinsic size the strip declares, so the panel holds its final aspect before
        // the decode lands and nothing reflows underneath the focus animation.
        img.width = slide.w;
        img.height = slide.h;
      }
      // Only the defocus copy needs the bitmap any more; it is painted over the frame's rim, so it
      // has to be told which artwork the slide is showing.
      paintLayer('.lightbox__defocus', slide.src);
      if (title) title.textContent = slide.discipline;
      if (project) project.textContent = slide.project;
      // A live counter, so arrow-key and swipe steps are announced the same as a click's.
      if (count) count.textContent = carousel ? `${i + 1} of ${total}` : '';
      ticks.forEach((t, k) => t.classList.toggle('is-on', k === i));
      if (dir < 0) box.classList.add('is-back');
      else box.classList.remove('is-back');
      if (!prefersReducedMotion()) refocus();
      warmNeighbours(i);
    };

    const go = (i, dir) => {
      if (!isOpen() || total === 0) return;
      // Deliberately wrapped, not clamped: five items with a counter that always says where you
      // are, so a dead end at the last poster would be the worse of the two conventions.
      index = ((i % total) + total) % total;
      render(index, dir);
    };

    const step = (d) => go(index + d, d);

    const open = (idx, triggerEl) => {
      if (idx < 0 || idx >= total) return;
      lastFocusedBeforeLightbox = triggerEl || document.activeElement;
      if (isOpen()) {
        go(idx, 1);
        return;
      }
      index = idx;
      box.hidden = false;
      box.setAttribute('aria-hidden', 'false');
      document.body.classList.add('modal-open');
      render(index, 1);
      if (!prefersReducedMotion() && window.gsap && backdrop && panel) {
        window.gsap.fromTo(backdrop, { opacity: 0 }, { opacity: 1, duration: 0.2, ease: 'power2.out' });
        window.gsap.fromTo(
          panel,
          { opacity: 0, scale: 0.975 },
          { opacity: 1, scale: 1, duration: 0.34, ease: 'power3.out' }
        );
      }
      // Focus the dialog itself, not a button: the container is aria-labelledby, so the poster's
      // name is announced on open, and the first Tab then lands on Previous.
      window.setTimeout(() => box.focus(), 40);
    };

    const close = () => {
      if (!isOpen()) return;
      box.hidden = true;
      box.classList.remove('is-focusing', 'is-back');
      box.setAttribute('aria-hidden', 'true');
      document.body.classList.remove('modal-open');
      if (
        lastFocusedBeforeLightbox &&
        typeof lastFocusedBeforeLightbox.focus === 'function'
      ) {
        lastFocusedBeforeLightbox.focus();
      }
      lastFocusedBeforeLightbox = null;
      index = -1;
      if (typeof onClose === 'function') onClose();
    };

    closeBtn.addEventListener('click', close);
    // Tap-outside closes; the backdrop is a sibling under the panel, so a press on the poster or
    // a control never reaches it.
    if (backdrop) backdrop.addEventListener('click', close);
    if (prevBtn) prevBtn.addEventListener('click', () => step(-1));
    if (nextBtn) nextBtn.addEventListener('click', () => step(1));

    if (stage) {
      // Swipe on a distance OR a velocity threshold, so a slow drag and a quick flick both count
      // and a plain tap (dx ~ 0) does not fire a step.
      let sx = 0;
      let st = 0;
      let tracking = false;
      stage.addEventListener('pointerdown', (e) => {
        tracking = true;
        sx = e.clientX;
        st = e.timeStamp;
      });
      stage.addEventListener('pointerup', (e) => {
        if (!tracking) return;
        tracking = false;
        const dx = e.clientX - sx;
        const dt = Math.max(e.timeStamp - st, 1);
        if (Math.abs(dx) >= 44 || (Math.abs(dx) >= 18 && Math.abs(dx) / dt >= 0.5)) {
          step(dx < 0 ? 1 : -1);
        }
      });
      stage.addEventListener('pointercancel', () => {
        tracking = false;
      });
    }

    box.addEventListener('keydown', (e) => {
      if (e.key === 'Tab') {
        e.preventDefault();
        const at = focusables.indexOf(document.activeElement);
        const to = e.shiftKey
          ? at <= 0
            ? focusables.length - 1
            : at - 1
          : at === focusables.length - 1
            ? 0
            : at + 1;
        focusables[to].focus();
        return;
      }
      if (!carousel) return;
      if (e.key === 'ArrowRight') {
        e.preventDefault();
        step(1);
      } else if (e.key === 'ArrowLeft') {
        e.preventDefault();
        step(-1);
      } else if (e.key === 'Home') {
        e.preventDefault();
        go(0, 1);
      } else if (e.key === 'End') {
        e.preventDefault();
        go(total - 1, -1);
      }
    });

    return { open, close, isOpen, index: () => index };
  }

  function initContactModal(onClose) {
    const modal = document.getElementById('contact-modal');
    const panel = modal ? modal.querySelector('.contact-modal__panel') : null;
    const backdrop = modal ? modal.querySelector('.contact-modal__backdrop') : null;
    const closeBtn = document.getElementById('contact-modal-close');
    const form = document.getElementById('contact-form');
    const status = document.getElementById('contact-form-status');
    const nameInput = document.getElementById('contact-name');
    const emailInput = document.getElementById('contact-email');
    const messageInput = document.getElementById('contact-message');
    const messageCount = document.getElementById('contact-message-count');

    const fieldMap = {
      name: { input: nameInput, errorEl: document.getElementById('contact-name-error') },
      email: { input: emailInput, errorEl: document.getElementById('contact-email-error') },
      message: { input: messageInput, errorEl: document.getElementById('contact-message-error') },
    };

    const setFieldError = (key, message) => {
      const entry = fieldMap[key];
      if (!entry || !entry.input) return;
      const invalid = Boolean(message);
      entry.input.classList.toggle('is-invalid', invalid);
      entry.input.setAttribute('aria-invalid', String(invalid));
      if (entry.errorEl) entry.errorEl.textContent = message || '';
    };

    const updateMessageCount = () => {
      if (!messageInput || !messageCount) return;
      const len = messageInput.value.length;
      messageCount.textContent = `${len} / ${CONTACT_LIMITS.messageMax}`;
      messageCount.classList.toggle('is-over', len > CONTACT_LIMITS.messageMax);
    };

    const clearValidation = () => {
      Object.keys(fieldMap).forEach((key) => setFieldError(key, ''));
      if (status) {
        status.textContent = '';
        status.className = 'contact-form__status';
      }
      updateMessageCount();
    };

    if (!modal || !panel || !backdrop) {
      return { open: () => {}, close: () => {}, isOpen: () => false };
    }

    const isOpen = () => !modal.hidden;

    const open = (triggerEl) => {
      if (isOpen()) return;
      lastFocusedBeforeModal = triggerEl || document.activeElement;
      modal.hidden = false;
      modal.setAttribute('aria-hidden', 'false');
      document.body.classList.add('modal-open');
      clearValidation();

      if (!prefersReducedMotion()) {
        window.gsap.fromTo(backdrop, { opacity: 0 }, { opacity: 1, duration: 0.24, ease: 'power2.out' });
        window.gsap.fromTo(
          panel,
          { opacity: 0, y: 18, scale: 0.97 },
          { opacity: 1, y: 0, scale: 1, duration: 0.34, ease: 'power3.out' }
        );
      }

      window.setTimeout(() => {
        if (nameInput) nameInput.focus();
      }, 40);
    };

    const close = () => {
      if (!isOpen()) return;
      const finish = () => {
        modal.hidden = true;
        modal.setAttribute('aria-hidden', 'true');
        document.body.classList.remove('modal-open');
        if (lastFocusedBeforeModal && typeof lastFocusedBeforeModal.focus === 'function') {
          lastFocusedBeforeModal.focus();
        }
        lastFocusedBeforeModal = null;
        if (typeof onClose === 'function') onClose();
      };

      if (prefersReducedMotion()) {
        finish();
        return;
      }

      window.gsap.to(backdrop, { opacity: 0, duration: 0.2, ease: 'power2.in' });
      window.gsap.to(panel, {
        opacity: 0,
        y: 12,
        scale: 0.97,
        duration: 0.22,
        ease: 'power2.in',
        onComplete: finish,
      });
    };

    backdrop.addEventListener('click', close);
    if (closeBtn) closeBtn.addEventListener('click', close);

    // Keep keyboard Tab focus trapped inside the open dialog
    modal.addEventListener('keydown', (e) => {
      if (e.key !== 'Tab' || !isOpen()) return;
      const focusables = modal.querySelectorAll(
        'button:not([disabled]), input:not([disabled]), textarea:not([disabled]), a[href]'
      );
      if (focusables.length === 0) return;
      const first = focusables[0];
      const last = focusables[focusables.length - 1];
      if (e.shiftKey && document.activeElement === first) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault();
        first.focus();
      }
    });

    if (form && status) {
      Object.entries(fieldMap).forEach(([key, entry]) => {
        if (!entry.input) return;
        entry.input.addEventListener('blur', () => {
          if (entry.input.value.trim() !== '' || entry.input.classList.contains('is-invalid')) {
            const res = validateContactField(key, entry.input.value);
            setFieldError(key, res.error);
          }
        });
        entry.input.addEventListener('input', () => {
          if (key === 'message') updateMessageCount();
          if (entry.input.classList.contains('is-invalid')) {
            const res = validateContactField(key, entry.input.value);
            setFieldError(key, res.error);
          }
          if (status.classList.contains('is-error') || status.classList.contains('is-success')) {
            status.textContent = '';
            status.className = 'contact-form__status';
          }
        });
      });

      form.addEventListener('submit', (e) => {
        e.preventDefault();
        const results = {
          name: validateContactField('name', nameInput?.value),
          email: validateContactField('email', emailInput?.value),
          message: validateContactField('message', messageInput?.value),
        };

        let firstInvalidInput = null;
        Object.entries(results).forEach(([key, res]) => {
          setFieldError(key, res.error);
          if (!res.ok && !firstInvalidInput && fieldMap[key].input) {
            firstInvalidInput = fieldMap[key].input;
          }
        });

        if (firstInvalidInput) {
          status.textContent = 'Please fix the highlighted fields above.';
          status.className = 'contact-form__status is-error';
          firstInvalidInput.focus();
          return;
        }

        // Clean, immutable payload (always render via textContent, never innerHTML)
        const payload = Object.freeze({
          name: results.name.value,
          email: results.email.value,
          message: results.message.value,
        });

        const submitBtn = document.getElementById('contact-submit');
        const openMailtoFallback = (reasonText) => {
          const subject = encodeURIComponent(`Portfolio inquiry from ${payload.name}`);
          const body = encodeURIComponent(
            `Name: ${payload.name}\nEmail: ${payload.email}\n\n${payload.message}`
          );
          const mailtoUrl = `mailto:${CONTACT_CONFIG.recipientEmail}?subject=${subject}&body=${body}`;
          window.location.href = mailtoUrl;
          status.textContent =
            reasonText ||
            `Opening your email app addressed to ${CONTACT_CONFIG.recipientEmail}. You can also use Copy above.`;
          status.className = 'contact-form__status is-success';
        };

        if (!CONTACT_CONFIG.web3FormsAccessKey) {
          openMailtoFallback();
          return;
        }

        if (submitBtn) submitBtn.disabled = true;
        status.textContent = 'Sending message...';
        status.className = 'contact-form__status';

        window
          .fetch('https://api.web3forms.com/submit', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
            body: JSON.stringify({
              access_key: CONTACT_CONFIG.web3FormsAccessKey,
              subject: `Portfolio inquiry from ${payload.name}`,
              name: payload.name,
              email: payload.email,
              message: payload.message,
            }),
          })
          .then((res) => res.json())
          .then((data) => {
            if (data && data.success) {
              form.reset();
              clearValidation();
              status.textContent = `Thanks, ${payload.name}! Your message was sent to ${CONTACT_CONFIG.recipientEmail}.`;
              status.className = 'contact-form__status is-success';
            } else {
              openMailtoFallback(
                `Direct send failed; opening your email app for ${CONTACT_CONFIG.recipientEmail} instead.`
              );
            }
          })
          .catch(() => {
            openMailtoFallback(
              `Network unavailable; opening your email app for ${CONTACT_CONFIG.recipientEmail} instead.`
            );
          })
          .finally(() => {
            if (submitBtn) submitBtn.disabled = false;
          });
      });
    }

    const copyBtn = document.getElementById('contact-copy-email');
    const copyLabel = document.getElementById('contact-copy-label');
    if (copyBtn && copyLabel) {
      let copyTimer = null;
      copyBtn.addEventListener('click', () => {
        const email = copyBtn.dataset.email || CONTACT_CONFIG.recipientEmail;
        const finishCopy = (ok) => {
          copyLabel.textContent = ok ? 'Copied' : 'Copy failed';
          if (status && ok) {
            status.textContent = `Copied ${email} to clipboard.`;
            status.className = 'contact-form__status is-success';
          }
          window.clearTimeout(copyTimer);
          copyTimer = window.setTimeout(() => {
            copyLabel.textContent = 'Copy';
          }, 2000);
        };

        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard
            .writeText(email)
            .then(() => finishCopy(true))
            .catch(() => finishCopy(false));
        } else {
          finishCopy(false);
        }
      });
    }

    return { open, close, isOpen };
  }

  /**
   * Initializes the 3-card interactive skill shuffle deck in the About section
   * (Figma nodes 2081:548, 2081:549, 2081:551).
   */
  function initSkillDeck() {
    const deck = document.getElementById('skill-deck');
    if (!deck) return;

    const cards = Array.from(deck.querySelectorAll('.skill-card'));
    if (cards.length < 2) return;

    const counterEl = document.getElementById('skill-deck-counter');
    const statusEl = document.getElementById('skill-deck-status');
    const prevBtn = document.getElementById('skill-prev');
    const nextBtn = document.getElementById('skill-next');

    const SLOTS = ['front', 'back-left', 'back-right'];
    const POSES = {
      front: { x: 0, y: 0, scale: 1, opacity: 1 },
      'back-left': { x: -28, y: 24, scale: 0.96, opacity: 0.94 },
      'back-right': { x: 22, y: -26, scale: 0.96, opacity: 0.92 },
    };

    // order[0] = front card index, order[1] = back-left, order[2] = back-right
    let order = [0, 1, 2];

    const render = (immediate) => {
      const dur = immediate || prefersReducedMotion() ? 0 : 0.42;
      order.forEach((cardIdx, slotIdx) => {
        const card = cards[cardIdx];
        const slot = SLOTS[slotIdx];
        const pose = POSES[slot];
        card.dataset.slot = slot;
        card.setAttribute('aria-pressed', String(slot === 'front'));
        window.gsap.to(card, {
          x: pose.x,
          y: pose.y,
          scale: pose.scale,
          opacity: pose.opacity,
          duration: dur,
          ease: 'power3.out',
          overwrite: 'auto',
        });
      });

      const activeCard = cards[order[0]];
      const title = activeCard.querySelector('.skill-card__title')?.textContent?.trim() || '';
      if (counterEl) {
        counterEl.textContent = `${order[0] + 1} / ${cards.length} · Click card to cycle`;
      }
      if (!immediate && statusEl && title) {
        statusEl.textContent = `Showing skill ${order[0] + 1} of ${cards.length}: ${title}`;
      }
    };

    const promote = (targetIdx) => {
      if (order[0] === targetIdx) {
        order = [order[1], order[2], order[0]];
      } else {
        const rest = order.filter((i) => i !== targetIdx);
        order = [targetIdx, ...rest];
      }
      render(false);
    };

    const step = (dir) => {
      if (dir > 0) {
        order = [order[1], order[2], order[0]];
      } else {
        order = [order[2], order[0], order[1]];
      }
      render(false);
    };

    const finePointer =
      window.matchMedia && window.matchMedia('(hover: hover) and (pointer: fine)');

    cards.forEach((card, idx) => {
      card.addEventListener('click', () => promote(idx));

      card.addEventListener('mouseenter', () => {
        if (!finePointer || !finePointer.matches || prefersReducedMotion()) return;
        const slot = card.dataset.slot;
        if (slot === 'back-left') {
          window.gsap.to(card, { x: -38, y: 28, duration: 0.24, ease: 'power2.out', overwrite: 'auto' });
        } else if (slot === 'back-right') {
          window.gsap.to(card, { x: 32, y: -32, duration: 0.24, ease: 'power2.out', overwrite: 'auto' });
        }
      });

      card.addEventListener('mouseleave', () => {
        if (!finePointer || !finePointer.matches || prefersReducedMotion()) return;
        const slot = card.dataset.slot;
        if (slot && POSES[slot]) {
          window.gsap.to(card, {
            x: POSES[slot].x,
            y: POSES[slot].y,
            duration: 0.28,
            ease: 'power2.out',
            overwrite: 'auto',
          });
        }
      });
    });

    if (prevBtn) prevBtn.addEventListener('click', () => step(-1));
    if (nextBtn) nextBtn.addEventListener('click', () => step(1));

    deck.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowRight') {
        e.preventDefault();
        step(1);
      } else if (e.key === 'ArrowLeft') {
        e.preventDefault();
        step(-1);
      }
    });

    render(true);
  }

  /**
   * Wires navigation links, brand logo micro-motion, CTA pill, and Escape key handling.
   */
  function initNavigation(deck, modal, lightbox) {
    const header = document.querySelector('.site-header');
    const navLinks = Array.from(document.querySelectorAll('.nav-link'));
    const brand = document.getElementById('nav-brand');
    const brandImg = brand ? brand.querySelector('.nav-brand__img') : null;
    const contactCta = document.getElementById('contact-cta');
    const firstLine = document.querySelector('.hero-line--first');
    const secondLine = document.querySelector('.hero-line--second');

    if (header) {
      let lastScrollY = window.scrollY;
      const syncScrollNav = () => {
        const y = Math.max(0, window.scrollY);
        const delta = y - lastScrollY;
        header.classList.toggle('is-scrolled', y > 24);

        const keepVisible =
          y <= 64 ||
          document.body.classList.contains('modal-open') ||
          header.contains(document.activeElement);

        if (keepVisible || delta < -6) {
          header.classList.remove('is-hidden');
        } else if (delta > 6 && y > 64) {
          header.classList.add('is-hidden');
        }
        lastScrollY = y;
      };
      syncScrollNav();
      window.addEventListener('scroll', syncScrollNav, { passive: true });
      header.addEventListener('focusin', () => header.classList.remove('is-hidden'));
    }

    const setActiveNav = (key) => {
      navLinks.forEach((link) => {
        const active = link.dataset.nav === key;
        link.classList.toggle('is-active', active);
        if (active) {
          link.setAttribute('aria-current', 'page');
        } else {
          link.removeAttribute('aria-current');
        }
      });
    };

    if (brand && brandImg) {
      brand.addEventListener('mouseenter', () => {
        if (prefersReducedMotion()) return;
        window.gsap.to(brandImg, { rotation: -7, scale: 1.06, duration: 0.3, ease: 'back.out(2)' });
      });
      brand.addEventListener('mouseleave', () => {
        if (prefersReducedMotion()) return;
        window.gsap.to(brandImg, { rotation: 0, scale: 1, duration: 0.3, ease: 'power2.out' });
      });
      brand.addEventListener('click', (e) => {
        e.preventDefault();
        deck.reset();
        setActiveNav(null);
        window.scrollTo({ top: 0, behavior: prefersReducedMotion() ? 'auto' : 'smooth' });
      });
    }

    navLinks.forEach((link) => {
      link.addEventListener('click', (e) => {
        e.preventDefault();
        const key = link.dataset.nav;
        pulseStagger(link, link);

        if (key === 'about') {
          setActiveNav(null);
          deck.reset();
          if (firstLine) pulseStagger(firstLine, firstLine);
          if (secondLine) {
            window.setTimeout(() => pulseStagger(secondLine, secondLine), 90);
          }
          // v2 introduced a real About section below the hero, so the link now
          // scrolls to it instead of only pulsing the hero title.
          const aboutEl = document.getElementById('about');
          if (aboutEl) {
            aboutEl.scrollIntoView({
              behavior: prefersReducedMotion() ? 'auto' : 'smooth',
              block: 'start',
            });
          }
        } else if (key === 'works') {
          setActiveNav(null);
          deck.ripple();
          const worksEl = document.getElementById('works');
          if (worksEl && window.innerWidth <= 860) {
            worksEl.scrollIntoView({ behavior: prefersReducedMotion() ? 'auto' : 'smooth', block: 'center' });
          }
        } else if (key === 'contact') {
          setActiveNav('contact');
          modal.open(link);
        }
      });
    });

    if (contactCta) {
      contactCta.addEventListener('click', () => {
        setActiveNav('contact');
        modal.open(contactCta);
      });
    }

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        /* Ordered outermost-inward, so one press undoes exactly one thing: dismiss the
           poster, else the contact form, else the pinned strip. close() on the lightbox
           already releases the deck lock through its onClose. */
        if (lightbox && lightbox.isOpen()) {
          lightbox.close();
        } else if (modal.isOpen()) {
          modal.close();
        } else {
          deck.reset();
        }
      }
    });
    return { clearActive: () => setActiveNav(null) };
  }

  /**
   * Boots the portfolio once DOM and GSAP are available.
   */
  /**
   * Ask-34: the hero -> About handoff. Two triggers, both optional by construction:
   *
   *  1. the 10-column cream horizon (`.about__steps > span`) SCRUBS upward as the section
   *     arrives, so the ridge keeps climbing while you scroll into it and lowers again when
   *     you scroll back -- that lockstep is what "the strips move up when I scroll down" asks
   *     for, and it is why this is a scrub rather than a one-shot;
   *  2. the three content blocks play a one-shot 18px rise + fade so the section arrives
   *     rather than simply being there.
   *
   * Every animated property's resting CSS value is the visible, finished-looking one, and
   * this function writes nothing unless GSAP + ScrollTrigger are both present and the user
   * has not asked for reduced motion. A JS failure therefore yields exactly the pre-Ask-34
   * page, not a half-revealed one -- the same defensive shape initCardDeck() uses for the
   * ripple ("does NOT bail on !window.gsap" for its class writes; here there are no class
   * writes to preserve, so bailing is the whole story).
   */
  function initAboutReveal() {
    const section = document.querySelector('.about');
    if (!section) return;
    const strips = Array.from(section.querySelectorAll('.about__steps > span'));
    if (!strips.length) return;
    if (prefersReducedMotion()) return;
    if (!window.gsap || !window.ScrollTrigger) return;

    /* One clock with the rest of the page: --deck-dur is 0.5s and --deck-ease is
       cubic-bezier(0.33, 1, 0.68, 1), which is an ease-out-cubic curve -- power2.out is
       GSAP's nearest built-in, so the reveal does not introduce a fourth duration into the
       deck's timing vocabulary. */
    const rootStyle = getComputedStyle(document.documentElement);
    const readVar = (name, fallback) => {
      const n = parseFloat(rootStyle.getPropertyValue(name));
      return Number.isFinite(n) ? n : fallback;
    };
    const dur = readVar('--deck-dur', 0.5);

    /* Travel is MEASURED, not hard-coded. A hump's visible height is the distance between the
       strip's top and the section's top edge -- the part that reads against the hero. Rise
       = 12px + 0.45px per visible px, capped at 40px: the "subtle" band. At desktop,
       --step-y 0 gives 64px visible -> 40px, and --step-y 41 gives 23px -> 22.4px, so the tall
       humps climb further and the ridge sharpens instead of sliding as a slab. Using rects
       rather than the -64px/200px constants keeps this one implementation correct under the
       <=860px breakpoint too, where the container is -36/120 and the offsets scale by 0.45. */
    const docTop = (el) =>
      el.getBoundingClientRect().top + (window.scrollY || window.pageYOffset || 0);

    window.gsap.registerPlugin(window.ScrollTrigger);

    window.gsap.to(strips, {
      y: (i, el) => {
        const visible = Math.max(0, docTop(section) - docTop(el));
        return -(12 + Math.min(visible * 0.45, 28));
      },
      ease: 'none',
      scrollTrigger: {
        trigger: section,
        /* entry only: the ridge is fully risen once the section owns the screen. `top 25%`
           (not a % of the element) because the About section is >=100svh after D2. */
        start: 'top 85%',
        end: 'top 25%',
        scrub: 0.6,
        // re-run the measured function values on resize / breakpoint change
        invalidateOnRefresh: true,
      },
    });

    const blocks = ['.about__persona', '.about__bio-card', '.skill-deck']
      .map((sel) => section.querySelector(sel))
      .filter(Boolean);

    if (blocks.length) {
      /* transform + opacity only. On .about__bio-card that is safe for the Ask-32 ribbon
         because container-type: inline-size already gives the card paint containment -- it is
         its own blend group, so an extra stacking context changes nothing about the multiply. */
      window.gsap.fromTo(
        blocks,
        { y: 18, opacity: 0 },
        {
          y: 0,
          opacity: 1,
          duration: dur,
          ease: 'power2.out',
          stagger: dur * 0.18,
          // one-shot on purpose: scrolling back to the hero must not re-hide the section
          scrollTrigger: { trigger: section, start: 'top 78%', once: true },
        }
      );
    }
  }

  /**
   * ScrollTrigger is NOT in the vendored core (js/vendor/gsap.min.js is 3.12.5 core only --
   * verified: no pinSpacing/toggleActions/scrub symbols in it). It ships as
   * js/vendor/ScrollTrigger.min.js from the same 3.12.5 release; this mirrors
   * ensureGsapAndStart()'s existing CDN fallback for the plugin, and like that function it
   * degrades by simply not running.
   */
  function ensureScrollTriggerThen(run) {
    if (window.ScrollTrigger) {
      run();
      return;
    }
    const cdns = [
      'https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/ScrollTrigger.min.js',
      'https://cdn.jsdelivr.net/npm/gsap@3.12.5/dist/ScrollTrigger.min.js',
    ];
    const loadNext = (index) => {
      if (index >= cdns.length) return; // no reveal, no DOM writes: the page is as it was
      const script = document.createElement('script');
      script.src = cdns[index];
      script.crossOrigin = 'anonymous';
      script.onload = () => (window.ScrollTrigger ? run() : loadNext(index + 1));
      script.onerror = () => loadNext(index + 1);
      document.head.appendChild(script);
    };
    loadNext(0);
  }

  function bootstrap() {
    let navApi = null;
    initMascot();
    let deck = null;
    // Late-bound: deck is initialised just below, and reset() is only ever reached from a
    // click, by which time it exists.
    const lightbox = initPosterLightbox(() => deck && deck.reset());
    deck = initCardDeck((idx, el) => lightbox.open(idx, el));
    const modal = initContactModal(() => {
      if (navApi) navApi.clearActive();
    });
    initStaggerText();
    initSkillDeck();
    ensureScrollTriggerThen(initAboutReveal);
    navApi = initNavigation(deck, modal, lightbox);
  }

  /**
   * Ensures GSAP is ready (falls back to public CDNs if the local copy is unavailable).
   */
  function ensureGsapAndStart() {
    if (typeof window.gsap !== 'undefined') {
      bootstrap();
      return;
    }

    const cdns = [
      'https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/gsap.min.js',
      'https://cdn.jsdelivr.net/npm/gsap@3.12.5/dist/gsap.min.js',
    ];

    const loadNext = (index) => {
      if (index >= cdns.length) {
        console.error('Failed to load GSAP.');
        return;
      }
      const script = document.createElement('script');
      script.src = cdns[index];
      script.crossOrigin = 'anonymous';
      script.onload = () => bootstrap();
      script.onerror = () => loadNext(index + 1);
      document.head.appendChild(script);
    };

    loadNext(0);
  }

  /* The theme toggle is pure DOM work with no GSAP dependency, so wire it up
     on its own. Previously it lived inside bootstrap(), which meant a GSAP
     failure or any throw earlier in bootstrap silently left #theme-toggle with
     no click handler at all. */
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initThemeToggle);
  } else {
    initThemeToggle();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', ensureGsapAndStart);
  } else {
    ensureGsapAndStart();
  }
})();
