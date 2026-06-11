from __future__ import annotations

import html
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.signal import welch


@dataclass(frozen=True)
class QcConfig:
    sfreq: float
    line_freq: float = 60.0
    ignore_cols: set[str] = field(default_factory=set)
    amp_threshold: float = 100.0
    flat_std: float = 1e-6
    low_variance_quantile: float = 0.05
    high_variance_quantile: float = 0.95
    line_noise_ratio_threshold: float = 0.25
    duplicate_corr_threshold: float = 0.995


def run_qc(csv_path: str | Path, config: QcConfig) -> dict[str, Any]:
    csv_path = Path(csv_path)
    frame = pd.read_csv(csv_path)
    eeg = _select_numeric_eeg_columns(frame, config.ignore_cols)
    if eeg.empty:
        raise ValueError("No numeric EEG columns found after applying ignore columns.")

    channel_metrics = []
    variances = eeg.var(skipna=True)
    low_var_cutoff = float(variances.quantile(config.low_variance_quantile))
    high_var_cutoff = float(variances.quantile(config.high_variance_quantile))

    duplicate_pairs = _find_duplicate_like_pairs(eeg, config.duplicate_corr_threshold)

    for channel in eeg.columns:
        series = pd.to_numeric(eeg[channel], errors="coerce")
        values = series.to_numpy(dtype=float)
        finite_values = values[np.isfinite(values)]
        flags: list[str] = []

        missing_fraction = float(series.isna().mean())
        std = float(np.nanstd(values))
        variance = float(np.nanvar(values))
        peak_abs = float(np.nanmax(np.abs(values))) if finite_values.size else float("nan")
        line_noise_ratio = _line_noise_ratio(values, config.sfreq, config.line_freq)

        if missing_fraction > 0:
            flags.append("missing_samples")
        if std <= config.flat_std:
            flags.append("flatline")
        if variance <= low_var_cutoff and len(eeg.columns) > 3:
            flags.append("low_variance")
        if variance >= high_var_cutoff and len(eeg.columns) > 3:
            flags.append("high_variance")
        if np.isfinite(peak_abs) and peak_abs >= config.amp_threshold:
            flags.append("large_amplitude")
        if line_noise_ratio >= config.line_noise_ratio_threshold:
            flags.append("line_noise")
        if any(channel in pair for pair in duplicate_pairs):
            flags.append("duplicate_like_correlation")

        channel_metrics.append(
            {
                "channel": channel,
                "missing_fraction": round(missing_fraction, 6),
                "mean": _round_or_none(np.nanmean(values)),
                "std": _round_or_none(std),
                "variance": _round_or_none(variance),
                "peak_abs": _round_or_none(peak_abs),
                "line_noise_ratio": _round_or_none(line_noise_ratio),
                "flags": flags,
            }
        )

    flagged_channels = [row for row in channel_metrics if row["flags"]]
    status = "review" if flagged_channels else "pass"

    return {
        "source_csv": str(csv_path),
        "sfreq": config.sfreq,
        "line_freq": config.line_freq,
        "n_samples": int(len(eeg)),
        "n_channels": int(len(eeg.columns)),
        "status": status,
        "flagged_channels": flagged_channels,
        "duplicate_like_pairs": duplicate_pairs,
        "channel_metrics": channel_metrics,
        "thresholds": {
            "amp_threshold": config.amp_threshold,
            "flat_std": config.flat_std,
            "line_noise_ratio_threshold": config.line_noise_ratio_threshold,
            "duplicate_corr_threshold": config.duplicate_corr_threshold,
        },
    }


def write_json_summary(summary: dict[str, Any], path: str | Path) -> None:
    Path(path).write_text(json.dumps(summary, indent=2), encoding="utf-8")


def write_html_report(summary: dict[str, Any], path: str | Path) -> None:
    rows = []
    for metric in summary["channel_metrics"]:
        flags = ", ".join(metric["flags"]) if metric["flags"] else "ok"
        flag_class = "flagged" if metric["flags"] else "ok"
        rows.append(
            "<tr>"
            f"<td>{html.escape(metric['channel'])}</td>"
            f"<td class='{flag_class}'>{html.escape(flags)}</td>"
            f"<td>{metric['missing_fraction']}</td>"
            f"<td>{metric['std']}</td>"
            f"<td>{metric['peak_abs']}</td>"
            f"<td>{metric['line_noise_ratio']}</td>"
            "</tr>"
        )

    duplicate_pairs = summary["duplicate_like_pairs"] or []
    duplicate_text = ", ".join(f"{a} ~ {b}" for a, b in duplicate_pairs) or "None"
    html_doc = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>EEG Dataset QC Report</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 32px; color: #1f2933; }}
    h1 {{ margin-bottom: 0; }}
    .meta {{ color: #52606d; margin-top: 6px; }}
    .status {{ display: inline-block; padding: 4px 8px; border-radius: 4px; background: #e0f2fe; }}
    table {{ border-collapse: collapse; width: 100%; margin-top: 20px; }}
    th, td {{ border: 1px solid #d9e2ec; padding: 8px; text-align: left; }}
    th {{ background: #f0f4f8; }}
    .flagged {{ color: #b42318; font-weight: 700; }}
    .ok {{ color: #087f5b; }}
  </style>
</head>
<body>
  <h1>EEG Dataset QC Report</h1>
  <p class="meta">{html.escape(summary['source_csv'])}</p>
  <p><strong>Status:</strong> <span class="status">{html.escape(summary['status'])}</span></p>
  <p><strong>Samples:</strong> {summary['n_samples']} | <strong>Channels:</strong> {summary['n_channels']} | <strong>Sampling rate:</strong> {summary['sfreq']} Hz</p>
  <p><strong>Duplicate-like pairs:</strong> {html.escape(duplicate_text)}</p>
  <table>
    <thead>
      <tr>
        <th>Channel</th>
        <th>Flags</th>
        <th>Missing fraction</th>
        <th>Std</th>
        <th>Peak abs</th>
        <th>Line-noise ratio</th>
      </tr>
    </thead>
    <tbody>
      {''.join(rows)}
    </tbody>
  </table>
</body>
</html>
"""
    Path(path).write_text(html_doc, encoding="utf-8")


def _select_numeric_eeg_columns(frame: pd.DataFrame, ignore_cols: set[str]) -> pd.DataFrame:
    ignored = {col.lower() for col in ignore_cols}
    candidate_cols = [col for col in frame.columns if col.lower() not in ignored]
    numeric = frame[candidate_cols].apply(pd.to_numeric, errors="coerce")
    return numeric.dropna(axis=1, how="all")


def _line_noise_ratio(values: np.ndarray, sfreq: float, line_freq: float) -> float:
    clean = values[np.isfinite(values)]
    if clean.size < max(16, int(sfreq)):
        return 0.0
    clean = clean - np.nanmean(clean)
    freqs, power = welch(clean, fs=sfreq, nperseg=min(1024, clean.size))
    total_power = _integrate_band(power, freqs)
    if total_power <= 0:
        return 0.0
    band = (freqs >= line_freq - 1.0) & (freqs <= line_freq + 1.0)
    line_power = _integrate_band(power[band], freqs[band]) if np.any(band) else 0.0
    return line_power / total_power


def _integrate_band(power: np.ndarray, freqs: np.ndarray) -> float:
    if power.size < 2:
        return 0.0
    return float(np.trapezoid(power, freqs))


def _find_duplicate_like_pairs(eeg: pd.DataFrame, threshold: float) -> list[tuple[str, str]]:
    if len(eeg.columns) < 2:
        return []
    corr = eeg.corr().abs()
    pairs: list[tuple[str, str]] = []
    for idx, left in enumerate(corr.columns):
        for right in corr.columns[idx + 1 :]:
            value = corr.loc[left, right]
            if pd.notna(value) and float(value) >= threshold:
                pairs.append((left, right))
    return pairs


def _round_or_none(value: float, digits: int = 6) -> float | None:
    if not np.isfinite(value):
        return None
    return round(float(value), digits)
