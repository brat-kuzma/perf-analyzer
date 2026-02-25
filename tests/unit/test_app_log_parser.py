from src.parsers.app_log_parser import parse_app_log


SAMPLE_APP_LOG = (
    "2025-06-01 10:00:00 ERROR com.example.Service - java.lang.OutOfMemoryError: heap\n"
    "2025-06-01 10:00:01 ERROR com.example.Service - java.lang.OutOfMemoryError: heap\n"
    "2025-06-01 10:00:02 WARN com.example.Service - slow query took 3200 ms\n"
    "2025-06-01 10:00:03 ERROR com.example.DbPool - ConnectionPoolExhausted: no conns\n"
    "2025-06-01 10:00:04 INFO com.example.Health - status OK\n"
)


def test_error_count():
    result = parse_app_log(SAMPLE_APP_LOG)
    assert result.error_count == 3


def test_warn_count():
    result = parse_app_log(SAMPLE_APP_LOG)
    assert result.warn_count == 1


def test_exception_classes():
    result = parse_app_log(SAMPLE_APP_LOG)
    assert "java.lang.OutOfMemoryError" in result.exception_classes


def test_slow_hints():
    result = parse_app_log(SAMPLE_APP_LOG)
    assert result.slow_operation_hints >= 1


def test_empty_input():
    result = parse_app_log("")
    assert result.total_lines == 0
