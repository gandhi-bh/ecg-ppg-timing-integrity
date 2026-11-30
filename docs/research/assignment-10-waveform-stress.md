# Assignment 10 — Shift the waveform and redetect landmarks

## Question

Does a known waveform timing change produce the same change in the detected
landmark? Assignment 09 could not answer this because it perturbed an already
measured series. This stage separates waveform/detection effects from correction.
It does not evaluate an estimated synchronization algorithm: exact injected error
is supplied only to an oracle control.

## Protocol

Use the same verified recording, nominal 500 Hz grid and ECG annotations.
Negative polarity remains an exploratory choice from Assignment 08. Repeat
extraction for smoothing windows 11, 21 and 41 samples. The other detector rules
are unchanged. Generate a separate unperturbed baseline for each window.

Apply a forward map `t -> t + e(t)/1000` to PPG sample times, then linearly
interpolate their amplitudes onto the original grid. ECG events remain fixed.
Reject nonmonotonic maps. Exclude beat search windows whose filter/derivative
support touches extrapolated signal boundaries. Input files are never modified.

Nine error profiles: zero; constants +1, +2, +20, -20, +40, -40 ms; a 0–60 ms
linear ramp over the full record; and a 20 ms oscillation with 180 s period.
Run each with no added amplitude noise once and with noise SD 2 native CSV units
at seeds 600, 601, 602. Noise is shared across profiles/windows for each seed.
This gives **108 conditions, 216 landmark evaluations and 132,408 beat rows**.
These perturbations are protocol choices; native-unit noise is not calibrated.
The waveform is already noisy before any additional noise is injected.

Match results by the supplied ECG beat identity, without claiming independent
beat matching. Report losses, gains, common-beat count and fraction retained.
For each common beat, subtract the known shift evaluated at the **baseline
landmark time**, not at its ECG R. Compare the remaining delay to its unperturbed
baseline. For nonlinear maps, a detected tangent need not transform exactly like
a physical event; that effect is part of this pipeline's measured residual.

## Results: 21 samples, tangent landmark, no added amplitude noise

| Waveform perturbation | Common / 318 baseline beats | Lost beats | Residual MAE after exact correction (ms) |
| --- | ---: | ---: | ---: |
| Zero | 318 | 0 | 0.0000 |
| +1 ms | 305 | 13 | 3.5558 |
| +2 ms | 314 | 4 | 0.0133 |
| +20 ms | 304 | 14 | 0.0137 |
| -20 ms | 309 | 9 | 0.0125 |
| +40 ms | 304 | 14 | 0.0103 |
| -40 ms | 304 | 14 | 0.0123 |
| Linear 0–60 ms | 307 | 11 | 2.3376 |
| Oscillation | 309 | 9 | 2.1287 |

The zero control reproduces the baseline exactly. A half-sample shift (+1 ms)
changes interpolation and can alter which derivative maximum is selected; it
leaves considerably more error than a full-sample shift (+2 ms). The data support
pipeline sensitivity, not an intrinsic physiological difference between these
shifts. Even integer shifts change the quality-test windows relative to the
waveform, so retention and occasional candidate selection can change.

MAE is conditional on beats accepted in both runs. It does not penalize lost beats;
read it with retention. Different filters retain different beat subsets, so their
mean errors cannot by themselves establish that one filter is more accurate.
There is no ground-truth landmark annotation, no held-out subject, and no clinical
accuracy conclusion. Additional noise seeds describe perturbation variation only.
The raw timestamp discontinuity from Assignment 07 remains unresolved.

![Residual error and retention](assignment-10/stress.png)

[All condition metrics](assignment-10/aggregate.csv) ·
[Settings, source and complete pair-table hash](assignment-10/metadata.json)

The full `pairs.csv` is regenerated under ignored `results/assignment-10/` rather
than stored as 132,408 versioned rows. Its SHA-256 is recorded in metadata. It
contains accepted and rejected candidates, support flags, known shifts and
conditional residuals. Aggregate tables and figures are retained in Git.

## Reproduce all three milestones

After the Assignment 07 download, run:

```bash
python -m experiments.waveform_stress
python -m experiments.reproduce_recording --verify-reference
python -m unittest discover -s tests -v
```

The second command reruns Assignments 08–10 and verifies numerical CSV artifacts
against the versioned snapshots, including the full pair-table hash. It writes
an output manifest in `results/recording-reproduction/`. Exact byte comparison is
intentionally strict; changed library/platform arithmetic may require numerical
investigation rather than automatic snapshot replacement. PNG files are hashed
for provenance but not checked for cross-platform binary equality.

All 62 local tests pass. Six new checks cover exact identity, supported integer
translation, fractional interpolation, invalid time maps, known synthetic pulse
recovery, deterministic noise and retention accounting. CI discovers all tests
with synthetic fixtures; the full public-recording run is local, not a hosted CI
result. No new dependency was added.

## Next research decision

The next priority is independent landmark review and evaluation on a record not
used to choose polarity or settings. Before comparing clock-correction methods
on waveforms, measure detector sensitivity on a fixed common beat set, compare
interpolation approaches, and preserve exclusion counts. These are prerequisites
for distinguishing detector artifacts from genuine timing-preservation failures.
Do not interpret the current oracle residual as error of an estimated clock model.

## Attribution

Derived tables and figures use Mehrgardt et al. (2022), *Pulse Transit Time PPG
Dataset* v1.1.0, [PhysioNet](https://physionet.org/content/pulse-transit-time-ppg/1.1.0/),
[doi:10.13026/jpan-6n92](https://doi.org/10.13026/jpan-6n92), made available under
[ODbL 1.0](https://physionet.org/content/pulse-transit-time-ppg/view-license/1.1.0/).
Derived tables use the same database license. Platform citation:
[Pollard et al. (2026)](https://doi.org/10.1038/s44360-026-00096-z).
Published landmark motivation is cited in [Assignment 08](assignment-08-landmarks.md).
All numerical findings above are computed by this repository, not sourced claims.
