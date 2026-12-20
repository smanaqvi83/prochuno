---
name: ProChuno
description: Plain, official-feeling directory of PPIB/AEDB-certified solar installers in Pakistan.
colors:
  paper: "#F7F9FC"
  paper-2: "#EEF2F8"
  paper-3: "#E2E8F2"
  sheet: "#FFFFFF"
  ink: "#14213D"
  ink-2: "#2B3A55"
  muted: "#5B6B82"
  rule: "#E3E8F0"
  rule-2: "#C5CEDB"
  sun-orange: "#C2410C"
  sun-orange-deep: "#9A3412"
  focus-blue: "#2563EB"
  call-amber: "#F2A007"
  call-amber-deep: "#E19500"
  call-amber-ink: "#1C1403"
  whatsapp-green: "#13793F"
  whatsapp-green-deep: "#0F6634"
  valid-bg: "#DCFCE7"
  valid-ink: "#166534"
  valid-dot: "#16A34A"
  capacity-bg: "#CCFBF1"
  capacity-ink: "#115E59"
  error: "oklch(52% 0.19 27)"
  night-paper: "#0B1120"
  night-sheet: "#111827"
  night-ink: "#F9FAFB"
typography:
  display:
    fontFamily: "Hanken Grotesk, ui-sans-serif, system-ui, sans-serif"
    fontSize: "clamp(2rem, 2.2vw + 1.2rem, 2.75rem)"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "-0.02em"
  headline:
    fontFamily: "Hanken Grotesk, ui-sans-serif, system-ui, sans-serif"
    fontSize: "clamp(1.375rem, 1vw + 1rem, 1.75rem)"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "-0.02em"
  title:
    fontFamily: "Hanken Grotesk, ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.25rem"
    fontWeight: 600
    lineHeight: 1.2
    letterSpacing: "-0.01em"
  body:
    fontFamily: "Hanken Grotesk, ui-sans-serif, system-ui, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.55
  label:
    fontFamily: "Hanken Grotesk, ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 500
    lineHeight: 1
  figure:
    fontFamily: "IBM Plex Mono, ui-monospace, monospace"
    fontSize: "0.8125rem"
    fontWeight: 500
    lineHeight: 1.2
rounded:
  control: "8px"
  card: "12px"
  full: "999px"
spacing:
  3xs: "2px"
  2xs: "4px"
  xs: "8px"
  sm: "12px"
  md: "16px"
  lg: "24px"
  xl: "40px"
  2xl: "64px"
  3xl: "96px"
components:
  button-default:
    backgroundColor: "transparent"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "12px 16px"
  button-call:
    backgroundColor: "{colors.call-amber}"
    textColor: "{colors.call-amber-ink}"
    rounded: "{rounded.control}"
    padding: "12px 16px"
  button-call-hover:
    backgroundColor: "{colors.call-amber-deep}"
  button-whatsapp:
    backgroundColor: "{colors.whatsapp-green}"
    textColor: "{colors.sheet}"
    rounded: "{rounded.control}"
    padding: "12px 16px"
  button-whatsapp-hover:
    backgroundColor: "{colors.whatsapp-green-deep}"
  button-ghost:
    backgroundColor: "transparent"
    textColor: "{colors.ink-2}"
    rounded: "{rounded.control}"
    padding: "12px 16px"
  card-installer:
    backgroundColor: "{colors.sheet}"
    textColor: "{colors.ink-2}"
    rounded: "{rounded.card}"
    padding: "14px 24px"
  status-valid:
    backgroundColor: "{colors.valid-bg}"
    textColor: "{colors.valid-ink}"
    rounded: "{rounded.full}"
    padding: "5px 10px"
  status-lapsed:
    backgroundColor: "transparent"
    textColor: "{colors.muted}"
    rounded: "{rounded.full}"
    padding: "5px 10px"
  chip-capacity:
    backgroundColor: "{colors.capacity-bg}"
    textColor: "{colors.capacity-ink}"
    rounded: "{rounded.full}"
    padding: "4px 10px"
  input-field:
    backgroundColor: "{colors.sheet}"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "12px"
---

# Design like ProChuno

This file is the design authority for prochuno.com. Read it, and [PRODUCT.md](PRODUCT.md), before any change to `src/site.css`, page templates in `build.py`, the tools' UI scripts in `src/`, page copy, or images. The frontmatter above holds the tokens; `src/site.css` exposes them as CSS custom properties. Its layout follows Vercel's published agent design file (vercel.com/design.md); the identity is ProChuno's own. Do not borrow Vercel's look, type or marks.

## Brand context

**Creative North Star: "The Trusted Notice Board".** A neighbourhood notice board for certified solar names: civic, plain and approachable. The page is a cool grey sheet; each installer is a flat white card pinned to it with a hairline edge. Nothing is dressed up, because the product's whole claim is that it shows the official PPIB/AEDB record and nothing more. Warmth comes from one burnt-orange accent, used like a pen mark on a notice, and two honest action colours (amber to call, green for WhatsApp).

**Hold:** plain, factual, calm, useful, fair to installers. Confidence comes from the official record, dated sources and working tools, not from adjectives.

**Avoid:** hype, superlatives as claims, urgency tricks, false certainty, anything that implies ProChuno certifies, verifies, ranks or endorses an installer, and any look that reads as a generic SaaS template, a lead-gen landing page or a marketplace with stars.

**Voice for copy:**
- Short sentences, everyday English for a homeowner on a phone. Name the unit with every figure (kW, kWp, PKR, units/kWh).
- Keep every qualifier the source has ("as printed on the PPIB list", "reported price", "estimate"). Never round a range into one number.
- "Best", "top", "trusted" and "leading" may appear only as the words people search for (for example a FAQ question "Which solar company in Lahore is the best?") and the answer must explain that ProChuno does not rank. Never as ProChuno's claim about an installer.
- No em dashes in prose; use a comma, colon, full stop or brackets. A lone "—" is allowed only as the empty-value placeholder in a table or result cell.
- No rhetorical questions in headings except real FAQ questions, and no "not X, but Y" rebuttal rhythm.

## Choose the surface and its canvas

| Surface | Where it is seen | What leads | Notes |
|---|---|---|---|
| Home / directory (`index.html`) | Phone from Google or WhatsApp share | Search and the installer list | Search reachable in the first screen at 360px |
| City pages (`solar-installers-<city>.html`) | Phone from "solar companies in <city>" searches | H1 with city, count, then the list | Count and dates in mono figures |
| Installer profile | Phone, often from a city page | Name, status pill, PPIB fields, call/WhatsApp | PPIB fields only; no ratings |
| Guides (`guides/`, prices, net metering) | Phone and desktop reading | The answer in the first paragraph, then evidence | 65ch measure; every figure dated and linked |
| Tools (size calculator, payback, quote comparison, winter solar) | Phone, used with a bill in hand | Inputs, then one clear result | Result figures in mono; show the assumption used |
| Print worksheet (quote comparison) | Paper, A4 | The table | Print styles only; no theme toggle, no nav |
| Social / OG image (`static/og.png`) | WhatsApp and Facebook previews, small | Wordmark and one line | Must read at thumbnail size |
| MCP output (`/mcp`) | AI assistants | Data only | No styling; the data honesty rules apply |

## Logo and wordmark

Use the real files only: `static/logo.png` (navy tile with the sun mark), `static/apple-touch-icon.png` and `static/og.png`, plus the wordmark the top bar already renders. Do not redraw the mark, set "ProChuno" in another font beside it, recolour it, or invent a sub-brand or product mark.

## Use this priority order

When requirements compete, earlier items win:

1. **Data honesty and the record.** PPIB/AEDB fields, dates, units, qualifiers, sources and computed Valid/Lapsed status stay exactly as they are (see CLAUDE.md's data honesty rules).
2. **The existing stack.** Static pages from `build.py`, one stylesheet, the Cloudflare Worker, no framework, no new font, no third-party UI library.
3. **Access and speed.** WCAG AA in both themes, low-end Android on slow mobile data as the baseline.
4. **The visitor's job.** Finding a certified installer, sizing a system, understanding price and what to ask must be clear on the first screen.
5. **ProChuno's identity.** Tokens, type, hairlines and restraint from this file.
6. **Fit to the surface.** Density and chrome per the canvas table above.
7. **Composition and polish.** Layout, motion and interaction refinements, without weakening the above.

## Integrate with the codebase

- Change design only in `src/site.css` and the templates in `build.py` (plus the tools' own UI scripts in `src/`). `prochuno-site/` is generated and never committed.
- Use the existing custom properties (`--color-*`, `--space-*`, `--radius-*`, `--text-*`, `--font-*`, `--card-shadow`). Do not add a raw hex, a new font or a one-off size in a rule. If a new token is truly needed, add it to the frontmatter here and to both themes in `site.css`, and check its contrast.
- Every colour change must work in light, night (`data-theme="dark"`) and print.
- The only network resources are the site's own files, the Web3Forms endpoint and the analytics already in `static/analytics.js`. No CDNs, icon fonts or embeds.
- `.impeccable/design.json` is generated from this file; regenerate it with impeccable after token changes rather than editing it by hand.

## Work in four passes

### 1. Frame the visitor's job
Name who lands on the page (homeowner, small business or installer), from where (usually a phone search), and what they must decide or do next. Find the strongest answer the record supports, its source, and any caveat that changes it (a lapsed certificate, an old price report). Keep what the record says separate from what ProChuno infers.

### 2. Choose the composition
Lead with the answer or the list, not with marketing. Reject the stock template for the category (hero, three feature cards, testimonial strip, CTA band). Sketch two different structures before picking one. Squint at the result: one dominant element per screen.

### 3. Apply the visual system
Apply the Colors, Typography, Layout, Elevation, Shapes and Components sections below, then the row of the canvas table that matches the surface.

### 4. Inspect and revise
Build and look at the page before calling it done. Fix the worst defect, then look again. See the review checklist at the end of this file.

## Colors

A restrained cool-neutral palette with one warm accent. Action colours are separate from the brand accent.

### Primary
- **Burnt Sun Orange** (#C2410C): the brand accent. Link underlines, hover underlines, text selection tint, caret, the "new" badge, and the brand wordmark's emphasised letters. Deepens to **Kiln Orange** (#9A3412) for warning text. In dark mode the accent becomes amber (#F2A007) for contrast.

### Secondary (action colours)
- **Call Amber** (#F2A007, hover #E19500, ink #1C1403): the primary call-to-action button. Dark ink on amber, because white on this amber fails AA.
- **WhatsApp Green** (#13793F, hover #0F6634, ink white): the WhatsApp button only.

### Tertiary (status and capability)
- **Valid Green** (bg #DCFCE7, ink #166534, dot #16A34A): the "Valid" certificate pill.
- **Capacity Teal** (bg #CCFBF1, ink #115E59): category-capacity chips (C1/C2/C3 and similar).
- **Focus Blue** (#2563EB): focus rings only. **Error** (oklch 52% 0.19 27) and **Success** (oklch 50% 0.12 150) for form feedback.

### Neutral
- **Cool Paper** (#F7F9FC): page background. **Paper 2** (#EEF2F8) hover and quiet fills, **Paper 3** (#E2E8F2) deeper fills.
- **Sheet White** (#FFFFFF): cards and the sticky top bar.
- **Navy Ink** (#14213D) headings; **Slate Ink** (#2B3A55) body text; **Muted Slate** (#5B6B82) hints, captions, breadcrumbs.
- **Hairline** (#E3E8F0) and **Strong Hairline** (#C5CEDB): rules and input borders.
- **Night theme:** paper #0B1120, sheet #111827, ink #F9FAFB.

### Named Rules
**The Status-Is-Not-Colour Rule.** "Valid" and "Lapsed" differ by shape and word (filled pill with dot vs dashed outline), never by colour alone. Do not restyle them so that colour is the only difference.

**The Action-Colours-Are-Actions Rule.** Amber means "call", green means "WhatsApp". Neither is used for decoration, status, or emphasis.

**The One Pen-Mark Rule.** Burnt Sun Orange is a thin accent (underlines, small badges). It never becomes a large fill or a background.

## Typography

**Display Font:** Hanken Grotesk (with ui-sans-serif, system-ui)
**Body Font:** Hanken Grotesk (same family; weights 400, 500, 600, plus 700 headings)
**Label/Mono Font:** IBM Plex Mono (400, 500) for figures only

**Character:** One approachable humanist sans across everything keeps the page quiet and fast to load; the mono face marks numbers as data. Headings are bold with slightly negative tracking; body is regular at a comfortable 1.55 line height.

### Hierarchy
- **Display** (700, clamp 2rem to 2.75rem, 1.2, -0.02em): page-level headlines where used.
- **Hero H1** (700, clamp 1.625rem to 2rem, 1.15): the main heading on listing and city pages.
- **Headline** (700, clamp 1.375rem to 1.75rem, 1.2): section H2.
- **Title** (600, 1.25rem, 1.2, -0.01em): card names and H3.
- **Body** (400, 1rem, 1.55): paragraphs, capped at 65ch.
- **Label** (500, 0.875rem, 1): nav, buttons, form labels.
- **Figure** (IBM Plex Mono 400-500, 0.8125rem): counts, dates, capacities, news dates.

### Named Rules
**The Figures-In-Mono Rule.** Numbers that are data (counts, kW, dates) use IBM Plex Mono with tabular numerals; prose numbers stay in the sans.

**The Sixty-Five Rule.** Unclassed paragraphs cap at 65ch; news items at 72ch.

## Layout

A single centred column (`.wrap`, 1200px max) inside a page gutter of 32px, tightening to 24px at 60rem and 16px at 40rem. Vertical rhythm uses a spacing scale from 2px to 96px (3xs through 3xl; 144px for the largest breaks) and section gaps of 80px, shrinking to 56px and 48px on narrower screens. Cards and results stack in a grid; a sticky results bar and a sticky top bar keep search and contact reachable. The primary nav hides below 900px; on phones the call label collapses to a WhatsApp icon only. Breakpoints in use: 60rem, 40rem, 900px, 560px, 480px, 420px, 380px, 340px, and 1024px for the widest layouts. Horizontal overflow is clipped site-wide, so nothing may rely on a sideways scroll.

## Elevation & Depth

Flat by default, shadow on response. Structure comes from 1px hairline rules and the step between paper, sheet, and the paper tints. Shadows appear only as feedback or on floating overlays: an installer card gains a faint two-layer shadow on hover, and things that float above the page while open (tooltips, the Guides & tools menu, the open select list) use the card-hover shadow. Static panels and cards at rest have none. The sticky top bar uses only a hairline underline.

### Shadow Vocabulary
- **Card hover** (`0 1px 2px rgb(20 33 61 / .06), 0 4px 14px rgb(20 33 61 / .06)`): cards on hover. In dark mode the same role uses `0 1px 2px rgb(0 0 0 / .5), 0 8px 24px rgb(0 0 0 / .45)`.
- **Tooltip** (`0 4px 16px rgb(0 0 0 / .35)`): the status explainer tooltip, on a navy ink surface.

### Named Rules
**The Flat-Until-Touched Rule.** No resting shadows on cards, panels or bars. A shadow means "you are interacting with this" or "this is floating over the page". The sticky top bar uses only its 1px bottom border, not a border plus a shadow.

## Shapes

Soft but not bubbly. Controls and small surfaces use an 8px radius; cards use 12px; status pills and capacity chips are fully rounded (999px); the theme toggle and a few chips are circular or square-cornered by exception. Borders are always 1px hairlines; a 2px bar is reserved for rare emphasis. A dashed outline signals "not current" (Lapsed status, disabled segmented buttons).

## Components

Plain and dependable: every control looks like what it does, with no decoration beyond state.

### Buttons
- **Shape:** 8px radius, 12px by 16px padding, 0.875rem medium label, inline icon 16px with 8px gap.
- **Default:** transparent with a strong hairline border and navy ink text; hover fills with Paper 2; active nudges down 1px.
- **Call (primary):** Call Amber fill, dark ink, bold; hover to deeper amber. Submit buttons use the same style.
- **WhatsApp:** WhatsApp Green fill, white text, bold; hover to deeper green.
- **Ghost:** hairline border and Slate Ink text; hover darkens the border to ink.
- **Disabled:** muted text and hairline border, `not-allowed` cursor, no motion.
- **On the navy compare bar:** the main action is a Sheet White fill with navy ink; the others are white-outlined. Never orange or amber there (amber would read as "call" in the night theme).

### Chips and Status
- **Status Valid:** pale green fill, dark green text, leading dot, fully rounded, 600 weight.
- **Status Lapsed:** transparent, dashed muted border, muted text, fully rounded.
- **Capacity chip:** teal fill and ink, fully rounded, 700 weight. Plain chips are square-cornered with a hairline border and a mono figure.
- **Segmented buttons:** outlined 8px controls; pressed state fills navy with white text.

### Cards / Containers
- **Corner Style:** 12px.
- **Background:** Sheet White on the Cool Paper page.
- **Shadow Strategy:** flat; faint two-layer shadow and a stronger border on hover (see Elevation).
- **Border:** 1px hairline.
- **Internal Padding:** 14px vertical, 24px horizontal. The whole card is clickable through a stretched title link; inner actions sit above it.

### Inputs / Fields
- **Style:** Sheet fill, 1px strong hairline, 8px radius, 12px padding; labels above at 0.875rem medium. Search fields carry an 18px muted icon inset 12px from the left.
- **Focus:** a 2px Focus Blue outline offset 2px (dark mode: amber).
- **Error / Disabled:** error text uses the error token; disabled selects fill with Paper 2 and mute their text.

### Navigation
Sticky white top bar with a hairline underline: wordmark (navy tile with a sun mark, emphasised letters in the accent) at left, text nav in Slate Ink at 0.875rem medium that underlines in the accent on hover, then a WhatsApp/call link, a call button, and a 36px theme toggle. Below 900px the text nav is hidden; below 420px the bilingual sub-line hides.

### News item
Hairline-topped row: mono date, 1.25rem title link (no underline until hover), summary, small muted source line; max 72ch.

## Reject generated-design reflexes

Remove these when you see them; do not restyle them into something similar:

- Uppercase, letter-spaced eyebrows or kickers, and numbered section labels (01 / 02 / 03).
- Em dashes in prose.
- Decorative gradients, glows, blobs, textures, glass or blur effects, and shadows on resting surfaces.
- A centred hero with two buttons followed by a grid of icon cards.
- Stat-counter bands ("800+ installers, 50+ cities") repeated as decoration, metric boxes, and cards nested in cards.
- Pills for ordinary metadata. Only the Valid/Lapsed status and C1/C2/C3 capacity are pills; everything else is a square chip or plain text.
- Icon tiles, emoji as icons, stock photos of panels or smiling families, AI-generated imagery, and fake screenshots.
- Star ratings, review counts, "verified", "top rated" or "trusted" badges, testimonial carousels and customer-logo strips (see PRODUCT.md: none of these exist).
- Cream or off-white backgrounds, italic accent words in headlines, pill-shaped buttons, monospace used for labels rather than figures, burnt orange as a fill.
- Tiny muted text below 0.75rem, one-off font sizes, and borders added to prop up weak hierarchy.
- Tables squeezed until words break, or charts that decorate rather than answer; label values directly.
- The same section layout repeated for different questions, and a summary of the page at the end of the page.
- Invented figures, dates, savings, installer counts, interface states or quotes.
- Hype words, urgency ("limited time", "act now") and rhetorical questions.
- Full-screen splash screens or loading overlays that cover the page on arrival.

When a new unwanted pattern turns up, add it to this list by name.

## Foundation values

The frontmatter is the source of truth. In `src/site.css` the same values appear as `--color-*` (light block, then night block, then print), `--space-*` (2px to 96px), `--radius-pill` (8px, controls) and `--radius-card` (12px), the `--text-*` scale and the three `--font-*` families. Status pills and capacity chips set `999px` directly.

## Accessibility and responsive behaviour

These are requirements, not polish.

- One descriptive H1 per page, headings in order, landmarks (`header`, `main`, `footer`, `nav`), and source order that matches reading order.
- Native controls (`button`, `a`, `select`, `input`, `details`) with visible labels or accessible names. Visible focus: 2px Focus Blue, offset 2px (amber in the night theme).
- WCAG AA for every text pair in both themes. Meaning is never carried by colour alone (Valid vs Lapsed is shape plus word).
- Tables are real `<table>` elements with header cells; on narrow screens they scroll inside their own wrapper. Nothing else may need a sideways scroll, and the page clips horizontal overflow.
- Reflow before shrinking: at 360px nothing is cut off. Keep touch targets comfortable (aim for 44px on new controls) and never shrink existing ones.
- Motion respects `prefers-reduced-motion`. Listings, profiles and guides are server-rendered HTML that read without JavaScript; only filters, the compare bar and the tools need it.

### Review checklist before a design change ships

1. `python3 build.py` runs clean, and the `src/*.check.*` checks still pass.
2. First screen at 360px answers the page's question (search, list, result or answer).
3. Light and night themes both checked; print checked for the worksheet.
4. No new raw hex, font, resting shadow, gradient, em dash in prose, or pattern from the reject list.
5. Copy keeps every qualifier and unit, and makes no claim beyond the record.
6. Contrast AA for any new colour pair; focus visible on every new control.
