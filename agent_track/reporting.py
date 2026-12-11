"""Render and verify reports derived from the shared numerical results."""

import json
import os
from pathlib import Path
import tempfile
from datetime import datetime, timezone

from .blackboard import canonical_json, json_value, text_digest


def _number(value, digits=3):
    return "—" if value is None else f"{value:.{digits}f}"


def render_draft(res):
    dataset, options = res["dataset"], res["experiment"]
    lines = [
        "# Agent Track Draft · Group 10", "",
        "Draft for group cross-checking. All figures below are retrieved from the blackboard.",
        "See the machine-readable data in `results.json` and the audit trail in `trace.jsonl`.", "",
        "## Data Sources and Out-of-Sample Design", "",
        "FiinProX industries include " + ", ".join(dataset["sectors"]) + ".",
        f"{dataset['n']:,} synchronized return observations from {dataset['first_date']} to {dataset['last_date']}. "
        f"Split chronologically into {dataset['train_n']:,} training observations and {dataset['test_n']:,} testing observations. "
        f"The training set ends on {dataset['train_last_date']}. The first forecast is {dataset['test_first_date']}.",
        f"A window of {options['window']:,} observations, with refitting every {options['refit']} observations. "
        f"One-period VaR and ES at the {' and '.join(str(n) + '%' for n in options['confidence_pct'])} confidence levels.",
        f"Source of variance estimation and forecasting: {res['forecast_provenance']['source']}.", "",
        "## EDA and Training-Set Selection", "",
        "| Sector | JB p | ARCH-LM p | Excess Kurtosis | Suggested Distribution | ARMA | BIC-Selected Model | BIC | Persistence |",
        "|---|---:|---:|---:|---|---|---|---:|---:|",
    ]
    for row in res["eda"]:
        sector = row["sector"]
        rec = res["eda_recommendation"][sector]
        fit = res["best_model"][sector]
        lines.append(
            f"| {sector} | {row['jb_p']:.3g} | {row['arch_lm_p']:.3g} | "
            f"{_number(row['excess_kurtosis'])} | {rec['dist']} | {fit['mean_model']} | {fit['model']} | "
            f"{_number(fit['BIC'], 2)} | {_number(fit['persistence'], 4)} |"
        )
    dep = res["dependence"]
    var = dep["var_summary"][0]
    dcc = next(row for row in dep["dcc_fit"] if row["model"] == "DCC-GARCH-t")
    lines.extend([
        "", "## Intersectoral Dependence", "",
        f"The VAR({var['lag_reported']}) analysis has a spectral radius of {_number(var['companion_spectral_radius'])}. "
        f"DCC adds a correlation parameter sum of {_number(dcc['alpha_plus_beta'], 4)} "
        f"and increases the log-likelihood relative to CCC by {_number(dcc['gain_from_CCC'], 2)} points. "
        "These statistics describe the degree of intersectoral dependence and predictability.", "",
        "## VaR, ES, and Backtesting of Selected Candidates", "",
        "| Sector | Model | Level | Mean VaR (%) | Mean ES (%) | Hits | Expected Hits | UC p | IND p | CC p | Quantile Loss | FZ0 | Basel |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ])
    summaries = {(row["sector"], row["model"], row["confidence_pct"]): row for row in res["forecasts"]}
    for row in res["backtests"]:
        if not row["selected_by_model_agent"]:
            continue
        level = row["confidence_pct"]
        summary = summaries[row["sector"], row["model"], level]
        lines.append(
            f"| {row['sector']} | {row['model']} | {level}% | {_number(summary['mean_var_pct'], 2)} | "
            f"{_number(summary['mean_es_pct'], 2)} | {row['hits']} | {_number(row['expected_hits'], 2)} | "
            f"{_number(row['uc_p'])} | {_number(row['ind_p'])} | {_number(row['cc_p'])} | "
            f"{_number(row['quantile_loss'], 4)} | {_number(row['fz0_loss'], 4)} | "
            f"{row['basel_250_zone'] or '—'} |"
        )
    lines.extend([
        "", "This table displays candidates selected from the training set. Read all methods and both confidence levels "
        "in the `backtests` section of `results.json`. Basel is calculated only for 99% VaR over the final 250 observations. "
        "The tests and loss functions evaluate out-of-sample forecasts.",
        "", "## Critique and Revisions", "",
    ])
    for revision in res["revision_history"]:
        lines.append(f"Revision round {revision['round']} reused the EDA recommendations, selected candidates, and reran VaR/ES and backtesting.")
        before, after = revision["before_models"], revision["after_models"]
        for sector in dataset["sectors"]:
            if before[sector] != after[sector]:
                lines.append(f"- {sector}: {before[sector]} → {after[sector]}.")
    if not res["revision_history"]:
        lines.append("This run applied the EDA recommendations from the outset.")
    lines.extend([
        "", "| Check | Status | Details |",
        "|---|---|---|",
    ])
    labels = {"pass": "Pass", "warning": "Warning", "error": "Needs revision"}
    for check in res["critic_checks"]:
        scope = f" Related sectors include {', '.join(check['sectors'])}." if check["sectors"] else ""
        lines.append(f"| `{check['id']}` | {labels[check['status']]} | {check['message']}{scope} |")
    lines.extend([
        "", "Retain all backtesting warnings in the report. Collect additional data and test a new design on "
        "an independent sample if reassessment of the rejected results is necessary.", "",
    ])
    return "\n".join(lines)


def _save(path, body):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n",
                                     dir=path.parent, delete=False) as temp:
        temp.write(body)
        filename = temp.name
    try:
        os.replace(filename, path)
    finally:
        Path(filename).unlink(missing_ok=True)


def _save_json(path, content):
    _save(path, json.dumps(json_value(content), ensure_ascii=False, allow_nan=False, indent=2) + "\n")


def _trace_text(trace):
    return "".join(canonical_json(event) + "\n" for event in trace)


def _save_trace(run_dir, trace):
    _save(run_dir / "trace.jsonl", _trace_text(trace))


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def publish_run(run_dir, data, trace, draft=None):
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "report_final.md").unlink(missing_ok=True)
    if draft is None:
        (run_dir / "report_draft.md").unlink(missing_ok=True)
    else:
        data["review"] = {
            "status": "pending", "draft_sha256": text_digest(draft),
            "results_sha256": text_digest(canonical_json(data)),
            "initial_trace_events": len(trace), "trace_sha256": text_digest(_trace_text(trace)),
        }
        _save(run_dir / "report_draft.md", draft)
    _save_json(run_dir / "results.json", data)
    _save_trace(run_dir, trace)


def review_run(run_dir, decision):
    """Record an explicit human decision against the exact pending draft."""
    results = json.loads((run_dir / "results.json").read_text(encoding="utf-8"))
    if results["status"] != "complete":
        raise ValueError("Only a completed run may be reviewed.")
    review = results.pop("review")
    draft = (run_dir / "report_draft.md").read_text(encoding="utf-8")
    if review["draft_sha256"] != text_digest(draft) or review["results_sha256"] != text_digest(canonical_json(results)):
        raise ValueError("Draft or results changed after generation. Reproduce the pipeline before approving.")
    trace = [json.loads(row) for row in (run_dir / "trace.jsonl").read_text(encoding="utf-8").splitlines()]
    initial_events = review.get("initial_trace_events")
    if initial_events is not None and (
        initial_events > len(trace) or text_digest(_trace_text(trace[:initial_events])) != review["trace_sha256"]
    ):
        raise ValueError("The initial audit events differ from the saved audit hash. Reproduce the pipeline.")
    reporter_writes = [row for row in trace if row.get("event") == "write" and row.get("key") == "report"]
    completions = [row for row in trace if row.get("event") == "run_completed"]
    if (len(reporter_writes) != 1 or reporter_writes[0].get("hash") != review["draft_sha256"]
            or len(completions) != 1 or completions[0]["detail"]["results_sha256"] != review["results_sha256"]
            or any(row.get("sequence") != no for no, row in enumerate(trace, start=1))):
        raise ValueError("The audit trail differs from the draft or results. Reproduce the pipeline.")
    if decision == "approve" and any(issue["severity"] == "error" for issue in results["critic_issues"]):
        raise ValueError("Critic recorded an unresolved error. Resolve the error before approving.")

    status = "approved" if decision == "approve" else "rejected"
    review.update(status=status, decided_utc=_now(), method="explicit_cli_review")
    final_path = run_dir / "report_final.md"
    final = None
    if decision == "approve":
        final = "# User-Approved Report · Group 10\n" + draft.partition("\n")[2]
        final = final.replace("Draft for group cross-checking.", "Approved version based on the audited draft.", 1)
        review["final_sha256"] = text_digest(final)
    else:
        (run_dir / "report_final.md").unlink(missing_ok=True)
        review.pop("final_sha256", None)

    results["review"] = review
    trace.append({
        "sequence": len(trace) + 1, "elapsed_seconds": None, "agent": "Human", "event": "approval",
        "detail": {"status": status, "utc": review["decided_utc"], "draft_sha256": review["draft_sha256"]},
    })
    _save_json(run_dir / "results.json", results)
    _save_trace(run_dir, trace)
    if final is not None:
        _save(final_path, final)
    return status