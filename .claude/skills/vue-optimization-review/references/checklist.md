# Review checklist

Work through each group against the files you read in full. A hit from `vue_facts.py` is a
lead; confirm it in the file before it becomes a finding.

## A0. Read the rule files first
Read both the root `CLAUDE.md` and `client/CLAUDE.md` (if present) before reviewing. The
client file holds the frontend conventions this review is measured against:
- **Data Loading Pattern:** `loading`/`error` refs; set `error.value = null` at the start of
  each load; try/catch/finally.
- **Code Organization:** extract a component when the template is over 100 lines, logic over
  150 lines, it is reused, or it has a distinct responsibility; create a composable for shared
  state, reusable logic, or API interaction patterns.
- Cite the rule by its heading when you report a violation. If `client/CLAUDE.md` does not
  exist, say so in Coverage and use the root file only.

## A. Repo rules (from CLAUDE.md)
- `v-for` keys must be unique and stable (`sku`, `month`, `id`), never the index. Script field:
  `index_or_missing_keys`.
- Dates are validated before `.getMonth()` (or similar). Script field:
  `getmonth_without_validation`; confirm whether validation exists further up, not just nearby.
- Reactivity pattern: raw data in refs (`allOrders`, `inventoryItems`), derived data in
  computed properties. Flag derived values stored in refs and kept in sync by watchers.
- Filters flow Vue filters -> `client/src/api.js` -> backend. Flag views that fetch unfiltered
  data and filter client-side when the endpoint accepts the filter.
- Inventory filters do not support month; flag code that passes it.
- Design system: slate/gray palette, status colors green/blue/yellow/red, custom SVG charts,
  no emojis in UI. Script field: `emoji_lines`, `emoji_in_locale_files`.
- `.vue` edits are delegated to vue-expert (state this in next steps; do not edit).

## B. Performance
- **Bundle:** route views imported statically in the router (`static_imports_of_vue_files_in_js`)
  instead of `() => import(...)`; large modals mounted when closed.
- **Fetching:** the same endpoint fetched by several views with no sharing; a fetch re-run on a
  filter change although the endpoint ignores filters; unfiltered fetch then client-side filter.
- **Races:** `watch` on filters that triggers async loads without cancellation or a request-id
  guard, so a slow older response can overwrite a newer one.
- **Per-render work in templates:** function calls, `toLocaleString`, `new Date`, array
  `filter`/`reduce` inside `v-for` or interpolations (`template_formatting_calls`). Prefer a
  computed or a cached formatter.
- **Heavy computeds:** several computeds re-walking the same large array; sets or maps rebuilt
  in more than one place.
- **Lists:** very large tables rendered fully with no pagination (report row counts if known).
- **Cleanup:** listeners and media-query handlers added without removal on unmount.

## C. Code reuse
- **Duplicated markup:** same wrapper structure in 3+ components (modal shell, card, stat
  tile, badge, info row, loading/error state). Count files and lines saved.
- **Duplicated CSS:** `duplicated_css_rules` shows identical rules in several files; usually a
  sign of a missing base component or shared stylesheet.
- **Duplicated helpers:** `helper_names_defined_in_multiple_files` (formatters, currency
  symbol, translators). Compare bodies; identical or near-identical bodies are the real finds,
  same names with different logic is an inconsistency worth flagging separately.
- **Repeated fetch pattern:** loading/error refs + try/catch/finally + watch + onMounted
  repeated across views, a candidate for one composable.
- **API layer:** repeated query-string building or response unwrapping in `api.js`.
- **Dead code:** `vue_files_not_imported_anywhere`; confirm it is not referenced dynamically or
  by string before calling it dead.
- **Style consistency:** mix of Options API, `setup()` and `<script setup>` (`api_style`); report
  as a consistency note, low priority, never as a performance claim.

## Ranking rule
Impact = users affected x frequency (page load, every filter change, every render) for
performance; lines removed x number of files for reuse. Effort: S under 1 hour, M half a day,
L more. List high impact and low effort first.
