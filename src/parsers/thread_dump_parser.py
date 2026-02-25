"""Deterministic parser for Java thread dumps.

Extracts thread states, detects deadlocks, blocked threads, and long
wait chains — all without LLM calls.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

_THREAD_HEADER_RE = re.compile(
    r'"(?P<name>[^"]+)".*?(?:prio=\d+\s+)?(?:os_prio=\d+\s+)?tid=(?P<tid>0x[\da-f]+).*?(?P<state>RUNNABLE|BLOCKED|WAITING|TIMED_WAITING)',
    re.IGNORECASE,
)

_DEADLOCK_RE = re.compile(r"Found.*?deadlock", re.IGNORECASE)
_WAITING_ON_RE = re.compile(r"- waiting to lock <(?P<monitor>0x[\da-f]+)>")

BLOCKED_COUNT_THRESHOLD = 10
BLOCKED_RATIO_THRESHOLD = 0.3


@dataclass
class ThreadInfo:
    name: str
    tid: str
    state: str
    stack_depth: int = 0
    waiting_on: str | None = None


@dataclass
class ThreadDumpResult:
    total_threads: int = 0
    runnable: int = 0
    blocked: int = 0
    waiting: int = 0
    timed_waiting: int = 0
    deadlock_detected: bool = False
    blocked_threads: list[str] = field(default_factory=list)
    anomalies: list[str] = field(default_factory=list)


def parse_thread_dump(text: str) -> ThreadDumpResult:
    threads: list[ThreadInfo] = []

    for m in _THREAD_HEADER_RE.finditer(text):
        name = m.group("name")
        state = m.group("state").upper()
        tid = m.group("tid")

        start = m.end()
        next_thread = text.find('"', start + 1)
        stack_text = text[start:next_thread] if next_thread > 0 else text[start:]
        stack_depth = stack_text.count("\tat ")

        waiting_on = None
        wm = _WAITING_ON_RE.search(stack_text)
        if wm:
            waiting_on = wm.group("monitor")

        threads.append(ThreadInfo(
            name=name, tid=tid, state=state,
            stack_depth=stack_depth, waiting_on=waiting_on,
        ))

    if not threads:
        return ThreadDumpResult()

    state_counts = {"RUNNABLE": 0, "BLOCKED": 0, "WAITING": 0, "TIMED_WAITING": 0}
    for t in threads:
        state_counts[t.state] = state_counts.get(t.state, 0) + 1

    deadlock = bool(_DEADLOCK_RE.search(text))
    blocked_names = [t.name for t in threads if t.state == "BLOCKED"]

    anomalies: list[str] = []
    if deadlock:
        anomalies.append("Deadlock detected in thread dump")
    if state_counts["BLOCKED"] > BLOCKED_COUNT_THRESHOLD:
        anomalies.append(f"High BLOCKED thread count: {state_counts['BLOCKED']}")
    if state_counts["BLOCKED"] > len(threads) * BLOCKED_RATIO_THRESHOLD:
        anomalies.append(f"Over 30% threads BLOCKED ({state_counts['BLOCKED']}/{len(threads)})")

    return ThreadDumpResult(
        total_threads=len(threads),
        runnable=state_counts["RUNNABLE"],
        blocked=state_counts["BLOCKED"],
        waiting=state_counts["WAITING"],
        timed_waiting=state_counts["TIMED_WAITING"],
        deadlock_detected=deadlock,
        blocked_threads=blocked_names[:20],
        anomalies=anomalies,
    )
