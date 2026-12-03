# Assignment 12: frozen-settings transfer to a second recording

## Selection and safeguards

Select `s2_sit`, the next subject's sitting recording in the same dataset version.
The selection was written in the committed Assignment 11 protocol before this
waveform was downloaded or inspected. The [machine-readable protocol](assignment-12-protocol.json)
was written before the first s2_sit run. This is a prospective within-dataset
transfer check, not an externally registered or independent external validation.

Keep negative polarity, the landmark detector, quality rules, three filter windows,
both interpolation variants and all seven shifts unchanged from Assignment 11.
The executable checks settings and normalized UTF-8/LF source hashes against the
frozen protocol before analysis. It does not select a winning configuration from
s2_sit. Preserve all failed candidates and all 42 conditions, regardless of outcome.

The CSV and header digests are pinned and checked against the previously pinned
publisher SHA-256 manifest. Raw files remain ignored by Git. Generalize the audit
record label to read the header instead of always labelling records s1_sit; this
does not alter numeric audit calculations or prior s1_sit behavior.

## Data audit

| Check | s2_sit result |
| --- | ---: |
| Samples | 246,206 |
| Nominal sample rate | 500 Hz |
| Last nominal sample time | 492.410 s |
| Last minus first raw timestamp | 492.410003 s |
| Annotated ECG peaks | 991 |
| Timestamp steps of 2,000 microseconds | 246,202 |
| Timestamp steps of 2,001 microseconds | 3 |
| Backward timestamps | 0 |
| Nonfinite numeric entries | 0 |

This recording passes the existing timestamp continuity rule. That does not
prove perfect sampling, absence of dropped samples, or zero relative sensor-clock
error. The experiment still uses explicitly nominal sample-index time for
comparability. See [complete audit](assignment-12/audit.json).

## Detector and interpolation results

The primary 21-sample detector accepts 991/991 annotated beats. Its median tangent
delay is 205.849 ms and median maximum-derivative delay is 238 ms. Accepted means
passing heuristic checks, not confirmed pulse correspondence. There are no primary
rejected beats to display; the fixed review plot shows the first three accepted
beats. Visible deflections look consistent with the selected negative polarity,
but this inspection is not independent annotation or accuracy scoring.

![First three candidates](assignment-12/landmark_review.png)

The all-condition cohort contains **989/991 beats (99.80%)**. Compare the 21-sample
window at a +1 ms shift on each record's own fixed cohort:

| Recording | Annotated beats | Primary accepted | Fixed cohort | Linear tangent MAE (ms) | Cubic tangent MAE (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| s1_sit, previously explored | 613 | 318 | 74 | 3.5836 | 2.8508 |
| s2_sit, frozen transfer | 991 | 991 | 989 | 0.3987 | 0.2804 |

These are errors after subtracting the exact injected shift, relative to each
record's measured baseline. They are not physiological timing errors or errors
from an estimated clock-correction method. This comparison is descriptive across
two different records; their cohorts are not paired with each other.

At +1 ms on s2_sit, the maximum-derivative landmark retains approximately 1.8311 ms
linear and 1.8231 ms cubic residual MAE. Improving interpolation does not remove
landmark-selection sensitivity. Zero and +2 ms controls yield zero fixed-cohort
residual at the primary window for both interpolators and landmarks.

![All fractional-shift comparisons](assignment-12/comparison.png)

The direction of the primary tangent comparison repeats, while its magnitude and
retention differ sharply. This supports investigating waveform-dependent detector
sensitivity; it does not establish a universal advantage for cubic interpolation,
validated physiological accuracy, or robustness across subjects and activities.
The first subject remains an exploratory record and the second is just one
additional subject from the same dataset. No thresholds or interpolation choices
were retuned after inspecting s2_sit.

## Artifacts and reproduction

[Primary beat table](assignment-12/baseline_beats.csv) ·
[Primary summary](assignment-12/baseline_summary.json) ·
[All condition metrics](assignment-12/aggregate.csv) ·
[Configuration, cohort IDs and provenance](assignment-12/metadata.json)

```bash
python -m experiments.heldout_record --download
python -m experiments.heldout_record --output-dir results/assignment-12-repeat
python -m unittest discover -s tests -v
```

After the first download, omit `--download` to run entirely from verified local
files. The complete 83,244-row pair table is generated under ignored `results/`;
its checksum is recorded in metadata. Derived aggregate and baseline tables,
audit, cohort IDs and figures are versioned with source attribution.

Assignments 11 and 12 were each run twice. Numerical CSVs, cohort IDs and s2_sit
audit/summary matched exactly. All 73 local tests passed. Five new tests verify
frozen-settings/code rejection, manifest checking and correct record identity.
Existing CI discovers these offline checks; a local pass does not establish
hosted CI success. Tests check implementation behavior, not clinical validity.

## Next research step

Before expanding the cohort, obtain an independent review of a predefined sample
of accepted and rejected pulse landmarks, and define the error tolerance before
review. Then choose a subject/activity evaluation list without inspecting its
waveforms. Report detector failures and retention by recording; do not report
only the subset that survives every perturbation. Independent annotations remain
missing, so acceptance rates cannot substitute for accuracy.

## Source and attribution

Source files: [s2_sit CSV](https://physionet.org/files/pulse-transit-time-ppg/1.1.0/csv/s2_sit.csv),
[record header](https://physionet.org/files/pulse-transit-time-ppg/1.1.0/s2_sit.hea),
[publisher checksums](https://physionet.org/files/pulse-transit-time-ppg/1.1.0/SHA256SUMS.txt).
Derived tables/figures use Mehrgardt et al. (2022), *Pulse Transit Time PPG Dataset*
v1.1.0, [PhysioNet](https://physionet.org/content/pulse-transit-time-ppg/1.1.0/),
[doi:10.13026/jpan-6n92](https://doi.org/10.13026/jpan-6n92), available under
[ODbL 1.0](https://physionet.org/content/pulse-transit-time-ppg/view-license/1.1.0/).
Derived tables use that database license. Platform citation:
[Pollard et al. (2026)](https://doi.org/10.1038/s44360-026-00096-z).
All audit counts and error metrics above are computed from the checksum-verified
files, not claims quoted from the dataset authors.
