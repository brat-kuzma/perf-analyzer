from src.graph.nodes.input_normalizer import input_normalizer
from src.graph.state import AgentState


def test_defaults_all_keys():
    state: AgentState = {}
    result = input_normalizer(state)

    assert result["gc_logs"] == []
    assert result["app_logs"] == []
    assert result["k8s_logs"] == []
    assert result["thread_dumps"] == []
    assert result["heapdump_summary"] == ""
    assert result["grafana_screenshots"] == []
    assert result["metadata"] == {}
    assert result["findings"] == []
    assert result["anomalies"] == []
    assert result["image_findings"] == []
    assert result["recommendations"] == []
    assert result["llm_usage"] == []


def test_preserves_existing_values():
    state: AgentState = {
        "gc_logs": ["log1"],
        "metadata": {"service_name": "test"},
    }
    result = input_normalizer(state)

    assert result["gc_logs"] == ["log1"]
    assert result["metadata"] == {"service_name": "test"}
    assert result["app_logs"] == []


def test_idempotent():
    state: AgentState = {}
    first = input_normalizer(state)
    second = input_normalizer(first)
    assert first == second
