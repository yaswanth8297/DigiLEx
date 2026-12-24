# DigiLEx Design System — “Civic Clarity”

Source of truth for v2 visual design (derived from `docs/V2_SPEC.md` section 6; requirement IDs `D1`–`D5`). The client must use these design tokens and shared components and must **never** hard-code hex colours outside the token definition file.

## Design Direction

Calm, trustworthy and plain: a warm off-white page, one strong colour per module, large readable type and card-based layouts.

- **Citizen** gets the friendliest and most prominent treatment (teal accent).
- **Lawyer** is denser and authoritative (royal navy accent).
- **Admin** is neutral slate with an amber warning accent so a privileged area is never mistaken for the public app.

---

## 1. Colour Palette (`D1`)

Contrast ratios are measured against the stated background and meet WCAG AA (≥ 4.5:1 for text).

| Token | Hex | Use | Contrast |
| --- | --- | --- | --- |
| `page` | `#FBFAF7` | Page background | Base |
| `surface` | `#FFFFFF` | Cards, sheets | Base |
| `sunken` | `#F3F1EB` | Inputs, table stripes | Base |
| `line` | `#E4E0D6` | Borders, dividers | Decorative |
| `ink` | `#14202B` | Headings and body | 15.8:1 on `page` |
| `ink-2` | `#475467` | Secondary text | 7.4:1 on `page` |
| `ink-3` | `#667085` | Hints, captions | 4.8:1 on `page` |
| `citizen-600` | `#0F766E` | Citizen primary (teal), buttons and links | 5.5:1 with white text |
| `citizen-50` | `#E6F4F1` | Citizen tints and highlights | Text `#115E59` on it: 6.7:1 |
| `lawyer-700` | `#1E40AF` | Lawyer primary (royal navy), buttons and links | 8.7:1 with white text |
| `lawyer-900` | `#1E3A8A` | Lawyer headings and rail | 10.4:1 with white text |
| `admin-800` | `#1F2937` | Admin sidebar and primary buttons (slate) | 14.7:1 with white text |
| `admin-warn` | `#B45309` | Admin warning bar, dangerous actions | 5.0:1 with white text |
| `highlight` | `#F59E0B` | Home page metric accents and badges only | Text `#14202B` on it: 7.7:1 |
| `risk-green` | `#166534` on `#DCFCE7` | Low risk | 6.5:1 |
| `risk-amber` | `#92400E` on `#FEF3C7` | Read carefully | 6.4:1 |
| `risk-red` | `#991B1B` on `#FEE2E2` | High risk | 6.8:1 |

**Usage rules**
- Risk colours always appear together with an **icon and a word** (never colour alone).
- The `highlight` colour (`#F59E0B`) is **never** used for text on white.
- Admin warning bar uses `admin-warn` so privileged pages are unmistakably distinct.

---

## 2. Typography (`D2`)

- **UI and body:** `Inter`, with `Noto Sans Telugu` as the Telugu face. Both are bundled with the app (e.g. via `@fontsource`) with **no external font requests**, so the APK works completely offline.
- **Display headings** (home page and lawyer case brief): `Source Serif 4`, for a legal, bookish tone.

| Role | Size / Line height | Notes |
| --- | --- | --- |
| Body (default) | `16 px` | Standard UI and forms |
| Body (citizen reading screens) | `18 px` | Summaries, clause explanations, chat |
| English line height | `1.6` | Comfortable multi-line reading |
| Telugu line height | `1.75` | Extra vertical clearance for Telugu vowels/conjuncts |
| Telugu letter spacing | `0` (none) | Never apply tracking/letter-spacing to Telugu text |
| Home page headings | `24 px`, `32 px`, `44 px` | `Source Serif 4` |

---

## 3. Layout Formats (`D3`)

| Module | Web layout | Phone layout |
| --- | --- | --- |
| **Public** | Top bar, full-width sections, `1120 px` content width, card grid | Single column, sticky bottom call to action |
| **Citizen** | Top bar with five main links; dashboard of large cards (“bento” grid) with Upload and Ask as the biggest tiles; content column `720 px` for reading | Bottom navigation: Home, Documents, Ask, Learn, Settings; tools in a “More” sheet |
| **Lawyer** | Left rail (`240 px`), list and detail split panes, tables, keyboard shortcuts for search | Bottom navigation: Cases, Calendar, Search, Tasks; case page with tabs |
| **Admin** | Left sidebar, sticky top bar with an amber `ADMIN` label, dense tables with filters and pagination | Not supported (desktop-only message below `1024 px`) |

---

## 4. Components, Shape and Motion (`D4`, `D5`)

**Shape & elevation**
- Border radius: `12 px` for cards and inputs, `999 px` (pill) for chips and badges.
- Borders: `1 px` `line` (`#E4E0D6`) borders and a single soft shadow. **No gradients.**

**Buttons & focus**
- Minimum height: `48 px` (touch target ≥ 48 dp).
- Variants: primary (filled with module colour), secondary (outlined), destructive (`risk-red`).
- Focus ring: visible `3 px` outline in the active module colour at `40%` opacity.

**Shared reusable components** (built once in `mobile/src/components/ui`, each accepting a `module` prop: `citizen` | `lawyer` | `admin`):
- `Button`
- `Card`
- `Badge`
- `RiskBadge`
- `Tabs`
- `Table`
- `Modal`
- `Drawer`
- `Toast`
- `EmptyState`
- `Stat`
- `FormField`
- `PageHeader`
- `ModuleShell` (layout wrapper for Public, Citizen, Lawyer and Admin shells)

**Motion, icons and illustrations**
- Motion: `150–200 ms` fades and slides only; respect `prefers-reduced-motion`.
- Icons: **Lucide** (already installed in the project).
- Illustrations: simple inline SVG drawn for DigiLEx; no stock photos.
- Dark mode is optional and comes last.

**Accessibility checklist (`D5`)**
- Text contrast ≥ 4.5:1 across all modules.
- Text scaling supported up to `200%` without clipping or overlapping controls.
- All interactive controls have accessible labels (`aria-label` / associated `<label>`) and minimum `48 px` hit targets.
- Telugu strings verified for wrapping and overflow on narrow phones (`390 px`).
