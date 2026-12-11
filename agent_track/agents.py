"""Specialists for the five-sector project and an independent critic."""

from math import ceil

import numpy as np
import pandas as pd

from .blackboard import Agent, json_value
from .reporting import render_draft
from .toolkit import (
    analyze_sector_dependence,
    backtest_project_risk,
    describe_training,
    fit_project_models,
    load_and_clean,
    rolling_risk,
)

CONFIDENCE_LEVELS = (99, 95)
EXPECTED_METHODS = {
    "EWMA-n", "GARCH-n", "GARCH-t", "GJR-t", "EGARCH-t",
    "Historical Simulation", "Variance-Covariance Normal", "FHS GARCH-t",
}


class DataAgent(Agent):
    name = "DataAgent"
    tools = (load_and_clean,)
    writes = ("sector_data", "dataset")

    def run(self):
        data = self.call(load_and_clean, self.config, self.output)
        dates = data.common_returns.index
        test_n = ceil(len(dates) * self.config.test_fraction)
        train_n = len(dates) - test_n
        if train_n < self.config.max_window or not test_n:
            raise ValueError("The synchronized sample is too short for this project design.")
        self.write("sector_data", data)
        self.write("dataset", {
            "sectors": list(data.active_sectors), "n": len(dates), "train_n": train_n, "test_n": test_n,
            "first_date": dates[0], "last_date": dates[-1], "train_last_date": dates[train_n - 1],
            "test_first_date": dates[train_n], "test_last_date": dates[-1],
            "source": self.output.source_provenance,
        })


class EDAAgent(Agent):
    name = "EDAAgent"
    tools = (describe_training,)
    reads = ("sector_data", "experiment")
    writes = ("eda", "eda_recommendation", "distribution_hint")

    def run(self):
        eda, recommendations = self.call(describe_training, self.read("sector_data"), self.config, self.output)
        self.write("eda", eda)
        self.write("eda_recommendation", recommendations)
        hint = {sector: item["dist"] for sector, item in recommendations.items()}
        if self.read("experiment")["inject_normal"]:
            hint = dict.fromkeys(hint, "normal")
            self.state.log(self.name, "lab_injection", {
                "scenario": "force_normal_hint", "sectors": list(hint),
                "note": "Lab 8 perturbation changes only the initial model recommendation.",
            })
        self.write("distribution_hint", hint)


class ModelAgent(Agent):
    name = "ModelAgent"
    tools = (fit_project_models,)
    reads = ("sector_data", "distribution_hint", "eda_recommendation")
    writes = ("model_state", "fit_state", "fits", "best_model", "model_sample")

    def run(self, restore_eda_distribution=False):
        hint = self.read("distribution_hint")
        if restore_eda_distribution:
            hint = {sector: row["dist"] for sector, row in self.read("eda_recommendation").items()}
        sample, fit, selected = self.call(
            fit_project_models, self.read("sector_data"), self.config, self.output, hint,
        )
        self.write("model_state", sample)
        self.write("fit_state", fit)
        self.write("fits", selected["candidates"])
        self.write("best_model", selected["selected"])
        self.write("model_sample", selected["sample"])


class DependenceAgent(Agent):
    name = "DependenceAgent"
    tools = (analyze_sector_dependence,)
    reads = ("sector_data", "model_state")
    writes = ("dependence",)

    def run(self):
        result = self.call(
            analyze_sector_dependence, self.read("sector_data"), self.read("model_state"), self.config, self.output,
        )
        self.write("dependence", result)


class RiskAgent(Agent):
    name = "RiskAgent"
    tools = (rolling_risk, backtest_project_risk)
    reads = ("sector_data", "model_state", "fit_state", "best_model")
    writes = ("daily_risk_state", "forecast_provenance", "forecasts", "backtests")

    def run(self):
        daily, provenance = self.call(
            rolling_risk, self.read("sector_data"), self.read("model_state"), self.read("fit_state"),
            self.read("best_model"), self.config, self.output,
        )
        backtests = self.call(backtest_project_risk, daily, self.config, self.output)
        groups = daily.groupby(["sector", "model", "confidence_pct"], sort=True)
        summaries = groups.agg(
            n_test=("date", "size"), first_date=("date", "min"), last_date=("date", "max"),
            mean_var_pct=("var_pct", "mean"), mean_es_pct=("es_pct", "mean"),
            last_var_pct=("var_pct", "last"), last_es_pct=("es_pct", "last"),
            selected_by_model_agent=("selected_by_model_agent", "first"),
        ).reset_index().to_dict("records")
        self.write("daily_risk_state", daily)
        self.write("forecast_provenance", provenance)
        self.write("forecasts", summaries)
        self.write("backtests", backtests)


class CriticAgent(Agent):
    name = "CriticAgent"
    reads = (
        "sector_data", "dataset", "model_sample", "eda_recommendation", "best_model",
        "daily_risk_state", "forecast_provenance", "backtests",
    )
    writes = ("critic_checks", "critic_issues")

    def run(self):
        checks, issues = [], []

        def check(identifier, passed, message, *, severity="error", sectors=(), fix=None):
            checks.append({
                "id": identifier, "status": "pass" if passed else severity,
                "sectors": list(sectors), "message": message,
            })
            if not passed:
                issue = {"check": identifier, "severity": severity, "message": message, "sectors": list(sectors)}
                if fix:
                    issue.update(to="ModelAgent", fix=fix)
                issues.append(issue)

        dataset = self.read("dataset")
        sectors, train_n, test_n = dataset["sectors"], dataset["train_n"], dataset["test_n"]
        sample = self.read("model_sample")
        observations = self.read("sector_data").common_returns
        dates = observations.index
        check(
            "sample",
            tuple(sectors) == self.config.targets and train_n >= self.config.max_window and len(dates) == train_n + test_n
            and dates.is_unique and dates.is_monotonic_increasing and len(sample) == len(sectors)
            and all(row["train_n"] == train_n and row["test_n"] == test_n for row in sample),
            "Verify all five sectors, the number of observations, the synchronized timeline, and the estimation window.",
        )

        daily = self.read("daily_risk_state")
        keys = ["sector", "model", "confidence_pct"]
        expected = {(sector, model, level) for sector in sectors for model in EXPECTED_METHODS
                    for level in CONFIDENCE_LEVELS}
        backtests = self.read("backtests")
        actual = set(daily[keys].itertuples(index=False, name=None))
        actual_tests = {(row["sector"], row["model"], row["confidence_pct"]) for row in backtests}
        target = pd.DatetimeIndex(pd.to_datetime(daily["date"]))
        expected_test = dates[train_n:]
        values = daily[["loss_pct", "var_pct", "es_pct"]]
        group_dates = daily.assign(date=target).groupby(keys, sort=False)["date"]
        shape_ok = (
            actual == actual_tests == expected and len(backtests) == len(expected)
            and not daily.duplicated([*keys, "date"]).any()
            and all(pd.DatetimeIndex(group.sort_values()).equals(expected_test) for _, group in group_dates)
            and np.isfinite(values.to_numpy()).all()
            and daily["var_pct"].le(daily["es_pct"]).all()
            and daily["exceeded"].eq(daily["loss_pct"].gt(daily["var_pct"])).all()
        )
        check("coverage_grid", shape_ok, "The same out-of-sample sample is used for every sector, model, and confidence level. Check ES, VaR, and exceedance flags.")

        positions = dates.get_indexer(target)
        info = pd.DatetimeIndex(pd.to_datetime(daily["information_date"]))
        causal_inputs = bool(len(positions)) and (positions >= train_n).all() and info.equals(dates[positions - 1])
        if causal_inputs:
            for sector, rows in daily.assign(date=target).groupby("sector", sort=False):
                expected_loss = -observations[sector].reindex(rows["date"]).to_numpy()
                if not np.allclose(expected_loss, rows["loss_pct"]):
                    causal_inputs = False
                    break
        refits = pd.DataFrame(self.read("forecast_provenance")["refit_rows"])
        causal_refits = self._check_refits(refits, dates, train_n, sectors)
        check("no_lookahead", causal_inputs and causal_refits,
              "Forecasts use information available up to the immediately preceding session. The refit schedule, window, and observed losses match the original data.")

        selected = self.read("best_model")
        invalid_models = [sector for sector, row in selected.items()
                          if not row["admissible"] or row["persistence"] is None or not 0 <= row["persistence"] < 1]
        check("selected_fit", set(selected) == set(sectors) and not invalid_models,
              "The selected model has valid estimates and a decaying variance shock.", sectors=invalid_models)
        rec = self.read("eda_recommendation")
        tail_conflicts = [sector for sector, row in selected.items() if rec[sector]["dist"] == "t" and row["dist"] != "t"]
        check(
            "tail_distribution", not tail_conflicts,
            "The selected model's error distribution matches the heavy-tail signal from the training data.",
            sectors=tail_conflicts, fix={"restore_eda_distribution": True},
        )

        primary = [row for row in backtests if row["selected_by_model_agent"]]
        flags_sector = {(row["sector"], row["model"], row["confidence_pct"]) for row in primary}
        expected_primary = {(sector, row["model"], level)
                            for sector, row in selected.items() for level in CONFIDENCE_LEVELS}
        check("selected_forecasts", flags_sector == expected_primary and len(flags_sector) == len(primary),
              "The selected model matches the flags in the forecast and backtest tables.")
        red = [row["sector"] for row in primary if row["confidence_pct"] == 99 and row["basel_250_zone"] == "Red"]
        check("basel_zone", not red, "Check the Basel red zone for the selected model at 99%.",
              severity="warning", sectors=red)
        all_rejected = []
        for sector in sectors:
            for level in CONFIDENCE_LEVELS:
                scores = [row for row in backtests if row["sector"] == sector and row["confidence_pct"] == level]
                if scores and all(row["uc_p"] is not None and row["uc_p"] < self.config.significance for row in scores):
                    all_rejected.append(f"{sector} · {level}%")
        check(
            "backtest_minimum", not all_rejected,
            "Check whether at least one method passes the Kupiec UC test for each sector and confidence level. "
            "Keep the experimental warning to avoid re-selecting the model based on the test set.",
            severity="warning", sectors=all_rejected,
        )
        self.write("critic_checks", checks)
        self.write("critic_issues", issues)
        return issues

    def _check_refits(self, refits, dates, train_n, sectors):
        columns = {"sector", "model", "first_target", "fit_start", "fit_end", "status"}
        if not columns.issubset(refits):
            return False
        origin = np.arange(train_n, len(dates), self.config.refit)
        expected_dates = dates[origin]
        expected_models = EXPECTED_METHODS - {"Historical Simulation", "Variance-Covariance Normal", "FHS GARCH-t"}
        if set(refits[["sector", "model"]].itertuples(index=False, name=None)) != {
            (sector, model) for sector in sectors for model in expected_models
        }:
            return False
        for _, rows in refits.groupby(["sector", "model"], sort=False):
            rows = rows.sort_values("first_target")
            first = pd.DatetimeIndex(pd.to_datetime(rows["first_target"]))
            start = pd.DatetimeIndex(pd.to_datetime(rows["fit_start"]))
            end = pd.DatetimeIndex(pd.to_datetime(rows["fit_end"]))
            if (not first.equals(expected_dates) or not start.equals(dates[origin - self.config.max_window])
                    or not end.equals(dates[origin - 1]) or rows["status"].str.startswith("no forecast").any()):
                return False
        return True


RESULT_KEYS = (
    "dataset", "eda", "eda_recommendation", "fits", "best_model", "model_sample", "dependence",
    "backtests", "forecasts", "forecast_provenance", "critic_checks", "critic_issues",
    "revision_history",
)


class ReporterAgent(Agent):
    name = "ReporterAgent"
    reads = (*RESULT_KEYS, "experiment")
    writes = ("report",)

    def run(self):
        data = json_value({key: self.read(key) for key in self.reads})
        self.write("report", render_draft(data))
