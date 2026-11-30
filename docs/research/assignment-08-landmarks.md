# Assignment 08 — Exploratory pulse landmarks

## Question and implementation

Can the audited recording yield a traceable series of ECG-referenced PPG landmarks,
with every excluded beat accounted for? Use the same pinned `s1_sit` recording and
nominal sample-index timeline as [Assignment 07](assignment-07-dataset-audit.md).
The raw timestamp discontinuity remains unresolved. No sample times are repaired.

Published comparisons study maximum-derivative and intersecting-tangent landmarks;
landmark choice changes measured arrival times. This motivates comparing both,
not treating them as interchangeable. [Phillips and Kyriacou (2014)](https://pubmed.ncbi.nlm.nih.gov/25570821/).
Our implementation is an exploratory variant, not a reproduction of their study.

For each supplied ECG annotation, search 80–450 ms later for the maximum derivative
of an oriented, centered-boxcar-smoothed PPG. Find the minimum in the preceding
120 ms (not before the ECG R). Intersect its horizontal level with the tangent at
the maximum derivative. Retain both landmark times. The filter is offline and
noncausal, with reflected edge padding; search windows near record edges and the
next ECG event are rejected. Timing is indexed at 500 Hz, with a fractional-sample
tangent estimate, which does not establish sub-sample accuracy.

The amplitude rise to the derivative maximum must be at least three times the
local residual MAD scaled by 1.4826. This is a heuristic quality rule; the residual
also contains waveform structure. All numerical windows and thresholds are our
protocol choices, not clinical limits. Boundary maxima and invalid tangents are
rejected. `beats.csv` retains a row and reason for every ECG annotation.

## Exploratory decision and results

The initial positive-polarity, 21-sample filter run retained only 1/613 beats.
Inspection of the first rejected candidates showed a clearer downward deflection.
We therefore chose polarity -1 for subsequent **exploratory** runs. This decision
uses the same recording being evaluated, so it is not a held-out result. Both
polarities and smoothing lengths 11, 21, 41 remain in the sensitivity artifact.
No correction outcome was used to select polarity.

The final 21-sample, negative-polarity run retains **318/613 (51.88%)** candidates:
294 fail the amplitude/noise rule and one hits a search boundary. Median tangent
delay is **228.616 ms**, versus **258 ms** for the maximum derivative. These are
measured landmark delays, not verified physiological pulse-arrival ground truth.
With negative polarity, 11 and 41 samples retain 314 and 275 beats respectively.
Medians across different retained subsets cannot isolate filter effects.

[Settings, hashes and sensitivity](assignment-08/summary.json) ·
[All beat candidates](assignment-08/beats.csv)

![First three accepted and first three rejected](assignment-08/landmark_review.png)

The review selection is deterministic, not a set of best-looking examples. Visual
inspection shows plausible deflections but does not independently validate beat
correspondence. Rejected beats can still contain a visible pulse. Conversely,
accepted beats can have incorrect landmarks. We need independent annotations and
additional records before claiming detection accuracy.

## Reproduce and test

```bash
python -m experiments.dataset_audit --download
python -m experiments.pulse_landmarks
python -m unittest discover -s tests -v
```

All 50 local tests pass. Seven new tests cover a known synthetic upstroke, tangent
ordering, polarity equivalence, sample translation, rejection and invalid inputs.
CI discovers these without downloading patient waveforms. Python/NumPy versions,
source hashes and input checksums are recorded. Raw data remains ignored by Git.

## Attribution

Derived tables and figure use Mehrgardt et al. (2022), *Pulse Transit Time PPG
Dataset*, v1.1.0, [PhysioNet](https://physionet.org/content/pulse-transit-time-ppg/1.1.0/),
[doi:10.13026/jpan-6n92](https://doi.org/10.13026/jpan-6n92), made available under
[ODbL 1.0](https://physionet.org/content/pulse-transit-time-ppg/view-license/1.1.0/).
Derived beat table is distributed under that database license. Platform citation:
[Pollard et al. (2026)](https://doi.org/10.1038/s44360-026-00096-z).
