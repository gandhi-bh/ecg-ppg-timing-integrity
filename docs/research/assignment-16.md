# Does the advantage survive a change of subject and activity?

The [plan committed before data inspection](assignment-15-transfer.json) fixes
subjects 4, 5 and 6, both sitting and walking, and the primary contrast.
The [Assignment 15 method](assignment-15.md) was applied without retuning.
All six published files and headers passed checksum checks. The code verifies
the original study hash using the Windows file's original final line ending.
All records use nominal sample time. See [timestamp audits](assignment-16/audits.json).

## Primary comparison

We added linear drift reaching +60 ms and corrupted one simulated interior
clock check by +50 ms on top of 5 ms SD noise. The table shows mean absolute
error in milliseconds relative to each original measured pulse delay. Each
method scores exactly the same returned pairs within a recording.

| Subject | Activity | Paired / eligible | Local interpolation | Median line |
|---|---|---:|---:|---:|
| 4 | Sitting | 502 / 681 | 8.63 | 2.79 |
| 4 | Walking | 575 / 736 | 9.51 | 3.25 |
| 5 | Sitting | 638 / 638 | 8.43 | 2.06 |
| 5 | Walking | 748 / 748 | 8.41 | 2.06 |
| 6 | Sitting | 642 / 642 | 8.43 | 2.13 |
| 6 | Walking | 720 / 721 | 8.47 | 2.25 |

After averaging the 20 paired simulations per recording, both activities
within each subject and then subjects equally, error fell from **8.65 to
2.42 ms**. The paired difference was -6.226 ms. All six comparisons favored
the median line. The share of eligible beats returned within 5 ms rose from
57.18% to 84.23%. Subject 4 lost many beats before correction, including
161 of 736 eligible walking beats. Clock estimation cannot recover these.

## When the conclusion changes

For quadratic drift and no gross fault, local interpolation gave 3.39 ms
versus 4.92 ms for the median line. With the gross fault, the median line
reduced quadratic-drift error from 8.70 to 5.75 ms but yield fell from
57.20% to 41.77%. With no drift and no gross fault, the median line introduced
1.69 ms of error. These controls argue against using one estimator everywhere.

This is a within-dataset replication on three new subjects. Noise repetitions
share waveforms and are not independent people. The fault direction, magnitude
and location distribution were simulated. An independent pulse review is
pending. The next study should test whether clock checks alone can identify
curvature reliably enough to decide when to switch estimators, using separate
development and evaluation subjects.

## Reproduce

Run `python -m experiments.transfer_faults --download` once and omit
`--download` for offline runs. Run `python -m unittest discover -s tests -v`.
[Primary paired results](assignment-16/primary.csv) |
[All controls](assignment-16/summary.csv) | [Trials](assignment-16/trials.csv) |
[Settings and checksums](assignment-16/settings.json).

Derived tables use [Mehrgardt et al., PhysioNet v1.1.0](https://doi.org/10.13026/jpan-6n92)
under [ODbL 1.0](https://physionet.org/content/pulse-transit-time-ppg/view-license/1.1.0/).
[Platform citation](https://doi.org/10.1038/s44360-026-00096-z).
