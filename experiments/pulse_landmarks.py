"""Exploratory ECG-referenced PPG landmarks on an explicitly nominal timeline."""
import argparse
from collections import Counter
from dataclasses import asdict, dataclass
import csv
import json
from pathlib import Path
import platform
import numpy as np
from experiments.dataset_audit import ROOT, BASE, FILES, SOURCE, ensure_file, audit, sha256


@dataclass(frozen=True)
class Settings:
    smoothing_samples: int = 21
    polarity: int = -1
    search_start_ms: float = 80.
    search_end_ms: float = 450.
    lookback_ms: float = 120.
    minimum_amplitude_noise_ratio: float = 3.


def load_record(data_dir=None):
    data_dir = Path(data_dir or ROOT / "data/raw/pulse-transit-time-ppg/1.1.0")
    for name, digest in FILES.items():
        ensure_file(data_dir / name, digest, BASE + name)
    return audit(data_dir / "csv/s1_sit.csv", data_dir / "s1_sit.hea")


def extract(ppg, peaks, fs, settings=Settings()):
    """One candidate per supplied ECG beat; no independent PPG beat matching.

    Centered boxcar is offline and noncausal. All thresholds are protocol choices,
    not clinical ranges. A rejected candidate remains in the output.
    """
    x = np.asarray(ppg, dtype=float)
    peaks = list(peaks)
    c = settings
    if x.ndim != 1 or len(x) < 3 or not np.isfinite(x).all() or not np.isfinite(fs) or fs <= 0:
        raise ValueError("Finite 1D signal and positive sampling rate required")
    if (not isinstance(c.smoothing_samples, int) or c.smoothing_samples < 3 or
        c.smoothing_samples % 2 != 1 or c.smoothing_samples > len(x) or c.polarity not in (-1, 1)):
        raise ValueError("Odd smoothing window and polarity +/-1 required")
    if not all(np.isfinite(v) for v in (c.search_start_ms,c.search_end_ms,c.lookback_ms,c.minimum_amplitude_noise_ratio)) or not 0 <= c.search_start_ms < c.search_end_ms or c.lookback_ms <= 0 or c.minimum_amplitude_noise_ratio < 0:
        raise ValueError("Invalid search or quality settings")
    if any(not isinstance(v, (int, np.integer)) or v < 0 or v >= len(x) for v in peaks) or any(b <= a for a,b in zip(peaks, peaks[1:])):
        raise ValueError("Peak indices must be ordered unique in-range integers")
    half = c.smoothing_samples // 2
    oriented = c.polarity * x
    smooth = np.convolve(np.pad(oriented, half, mode="reflect"), np.ones(c.smoothing_samples)/c.smoothing_samples, mode="valid")
    derivative = np.gradient(smooth)  # amplitude / sample
    rows = []
    for beat, r in enumerate(peaks):
        row = dict(beat_id=beat, r_index=int(r), r_time_s=float(r/fs), accepted=False,
                   reason="", slope_index=None, tangent_index=None, slope_delay_ms=None,
                   tangent_delay_ms=None, amplitude_noise_ratio=None)
        lo = r + int(np.ceil(c.search_start_ms * fs / 1000))
        hi = r + int(np.floor(c.search_end_ms * fs / 1000))
        back = int(np.ceil(c.lookback_ms * fs / 1000))
        if lo-back < half+1 or hi >= len(x)-half-1:
            row["reason"] = "record_boundary"
        elif beat+1 < len(peaks) and hi >= peaks[beat+1]:
            row["reason"] = "next_ecg_overlap"
        else:
            k = int(lo + np.argmax(derivative[lo:hi+1]))
            start = max(r, k-back)
            minimum = int(start + np.argmin(smooth[start:k+1]))
            amplitude = float(smooth[k]-smooth[minimum])
            residual = oriented[start:hi+1]-smooth[start:hi+1]
            noise = float(1.4826*np.median(np.abs(residual-np.median(residual))))
            ratio = amplitude / max(noise, 1e-12)
            row.update(slope_index=k, slope_delay_ms=(k-r)*1000/fs, amplitude_noise_ratio=ratio)
            if k in (lo, hi):
                row["reason"] = "search_boundary"
            elif derivative[k] <= 0 or amplitude <= 0:
                row["reason"] = "no_upstroke"
            else:
                foot = float(k-amplitude/derivative[k])
                row.update(tangent_index=foot, tangent_delay_ms=(foot-r)*1000/fs)
                if not r <= foot <= k:
                    row["reason"] = "invalid_tangent"
                elif ratio < c.minimum_amplitude_noise_ratio:
                    row["reason"] = "low_amplitude_noise_ratio"
                else:
                    row.update(accepted=True, reason="accepted")
        rows.append(row)
    return rows, smooth


def write_csv(path, rows):
    if not rows:
        raise ValueError("Cannot export empty table")
    with Path(path).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def write_json(path, data):
    Path(path).write_text(json.dumps(data, indent=2, allow_nan=False)+"\n", encoding="utf-8")


def provenance(modules):
    return dict(source=SOURCE, source_version="1.1.0", input_sha256=FILES,
                code_sha256={m:sha256(ROOT/m) for m in modules}, python=platform.python_version(),
                numpy=np.__version__, timeline="sample index / 500 Hz; raw timestamp discontinuity retained, not used",
                license="ODbL 1.0", license_url="https://physionet.org/content/pulse-transit-time-ppg/view-license/1.1.0/")


def summarize(rows):
    kept = [r for r in rows if r["accepted"]]
    return dict(total=len(rows), accepted=len(kept), retained_fraction=len(kept)/len(rows) if rows else 0,
                reasons=dict(Counter(r["reason"] for r in rows)),
                median_tangent_delay_ms=float(np.median([r["tangent_delay_ms"] for r in kept])) if kept else None,
                median_slope_delay_ms=float(np.median([r["slope_delay_ms"] for r in kept])) if kept else None)


def plot_review(x, peaks, fs, rows, smooth, output):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    accepted = [r for r in rows if r["accepted"]]
    rejected = [r for r in rows if not r["accepted"]]
    # Predeclared selection: first three accepted and first three rejected.
    selected = accepted[:3]+rejected[:3]
    if not selected:
        return
    fig, axes = plt.subplots(len(selected), 1, figsize=(10, 2.2*len(selected)), layout="constrained", squeeze=False)
    for ax, row in zip(axes[:,0], selected):
        r = row["r_index"]
        lo, hi = max(0,r-50), min(len(x),r+300)
        t = (np.arange(lo,hi)-r)/fs*1000
        ax.plot(t,x[lo:hi],alpha=.4,label="oriented raw PPG")
        ax.plot(t,smooth[lo:hi],label="smoothed PPG")
        ax.axvline(0,color="black",linestyle=":",label="ECG R")
        for key,color in (("slope_delay_ms","orange"),("tangent_delay_ms","green")):
            if row[key] is not None: ax.axvline(row[key],color=color,label=key)
        ax.set(title=f"Beat {row['beat_id']}: {row['reason']}",ylabel="Native units",xlabel="Time after ECG R (ms)")
    axes[0,0].legend(fontsize=7,ncol=3)
    fig.suptitle("Exploratory landmark review: first accepted and rejected candidates")
    fig.supxlabel("Mehrgardt et al. | doi:10.13026/jpan-6n92 | ODbL 1.0",fontsize=8)
    fig.savefig(output,dpi=120)
    plt.close(fig)


def run(output):
    info, (_,ppg,_,peaks) = load_record()
    fs = info["nominal_frequency_hz"]
    output=Path(output); output.mkdir(parents=True,exist_ok=True)
    primary,smooth=extract(ppg,peaks,fs)
    write_csv(output/"beats.csv",primary)
    grid=[]
    for window in (11,21,41):
        for polarity in (1,-1):
            c=Settings(smoothing_samples=window,polarity=polarity)
            rows,_=extract(ppg,peaks,fs,c)
            grid.append(dict(**asdict(c),**summarize(rows)))
    summary=dict(primary_settings=asdict(Settings()),primary=summarize(primary),sensitivity=grid,
                 raw_timestamps_accepted=info["raw_timestamp_timeline_accepted"],
                 interpretation="Accepted is a heuristic flag, not verified pulse correspondence or physiological ground truth.",
                 provenance=provenance(["experiments/pulse_landmarks.py","experiments/dataset_audit.py"]))
    write_json(output/"summary.json",summary)
    plot_review(np.asarray(ppg)*Settings().polarity,peaks,fs,primary,smooth,output/"landmark_review.png")
    return summary


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir",type=Path,default=ROOT/"results/assignment-08")
    args=parser.parse_args()
    print(json.dumps(run(args.output_dir)["primary"],indent=2))

if __name__=="__main__": main()
