---
name: vue-optimization-review
description: >
  Read-only audit of a Vue 3 codebase's component structure that produces a ranked report of
  performance optimizations and code-reuse opportunities (shared components, composables,
  utils), with every finding tied to a verified file:line. Use this whenever someone asks to
  analyze, audit, or review Vue components or views for performance, duplicated logic, or
  reuse, e.g. "what should I extract into a composable", "find duplicated code in the views",
  "why is the dashboard slow to load", "are my modals consistent", "optimize the Vue app",
  even if they never say "audit". Also covers checking client/src against this repo's
  CLAUDE.md rules. Do NOT use to create or edit .vue files (delegate to vue-expert), to fix
  a specific bug, to review backend/FastAPI code, or for a general PR review (use code-review).
metadata:
  owner: Camille (repo owner)
  version: "1.0"
  last_reviewed: 2026-12-10
  audience: team
  compatibility: python3 (stdlib only) for scripts/vue_facts.py
---

# Vue Optimization Review

Produces one report on a Vue 3 source tree: what is slow, what is duplicated, and what to
extract, ranked by impact and effort. It never edits code.

Why this skill exists: asked cold, Claude finds good ideas but skims files, mixes verified
facts with guesses ("likely repeated"), and skips project rules. This skill fixes that with
measured facts first, full file coverage, and an evidence rule for every finding.

## When to use / when not to use
- **Use when:** analyzing Vue component structure for performance or reuse; hunting duplicated
  logic or markup; deciding what to turn into a composable or shared component.
- **Do NOT use when:** the task is to build or modify `.vue` files (vue-expert does that, per
  CLAUDE.md), debug one failing feature, review the Python backend, or review a PR diff.

## Inputs
- Source folder. Default `client/src`; infer it from the repo and say so. Ask only if there is
  no Vue source or several candidates.
- Optional focus ("just performance", "just the modals"). Default: both sections, whole tree.

## Workflow
1. **Collect facts.** Run `python3 -I <skill-dir>/scripts/vue_facts.py <src_dir> --format json`.
   It reports sizes, API style per file, `v-for` keys that are an index or missing, formatting
   and `new Date` work done in templates, duplicated CSS rules, helper names defined in several
   files, `.vue` files nobody imports, statically imported route views, `.getMonth()` without
   validation, and emoji. Treat the output as candidates, not conclusions. If Python is
   unavailable, say so and do the counts with Grep, labelling them "manual count".
2. **Read every `.vue` file** the script listed, plus `main.js`/router and `api.js`. Skimming
   is how cold runs miss things, so the report's coverage line must name every file read in
   full and any file not read, with the reason.
3. **Apply the repo checklist** in `references/checklist.md` (CLAUDE.md rules plus the
   performance and reuse patterns to look for). Read it now; it is where the judgment lives.
4. **Verify before writing.** For each candidate, open the cited lines and confirm. Keep only
   findings you confirmed (state the evidence). A finding you could not confirm goes in an
   "Unverified" list that says what check is missing. Never present a guess as a finding.
5. **Rank and write** the report using `references/report-template.md`. Rank by impact first,
   then lower effort. Quantify where the script gave numbers (lines saved, files affected).
6. **State what is done** and the next step (below).

## Output
- A report in the conversation following `references/report-template.md`. Do not write files
  unless the user asks.
- End with: how many findings, how many unverified, and "To apply any of these, ask for the
  change and it will be delegated to vue-expert (CLAUDE.md requires that for `.vue` edits)."

## Never do this
- Never edit, create, or format any file. This skill reports only.
- Never cite a line number you did not open. Re-grep if the file may have changed.
- Never write "likely", "probably" or "may" inside a finding; either verify it or move it to
  Unverified.
- Never claim full coverage if you skimmed. Say which files were skimmed.
- Never recommend a library or architecture change (Pinia, virtual scroll) without a measured
  reason from this codebase; list it under "Consider later" instead.

## Output self-check (before declaring done)
- Every finding has `file:line` and a one-line evidence note.
- The coverage line lists every file the script found, read or not.
- No finding duplicates another with a different name (merge them).
- Counts in the summary equal counts in the body.
- No emoji in the report (repo design rule).

## Behavior under imperfect conditions
- Partial input (no folder given): assume `client/src`, say so, proceed.
- Script fails or path wrong: show the error line, say how to fix (give a valid folder), and
  continue manually only if the user wants.
- Very large tree (over ~60 `.vue` files): say so, propose reviewing by folder, ask which
  first, rather than skimming everything.

## Data & security guardrails
- Reads local source files only. Nothing leaves the machine; no network calls, no uploads.
- Source code may contain client logic or secrets. If a secret or credential appears in a file,
  do not repeat it in the report; reference the file:line and tell the user to rotate it and
  remove it from history.
- The report is an analysis aid. Review it before sharing outside the team.

## Bundled resources
- `scripts/vue_facts.py`: deterministic facts; run it, do not load it into context.
- `references/checklist.md`: what to look for (repo rules, performance, reuse). Read in step 3.
- `references/report-template.md`: exact report format and a short worked example. Read in step 5.
