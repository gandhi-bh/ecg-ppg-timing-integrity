"""Rebuild the three recording experiments and verify numerical reference artifacts."""
import argparse
import json
from pathlib import Path
from experiments.dataset_audit import ROOT, sha256
from experiments import pulse_landmarks, measured_timing, waveform_stress

REFERENCES={
    "assignment-08":("beats.csv",),
    "assignment-09":("trials.csv","aggregate.csv"),
    "assignment-10":("aggregate.csv",),
}


def verify(output, reference_root):
    checks={}
    for assignment,names in REFERENCES.items():
        for name in names:
            key=f"{assignment}/{name}"
            generated=Path(output)/key
            reference=Path(reference_root)/key
            checks[key]=sha256(generated)==sha256(reference)
    metadata=json.loads((Path(reference_root)/'assignment-10/metadata.json').read_text())
    checks['assignment-10/pairs.csv']=sha256(Path(output)/'assignment-10/pairs.csv')==metadata['pairs_sha256']
    if not all(checks.values()):raise ValueError(f"Numerical reference mismatch: {checks}")
    return checks


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,default=ROOT/'results/recording-reproduction')
    parser.add_argument('--verify-reference',action='store_true')
    args=parser.parse_args()
    for assignment,module in (('assignment-08',pulse_landmarks),('assignment-09',measured_timing),('assignment-10',waveform_stress)):
        print(f"Running {assignment}",flush=True)
        module.run(args.output_dir/assignment)
    checks=verify(args.output_dir,ROOT/'docs/research') if args.verify_reference else {}
    files={str(p.relative_to(args.output_dir)).replace('\\','/'):sha256(p) for p in sorted(args.output_dir.glob('assignment-*/*')) if p.is_file()}
    pulse_landmarks.write_json(args.output_dir/'reproduction.json',dict(reference_checks=checks,output_sha256=files))
    print(json.dumps(checks,indent=2))

if __name__=='__main__':main()
