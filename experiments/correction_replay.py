"""Assignment 14. Redetect pulses after waveform drift, then correct event delays."""
import argparse
import random
from pathlib import Path
import numpy as np
from experiments.coverage_study import load_protocol, load_record
from experiments.dataset_audit import ROOT, sha256
from experiments.interpolation_cohort import resample, supported
from experiments.paired_timing import Observations, remove_linear_slope
from experiments.pulse_landmarks import Settings, extract, write_csv, write_json
from experiments.selective_correction import interpolate_clock, selective_correct

SEEDS = tuple(range(700, 720))
RAMPS = (0, 60, -60)


def replay(signal, peaks, fs, ramp):
    """Map source time t to t*(1+rate), with ramp in ms at the last sample."""
    duration = (len(signal)-1)/fs
    scale = 1 + ramp/(1000*duration)
    if not np.isfinite(scale) or scale <= 0:
        raise ValueError("Invalid time mapping")
    y, valid = resample(signal, np.arange(len(signal))/scale, "linear")
    baseline, _ = extract(signal, peaks, fs)
    moved, _ = extract(y, peaks, fs)
    pairs = []
    for a, b in zip(baseline, moved, strict=True):
        ok = supported(a, valid, fs, Settings())
        pairs.append(dict(beat=a["beat_id"], supported=ok, time=a["r_time_s"],
                          before=a["tangent_delay_ms"] if a["accepted"] else None,
                          after=b["tangent_delay_ms"] if b["accepted"] else None))
    return pairs, duration


def methods(times, observed, duration, ramp, seed, noise=5):
    # Simulated clock checks at ECG reference times. Only the simulator sees ramp.
    knots = tuple(np.arange(0, duration, 60.)) + (duration,)
    rng = random.Random(seed)
    anchors = tuple(ramp*t/duration + rng.gauss(0, noise) for t in knots)
    estimate, sd = interpolate_clock(times, knots, anchors, noise)
    obs = Observations(times, observed)
    gated, _ = selective_correct(obs, estimate, sd, 2.)
    return dict(unchanged=observed, detrend=remove_linear_slope(obs),
                anchors=np.subtract(observed, estimate), selective=gated)


def evaluate(record, signal, peaks, fs, seeds=SEEDS):
    runs = {r: replay(signal, peaks, fs, r) for r in RAMPS}
    eligible = {i for i in range(len(peaks)) if all(rows[i]["supported"] for rows, _ in runs.values())}
    trials = []
    for ramp, (rows, duration) in runs.items():
        paired = [b for b in rows if b["beat"] in eligible and b["before"] is not None
                  and b["after"] is not None]
        if len(paired) < 2:
            raise ValueError(f"Insufficient paired beats for {record}, {ramp}")
        times = tuple(b["time"] for b in paired)
        observed = tuple(b["after"] for b in paired)
        target = np.array([b["before"] for b in paired])
        for seed in seeds:
            predictions = methods(times, observed, duration, ramp, seed)
            # Exact shift at original pulse time, scoring diagnostic only.
            predictions["oracle"] = np.array(observed)-ramp*(np.array(times)+target/1000)/duration
            for name, values in predictions.items():
                residual = np.asarray(values)-target
                success = int(np.sum(np.abs(residual) <= 5))
                trials.append(dict(record=record, ramp_ms=ramp, seed=seed, method=name,
                                   annotated=len(peaks), supported=len(eligible), paired=len(paired),
                                   missing=len(eligible)-len(paired), within_5ms=success,
                                   yield_pct=100*success/len(eligible),
                                   mae_ms=float(np.mean(np.abs(residual))),
                                   p95_ms=float(np.percentile(np.abs(residual), 95)),
                                   change_error_ms=float(abs(residual[-1]-residual[0]))))
    return trials


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    protocol = load_protocol()
    trials = []
    for record in protocol["records"]:
        info, (_, signal, _, peaks) = load_record(record, protocol)
        trials.extend(evaluate(record, signal, peaks, info["nominal_frequency_hz"]))
    summary = []
    for record, ramp, method in dict.fromkeys((r["record"], r["ramp_ms"], r["method"]) for r in trials):
        cell = [r for r in trials if (r["record"], r["ramp_ms"], r["method"]) == (record, ramp, method)]
        summary.append(dict(record=record, ramp_ms=ramp, method=method,
                            **{k: cell[0][k] for k in ("annotated", "supported", "paired", "missing")},
                            **{k: float(np.mean([r[k] for r in cell])) for k in
                               ("mae_ms", "yield_pct", "p95_ms", "change_error_ms")}))
    write_csv(output/"trials.csv", trials)
    write_csv(output/"summary.csv", summary)
    write_json(output/"metadata.json", dict(
        source_protocol=protocol, seeds=SEEDS, ramps_ms=RAMPS, interpolation="linear",
        noise_sd_ms=5, spacing_s=60, tolerance_ms=5, threshold=2, numpy=np.__version__,
        source_sha256={m: sha256(ROOT/"experiments"/(m+".py")) for m in
                       ("correction_replay","coverage_study","dataset_audit","pulse_landmarks",
                        "interpolation_cohort","selective_correction","paired_timing")}))
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT/"results/assignment-14")
    run(parser.parse_args().output_dir)
