from src.parsers.gc_log_parser import parse_gc_log


SAMPLE_GC_LOG = (
    "[0.500s] GC(0) Pause Young (Normal) 120M->60M(512M) 12.5ms\n"
    "[1.200s] GC(1) Pause Young (Normal) 140M->70M(512M) 14.0ms\n"
    "[5.000s] GC(2) Pause Full (Ergonomics) 400M->350M(512M) 1200.0ms\n"
    "[8.000s] GC(3) Pause Full (Ergonomics) 420M->380M(512M) 1500.0ms\n"
    "[11.00s] GC(4) Pause Full (Ergonomics) 440M->400M(512M) 1800.0ms\n"
    "[14.00s] GC(5) Pause Full (Ergonomics) 450M->420M(512M) 2100.0ms\n"
    "[17.00s] GC(6) Pause Full (Ergonomics) 460M->440M(512M) 2500.0ms\n"
    "[20.00s] GC(7) Pause Full (Ergonomics) 470M->460M(512M) 2800.0ms\n"
)


def test_parses_events():
    result = parse_gc_log(SAMPLE_GC_LOG)
    assert len(result.events) == 8


def test_detects_full_gc():
    result = parse_gc_log(SAMPLE_GC_LOG)
    assert result.full_gc_count == 6


def test_detects_long_pause():
    result = parse_gc_log(SAMPLE_GC_LOG)
    assert result.max_pause_ms > 1000
    assert any("pause" in a.lower() for a in result.anomalies)


def test_detects_heap_growth():
    result = parse_gc_log(SAMPLE_GC_LOG)
    assert result.heap_growth_mb > 0
    assert any("growth" in a.lower() or "leak" in a.lower() for a in result.anomalies)


def test_empty_input():
    result = parse_gc_log("")
    assert len(result.events) == 0
    assert result.anomalies == []
