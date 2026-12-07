"""Prepare blinded pulse-review cases; never invent reviewer annotations."""
import argparse
import csv
import json
from pathlib import Path
import random
import zipfile
import numpy as np
from experiments.dataset_audit import ROOT,sha256
from experiments.coverage_study import load_protocol,load_record
from experiments.pulse_landmarks import Settings,extract,write_csv,write_json

GUIDE="""# Blinded pulse review - Assignment 13

Status: UNREVIEWED. No reference labels or independent accuracy results exist yet.

Each case shows the native green PPG multiplied by -1, plus the unchanged
21-sample centered smoothing curve. Time is relative to the supplied ECG R peak
(vertical line at 0 ms). The smoothing curve is an aid, not an independent truth.
Record identity, algorithm landmarks and acceptance status are withheld.

For each case, inspect the first clearly associated pulse after the ECG event.
Mark a pulse-foot estimate using the intersection of a horizontal line through
the preceding minimum and a tangent through the steepest rising portion of the
main pulse. Enter its time after ECG R in milliseconds. If the foot cannot be
identified reliably, do not guess: use `unclear`. Use `no_clear_pulse` if no
associated pulse is visible in the window. The interval shown is -100 to +600 ms;
only estimates from 0 to 600 ms are accepted by the importer.

In annotations.csv enter your name in reviewer, choose marked/unclear/no_clear_pulse
in status, enter foot_ms only for marked, and optionally notes. Leave cases not
reviewed as pending. Review without opening the unblinding key or algorithm
reports. Keep two reviewers' files separate; do not overwrite another review.
These instructions define a proposed reference task, not clinical truth.

Cases were sampled with fixed seed 20261207: up to four accepted and four rejected
candidates per recording under the primary settings. Empty strata are not filled
with easier cases. Thus this packet is stratified, not prevalence representative.
A reviewer must be a human qualified to interpret these waveforms; automated
plots are not independent validation. No accuracy estimate should be published
before completed reviews and resolution of reviewer disagreement.

After review, the maintainer may run the importer with the separate unblinding
key. Its output reports disagreements, not diagnostic accuracy. Predeclared
comparison bands 5 and 10 ms are descriptive conventions, not clinical thresholds.

Source: Mehrgardt et al. (2022), Pulse Transit Time PPG Dataset v1.1.0,
https://doi.org/10.13026/jpan-6n92 ; https://physionet.org/content/pulse-transit-time-ppg/1.1.0/
Made available under ODbL 1.0:
https://physionet.org/content/pulse-transit-time-ppg/view-license/1.1.0/
"""


def select_cases(rows,per_stratum,rng):
    selected=[];counts={}
    for accepted in (True,False):
        pool=[r for r in rows if r['accepted']==accepted]
        chosen=rng.sample(pool,min(per_stratum,len(pool)))
        counts['accepted' if accepted else 'rejected']=dict(available=len(pool),selected=len(chosen))
        selected.extend(chosen)
    return selected,counts


def render_case(x,r,fs,case_id,path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    half=Settings().smoothing_samples//2
    oriented=-np.asarray(x)
    smooth=np.convolve(np.pad(oriented,half,mode='reflect'),np.ones(2*half+1)/(2*half+1),mode='valid')
    lo=max(0,r-int(.1*fs));hi=min(len(x),r+int(.6*fs)+1)
    t=(np.arange(lo,hi)-r)*1000/fs
    fig,ax=plt.subplots(figsize=(10,3.5),layout='constrained')
    ax.plot(t,oriented[lo:hi],alpha=.5,label='Oriented raw PPG')
    ax.plot(t,smooth[lo:hi],label='21-sample smoothing')
    ax.axvline(0,color='black',linestyle=':',label='ECG R')
    ax.set(title=case_id,xlabel='Time after ECG R (ms)',ylabel='Native CSV units',xlim=(-100,600))
    ax.set_xticks(np.arange(-100,601,50));ax.grid(alpha=.2);ax.legend(fontsize=8)
    fig.supxlabel('Mehrgardt et al. | doi:10.13026/jpan-6n92 | ODbL 1.0',fontsize=8)
    fig.savefig(path,dpi=150);plt.close(fig)


def build(output):
    output=Path(output);reviewer=output/'reviewer';reviewer.mkdir(parents=True,exist_ok=True)
    p=load_protocol();rng=random.Random(p['review_seed']);selected=[];strata={};signals={}
    for record in p['records']:
        info,(_,x,_,peaks)=load_record(record,p)
        rows,_=extract(x,peaks,info['nominal_frequency_hz'])
        chosen,counts=select_cases(rows,p['review_per_stratum'],rng)
        strata[record]=counts;signals[record]=(x,info['nominal_frequency_hz'])
        selected.extend(dict(record=record,**row) for row in chosen)
    rng.shuffle(selected)
    key=[];annotations=[]
    for i,row in enumerate(selected):
        case_id=f'case-{i+1:03d}'
        x,fs=signals[row['record']]
        render_case(x,row['r_index'],fs,case_id,reviewer/f'{case_id}.png')
        key.append(dict(case_id=case_id,**row))
        annotations.append(dict(case_id=case_id,reviewer='',status='pending',foot_ms='',notes=''))
    write_csv(reviewer/'annotations.csv',annotations)
    (reviewer/'INSTRUCTIONS.md').write_text(GUIDE,encoding='utf-8')
    write_json(output/'unblinding_key.json',key)
    with zipfile.ZipFile(output/'reviewer_packet.zip','w',compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(reviewer.iterdir()):
            entry=zipfile.ZipInfo(path.name,date_time=(1980,1,1,0,0,0));entry.compress_type=zipfile.ZIP_DEFLATED
            archive.writestr(entry,path.read_bytes())
    metadata=dict(status='pending independent human review',cases=len(key),strata=strata,seed=p['review_seed'],
                  packet_sha256=sha256(output/'reviewer_packet.zip'),key_sha256=sha256(output/'unblinding_key.json'),
                  protocol_sha256=sha256(ROOT/'docs/research/assignment-13-protocol.json'),
                  generator_sha256=sha256(__file__),completed_human_reviews=0)
    write_json(output/'review_manifest.json',metadata)
    return metadata


def import_reviews(annotation_path,key_path):
    key=json.loads(Path(key_path).read_text(encoding='utf-8'));by_id={r['case_id']:r for r in key}
    with Path(annotation_path).open(newline='',encoding='utf-8-sig') as stream:rows=list(csv.DictReader(stream))
    ids=[r.get('case_id') for r in rows]
    if len(ids)!=len(set(ids)) or set(ids)!=set(by_id):raise ValueError('Review case IDs must match exactly once')
    result=[]
    for row in rows:
        status=row.get('status');foot=row.get('foot_ms','').strip()
        if status not in ('pending','marked','unclear','no_clear_pulse'):raise ValueError('Unknown review status')
        if status!='pending' and not row.get('reviewer','').strip():raise ValueError('Reviewer required for completed cases')
        if status=='marked':
            try: value=float(foot)
            except ValueError as exc:raise ValueError('Marked cases require numerical foot_ms') from exc
            if not np.isfinite(value) or not 0<=value<=600:raise ValueError('Review foot outside plotted interval')
        elif foot:raise ValueError('Unmarked case must not have a foot estimate')
        else:value=None
        original=by_id[row['case_id']];prediction=original['tangent_delay_ms']
        delta=abs(value-prediction) if value is not None and prediction is not None else None
        result.append(dict(case_id=row['case_id'],status=status,reviewer=row.get('reviewer',''),algorithm_accepted=original['accepted'],
                           reviewer_foot_ms=value,algorithm_tangent_ms=prediction,absolute_disagreement_ms=delta,
                           within_5ms=delta<=5 if delta is not None else None,within_10ms=delta<=10 if delta is not None else None))
    return dict(status='complete' if all(r['status']!='pending' for r in result) else 'pending',
                completed=sum(r['status']!='pending' for r in result),cases=result,
                interpretation='Stratified reviewer disagreement, not clinical accuracy; reviewer independence is not verified by this software.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,default=ROOT/'results/assignment-13-review')
    parser.add_argument('--annotations',type=Path)
    parser.add_argument('--key',type=Path)
    args=parser.parse_args()
    if args.annotations:
        if not args.key:parser.error('--key is required for import')
        report=import_reviews(args.annotations,args.key)
        args.output_dir.mkdir(parents=True,exist_ok=True);write_json(args.output_dir/'imported_review.json',report)
        print(json.dumps(dict(status=report['status'],completed=report['completed'])))
    else:
        print(json.dumps(build(args.output_dir),indent=2))

if __name__=='__main__':main()
