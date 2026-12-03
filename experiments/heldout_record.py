"""Frozen-settings transfer check on preselected s2_sit."""
import argparse
from dataclasses import asdict
import hashlib
import json
import platform
from pathlib import Path
import numpy as np
from experiments.dataset_audit import ROOT, BASE, FILES, SOURCE, ensure_file, audit, sha256
from experiments.pulse_landmarks import Settings, extract, summarize, plot_review, write_csv, write_json
from experiments.interpolation_cohort import experiment, save_results, WINDOWS, SHIFTS, METHODS

RECORD='s2_sit'
EXTRA_FILES={'csv/s2_sit.csv': '5f1acd4eb4dcdc48f9e74b2e5b43bf194ed666810caefb707cad903472ee7b24', 's2_sit.hea': 'ab456050f9374a1670d2f0ec3fa436e2087deabdd9cd1ccc1078900771c9f7db'}
PROTOCOL=ROOT/'docs/research/assignment-12-protocol.json'


def verify_manifest(text,expected):
    actual={parts[1]:parts[0] for line in text.splitlines() if len(parts:=line.split())==2}
    for name,digest in expected.items():
        if actual.get(name)!=digest:raise ValueError(f'Publisher manifest mismatch: {name}')


def validate_frozen(protocol_path=PROTOCOL):
    protocol=json.loads(Path(protocol_path).read_text(encoding='utf-8'))
    if protocol['selected_record']!=RECORD or protocol['settings']!=asdict(Settings()) or protocol['windows']!=list(WINDOWS) or protocol['shifts_ms']!=list(SHIFTS) or protocol['interpolators']!=list(METHODS):
        raise ValueError('Frozen experimental settings changed')
    for name,digest in protocol['code_sha256_utf8_lf'].items():
        current=hashlib.sha256((ROOT/name).read_text(encoding='utf-8').encode('utf-8')).hexdigest()
        if current!=digest:raise ValueError(f'Frozen experiment implementation changed: {name}')
    return protocol


def load_second(data_dir=None,download=False):
    data_dir=Path(data_dir or ROOT/'data/raw/pulse-transit-time-ppg/1.1.0')
    for name in ('SHA256SUMS.txt','LICENSE.txt'):
        ensure_file(data_dir/name,FILES[name],BASE+name,download)
    verify_manifest((data_dir/'SHA256SUMS.txt').read_text(),EXTRA_FILES)
    for name,digest in EXTRA_FILES.items():ensure_file(data_dir/name,digest,BASE+name,download)
    info,signals=audit(data_dir/'csv/s2_sit.csv',data_dir/'s2_sit.hea')
    if info['record']!=RECORD:raise ValueError('Unexpected header record identity')
    return info,signals


def run(output,download=False):
    protocol=validate_frozen()  # Must precede loading/analysing the new waveform.
    info,(_,ppg,_,peaks)=load_second(download=download)
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    write_json(output/'audit.json',info)
    rows,smooth=extract(ppg,peaks,info['nominal_frequency_hz'])
    write_csv(output/'baseline_beats.csv',rows)
    baseline=summarize(rows)
    write_json(output/'baseline_summary.json',baseline)
    plot_review(np.asarray(ppg)*Settings().polarity,peaks,info['nominal_frequency_hz'],rows,smooth,output/'landmark_review.png')
    pairs,aggregate,cohort=experiment(ppg,peaks,info['nominal_frequency_hz'])
    provenance=dict(source=SOURCE,source_version='1.1.0',python=platform.python_version(),numpy=np.__version__,input_sha256={**EXTRA_FILES,**{n:FILES[n] for n in ('SHA256SUMS.txt','LICENSE.txt')}},
                    protocol_sha256=sha256(PROTOCOL),frozen_protocol=protocol,
                    runtime_code_sha256={name:sha256(ROOT/name) for name in ('experiments/heldout_record.py','experiments/dataset_audit.py')},
                    timeline='sample index / header frequency; native timestamp qualification separately reported',
                    license='ODbL 1.0',license_url='https://physionet.org/content/pulse-transit-time-ppg/view-license/1.1.0/')
    meta=save_results(output,pairs,aggregate,cohort,RECORD,provenance)
    return dict(record=RECORD,audit=info,baseline=baseline,fixed_cohort_beats=len(cohort),conditions=meta['conditions'])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--download',action='store_true')
    parser.add_argument('--output-dir',type=Path,default=ROOT/'results/assignment-12')
    args=parser.parse_args();print(json.dumps(run(args.output_dir,args.download),indent=2))

if __name__=='__main__':main()
