# Assignment 13: timing consistency that accounts for rejected beats

## Research question

Can a detector appear more reliable simply because it stops returning difficult
beats? Earlier fixed-cohort comparisons controlled beat identity but excluded most
of s1_sit's annotations. This assignment measures timing consistency with a
support-only denominator, evaluates two preselected additional records, repairs
a verified input-validation bug, and prepares independent review material.

## Research context

Selective prediction literature distinguishes error on returned predictions from
coverage: [Geifman and El-Yaniv, Selective Classification for Deep Neural Networks
(2017)](https://arxiv.org/abs/1705.08500). We use that distinction as motivation for
reporting both. We do not implement their classifier or claim its risk guarantees.
Our additional metric is an explicitly defined perturbation-consistency yield,
not a novel general risk measure or a physiological accuracy estimate.

## Protocol and denominators

The [protocol](assignment-13-protocol.json) was written before inspecting the two
new waveforms. It is a local execution protocol, not an externally registered study.

Records: already explored s1_sit and s2_sit; new s3_sit (next subject, same activity)
and s1_walk (first subject, another activity). There are **four records from three
subjects**, not four independent participants. Neither new record was selected by
its measured performance. Keep the 21-sample filter, negative polarity, landmark
search and other detector rules unchanged. Do not retune on new records.

Compare quality ratios 1.5, 3 and 6; constant shifts -20, 0, 1, 2, 20 ms; linear and
cubic interpolation; tangent and derivative landmarks. No amplitude noise is added.
Quality ratio 3 and shift +1 ms are the primary comparison, with all four reporting
tolerances 1, 2, 5 and 10 ms retained. Thresholds/tolerances are protocol choices,
not clinical recommendations. There are 120 record/threshold/shift/interpolator
conditions and 960 metric rows across landmarks and tolerances.

Let N be all supplied ECG annotations with complete waveform, interpolation and
filter support across every shift and both interpolators. Fix N before looking at
acceptance. Let R be the subset accepted both before and after perturbation. For
returned pair i, residual e_i is shifted delay minus original delay minus known
shift. For tolerance tau, let S count returned pairs with abs(e_i) <= tau.

- Conditional MAE = sum(abs(e_i)) / R, undefined when no pairs are returned.
- Pair coverage = R / N.
- Consistent yield = S / N, with rejected pairs counted as no returned result.
- Consistency given baseline = S / accepted baseline beats, also reported.

N partitions exactly into S, returned pairs above tolerance, and pairs not returned.
Unsupported boundary annotations are reported separately. A rejection is not
labelled a proven physiological error. This metric measures successful return of
a consistent pair. It cannot identify a detector that consistently selects the
wrong anatomical landmark, so yield alone must not be optimized as accuracy.

## Results

The 2 ms reporting band below is one predeclared tolerance; all bands remain in
[metrics.csv](assignment-13/metrics.csv). These are measured results, not source claims.

### Primary comparison: quality ratio 3, +1 ms shift, tangent landmark

| Record | Annotated / supported | Returned pairs: linear / cubic | Conditional MAE: linear / cubic (ms) | Consistent yield: linear / cubic |
| --- | ---: | ---: | ---: | ---: |
| s1_sit | 613 / 613 | 305 / 301 | 3.572 / 2.422 | 28.87% / 37.03% |
| s2_sit | 991 / 989 | 989 / 989 | 0.399 / 0.280 | 99.60% / 99.80% |
| s3_sit | 603 / 602 | 602 / 602 | 0.380 / 0.264 | 99.67% / 99.83% |
| s1_walk | 767 / 766 | 766 / 766 | 0.276 / 0.188 | 100.00% / 100.00% |

This table uses each record's support-only denominator. It is not numerically
interchangeable with Assignment 11's 74-beat all-condition intersection. The same
recording can have a lower conditional error and very poor usable coverage.

### Threshold sensitivity: s1_sit, +1 ms, linear interpolation, tangent

| Quality ratio | Returned pairs / 613 supported | Conditional MAE (ms) | Consistent yield within 2 ms |
| --- | ---: | ---: | ---: |
| 1.5 | 529 / 613 | 3.145 | 54.65% |
| 3 | 305 / 613 | 3.572 | 28.87% |
| 6 | 25 / 613 | 2.235 | 2.45% |

From ratio 1.5 to 6, conditional MAE falls while consistent yield collapses. The
intermediate MAE is not monotonic. Tightening quality checks can therefore make a
retained-beat error summary look better while returning almost nothing. This does
not establish that looser checks improve real landmark correctness, which remains
unlabelled. The new walking record performs well on this consistency task; these
results do not support a claim that walking is inherently harder. Activity,
recording characteristics and participant differences are not causally isolated.

![Coverage-aware results](assignment-13/coverage.png)

All four numeric audits passed the stricter CSV-structure validation. Only s1_sit
retains the previously reported backward timestamp discontinuity. s3_sit and
s1_walk have 246,149 and 245,902 samples respectively. All experiments still use
explicit nominal sample-index time; timestamp continuity is not proof of an
accurate acquisition clock. [Audits](assignment-13/audits.json).

## Verified bug and repair

The original CSV audit iterated named columns after using DictReader. Extra cells
could be silently ignored, and duplicate headers could overwrite an earlier bad
value. Two new regression tests demonstrated that rows containing hidden `nan`
values were accepted. Both failed on the old implementation, then passed after
rejecting duplicate/empty column names and mismatched row widths before conversion.
A third test covers missing cells.

The prior checksum-verified s1_sit and s2_sit audit values reproduce unchanged.
This establishes a real parser validation defect and its repair; it does not show
that the published recordings were corrupted or earlier results were invalid.
Frozen detector and interpolation source files remain unchanged.

## Blinded review packet: prepared, not completed

[Download the reviewer packet](assignment-13/reviewer_packet.zip). It contains 22
anonymous waveform images, reviewer instructions and an unfilled annotation CSV.
Sample up to four primary accepted and four rejected beats per record with fixed
seed 20261207. Empty strata remain empty: s2_sit has no primary rejects, and s3_sit
and s1_walk each have only one. Case order is shuffled. This is a stratified packet,
not a prevalence-representative accuracy sample.

Images show oriented raw PPG, the fixed smoothing curve, and the supplied ECG R
reference. They do not show predicted pulse landmarks, acceptance or record names.
The unblinding key remains locally under ignored
`results/assignment-13-review/unblinding_key.json` and is not inside the ZIP or Git.
Send reviewers only the ZIP, not the key. The key can be regenerated deterministically.
The [manifest](assignment-13/review_manifest.json) records sampling and file hashes.

There are **zero completed independent human reviews**. The importer validates
case IDs, statuses, reviewer identity fields and mark ranges. Blank cases remain
pending. A completed import reports per-case disagreement with the algorithm;
it does not verify reviewer independence or confer clinical accuracy. Proposed
5/10 ms disagreement bands are descriptive conventions. Obtain two separate
qualified reviews and resolve disagreement before treating marks as references.
Cropped or ambiguous pulses should be marked unclear, not guessed.

## Reproduction and validation

```bash
python -m experiments.coverage_study --download
python -m experiments.coverage_study --output-dir results/assignment-13-repeat
python -m experiments.blinded_review
python -m unittest discover -s tests -v
```

After download, all commands can run from checksum-verified local inputs. Full
178,440-row pair data stays under ignored `results/`; its hash is in
[metadata](assignment-13/metadata.json). Metrics, audits, baseline counts, provenance,
review ZIP and figures are retained in Git. Two runs reproduced numerical tables,
counts and audits byte-for-byte. Both existing record audits matched prior values.
All **86 local tests passed**, including 13 added parser, metric and review tests.
Existing CI discovers them offline; hosted CI must still pass on the PR.

When completed human annotations are available, import one review at a time:

```bash
python -m experiments.blinded_review --annotations PATH_TO_COMPLETED_CSV --key results/assignment-13-review/unblinding_key.json --output-dir results/reviewer-01
```

## Limits and next decision

Four records and three subjects do not justify population confidence intervals or
clinical performance claims. ECG annotations define the candidate events; missing
ECG events are not evaluated. The measured baseline is not physiological truth.
Nominal time, exploratory original polarity, outcome-dependent acceptance and a
small deterministic record list remain limitations. Threshold sensitivity is not
threshold optimization; no best method is declared.

The immediate next step is independent pulse review. Then freeze an evaluation
plan for more subjects/activities and decide whether the quality score predicts
true landmark disagreement. Do not add increasingly favorable simulations as a
substitute for missing reference labels or claim unknown clock-drift recovery.

## Sources and licensing

Recordings: Mehrgardt et al. (2022), *Pulse Transit Time PPG Dataset* v1.1.0,
[PhysioNet](https://physionet.org/content/pulse-transit-time-ppg/1.1.0/),
[doi:10.13026/jpan-6n92](https://doi.org/10.13026/jpan-6n92), available under
[ODbL 1.0](https://physionet.org/content/pulse-transit-time-ppg/view-license/1.1.0/).
Derived tables and review material carry source attribution; tables use the same
database license. Platform citation:
[Pollard et al. (2026)](https://doi.org/10.1038/s44360-026-00096-z).
New inputs are [s3_sit](https://physionet.org/files/pulse-transit-time-ppg/1.1.0/csv/s3_sit.csv)
and [s1_walk](https://physionet.org/files/pulse-transit-time-ppg/1.1.0/csv/s1_walk.csv),
verified against the pinned publisher manifest. Selective-prediction motivation is
cited above; numerical thresholds, sampling design and findings are our protocol
and measurements, not claims attributed to the dataset authors.
