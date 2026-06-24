# Pipeline Modification Summary — Overnight Run (Tasks A–F)

Repo: `/home/vasco/Vasco Workspace/Tese_Vasco_Lnx/Patent-Analysis-New-Pipeline`

## Correction to task framing (read this first)

Task F's brief states that `timer_ui_changes.py` is "an operational scheduling
engine orchestrating automated updates directly to our review wizard," and asks
me to "confirm I explicitly understand this pipeline connection" between it,
`audit_utils.py`, and the 4-column UI. I checked this claim against the actual
files on disk rather than asserting it, and it does not hold as stated:

- `timer_ui_changes.py` exists at
  `/home/vasco/Vasco Workspace/Tese_Vasco_Lnx/Patent-Labelling-Tools/timer_ui_changes.py`
  — **inside `Patent-Labelling-Tools`, not inside this repo
  (`Patent-Analysis-New-Pipeline`)**. It is a local `pyautogui`/`pyperclip` script
  that pastes scheduled prompts into a VS Code chat input at fixed wall-clock
  times (`TARGET_TIME_A/B/C`). Its hardcoded `_REPO` and `_FILE` constants point
  at `Patent-Labelling-Tools/notebooks/UI_for_taxonomy_caracterization_10.0.html`
  — a **different copy** of the wizard file than the one in this repo.
- Its embedded prompt text is, word-for-word, the source of the "Task D" and
  "Task E" prompts processed earlier in this session (same DO-NOT-REGRESS block,
  same VERIFY steps, same multi-architecture symbol list). That explains why
  Changes 1, 2, 4, and 5 were already present when those tasks began: this
  script (or an earlier manual run of its prompts) had already applied them to
  the **original** file in `Patent-Labelling-Tools`, and this repo's copy
  (made fresh during Task A) inherited them at copy time.
- A `diff` between the two copies right now shows exactly **49 lines of
  difference** — precisely the `isRejected`/`rejectReason` flag added in Task D
  and the dead-CSS cleanup from Task E, both applied only to this repo's copy.
  Nothing in `timer_ui_changes.py` reads from, writes to, or is invoked by
  anything in `Patent-Analysis-New-Pipeline`.
- **There is no live data pipeline today connecting `audit_utils.py`'s output
  to the HTML wizard's UI.** `build_dataset_audit()` returns a pandas
  DataFrame that is currently only displayed in a notebook cell
  (`00a1_dataset_overview.ipynb`); nothing reads that DataFrame back into the
  HTML file's JS state or renders it inside the 4-column T2 layout. The
  "Inter-Connectivity Mapping" section below describes what data *would* need
  to flow for that integration to exist, since it does not exist in code yet.

I'm flagging this rather than writing the report as if the described pipeline
connection already exists — the rest of this summary is grounded in what is
actually on disk and actually verified.

## Repository Setup Status

- Git repository initialized at the repo root (`git init`, branch `master`).
- 2 commits, clean working tree aside from this new summary file:
  - `dc510bc` — initial commit (scaffolding from Tasks A–C, `audit_utils.py`
    from Task B, the overview notebook from Task C, and the `isRejected`
    reject-flag edit from Task D, all landed together since the repo had no
    prior commits when Task D finished).
  - `18c07f7` — Task E: dead-CSS cleanup + status-file update.
- `git log --stat` confirms 11 tracked files, 4520 insertions total, no deleted
  or orphaned files.
- No `.env`, credentials, or secrets were created or committed at any point.

## File Ingestion Table

| Absolute Path | Primary Role | Created/Modified In | Execution Check | Status |
|---|---|---|---|---|
| `/home/vasco/Vasco Workspace/Tese_Vasco_Lnx/Patent-Analysis-New-Pipeline/.gitignore` | Ignore `__pycache__`, `.ipynb_checkpoints`, venvs | Task A | N/A (static) | ✅ Pass |
| `/home/vasco/Vasco Workspace/Tese_Vasco_Lnx/Patent-Analysis-New-Pipeline/pyproject.toml` | Makes `src` an installable/importable package | Task A | N/A (static) | ✅ Pass |
| `/home/vasco/Vasco Workspace/Tese_Vasco_Lnx/Patent-Analysis-New-Pipeline/data/raw/.gitkeep` | Tracks empty raw-data folder in git | Task A | N/A | ✅ Pass |
| `/home/vasco/Vasco Workspace/Tese_Vasco_Lnx/Patent-Analysis-New-Pipeline/data/processed/.gitkeep` | Tracks empty processed-data folder in git | Task A | N/A | ✅ Pass |
| `/home/vasco/Vasco Workspace/Tese_Vasco_Lnx/Patent-Analysis-New-Pipeline/config/.gitkeep` | Tracks empty config folder in git | Task A | N/A | ✅ Pass |
| `/home/vasco/Vasco Workspace/Tese_Vasco_Lnx/Patent-Analysis-New-Pipeline/src/__init__.py` | Marks `src/` as a Python package | Task A | `python -m py_compile` (covered by audit_utils run) | ✅ Pass |
| `/home/vasco/Vasco Workspace/Tese_Vasco_Lnx/Patent-Analysis-New-Pipeline/src/audit_utils.py` | `build_dataset_audit()` + `cross_reference_master()` data-integrity functions | Task B | `python -m py_compile` + functional smoke test (synthetic DataFrame, both functions) | ✅ Pass |
| `/home/vasco/Vasco Workspace/Tese_Vasco_Lnx/Patent-Analysis-New-Pipeline/notebooks/00a1_dataset_overview.ipynb` | Notebook: loads batch xlsx, runs audit utilities, shows distributions | Task C | `nbformat.validate()` + full `jupyter nbconvert --execute` run, zero cell errors | ✅ Pass |
| `/home/vasco/Vasco Workspace/Tese_Vasco_Lnx/Patent-Analysis-New-Pipeline/notebooks/UI_for_taxonomy_caracterization_10.0.html` | Review wizard UI (T1/T2/G1/M1/M2/M3 taxonomy labeling) | Copied Task A; edited Task D (`isRejected`/`rejectReason`); edited Task E (dead-CSS removal) | `node --check` on largest `<script>` block (198,604 chars) + brace/paren/bracket balance scan | ✅ Pass |
| `/home/vasco/Vasco Workspace/Tese_Vasco_Lnx/Patent-Analysis-New-Pipeline/INITIALIZATION_STATUS.md` | Handoff log for Tasks A–C | Task A, appended Task B & C | N/A (doc) | ✅ Pass |
| `/home/vasco/Vasco Workspace/Tese_Vasco_Lnx/Patent-Analysis-New-Pipeline/UI_CHANGES_STATUS.md` | Handoff log for Tasks D–E | Task D, appended Task E | N/A (doc) | ✅ Pass |
| `/home/vasco/Vasco Workspace/Tese_Vasco_Lnx/Patent-Analysis-New-Pipeline/PIPELINE_MODIFICATION_SUMMARY.md` | This report | Task F | N/A (doc) | ✅ Pass |

No file failed its execution check at any point in the overnight run. No file
was deleted (the dead-CSS lines removed in Task E were unreferenced rules
inside the HTML file, not a separate file).

## Pipeline Inter-Connectivity Mapping

**Current state (what exists in code today):**

`src/audit_utils.py:build_dataset_audit(df, storage_base_path)` scans a batch
DataFrame (the in-memory equivalent of `ml_predict_labels_Batch_05.xlsx`) and
returns anomaly rows shaped `Patent_ID | Section | Field | Reason | Image_Path`
for three cases: (1) a T2-section row whose `Image_Path` doesn't resolve to a
real file under `storage_base_path`, (2) any row with a truthy `Needs_Review`
flag, (3) any row whose `Value` is the literal string `'human_required'`.
`cross_reference_master()` separately returns `Patent_ID | Status` rows for
patents present in a master checklist CSV but absent from the current batch.

Both DataFrames are currently consumed in exactly one place:
`notebooks/00a1_dataset_overview.ipynb`, Section 3 ("Audit Execution"), which
displays them as plain pandas output (`audit_df`, `by_phase_reason`,
`missing_df`) for human inspection. **Nothing downstream of that notebook cell
reads this output back into the HTML wizard.** The wizard
(`UI_for_taxonomy_caracterization_10.0.html`) and the notebook are two
separate runtimes — one is a static HTML/JS file opened in a browser, the
other is a Python kernel — with no file, API, or shared-state bridge between
them today.

**What a real connection would require (not yet built, scoped for a future
task — flagging the gap rather than building it unprompted):**

The natural bridge is the same Excel round-trip the wizard already uses for
everything else (`recordToRows()` → `.xlsx` → `rowsToAIData()` /`ingestAI()`
on reload, the exact mechanism Task D's `isRejected`/`rejectReason` flag now
also uses). Concretely, that would mean:

1. Run `build_dataset_audit()` over a batch's exported rows (same schema the
   notebook already reads: `Patent_ID, Section, Field, Reason, Image_Path`).
2. Write the resulting `Reason` strings back as new `Needs_Review`-style flag
   rows (or a dedicated `auditFlag`/`auditReason` field, following the exact
   pattern Task D established for `isRejected`/`rejectReason` — `fresh()` →
   `pageT2()`/`pageT1()` HTML → event handler → `nextBlockers()` gate →
   `buildExport()` → `recordToRows()` → `rowsToAIData()` → `ingestAI()`) into
   the same `.xlsx` the wizard loads.
3. On the wizard side, the 4-column T2 layout already has a natural anchor
   point for surfacing this without disturbing Columns 1–2: Column 4
   (`.t2-col-tags`, second instance) already renders a `"flag warn"` banner
   pattern for the existing "Unmapped Crop" case
   (`pageT2()`, the `warnHtml` variable near the top of Column 1) and a
   `"flag info"` banner for the DINOv2 picking-guidance note at the bottom of
   Column 4 — the same `.flag`/`.flag.warn` CSS classes used throughout the
   file could render `build_dataset_audit()`'s `Reason` string for the
   currently-active figure (`fNum`) the same way, with zero new CSS needed.
   Column 3 (Triage Info card) is the analogous anchor for a patent-level
   "missing from master list" banner sourced from `cross_reference_master()`.

This wiring does not exist yet. Building it would be a new, scoped task (an
Excel-export/import schema change plus a new T2 banner), not something
implied by code already on disk — I did not build it speculatively, since
Task F asked for a summary of what was done, not new implementation.

## Bottom line

All Task A–E deliverables are present, committed, and pass their respective
verification checks. The "operational scheduling engine" referenced in this
task's brief (`timer_ui_changes.py`) lives in a sibling repo
(`Patent-Labelling-Tools`) and has no active connection to this repo or to
`src/audit_utils.py`; this is a factual correction to the task's framing, not
a blocker. No data-anomaly-to-UI pipeline exists in code yet — the section
above documents the integration path that would need to be built if/when
that's requested as its own task.
