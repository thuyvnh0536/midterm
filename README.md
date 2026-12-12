# Uncertainty Is the New Normal

### Volatility, persistence and tail risk across five Vietnamese equity sectors, 2015–2026

*Group 10 · Midterm project T8 · NHAE408 · [GitHub](https://github.com/thuyvnh0536/midterm)*

---

## Why this project

Prices tell you where a market has been. **Volatility tells you what it cost to get there**, and what a bank, a fund or an investor must be ready for tomorrow.

This project measures that cost for five FiinProX sector indices (Banks, Technology, Consumer Goods, Real Estate and Steel) and asks four questions:

1. **How strong** are the swings, and what shape do returns take?
2. **How long** does a volatility shock last before it fades?
3. **Do sectors move together**, especially under stress, and does one sector help forecast another?
4. **Do the risk forecasts hold up** on days the model has never seen?

The short answer: strength, duration and co-movement are three different dimensions of risk, and the statistics are far more certain about some than about others. The full evidence is in `outputs_sector_volatility/research_findings.md`.

## At a glance

| | |
|---|---|
| **Data** | Five FiinProX sector indices, 2,967 prices and 2,966 log returns per sector |
| **Split** | 2,224 training sessions, 742 out-of-sample test sessions, rolling 1,000-session window |
| **Models** | Rolling SD, EWMA, GARCH(1,1)-n and -t, GJR-t, EGARCH-t, VAR, CCC and DCC |
| **Risk measures** | One-session VaR and ES at 95% and 99%, eight methods, 80 sector-method-level combinations |
| **Inference** | Kupiec, Christoffersen, DQ, Basel traffic light, FZ0, Diebold–Mariano, block bootstrap with Holm correction |
| **Runtime** | Python 3.12, fully offline after installing dependencies |

---

## Quick start

Extract the complete ZIP, open a terminal in that directory and run:

```bash
python -m pip install -r requirements.txt
python run_analysis.py
```

The notebook `midterm_template.ipynb` uses the same Python modules as the command. It contains the seven outputs, methodology, research findings, limitations and references. Open it in JupyterLab or VS Code and run all cells in order.

Packaged CSV and PNG results live in `outputs_sector_volatility/`. The five original exports in `data/raw/` are the only input time series.

### Run modes

| Goal | Command | Notes |
|---|---|---|
| Research results | `python run_analysis.py` | Default 399 bootstrap draws. At block length 40 the volatility tests also use 399 draws, and the GARCH-t persistence sensitivity uses 199 refits. Allow a few minutes. |
| Development smoke run | `python run_analysis.py --bootstrap-reps 39 --output-dir scratch_results` | Fast check that the pipeline runs end to end. Not for reporting. |

> **Performance tip.** On systems using multithreaded OpenBLAS, running with a single BLAS thread reduces the overhead of repeatedly fitting small time-series models.

---

## Project map

| Output | Module | What it delivers |
|---|---|---|
| **1** · Data | `data_processing.py` | Price extraction, aligned log, absolute and squared returns, provenance, date coverage and quality audit |
| **2** · Stylized facts | `data_processing.py` | Descriptive statistics, distribution plots, stationarity, serial dependence, clustering, asymmetry and aggregation |
| **3** · Conditional mean | `time_series.py` | Train-only mean selection and innovation diagnostics |
| **4** · Volatility and persistence | `time_series.py` | Rolling SD, EWMA, univariate GARCH family, persistence and half-life |
| **5** · Sector interactions | `sector_interactions.py` | VAR, Granger tests, impulse responses, FEVD, CCC and DCC-GARCH |
| **6** · Downside risk | `risk_analysis.py` | Rolling one-session VaR and ES at 95% and 99%, benchmarks, rankings, high-risk spells |
| **7** · Evaluation and significance | `time_series.py`, `risk_analysis.py`, `inference.py` | Residual diagnostics, volatility losses, DM tests, backtesting, cross-sector bootstrap, robustness |

### Supporting documents

| File | Purpose |
|---|---|
| `outputs_sector_volatility/research_findings.md` | Links each measured result to the study questions |
| `outputs_sector_volatility/economic_context.md` | Cited economic background for interpretation |

## Folder structure

```
midterm/
├── agent_track/                  # Agent track component of the project
├── analysis/                     # Analysis code and notebooks
│   ├── analysis_config.py        # Analysis configuration
│   ├── data_processing.py        # Data cleaning and processing
│   ├── inference.py              # Statistical inference
│   ├── research_findings.py      # Summary of research findings
│   ├── risk_analysis.py          # Risk analysis
│   ├── sector_interactions.py    # Interactions between sectors
│   └── time_series.py            # Time series analysis
├── data/                         
│   └── raw/                      # 5 Fiin-pro raw data files
├── outputs_sector_volatility/    # Sector volatility analysis results
├── presentation/                 
│   └── brief.tex                 # Presentation construction source files
├── report/
│   └── main.tex                  # Report construction source files
├── .gitignore
├── midterm_template.ipynb        # Final analysis notebook
├── README.md                     # Project documentation
├── REPORT.pdf                    # Final written report
├── requirements.txt              # Python dependencies
├── run_analysis.py               # Main script to run the analysis
└── SLIDE.pdf                     # Final presentation slides
```
---
## Known data limitations

Provider documentation describes Vietnam-adapted ICB classification and market-cap weighting. The raw exports contain **no constituent histories or weights**, so constituent concentration, binding price limits and historical methodology changes cannot be separated from sector effects.

---

## Agent Track and live demo

A multi-agent workflow (data, EDA, model, dependence, risk, critic, reporter) re-runs the risk analysis with an audit trail. In the demo, the Critic catches a deliberately injected Normal-distribution choice that contradicts the fat-tail evidence, and the risk numbers are recomputed.

**Live demo.** Open `LIVE_DEMO.html` directly in your browser from the extracted folder. It includes a two-minute presentation script.

**Re-run the same scenario** after installing the dependencies above:

```bash
python agent_track/multi_agent_risk.py --inject-normal
```

See the [Agent Track guide](agent_track/README.md) to run the fixed or LLM planner, read the outputs, rerun from source and review the draft report. Open `agent_track/APPENDIX_C.docx` to add Appendix C to the group report.

---

## Credits

| Role | Name | Student ID |
|---|---|---|
| Team member | *Vo Ngoc Hong Thuy* | *2412345079* |
| Team member | *Nguyen Diep Minh Thu* | *2412345080* |
| Team member | *Nguyen Bao Trang* | *2413345008* |
| Team member | *Nguyen Hoang Khanh Linh* | *2412345042* |
| Team member | *Danh Thi Bich Ngoc* | *2412345053* |

**Instructor / supervisor:** *Le Trung Thanh*

**Course:** NHAE408 · *Foreign Trade University / Finance and Banking Faculty* · *Semester 1, 2026-2027*

**Data provider:** FiinProX

**Acknowledgements:** *Special thanks to Generative AI tools, including Claude, Antigravity, ChatGPT, and Microsoft Gemini.*

---

<sub>Group 10 · NHAE408 · Uncertainty Is the New Normal</sub>