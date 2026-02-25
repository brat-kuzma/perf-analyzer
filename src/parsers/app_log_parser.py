"""Deterministic parser for generic application logs.

Counts error/warn levels, extracts exception classes and
common performance-related patterns.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field

_LEVEL_RE = re.compile(r"\b(ERROR|WARN(?:ING)?|INFO|DEBUG|FATAL|SEVERE)\b", re.IGNORECASE)
_EXCEPTION_RE = re.compile(r"(?:Exception|Error):\s*(.+?)(?:\n|\r|$)")
_EXCEPTION_CLASS_RE = re.compile(r"([\w.]+(?:Exception|Error))")
_SLOW_RE = re.compile(r"slow|latency|took\s+\d+\s*ms|elapsed\s+\d+", re.IGNORECASE)

ERROR_RATE_THRESHOLD = 0.05
HIGH_ERROR_VOLUME_THRESHOLD = 100
FREQUENT_EXCEPTION_THRESHOLD = 10
SLOW_OPERATION_THRESHOLD = 20


@dataclass
class AppLogResult:
    total_lines: int = 0
    error_count: int = 0
    warn_count: int = 0
    exception_classes: dict[str, int] = field(default_factory=dict)
    slow_operation_hints: int = 0
    error_samples: list[str] = field(default_factory=list)
    anomalies: list[str] = field(default_factory=list)


def parse_app_log(text: str) -> AppLogResult:
    lines = text.splitlines()
    total = len(lines)
    error_count = 0
    warn_count = 0
    slow = 0
    error_samples: list[str] = []
    exc_counter: Counter[str] = Counter()

    for line in lines:
        level_m = _LEVEL_RE.search(line)
        if level_m:
            lvl = level_m.group(1).upper()
            if lvl in ("ERROR", "FATAL", "SEVERE"):
                error_count += 1
                if len(error_samples) < 10:
                    error_samples.append(line.strip()[:300])
            elif lvl.startswith("WARN"):
                warn_count += 1

        for exc_m in _EXCEPTION_CLASS_RE.finditer(line):
            exc_counter[exc_m.group(1)] += 1

        if _SLOW_RE.search(line):
            slow += 1

    anomalies: list[str] = []
    if total > 0 and error_count / total > ERROR_RATE_THRESHOLD:
        anomalies.append(f"Error rate > 5%: {error_count}/{total}")
    if error_count > HIGH_ERROR_VOLUME_THRESHOLD:
        anomalies.append(f"High error volume: {error_count}")
    top_exc = exc_counter.most_common(5)
    for exc_name, cnt in top_exc:
        if cnt > FREQUENT_EXCEPTION_THRESHOLD:
            anomalies.append(f"Frequent exception: {exc_name} x{cnt}")
    if slow > SLOW_OPERATION_THRESHOLD:
        anomalies.append(f"Slow-operation log entries: {slow}")

    return AppLogResult(
        total_lines=total,
        error_count=error_count,
        warn_count=warn_count,
        exception_classes=dict(exc_counter.most_common(20)),
        slow_operation_hints=slow,
        error_samples=error_samples,
        anomalies=anomalies,
    )
