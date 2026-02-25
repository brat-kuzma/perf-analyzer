"""Deterministic parser for Kubernetes container / pod logs.

Looks for OOMKilled, CrashLoopBackOff, restarts, error spikes, etc.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

_OOM_RE = re.compile(r"OOMKill(?:ed)?|Out[Oo]f[Mm]emory|oom-kill", re.IGNORECASE)
_CRASH_RE = re.compile(r"CrashLoopBackOff|BackOff.*restarting", re.IGNORECASE)
_RESTART_RE = re.compile(r"container.*restart(?:ed|ing)|Restarting container", re.IGNORECASE)
_ERROR_RE = re.compile(r"\b(?:ERROR|FATAL|SEVERE|CRITICAL)\b", re.IGNORECASE)
_TIMEOUT_RE = re.compile(r"timeout|timed?\s*out|deadline exceeded", re.IGNORECASE)

RESTART_COUNT_THRESHOLD = 3
ERROR_RATE_THRESHOLD = 0.05
TIMEOUT_COUNT_THRESHOLD = 5


@dataclass
class K8sLogResult:
    total_lines: int = 0
    error_count: int = 0
    oom_events: int = 0
    crash_loop_events: int = 0
    restart_events: int = 0
    timeout_events: int = 0
    error_samples: list[str] = field(default_factory=list)
    anomalies: list[str] = field(default_factory=list)


def parse_k8s_log(text: str) -> K8sLogResult:
    lines = text.splitlines()
    total = len(lines)
    error_count = 0
    oom = 0
    crash = 0
    restart = 0
    timeout = 0
    error_samples: list[str] = []

    for line in lines:
        if _ERROR_RE.search(line):
            error_count += 1
            if len(error_samples) < 10:
                error_samples.append(line.strip()[:300])
        if _OOM_RE.search(line):
            oom += 1
        if _CRASH_RE.search(line):
            crash += 1
        if _RESTART_RE.search(line):
            restart += 1
        if _TIMEOUT_RE.search(line):
            timeout += 1

    anomalies: list[str] = []
    if oom > 0:
        anomalies.append(f"OOMKilled events detected: {oom}")
    if crash > 0:
        anomalies.append(f"CrashLoopBackOff events: {crash}")
    if restart > RESTART_COUNT_THRESHOLD:
        anomalies.append(f"Multiple container restarts: {restart}")
    if total > 0 and error_count / total > ERROR_RATE_THRESHOLD:
        anomalies.append(f"Error rate > 5%: {error_count}/{total} lines")
    if timeout > TIMEOUT_COUNT_THRESHOLD:
        anomalies.append(f"Timeout events: {timeout}")

    return K8sLogResult(
        total_lines=total,
        error_count=error_count,
        oom_events=oom,
        crash_loop_events=crash,
        restart_events=restart,
        timeout_events=timeout,
        error_samples=error_samples,
        anomalies=anomalies,
    )
