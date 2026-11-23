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

# Design System: ProChuno

## Overview

**Creative North Star: "The Trusted Notice Board"**

A neighbourhood notice board for certified solar names: civic, approachable, and plain. The page is a cool grey sheet; each installer is a flat white card pinned to it with a hairline edge. Nothing is dressed up, because the product's whole claim is that it shows the official PPIB/AEDB record and nothing more. Warmth comes from a single burnt-orange accent used the way a pen mark is used on a notice, and from two honest action colours (amber to call, green for WhatsApp) that look like what they do.

Density is moderate and phone-first. Content sits in a 1200px column with a 32px gutter that tightens to 16px on phones; cards stack and read at a glance. Type is one humanist grotesque with a mono face reserved for figures (counts, dates, capacities). A full dark theme (`data-theme="dark"`) re-maps the same roles rather than inventing a second look.

**Key Characteristics:**
- Cool grey paper, navy ink, one burnt-orange accent; amber and green appear only on action buttons.
- Flat by default; hairline rules (1px) do the structural work.
- Status is a shape and a word, never colour alone (filled dot pill = Valid, dashed outline = Lapsed).
- Figures in IBM Plex Mono with tabular numerals.
- Every text pair passes WCAG AA in both themes.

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

Flat by default, shadow on response. Structure comes from 1px hairline rules and the step between paper, sheet, and the paper tints. Shadows appear only as feedback: an installer card gains a faint two-layer shadow on hover, and tooltips lift above content. The sticky top bar uses only a hairline underline.

### Shadow Vocabulary
- **Card hover** (`0 1px 2px rgb(20 33 61 / .06), 0 4px 14px rgb(20 33 61 / .06)`): cards on hover. In dark mode the same role uses `0 1px 2px rgb(0 0 0 / .5), 0 8px 24px rgb(0 0 0 / .45)`.
- **Tooltip** (`0 4px 16px rgb(0 0 0 / .35)`): the status explainer tooltip, on a navy ink surface.

### Named Rules
**The Flat-Until-Touched Rule.** No resting shadows on cards or panels. A shadow means "you are interacting with this".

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

## Do's and Don'ts

### Do:
- **Do** let hairlines and the paper tints carry structure; keep resting surfaces flat.
- **Do** keep text pairs at WCAG AA in both light and night themes; verify new colours before adding them.
- **Do** show Valid vs Lapsed with both shape and wording (filled dot pill vs dashed outline).
- **Do** use amber only for call actions and green only for WhatsApp.
- **Do** use IBM Plex Mono with tabular numerals for counts, dates, and capacities.
- **Do** keep touch targets comfortable on phones and design for slow connections (one font family plus a mono, no heavy imagery).

### Don't:
- **Don't** invent ratings, stars, review counts, "verified" badges, or testimonials; the design has no component for them on purpose.
- **Don't** restyle certificate status into a different meaning or hand-set it; it comes from `cert_status()` at build time.
- **Don't** use burnt orange as a large fill or a background.
- **Don't** add resting shadows, gradients, or glass effects.
- **Don't** rely on colour alone for any state.
- **Don't** put Google ratings or Google-sourced content into the UI; link out instead.
