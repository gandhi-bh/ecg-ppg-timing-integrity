"""Failure-inclusive timing consistency across preselected records."""
import argparse
from dataclasses import replace,asdict
import hashlib
import json
from pathlib import Path
import platform
import numpy as np
from experiments.dataset_audit import ROOT,BASE,FILES,SOURCE,ensure_file,audit,sha256
from experiments.pulse_landmarks import Settings,extract,write_csv,write_json,summarize
from experiments.interpolation_cohort import shifted_signal,supported
from experiments.heldout_record import verify_manifest

PROTOCOL=ROOT/'docs/research/assignment-13-protocol.json'


def load_protocol():
    p=json.loads(PROTOCOL.read_text(encoding='utf-8'))
    actual=hashlib.sha256((ROOT/'experiments/pulse_landmarks.py').read_text(encoding='utf-8').encode('utf-8')).hexdigest()
    if actual!=p['detector_sha256_utf8_lf']:raise ValueError('Detector changed since protocol was specified')
    settings=asdict(Settings());settings.pop('minimum_amplitude_noise_ratio')
    if settings!=p['settings']:raise ValueError('Detector settings changed')
    return p


def load_record(record,protocol,download=False):
    if record not in protocol['records']:raise ValueError('Record not specified in protocol')
    root=ROOT/'data/raw/pulse-transit-time-ppg/1.1.0'
    for name in ('SHA256SUMS.txt','LICENSE.txt'):ensure_file(root/name,FILES[name],BASE+name,download)
    pins={name:protocol['input_sha256'][name] for name in (f'csv/{record}.csv',f'{record}.hea')}
    verify_manifest((root/'SHA256SUMS.txt').read_text(),pins)
    for name,digest in pins.items():ensure_file(root/name,digest,BASE+name,download)
    info,signals=audit(root/f'csv/{record}.csv',root/f'{record}.hea')
    if info['record']!=record:raise ValueError('Record identity mismatch')
    return info,signals


def score_rows(rows,tolerance):
    if not np.isfinite(tolerance) or tolerance<0:raise ValueError('Invalid tolerance')
    valid=[r for r in rows if r['supported']]
    paired=[r for r in valid if r['baseline_accepted'] and r['shifted_accepted']]
    if any(r['residual_ms'] is None or not np.isfinite(r['residual_ms']) for r in paired):
        raise ValueError('Returned pairs require finite residuals')
    success=sum(abs(r['residual_ms'])<=tolerance for r in paired)
    base=sum(r['baseline_accepted'] for r in valid)
    return dict(annotated=len(rows),supported=len(valid),unsupported=len(rows)-len(valid),
                baseline_accepted=base,returned_pairs=len(paired),not_returned=len(valid)-len(paired),
                returned_above_tolerance=len(paired)-success,within_tolerance=success,
                pair_coverage=len(paired)/len(valid) if valid else None,
                consistent_yield=success/len(valid) if valid else None,
                consistent_given_baseline=success/base if base else None,
                conditional_mae_ms=float(np.mean([abs(r['residual_ms']) for r in paired])) if paired else None)


def experiment(record,signal,peaks,fs,protocol):
    # Denominator fixed by support only, before looking at detector acceptance.
    template=[dict(r_index=int(r)) for r in peaks]
    conditions={};support=np.ones(len(peaks),dtype=bool)
    for method in protocol['interpolators']:
        for shift in protocol['shifts_ms']:
            y,valid=shifted_signal(signal,fs,shift,method)
            conditions[(method,shift)]=y
            support &= [supported(row,valid,fs,Settings()) for row in template]
    pairs=[];metrics=[];baselines=[]
    for ratio in protocol['quality_ratios']:
        settings=replace(Settings(),minimum_amplitude_noise_ratio=ratio)
        baseline,_=extract(signal,peaks,fs,settings)
        baselines.append(dict(record=record,quality_ratio=ratio,**summarize(baseline)))
        for (method,shift),y in conditions.items():
            after,_=extract(y,peaks,fs,settings)
            key=dict(record=record,quality_ratio=ratio,interpolator=method,shift_ms=shift)
            for landmark in ('tangent','slope'):
                rows=[]
                for a,b,ok in zip(baseline,after,support):
                    paired=bool(ok and a['accepted'] and b['accepted'])
                    rows.append(dict(**key,landmark=landmark,beat_id=a['beat_id'],supported=bool(ok),
                                     baseline_accepted=a['accepted'],shifted_accepted=b['accepted'],
                                     baseline_reason=a['reason'],shifted_reason=b['reason'],
                                     residual_ms=b[landmark+'_delay_ms']-a[landmark+'_delay_ms']-shift if paired else None))
                pairs.extend(rows)
                for tolerance in protocol['tolerances_ms']:
                    metrics.append(dict(**key,landmark=landmark,tolerance_ms=tolerance,**score_rows(rows,tolerance)))
    return pairs,metrics,baselines


def plot(rows,path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    records=list(dict.fromkeys(r['record'] for r in rows))
    fig,axes=plt.subplots(1,len(records),figsize=(4*len(records),4.6),layout='constrained',squeeze=False)
    for ax,record in zip(axes[0],records):
        for method in ('linear','cubic'):
            selected=[r for r in rows if r['record']==record and r['interpolator']==method and r['shift_ms']==1 and r['landmark']=='tangent' and r['tolerance_ms']==2]
            ax.plot([r['quality_ratio'] for r in selected],[r['consistent_yield'] for r in selected],'o-',label=method)
        ax.set(title=record,xlabel='Quality threshold (amplitude/noise)',ylabel='Consistent pairs / all supported ECG beats',ylim=(0,1.05))
        ax.legend()
    fig.suptitle('1 ms shift: returned pairs within 2 ms of baseline, including rejection in denominator')
    fig.supxlabel('Mehrgardt et al. | doi:10.13026/jpan-6n92 | ODbL 1.0 | Consistency, not physiological accuracy',fontsize=8)
    fig.savefig(path,dpi=140);plt.close(fig)


def run(output,download=False):
    p=load_protocol();output=Path(output);output.mkdir(parents=True,exist_ok=True)
    all_pairs=[];all_metrics=[];baselines=[];audits=[]
    for record in p['records']:
        print('Evaluating '+record,flush=True)
        info,(_,signal,_,peaks)=load_record(record,p,download)
        pairs,metrics,base=experiment(record,signal,peaks,info['nominal_frequency_hz'],p)
        all_pairs.extend(pairs);all_metrics.extend(metrics);baselines.extend(base);audits.append(info)
    write_csv(output/'pairs.csv',all_pairs);write_csv(output/'metrics.csv',all_metrics)
    write_json(output/'baselines.json',baselines);write_json(output/'audits.json',audits)
    metadata=dict(protocol=p,protocol_sha256=sha256(PROTOCOL),python=platform.python_version(),numpy=np.__version__,
                  source=SOURCE,license='ODbL 1.0',pairs_sha256=sha256(output/'pairs.csv'),pair_rows=len(all_pairs),
                  records=len(p['records']),conditions=len(p['records'])*len(p['quality_ratios'])*len(p['shifts_ms'])*len(p['interpolators']),
                  code_sha256={name:sha256(ROOT/name) for name in ('experiments/coverage_study.py','experiments/pulse_landmarks.py','experiments/interpolation_cohort.py','experiments/dataset_audit.py')})
    write_json(output/'metadata.json',metadata);plot(all_metrics,output/'coverage.png')
    return metadata


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--download',action='store_true')
    parser.add_argument('--output-dir',type=Path,default=ROOT/'results/assignment-13')
    args=parser.parse_args();m=run(args.output_dir,args.download)
    print(json.dumps({k:m[k] for k in ('records','conditions','pair_rows')},indent=2))

if __name__=='__main__':main()
