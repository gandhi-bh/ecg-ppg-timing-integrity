"""Frozen replication with paired subject and activity summaries."""
import argparse
import json
import hashlib
from pathlib import Path
from statistics import mean
from experiments.clock_faults import study, export, SEEDS
from experiments.coverage_study import load_protocol, load_record, ROOT, write_csv, write_json


def frozen():
    load_protocol()  # Validate detector hash and settings.
    plan = json.loads((ROOT/"docs/research/assignment-15-transfer.json").read_text())
    code = (ROOT/"experiments/clock_faults.py").read_bytes().replace(b"\r\n", b"\n")
    # The locked Windows file ended with one CRLF after otherwise LF lines.
    code = code.removesuffix(b"\n") + b"\r\n"
    if hashlib.sha256(code).hexdigest() != plan["study_hash"]:
        raise ValueError("Study implementation differs from locked version")
    return plan


def paired(rows, records):
    output = []
    for name in records:
        selected = [r for r in rows if r["record"] == name and r["profile"] == "linear"
                    and r["fault_ms"] == 50 and r["method"] in ("local", "median_line")]
        index = {(r["seed"], r["method"]): r for r in selected}
        if len(index) != len(selected) or set(index) != {(s, m) for s in SEEDS for m in ("local", "median_line")}:
            raise ValueError("Incomplete or duplicated paired trials")
        item = dict(record=name, eligible=selected[0]["eligible"], paired=selected[0]["paired"])
        for metric in ("mae_ms", "yield_pct"):
            for method in ("local", "median_line"):
                values = [index[s, method][metric] for s in SEEDS]
                item[method+"_"+metric] = mean(values) if None not in values else None
        a, b = item["median_line_mae_ms"], item["local_mae_ms"]
        item["difference_ms"] = a-b if None not in (a,b) else None
        output.append(item)
    return output


def subject_average(rows):
    data = {}
    for row in rows:
        subject, activity = row["record"].split("_")
        group = data.setdefault(subject, {})
        if activity in group:
            raise ValueError("Duplicate activity")
        group[activity] = row["difference_ms"]
    if not data or any(set(g) != {"sit","walk"} or None in g.values() for g in data.values()):
        raise ValueError("Both activities required for every subject")
    return mean(mean(g.values()) for g in data.values())


def run(output, download):
    plan = frozen()
    trials, audits = [], []
    for name in plan["records"]:
        print(name, flush=True)
        info, (_, signal, _, peaks) = load_record(name, plan, download)
        audits.append(info)
        trials.extend(study(name, signal, peaks, info["nominal_frequency_hz"]))
    export(output, trials, plan)
    results = paired(trials, plan["records"])
    write_csv(output/"primary.csv", results)
    write_json(output/"audits.json", audits)
    print("Subject-balanced MAE difference (ms)", subject_average(results))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=ROOT/"results/assignment-16")
    args = parser.parse_args()
    run(args.output_dir, args.download)
