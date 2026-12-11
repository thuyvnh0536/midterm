"""Bounded planner choices for the Group 10 agent pipeline."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


STOP = "STOP"
MAX_RESPONSE_BYTES = 64 * 1024
RESULT_KEYS = (
    "dataset",
    "eda",
    "eda_recommendation",
    "fits",
    "best_model",
    "model_sample",
    "dependence",
    "backtests",
    "forecasts",
    "forecast_provenance",
)


class PlannerError(ValueError):
    """An error with a fixed diagnostic suitable for an audit event."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Keep credentials scoped to the exact configured endpoint."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _strict_json(text):
    """Reject duplicated policy fields and nonstandard numeric literals."""

    def unique_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise PlannerError("duplicate_json_field")
            result[key] = value
        return result

    def deny_constant(_name):
        raise PlannerError("non_finite_json_literal")

    try:
        return json.loads(text, object_pairs_hook=unique_pairs, parse_constant=deny_constant)
    except (json.JSONDecodeError, TypeError, UnicodeError, RecursionError) as exc:
        raise PlannerError("invalid_json") from exc


def _connection_settings():
    base = os.environ.get("LLM_BASE_URL", "").strip().rstrip("/")
    model = os.environ.get("LLM_MODEL", "").strip()
    key = os.environ.get("LLM_API_KEY", "").strip()
    safe_model = model if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/@-]{0,127}", model) else None
    if safe_model == key:
        safe_model = None
    if not base or not model:
        return None, safe_model, "", "missing_base_url_or_model"
    if not safe_model:
        return None, None, "", "invalid_model_identifier"

    try:
        parsed = urllib.parse.urlsplit(base)
        host = parsed.hostname
        parsed.port  # Parsing the port rejects malformed values.
    except ValueError:
        return None, safe_model, "", "invalid_endpoint"
    local = host in {"localhost", "127.0.0.1", "::1"}
    valid_scheme = parsed.scheme == "https" or (parsed.scheme == "http" and local)
    has_userinfo = parsed.username is not None or parsed.password is not None
    has_ambiguous_suffix = "?" in base or "#" in base or any(char.isspace() for char in base)
    if not valid_scheme or not host or has_userinfo or has_ambiguous_suffix:
        return None, safe_model, "", "invalid_endpoint"
    if not key and not local:
        return None, safe_model, "", "missing_api_key"
    return f"{base}/chat/completions", safe_model, key, None


class ScriptedPlanner:
    """Choose the first eligible agent in the reproducible default order."""

    def __init__(self, order, *, dependencies=None):
        self.order = tuple(order)
        if not self.order or STOP in self.order or len(set(self.order)) != len(self.order):
            raise ValueError("Use a nonempty plan with unique agent names and no STOP entry.")
        if dependencies is None:
            dependencies = {
                agent: self.order[max(0, i - 1):i] for i, agent in enumerate(self.order)
            }
        if set(dependencies) != set(self.order):
            raise ValueError("The dependency table must define exactly the agents in the plan.")
        self.dependencies = {}
        earlier = set()
        for agent in self.order:
            needs = frozenset(dependencies[agent])
            if not needs <= earlier:
                raise ValueError("The scripted order must place dependencies before their agents.")
            self.dependencies[agent] = needs
            earlier.add(agent)

    @property
    def metadata(self):
        return {"planner": "scripted", "model": None, "temperature": None, "configured": True}

    def allowed_next(self, done):
        done = set(done)
        available = [agent for agent in self.order if agent not in done and self.dependencies[agent] <= done]
        return tuple(available) if available else (STOP,)

    def next(self, done, blackboard_keys, *, allowed_args=None):
        agent = self.allowed_next(set(done))[0]
        return {
            "agent": agent,
            "args": {},
            "source": "scripted",
            "reason": "all agents completed" if agent == STOP else "first dependency-ready agent",
            "fallback_reason": None,
        }


class LLMPlanner(ScriptedPlanner):
    """Use only an allowlisted decision or fall back to the scripted order."""

    SYSTEM = (
        "You plan an academic market-risk workflow. Choose one name from eligible_agents based on "
        "completed_agents and blackboard_keys. Use only argument names and values in allowed_args. "
        'Reply with one JSON object {"agent": "<eligible name>", "args": {}}. '
        "Do not add statistics, extra fields, markdown, or explanation."
    )

    def __init__(self, order, *, dependencies=None, requester=None, timeout=30.0):
        super().__init__(order, dependencies=dependencies)
        if not 0 < timeout <= 30:
            raise ValueError("LLM timeout must be in (0, 30] seconds.")
        self.timeout = timeout
        self.endpoint, self.model, self._key, self._configuration_error = _connection_settings()
        self.requester = requester if requester is not None else self._request
        if requester is not None:
            self.model = self.model or "injected-test"
            self._configuration_error = None

    @property
    def metadata(self):
        return {
            "planner": "llm",
            "model": self.model,
            "temperature": 0,
            "configured": self._configuration_error is None,
        }

    def _request(self, payload, timeout):
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if self._key:
            headers["Authorization"] = f"Bearer {self._key}"
        request = urllib.request.Request(
            self.endpoint, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST"
        )
        try:
            with urllib.request.build_opener(_NoRedirect()).open(request, timeout=timeout) as result:
                body = result.read(MAX_RESPONSE_BYTES + 1)
        except urllib.error.HTTPError as exc:
            exc.close()
            raise PlannerError(f"http_{exc.code}") from exc
        except (OSError, ValueError) as exc:
            raise PlannerError("connection_error_or_timeout") from exc
        if len(body) > MAX_RESPONSE_BYTES:
            raise PlannerError("response_too_large")
        envelope = _strict_json(body)
        try:
            return envelope["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise PlannerError("missing_assistant_content") from exc

    def next(self, done, blackboard_keys, *, allowed_args=None):
        done = set(done)
        baseline = super().next(done, blackboard_keys, allowed_args=allowed_args)
        if baseline["agent"] == STOP:
            return baseline
        eligible = self.allowed_next(done)
        policy_args = allowed_args or {}
        state = {
            "completed_agents": sorted(done),
            "blackboard_keys": sorted(blackboard_keys),
            "eligible_agents": eligible,
            "allowed_args": policy_args,
        }
        payload = {
            "model": self.model,
            "temperature": 0,
            "messages": [
                {"role": "system", "content": self.SYSTEM},
                {"role": "user", "content": json.dumps(state)},
            ],
        }
        fallback_reason = self._configuration_error
        if fallback_reason is None:
            try:
                content = self.requester(payload, self.timeout)
                decision = _strict_json(content)
                if not isinstance(decision, dict) or set(decision) != {"agent", "args"}:
                    raise PlannerError("unexpected_decision_fields")
                agent, args = decision["agent"], decision["args"]
                if agent not in eligible:
                    raise PlannerError("agent_not_eligible")
                if not isinstance(args, dict) or set(args) - policy_args.keys():
                    raise PlannerError("argument_not_allowed")
                for field, value in args.items():
                    if not any(type(value) is type(option) and value == option for option in policy_args[field]):
                        raise PlannerError("argument_value_not_allowed")
                return {
                    "agent": agent,
                    "args": args,
                    "source": "llm",
                    "reason": "validated planner choice",
                    "fallback_reason": None,
                }
            except PlannerError as exc:
                fallback_reason = str(exc)
            except Exception:
                # External clients can fail in provider-specific ways. Keep raw messages out of the trace.
                fallback_reason = "client_error"
        return {
            **baseline,
            "source": "fallback",
            "reason": "scripted fallback after planner failure",
            "fallback_reason": fallback_reason,
        }


def _quantitative_result(path):
    record = _strict_json(path.read_text(encoding="utf-8"))
    if not isinstance(record, dict) or not set(RESULT_KEYS) <= record.keys():
        raise ValueError(f"{path} is missing one or more quantitative result fields.")
    return {key: record[key] for key in RESULT_KEYS}


def _digest(record):
    blob = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def compare_runs(scripted_dir: Path, candidate_dir: Path):
    """Compare numeric payloads and expose accepted/fallback LLM dispatch evidence."""
    scripted = _quantitative_result(scripted_dir / "results.json")
    candidate = _quantitative_result(candidate_dir / "results.json")
    events = [
        _strict_json(line)
        for line in (candidate_dir / "trace.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    decisions = sum(item.get("event") == "llm_decision" for item in events)
    fallbacks = [
        item["detail"].get("fallback_reason", item["detail"].get("reason", "unspecified"))
        for item in events
        if item.get("event") == "llm_fallback"
    ]
    differences = [key for key in RESULT_KEYS if _digest(scripted[key]) != _digest(candidate[key])]
    return {
        "same_quantitative_results": not differences,
        "different_fields": differences,
        "scripted_sha256": _digest(scripted),
        "candidate_sha256": _digest(candidate),
        "validated_llm_decisions": decisions,
        "fallback_dispatches": len(fallbacks),
        "fallback_reasons": sorted(set(fallbacks)),
        "planner_response_evidence": "accepted_decisions_logged" if decisions else "no_accepted_decisions_logged",
    }


def main():
    parser = argparse.ArgumentParser(description="Compare matching scripted and LLM-mode Agent Track runs.")
    parser.add_argument("scripted_dir", type=Path)
    parser.add_argument("candidate_dir", type=Path)
    args = parser.parse_args()
    try:
        comparison = compare_runs(args.scripted_dir, args.candidate_dir)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Comparison unavailable: {exc}\n")
    print(json.dumps(comparison, indent=2, ensure_ascii=False))
    return 0 if comparison["same_quantitative_results"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
