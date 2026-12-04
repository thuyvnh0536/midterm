"""Run Group 10's offline or validated LLM-planned Agent Track."""

import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import sys
import tempfile
import time

# Support a direct script call from any current directory.
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
for _path in (str(_PROJECT_ROOT), str(_PROJECT_ROOT / "analysis")):
    if _path not in sys.path:
        sys.path.insert(0, _path)

# Small rolling fits benefit from avoiding excessive BLAS thread startup.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import matplotlib
matplotlib.use("Agg")
import numpy as np

from analysis_config import AnalysisConfig, AnalysisOutput
from agent_track.agents import (
    CONFIDENCE_LEVELS, RESULT_KEYS, CriticAgent, DataAgent, DependenceAgent, EDAAgent,
    ModelAgent, ReporterAgent, RiskAgent,
)
from agent_track.blackboard import Blackboard, canonical_json, json_value, text_digest
from agent_track.planners import LLMPlanner, ScriptedPlanner
from agent_track.reporting import publish_run, review_run


AGENTS = {agent.name: agent for agent in (
    DataAgent, EDAAgent, ModelAgent, DependenceAgent, RiskAgent, CriticAgent, ReporterAgent,
)}
ORDER = tuple(AGENTS)
DEPENDENCIES = {
    "DataAgent": set(),
    "EDAAgent": {"DataAgent"},
    "ModelAgent": {"EDAAgent"},
    "DependenceAgent": {"ModelAgent"},
    "RiskAgent": {"ModelAgent"},
    "CriticAgent": {"DependenceAgent", "RiskAgent"},
    "ReporterAgent": {"CriticAgent"},
}
POLICY = {"max_steps": 16, "max_revisions": 2, "max_seconds": 600, "seed": 42}
DEFAULT_RUN_DIR = Path(__file__).resolve().parent / "run"


def _primary_snapshot(state):
    models = {sector: row["model"] for sector, row in state.get("best_model").items()}
    summaries = {(row["sector"], row["confidence_pct"]): row for row in state.get("forecasts")
                 if row["selected_by_model_agent"]}
    rows = []
    for row in state.get("backtests"):
        if row["selected_by_model_agent"]:
            risk = summaries[row["sector"], row["confidence_pct"]]
            rows.append({**row, "mean_var_pct": risk["mean_var_pct"], "mean_es_pct": risk["mean_es_pct"],
                         "last_var_pct": risk["last_var_pct"], "last_es_pct": risk["last_es_pct"]})
    return models, rows


def orchestrate(state, planner, config, output, *, inject_normal=False, announce=print):
    """Dispatch dependency-ready roles. Only the critic can request repair arguments."""
    done = set()
    steps = 0
    history = []
    experiment = {
        "inject_normal": inject_normal, "recompute": output.recompute, "window": config.max_window,
        "refit": config.refit, "test_fraction": config.test_fraction, "significance": config.significance,
        "confidence_pct": list(CONFIDENCE_LEVELS),
    }
    state.log("Orchestrator", "run_started", {
        "planner": planner.metadata, "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "policy": POLICY, "experiment": experiment,
    })
    state.write("Orchestrator", "experiment", experiment)
    state.write("Orchestrator", "revision_history", history)

    def check_budget():
        if time.monotonic() - state.started > POLICY["max_seconds"]:
            raise TimeoutError("The Agent Track exceeded its time budget.")

    def dispatch(name, args, reason):
        nonlocal steps
        check_budget()
        if steps >= POLICY["max_steps"]:
            raise RuntimeError("The Agent Track exceeded the allowed dispatch count.")
        steps += 1
        state.log("Orchestrator", "dispatch", {"agent": name, "args": args, "reason": reason, "step": steps})
        announce(f"[{steps:02}] {name} · {reason}")
        result = AGENTS[name](state, config, output).run(**args)
        check_budget()
        return result

    while len(done) < len(AGENTS):
        check_budget()
        decision = planner.next(done, state.keys)
        name = decision["agent"]
        eligible = [agent for agent in ORDER if agent not in done and DEPENDENCIES[agent] <= done]
        if name not in eligible or decision["args"]:
            raise ValueError("Planner returned a disallowed dispatch after validation.")
        if decision["source"] == "llm":
            state.log("Orchestrator", "llm_decision", {"agent": name, "args": {}})
        elif decision["source"] == "fallback":
            state.log("Orchestrator", "llm_fallback", {
                "agent": name, "fallback_reason": decision["fallback_reason"],
            })
        issues = dispatch(name, {}, decision["reason"])
        done.add(name)
        if name != "CriticAgent":
            continue
        while len(history) < POLICY["max_revisions"]:
            fixable = [issue for issue in issues if issue.get("to") == "ModelAgent"
                       and issue.get("fix") == {"restore_eda_distribution": True}]
            if not fixable:
                break
            before_models, before_primary = _primary_snapshot(state)
            correction = fixable[0]
            revision = len(history) + 1
            state.log("Orchestrator", "revision", {**correction, "round": revision})
            announce(f"     Sửa {revision}: áp dụng phân phối phù hợp với EDA huấn luyện.")
            dispatch("ModelAgent", correction["fix"], "critic revision")
            dispatch("RiskAgent", {}, "recalculate after model revision")
            issues = dispatch("CriticAgent", {}, "review revised model and risk results")
            after_models, after_primary = _primary_snapshot(state)
            history = [*history, {"round": revision, "issues": fixable, "before_models": before_models,
                                  "after_models": after_models, "before_primary": before_primary,
                                  "after_primary": after_primary}]
            state.write("Orchestrator", "revision_history", history)
            state.log("Orchestrator", "revision_outcome", {
                "round": revision, "before_models": before_models, "after_models": after_models,
                "changed_sectors": [sector for sector in before_models if before_models[sector] != after_models[sector]],
                "remaining_errors": [issue["check"] for issue in issues if issue["severity"] == "error"],
            })

    results = json_value({
        "status": "complete", "config": {
            **experiment, "planner": planner.metadata, "policy": POLICY,
        }, **{key: state.get(key) for key in RESULT_KEYS},
    })
    state.log("Orchestrator", "run_completed", {
        "steps": steps, "revisions": len(history), "results_sha256": text_digest(canonical_json(results)),
        "critic_errors": sum(issue["severity"] == "error" for issue in results["critic_issues"]),
    })
    state.log("Human", "approval", {"status": "pending", "draft_sha256": text_digest(state.get("report"))})
    return results


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--planner", choices=("scripted", "llm"), default="scripted")
    parser.add_argument("--run-dir", type=Path, default=DEFAULT_RUN_DIR)
    parser.add_argument("--inject-normal", action="store_true", help="demonstrate the Lab 8 critic revision")
    parser.add_argument("--recompute", action="store_true", help="refit estimates from the bundled raw data")
    parser.add_argument("--quiet", action="store_true", help="hide individual dispatch announcements")
    decision = parser.add_mutually_exclusive_group()
    decision.add_argument("--review", choices=("approve", "reject"), help="review the existing draft without rerunning")
    decision.add_argument("--approve", dest="review", action="store_const", const="approve",
                          help="alias for --review approve")
    decision.add_argument("--reject", dest="review", action="store_const", const="reject",
                          help="alias for --review reject")
    args = parser.parse_args(argv)
    run_dir = args.run_dir.resolve()
    config = AnalysisConfig()
    if run_dir.is_relative_to(config.raw_dir) or run_dir.is_relative_to(config.output_dir):
        parser.error("--run-dir must be outside the original data and analysis outputs")
    try:
        if args.review:
            if args.inject_normal or args.recompute or args.planner != "scripted":
                parser.error("--review applies to an existing run. Use --run-dir to select it.")
            status = review_run(run_dir, args.review)
            print(f"Review {status}: {run_dir}")
            return 0

        np.random.seed(POLICY["seed"])
        planner_class = LLMPlanner if args.planner == "llm" else ScriptedPlanner
        planner = planner_class(ORDER, dependencies=DEPENDENCIES)
        state = Blackboard()
        # Intermediate CSVs and figures from the original tools stay isolated from the submitted outputs.
        with tempfile.TemporaryDirectory(prefix="atfb-agent-") as scratch:
            output = AnalysisOutput(Path(scratch), render=lambda _: None)
            output.recompute = args.recompute
            try:
                data = orchestrate(state, planner, config, output, inject_normal=args.inject_normal,
                                   announce=(lambda _: None) if args.quiet else print)
            except (ValueError, RuntimeError, TimeoutError, KeyError, OSError) as exc:
                state.log("Orchestrator", "run_failed", {"type": type(exc).__name__, "message": str(exc)})
                publish_run(run_dir, {"status": "failed", "error": str(exc)}, state.trace)
                raise

        publish_run(run_dir, data, state.trace, state.get("report"))
        print(f"Agent Track draft, results and trace: {run_dir}")
        return 0
    except (ValueError, RuntimeError, TimeoutError, KeyError, OSError) as exc:
        print(f"Agent Track: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
