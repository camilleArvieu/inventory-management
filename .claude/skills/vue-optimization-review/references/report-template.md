# Report template

Use exactly this structure and order. Plain text, no emoji.

```
# Vue Optimization Review: <src_dir>

## Summary
<2-3 sentences: what was reviewed, the biggest win, the total findings.>
Findings: <N> verified (<P> performance, <R> reuse), <U> unverified.

## Performance
| # | Finding | Evidence (file:line) | Impact | Effort | Suggested change |
|---|---------|----------------------|--------|--------|------------------|
| P1 | ... | path/File.vue:123 - one-line evidence | High/Med/Low | S/M/L | ... |

## Code reuse
| # | Finding | Evidence (file:line) | Impact | Effort | Suggested change |
|---|---------|----------------------|--------|--------|------------------|
| R1 | ... | a.vue:10, b.vue:22, c.vue:5 | ... | ... | Extract X (saves ~N lines across M files) |

## Repo rule violations
<CLAUDE.md rule, file:line, fix. Write "none found" if empty.>

## Unverified (not reported as findings)
- <candidate> - missing check: <what to confirm>

## Consider later
- <ideas with no measured reason in this codebase yet>

## Coverage
Read in full: <every file>. Skimmed or not read: <files and reason, or "none">.
Facts source: scripts/vue_facts.py run on <date>.

## Next steps
1. <top 1-3 actions>. To apply any of these, ask for the change; edits to .vue files are
   delegated to vue-expert.
```

## Worked example (shape only; numbers come from the real run)

```
## Performance
| P1 | Route views are imported statically, so the whole app ships on first load | client/src/main.js:3-8 - six views imported with `import X from` | High | S | Switch routes to `() => import('./views/X.vue')` |

## Code reuse
| R1 | Six modals repeat the same overlay/container/header structure and CSS | components/CostDetailModal.vue:2, ProductDetailModal.vue:2, ... ; script: .modal-overlay duplicated in 5 files | High | M | Extract BaseModal.vue with isOpen/title props and body/footer slots |
```

Rules: one row per distinct finding; list every file in Evidence for reuse findings; keep
"Suggested change" to one sentence; keep tables, not paragraphs.
