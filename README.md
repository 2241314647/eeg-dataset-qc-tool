# EEG Dataset QC Tool / EEG 数据集质量检查工具

一个小型、Python-first 的 EEG/BCI research utility，用来在建模或分析前快速检查 CSV 格式 EEG 数据集的质量问题。

This compact tool reads an EEG CSV file, computes per-channel quality metrics, flags common dataset issues, and writes both JSON and HTML reports. It is designed for local research workflows and includes simulated data for a runnable demo.

## What It Checks / 检查内容

- Missing or non-numeric samples / 缺失值或非数值样本
- Flatline or near-flatline channels / 平线或近似平线通道
- Very low or very high variance channels / 方差异常偏低或偏高的通道
- Large amplitude excursions / 大幅值异常点
- Excessive 50/60 Hz line-noise ratio / 50 或 60 Hz 工频噪声比例过高
- Highly correlated duplicate-looking channels / 高相关、疑似重复通道

These checks are screening heuristics, not clinical EEG interpretation. 这些检查只适合科研数据预筛查，不用于临床诊断。

## Install / 安装

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

On macOS/Linux, use:

```bash
source .venv/bin/activate
```

## Demo / 本地演示

Generate a simulated EEG-like CSV with clean channels plus common quality problems:

生成一个带有常见质量问题的模拟 EEG CSV：

```bash
python examples/make_simulated_eeg.py --out data/simulated_eeg.csv
```

Run the quality report / 运行质量检查报告：

```bash
python -m eeg_qc.cli data/simulated_eeg.csv --sfreq 256 --out reports/demo_qc
```

Expected outputs / 预期输出：

- `reports/demo_qc/qc_summary.json`
- `reports/demo_qc/qc_report.html`

## CSV Format / CSV 格式

The input CSV should contain one row per sample. EEG channels should be numeric columns. A `time` column is optional and ignored by default.

输入 CSV 应该每行对应一个采样点，EEG 通道列应为数值列。`time` 列可选，默认会被忽略。

```csv
time,Fz,Cz,Pz,Oz
0.000,0.3,1.1,-0.2,0.8
0.004,0.4,1.0,-0.1,0.9
```

## CLI Options / 命令行参数

```bash
python -m eeg_qc.cli path/to/eeg.csv --sfreq 256 --out reports/session_qc
```

Useful options / 常用参数：

- `--line-freq 60`: inspect North American power-line frequency / 检查 60 Hz 工频噪声
- `--line-freq 50`: inspect 50 Hz power-line frequency / 检查 50 Hz 工频噪声
- `--ignore-cols time,label,trial_id`: ignore metadata columns / 忽略元数据列
- `--amp-threshold 100`: tune large-amplitude flagging / 调整大幅值异常阈值

## Project Layout / 项目结构

```text
eeg_qc/
  cli.py       command line interface / 命令行入口
  qc.py        QC metrics and report generation / QC 指标与报告生成
examples/
  make_simulated_eeg.py
data/
  .gitkeep
reports/
  .gitkeep
```

## Notes / 注意事项

The default thresholds are conservative research-screening defaults. Review generated flags together with acquisition notes, participant metadata, electrode montage, and downstream modeling goals.

默认阈值偏保守，适合科研预筛查。最终判断应结合采集记录、被试信息、电极布局和后续建模目标。
