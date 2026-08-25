# Moment Market — Design System

A premium light SaaS system for a hockey ad pricing intelligence platform. Think Stripe Dashboard × Bloomberg terminal × sports command center. Not a report. Not a deck.

## 1. Typography
- **Primary UI**: Plus Jakarta Sans, system-ui, sans-serif
- **Numeric / data**: IBM Plex Mono, ui-monospace, monospace
- **Hierarchy**
  - Display / hero number — 40 / 48 / 700 / -0.04em (mono, tabular-nums)
  - H1 — 32 / 40 / 700 / -0.03em
  - H2 — 24 / 32 / 650 / -0.02em
  - H3 — 18 / 28 / 650
  - Body — 14 / 22 / 450
  - Caption — 12 / 18 / 500; uppercase labels use letter-spacing 0.06em

KPI numbers render in IBM Plex Mono with `font-variant-numeric: tabular-nums` for perfect column alignment.

## 2. Color tokens
Bind these to CSS variables and reuse everywhere.

| Token | Hex | Use |
|---|---|---|
| --bg | #F5F7FA | Page background |
| --surface | #FFFFFF | Cards |
| --surface-alt | #EEF3F8 | Sidebar, subtle rails |
| --text | #0B1220 | Primary text |
| --muted | #667085 | Labels, captions |
| --subtle | #98A2B3 | Tertiary text |
| --border | #D9E2EC | Card/table borders |
| --primary | #0B1F3A | Navy — authority |
| --primary-soft | #E8F0FA | Navy tint |
| --accent | #006DFF | Interactive blue |
| --accent-soft | #E7F0FF | Hover, focus, chip |
| --revenue | #087443 | Positive revenue only |
| --revenue-soft | #E6F4EC | |
| --warning | #B7791F | Caution, review |
| --warning-soft | #FFF4DB | |
| --danger | #B42318 | Risk, error |
| --danger-soft | #FEE4E2 | |
| --tier-standard | #667085 | |
| --tier-elevated | #2563EB | |
| --tier-premium | #7C3AED | |
| --tier-clutch | #B7791F | |
| --tier-iconic | #C2410C | |
| --tier-historic | #9A3412 | |
| --tier-upside | #0E7490 | Opportunistic Upside |

Rules: navy = authority, electric blue = interaction, green only for positive revenue, amber = caution, red only for risk. Never encode status with color alone — always pair with a text label (Strong, Review, Needs Data).

## 3. Layout & spacing
Strict 8-pt grid.
- Page padding: 24px (mobile) / 32px (desktop)
- Card padding: 16px small / 24px default
- Section spacing: 24px within a group, 32px between groups
- Small gaps: 8px, 12px
- Card radius: 16px; badge radius: 999px
- 1px `--border` on cards; shadow only `0 1px 2px rgba(11,31,58,.04)`
- No heavy drop shadows, no gradient fills

## 4. Responsive
- KPI grid wraps 4 → 2 → 1 by width
- Tables scroll horizontally rather than overflowing the page
- Charts min-height 220px, max-height 320px
- Sidebar collapses cleanly under 900px

## 5. Accessibility
- Text contrast: --text on --surface passes AAA; --muted on --surface passes AA
- Every status uses `label + color + icon-optional-text` — never color alone
- Focus rings: 2px --accent, offset 2px

## 6. Micro-interactions
- Card hover: border → --accent, transform none
- Buttons: 120ms ease background transition
- Tabs / pills: selected state has --accent underline + --text weight 600 + subtle --accent-soft fill
- No motion beyond 200ms; no scroll-jack; no gimmicks

## 7. Information architecture
Four tabs only: **Overview**, **Moment Explorer**, **Sponsor Portfolio**, **Validation**. Validation has secondary pills: Model Accuracy, Video Verification, Methodology, Data Quality.

**One metric, one home.** Revenue KPIs → Overview. Score breakdown → Moment Explorer. Sponsor operations → Sponsor Portfolio. Accuracy → Validation > Model Accuracy. Algorithm → Validation > Methodology. Video proof → Validation > Video Verification. Data warnings → Validation > Data Quality.

## 8. Empty states
`No data for current filters. Reset filters or adjust thresholds.` Never render blank charts.
