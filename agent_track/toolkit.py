"""Session 8 tools linked to the original Group 10 computations and evidence."""

from __future__ import annotations

from contextlib import redirect_stdout
from dataclasses import replace
from hashlib import file_digest
from io import StringIO
import json
from pathlib import Path
import sys

_ANALYSIS_DIR = Path(__file__).resolve().parent.parent / "analysis"
if str(_ANALYSIS_DIR) not in sys.path:
    sys.path.insert(0, str(_ANALYSIS_DIR))

import numpy as np
import pandas as pd
from scipy.stats import jarque_bera
from statsmodels.stats.diagnostic import het_arch

from analysis_config import AnalysisConfig, PROJECT_ROOT
from data_processing import _stationarity_tests, load_sector_data
from risk_analysis import CONFIDENCE_LEVELS, FHS_MODEL, HISTORICAL_MODEL, VAR_COV_MODEL, backtest_risk, forecast_risk
from sector_interactions import analyze_interactions
from time_series import (
    VOL_SPECS, ModelSample, VolatilityFit, VolatilityForecast,
    fit_mean_models, fit_volatility_models, forecast_volatility,
)

_MANIFEST = Path(__file__).with_name("source_manifest.json")
_DATES = ["train_start", "train_end", "test_start", "test_end"]
_REFIT_DATES = ["first_target", "fit_start", "fit_end"]
_RISK_KEYS = ["sector", "model", "confidence_pct"]
_VAR_DCC_FILES = {
    "var_summary": "05_var_summary.csv",
    "granger": "05_var_granger_pairs.csv",
    "dcc_fit": "05_ccc_dcc_fit.csv",
    "regime_summary": "05_dcc_regime_summary.csv",
    "pair_summary": "05_ccc_dcc_pair_summary.csv",
}


def _file_hash(path: Path) -> str:
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


def _records(frame: pd.DataFrame) -> list[dict]:
    # pandas converts every missing value to null and serializes dates explicitly.
    return json.loads(frame.to_json(orient="records", date_format="iso", double_precision=15))


def _read_artifact(config, output, filename, **kwargs):
    expected = output.source_provenance["artifact_sha256"][filename]
    path = config.output_dir / filename
    if _file_hash(path) != expected:
        raise ValueError(f"Analysis evidence differs from the verified snapshot: {filename}. Use --recompute.")
    return pd.read_csv(path, **kwargs)


def load_and_clean(config, output):
    """Use the project's workbook loader on the five frozen FiinProX files."""
    defaults = AnalysisConfig()
    if (config.targets, config.test_fraction, config.max_window, config.refit, config.significance) != (
        defaults.targets, defaults.test_fraction, defaults.max_window, defaults.refit, defaults.significance,
    ):
        raise ValueError("The Agent Track uses the approved Group 10 sectors, split, rolling window and refit schedule.")
    if config.raw_dir.resolve() != defaults.raw_dir.resolve():
        raise ValueError("Approved data must be the bundled data/raw directory.")

    manifest = json.loads(_MANIFEST.read_text(encoding="utf-8"))
    raw = {
        path.name: _file_hash(path)
        for path in config.raw_dir.iterdir()
        if path.is_file() and path.suffix.lower() == ".xlsx" and not path.name.startswith("~$")
    }
    if raw != manifest["raw_sha256"]:
        raise ValueError("Approved data must match the five frozen FiinProX workbooks byte for byte.")

    method = {name: _file_hash(PROJECT_ROOT / name) for name in manifest["method_sha256"]}
    recompute = getattr(output, "recompute", False)
    if not recompute and method != manifest["method_sha256"]:
        raise ValueError("Project computation code differs from the verified snapshot. Use --recompute.")
    if not recompute:
        for filename, expected in manifest["artifact_sha256"].items():
            path = config.output_dir / filename
            if not path.is_file() or _file_hash(path) != expected:
                raise ValueError(
                    f"Missing or changed analysis evidence: {filename}. "
                    "Restore the bundled outputs or use --recompute."
                )

    output.source_provenance = {
        "mode": "full_recompute" if recompute else "verified_snapshot_and_live_risk",
        "raw_sha256": raw,
        "method_sha256": method,
        "artifact_sha256": {} if recompute else manifest["artifact_sha256"],
    }
    with redirect_stdout(StringIO()):
        data = load_sector_data(config, output)
    panel = data.common_returns
    if tuple(data.active_sectors) != config.targets or tuple(panel.columns) != config.targets:
        raise ValueError("The five required synchronized sector returns could not be constructed.")
    if panel.empty or not panel.index.is_unique or not panel.index.is_monotonic_increasing:
        raise ValueError("The synchronized session calendar must be unique, increasing and nonempty.")
    if panel.abs().gt(25.0).any().any():
        raise ValueError("A daily log move above 25% needs source reconciliation before running the agents.")
    return data


def describe_training(data, config, output):
    """Compute stylized facts and distribution recommendations on training returns."""
    panel = data.common_returns
    split = len(panel) - int(np.ceil(len(panel) * config.test_fraction))
    train = panel.iloc[:split]
    rows, recommendations = [], {}
    for sector, values in train.items():
        jb = jarque_bera(values)
        arch = het_arch(values - values.mean(), nlags=10, result_object=True)
        stationary = _stationarity_tests(values)
        rows.append({
            "sector": sector, "n_train": len(values), "train_start": values.index[0], "train_end": values.index[-1],
            "annualized_vol_pct": values.std() * np.sqrt(252),
            "excess_kurtosis": values.kurt(), "jb_stat": jb.statistic, "jb_p": jb.pvalue,
            "arch_lm_stat": arch.lm, "arch_lm_p": arch.lmpval, **stationary,
        })
        recommendations[sector] = {
            "dist": "t" if jb.pvalue < config.significance else "normal",
            "needs_garch": bool(arch.lmpval < config.significance),
        }
    return _records(pd.DataFrame(rows)), recommendations


def _read_model_evidence(data, config, output):
    """Restore the exact fitted training candidates for decision-making."""
    samples = _read_artifact(config, output, "03_model_samples.csv", parse_dates=_DATES)
    selection = _read_artifact(config, output, "03_arma_selection.csv").set_index("sector")
    innovations = _read_artifact(
        config, output, "03_training_mean_innovations.csv", parse_dates=["Date"], index_col="Date",
    )
    mean_params = _read_artifact(config, output, "03_arma_parameters.csv")
    estimates = _read_artifact(config, output, "04_volatility_model_estimates.csv")
    tests = _read_artifact(config, output, "07_standardized_residual_tests.csv")
    diagnostics = estimates.merge(
        tests.drop(columns=["status", "admissible", "mean_reverting"]),
        on=["sector", "model"], validate="one_to_one",
    )
    parameters = _read_artifact(config, output, "04_volatility_parameters.csv")
    series = {sector: data.common_returns[sector] for sector in config.targets}
    splits = samples.set_index("sector")["train_n"].to_dict()
    orders = {
        sector: tuple(map(int, label.removeprefix("ARMA(").removesuffix(")").split(",")))
        for sector, label in selection["order"].items()
    }
    sample = ModelSample(
        series, splits, samples, orders,
        {sector: innovations[sector].dropna() for sector in config.targets},
        {sector: rows["estimate"].to_numpy() for sector, rows in mean_params.groupby("sector")},
    )
    fit = VolatilityFit(
        diagnostics, parameters={
            key: rows.set_index("parameter")["estimate"]
            for key, rows in parameters.groupby(["sector", "model"])
        },
    )
    return sample, fit


def fit_project_models(data, config, output, preferred_dist):
    """Select admissible training candidates by BIC within the allowed distribution."""
    if getattr(output, "recompute", False):
        with redirect_stdout(StringIO()):
            sample = fit_mean_models(data, config, output)
            fit = fit_volatility_models(sample, config, output)
    else:
        sample, fit = _read_model_evidence(data, config, output)

    model_table = fit.vol_diagnostics.copy()
    model_table["dist"] = model_table["model"].map(
        {name: "normal" if name.endswith("-n") else "t" for name in VOL_SPECS},
    )
    eligible = model_table.loc[
        model_table["status"].eq("fit") & model_table["admissible"].eq(True)
        & model_table["mean_reverting"].eq(True) & np.isfinite(model_table["BIC"])
    ]
    selected = {}
    for sector in config.targets:
        dist = preferred_dist if isinstance(preferred_dist, str) else preferred_dist[sector]
        if dist not in ("t", "normal"):
            raise ValueError(f"Unapproved innovation distribution for {sector}: {dist!r}.")
        candidates = eligible.loc[eligible["sector"].eq(sector) & eligible["dist"].eq(dist)]
        if candidates.empty:
            raise ValueError(f"No admissible mean-reverting {dist} fit is available for {sector}.")
        selected[sector] = _records(candidates.sort_values(["BIC", "model"]).head(1))[0]
        selected[sector]["mean_model"] = "ARMA({},{})".format(*sample.orders[sector])

    return sample, fit, {
        "selected": selected, "candidates": _records(model_table), "sample": _records(sample.model_samples),
        "source": "live training fits" if getattr(output, "recompute", False) else "verified Group 10 training fits",
    }


def analyze_sector_dependence(data, sample, config, output):
    """Return the original VAR and CCC/DCC training evidence for the five indices."""
    evidence = {}
    if getattr(output, "recompute", False):
        with redirect_stdout(StringIO()):
            interactions = analyze_interactions(data, sample, config, output)
        evidence = {key: _records(getattr(interactions, key)) for key in _VAR_DCC_FILES}
        source = "live VAR, Granger tests and CCC/DCC fits"
    else:
        for key, filename in _VAR_DCC_FILES.items():
            evidence[key] = _records(_read_artifact(config, output, filename))
        source = "verified Group 10 training VAR and CCC/DCC tables"
    return {**evidence, "source": source}


def _read_rolling_evidence(config, output):
    variance = _read_artifact(config, output, "07_daily_volatility_forecasts.csv", parse_dates=["date"])
    refits = _read_artifact(config, output, "07_model_refits.csv", parse_dates=_REFIT_DATES)
    scores = _read_artifact(config, output, "07_out_of_sample_scores.csv")
    series = {}
    for key, group in variance.groupby(["sector", "model"], sort=False):
        series[key] = group.set_index("date").drop(columns=["sector", "model"]).sort_index()
    return VolatilityForecast(series, scores, refits)


def _check_rolling_evidence(forecast, sample, config):
    """Reconcile every refit window and forecast target with the frozen return calendar."""
    model_pairs = {(sector, model) for sector in config.targets for model in VOL_SPECS}
    if set(forecast.forecasts) != model_pairs:
        raise ValueError("Original model forecasts are incomplete across industries.")
    refits = dict(tuple(forecast.refit_log.groupby(["sector", "model"], sort=False)))
    if set(refits) != model_pairs:
        raise ValueError("Rolling estimation provenance is missing for a sector or model.")
    for (sector, model), frame in forecast.forecasts.items():
        y = sample.series_by_sector[sector]
        split = sample.split_positions[sector]
        window = min(split, config.max_window)
        expected = y.iloc[split:]
        if not frame.index.equals(expected.index) or not np.allclose(frame["actual"], expected, rtol=0, atol=1e-12):
            raise ValueError(f"Forecast targets do not match the held-out returns for {sector} / {model}.")
        expected_refits = range(split, len(y), config.refit)
        actual_refits = refits[sector, model].sort_values("first_target")
        if not (
            list(actual_refits["first_target"]) == [y.index[pos] for pos in expected_refits]
            and list(actual_refits["fit_end"]) == [y.index[pos - 1] for pos in expected_refits]
            and list(actual_refits["fit_start"]) == [y.index[pos - window] for pos in expected_refits]
        ):
            raise ValueError(f"Refits break the preceding-session window for {sector} / {model}.")


def _mark_selected(frame, selected_models):
    frame["selected_by_model_agent"] = frame["sector"].map(selected_models).eq(frame["model"])


def rolling_risk(data, sample, fit, selected, config, output):
    """Calculate original VaR and ES for approved candidates on the common holdout."""
    selected = selected.get("selected", selected)
    selected_models = {sector: selected[sector]["model"] for sector in config.targets}
    recompute = getattr(output, "recompute", False)
    if recompute:
        forecast = getattr(output, "_agent_rolling_forecast", None)
        if forecast is None:
            with redirect_stdout(StringIO()):
                forecast = forecast_volatility(sample, config, output, fit, save=False)
            # Changing the training-only recommendation does not change the approved
            # set of rolling fits. Risk is recalculated from the selected candidates.
            output._agent_rolling_forecast = forecast
    else:
        forecast = _read_rolling_evidence(config, output)
    _check_rolling_evidence(forecast, sample, config)

    with redirect_stdout(StringIO()):
        risk = forecast_risk(forecast, config, output, data=data)
    daily = risk.daily_risk.copy()
    expected_models = set(VOL_SPECS) | {FHS_MODEL, HISTORICAL_MODEL, VAR_COV_MODEL}
    expected_groups = {
        (sector, model, confidence)
        for sector in config.targets for model in expected_models for confidence in CONFIDENCE_LEVELS
    }
    if set(daily.groupby(_RISK_KEYS).groups) != expected_groups:
        raise ValueError("The official risk methods and confidence levels are incomplete.")
    calendar = data.common_returns.index
    daily["information_date"] = daily["date"].map(pd.Series(calendar[:-1], index=calendar[1:]))
    if daily["information_date"].isna().any() or not daily["information_date"].lt(daily["date"]).all():
        raise ValueError("Every forecast must have a preceding information session.")
    _mark_selected(daily, selected_models)
    active = daily.loc[daily["selected_by_model_agent"]]
    if active.empty or set(active["sector"]) != set(config.targets):
        raise ValueError("The selected training specifications did not produce all risk forecasts.")
    output._agent_risk_context = (data, sample, fit, forecast, risk, selected_models)
    first_sector = config.targets[0]
    cut = sample.split_positions[first_sector]
    metadata = {
        "source": "live rolling fits" if recompute else "verified Group 10 rolling fits; live VaR/ES",
        "refit_rows": _records(forecast.refit_log),
        "selected_models": selected_models,
        "n_test": len(calendar) - cut,
        "train_end": calendar[cut - 1].date().isoformat(),
        "test_start": calendar[cut].date().isoformat(),
        "test_end": calendar[-1].date().isoformat(),
        "confidence_pct": list(CONFIDENCE_LEVELS),
        "window": config.max_window,
        "refit_every": config.refit,
        "models": sorted(expected_models),
        "selected_forecasts": _records(
            risk.risk_summary.loc[risk.risk_summary["sector"].map(selected_models).eq(risk.risk_summary["model"])]
        ),
    }
    return daily, metadata


def backtest_project_risk(daily, config, output):
    """Run the original coverage, VaR loss and VaR/ES calibration routines."""
    data, sample, fit, forecast, risk, selected_models = output._agent_risk_context
    del output._agent_risk_context
    expected_columns = risk.daily_risk.columns
    if not daily[expected_columns].equals(risk.daily_risk):
        raise ValueError("Backtest input differs from the risk tool's unmodified daily forecasts.")
    with redirect_stdout(StringIO()):
        result = backtest_risk(data, sample, fit, forecast, replace(risk, daily_risk=daily), config, output)
    backtests = result.backtests.copy()
    _mark_selected(backtests, selected_models)
    return _records(backtests)
