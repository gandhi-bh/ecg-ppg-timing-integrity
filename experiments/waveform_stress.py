"""Waveform-level time warps: redetection and conditional recovery error."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import numpy as np
from experiments.dataset_audit import ROOT, sha256
from experiments.pulse_landmarks import Settings, load_record, extract, write_csv, write_json, provenance

PROFILES=("zero","plus_1","plus_2","plus_20","minus_20","plus_40","minus_40","linear_60","oscillating_20")
NOISE_RUNS=((0.,600),(2.,600),(2.,601),(2.,602))


def clock_ms(profile,t,duration):
    t=np.asarray(t,dtype=float)
    if not np.isfinite(t).all() or not np.isfinite(duration) or duration<=0: raise ValueError("Invalid clock input")
    constants={"zero":0.,"plus_1":1.,"plus_2":2.,"plus_20":20.,"minus_20":-20.,"plus_40":40.,"minus_40":-40.}
    if profile in constants: return np.full_like(t,constants[profile])
    if profile=="linear_60": return 60*t/duration
    if profile=="oscillating_20": return 20*np.sin(2*np.pi*t/180)
    raise ValueError("Unknown waveform profile")


def warp(signal,fs,errors_ms):
    """Forward sample map t -> t+error(t), then interpolate onto original grid.

    Edge fill is returned with a support mask and excluded from scored windows.
    """
    x=np.asarray(signal,dtype=float);e=np.asarray(errors_ms,dtype=float)
    if x.ndim!=1 or len(x)<3 or e.shape!=x.shape or not np.isfinite(x).all() or not np.isfinite(e).all() or not np.isfinite(fs) or fs<=0:
        raise ValueError("Finite matched vectors and positive sampling rate required")
    t=np.arange(len(x))/fs
    mapped=t+e/1000
    if np.any(np.diff(mapped)<=0):raise ValueError("Time warp must be strictly increasing")
    valid=(t>=mapped[0]) & (t<=mapped[-1])
    return np.interp(t,mapped,x),valid


def compare(baseline,shifted,valid,fs,settings,profile,duration):
    if len(baseline)!=len(shifted):raise ValueError("Matched beat tables required")
    if any(a['beat_id']!=b['beat_id'] or a['r_index']!=b['r_index'] for a,b in zip(baseline,shifted)):
        raise ValueError("Beat identities differ")
    pairs=[]; aggregates=[]
    support=[]
    # Includes filter and derivative margins and the entire candidate window.
    for row in baseline:
        lo=row['r_index']+int(np.floor((settings.search_start_ms-settings.lookback_ms)*fs/1000))-settings.smoothing_samples//2-1
        hi=row['r_index']+int(np.ceil(settings.search_end_ms*fs/1000))+settings.smoothing_samples//2+1
        support.append(lo>=0 and hi<len(valid) and bool(np.all(valid[lo:hi+1])))
    base_ok=np.array([r['accepted'] for r in baseline]) & support
    new_ok=np.array([r['accepted'] for r in shifted]) & support
    common=base_ok & new_ok
    for landmark in ('tangent','slope'):
        residuals=[];before=[]
        for i,(a,b) in enumerate(zip(baseline,shifted)):
            record=dict(beat_id=a['beat_id'],landmark=landmark,supported=bool(support[i]),
                        baseline_accepted=bool(base_ok[i]),shifted_accepted=bool(new_ok[i]),
                        shifted_reason=b['reason'],baseline_delay_ms=a[landmark+'_delay_ms'],
                        shifted_delay_ms=b[landmark+'_delay_ms'],known_shift_ms=None,residual_ms=None)
            if common[i]:
                baseline_time=a['r_time_s']+a[landmark+'_delay_ms']/1000
                known=float(clock_ms(profile,baseline_time,duration))
                observed=b[landmark+'_delay_ms']-a[landmark+'_delay_ms']
                residual=observed-known
                record.update(known_shift_ms=known,residual_ms=residual)
                residuals.append(residual);before.append(observed)
            pairs.append(record)
        aggregates.append(dict(landmark=landmark,total_beats=len(baseline),supported_beats=int(sum(support)),
                               baseline_accepted=int(sum(base_ok)),shifted_accepted=int(sum(new_ok)),
                               common_beats=int(sum(common)),lost_beats=int(sum(base_ok & ~new_ok)),
                               gained_beats=int(sum(~base_ok & new_ok)),
                               common_fraction_of_baseline=float(sum(common)/sum(base_ok)) if sum(base_ok) else None,
                               uncorrected_baseline_mae_ms=float(np.mean(np.abs(before))) if before else None,
                               oracle_corrected_baseline_mae_ms=float(np.mean(np.abs(residuals))) if residuals else None,
                               residual_bias_ms=float(np.mean(residuals)) if residuals else None,
                               residual_p95_abs_ms=float(np.percentile(np.abs(residuals),95)) if residuals else None))
    return pairs,aggregates


def experiment(ppg,peaks,fs,profiles=PROFILES,windows=(11,21,41),noise_runs=NOISE_RUNS):
    x=np.asarray(ppg,dtype=float);t=np.arange(len(x))/fs;duration=float(t[-1])
    all_pairs=[];all_aggregate=[]
    for window in windows:
        settings=Settings(smoothing_samples=window)
        baseline,_=extract(x,peaks,fs,settings)
        for profile in profiles:
            warped,valid=warp(x,fs,clock_ms(profile,t,duration))
            for noise,seed in noise_runs:
                if not np.isfinite(noise) or noise<0:raise ValueError("Nonnegative finite amplitude noise required")
                # Shared noise across profiles/windows for each seed.
                signal=warped+np.random.default_rng(seed).normal(0,noise,len(x))
                shifted,_=extract(signal,peaks,fs,settings)
                pairs,aggregate=compare(baseline,shifted,valid,fs,settings,profile,duration)
                condition=dict(window_samples=window,profile=profile,amplitude_noise_sd_native=noise,seed=seed)
                all_pairs.extend(dict(**condition,**r) for r in pairs)
                all_aggregate.extend(dict(**condition,**r) for r in aggregate)
    return all_pairs,all_aggregate


def plot(rows,output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,1,figsize=(11,7),layout='constrained')
    for window in (11,21,41):
        subset=[r for r in rows if r['window_samples']==window and r['amplitude_noise_sd_native']==0 and r['landmark']=='tangent']
        axes[0].plot([r['profile'] for r in subset],[r['oracle_corrected_baseline_mae_ms'] for r in subset],'o-',label=f'{window} samples')
        axes[1].plot([r['profile'] for r in subset],[r['common_fraction_of_baseline'] for r in subset],'o-',label=f'{window} samples')
    axes[0].set(ylabel='Residual MAE after exact correction (ms)',title='Waveform redetection, no added amplitude noise')
    axes[1].set(ylabel='Fraction of baseline beats retained',ylim=(0,1.05))
    for ax in axes:
        ax.tick_params(axis='x',rotation=25);ax.legend(fontsize=8)
    fig.supxlabel('Mehrgardt et al. | doi:10.13026/jpan-6n92 | ODbL 1.0',fontsize=8)
    fig.savefig(output,dpi=140);plt.close(fig)


def run(output):
    info,(_,ppg,_,peaks)=load_record()
    pairs,aggregate=experiment(ppg,peaks,info['nominal_frequency_hz'])
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    write_csv(output/'pairs.csv',pairs);write_csv(output/'aggregate.csv',aggregate)
    metadata=dict(profiles=PROFILES,windows=[11,21,41],noise_runs=NOISE_RUNS,
                  conditions=len(aggregate)//2,landmark_evaluations=len(aggregate),pair_rows=len(pairs),
                  settings=asdict(Settings()),waveform_mapping='forward t -> t + clock_ms(t)/1000; linear interpolation to original grid',
                  oracle='Exact shift at baseline landmark time; not an estimated correction or an acquisition-error ground truth.',
                  scope='Conditional common-beat errors with explicit retention. Nominal time, one record, exploratory polarity.',
                  pairs_sha256=sha256(output/'pairs.csv'),
                  provenance=provenance(['experiments/waveform_stress.py','experiments/pulse_landmarks.py','experiments/dataset_audit.py']))
    write_json(output/'metadata.json',metadata);plot(aggregate,output/'stress.png')
    return metadata


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,default=ROOT/'results/assignment-10')
    args=parser.parse_args();print(json.dumps(run(args.output_dir),indent=2))

if __name__=='__main__':main()
