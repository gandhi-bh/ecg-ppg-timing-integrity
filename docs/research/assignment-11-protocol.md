# Assignment 11: fixed-cohort interpolation protocol

Specified on 2026-12-03 before running the new comparison. This is a repository
protocol, not an externally registered study. Source record: s1_sit, the previously
explored record; this is not held-out validation.

- Keep the Assignment 08 detector and negative polarity unchanged.
- Test centered boxcar windows 11, 21, 41 samples.
- Shift PPG by -1, 0, 0.5, 1, 1.5, 2, 20 ms, with no added noise.
- Compare linear interpolation and four-point cubic Hermite interpolation with
  centered endpoint slopes (Catmull-Rom form). Cubic can overshoot; neither
  interpolator is a ground-truth reconstruction of the analog signal.
- Use supported search windows only; exclude interpolation and filter edges.
- Report each condition's retained beats and conditional residual MAE.
- Also score every condition on one identical cohort: beats accepted at baseline
  and after shifting in ALL 42 conditions (3 windows x 7 shifts x 2 interpolators).
  Report this cohort's size and IDs. Selection is conditional on all outcomes,
  so this paired comparison still excludes difficult beats and is not population
  accuracy. Do not replace an empty fixed cohort with a favorable subset.
- Evaluate tangent and maximum-derivative landmarks separately. Residual is
  shifted delay minus baseline delay minus known shift; its absolute mean is not
  an estimated synchronization method's error.
- Retain all candidate rows locally and record their checksum. Save aggregate
  metrics, fixed-cohort IDs, source hashes, settings and figures in Git.
- Check interpolation against a known smooth periodic mathematical signal at
  exact fractional sample positions; use interior points only. This is an
  independent numerical sanity check, not a model of true PPG physiology.

Follow-up selected before inspecting another waveform: s2_sit, same dataset
version 1.1.0. Keep polarity, windows, interpolation variants, shifts and rejection
rules frozen; do not choose a winner or retune on this second record. Audit its
native timestamps separately and use nominal sample-index time explicitly.
