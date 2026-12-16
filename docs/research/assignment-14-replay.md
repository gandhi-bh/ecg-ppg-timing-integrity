# Assignment 14 | Clock correction after pulse redetection

Can correcting a clock offset recover the original measurement after waveform
resampling and pulse detection have already changed it? This exploratory replay
connects the event-time methods from Assignments 03 and 05 to the waveform and
coverage checks from Assignments 10 and 13.

## Method

Run from the repository root with the existing requirements installed.

```bash
python -m experiments.coverage_study --download
python -m experiments.correction_replay
python -m unittest discover -s tests -v
```

The first command prepares the four verified recordings if needed. The second
writes to results/assignment-14. The [summary](assignment-14/summary.csv),
[trials](assignment-14/trials.csv) and [settings and hashes](assignment-14/metadata.json)
are included here. The [progress PDF](assignment-14/Bhargav-Gandhi-Research-Progress.pdf)
summarizes the project for reviewers.

Use the prior four records from three subjects. Leave ECG annotations fixed.
Map PPG source time t to t times (1 + D / (1000 T)), where T is the last
nominal sample time in seconds and D is 0, +60 or -60 ms. Invert that map and
resample linearly. Redetect tangent landmarks with the unchanged Assignment 08
settings. Use nominal sample time throughout, including for s1_sit whose
original timestamps jump backward. Preserve the source recordings.

Compute paired delays only where the baseline and moved detections both pass.
Keep a denominator of ECG annotations with full search support across all
three maps. Report the fraction returning a pair within 5 ms of the original
reading, including missing pairs in the denominator. This tolerance is a study
choice. Conditional mean absolute error (MAE) uses only returned pairs.

Compare unchanged delays, straight-line trend removal, subtracting interpolated
clock checks, and the existing selective rule (apply above twice the propagated
noise standard deviation). Simulate clock checks every 60 seconds including
both endpoints, with independent Gaussian errors of 5 ms standard deviation.
Use seeds 700-719 paired across strategies. Interpolate at ECG times. The
diagnostic oracle subtracts the true shift at the baseline PPG event instead.
This leaves the effects of interpolation and redetection. Estimators receive
no original delay labels. Simulated checks supply information unavailable in
the source recording. Repeats vary only clock-check noise. Deterministic
controls repeat identically. Summary rows average per-run statistics, including
the 95th percentile of absolute error and absolute error in first-to-last change.

## Results

On s1_walk, selective correction reduced MAE from 29.70 to 3.53 ms for +60 ms
drift and from 30.04 to 3.64 ms for -60 ms. With no added drift it introduced
0.40 ms, versus 3.35 ms for unconditional checks and 6.06 ms for detrending.
At +60 ms the unconditional checks gave slightly lower error than selective
correction (3.35 versus 3.53 ms). The choice depends on how often drift occurs.

On s1_sit at +60 ms, only 307 of 613 supported beats returned pairs. Even the
oracle left 2.34 ms MAE. Selective correction gave 4.66 ms MAE and 34.9% yield
within 5 ms. On s1_walk the corresponding yield was 74.7%. The three other
records returned every supported beat in this condition. Confidence in the
original pulse labels remains limited. A consistent but incorrect landmark can
score well. No independent reviewer labels were used. Two runs reproduced
the CSVs and metadata byte for byte on this machine.

## Sources

[Mehrgardt et al., Pulse Transit Time PPG Dataset v1.1.0](https://doi.org/10.13026/jpan-6n92)
via [PhysioNet](https://physionet.org/content/pulse-transit-time-ppg/1.1.0/).
Derived tables are available under [ODbL 1.0](https://physionet.org/content/pulse-transit-time-ppg/view-license/1.1.0/).
[Platform citation](https://doi.org/10.1038/s44360-026-00096-z).
See [the original landmark study](assignment-08-landmarks.md) and
[coverage protocol](assignment-13-coverage-and-review.md) for method references.
The replay design and numerical results are specific to this project.
