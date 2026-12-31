"""Robust clock estimation on measured waveforms with simulated clock checks."""
import argparse
from itertools import combinations
import random
import numpy as np
from experiments.coverage_study import load_protocol, load_record
from experiments.dataset_audit import ROOT, sha256
from experiments.interpolation_cohort import resample, supported
from experiments.pulse_landmarks import Settings, extract, write_csv, write_json

PROFILES = ("none", "linear", "curve")
SEEDS = range(800, 820)


def drift(t, duration, profile):
    u = np.asarray(t) / duration
    if profile == "none":
        return np.zeros_like(u)
    if profile == "linear":
        return 60 * u
    if profile == "curve":
        return 60 * u ** 2
    raise ValueError("Unknown profile")


def estimates(t, knots, values):
    """Only the independent clock observations enter the fits."""
    t, x, y = (np.asarray(v, dtype=float) for v in (t, knots, values))
    if (any(v.ndim != 1 or not np.isfinite(v).all() for v in (t, x, y))
            or len(x) < 3 or x.shape != y.shape or np.any(np.diff(x) <= 0)
            or not len(t) or min(t) < x[0] or max(t) > x[-1]):
        raise ValueError("Need ordered clock checks spanning all event times")
    slopes = [(y[j]-y[i])/(x[j]-x[i]) for i, j in combinations(range(len(x)), 2)]
    slope = np.median(slopes)
    return dict(unchanged=np.zeros_like(t), local=np.interp(t, x, y),
                least_squares=np.polyval(np.polyfit(x, y, 1), t),
                median_line=slope*t + np.median(y-slope*x))


def study(name, signal, peaks, fs, seeds=SEEDS):
    grid = np.arange(len(signal))/fs
    duration = grid[-1]
    baseline, _ = extract(signal, peaks, fs)
    runs = {}
    eligible = np.ones(len(peaks), dtype=bool)
    for profile in PROFILES:
        mapped = grid + drift(grid, duration, profile)/1000
        q = np.interp(grid, mapped, np.arange(len(grid)), left=-1, right=len(grid))
        if profile == "none":
            q = np.arange(len(grid))
        y, valid = resample(signal, q, "linear")
        eligible &= [supported(a, valid, fs, Settings()) for a in baseline]
        runs[profile] = extract(y, peaks, fs)[0]
    knots = np.append(np.arange(0, duration, 60.), duration)
    rows = []
    for profile, moved in runs.items():
        pairs = [(a, b) for ok, a, b in zip(eligible, baseline, moved, strict=True)
                 if ok and a["accepted"] and b["accepted"]]
        t = np.array([a["r_time_s"] for a, b in pairs])
        errors = np.array([b["tangent_delay_ms"]-a["tangent_delay_ms"] for a, b in pairs])
        for seed in seeds:
            rng = random.Random(seed)
            checks = drift(knots, duration, profile) + [rng.gauss(0, 5) for _ in knots]
            index = rng.randrange(1, len(knots)-1)
            for fault in (0, 50):
                observed = checks.copy()
                observed[index] += fault
                predictions = estimates(t, knots, observed) if len(t) else dict.fromkeys(
                    ("unchanged", "local", "least_squares", "median_line"), np.array([]))
                for method, correction in predictions.items():
                    residual = abs(errors-correction)
                    rows.append(dict(record=name, profile=profile, fault_ms=fault, seed=seed,
                                     fault_time_s=knots[index], method=method, annotated=len(peaks),
                                     eligible=int(eligible.sum()), paired=len(t),
                                     mae_ms=float(residual.mean()) if len(t) else None,
                                     p95_ms=float(np.percentile(residual, 95)) if len(t) else None,
                                     yield_pct=100*int(sum(residual <= 5))/int(eligible.sum())
                                     if eligible.any() else None))
    return rows


def export(folder, rows, protocol):
    folder.mkdir(parents=True, exist_ok=True)
    groups = {}
    for row in rows:
        key = tuple(row[k] for k in ("record", "profile", "fault_ms", "method"))
        groups.setdefault(key, []).append(row)
    summary = []
    for group in groups.values():
        item = {k: v for k, v in group[0].items() if k not in ("seed", "fault_time_s")}
        for field in ("mae_ms", "p95_ms", "yield_pct"):
            item[field] = np.mean([r[field] for r in group]) if item[field] is not None else None
        summary.append(item)
    write_csv(folder/"trials.csv", rows)
    write_csv(folder/"summary.csv", summary)
    write_json(folder/"settings.json", dict(inputs=protocol["input_sha256"], seeds=list(SEEDS),
               records=protocol["records"], noise_sd_ms=5, spacing_s=60, numpy=np.__version__,
               source_sha256=sha256(__file__), profiles=PROFILES, fault_ms=[0, 50],
               source="https://doi.org/10.13026/jpan-6n92", license="ODbL 1.0"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=type(ROOT), default=ROOT/"results/assignment-15")
    args = parser.parse_args()
    protocol = load_protocol()
    rows = []
    for name in protocol["records"]:
        info, (_, x, _, peaks) = load_record(name, protocol)
        rows.extend(study(name, x, peaks, info["nominal_frequency_hz"]))
    export(args.output_dir, rows, protocol)
