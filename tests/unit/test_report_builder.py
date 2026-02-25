from src.graph.state import Anomaly, AnomalyType, Finding, Recommendation, Severity
from src.reporting.report_builder import build_markdown


def test_report_contains_sections():
    findings = [Finding(source="gc_log_0", title="High GC", detail="Full GC x10", severity=Severity.HIGH)]
    anomalies = [
        Anomaly(
            anomaly_type=AnomalyType.GC_PRESSURE,
            title="GC Pressure",
            description="Too many Full GC events",
            severity=Severity.HIGH,
            findings=findings,
        )
    ]
    recommendations = [
        Recommendation(title="Increase heap", description="Set -Xmx to 2G", priority=Severity.HIGH)
    ]
    md = build_markdown(findings, anomalies, recommendations, {"service_name": "my-svc"})

    assert "# Performance Analysis Report" in md
    assert "GC Pressure" in md
    assert "Increase heap" in md
    assert "my-svc" in md


def test_empty_report():
    md = build_markdown([], [], [], {})
    assert "No anomalies detected" in md
