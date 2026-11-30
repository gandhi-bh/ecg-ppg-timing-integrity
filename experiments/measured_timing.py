"""Semi-synthetic event-time perturbations of exploratory measured landmarks."""
import argparse
from dataclasses import asdict
import itertools
import json
from pathlib import Path
import random
import numpy as np
from experiments.dataset_audit import ROOT
from experiments.pulse_landmarks import load_record, extract, Settings, write_csv, write_json, provenance
from experiments.paired_timing import Observations, remove_linear_slope, score
from experiments.selective_correction import interpolate_clock, selective_correct

PROFILES=("none","offset","linear","oscillating","step")
SEEDS=tuple(range(400,420))


def error_profile(name, times, duration):
    t=np.asarray(times,dtype=float)
    if duration <= 0 or not np.isfinite(duration) or not np.isfinite(t).all():
        raise ValueError("Finite times and positive duration required")
    if name=="none": return np.zeros_like(t)
    if name=="offset": return np.full_like(t,20.)
    if name=="linear": return 60*t/duration
    if name=="oscillating": return 20*np.sin(2*np.pi*t/180)
    if name=="step": return np.where(t<duration/2,0.,30.)
    raise ValueError("Unknown profile")


def evaluate(times, baseline, profile, spacing, anchor_sd, seed):
    t=np.asarray(times,dtype=float); b=np.asarray(baseline,dtype=float)
    if t.ndim!=1 or b.shape!=t.shape or len(t)<2 or not np.isfinite(t).all() or not np.isfinite(b).all() or np.any(np.diff(t)<=0):
        raise ValueError("Finite ordered paired baseline required")
    if not np.isfinite(spacing) or spacing<=0 or not np.isfinite(anchor_sd) or anchor_sd<0:
        raise ValueError("Positive spacing and nonnegative anchor noise required")
    t=t-t[0]; duration=float(t[-1])
    clock=error_profile(profile,t,duration)
    observed=Observations(tuple(t),tuple(b+clock))
    knots=np.append(np.arange(0,duration,spacing),duration)
    # Anchor information is simulated, not inferred from the patient's PAT.
    rng=random.Random(seed)
    anchor_values=error_profile(profile,knots,duration)+np.array([rng.gauss(0,anchor_sd) for _ in knots])
    estimated,uncertainty=interpolate_clock(tuple(t),tuple(knots),tuple(anchor_values),anchor_sd)
    gated,rate=selective_correct(observed,estimated,uncertainty,2.)
    predictions={"no_correction":observed.delay_ms,"slope_removal":remove_linear_slope(observed),
                 "simulated_anchors":tuple(np.asarray(observed.delay_ms)-estimated),
                 "selective_k2":gated,"oracle_injected_error":tuple(np.asarray(observed.delay_ms)-clock)}
    rows=[]
    for method,values in predictions.items():
        metrics=score(values,b)
        rows.append(dict(method=method,baseline_mae_ms=metrics["pat_mae_ms"],
                         endpoint_error_ms=metrics["endpoint_error_ms"],
                         change_distortion_ms=metrics["change_distortion_ms"],
                         correction_fraction=rate if method=="selective_k2" else None))
    return rows


def experiment(rows, seeds=SEEDS):
    accepted=[r for r in rows if r["accepted"]]
    if len(accepted)<2: raise ValueError("At least two accepted landmarks required")
    seeds=tuple(seeds)
    if not seeds or len(seeds)!=len(set(seeds)): raise ValueError("Unique nonempty seeds required")
    times=[r["r_time_s"] for r in accepted]
    trials=[]; aggregate=[]
    for landmark,profile,spacing,noise in itertools.product(("tangent","slope"),PROFILES,(60,180),(0,5)):
        baseline=[r[landmark+"_delay_ms"] for r in accepted]
        cell=[]
        for seed in seeds:
            for row in evaluate(times,baseline,profile,spacing,noise,seed):
                record=dict(landmark=landmark,profile=profile,spacing_s=spacing,anchor_sd_ms=noise,seed=seed,**row)
                trials.append(record); cell.append(record)
        for method in sorted(set(r["method"] for r in cell)):
            values=[r["baseline_mae_ms"] for r in cell if r["method"]==method]
            control=[r["baseline_mae_ms"] for r in cell if r["method"]=="no_correction"]
            aggregate.append(dict(landmark=landmark,profile=profile,spacing_s=spacing,anchor_sd_ms=noise,
                                  method=method,repeats=len(seeds),baseline_mae_mean_ms=float(np.mean(values)),
                                  baseline_mae_sd_ms=float(np.std(values,ddof=1)) if len(values)>1 else 0.,
                                  paired_mae_delta_ms=float(np.mean(np.array(values)-control)),
                                  worsening_fraction_gt_1ms=float(np.mean(np.array(values)>np.array(control)+1))))
    return trials,aggregate


def plot(aggregate,output):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,2,figsize=(12,4),layout="constrained")
    methods=("no_correction","slope_removal","simulated_anchors","selective_k2")
    for ax,spacing in zip(axes,(60,180)):
        for method in methods:
            values=[next(r["baseline_mae_mean_ms"] for r in aggregate if r["landmark"]=="tangent" and r["profile"]==profile and r["spacing_s"]==spacing and r["anchor_sd_ms"]==5 and r["method"]==method) for profile in PROFILES]
            ax.plot(PROFILES,values,"o-",label=method)
        ax.set(title=f"Simulated anchor spacing {spacing} s; noise SD 5 ms",ylabel="Error relative to measured baseline (ms)")
        ax.tick_params(axis="x",rotation=20)
    axes[0].legend(fontsize=7)
    fig.suptitle("Event-time experiment: conditional on simulated clock measurements")
    fig.supxlabel("Source recording: Mehrgardt et al. | doi:10.13026/jpan-6n92 | ODbL 1.0",fontsize=8)
    fig.savefig(output,dpi=140);plt.close(fig)


def run(output):
    info,(_,ppg,_,peaks)=load_record()
    rows,_=extract(ppg,peaks,info["nominal_frequency_hz"])
    trials,aggregate=experiment(rows)
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    write_csv(output/"trials.csv",trials);write_csv(output/"aggregate.csv",aggregate)
    metadata=dict(settings=asdict(Settings()),baseline_beats=sum(r["accepted"] for r in rows),
                  seeds=SEEDS,profiles=PROFILES,anchor_spacing_s=[60,180],anchor_noise_sd_ms=[0,5],
                  fixed_threshold=2,method_evaluations=len(trials),conditions=40,
                  simulated_anchor_notice="Clock measurements are synthesized from injected errors plus noise; not present in the real recording.",
                  target="Unperturbed measured landmark series, NOT ground-truth physiological PAT.",
                  selection="Exploratory same-record polarity choice; only initially accepted beats; no waveform re-detection.",
                  uncertainty="Seed SD quantifies simulated anchor noise only; zero-noise repeated seeds are identical, not independent records.",
                  provenance=provenance(["experiments/measured_timing.py","experiments/pulse_landmarks.py","experiments/dataset_audit.py","experiments/paired_timing.py","experiments/selective_correction.py"]))
    write_json(output/"metadata.json",metadata);plot(aggregate,output/"comparison.png")
    return metadata


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir",type=Path,default=ROOT/"results/assignment-09")
    args=parser.parse_args();print(json.dumps(run(args.output_dir),indent=2))

if __name__=="__main__":main()
