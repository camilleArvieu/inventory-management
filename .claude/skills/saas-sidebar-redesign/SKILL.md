---
name: saas-sidebar-redesign
description: Redesign a Vue 3 application's UI into a modern SaaS-style interface with a collapsible vertical sidebar on the left instead of a top nav bar, design tokens, consistent spacing, and polished cards and tables. Use this skill when asked to modernize, restyle, or move navigation to a left sidebar in a Vue 3 app.
---

# SaaS Sidebar Redesign

Turns a Vue 3 + vue-router app with a horizontal top nav into a SaaS-style shell: a collapsible left sidebar, a slim top bar inside the content column, token-based styling, and consistent cards, tables, and badges.

**Project rule:** any creation or significant modification of a `.vue` file MUST be delegated to the `vue-expert` agent (see CLAUDE.md). Pass it the relevant sections of this skill.

## 1. Audit first

Before editing, find and list:

- The top nav markup (usually `header` / `nav` in `App.vue`) and its router links.
- Global styles (often an unscoped `<style>` in `App.vue`) and any shared classes the views rely on (`.card`, `.stat-card`, `.badge`, `table`, `.page-header`).
- Anything coupled to the top nav height, such as `position: sticky; top: 70px` on a filter bar. Grep for `sticky`, `top:`, and `100vh`.
- Dropdowns anchored to the top-right corner (`position: absolute; right: 0; top: calc(100% + ...)`) that could clip in a new location.
- Hardcoded colors and spacing (`grep -c '#[0-9a-f]\{6\}'` per file) to decide how far token migration should go.
- Hardcoded UI strings that bypass i18n.

## 2. Design tokens

Define tokens once on `:root` in the global stylesheet. Keep the project's existing palette (CLAUDE.md: slate/gray, status green/blue/yellow/red, no emojis).

```css
:root {
  /* Slate scale */
  --color-text: #0f172a;
  --color-text-muted: #64748b;
  --color-border: #e2e8f0;
  --color-surface: #ffffff;
  --color-bg: #f8fafc;
  --color-hover: #f1f5f9;

  /* One accent */
  --color-accent: #2563eb;
  --color-accent-soft: #eff6ff;

  /* Status */
  --color-success: #059669;
  --color-info: #2563eb;
  --color-warning: #ca8a04;
  --color-danger: #dc2626;

  /* Spacing scale (4px base) */
  --space-1: 0.25rem;
  --space-2: 0.5rem;
  --space-3: 0.75rem;
  --space-4: 1rem;
  --space-6: 1.5rem;
  --space-8: 2rem;

  --radius-sm: 6px;
  --radius-md: 10px;
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.06);

  --sidebar-width: 240px;
  --sidebar-width-collapsed: 64px;
  --topbar-height: 64px;
}
```

Use only spacing-scale values for padding, margin, and gap so spacing stays consistent.

## 3. Layout shell

Structure (in `App.vue`):

```
div.app-shell                (CSS grid: sidebar | content column)
  aside.sidebar              (logo, nav links with icons, collapse toggle)
  div.content-column
    header.topbar            (page context, FilterBar, LanguageSwitcher, ProfileMenu)
    main.main-content        (router-view)
```

Rules:

- `.sidebar` is `position: sticky; top: 0; height: 100vh`, white, with a right border. Width switches between `--sidebar-width` and `--sidebar-width-collapsed` with a short `width` transition.
- Each nav item is a `router-link` with an inline SVG icon (no emojis, no icon font dependency) and a text label. When collapsed, hide the label and expose it via `title` / `aria-label`.
- Active link: filled `--color-accent-soft` background, `--color-accent` text, and a 3px left indicator. Remove any horizontal-bar underline rules (for example `a.active::after`).
- Keep `.main-content` padding on the spacing scale and cap content width (about 1400px) so wide screens stay readable.
- Keep the existing modals at the root of the shell. They are `position: fixed` and should keep a z-index above the sidebar.

## 4. Collapse and responsive behavior

- Store the collapsed flag in a `ref`. Persist it to `localStorage` inside `try/catch`, and render correctly when storage is unavailable.
- Below about 768px, the sidebar becomes an off-canvas drawer: a hamburger button in the top bar opens it, an overlay closes it, and it closes on route change.
- Add comments explaining the non-obvious parts (why storage is wrapped, why the drawer closes on navigation).

## 5. Component recipes

Restyle the shared primitives using tokens rather than rewriting each view:

- **Card:** `--color-surface`, 1px `--color-border`, `--radius-md`, `--shadow-sm`, padding `--space-6`.
- **Stat card:** card plus muted uppercase label, large value, and a status color on the value or a left accent.
- **Table:** sticky muted header row, `--space-3` / `--space-4` cell padding, row hover `--color-hover`, no vertical borders.
- **Badge:** pill, small type, soft background with the matching status text color.
- **Buttons:** one shared look (primary filled accent, secondary bordered), consistent height and radius.
- **Modals:** shared overlay color and card styling; do not introduce a new modal system.

Migrate hardcoded colors to tokens in shared styles first, then the heaviest views. Do not restructure view logic.

## 6. Gotchas

- Update every offset that assumed the old nav height (for example a filter bar's `top: 70px`) to the new top bar height, or remove the sticky behavior.
- The old top-right dropdowns (profile, language) may clip in the new top bar. Re-check their alignment and z-index.
- The filter bar is horizontal and wide. Keep it in the content column's top area; do not place it inside the narrow sidebar.
- Use unique keys in `v-for` (an id or name, never the index).
- Do not add emojis to the UI.
- Do not change API clients, composables, router paths, or backend code. This is a presentation change.

## 7. Verify

1. Start the app and open it with the Playwright MCP tools at `http://localhost:3000`.
2. Visit every route: the sidebar renders, the active link highlights, and the layout does not overflow.
3. Toggle collapse, reload, and confirm the state persists.
4. Change a filter and confirm the data requests still fire.
5. Open the profile and language dropdowns and a detail modal; confirm none are clipped or hidden behind the sidebar.
6. Resize to about 375px: the drawer and hamburger work and the page has no horizontal scroll.
7. Run the client build (`npm run build` in `client/`) and the `code-reviewer` agent on the diff.
