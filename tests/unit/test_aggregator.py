from src.graph.nodes.aggregator import aggregator
from src.graph.state import AgentState, AnomalyType, Finding, Severity


def _make_finding(title: str, detail: str, severity: Severity = Severity.HIGH) -> Finding:
    return Finding(source="test", title=title, detail=detail, severity=severity)


def test_groups_findings_into_anomalies():
    state: AgentState = {
        "findings": [
            _make_finding("Heap growth", "Heap baseline growth: +300MB — potential memory leak"),
            _make_finding("Full GC", "High Full GC frequency: 10 events"),
            _make_finding("OOMKilled", "OOMKilled events detected: 2", Severity.CRITICAL),
        ],
        "image_findings": [],
    }
    result = aggregator(state)
    anomalies = result["anomalies"]
    assert len(anomalies) >= 2

    types = {a.anomaly_type for a in anomalies}
    assert AnomalyType.MEMORY_LEAK in types or AnomalyType.GC_PRESSURE in types


def test_sorted_by_severity():
    state: AgentState = {
        "findings": [
            _make_finding("Low issue", "minor latency spike", Severity.LOW),
            _make_finding("OOM", "OOMKilled events: 5", Severity.CRITICAL),
        ],
        "image_findings": [],
    }
    result = aggregator(state)
    severities = [a.severity for a in result["anomalies"]]
    assert severities[0] == Severity.CRITICAL


def test_empty_findings():
    state: AgentState = {"findings": [], "image_findings": []}
    result = aggregator(state)
    assert result["anomalies"] == []
