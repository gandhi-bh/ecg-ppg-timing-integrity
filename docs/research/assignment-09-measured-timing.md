# Assignment 09 — Controlled errors on measured landmark series

## Protocol

Use the 318 accepted beats from [Assignment 08](assignment-08-landmarks.md).
Freeze the settings, including the exploratory negative polarity and 21-sample
filter. Treat each unperturbed landmark series as the numerical recovery target,
not physiological truth. ECG reference times are retained; no waveform is warped
and no landmark is redetected here. This isolates correction from detection.

Evaluate tangent and maximum-derivative series separately, using five injected
error profiles: none; constant +20 ms; a 0–60 ms linear ramp over the retained
interval; a 20 ms sine with 180 s period; and a +30 ms step at interval midpoint.
Profiles use elapsed time from the first accepted ECG event. These magnitudes are
experimental choices, not measured device errors or physiological thresholds.

Simulate independent clock observations at 60 or 180 s spacing, always including
both interval endpoints, with Gaussian noise SD 0 or 5 ms. Twenty fixed seeds
400–419 give 40 conditions and 4,000 method evaluations. Seeds are new to this
stage, but the subject and detector choices are not held out. Noise is shared
across methods within each condition. Different anchor budgets are not an
equal-budget comparison. Repeated zero-noise runs provide no independent evidence.

Compare no correction, observed-series linear slope removal, piecewise-linear
correction from simulated anchors, the existing selective rule with fixed k=2,
and an explicitly labelled oracle that subtracts the exact injected error.
The anchor methods never see the unperturbed baseline; the scoring function does.
The simulated anchors are additional information unavailable from the audited
recording. The oracle is a correctness control, not a deployable method.

Metrics: MAE relative to the baseline, final retained-beat error, distortion of
first-to-last baseline change, and paired MAE worsening greater than 1 ms versus
no correction. The last threshold is a reporting convention, not clinical.
Seed standard deviations describe injected anchor noise, not population uncertainty.

## Results

The following tangent results average 20 seeds, with 5 ms anchor-noise SD and
60 s spacing. All measured results are in the linked artifacts.

| Injected error | No correction MAE | Slope removal MAE | Simulated-anchor MAE | Selective k=2 MAE |
| --- | ---: | ---: | ---: | ---: |
| None | 0.000 | 3.188 | 3.156 | 0.399 |
| Constant +20 ms | 20.000 | 23.188 | 3.156 | 3.190 |
| Linear ramp | 31.945 | 3.188 | 3.156 | 3.315 |
| Oscillation | 12.592 | 12.873 | 5.044 | 6.048 |
| Step | 15.472 | 7.969 | 3.892 | 2.586 |

Units are ms. Slope removal changes the measured series even when no error was
added. This demonstrates baseline distortion, not proof that the removed trend
was physiological. Selective correction reduces unnecessary changes in the
no-error case, but does not eliminate them and is not uniformly best.

For oscillation with 180 s spacing, anchor MAE is 12.659 ms and selective MAE is
12.206 ms, compared with 12.592 ms without correction. Regular sampling near a
full oscillation period misses the interior error. The final shortened interval
provides some information, so this is not complete aliasing over the full record.
Exact affine anchors recover constant and linear injections; the oracle recovers
all injected event-time errors up to floating-point precision.

![Correction comparison](assignment-09/comparison.png)

[Complete trials](assignment-09/trials.csv) · [Aggregates](assignment-09/aggregate.csv)
· [Configuration and provenance](assignment-09/metadata.json)

## Limits and reproduction

One recording, conditional selection of roughly half its beats, unvalidated
landmarks, nominal time and artificial clock references prevent generalization.
There is no new proof of clinical usefulness or novel synchronization performance.
The next stage must redetect landmarks after a waveform perturbation to expose
measurement instability hidden by this event-time construction.

```bash
python -m experiments.measured_timing
python -m unittest discover -s tests -v
```

All 56 local tests passed. Six new tests cover no-error preservation, affine
recovery, aliasing, oracle recovery, noise seeds, exclusion and grid cardinality.
The existing CI discovery includes them without downloading the recording.

## Source and attribution

Underlying recording: Mehrgardt et al. (2022), *Pulse Transit Time PPG Dataset*
v1.1.0, [PhysioNet](https://physionet.org/content/pulse-transit-time-ppg/1.1.0/),
[doi:10.13026/jpan-6n92](https://doi.org/10.13026/jpan-6n92), available under
[ODbL 1.0](https://physionet.org/content/pulse-transit-time-ppg/view-license/1.1.0/).
Derived tables use the same database license. Platform citation:
[Pollard et al. (2026)](https://doi.org/10.1038/s44360-026-00096-z).
Landmark motivation and source references are in Assignment 08. All injection
profiles, quality rules and comparisons here are our experimental protocol.
