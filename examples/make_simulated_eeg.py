from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def make_simulated_eeg(sfreq: int = 256, seconds: int = 20, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    n_samples = sfreq * seconds
    t = np.arange(n_samples) / sfreq

    alpha = np.sin(2 * np.pi * 10 * t)
    theta = 0.45 * np.sin(2 * np.pi * 6 * t + 0.4)
    line = 0.18 * np.sin(2 * np.pi * 60 * t)
    noise = lambda scale=0.35: rng.normal(0, scale, n_samples)

    frame = pd.DataFrame(
        {
            "time": t,
            "Fz": alpha + theta + noise(),
            "Cz": 0.8 * alpha + noise(),
            "Pz": 1.1 * alpha + 0.2 * theta + noise(),
            "Oz": 1.3 * alpha + noise(),
            "Flat": np.zeros(n_samples),
            "Noisy60": alpha + line * 8 + noise(0.2),
            "Spike": alpha + noise(),
        }
    )
    frame["DuplicateCz"] = frame["Cz"] + rng.normal(0, 0.0001, n_samples)
    spike_indices = rng.choice(n_samples, size=8, replace=False)
    frame.loc[spike_indices, "Spike"] = 180.0
    frame.loc[100:120, "Pz"] = np.nan
    return frame


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a simulated EEG CSV for the QC demo.")
    parser.add_argument("--out", type=Path, default=Path("data/simulated_eeg.csv"))
    parser.add_argument("--sfreq", type=int, default=256)
    parser.add_argument("--seconds", type=int, default=20)
    args = parser.parse_args()

    args.out.parent.mkdir(parents=True, exist_ok=True)
    frame = make_simulated_eeg(sfreq=args.sfreq, seconds=args.seconds)
    frame.to_csv(args.out, index=False)
    print(f"Wrote {args.out} with {len(frame)} samples and {len(frame.columns) - 1} EEG channels.")


if __name__ == "__main__":
    main()
