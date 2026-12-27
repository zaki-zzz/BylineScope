---
schema: zaki-zzz/design-md@1
system: zaki-zzz-instrument-v1
posture: local-first-forensic-workbench
tokens:
  --zz-bg-stone: "#f6f7f4"
  --zz-surface: "#ffffff"
  --zz-surface-muted: "#edf1ed"
  --zz-pine: "#142f2d"
  --zz-obsidian: "#0f1716"
  --zz-ink: "#142825"
  --zz-ink-muted: "#4b5e58"
  --zz-lime: "#d6eb83"
  --zz-lime-edge: "#99b743"
  --zz-accent-ink: "#155e4b"
  --zz-forest-ink: "#2d6a4f"
  --zz-warn-ink: "#7d4d0b"
  --zz-fault-ink: "#932d09"
  --zz-border: "#cdd7d0"
  --zz-border-strong: "#9db0a5"
  --zz-focus: "#0052a6"
radii:
  sm: "6px"
  md: "8px"
  lg: "12px"
shadows:
  cast_blur: "none"
  focus_ring: "2px solid var(--zz-focus)"
typography:
  sans: 'system-ui, -apple-system, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif'
  mono: '"JetBrains Mono", "IBM Plex Mono", Consolas, ui-monospace, monospace'
  cjk_enhancement: "text-autospace: normal; text-spacing-trim: space-first"
  numeric: "font-variant-numeric: tabular-nums"
omitted:
  - marketing-hero-carousels
  - glassmorphism-backdrop-blur
  - decorative-purple-neon-gradients
  - external-audio-mp3-wav-assets
  - third-party-font-cdns
---

# zaki-zzz Engineering & Interface Contract

> Concise machine-and-human design contract (`<= 110` lines to prevent LLM context truncation).

## 1. Five-Layer Instrument Architecture
1. **01 Zero-Backend Substrate**: Local-first browser/stdlib execution; sensitive inputs stay offline; exports carry SHA-256 verification receipts.
2. **02 ISA-101 Visual Silence**: Neutral stone (`#f6f7f4`) or dark slate/obsidian (`#0f1716`) canvas. Normal states remain quiet muted gray (`#4b5e58`). High-energy color is strictly reserved for primary actions, active selections, or verified anomalies.
3. **03 Swiss Cartographic Hierarchy**: Zero blurred drop-shadows (`box-shadow` blur must be `0px`) and zero `text-shadow`. Convey elevation with `1px` hairline borders (`#cdd7d0` / `#9db0a5`) and surface steps (`#ffffff` vs `#edf1ed`). Radii stay crisp (`6px`, `8px`, `12px`; never `18px+`).
4. **04 Native CJK & Tabular Precision**: Progressive `text-autospace: normal` and `text-spacing-trim: space-first`. Chinese headings (`:lang(zh)`) must use `letter-spacing: 0` (never negative Latin tracking) and clean sans/mono hierarchy (no `SimSun`/`Georgia` display headers). Every metric, counter, hash, and table uses `tabular-nums`.
5. **05 Procedural Audio & Hard CI Gates**: Optional Web Audio API tactile micro-feedback uses one lazy `AudioContext`, zero audio files, `<= 0.25` gain, explicit mute toggle (default off), and auto-mute under `prefers-reduced-motion: reduce`.

## 2. Dual-Verified Contrast Math (WCAG 2.1 + APCA)
- **HARD BAN — Light-Surface Lime Ink**: Never use `#d6eb83` as foreground text, icon, or hairline border on `#ffffff` (`1.31:1`, APCA Lc `15.1`) or `#f6f7f4` (`1.22:1`, Lc `10.1`).
- **Polarity-Inverted Focal Anchor**:
  - Light surfaces: `#d6eb83` fill with `#142f2d` text (`10.90:1` AAA, Lc `83.3`).
  - Dark surfaces (`#142f2d` / `#0f1716`): `#d6eb83` foreground signal (`10.90:1` to `13.92:1` AAA, Lc `-84.6` to `-87.8`).
- **Light-Surface Accessible Greens**: Links and secondary green text on white/stone must use `#155e4b` (`7.64:1` AAA), `#2d6a4f` (`5.94:1` AA, Lc `76.5`), or `#3a5a40` (`7.73:1` AAA, Lc `86.8`).
- **Color Redundancy**: Never encode status by color alone; always pair with an explicit text label, border weight, or shape. Never blink text.

## 3. Do's and Don'ts
- **DO** reference `var(--zz-*)` tokens and preserve visible `:focus-visible` outlines on every interactive control.
- **DO** keep primary task inputs and offline sample triggers above the fold without marketing fluff.
- **DON'T** introduce blurred `box-shadow`, purple/indigo SaaS gradients, pill- bloated `20px+` cards, or unverified external CDN calls.
- **DON'T** remove or weaken CSP headers, SHA-256 manifest checks, or loopback origin guards.
