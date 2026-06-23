# UI Changes Status — Task D (T2 Behavior Fixes & Data Cleaning)

File: `notebooks/UI_for_taxonomy_caracterization_10.0.html`

## Pre-flight finding (important)

Before editing, I audited the file against all three requested changes and found
that **Change 1 and Change 2 were already fully implemented** in the file as
delivered (not by me — this must have landed in a prior session). Evidence:

- **Change 1** (single-select with multi-toggle for Card C structural tokens):
  `figData[fNum].partsMulti` flag, `#btn-parts-multi-toggle` button
  ("Allow multiple (edge case)" / "Back to single"), single-click-sets/click-again-
  clears logic, and truncate-to-`[0]` on switching back to single mode — all present
  (lines ~1460–1467, click handler ~3143–3175). Export already preserves `parts` as
  an array (`Array.isArray(fd.parts) ? fd.parts.join("|") : ...` at the `recordToRows`
  T2 emit site).
- **Change 2** (EDGE_TOKENS rendered as clickable chips): the "Figure Notes" card
  already renders every `EDGE_TOKENS` entry as a `<span class="crumb" data-add-edge-tag="...">`
  chip below the input bar, with a dedicated click handler (`tgt.closest('[data-add-edge-tag]')`)
  that pushes into `figGet(fNum,'edgeTags')` and calls `renderPreserveScroll()`. Manual
  input box (`#t2-edge-tag-input`) and deletion tags (`data-remove-tag`) are untouched
  and intact.

I left both of these completely untouched — no edits were made to Card C, the
Figure Notes chip section, `ocArrFig`, `figGet`/`figSet`, or any multi-arch code
(`getArchCount`, `saveCurArchProfile`/`loadArchProfile`, `archProfiles[]`/`curArch`,
the T2 "Assign To" dropdown, "+ Add architecture", "Distinct Architectures" banner,
"Architecture N of M" banner, `_arch{N}` export suffix, `ingestPatentRows`/
`basePatentId`/`archSuffixNum`). Verified post-edit: all of these symbols are still
present at their original call counts (`getArchCount` ×10, `archProfiles[` ×10,
`saveCurArchProfile`/`loadArchProfile` present, both banners present, `parts` export
line unchanged).

## What I actually implemented: Change 3 — Bad Patent / Reject flag

Added a new data-cleaning axis, independent of the existing T1 Approve/Disapprove
domain-relevance triage (a patent can be in-domain but still have an unusable source
drawing):

- **State**: `S.isRejected` (boolean, default `false`) and `S.rejectReason` (string,
  default `''`) added to `fresh()`.
- **UI** (`pageT1()`, inside card "1. Patent Domain Triage"): a checkbox
  "Bad Patent / Reject (unusable source material)" with a conditional dropdown
  offering: Bad Patent Illustration, Non-Aircraft Design, Text Only, Damaged File,
  Other.
- **Gating**: `nextBlockers()` now requires a `rejectReason` to be picked before
  advancing past T1 if `isRejected` is checked (mirrors the existing disapprove-reason
  gate).
- **Event wiring**: checkbox handled by an explicit branch in the `change` listener
  (mirrors `isDuplicate`'s pattern); the reason `<select>` falls through to the
  existing generic `tgt.tagName === 'SELECT'` handler, plus a mirrored entry in the
  `input` listener for consistency with `t1DisapproveReason`'s pattern.
- **Export**: `buildExport()` carries `isRejected`/`rejectReason` into the record;
  `recordToRows()` emits two new dedicated columns: `T1 — Bad Patent / Reject Flag`
  (field `isRejected`) and `T1 — Rejection Reason` (field `rejectReason`).
- **Re-import**: the row-parsing side (`rowsToAIData`) reads `isRejected` (via
  `xlBool`) and `rejectReason` back into `T1.*`, and `ingestAI()` applies them onto
  `S.isRejected`/`S.rejectReason` on reload — full round-trip, same pattern as
  `isApproved`/`isDuplicate`.
- **Session persistence**: no extra wiring needed — `persistSession`/`_applySession`
  serialize/restore the whole `S` object wholesale, so the two new fields are captured
  automatically, same as every other `S.*` field.

## Assumptions made

- "Add to T1 or T2 triage options where global metadata states are maintained" —
  placed in T1 (card "1. Patent Domain Triage") rather than T2, since `isRejected`
  is a per-patent (not per-figure) decision and T1 already hosts the analogous
  per-patent Approve/Disapprove + Duplicate flags. T2 holds per-figure state
  (`figData[fNum]`), which didn't fit a whole-patent reject flag.
- Reason list reproduced verbatim from the task text ("Bad Patent Illustration /
  Non-Aircraft Design / Text Only / Damaged File") plus an "Other" catch-all for
  parity with the existing disapprove-reason dropdown's UX (no free-text box was
  added for "Other" here, since the task didn't request one — flagging this as a
  deliberate scope-minimization choice, easy to add later if needed).

## Verification (per task instructions)

```
$ node --check <largest extracted <script> block, 198,604 chars>
NODE_CHECK_PASS
```

Brace/paren/bracket balance across the whole file:
```
'{': 980   '}': 980   diff: 0
'(': 3296  ')': 3296  diff: 0
'[': 489   ']': 489   diff: 0
```

File grew from 3471 → 3503 lines (+32, all from Change 3; Changes 1–2 required zero
new lines since they pre-existed). No notebook, model, or batch was run — this was a
pure static HTML/JS edit, per the task's instruction.

## Status

**UI Task B (layout) can proceed.**

No blockers. Staged and committed (see commit log) along with the rest of the
repo scaffolding from Tasks A–C, since this repo had no prior commits.

---

# Task E — High-Density Interface Engineering (Changes 4–5)

## Pre-flight finding (important)

Per STEP 0 of the task, re-read this file first, then audited the live HTML against
both requested changes before touching anything. **Both Change 4 and Change 5 were
already fully implemented** in the file — the code itself is labeled with comments
reading `Task B (CHANGE 4)` / `(Task B)` at every relevant site, meaning a prior
session already executed this exact layout work under the "UI Task B" handoff name
this status file referenced after Task D. I made no functional changes to either
feature; only a small dead-code cleanup (below).

**Change 4** (4-column high-density T2 layout) — confirmed present end-to-end:
- `.t2-grid4` CSS grid container (`grid-template-columns:1.35fr 1fr 1fr 1.05fr`)
  with `.t2-col{overflow-y:auto}` giving every column independent scroll, plus
  two media-query fallbacks (`max-width:1200px` → 2 columns, `max-width:768px` →
  1 column, both relaxing `overflow`/`height` so nothing clips on small screens).
- `pageT2()` populates exactly the four columns specified:
  Col 1 `.t2-col-img` — active main figure image (large, rotation-aware, with
  description/source-link); Col 2 `.t2-col-thumbs` — `figGrid()` compact
  thumbnail grid; Col 3 `.t2-col-tags` — duplicate cross-ref + "A. Projection
  Coordinates" + "B. Image Rendering Style"; Col 4 `.t2-col-tags` — "Figure
  Validation & Assignment" (Set Main / Assign-To architecture dropdown / +Add
  architecture / Distinct Architectures banner) + "C. Present Structural
  Elements" + "D. Image Quality Flag" + "Aircraft State in this View" +
  "Figure Notes" (chips).
- Found and removed three **dead, unreferenced** CSS rules left over from an
  earlier 2-column design: `.t2-split`, `.t2-left`, `.t2-right` (plus their
  `@media (max-width:768px)` rule). Verified with a full-file grep that no JS
  or HTML anywhere emits `class="t2-left"`/`"t2-right"`/`"t2-split"` — `pageT2()`
  exclusively uses `.t2-grid4`/`.t2-col` now. Removing them is a pure no-op for
  rendering (the rules were unreachable); done only to stop the file from
  looking like a stale 2-column layout still exists.

**Change 5** (sticky main-figure viewer for G1/M1/M2/M3) — confirmed present
end-to-end:
- `morphologyMainImage()` (function, ~line 1710) resolves the image via
  `S.mainFigure` + `realFigImage()`, with the exact failsafe order requested:
  (1) `S.mainFigure` if it has a real image, else (2) the first figure with
  `status==='approved'` that has an image, else (3) the first figure with any
  image at all, else (4) returns `''` — suppressing the block entirely so no
  broken-image icon can ever appear.
- Injected into `render()` (~line 1755) inside the existing
  `if (['gate','m1','m2','m3'].indexOf(sid) > -1)` block, prepended *after* the
  "Architecture N of M" banner is prepended to `content` — so the banner is
  fully preserved and always renders above the image panel, never replaced.
- CSS (`.morph-mainfig`): `position:fixed; top:88px; right:16px; width:220px;
  max-height:48vh; overflow:auto; z-index:50` — a genuinely floating/pinned
  rail in the right margin, scrolling independently from page content. A
  `@media (max-width:1300px)` rule drops it to `position:static` (centered,
  full-width-capped) so it never overlaps the wizard column on narrower
  viewports — the requested "media-query fallback" for screen scaling.

## Verification (per task instructions)

```
$ node --check <largest extracted <script> block, 198,604 chars>
NODE_CHECK_PASS
```

Brace/paren/bracket balance across the whole file (after dead-CSS removal):
```
'{': 975   '}': 975   diff: 0
'(': 3291  ')': 3291  diff: 0
'[': 489   ']': 489   diff: 0
```

Regression check — every symbol called out as must-not-regress, grepped before
and after the edit, counts unchanged: `getArchCount` ×10, `saveCurArchProfile`/
`loadArchProfile` present, `archProfiles[` ×10, `curArch` ×21, `btn-add-arch` ×2,
"Distinct Architectures" ×2, the "Architecture N of M" banner line, the
`_arch{N}` export-suffix logic, `ingestPatentRows`/`basePatentId`/`archSuffixNum`
all present; Task D's `isRejected` (×9), `partsMulti` (×15), and
`data-add-edge-tag` (×4) all unchanged.

File went from 3503 → 3499 lines (-4, the removed dead CSS rules; the JS
`<script>` block is byte-for-byte identical in size since only CSS in `<head>`
was touched). No notebook, model, or batch was run, per the task's instruction.

## Assumptions made

- Interpreted "restructure `.t2-split` into a multi-column... container" as
  describing the *target state* the task wants, not a claim that `.t2-split`
  is currently load-bearing — verified by grep that it was already dead and
  `.t2-grid4` already fully replaced it. Removed the dead rules rather than
  leaving confusing unreachable CSS in place, since the task's own framing
  (mentioning `.t2-split`/`.t2-left`/`.t2-right` as "near the top of the file")
  shows it expected those to still be the active layout — they are not, and
  flagging/cleaning that discrepancy seemed more useful than silently doing
  nothing or building a second, conflicting layout system alongside the
  existing correct one.
- Made no other edits. Did not attempt to "improve" the existing Change 4/5
  implementation's column proportions, breakpoints, or `morph-mainfig`
  positioning, since they already satisfy every criterion in the task
  (per-column independent scroll, 2 responsive breakpoints for Change 4;
  exact 3-tier failsafe and a responsive fallback for Change 5) and the
  instructions were to preserve prior work, not rebuild it.

## Status

Changes 4 and 5 verified complete (pre-existing). Dead CSS cleaned up. All
prior Task D work (reject flag, single-select parts, Figure-Notes chips) and
all multi-architecture symbols confirmed intact. No blockers.
