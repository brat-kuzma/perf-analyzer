from src.parsers.k8s_log_parser import parse_k8s_log


SAMPLE_K8S = (
    "2025-06-01T10:00:01Z ERROR OOMKilled container payment-app\n"
    "2025-06-01T10:05:00Z WARN CrashLoopBackOff pod/payment-app-7d8f\n"
    "2025-06-01T10:05:30Z ERROR container payment-app restarted\n"
    "2025-06-01T10:05:31Z ERROR container payment-app restarted\n"
    "2025-06-01T10:05:32Z ERROR container payment-app restarted\n"
    "2025-06-01T10:05:33Z ERROR container payment-app restarted\n"
    "2025-06-01T10:06:00Z ERROR OOMKilled container payment-app\n"
    "2025-06-01T10:10:00Z INFO pod started\n"
)


def test_oom_detection():
    result = parse_k8s_log(SAMPLE_K8S)
    assert result.oom_events == 2
    assert any("OOMKilled" in a for a in result.anomalies)


def test_crash_loop():
    result = parse_k8s_log(SAMPLE_K8S)
    assert result.crash_loop_events == 1


def test_restart_count():
    result = parse_k8s_log(SAMPLE_K8S)
    assert result.restart_events == 4


def test_error_count():
    result = parse_k8s_log(SAMPLE_K8S)
    assert result.error_count == 6


def test_empty_input():
    result = parse_k8s_log("")
    assert result.total_lines == 0
    assert result.anomalies == []
