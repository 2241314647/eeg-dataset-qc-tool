from __future__ import annotations

import argparse
from pathlib import Path

from .qc import QcConfig, run_qc, write_html_report, write_json_summary


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run lightweight QC checks on an EEG CSV file.")
    parser.add_argument("csv_path", type=Path, help="CSV file with one row per sample and numeric EEG columns.")
    parser.add_argument("--sfreq", type=float, required=True, help="Sampling frequency in Hz.")
    parser.add_argument("--out", type=Path, default=Path("reports/qc"), help="Output directory.")
    parser.add_argument("--line-freq", type=float, default=60.0, help="Power-line frequency to inspect, usually 50 or 60.")
    parser.add_argument(
        "--ignore-cols",
        default="time,timestamp,label,trial,trial_id,subject,session",
        help="Comma-separated non-EEG columns to ignore.",
    )
    parser.add_argument("--amp-threshold", type=float, default=100.0, help="Absolute amplitude threshold for flagging.")
    parser.add_argument("--flat-std", type=float, default=1e-6, help="Std-dev threshold for flatline detection.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    ignore_cols = {col.strip() for col in args.ignore_cols.split(",") if col.strip()}
    config = QcConfig(
        sfreq=args.sfreq,
        line_freq=args.line_freq,
        ignore_cols=ignore_cols,
        amp_threshold=args.amp_threshold,
        flat_std=args.flat_std,
    )

    summary = run_qc(args.csv_path, config)
    args.out.mkdir(parents=True, exist_ok=True)
    json_path = args.out / "qc_summary.json"
    html_path = args.out / "qc_report.html"
    write_json_summary(summary, json_path)
    write_html_report(summary, html_path)

    print(f"Checked {summary['n_channels']} channels and {summary['n_samples']} samples.")
    print(f"Dataset status: {summary['status']}")
    print(f"Flagged channels: {len(summary['flagged_channels'])}")
    print(f"Wrote {json_path}")
    print(f"Wrote {html_path}")


if __name__ == "__main__":
    main()
