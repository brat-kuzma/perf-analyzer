"""Deterministic parser for Java GC logs (JDK 11+ unified logging format).

Extracts GC events, pause times, heap occupancy and detects basic anomalies
such as frequent Full GC, rising old-gen baseline, and long pauses
**before** any data reaches the LLM, saving tokens.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

_GC_EVENT_RE = re.compile(
    r"\[(?P<timestamp>[\d.]+)s\]\s*"
    r".*?GC\((?P<gc_id>\d+)\)\s+"
    r"(?P<gc_type>.+?)\s+"
    r"(?P<before>\d+)M->(?P<after>\d+)M\((?P<total>\d+)M\)"
    r"(?:\s+(?P<pause>[\d.]+)ms)?",
)

_FULL_GC_RE = re.compile(r"Full\s+GC|Pause Full", re.IGNORECASE)

FULL_GC_COUNT_THRESHOLD = 5
GC_PAUSE_MS_THRESHOLD = 1000
HEAP_GROWTH_MB_THRESHOLD = 200


@dataclass
class GCEvent:
    timestamp_s: float
    gc_id: int
    gc_type: str
    heap_before_mb: int
    heap_after_mb: int
    heap_total_mb: int
    pause_ms: float


@dataclass
class GCParsedResult:
    events: list[GCEvent] = field(default_factory=list)
    full_gc_count: int = 0
    avg_pause_ms: float = 0.0
    max_pause_ms: float = 0.0
    heap_growth_mb: int = 0
    anomalies: list[str] = field(default_factory=list)


def parse_gc_log(text: str) -> GCParsedResult:
    events: list[GCEvent] = []
    for m in _GC_EVENT_RE.finditer(text):
        events.append(GCEvent(
            timestamp_s=float(m.group("timestamp")),
            gc_id=int(m.group("gc_id")),
            gc_type=m.group("gc_type").strip(),
            heap_before_mb=int(m.group("before")),
            heap_after_mb=int(m.group("after")),
            heap_total_mb=int(m.group("total")),
            pause_ms=float(m.group("pause")) if m.group("pause") else 0.0,
        ))

    if not events:
        return GCParsedResult()

    full_gc_count = sum(1 for e in events if _FULL_GC_RE.search(e.gc_type))
    pauses = [e.pause_ms for e in events if e.pause_ms > 0]
    avg_pause = sum(pauses) / len(pauses) if pauses else 0.0
    max_pause = max(pauses) if pauses else 0.0

    after_values = [e.heap_after_mb for e in events]
    heap_growth = after_values[-1] - after_values[0] if len(after_values) >= 2 else 0

    anomalies: list[str] = []
    if full_gc_count > FULL_GC_COUNT_THRESHOLD:
        anomalies.append(f"High Full GC frequency: {full_gc_count} events")
    if max_pause > GC_PAUSE_MS_THRESHOLD:
        anomalies.append(f"GC pause > 1s detected: {max_pause:.0f}ms")
    if heap_growth > HEAP_GROWTH_MB_THRESHOLD:
        anomalies.append(f"Heap baseline growth: +{heap_growth}MB — potential memory leak")

    return GCParsedResult(
        events=events,
        full_gc_count=full_gc_count,
        avg_pause_ms=round(avg_pause, 1),
        max_pause_ms=round(max_pause, 1),
        heap_growth_mb=heap_growth,
        anomalies=anomalies,
    )
