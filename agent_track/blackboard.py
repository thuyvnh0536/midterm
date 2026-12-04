"""Shared state with an audit record for each authorized write."""

from dataclasses import fields, is_dataclass
import hashlib
import json
from pathlib import Path
import time

import numpy as np
import pandas as pd


def json_value(value):
    """Convert result tables' scalar values to strict, portable JSON."""
    if isinstance(value, dict):
        return {str(key): json_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, np.ndarray)):
        return [json_value(item) for item in value]
    if value is pd.NA or value is pd.NaT:
        return None
    if isinstance(value, np.generic):
        return json_value(value.item())
    if isinstance(value, pd.Timestamp):
        return value.date().isoformat()
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, float) and not np.isfinite(value):
        return None
    return value


def text_digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def canonical_json(value):
    return json.dumps(json_value(value), ensure_ascii=False, allow_nan=False, sort_keys=True)


def _fingerprint(value):
    """Hash rich states without putting observations or parameters into the trace."""
    if isinstance(value, (pd.DataFrame, pd.Series)):
        hashed = pd.util.hash_pandas_object(value, index=True).to_numpy(dtype="<u8")
        return {
            "shape": list(value.shape),
            "columns": list(map(str, value.columns)) if isinstance(value, pd.DataFrame) else [str(value.name)],
            "data_sha256": hashlib.sha256(hashed.tobytes()).hexdigest(),
        }
    if is_dataclass(value):
        return {field.name: _fingerprint(getattr(value, field.name)) for field in fields(value)}
    if isinstance(value, dict):
        return {str(key): _fingerprint(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_fingerprint(item) for item in value]
    return json_value(value)


def _summary(value):
    if isinstance(value, (pd.DataFrame, pd.Series)):
        return {"type": type(value).__name__, "shape": list(value.shape)}
    if is_dataclass(value):
        return {"type": type(value).__name__}
    if isinstance(value, (tuple, list, dict, str)):
        return {"type": type(value).__name__, "count": len(value)}
    return json_value(value)


class Blackboard:
    def __init__(self):
        self._data = {}
        self.trace = []
        self.started = time.monotonic()

    @property
    def keys(self):
        return sorted(self._data)

    def get(self, key):
        return self._data[key]

    def log(self, agent, event, detail, **fields):
        self.trace.append({
            "sequence": len(self.trace) + 1,
            "elapsed_seconds": round(time.monotonic() - self.started, 3),
            "agent": agent,
            "event": event,
            "detail": json_value(detail),
            **fields,
        })

    def write(self, agent, key, value):
        digest = text_digest(value) if isinstance(value, str) else text_digest(canonical_json(_fingerprint(value)))
        self._data[key] = value
        self.log(agent, "write", _summary(value), key=key, hash=digest)


class Agent:
    name = ""
    tools = ()
    reads = ()
    writes = ()

    def __init__(self, blackboard, config, output):
        self.state = blackboard
        self.config = config
        self.output = output

    def read(self, key):
        if key not in self.reads:
            raise PermissionError(f"{self.name}: read access denied for {key}")
        return self.state.get(key)

    def write(self, key, value):
        if key not in self.writes:
            raise PermissionError(f"{self.name}: write access denied for {key}")
        self.state.write(self.name, key, value)

    def call(self, tool, *args):
        if tool not in self.tools:
            raise PermissionError(f"{self.name}: tool access denied for {tool.__name__}")
        self.state.log(self.name, "tool_call", {"tool": tool.__name__})
        return tool(*args)
