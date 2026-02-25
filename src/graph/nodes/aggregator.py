"""Merges findings from logs, dumps and images into a unified anomaly list."""
from __future__ import annotations

from collections import defaultdict

from src.graph.state import AgentState, Anomaly, AnomalyType, Finding, Severity

_KEYWORD_TO_TYPE: list[tuple[list[str], AnomalyType]] = [
    (["memory leak", "heap.*growth", "leak"], AnomalyType.MEMORY_LEAK),
    (["gc", "full gc", "gc pressure", "pause"], AnomalyType.GC_PRESSURE),
    (["deadlock", "blocked"], AnomalyType.THREAD_DEADLOCK),
    (["oom", "out of memory", "oomkill"], AnomalyType.OOM_KILL),
    (["crash", "crashloop"], AnomalyType.SERVICE_CRASH),
    (["restart"], AnomalyType.POD_RESTART),
    (["error rate", "error spike", "frequent exception"], AnomalyType.ERROR_SPIKE),
    (["timeout", "latency", "slow"], AnomalyType.LATENCY_DEGRADATION),
    (["cpu"], AnomalyType.HIGH_CPU),
    (["disk"], AnomalyType.DISK_PRESSURE),
    (["connection pool"], AnomalyType.CONNECTION_POOL_EXHAUSTION),
]


def _classify(finding: Finding) -> AnomalyType:
    text = f"{finding.title} {finding.detail}".lower()
    for keywords, atype in _KEYWORD_TO_TYPE:
        if any(kw in text for kw in keywords):
            return atype
    return AnomalyType.OTHER


def _max_severity(findings: list[Finding]) -> Severity:
    order = [Severity.LOW, Severity.MEDIUM, Severity.HIGH, Severity.CRITICAL]
    highest = Severity.LOW
    for f in findings:
        if order.index(f.severity) > order.index(highest):
            highest = f.severity
    return highest


def aggregator(state: AgentState) -> AgentState:
    all_findings: list[Finding] = list(state.get("findings", []))
    all_findings.extend(state.get("image_findings", []))

    groups: dict[AnomalyType, list[Finding]] = defaultdict(list)
    for f in all_findings:
        groups[_classify(f)].append(f)

    anomalies: list[Anomaly] = []
    for atype, findings in groups.items():
        anomalies.append(Anomaly(
            anomaly_type=atype,
            title=f"{atype.value.replace('_', ' ').title()} ({len(findings)} finding(s))",
            description="; ".join(f.detail for f in findings[:5]),
            severity=_max_severity(findings),
            findings=findings,
        ))

    severity_order = [Severity.LOW, Severity.MEDIUM, Severity.HIGH, Severity.CRITICAL]
    anomalies.sort(key=lambda a: severity_order.index(a.severity), reverse=True)

    state["findings"] = all_findings
    state["anomalies"] = anomalies
    return state
