# How much damage can one wrong clock check cause?

We repeated the waveform replay on the four existing recordings. The clock
ends 0 or 60 ms ahead, following a straight or quadratic path for nonzero
drift. We invert the time mapping with linear interpolation, redetect tangent
landmarks and score recovery relative to the unshifted measured delays.
The detector is unchanged. Only annotations with full window support for
all three profiles are eligible. Missing pairs count against yield.

Every 60 seconds and at the endpoint, the simulator provides a clock check
with independent Gaussian noise (5 ms SD). In the fault condition it adds
50 ms to one uniformly selected interior check. Seeds 800-819 pair noise and
fault positions across profiles and methods. The estimator never sees the
true delay, profile or fault location. Local interpolation connects adjacent
checks. Least squares fits a global line. Our robust line takes the median
of all pairwise slopes and the median intercept residual. No threshold tuning.

## Four-record averages

Mean absolute error in ms on returned pairs, averaging seeds then records equally.
The two person 1 records contribute separately. These are descriptive comparisons.

| Drift | Extra fault | Unchanged | Local | Least squares | Median line |
|---|---:|---:|---:|---:|---:|
| None | 0 | 0 | 3.10 | 1.29 | 1.68 |
| None | 50 | 0 | 8.40 | 5.42 | 1.91 |
| Linear | 0 | 29.91 | 3.46 | 1.77 | 2.13 |
| Linear | 50 | 29.91 | 8.83 | 6.07 | 2.47 |
| Quadratic | 0 | 20.00 | 3.43 | 4.96 | 4.93 |
| Quadratic | 50 | 20.00 | 8.84 | 8.72 | 5.79 |

For linear drift with one faulty check, the fraction of eligible beats
returned within 5 ms rose from 54.72% with local interpolation to 80.76%
with the median line. Under curved drift with that fault, median-line MAE
fell but yield also fell (54.77% to 39.90%). A global fit can spread small
errors across many beats. The 5 ms tolerance is an experimental choice.
Without injected drift all corrections disturbed the original readings.

[Per-record metrics](assignment-15/summary.csv) | [Trials](assignment-15/trials.csv) |
[Settings](assignment-15/settings.json) | [Next subjects selected before testing](assignment-15-transfer.json)

Run `python -m experiments.coverage_study --download` once, then
`python -m experiments.clock_faults`. The summary averages per-seed metrics,
including per-run 95th percentiles. Independent human pulse review remains pending.
These simulations use nominal time and artificial references. Repeated seeds
give no additional subjects. See [the prior replay](assignment-14-replay.md).

Derived tables use [Mehrgardt et al., PhysioNet v1.1.0](https://doi.org/10.13026/jpan-6n92)
under [ODbL 1.0](https://physionet.org/content/pulse-transit-time-ppg/view-license/1.1.0/).
[Platform citation](https://doi.org/10.1038/s44360-026-00096-z).
