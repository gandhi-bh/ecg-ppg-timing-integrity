# Work Progress

Keep earlier entries. Add a dated entry for each work session that produces
changes, and commit it with the work it describes.

## 2026-11-12 — Assignment 01: Define the research project

**Contributor:** Bhargav Gandhi, with Codex assistance for documentation.

### Work completed

- Created the public repository and cloned it locally (Bhargav).
- Created the `assignment-01` branch (Bhargav).
- Expanded the README with the research question, initial hypothesis, scope,
  evaluation goals, and expected outcome.
- Started this dated research log.

## 2026-11-12 — Assignment 02: Literature review and first hypothesis

**Contributor:** Bhargav Gandhi, with Codex-assisted literature research and writing.

### Work completed

- Compared hardware timing, common-signal alignment, beat-pattern regression,
  nonlinear variability alignment, and device-artifact correction approaches.
- Recorded seven primary sources with reading coverage and access limitations.
- Defined H1, a controlled clock-drift versus physiological-change test, with
  explicit inputs, controls, metrics, and predicted outcomes.
- Added the [research note](docs/research/assignment-02-literature-and-hypothesis.md)
  and linked it from the README.

## 2026-11-12 — Assignment 03: Implement the paired timing experiment

**Contributor:** Bhargav Gandhi, with Codex-assisted implementation and validation.

### Work completed

- Implemented the two specified synthetic scenarios, three correction controls,
  and numerical exports with settings and source hashes.
- Passed seven analytical, input-validation, and reproducibility tests locally.
- Measured the predicted 60 ms endpoint error when slope removal erases the
  physiological change; recorded the full comparison in the
  [results report](docs/research/assignment-03-results.md).
- Added an isolated Python environment setup and a GitHub Actions workflow
  for tests and experiment execution; hosted execution awaits submission.
- Generated and visually checked the result figure; saved the metric and
  provenance snapshots and pinned the tested plotting dependencies.

## 2026-11-16 — Assignment 04: Independent timing and noise sensitivity

**Contributor:** Bhargav Gandhi, with Codex-assisted research and implementation.

### Work completed

- Expanded the experiment to 72 conditions varying physiological trend, clock
  trend, clock offset, observation noise, and clock-anchor uncertainty.
- Evaluated four methods over 20 seeds per condition and saved full metrics,
  settings, source hashes, and a sensitivity figure.
- Passed 16 tests locally, retaining the original seven regression checks.
- Derived the noise-free slope-removal benefit boundary and documented cases
  where noisy anchors worsen correction or exact endpoints miss nonlinear drift.
- Reviewed additional related project documentation and the author-lab abstract;
  recorded provenance and reading limits in the
  [Assignment 04 report](docs/research/assignment-04-sensitivity.md).
- Extended CI to execute the sensitivity study.

## 2026-11-23 — Assignment 05: Nonlinear drift and selective correction

**Contributor:** Bhargav Gandhi, with Codex-assisted implementation and analysis.

### Work completed

- Added five clock profiles, four anchor spacings, and an event-level correction
  gate based on propagated anchor-measurement uncertainty.
- Selected the threshold using development seeds and evaluated on disjoint seeds
  across 160 conditions; saved complete metrics, settings, hashes, and a figure.
- Measured reduced >1 ms MAE-worsening frequency versus always correcting on this
  grid; documented residual failures and a tradeoff for linear drift.
- Passed all 25 local tests, preserving the previous 16 checks; extended CI.
- Recorded the hidden-oscillation failure and next research question in the
  [Assignment 05 report](docs/research/assignment-05-selective-correction.md).

## 2026-11-23 — Assignment 06: Compare equal-budget measurement schedules

**Contributor:** Bhargav Gandhi, with Codex-assisted implementation and analysis.

### Work completed

- Compared regular and jittered schedules across 112 conditions and 20 new seeds,
  retaining equal measurement counts and the fixed Assignment 05 threshold.
- Saved per-run metrics, aggregates, actual measurement schedules, source hashes,
  and a comparison figure.
- Documented the negative result: exposing hidden errors did not consistently
  improve reconstruction; jitter slightly increased grid-average PAT error.
- Passed all 32 local tests and added the experiment to CI.
- Recorded methods, evidence, and limitations in the
  [Assignment 06 report](docs/research/assignment-06-sampling.md).

## 2026-11-23 — Assignment 07: Audit a public ECG/PPG recording

**Contributor:** Bhargav Gandhi, with Codex-assisted implementation and analysis.

### Work completed

- Added a version-pinned downloader and checksum verification for one public recording.
- Audited sample counts, numeric values, annotations and timestamp continuity.
- Recorded a backward timestamp discontinuity without modifying source timestamps.
- Saved the numerical audit, attributed signal figure and source-linked research report.
- Passed all 43 local tests, including 11 new dataset-audit tests.

## 2026-11-29 — Assignment 08: Extract exploratory pulse landmarks

**Contributor:** Bhargav Gandhi, with Codex-assisted implementation and analysis.

### Work completed

- Implemented derivative and tangent landmarks with per-beat rejection reasons.
- Audited both signal polarities and three smoothing windows; documented the exploratory polarity choice.
- Saved 613 candidate rows, sensitivity results, provenance and review figures.
- Passed 50 local tests, including seven new waveform checks.

## 2026-11-29 — Assignment 09: Inject errors into measured landmark series

**Contributor:** Bhargav Gandhi, with Codex-assisted implementation and analysis.

### Work completed

- Compared five correction methods across 40 conditions and 20 fixed noise seeds.
- Saved complete trials, paired aggregate metrics, provenance and comparison plots.
- Documented baseline distortion, sparse-anchor failure and simulated-reference assumptions.
- Passed 56 local tests, including six new experiment checks.

## 2026-11-29 — Assignment 10: Stress waveform timing and landmark recovery

**Contributor:** Bhargav Gandhi, with Codex-assisted implementation and analysis.

### Work completed

- Implemented waveform time warps, redetection and explicit beat-retention accounting.
- Evaluated 108 conditions across shifts, drift, smoothing and amplitude noise.
- Saved aggregate results, plots, provenance and the full pair-table checksum.
- Added one-command reproduction and numerical reference verification for Assignments 08–10.
- Passed 62 local tests, including six new waveform perturbation checks.

## 2026-11-29 — Fix README encoding and project status

**Contributor:** Bhargav Gandhi, with Codex assistance for documentation.

### Work completed

- Replaced corrupted ECG-PPG text in the title and opening description.
- Updated project status, data usage and repository contents through Assignment 10.
- Saved the README explicitly as UTF-8 and checked local documentation links.

## 2026-12-03 - Assignment 11: Compare interpolation on identical beats

**Contributor:** Bhargav Gandhi, with Codex-assisted implementation and analysis.

### Work completed

- Specified the interpolation grid and next-record selection before execution.
- Compared 42 conditions on a fixed 74-beat cohort and retained all exclusion counts.
- Added analytic interpolation controls and saved metrics, cohort IDs, provenance and a figure.
- Passed 68 local tests, including six new checks.

## 2026-12-03 - Assignment 12: Transfer frozen settings to another record

**Contributor:** Bhargav Gandhi, with Codex-assisted implementation and analysis.

### Work completed

- Downloaded and checksum-verified the preselected s2_sit recording and audited its timestamps.
- Applied frozen detector and interpolation settings across 42 conditions without retuning.
- Saved baseline candidates, an audit, the 989-beat comparison cohort, metrics and review figures.
- Reproduced both new assignments' numerical outputs exactly on a second run.
- Passed 73 local tests, including five new protocol/provenance checks.

## 2026-12-07 - Assignment 13: Measure coverage and prepare independent review

**Contributor:** Bhargav Gandhi, with Codex-assisted implementation and analysis.

### Work completed

- Reproduced and fixed CSV audit bugs involving duplicate headers and extra cells.
- Evaluated 120 predeclared conditions across four checksum-verified recordings, retaining rejection counts in the denominator.
- Saved coverage metrics, audits, source provenance and figures; reproduced numerical outputs exactly.
- Prepared 22 blinded review cases and an annotation importer; human reviews remain pending.
- Passed 86 local tests, including 13 new parser, metric and review checks.

## 2026-12-15 - Assignment 14: Test correction after waveform drift

**Contributor:** Bhargav Gandhi, with Codex-assisted implementation and analysis.

- Applied positive, negative and zero drift to copies of four recordings and redetected pulses.
- Compared three correction strategies with unchanged timing and an exact-shift control.
- Verified identical repeat outputs and passed 90 local tests.
- Prepared a two-page progress report with findings, exclusions and next steps.

## 2026-12-31 - Assignment 15 - Faulty clock checks

**Contributor:** Bhargav Gandhi, with Codex-assisted implementation and analysis.

- Compared four timing strategies under noisy and faulty references across three drift profiles.
- Recorded results and locked the next six recordings before analysis. Passed 94 local tests.

## 2026-12-31 - Assignment 16 - Testing the frozen method on three new subjects

**Contributor:** Bhargav Gandhi, with Codex-assisted implementation and analysis.

- Evaluated the locked correction study on six sitting and walking records from three additional subjects.
- Saved paired comparisons, coverage, controls and waveform audits. Passed 97 local tests.
