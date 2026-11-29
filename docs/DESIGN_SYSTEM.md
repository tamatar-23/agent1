# camelCase Design Language & Reusable CSS Template

This document codifies the visual system, typography pairing, color tokens, layout geometry, and copy-paste CSS starter template behind **camelCase** (`Matte Carbon` and `Warm Editorial Paper`). You can drop this template directly into any future React, Next.js, Vite, Astro, or static HTML project.

---

## 1. Visual Philosophy & Non-Negotiable Rules

1. **Structure via `1px` Hairlines, Not Shadows**: Panels separate through `1px solid var(--line)` borders and subtle luminance steps (`--bg` -> `--surface` -> `--surface-2`), avoiding heavy drop shadows, blurred glassmorphism, or rounded pill cards (`3px` to `4px` radius maximum).
2. **Editorial Contrast in Display Headings**: Geometric grotesk headlines (`Satoshi` Semibold, tight `-0.028em` tracking) carry **at most one** calligraphic italic word (`Instrument Serif` Italic at `1.08em` optical scale). Using the italic face once per heading creates focal tension; overusing it turns into decoration.
3. **Strict Typographic Roles**:
   - **Display & UI Controls**: `Satoshi` (`500`, `600`)
   - **Calligraphic Accent**: `Instrument Serif` (`400 italic`)
   - **Body Prose & Long-Form Reading**: `Inter` (`400`, `500`)
   - **Code, Asymptotic Bounds & Numeric Telemetry**: `JetBrains Mono` (`400`, `500`)
4. **Palette Restraint**: Warm chalk (`#EFECE6`) over matte carbon (`#0B0C0E`), paired with an instant warm stone paper (`#F6F5F1`) light mode. **Zero violet, purple, or neon gradients** anywhere. Color appears only when communicating state (`--pass` muted sage, `--fail` muted brick, `--accent` warm terracotta ochre).
5. **Anti-Slop Copy & Chrome**:
   - **Zero em dashes or en dashes** in headings, body prose, or microcopy. Use colons, commas, parentheses, or full stops.
   - **Zero artificial urgency chrome**: No pulsing green "Live now" dots, no "Try AI" gradient pills, no floating corner chat bubbles, no stat strips of invented percentages.
   - **Verb + Object Buttons**: Every primary button names what happens (`Open studio`, `Run tests`, `Submit code`, `Compare ranks`).

---

## 2. HTML `<head>` Font Loader Snippet

Include Fontshare (`Satoshi`) and Google Fonts (`Instrument Serif Italic`, `Inter`, `JetBrains Mono`) in your document `<head>`:

```html
<link rel="preconnect" href="https://api.fontshare.com" crossorigin />
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link
  href="https://api.fontshare.com/v2/css?f[]=satoshi@400,500,600,700&display=swap"
  rel="stylesheet"
/>
<link
  href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@1&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap"
  rel="stylesheet"
/>
```

---

## 3. Color Token Specification

| Token | Matte Carbon (`[data-theme="carbon"]`) | Warm Paper (`[data-theme="paper"]`) | Role |
| :--- | :--- | :--- | :--- |
| `--bg` | `#0b0c0e` | `#f6f5f1` | Primary viewport canvas |
| `--surface` | `#111317` | `#eeece5` | Secondary cards, rails, and headers |
| `--surface-2` | `#16191f` | `#e5e1d7` | Active selection, hover states, inline code bg |
| `--ink` | `#efece6` | `#141413` | Primary foreground text and active icons |
| `--muted` | `#938f86` | `#5b5953` | Secondary prose, labels, and inactive controls |
| `--faint` | `#636058` | `#86837a` | Placeholders, keyboard hints, disabled copy |
| `--line` | `rgba(239, 236, 230, 0.085)` | `rgba(20, 20, 19, 0.10)` | Standard `1px` structural hairline |
| `--line-strong` | `rgba(239, 236, 230, 0.17)` | `rgba(20, 20, 19, 0.20)` | Emphasized frame, input, and ghost button border |
| `--accent` | `#c87d55` | `#9e542e` | Citation superscripts, active graph edges, focus |
| `--pass` | `#5e9e79` | `#2b754c` | Accepted test verdicts and mastered topics |
| `--fail` | `#c75d5d` | `#ad3b3b` | Failed assertions, timeouts, and errors |
| `--btn-bg` | `#efece6` | `#141413` | Solid high-contrast primary button fill |
| `--btn-ink` | `#0b0c0e` | `#f6f5f1` | Solid primary button label |

---

## 4. Standalone Copy-Paste `design-system.css` Template

Save this file as `design-system.css` in any project and toggle themes by setting `document.documentElement.dataset.theme = "carbon" | "paper"`:

```css
/* ==========================================================================
   camelCase Minimalist Editorial Design System (Carbon & Warm Paper)
   Fonts: Satoshi + Instrument Serif Italic + Inter + JetBrains Mono
   ========================================================================== */

:root,
[data-theme="carbon"] {
  --bg: #0b0c0e;
  --surface: #111317;
  --surface-2: #16191f;
  --ink: #efece6;
  --muted: #938f86;
  --faint: #636058;
  --line: rgba(239, 236, 230, 0.085);
  --line-strong: rgba(239, 236, 230, 0.17);
  --accent: #c87d55;
  --pass: #5e9e79;
  --fail: #c75d5d;
  --btn-bg: #efece6;
  --btn-ink: #0b0c0e;
  --overlay: rgba(6, 7, 9, 0.72);

  --font-display: "Satoshi", "Inter", -apple-system, BlinkMacSystemFont, sans-serif;
  --font-editorial: "Instrument Serif", Georgia, serif;
  --font-sans: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  --font-mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace;

  --radius-sm: 3px;
  --radius-md: 4px;
}

[data-theme="paper"] {
  --bg: #f6f5f1;
  --surface: #eeece5;
  --surface-2: #e5e1d7;
  --ink: #141413;
  --muted: #5b5953;
  --faint: #86837a;
  --line: rgba(20, 20, 19, 0.10);
  --line-strong: rgba(20, 20, 19, 0.20);
  --accent: #9e542e;
  --pass: #2b754c;
  --fail: #ad3b3b;
  --btn-bg: #141413;
  --btn-ink: #f6f5f1;
  --overlay: rgba(20, 20, 19, 0.44);
}

*,
*::before,
*::after {
  box-sizing: border-box;
}

html,
body {
  margin: 0;
  background-color: var(--bg);
  color: var(--ink);
  font-family: var(--font-sans);
  line-height: 1.55;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

/* Typography Hierarchy */
h1,
h2,
h3,
h4,
.font-display {
  font-family: var(--font-display);
  letter-spacing: -0.028em;
  color: var(--ink);
}

.h1-editorial {
  font-family: var(--font-display);
  font-weight: 600;
  font-size: clamp(2.15rem, 4.6vw, 3.65rem);
  line-height: 1.06;
  letter-spacing: -0.032em;
  margin: 0 0 1rem 0;
}

.h2-editorial {
  font-family: var(--font-display);
  font-weight: 600;
  font-size: clamp(1.7rem, 3.1vw, 2.5rem);
  line-height: 1.12;
  letter-spacing: -0.028em;
  margin: 0 0 0.75rem 0;
}

/* Single-word calligraphic accent inside Satoshi headings */
.accent-italic {
  font-family: var(--font-editorial);
  font-style: italic;
  font-weight: 400;
  font-size: 1.08em;
  letter-spacing: -0.01em;
}

code,
pre,
.font-mono {
  font-family: var(--font-mono);
}

/* Equal Left & Right Content Container */
.wrap {
  width: 100%;
  max-width: 1240px;
  margin-inline: auto;
  padding-inline: clamp(24px, 5vw, 64px);
}

/* Full-Screen Editorial Section Rhythm */
.screen-section {
  min-height: 100svh;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  border-bottom: 1px solid var(--line);
  padding-block: 1.5rem;
}

/* Hairline Surface Card */
.panel {
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  padding: 1.5rem;
}

/* Tactile Buttons (1px hover step, 0.5px active press) */
.btn-primary {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  background: var(--btn-bg);
  color: var(--btn-ink);
  font-family: var(--font-display);
  font-weight: 600;
  font-size: 0.875rem;
  padding: 10px 18px;
  border: 1px solid var(--btn-bg);
  border-radius: var(--radius-md);
  cursor: pointer;
  text-decoration: none;
  transition: transform 140ms ease, opacity 140ms ease;
}

.btn-primary:hover {
  transform: translateY(-1px);
  opacity: 0.93;
}

.btn-primary:active {
  transform: translateY(0.5px);
}

.btn-ghost {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  background: transparent;
  color: var(--ink);
  font-family: var(--font-display);
  font-weight: 500;
  font-size: 0.875rem;
  padding: 10px 16px;
  border: 1px solid var(--line-strong);
  border-radius: var(--radius-md);
  cursor: pointer;
  text-decoration: none;
  transition: transform 140ms ease, background-color 140ms ease;
}

.btn-ghost:hover {
  transform: translateY(-1px);
  background: var(--surface);
}

.btn-ghost:active {
  transform: translateY(0.5px);
}

/* Icon-Only Theme Switcher */
.btn-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border-radius: var(--radius-sm);
  border: 1px solid transparent;
  background: transparent;
  color: var(--muted);
  cursor: pointer;
}

.btn-icon:hover {
  color: var(--ink);
  background: var(--surface);
  border-color: var(--line);
}

@media (prefers-reduced-motion: reduce) {
  .btn-primary,
  .btn-ghost {
    transition: none !important;
    transform: none !important;
  }
}
```

---

## 5. Signature Markup Recipes

### Wordmark (`Satoshi` + `Instrument Serif Italic`)

```html
<a href="/" class="font-display" style="font-weight:600; font-size:1.22rem; letter-spacing:-0.035em; text-decoration:none; color:var(--ink);">
  <span>camel</span><span class="accent-italic">Case</span>
</a>
```

### Editorial Headline Pattern

```html
<h1 class="h1-editorial">
  Algorithm practice built around formal <span class="accent-italic">invariants</span>.
</h1>
```

### Global `Ctrl+Alt+T` Theme Shortcut Snippet (Vanilla JS / TypeScript)

```ts
window.addEventListener(
  'keydown',
  (e: KeyboardEvent) => {
    if (e.ctrlKey && e.altKey && (e.code === 'KeyT' || e.key.toLowerCase() === 't')) {
      e.preventDefault();
      const root = document.documentElement;
      const next = root.getAttribute('data-theme') === 'paper' ? 'carbon' : 'paper';
      root.setAttribute('data-theme', next);
      localStorage.setItem('theme', next);
    }
  },
  true, // capture phase so embedded code editors do not swallow the shortcut
);
```

### Custom Monaco Editor Theme Definitions

```ts
monaco.editor.defineTheme('camelcase-carbon', {
  base: 'vs-dark',
  inherit: true,
  rules: [
    { token: 'comment', foreground: '636058', fontStyle: 'italic' },
    { token: 'keyword', foreground: 'c87d55' },
    { token: 'string', foreground: '8ab096' },
    { token: 'number', foreground: 'd2b48c' },
  ],
  colors: {
    'editor.background': '#0b0c0e',
    'editor.foreground': '#efece6',
    'editorLineNumber.foreground': '#4a4843',
    'editorLineNumber.activeForeground': '#938f86',
    'editor.lineHighlightBackground': '#111317',
    'editorCursor.foreground': '#efece6',
  },
});
```
