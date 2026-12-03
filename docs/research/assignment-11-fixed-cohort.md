# Assignment 11: interpolation on an identical beat cohort

## Question and protocol

Does the half-sample timing sensitivity persist when interpolation methods and
filters are compared on exactly the same beats? The [protocol](assignment-11-protocol.md)
was written before running this comparison. It is a local protocol, not an external
preregistration. The s1_sit recording was already explored in earlier assignments.

Keep the detector unchanged. Compare linear and four-point cubic Hermite
interpolation (centered endpoint slopes), three smoothing windows (11, 21, 41
samples), and seven constant shifts (-1, 0, 0.5, 1, 1.5, 2, 20 ms). This produces
42 conditions, each measured with tangent and maximum-derivative landmarks.
No amplitude noise is added. Interpolate at sample positions `n - shift_ms*fs/1000`.
Both methods use identical four-point interior support, with unsupported filter
and detection windows excluded. Cubic interpolation can overshoot; it is not
assumed to reconstruct the true analog signal.

For every condition, retain all candidate rows and compute baseline/shifted
acceptance, losses, gains and conditional error. Then intersect the accepted,
supported beat IDs over ALL conditions, including all three filter windows.
Score every condition again on this single cohort. Each filter has its own
unshifted baseline, but the beat identities are identical. The measured error is
`shifted landmark delay - baseline delay - known shift`; no estimated clock
correction method is being evaluated.

## Results

The fixed cohort contains **74 of 613 beats (12.07%)**. At the primary 21-sample
window, the unshifted detector accepts 318 beats; the fixed cohort is 23.27% of
that baseline. A low fixed-cohort error cannot describe all omitted beats.

| Window | Shift | Interpolation | Conditional common beats | Fixed cohort | Tangent residual MAE (fixed cohort, ms) |
| --- | --- | --- | ---: | ---: | ---: |
| 21 | 0 ms | Linear | 318 | 74 | 0.0000 |
| 21 | 0 ms | Cubic | 318 | 74 | 0.0000 |
| 21 | 1 ms | Linear | 305 | 74 | 3.5836 |
| 21 | 1 ms | Cubic | 301 | 74 | 2.8508 |
| 21 | 2 ms | Linear | 316 | 74 | 0.0000 |
| 21 | 2 ms | Cubic | 316 | 74 | 0.0000 |

The half-sample residual persists on identical beats. Cubic gives a smaller
residual for this setting, but different settings and records must be considered
before selecting a method. The 2 ms sample-aligned control reproduces landmarks
on this fixed cohort. These values are not biological accuracy measurements.

Unlike Assignment 10's seconds-based forward interpolation, this constant-shift
implementation computes sample positions directly. Tiny floating-point changes
can affect tied derivative maxima and borderline acceptance; consequently, its
conditional counts need not match Assignment 10 exactly. Integer-shift tests
establish the intended sample-domain mapping. Do not treat implementation-specific
differences as new physiology.

An independent numerical check uses the known function
`sin(2*pi*n/80) + 0.2*cos(2*pi*n/29)` at fractional sample positions. Both methods
reproduce integer samples; cubic has lower half-sample reconstruction RMSE for
this smooth function. That sanity check is not proof of superiority on noisy PPG.

![Paired interpolation comparison](assignment-11/comparison.png)

[All metrics](assignment-11/aggregate.csv) · [Analytic check](assignment-11/analytic.csv)
· [Settings, cohort IDs and hashes](assignment-11/metadata.json)

## Limitations and next step

The intersection is selected using all perturbation outcomes. It permits paired
comparison but preferentially retains stable beats. No reference pulse annotations
establish correctness; no participant uncertainty can be inferred from one record.
Signal polarity was selected using this same record in Assignment 08. Nominal
sample time remains an assumption; the original timestamp failure is unresolved.

The next record was selected before looking at its waveform: `s2_sit`, the next
subject in the same activity. Assignment 12 will keep all settings and comparisons
frozen rather than choose a winning filter or interpolation based on s2_sit.

## Reproduce

```bash
python -m experiments.interpolation_cohort
python -m unittest discover -s tests -v
```

The full 51,492-row candidate table remains under ignored `results/assignment-11/`;
its checksum is recorded in metadata. Aggregates, analytic checks, cohort IDs and
figure are versioned. All 68 tests pass, including six new checks for interpolation
identity, common support, fractional ramp accuracy, analytic sanity, exact cohort
intersection, deterministic results and explicit empty-cohort handling.

## Attribution

Derived outputs use Mehrgardt et al. (2022), *Pulse Transit Time PPG Dataset*
v1.1.0, [PhysioNet](https://physionet.org/content/pulse-transit-time-ppg/1.1.0/),
[doi:10.13026/jpan-6n92](https://doi.org/10.13026/jpan-6n92), available under
[ODbL 1.0](https://physionet.org/content/pulse-transit-time-ppg/view-license/1.1.0/).
Derived tables use that database license. Platform citation:
[Pollard et al. (2026)](https://doi.org/10.1038/s44360-026-00096-z).
Landmark motivation is sourced in [Assignment 08](assignment-08-landmarks.md).
Interpolation equations, thresholds and comparisons here are our explicit
experimental choices; numerical results come from the recorded execution.
