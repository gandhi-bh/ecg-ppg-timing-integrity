"""Constant PPG shifts with paired, fixed-cohort interpolation comparisons."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import numpy as np
from experiments.dataset_audit import ROOT, sha256
from experiments.pulse_landmarks import Settings, load_record, extract, write_csv, write_json, provenance

SHIFTS=(-1.,0.,.5,1.,1.5,2.,20.)
WINDOWS=(11,21,41)
METHODS=('linear','cubic')


def resample(signal, positions, method):
    x=np.asarray(signal,dtype=float); q=np.asarray(positions,dtype=float)
    if x.ndim!=1 or len(x)<4 or q.ndim!=1 or not np.isfinite(x).all() or not np.isfinite(q).all():
        raise ValueError('Finite 1D signal and positions required')
    if method not in METHODS: raise ValueError('Unknown interpolation method')
    # Use the SAME four-point interior support for both methods.
    valid=(q>=1)&(q<len(x)-2)
    safe=np.clip(q,1,len(x)-2-1e-9)
    i=np.floor(safe).astype(int); u=safe-i
    if method=='linear':
        y=(1-u)*x[i]+u*x[i+1]
    else:
        a,b,c,d=x[i-1],x[i],x[i+1],x[i+2]
        y=b+.5*u*(c-a+u*(2*a-5*b+4*c-d+u*(3*(b-c)+d-a)))
    return y,valid


def shifted_signal(x,fs,shift_ms,method):
    if not np.isfinite(fs) or fs<=0 or not np.isfinite(shift_ms):raise ValueError('Invalid sampling rate or shift')
    return resample(x,np.arange(len(x))-shift_ms*fs/1000,method)


def supported(row,valid,fs,c):
    lo=row['r_index']+int(np.floor((c.search_start_ms-c.lookback_ms)*fs/1000))-c.smoothing_samples//2-1
    hi=row['r_index']+int(np.ceil(c.search_end_ms*fs/1000))+c.smoothing_samples//2+1
    return lo>=0 and hi<len(valid) and bool(np.all(valid[lo:hi+1]))


def experiment(signal,peaks,fs,windows=WINDOWS,shifts=SHIFTS,methods=METHODS):
    if not windows or not shifts or not methods: raise ValueError('Nonempty condition grid required')
    if len(set(windows))!=len(windows) or len(set(shifts))!=len(shifts) or len(set(methods))!=len(methods):
        raise ValueError('Unique condition values required')
    pairs=[];cells=[];cohort=set(range(len(peaks)))
    for window in windows:
        settings=Settings(smoothing_samples=window)
        baseline,_=extract(signal,peaks,fs,settings)
        for method in methods:
            for shift in shifts:
                y,valid=shifted_signal(signal,fs,shift,method)
                moved,_=extract(y,peaks,fs,settings)
                mask=[supported(a,valid,fs,settings) for a in baseline]
                base={a['beat_id'] for a,s in zip(baseline,mask) if a['accepted'] and s}
                after={a['beat_id'] for a,s in zip(moved,mask) if a['accepted'] and s}
                common=base&after;cohort &= common
                key=dict(window_samples=window,interpolator=method,shift_ms=shift)
                for landmark in ('tangent','slope'):
                    cell=[]
                    for a,b,s in zip(baseline,moved,mask):
                        keep=a['beat_id'] in common
                        row=dict(**key,landmark=landmark,beat_id=a['beat_id'],supported=s,
                                 baseline_accepted=a['accepted'],shifted_accepted=b['accepted'],
                                 shifted_reason=b['reason'],common=keep,
                                 residual_ms=b[landmark+'_delay_ms']-a[landmark+'_delay_ms']-shift if keep else None)
                        cell.append(row);pairs.append(row)
                    cells.append((dict(**key,landmark=landmark,total_beats=len(peaks),baseline_supported_accepted=len(base),
                                       shifted_supported_accepted=len(after),common_beats=len(common),lost_beats=len(base-after),
                                       gained_beats=len(after-base)),cell))
    aggregates=[]
    for key,rows in cells:
        conditional=[r['residual_ms'] for r in rows if r['common']]
        fixed=[r['residual_ms'] for r in rows if r['beat_id'] in cohort]
        aggregates.append(dict(**key,fixed_cohort_beats=len(cohort),
                               conditional_mae_ms=float(np.mean(np.abs(conditional))) if conditional else None,
                               fixed_cohort_mae_ms=float(np.mean(np.abs(fixed))) if fixed else None,
                               fixed_cohort_bias_ms=float(np.mean(fixed)) if fixed else None,
                               fixed_cohort_p95_ms=float(np.percentile(np.abs(fixed),95)) if fixed else None))
    for row in pairs: row['fixed_cohort']=row['beat_id'] in cohort
    return pairs,aggregates,sorted(cohort)


def analytic_check():
    n=np.arange(1000,dtype=float)
    def reference(t): return np.sin(2*np.pi*t/80)+.2*np.cos(2*np.pi*t/29)
    rows=[]
    for method in METHODS:
        for fraction in (0.,.25,.5,.75):
            q=n-fraction
            y,valid=resample(reference(n),q,method)
            difference=y[valid]-reference(q[valid])
            rows.append(dict(interpolator=method,fraction_samples=fraction,
                             rmse=float(np.sqrt(np.mean(difference**2))),max_abs_error=float(np.max(np.abs(difference)))))
    return rows


def save_results(output,pairs,aggregate,cohort,record,source_provenance):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    write_csv(output/'pairs.csv',pairs);write_csv(output/'aggregate.csv',aggregate)
    checks=analytic_check();write_csv(output/'analytic.csv',checks)
    metadata=dict(record=record,settings=asdict(Settings()),windows=WINDOWS,shifts_ms=SHIFTS,interpolators=METHODS,
                  conditions=len(aggregate)//2,pair_rows=len(pairs),fixed_cohort_ids=cohort,fixed_cohort_beats=len(cohort),
                  cohort_definition='Intersection of baseline and shifted acceptance/support across all 42 conditions; outcome-selected.',
                  no_added_noise=True,pairs_sha256=sha256(output/'pairs.csv'),provenance=source_provenance)
    write_json(output/'metadata.json',metadata)
    plot(aggregate,record,output/'comparison.png')
    return metadata


def plot(rows,record,path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,2,figsize=(12,4.5),layout='constrained')
    for ax,landmark in zip(axes,('tangent','slope')):
        for window in WINDOWS:
            for method in METHODS:
                selected=sorted([r for r in rows if r['landmark']==landmark and r['window_samples']==window and r['interpolator']==method],key=lambda r:r['shift_ms'])
                # Fractional-shift view; +20 ms remains in full aggregate table.
                selected=[r for r in selected if r['shift_ms']<=2]
                ax.plot([r['shift_ms'] for r in selected],[np.nan if r['fixed_cohort_mae_ms'] is None else r['fixed_cohort_mae_ms'] for r in selected],
                        marker='o',linestyle='-' if method=='linear' else '--',label=f'{window} samples / {method}')
        ax.set(title=f'{record}: {landmark}',xlabel='Injected shift (ms)',ylabel='Fixed-cohort residual MAE (ms)')
    axes[0].legend(fontsize=7)
    fig.suptitle(f"Identical cohort across all conditions: {rows[0]['fixed_cohort_beats']} beats")
    fig.supxlabel('Mehrgardt et al. | doi:10.13026/jpan-6n92 | ODbL 1.0',fontsize=8)
    fig.savefig(path,dpi=140);plt.close(fig)


def run(output):
    info,(_,signal,_,peaks)=load_record()
    pairs,aggregate,cohort=experiment(signal,peaks,info['nominal_frequency_hz'])
    prov=provenance(['experiments/interpolation_cohort.py','experiments/pulse_landmarks.py','experiments/dataset_audit.py'])
    prov['protocol_sha256']=sha256(ROOT/'docs/research/assignment-11-protocol.md')
    return save_results(output,pairs,aggregate,cohort,'s1_sit',prov)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,default=ROOT/'results/assignment-11')
    args=parser.parse_args();m=run(args.output_dir)
    print(json.dumps({k:m[k] for k in ('record','conditions','fixed_cohort_beats','pair_rows')},indent=2))

if __name__=='__main__':main()
